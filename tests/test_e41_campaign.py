"""Analytic injected E41 campaigns and independent offline controller replay."""

from collections.abc import Callable, Iterable
from copy import deepcopy
import math
from pathlib import Path
from typing import Any

import pytest
from scipy import optimize

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import CaseData, digest, words
from space_nav.research_e37.inputs import read
from space_nav.research_e38.__main__ import write
from space_nav.research_e40.anchor import seam
from space_nav.research_e41 import campaign, numerics
from space_nav.research_e41.storage import trial_at


class ArtificialObservations:
    """Six independent linear response axes with physical-word observations."""

    def __init__(self, root: Path, bundle: CaseData, base: CaseData) -> None:
        self.root, self.bundle, self.base = root, bundle, base
        self.initial = tuple(float.fromhex(v) for v in bundle["center_hex"])
        self.records: dict[str, CaseData] = {}
        self.keys: dict[str, str] = {}
        self.profile_admitted = True
        self.t3_open = False
        self.t3_eligible = True
        self.t3_reserve = 100.0
        self.confirmed = True
        self.candidate_mode: str | None = None
        self.on_observe: Callable[[str, list[str], str], None] | None = None
        self.confirmations = 0
        self.intercepts = (30.0, 0.0, 0.0, 30.0, 0.0, 0.0)
        self.response: Callable[[tuple[float, ...]], tuple[float, ...]] | None = None

    def normalized(self, raw: list[str]) -> tuple[float, ...]:
        return tuple(
            (float.fromhex(v) - x) / d
            for v, x, d in zip(raw, self.initial, numerics.D, strict=True)
        )

    def observe(
        self, raw: list[str], role: str, frozen: list[str] | None = None
    ) -> str:
        trial = trial_at(raw, self.bundle["anchor"], self.base)
        assert trial is not None
        key = digest({"trial": trial.record(), "role": role, "frozen": frozen})
        if key in self.keys:
            return self.keys[key]
        ref = f"case-{len(self.records):08d}"
        z = self.normalized(raw)
        values = (
            self.response(z)
            if self.response is not None
            else tuple(b + 10.0 * z[i] for i, b in enumerate(self.intercepts))
        )
        candidate = max(map(abs, z)) > 0.3 and role == "T2"
        status = (
            "blocked"
            if candidate and self.candidate_mode == "native-refused"
            else "complete"
        )
        if candidate and self.candidate_mode == "non-improvement":
            values = self.intercepts
        if role == "T3" and self.t3_open:
            values = (2.0, 0.0, 0.0, 2.0, 0.0, 0.0)
        physical = tuple(
            v * numerics.PROFILE_GATES[i // 3] for i, v in enumerate(values)
        )
        left, right = words((*physical, 1000.0)), words((0.0,) * 6 + (1000.0,))
        row = {
            "status": status,
            "attempted_arcs": 4 if status == "complete" else 1,
            "eligible": self.t3_eligible if role == "T3" else True,
            "epoch": trial.epochs[3].hex(),
            "trial": trial.record(),
            "left_state_hex": left,
            "right_state_hex": right,
            "cutoff": frozen or words((0.0,) * 6 + (900.0,)),
            "cutoff_reserve_kg": self.t3_reserve if role == "T3" else 100.0,
            "residual": seam(left, right),
        }
        self.records[ref] = {
            "raw": list(raw),
            "role": role,
            "frozen": frozen,
            "row": row,
            "reused": role == "T2" and raw == self.bundle["center_hex"],
        }
        self.keys[key] = ref
        if self.on_observe is not None:
            self.on_observe(ref, raw, role)
        return ref

    def checked(
        self, ref: str, raw: list[str], role: str, frozen: list[str] | None = None
    ) -> CaseData:
        record = self.records[ref]
        assert (
            record["raw"] == raw
            and record["role"] == role
            and record["frozen"] == frozen
        )
        return self.row(ref)

    def row(self, ref: str) -> CaseData:
        return deepcopy(self.records[ref]["row"])

    def evidence(self, refs: Iterable[str]) -> dict[str, str]:
        return {ref: digest(self.records[ref]) for ref in sorted(set(refs))}

    def profiles(self, t2: str, t3: str) -> CaseData:
        zero = {"position_m": 0.0, "speed_m_s": 0.0}
        return {
            "admitted": self.profile_admitted,
            "profile_anchor": {
                "states": {"T2": self.row(t2)},
                "left_profile_spread": zero,
                "right_profile_spread": zero,
            },
        }

    def confirm(self, t2: str, t3: str) -> None:
        assert campaign.closed(self.row(t2)) and campaign.closed(self.row(t3))
        self.confirmations += 1
        (self.root / "confirmation").mkdir()

    def confirmation(self, t2: str, t3: str) -> CaseData:
        assert self.confirmations == 1
        return {
            "confirmed": self.confirmed,
            "attempted_arcs": 2,
            "reused_native_arcs": 6,
        }

    def references(self) -> set[str]:
        return set(self.records)

    def new_pair_native_arcs(self, refs: Iterable[str]) -> int:
        return sum(
            self.records[ref]["row"]["attempted_arcs"]
            for ref in refs
            if not self.records[ref]["reused"]
        )


@pytest.fixture
def setup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, CaseData, CaseData, ArtificialObservations]:
    controls = (0.0, 0.0, 20.0, 0.0, 0.0, 20.0, 0.0)
    center = words(controls)
    anchor = {
        "controls_and_phase_hex": center,
        "epochs_tdb_s_hex": words((0.0, 20.0, 100.0, 180.0, 200.0)),
    }
    base = {
        "seed": {
            "initial_mass_kg_hex": (2000.0).hex(),
            "dry_mass_kg_hex": (500.0).hex(),
        },
        "mass_rate": (0.1).hex(),
    }
    bundle = {"center_hex": center, "anchor": anchor}
    store = ArtificialObservations(tmp_path, bundle, base)

    def analytic_optimum(
        fun: Callable[..., float], x: Any, **kwargs: Any
    ) -> optimize.OptimizeResult:
        # The six independent residuals have identical response coefficient.
        # Their exact unconstrained displacement is recovered from the gradient
        # at zero and the diagonal curvature, then clipped to the trust box.
        jac = kwargs["jac"]
        g0 = jac(tuple(0.0 for _ in x))
        optimum = []
        for i in range(len(x)):
            unit = tuple(1.0 if j == i else 0.0 for j in range(len(x)))
            curvature = jac(unit)[i] - g0[i]
            target = -g0[i] / curvature if curvature else 0.0
            lo, hi = kwargs["bounds"][i]
            optimum.append(max(lo, min(hi, target)))
        selected = tuple(optimum)
        return optimize.OptimizeResult(
            x=selected,
            jac=jac(selected),
            fun=fun(selected),
            success=True,
            status=0,
            message="analytic fixture optimum",
            nit=1,
            nfev=1,
            njev=1,
        )

    monkeypatch.setattr(optimize, "minimize", analytic_optimum)
    return tmp_path, bundle, base, store


def gate_for(
    root: Path,
    bundle: CaseData,
    base: CaseData,
    store: ArtificialObservations,
    hook: Callable[[str, Path, Path | None, CaseData], None] | None = None,
) -> campaign.Gate:
    def gate(mode: str, node: Path, attempt: Path | None) -> CaseData:
        if mode == "_profile":
            verdict = campaign.profile_review(node, store)
            destination = node / "profile-audit.json"
        elif mode == "_confirmation":
            info = read(node / "node.json")
            verdict = store.confirmation(info["t2"], info["t3"])
            destination = node / "confirmation-audit.json"
        else:
            assert attempt is not None
            retained = read(attempt / "gate.json") if mode == "_prediction" else None
            verdict = campaign.response_gate(
                node, attempt, bundle, base, store, retained=retained
            )
            destination = attempt / (
                "prediction-audit.json" if mode == "_prediction" else "gate.json"
            )
        write(destination, verdict)
        for suffix in ("out", "err"):
            (destination.parent / f"{mode}.{suffix}").write_bytes(b"")
        if hook is not None:
            hook(mode, node, attempt, verdict)
        return verdict

    return gate


def independent_audit(
    root: Path,
    bundle: CaseData,
    base: CaseData,
    store: ArtificialObservations,
    monkeypatch: pytest.MonkeyPatch,
) -> CaseData:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("offline campaign audit invoked an optimizer")

    monkeypatch.setattr(optimize, "minimize", forbidden)
    return campaign.audit(root, bundle, base, store)


def test_accepted_corrections_recenter_grow_close_and_confirm(
    setup: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, bundle, base, store = setup
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    assert (
        result["outcome"] == "numerical-orbit-closed" and result["accepted_steps"] == 2
    )
    assert store.confirmations == 1
    nodes = sorted((root / "nodes").iterdir())
    assert [float.fromhex(read(n / "node.json")["radius_hex"]) for n in nodes] == [
        1.0,
        2.0,
        4.0,
    ]
    assert not (nodes[-1] / "plan.json").exists()
    assert (
        read(nodes[1] / "node.json")["t2"]
        == read(nodes[0] / "result.json")["candidate"]
    )
    audit = independent_audit(*setup, monkeypatch)
    assert (
        audit["new_confirmation_native_arcs"] == 2
        and audit["reused_confirmation_native_arcs"] == 6
    )
    assert audit["new_native_arcs"] == audit["new_pair_native_arcs"] + 2
    assert audit["accepted_steps"] == result["accepted_steps"]


@pytest.mark.parametrize(
    "where",
    ["start", "before-probe", "before-attempt", "before-trial", "inner-attempt"],
)
def test_cancellation_retains_replayable_partial_work(
    setup: tuple, monkeypatch: pytest.MonkeyPatch, where: str
) -> None:
    root, bundle, base, store = setup
    if where == "start":
        (root / "cancel.request").touch()
    elif where == "before-attempt":

        def stop_after_stencil(ref: str, raw: list[str], role: str) -> None:
            if role == "T2" and len(store.records) == 30:
                (root / "cancel.request").touch()

        store.on_observe = stop_after_stencil
    elif where == "inner-attempt":
        store.candidate_mode = "non-improvement"

        def stop_after_trial(ref: str, raw: list[str], role: str) -> None:
            if max(map(abs, store.normalized(raw))) > 0.3:
                (root / "cancel.request").touch()

        store.on_observe = stop_after_trial

    def hook(mode: str, node: Path, attempt: Path | None, verdict: CaseData) -> None:
        if (mode == "_profile" and where == "before-probe") or (
            mode == "_prediction" and where == "before-trial"
        ):
            (root / "cancel.request").touch()

    result = campaign.drive(root, bundle, base, store, gate_for(*setup, hook=hook))
    assert result["outcome"] == "cancelled" and result["accepted_steps"] == 0
    assert independent_audit(*setup, monkeypatch)["outcome"] == "cancelled"


@pytest.mark.parametrize(
    "refusal", ["profile", "T3-open", "T3-ineligible", "T3-reserve", "confirmation"]
)
def test_profile_and_physical_closure_refusals_do_not_measure_a_response(
    setup: tuple, monkeypatch: pytest.MonkeyPatch, refusal: str
) -> None:
    root, bundle, base, store = setup
    store.intercepts = (0.0,) * 6
    store.profile_admitted = refusal != "profile"
    store.t3_open = refusal == "T3-open"
    store.t3_eligible = refusal != "T3-ineligible"
    store.t3_reserve = 0.0 if refusal == "T3-reserve" else 100.0
    store.confirmed = refusal != "confirmation"
    expected = {
        "profile": "profile-refused",
        "T3-open": "profile-dependent-seam-refused",
        "T3-ineligible": "physical-center-refused",
        "T3-reserve": "physical-center-refused",
        "confirmation": "forward-confirmation-refused",
    }[refusal]
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    assert result["outcome"] == expected and len(store.records) == 2
    assert not (root / "nodes/node-00000000/plan.json").exists()
    assert store.confirmations == (1 if refusal == "confirmation" else 0)
    assert independent_audit(*setup, monkeypatch)["outcome"] == expected


def test_native_refusal_stops_without_another_trial(
    setup: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, bundle, base, store = setup
    store.candidate_mode = "native-refused"
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    assert result["outcome"] == "native-refused" and result["accepted_steps"] == 0
    assert len(list((root / "nodes/node-00000000/attempts").iterdir())) == 1
    assert independent_audit(*setup, monkeypatch)["outcome"] == "native-refused"


@pytest.mark.parametrize(
    "tamper",
    ["decision", "gate", "profile", "center", "extra-observation", "extra-artifact"],
)
def test_offline_replay_rejects_tampering_and_unaccounted_work(
    setup: tuple, monkeypatch: pytest.MonkeyPatch, tamper: str
) -> None:
    root, bundle, base, store = setup
    campaign.drive(root, bundle, base, store, gate_for(*setup))
    node = root / "nodes/node-00000000"
    if tamper == "extra-observation":
        raw = list(bundle["center_hex"])
        raw[6] = (0.01).hex()
        store.observe(raw, "T2")
    elif tamper == "extra-artifact":
        (node / "ignored.json").write_bytes(b"{}\n")
    else:
        path = {
            "decision": node / "attempts/attempt-00000000/decision.json",
            "gate": node / "attempts/attempt-00000000/gate.json",
            "profile": node / "profile-audit.json",
            "center": node / "node.json",
        }[tamper]
        record = read(path)
        if tamper == "decision":
            record["transition"]["radius_hex"] = (8.0).hex()
        elif tamper == "gate":
            record["proposal"]["fine_reductions"][0] += 1.0
        elif tamper == "profile":
            record["profile"]["admitted"] = False
        else:
            record["center_hex"][0] = (0.1).hex()
        path.write_bytes(encode(record))
    with pytest.raises((ValueError, AssertionError)):
        independent_audit(*setup, monkeypatch)


def test_completed_nonimprovement_contracts_at_the_same_center(
    setup: tuple,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, bundle, base, store = setup
    store.candidate_mode = "non-improvement"

    def restore_after_first_trial(ref: str, raw: list[str], role: str) -> None:
        if max(map(abs, store.normalized(raw))) > 0.3:
            store.candidate_mode = None

    store.on_observe = restore_after_first_trial
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    node = root / "nodes/node-00000000"
    first = read(node / "attempts/attempt-00000000/decision.json")
    second = read(node / "attempts/attempt-00000001/decision.json")
    assert first["result"]["confirmed"] is False
    assert first["transition"]["radius_hex"] == (0.5).hex()
    assert second["result"]["confirmed"] is True
    assert read(node / "node.json")["center_hex"] == bundle["center_hex"]
    assert read(node / "result.json")["candidate"] == second["candidate"]
    assert result["outcome"] == "numerical-orbit-closed"
    assert independent_audit(*setup, monkeypatch)["outcome"] == result["outcome"]


def test_first_stencil_native_refusal_retains_the_failed_observation(
    setup: tuple,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, bundle, base, store = setup

    def refuse_first_probe(ref: str, raw: list[str], role: str) -> None:
        if role == "T2" and raw != bundle["center_hex"]:
            store.records[ref]["row"]["status"] = "tnw-refused"
            store.records[ref]["row"]["attempted_arcs"] = 1

    store.on_observe = refuse_first_probe
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    assert result["outcome"] == "native-refused" and len(store.records) == 3
    assert not (root / "nodes/node-00000000/attempts").exists()
    assert independent_audit(*setup, monkeypatch)["new_pair_native_arcs"] == 5


def test_an_accepted_step_is_counted_when_the_next_radius_stops(
    setup: tuple,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, bundle, base, store = setup

    def stopped_radius(
        radius: float, proposal: CaseData, result: CaseData, domain: numerics.Domain
    ) -> CaseData:
        assert result["confirmed"]
        return {
            "radius": radius,
            "radius_hex": radius.hex(),
            "changed": False,
            "action": "stop",
            "reason": "represented-radius-collapse",
        }

    monkeypatch.setattr(campaign, "next_radius", stopped_radius)
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    assert result["outcome"] == "represented-radius-collapse"
    assert result["accepted_steps"] == 1 and result["last_accepted"] is not None
    assert result["last_center_hex"] != bundle["center_hex"]
    assert independent_audit(*setup, monkeypatch)["accepted_steps"] == 1


def test_known_smooth_nonlinear_two_block_oracle_reaches_closure(
    setup: tuple,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, bundle, base, store = setup

    def quadratic(z: tuple[float, ...]) -> tuple[float, ...]:
        # Independent exact polynomial in each open state block. Its selected
        # continuous root is (-10 + sqrt(52))/2 on the monotone interval [-2,0].
        return tuple(
            12.0 + 10.0 * z[i] + z[i] ** 2 if i in (0, 3) else 10.0 * z[i]
            for i in range(6)
        )

    store.response = quadratic
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    assert result["outcome"] == "numerical-orbit-closed"
    assert result["accepted_steps"] == 2
    final = store.normalized(result["last_center_hex"])
    selected_root = (-10.0 + math.sqrt(52.0)) / 2.0
    # The initial radius clips the first correction at -1; the fresh tangent
    # then gives -1 - 3/8. This independently predicts both accepted centers.
    assert final[0] == pytest.approx(-1.375, abs=1e-13)
    assert final[3] == pytest.approx(-1.375, abs=1e-13)
    assert abs(final[0] - selected_root) < 0.02
    assert abs(final[3] - selected_root) < 0.02
    assert quadratic(final)[0] == pytest.approx(0.140625, abs=1e-12)
    assert quadratic(final)[3] == pytest.approx(0.140625, abs=1e-12)
    assert store.row(result["last_accepted"])["residual"]["position_m"] < 10.0
    assert store.row(result["last_accepted"])["residual"]["speed_m_s"] < 0.0001
    assert independent_audit(*setup, monkeypatch)["orbit_closure"] is True


@pytest.mark.parametrize("timing", ["T3", "profile"])
def test_closed_center_cancellation_prevents_forward_confirmation(
    setup: tuple,
    monkeypatch: pytest.MonkeyPatch,
    timing: str,
) -> None:
    root, bundle, base, store = setup
    store.intercepts = (0.0,) * 6

    def cancel_during_t3(ref: str, raw: list[str], role: str) -> None:
        if timing == "T3" and role == "T3":
            (root / "cancel.request").touch()

    store.on_observe = cancel_during_t3

    def cancel_after_profile(
        mode: str, node: Path, attempt: Path | None, verdict: CaseData
    ) -> None:
        if timing == "profile" and mode == "_profile":
            (root / "cancel.request").touch()

    result = campaign.drive(
        root, bundle, base, store, gate_for(*setup, hook=cancel_after_profile)
    )
    assert result["outcome"] == "cancelled" and store.confirmations == 0
    assert len(store.records) == 2 and not (root / "confirmation").exists()
    assert independent_audit(*setup, monkeypatch)["outcome"] == "cancelled"


def test_cancellation_after_planning_retains_an_empty_stencil(
    setup: tuple,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, bundle, base, store = setup
    original = campaign.plan_record

    def planned_then_cancelled(domain: numerics.Domain) -> CaseData:
        plan = original(domain)
        (root / "cancel.request").touch()
        return plan

    monkeypatch.setattr(campaign, "plan_record", planned_then_cancelled)
    result = campaign.drive(root, bundle, base, store, gate_for(*setup))
    assert result["outcome"] == "cancelled"
    assert read(root / "nodes/node-00000000/stencil.json") == {"refs": []}
    assert independent_audit(*setup, monkeypatch)["outcome"] == "cancelled"
