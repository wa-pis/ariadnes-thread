"""Offline E37 evidence audit. It never evaluates forces or runs a native arc."""

from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

from .inputs import ARCS, BOUNDARIES, ORIGIN_SLOTS, PROFILES, ROLES, SETTINGS, read, require
from ..research_e31.tnw_refusal_contract import encode
from ..research_e33.audit import _check_native_manifest, _under
from ..research_e33.tnw_audit import _admitted_frame, audit_witness
from ..research_e36.audit import _elliptic_fg
from ..research_e36.trial import CaseData, decode, digest, words
from ..research_orbit_audit import _binary_target, check_initializer
from ..research_precision_profiles import get_profile


def verify_inputs(bundle: CaseData, saved: CaseData, original: CaseData, qualification: str) -> None:
    """Verify archived identity, pinned resources and the analytic reference independently."""
    seed = bundle["seed"]
    require(bundle["saved"] == saved, "admitted saved inputs differ")
    changed = {"resources", "resources_sha256"}
    require({k: v for k, v in seed.items() if k not in changed}
            == {k: v for k, v in original.items() if k not in changed}, "retained seed differs")
    allowed = {"source_sha256", "qualification_sha256"}
    require({k: v for k, v in seed["resources"].items() if k not in allowed}
            == {k: v for k, v in original["resources"].items() if k not in allowed}, "retained physical resources differ")
    _check_native_manifest(seed, bundle["manifest"], qualification)
    t0, _, _, pre, post = decode(saved["epochs"], 5)
    ref = saved["reference"]
    initial = decode(ref["initial_heliocentric_si_hex"], 6)
    mu = float.fromhex(ref["solar_gm_m3_s2_hex"])
    require(set(bundle["ideal_m2"]) == {"arrival-ignition", "arrival-cutoff"}, "M2 reference must cover Mars epochs")
    for key, epoch in (("arrival-ignition", pre), ("arrival-cutoff", post)):
        item = bundle["ideal_m2"][key]
        sun, local = (decode(item[k], 6) for k in ("sun", "local"))
        rebuilt = _elliptic_fg(initial, epoch - t0, mu)
        require(item["state"] == words(tuple(a + b for a, b in zip(sun, local, strict=True)))
                and math.dist(local[:3], rebuilt[:3]) <= 1e-3 and math.dist(local[3:], rebuilt[3:]) <= 1e-6,
                "independent same-epoch M2 reference differs")


def _sample(sample: CaseData, radii: dict[str, float], dry: float) -> str | None:
    xyz = decode(sample["vehicle"], 7)
    positions = sample["positions"]
    require(set(positions) == set(radii) and sample["moon"][:3] == positions["Moon"]
            and sample["mars"][:3] == positions["Mars"], "sample frame/body operands differ")
    decode(sample["moon"], 6)
    decode(sample["mars"], 6)
    if xyz[-1] <= dry:
        return "rejected-dry-mass"
    return next((f"rejected-impact:{body}" for body in radii
                 if math.dist(xyz[:3], decode(positions[body], 3)) <= radii[body]), None)


def _capture(row: CaseData, arcs: list[CaseData], bundle: CaseData, path: Path) -> None:
    seed, saved = bundle["seed"], bundle["saved"]
    custody = row["capture"]
    admissions, first = custody["admissions"], custody["first_error"]
    err = row["error"]
    require((first is None) == (err is None) and custody["status"] != "capture-error",
            "missing first failure or uncustodied TNW witness")
    if err is not None:
        require(first["causes"][0] == {k: err[k] for k in ("type", "message")}
                and first["arc"] == arcs[-1]["name"] == err["stage"]
                and first["profile"] == row["profile"] and first["native_arc_started"] is arcs[-1]["attempted"],
                "first-error scope or text differs")
    scope: list[int] = []
    for admission in admissions:
        index = 0 if admission["arc"] == "departure-burn" else 3
        require(index < len(arcs) and (not scope or index > scope[-1])
                and admission["arc"] == ARCS[index], "TNW admission order/scope")
        scope.append(index)
        binding = admission["binding"]
        _admitted_frame(admission)
        require(admission["schema"] == "ariadna-e33-tnw-admission-v2"
                and admission["profile"] == row["profile"]
                and admission["candidate_id"] == seed["candidate_id"]
                and admission["inputs_sha256"] == digest(seed)
                and admission["command_sha256"] == digest(saved["controls_hex"])
                and binding["qualification_sha256"] == seed["resources"]["qualification_sha256"]
                and binding["epoch_tdb_s_hex"] == saved["epochs"][index]
                and binding["initial_ssb_si_hex"] == arcs[index]["entry"][:6], "TNW binding drift")
        if arcs[index]["history"]:
            central = arcs[index]["history"][0]["moon" if index == 0 else "mars"]
            require(binding["central_reference_si_hex"] == central, "TNW geometric center differs from guard")
    require(all(i in scope for i in (0, 3) if i < len(arcs) and arcs[i]["complete"]),
            "completed burn has no startup attestation")
    if row["status"] == "tnw-refused":
        require(custody["status"] == "captured" and first["native_arc_started"] is True
                and scope[-1] == len(arcs) - 1, "TNW witness outside failing native arc")
        check = audit_witness(path.read_bytes(), expected_sha256=custody["sidecar_sha256"],
                              expected_admission=admissions[-1])
        require(check["status"] == "reproduced" and first["basis_refusal"] == {
            **check["first_refusal"], "profile": row["profile"], "arc": first["arc"],
            "callback_ordinal": check["invocation"]["callback_ordinal"],
        }, "TNW witness does not reproduce original refusal")
    else:
        require(not path.exists() and custody["sidecar_sha256"] is None
                and custody["status"] == ("armed" if scope else "not-reached"), "unexpected TNW witness or status")


def assess(row: CaseData, arcs: list[CaseData], bundle: CaseData, role: str, witness: Path, *,
           approach_only: bool = False, stop_after_day: bool = False) -> CaseData:
    """Rebuild exact native histories, boundaries, safety and mass from retained operands."""
    require(type(stop_after_day) is bool and (not stop_after_day or approach_only),
            "day-only assessment requires approach-only mode")
    profile = PROFILES[ROLES.index(role)]
    saved, seed = bundle["saved"], bundle["seed"]
    require(row["profile"] == profile and 1 <= row["arc_records"] == len(arcs) <= 4
            and row["attempted_arcs"] == sum(a["attempted"] for a in arcs), "role or arc accounting")
    dry = float.fromhex(seed["dry_mass_kg_hex"])
    rate = float.fromhex(seed["thrust_n_hex"]) / (9.80665 * float.fromhex(seed["isp_s_hex"]))
    radii = {s["body"]: s["guard_radius_m"] for s in bundle["manifest"]["forces"]["collision"]["surfaces"]}
    labels = saved["epochs"]
    entry = seed["initial_state_si_hex"] + [seed["initial_mass_kg_hex"]]
    states = [{"epoch": {"actual": labels[0], "scheduled": labels[0]}, "state": entry}]
    for i, arc in enumerate(arcs):
        at, end = map(float.fromhex, labels[i:i + 2])
        require(arc["name"] == ARCS[i] and arc["settings"] == get_profile(profile).settings_for(SETTINGS[i])
                and arc["entry"] == entry and arc["checks"] >= len(arc["history"]), "arc order/settings/checkpoint carry")
        history = arc["history"]
        samples = [*history, *arc["termination_samples"]]
        if arc["last_admissible"] is not None:
            samples.append(arc["last_admissible"])
        require(all(at <= float.fromhex(s["epoch"]) <= end and _sample(s, radii, dry) is None for s in samples),
                "invalid admitted samples")
        require([float.fromhex(s["epoch"]) for s in history] == sorted(float.fromhex(s["epoch"]) for s in history)
                and all(s["kind"] == "history" for s in history), "accepted native history order")
        rejected = arc["first_rejected"]
        if rejected is not None:
            require(at <= float.fromhex(rejected["epoch"]) <= end and not arc["complete"]
                    and _sample(rejected, radii, dry) == rejected["reason"], "first physical refusal differs")
        if not arc["complete"]:
            require(i == len(arcs) - 1 and arc["end"] is None, "later arc after incomplete arc")
            break
        require(arc["attempted"] and len(arc["origin"]) == 1 and bool(history), "unattested arc completion")
        e0, e1 = [{"actual": t, "scheduled": t} for t in labels[i:i + 2]]
        require(arc["native_epochs"] == [e0, e1] and states[-1]["epoch"] == e0
                and history[0]["epoch"] == labels[i] and history[-1]["epoch"] == labels[i + 1]
                and history[0]["vehicle"] == entry and history[-1]["vehicle"] == arc["end"]
                and arc["last_admissible"] == history[-1],
                "native coepoch or physical boundary differs")
        origin, = arc["origin"]
        zero = 0.0.hex()
        require(origin["arc"] == SETTINGS[i] and origin["origin_position_m_hex"] == entry[:3]
                and origin["origin_name"] == f"AriadnaResearchOrigin{ORIGIN_SLOTS[i]}"
                and origin["initial_local_state_si_hex"] == [zero] * 3 + entry[3:]
                and origin["initial_epoch_tdb_s_hex"] == labels[i]
                and origin["terminal_epoch_tdb_s_hex"] == labels[i + 1], "stationary native origin differs")
        terminal = decode(origin["terminal_local_state_si_hex"], 7)
        center = decode(entry[:3], 3)
        restored = tuple(x + y for x, y in zip(center, terminal[:3], strict=True)) + terminal[3:]
        require(words(restored) == arc["end"], "one SSB add-back differs")
        mass = float.fromhex(entry[-1])
        if i in (1, 2):
            require(all(s["vehicle"][-1] == entry[-1] for s in history), "coast mass drift")
        else:
            used = rate * (end - at)
            require(abs(mass - restored[-1] - used) <= max(1e-8, 1e-11 * used), "powered mass law")
            if i == 3:
                require(mass - used > dry, "arrival mass gate")
        entry = arc["end"]
        states.append({"epoch": e1, "state": entry})
    reached = len(states) - 1
    compare = None if approach_only else all(
        state["epoch"] == expected_epoch and state["state"] == expected_state
        for state, expected_epoch, expected_state in zip(
            states[:3], saved["prefix"][role]["epochs"], saved["prefix"][role]["states"],
        )
    )
    require(approach_only or compare or (row["status"] == "blocked" and len(arcs) == 2 and reached == 2
                        and "E36 native checkpoint differs" in row["error"]["message"]), "E36 checkpoint escaped")
    status = row["status"]
    require(status in ("complete", "blocked", "tnw-refused", "guard-refused")
            and (row["error"] is None) == (status == "complete")
            and (status != "complete" or reached == (2 if stop_after_day else 3 if approach_only else 4))
            and len(arcs) <= (2 if stop_after_day else 3 if approach_only else 4)
            and (status != "guard-refused" or arcs[-1]["first_rejected"] is not None), "profile disposition")
    _capture(row, arcs, bundle, witness)
    return {"status": status, "states": states if reached else [], "E36_exact_match": compare if reached >= 2 else None,
            "attempted_arcs": row["attempted_arcs"], "error": row["error"], "capture": row["capture"]["status"]}


def read_role(path: Path, bundle: CaseData, role: str, *, approach_only: bool = False) -> tuple[CaseData, list[CaseData]]:
    row = read(path / "profile.json")
    arcs = []
    requires = {f"arc-{i}.json.gz" for i in range(row["arc_records"])}
    require({p.name for p in path.glob("arc-*.json.gz")} == requires, "unaccounted raw arc files")
    for name in sorted(requires):
        raw = gzip.decompress((path / name).read_bytes())
        arc = json.loads(raw)
        require(encode(arc) == raw, "noncanonical arc")
        arcs.append(arc)
    return assess(row, arcs, bundle, role, path / "tnw-refusal.json", approach_only=approach_only), arcs


def phase_target(record: CaseData, bundle: CaseData, t2: CaseData) -> tuple[float, ...] | None:
    if t2["status"] != "complete":
        require(record == {"trace": None, "target": None, "error": None}, "phase selection escaped T2 refusal")
        return None
    goal = bundle["seed"]["goal"]
    endpoint = decode(t2["states"][-1]["state"], 7)[:6]
    trace = record["trace"]
    check_initializer(goal, list(endpoint), trace)
    if trace["status"] != "completed":
        require(record["target"] is None and record["error"] is not None, "target retained despite initializer failure")
        return None
    target, _ = _binary_target(goal, trace["selected_phase_rad"])
    require(record["target"] == words(tuple(target)) and record["error"] is None, "common closure target differs")
    return tuple(target)


def differences(a: tuple[float, ...], b: tuple[float, ...]) -> dict[str, float]:
    return {"position_m": math.dist(a[:3], b[:3]), "speed_m_s": math.dist(a[3:6], b[3:6])}


def paired(t2: CaseData, t3: CaseData) -> list[CaseData]:
    checks = []
    for label, x, y in zip(BOUNDARIES, t2["states"], t3["states"]):
        require(x["epoch"] == y["epoch"], "common boundary native epoch differs")
        a, b = (decode(v["state"], 7) for v in (x, y))
        checks.append({"boundary": label, "epoch": x["epoch"], **differences(a, b),
                       "mass_kg": abs(a[-1] - b[-1]), "pass": _under(a[:3], b[:3], 10.0)
                       and _under(a[3:6], b[3:6], 1e-4) and _under(a[6:], b[6:], 1e-6)})
    return checks
