"""Audit E31's immutable receipts without the campaign or a native evaluator."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import math
from pathlib import Path
import sys
from typing import Any

from .. import research_continuous_audit as saved
from .. import research_orbit_audit as orbit
from ..research_departure_refinement.evidence import equal, require
from . import audit

_PREFIT = ("seed-t2", "seed-t3", "probe-t2", "probe-t3")
_T2 = "precision-fixed-origin-rkdp87-t2-v1"
_T3 = "precision-fixed-origin-rkdp87-t3-v1"
_KINDS = {"native-attempt", "native-completed", "native-failed", "objective-request",
          "jacobian-plan", "jacobian-completed", "jacobian-failed", "callback-request",
          "callback", "startup", "optimizer-return", "e31-response", "e31-failure"}


def _row(inputs: dict[str, Any], goal: dict[str, Any], point: dict[str, Any],
         row: dict[str, Any], obs: dict[str, Any], phase0: str) -> dict[str, Any]:
    """Independently join a sampled row to its command, target and native receipts."""
    require(all(equal(row[k], v) for k, v in point.items()), "native row differs from its declared dispatch")
    sensitive = saved._words(point["parameters_hex"], 6)
    max_s = Fraction(saved._number(inputs["maximum_burn_s"]))
    total = float(Fraction(sensitive[2])*max_s)
    cmd = [sensitive[0], sensitive[1], sensitive[5]*total, sensitive[3],
           sensitive[4], (1-sensitive[5])*total]
    require(saved._hex(cmd) == point["controls_hex"], "independent chart reconstruction")
    q = saved._words(obs["q_hex"])
    require(obs["q_hex"][:6] == point["parameters_hex"] and obs["phase0_hex"] == phase0
            and obs["offset_hex"] == obs["q_hex"][-1], "measured seven-coordinate and phase join")
    _, phase = orbit._phase(float.fromhex(phase0), q[-1])
    require(obs["phase_hex"] == phase.hex(), "common target phase replay")
    settings = inputs["settings"][point["profile"]]
    require(equal(row["settings"], settings) and row["e31_profile"] == row["e31_actual_profile"]
            == (_T2 if point["profile"] == "nominal" else _T3), "registered native profile and settings")
    state = row["boundary_states_si"]
    require(type(state) is list and len(state) == 4, "four actual Cartesian states")
    for x in state:
        saved._vector(x, 6)
    final = saved._vector(row["final_state_si"], 6)
    require(equal(final, state[-1]), "actual terminal state")
    initial = inputs["context"].get("initial_state")
    if initial is not None:
        require(equal(state[0], [*initial["position_m"], *initial["velocity_m_s"]]), "same initial state")
    orbit.check_observation(goal, final, obs)
    d, a = (inputs["context"]["candidate"][f"{side}_epoch_tdb_s"] for side in ("departure", "arrival"))
    expected_epochs = [d, d+cmd[2], a-cmd[5], a]
    epochs = row["e31_native_epochs"]
    require(equal(row["boundary_epochs_tdb_s"], expected_epochs) and all(x < y for x, y in zip(expected_epochs, expected_epochs[1:])),
            "independently scheduled positive arcs")
    require(type(epochs) is list and len(epochs) == 4 and len({item["actual"] for item in epochs}) == 4
            and all(type(item) is dict and set(item) == {"actual", "scheduled"}
                    and item["actual"] == item["scheduled"] == float(t).hex()
                    for item, t in zip(epochs, expected_epochs, strict=True)), "native readback keys and scheduled words")
    require(row["boundary_labels"] == ["departure-ignition", "departure-cutoff", "arrival-ignition", "arrival-cutoff"],
            "four event labels")
    expected = [inputs["initial_mass_kg"]]
    rate = inputs["mass_rate_kg_s"]
    expect_d = expected[0] - rate*cmd[2]
    expected.extend((expect_d, expect_d, expected[0]-rate*(cmd[2]+cmd[5])))
    masses = saved._vector(row["boundary_masses_kg"], 4)
    require(all(inputs["dry_mass_kg"] < v <= expected[0] and abs(v-want) <= 1e-6
                for v, want in zip(masses, expected, strict=True))
            and masses[1].hex() == masses[2].hex()
            and masses[-1].hex() == saved._number(row["final_mass_kg"]).hex(), "independent propagated mass ledger")
    require(row["event_coverage"]["complete"] is True and row["event_coverage"]["checked_arc_count"] == 3,
            "complete sampled event evidence")
    return {**row, "phase_hex": phase.hex(), "target_si_hex": saved._hex(obs["target_state_si"])}


def _geometry(x: dict[str, Any], plan: dict[str, Any]) -> None:
    bundle = x["bundle"]
    inputs, model = bundle["inputs"], bundle["inputs"]["model"]
    base = [abs(v) for v in saved._words(model["h_hex"], 6)]
    base[1] = abs(saved._words([model["u16_hex"]], 1)[0])
    h = [float(Fraction(v)*factor) for v, factor in zip(base, orbit._SPAN_FACTORS, strict=True)]
    lo = [math.nextafter(float(Fraction(v)+Fraction(step)), math.inf)
          for v, step in zip(orbit.physical._LOWER, h, strict=True)]
    hi = [math.nextafter(float(Fraction(v)-Fraction(step)), -math.inf)
          for v, step in zip(orbit.physical._UPPER, h, strict=True)]
    lo = orbit._epoch_span_lower(inputs, h, lo, hi) + [-math.tau]
    hi.append(math.tau)
    incoming = saved._words(x["seed_q_hex"], 6) + [0.]
    center = orbit._continuation_start(incoming, lo, hi)
    zl, zu = saved._translated(lo, center, True), saved._translated(hi, center, False)
    initial = orbit._continuation_start([0.]*7, zl, zu)
    settings = plan["solver_settings"]
    require(settings["max_nfev"] == sys.maxsize, "actual platform-counter recipe")
    orbit.check_solver_recipe({**settings, "max_nfev": 18}, span=True, method=bundle["method"])
    require(equal(plan["h_hex"], saved._hex(h))
            and equal(plan["q_bounds"], {"lower_hex": saved._hex(lo), "upper_hex": saved._hex(hi)})
            and equal(plan["z_bounds"], {"lower_hex": saved._hex(zl), "upper_hex": saved._hex(zu)})
            and plan["incoming_q_hex"] == saved._hex(incoming) and plan["center_q_hex"] == saved._hex(center)
            and plan["initial_z_hex"] == saved._hex(initial)
            and plan["initial_q_hex"] == saved._hex(saved._map(center, initial)), "independent new fit domain")


def _matrix(payload: dict[str, Any], plan: dict[str, Any], get: Any) -> None:
    batch = get(payload["plan"], "jacobian-plan")
    center = get(payload["center"], "native-completed")
    obs = center["observation"]
    q = saved._words(obs["q_hex"])
    h = saved._words(plan["h_hex"], 6)
    require(equal(batch["center"], payload["center"]) and center["row"]["role"] == "objective"
            and batch["raw_z_hex"] == obs["raw_z_hex"] and batch["q_hex"] == obs["q_hex"], "genuine Jacobian center")
    matrix = [[0.]*7 for _ in range(6)]
    refs = payload["probe_refs"]
    require(len(refs) == 12 and len({ref["path"] for ref in refs}) == 12
            and len(batch["probe_plan"]) == 12, "twelve distinct Jacobian witnesses")
    for axis, step in enumerate(h):
        sides = []
        for j, (sign, direction) in enumerate((("+", 1), ("-", -1))):
            i = axis*2+j
            probe = get(refs[i], "native-completed")
            row, observed, declared = probe["row"], probe["observation"], batch["probe_plan"][i]
            expected = q.copy()
            expected[axis] = float(Fraction(q[axis])+direction*Fraction(step))
            delta = Fraction(expected[axis])-Fraction(q[axis])
            require(delta*direction > 0 and declared["offset_hex"] == float(delta).hex()
                    and row["role"] == "probe" and row["parent"] == center["row"]["id"]
                    and row["axis"] == declared["axis"] == axis and row["sign"] == declared["sign"] == sign
                    and observed["phase_hex"] == obs["phase_hex"]
                    and observed["q_hex"] == declared["q_hex"] == saved._hex(expected)
                    and row["controls_hex"] == declared["controls_hex"], "actual signed probe geometry")
            sides.append((expected[axis], row["final_state_si"]))
        (p, plus), (m, minus) = sides
        for k, (a, b, scale) in enumerate(zip(plus, minus, orbit._SCALES, strict=True)):
            matrix[k][axis] = float((Fraction(a)-Fraction(b))/((Fraction(p)-Fraction(m))*Fraction(scale)))
    for k, (derivative, scale) in enumerate(zip(obs["derivative_si_per_rad"], orbit._SCALES, strict=True)):
        matrix[k][6] = -derivative/scale
    require(equal(payload["matrix"], matrix)
            and equal(payload["matrix_hex"], [saved._hex(row) for row in matrix]), "independent actual-span matrix")


def verify(directory: Path) -> dict[str, Any]:
    """Reconstruct stage order and verdict from the native-attempt hash chain."""
    x, ihash = saved._read(directory/"input.json")
    state, _ = saved._read(directory/"result.json")
    require(state["schema"] == "ariadna-e31-result-v1" and state["scenario"] == "e31-dry450-fixed-geometry-v1"
            and state["input_sha256"] == ihash, "bound E31 receipt")
    plan = None
    if state["plan_sha256"] is not None:
        plan, pin = saved._read(directory/"plan.json")
        require(pin == state["plan_sha256"], "bound optimizer plan")
    bundle = x["bundle"]
    inputs, goal = bundle["inputs"], bundle["goal"]
    if plan is not None:
        _geometry(x, plan)
    chain = directory/"records"
    require(chain.is_dir() and not chain.is_symlink() and type(state["records"]) is int and state["records"] >= 0,
            "durable record inventory")
    records, kinds, counters = {}, Counter(), Counter()
    complete: dict[str, dict[str, Any]] = {}
    pending = None
    previous = None
    traces = []
    first = None
    signal = None
    for i, path in enumerate(sorted(chain.iterdir())):
        rel = f"records/{i:012d}.json"
        data, pin = saved._read(path)
        require(path == directory/rel and data["sequence"] == i and data["previous_sha256"] == previous
                and data["schema"] == "ariadna-continuous-shooting-record-v1" and data["kind"] in _KINDS,
                "immutable journal chain")
        previous = pin
        ref = {"path": rel, "sha256": pin}
        kind, payload = data["kind"], data["payload"]
        kinds[kind] += 1
        records[rel] = (ref, kind, payload)
        if kind in ("objective-request", "jacobian-plan", "callback-request", "optimizer-return"):
            require(signal is True and first is None, "solver events only after resolved prefit")
        if kind == "e31-response":
            require(kinds[kind] == 1 and len(traces) == 4 and first is None, "ordered intact four-row response")
            require(equal(payload["references"], traces)
                    and equal(audit.response([complete[r["path"]] for r in traces]), payload["decision"]),
                    "independently replayed strict response")
            signal = payload["decision"]["resolved"]
        if kind == "native-attempt":
            require(pending is None and first is None, "exclusive native dispatch")
            point = payload["point"]
            index = counters["native_evaluations"]
            if index < 4:
                role = _PREFIT[index]
                name = role.split("-")[0]
                require(point["role"] == role and point["parameters_hex"] == x[f"{name}_q_hex"]
                        and point["controls_hex"] == x[f"{name}_controls_hex"]
                        and payload["phase_hex"] == x["phase_hex"], "declared fixed seed/probe dispatch")
            else:
                require(signal is True, "no native fit or confirmation before resolved response")
            require(point["id"] == index and point["index"] == index, "ordered native identity")
            counters["native_evaluations"] += 1
            pending = ref, payload
        if kind in ("native-failed", "native-completed"):
            require(pending is not None and equal(payload["attempt"], pending[0]), "joined attempt disposition")
            attempt = pending[1]
            row = payload["row"]
            for field, cap in (("control_attempts", 1), ("attempted_arcs", 3), ("completed_arcs", 3)):
                value = row[field]
                require(type(value) is int and 0 <= value <= cap, "valid partial counters")
                counters[field] += value
            require(row["completed_arcs"] <= row["attempted_arcs"], "arc counters monotone")
            if kind == "native-completed":
                require(payload["error"] is None and row["outcome"] == "completed"
                        and (row["control_attempts"], row["attempted_arcs"], row["completed_arcs"]) == (1, 3, 3),
                        "complete sampled row")
                obs = payload["observation"]
                require(all(equal(obs[k], attempt[k]) for k in ("q_hex","raw_z_hex","phase0_hex","phase_hex","phase_rad")),
                        "exact dispatched coordinates and phase")
                view = _row(inputs, goal, attempt["point"], row, obs, x["phase_hex"])
                complete[rel] = view
                if row["role"] in _PREFIT:
                    traces.append(ref)
            else:
                require(type(payload["error"]) is str and payload["error"] and payload["observation"] is None,
                        "native first error preserved")
                first = first or payload["error"]
            pending = None
        if kind == "e31-failure":
            first = first or payload["first_error"]
            require(payload["first_error"] == first, "first failure unchanged")
    require(len(records) == state["records"] and previous == state["last_record_sha256"] and pending is None,
            "complete chain inventory")

    def get(ref: dict[str, str], kind: str) -> dict[str, Any]:
        r, k, p = records[ref["path"]]
        require(equal(r, ref) and k == kind, "immutable receipt reference")
        return p

    for _, kind, payload in records.values():
        if kind == "jacobian-completed":
            require(plan is not None, "bound Jacobian geometry")
            _matrix(payload, plan, get)

    response = state["response"]
    confirmation = None
    if response is not None:
        decision = get(response, "e31-response")
        require(decision["decision"]["resolved"] is signal, "bound independent response")
        if not decision["decision"]["resolved"]:
            require(counters["native_evaluations"] == 4 and not state["counters"]["solver_calls"],
                    "unresolved signal stops before fit")
    else:
        require(signal is None and (len(traces) < 4 or first is not None), "unfinished response cannot be counted")
        require(counters["native_evaluations"] <= 4 and not state["counters"]["solver_calls"], "no fit before response")
    if state["optimizer"] is not None:
        ret = get(state["optimizer"], "optimizer-return")
        raw, selected = ret["optimizer"], ret["selected"]
        require(type(raw["status"]) is int and (raw["success"] is (raw["status"] > 0))
                and raw["nfev"] == kinds["objective-request"] and raw["njev"] == kinds["jacobian-completed"],
                "literal optimizer status and counts")
        require(raw["status"] != 0 or raw["nfev"] == sys.maxsize, "actual platform-counter result")
        if state["selected"] is not None:
            require(plan is not None and equal(selected, state["selected"]), "genuine selection")
            witness = get(selected, "native-completed")
            obs = witness["observation"]
            q = saved._map(saved._words(plan["center_q_hex"]), saved._words(ret["raw_z_hex"]))
            require(witness["row"]["role"] == "objective" and ret["q_hex"] == obs["q_hex"] == saved._hex(q)
                    and raw["x_hex"] == obs["raw_z_hex"] == ret["raw_z_hex"]
                    and saved._hex(saved._vector(raw["fun"])) == saved._hex(obs["scaled_residual"]+[0.]),
                    "genuine optimizer return and positive-zero padding")

            def verified(key: str, role: str, parent: int) -> dict[str, Any] | None:
                ref = state["verification"].get(key)
                if ref is None:
                    return None
                payload = get(ref, "native-completed")
                require(payload["row"]["role"] == role and payload["row"]["parent"] == parent
                        and payload["observation"]["q_hex"] == ret["q_hex"], "same returned physical command")
                return complete[ref["path"]]

            row = complete[selected["path"]]
            repeat = verified("repeat", "returned-repeat", row["id"])
            tighter = verified("tighter", "returned-tighter", repeat["id"] if repeat is not None else -1)
            confirmation = audit.confirmation(row, repeat, tighter)
            require(equal(confirmation, state["confirmation"]), "independently replayed confirmation")
    counters.update({"objective_requests": kinds["objective-request"], "jacobians": kinds["jacobian-completed"],
                     "callbacks": kinds["callback-request"]})
    claimed = state["counters"]
    require(all(type(claimed[k]) is int and claimed[k] == counters[k]
                for k in ("native_evaluations", "control_attempts", "attempted_arcs", "completed_arcs",
                          "objective_requests", "jacobians", "callbacks")), "exact replayed totals")
    require(type(claimed["solver_calls"]) is int and claimed["solver_calls"] in (0, 1)
            and (claimed["solver_calls"] == 1 or not kinds["optimizer-return"] and not counters["objective_requests"]),
            "one solver invocation at most")
    complete_process = state["status"] == "completed"
    require(complete_process == (first is None and state["final_resources_verified"] is True)
            and state["first_error"] == first, "process integrity distinct from science")
    require(state["confirmed_closure"] is bool(complete_process and confirmation and confirmation["confirmed_closure"])
            and all(state[k] is False for k in ("model_adopted", "scientific_acceptance", "continuous_safety_verified")),
            "no unsupported closure or scientific promotion")
    return {"schema": "ariadna-e31-audit-v1", "passed": True, "complete_process": complete_process,
            "checked_rows": len(complete), "checked_records": len(records),
            "first_error": first, "confirmed_closure": state["confirmed_closure"]}
