"""Exercise the actual E31 native admission seam with artificial evaluator dependencies."""

from __future__ import annotations
from contextlib import nullcontext
from copy import deepcopy
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import time
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import research_propagation as propagation
from space_nav import research_sensitivity_native as shared
from space_nav.models import ImpulsiveTransferCandidate, TrajectoryBoundaryState
from space_nav.research_e31.native import prepare
from space_nav.research_precision_profiles import get_profile
from test_research_sensitivity_native import _environment, _inputs

_PROFILES = {
    "nominal": "precision-fixed-origin-rkdp87-t2-v1",
    "tighter": "precision-fixed-origin-rkdp87-t3-v1",
}


@dataclass(frozen=True)
class Spacecraft:
    initial_mass_kg: float
    dry_mass_kg: float


@dataclass(frozen=True)
class Limits:
    random_seed: int


@dataclass(frozen=True)
class Scenario:
    spacecraft: Spacecraft
    limits: Limits

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Time:
    value: Fraction

    def __init__(self, value: float | Fraction) -> None:
        object.__setattr__(self, "value", Fraction(value))

    def __sub__(self, other: "Time") -> "Time":
        return Time(self.value - other.value)

    def to_float(self) -> float:
        return float(self.value)


def test_native_exact_final_label_alias() -> None:
    epoch = float(1_000_000_000)
    assert propagation._exact_native_epoch_receipt(Time(epoch), epoch) == {
        "actual": epoch.hex(), "scheduled": epoch.hex(),
    }
    aliased = Time(Fraction(epoch) + Fraction(1, 2**30))
    assert aliased.to_float() == epoch
    with pytest.raises(ValueError, match="native boundary differs"):
        propagation._exact_native_epoch_receipt(aliased, epoch)


def _variant_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> tuple[dict[str, Any], list[str], Path]:
    retained = _inputs(tmp_path)
    dry_old, m0 = 500.0, 2000.0
    retained.update(initial_mass_kg=m0, dry_mass_kg=dry_old, maximum_burn_s=(m0-dry_old)/retained["mass_rate_kg_s"])
    assert retained["context"]["candidate"] is retained["native"]["prior"]["candidate"]
    retained["context"]["candidate"]["candidate_id"] = "d0001-t0035"
    old = Scenario(Spacecraft(m0, dry_old), Limits(42))
    prior = retained["native"]["prior"]
    prior["scenario"] = old.to_dict()
    sources = prior["source_sha256"]
    repo = Path(retained["native"]["repository"])
    pins = {}
    for i, name in enumerate(("research.py", "research_propagation.py", "trajectory.py", "_owner_endpoint_run.py")):
        path = repo / "src/space_nav" / name
        sources[name] = sources.pop(f"physical_{i}.py")
        path.write_text(f"# staged seam fixture {i}\n")
        pins[str(path)] = sha256(path.read_bytes()).hexdigest()
    engineering = {k: pins.pop(k) for k in tuple(pins) if k.endswith("_owner_endpoint_run.py")}
    monkeypatch.setattr(shared, "load_retained_inputs", lambda *args: deepcopy(retained))
    seen: list[str] = []

    class Budget:
        def __init__(self, candidate: str, duration: float) -> None:
            self.deadline_monotonic_s = time.monotonic() + duration
            self.control_attempts = self.native_arc_propagations = self.completed_arcs = 0

        def check(self) -> None:
            assert time.monotonic() < self.deadline_monotonic_s

    def reference(path: Path, scenario: Scenario) -> dict[str, Any]:
        assert scenario is old
        seen.append("parent-reference")
        return {"provenance": {"environment": prior["environment"]}}

    def environment(candidate: ImpulsiveTransferCandidate, spacecraft: Spacecraft, *,
                    budget: Budget) -> SimpleNamespace:
        assert spacecraft.dry_mass_kg == 450.0
        seen.append("variant-environment")
        return _environment()

    def compose(
        budget: Budget, scenario: Scenario, env: SimpleNamespace, initial: TrajectoryBoundaryState,
        target: TrajectoryBoundaryState, controls: tuple[float, ...], *, tighter: bool, register_control: bool,
        explicit_profile: Any, origin_mode: str, native_epoch_receipts: list[dict[str, str]],
    ) -> SimpleNamespace:
        assert scenario.spacecraft == Spacecraft(2000.0, 450.0)
        assert not tighter and register_control and origin_mode == "arc-start-constant-inertial"
        assert not native_epoch_receipts
        seen.append(explicit_profile.profile_id)
        epochs = [100.0, 100.0+controls[2], 1100.0-controls[5], 1100.0]
        native_epoch_receipts.extend({"actual": t.hex(), "scheduled": t.hex()} for t in epochs)
        boundaries = [SimpleNamespace(position_m=(0., 0., 0.), velocity_m_s=(0., 0., 0.),
                                     epoch_tdb_s=t, label=str(i)) for i, t in enumerate(epochs)]
        budget.control_attempts = 1
        budget.native_arc_propagations = budget.completed_arcs = 3
        return SimpleNamespace(
            profile=explicit_profile.profile_id, outcome="completed", reason=None,
            integrator_settings_json=json.dumps(explicit_profile.settings()),
            boundaries=boundaries, boundary_masses_kg=[2000., 1995., 1995., 1990.],
            checked_state_count=12, check_coverage="manufactured",
            progress=propagation.ResearchProgress(3, 3),
            origin_mode=origin_mode,
            origin_ledger_json='{"synthetic":true}',
            accepted_step_trace_json='{"synthetic":true}',
        )

    monkeypatch.setattr(shared, "_dependencies", lambda: SimpleNamespace(
        scenario=lambda path: old, reference=reference, candidate=ImpulsiveTransferCandidate,
        boundary=TrajectoryBoundaryState, lock=nullcontext(), budget=Budget, compose=compose,
        runtime=lambda seed: prior["runtime"],
        ephemeris=SimpleNamespace(_ensure_standard_kernels=lambda: seen.append("fake-kernel")),
        physical=SimpleNamespace(_validate_direct_spice_coverage=lambda *args: seen.append("fake-coverage"),
                                 _build_physical_environment=environment),
    ))
    inputs = {**retained, "dry_mass_kg": 450.0,
              "maximum_burn_s": (m0-450.0)/retained["mass_rate_kg_s"],
              "settings": {alias: get_profile(pid).settings() for alias, pid in _PROFILES.items()}}
    return {
        "inputs": inputs, "numerical_source_sha256": pins, "engineering_source_sha256": engineering,
    }, seen, Path(next(iter(retained["native"]["preflight"]["resource_sha256"])))


def test_legacy_reference_and_exact_variant_receipts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plan, seen, resource = _variant_fixture(tmp_path, monkeypatch)
    deadline = time.monotonic() + 10
    evaluate, verify = prepare(plan)
    assert seen == ["parent-reference", "fake-kernel", "fake-coverage"]
    controls = [v.hex() for v in (0., 0., 50., 0., 0., 50.)]
    wrong_profile = {"profile": "nominal", "e31_profile": _PROFILES["tighter"], "controls_hex": controls}
    with pytest.raises(ValueError, match="native row profile alias differs"):
        evaluate(wrong_profile, deadline)
    assert seen == ["parent-reference", "fake-kernel", "fake-coverage"]
    for alias, pid in _PROFILES.items():
        row = {"profile": alias, "e31_profile": pid, "controls_hex": controls}
        evaluate(row, deadline)
        assert row["actual_profile"] == alias and row["e31_actual_profile"] == pid
        assert row["settings"] == get_profile(pid).settings()
        assert row["e31_native_epochs"] == [
            {"actual": t.hex(), "scheduled": t.hex()} for t in (100., 150., 1050., 1100.)]
        assert row["attempted_arcs"] == row["completed_arcs"] == 3
    assert seen[-4:] == ["variant-environment", _PROFILES["nominal"],
                         "variant-environment", _PROFILES["tighter"]]
    verify()
    resource.write_text("changed")
    with pytest.raises(ValueError, match="pinned file changed"):
        verify(deadline)


def test_extra_change_refused_before_any_native(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plan, seen, _ = _variant_fixture(tmp_path, monkeypatch)
    plan["inputs"]["maximum_burn_s"] += 1.0
    with pytest.raises(ValueError, match="E31 variant input bundle"):
        prepare(plan)
    assert seen == []
