"""Manufactured archive and injected dependency checks; no SPICE or propagation."""

from __future__ import annotations

from contextlib import nullcontext
import copy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
from typing import Any
import zipfile

import pytest

from space_nav import research_sensitivity_native as native
from space_nav.models import ImpulsiveTransferCandidate, TrajectoryBoundaryState


def _raw(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class _Resource:
    name: str


def _environment() -> SimpleNamespace:
    return SimpleNamespace(
        model_id="artificial",
        origin="SSB",
        orientation="J2000",
        initial_epoch_tdb_s=100.0,
        final_epoch_tdb_s=1100.0,
        harmonic_fields=(_Resource("harmonic"),),
        gravity_acceleration_inventory=(_Resource("gravity"),),
        solar_radiation_pressure=_Resource("radiation"),
        relativity=_Resource("relativity"),
        collision_resource=_Resource("collision"),
    )


def _archive(tmp_path: Path, *, change: str = "") -> tuple[Path, str, dict[str, Any]]:
    repo = tmp_path / "repo"
    sources = {}
    for i in range(44):
        path = repo / "src/space_nav" / f"physical_{i}.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# artificial {i}\n")
        sources[path.name] = _sha(path.read_bytes())
    # New maintained orchestration must not invalidate the original source cohort.
    (repo / "src/space_nav/research_sensitivity.py").write_text(
        "# new artificial entry\n"
    )
    paths = {}
    for n in (
        "examples/m3_feasible_mission.toml",
        "docs/adr/experiments/0079-research-reference.json",
    ):
        p = repo / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("artificial retained bytes\n")
        paths[n] = _sha(p.read_bytes())
    resources, conda = {}, {}
    for count, group in ((15, resources), (4, conda)):
        for i in range(count):
            p = tmp_path / f"{count}-resource-{i}"
            p.write_text(f"artificial {count}/{i}")
            group[str(p)] = _sha(p.read_bytes())
    candidate = {
        "candidate_id": "d0000-t0000",
        "departure_epoch_utc": "2000-01-01T00:00:00Z",
        "arrival_epoch_utc": "2000-01-01T00:16:40Z",
        "departure_delta_v_m_s": 1.0,
        "arrival_delta_v_m_s": 1.0,
        "total_delta_v_m_s": 2.0,
        "propellant_mass_kg": 10.0,
        "final_mass_kg": 90.0,
        "mass_feasible": True,
        "departure_epoch_tdb_s": 100.0,
        "arrival_epoch_tdb_s": 1100.0,
        "flight_time_s": 1000.0,
        "departure_v_infinity_m_s": [1.0, 0.0, 0.0],
        "arrival_v_infinity_m_s": [0.0, 1.0, 0.0],
    }
    target = {
        "position_m": [0.0] * 3,
        "velocity_m_s": [0.0] * 3,
        "epoch_tdb_s": 1100.0,
        "label": "artificial-target",
        "epoch_utc": "2000-01-01T00:16:40Z",
        "origin": "SSB",
        "orientation": "J2000",
    }
    spacecraft = {"initial_mass_kg": 100.0, "dry_mass_kg": 50.0}
    controls = [0.0, 0.0, 50.0, 0.0, 0.0, 50.0]
    row = {
        "outcome": "completed",
        "controls": controls,
        "final_state_si": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
        "residual_si": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
        "scaled_residual": [0.001, 0.002, 0.003, 400.0, 500.0, 600.0],
        "final_mass_kg": 90.0,
    }
    prior = {
        "source_sha256": sources,
        "scenario_sha256": paths["examples/m3_feasible_mission.toml"],
        "reference_sha256": paths["docs/adr/experiments/0079-research-reference.json"],
        "candidate": candidate,
        "scenario": {"spacecraft": spacecraft, "limits": {"random_seed": 42}},
        "mass_rate_kg_s": 0.1,
        "environment": {
            "model_id": "artificial",
            "origin": "SSB",
            "orientation": "J2000",
            "initial_epoch_tdb_s": 100.0,
            "final_epoch_tdb_s": 1100.0,
            "harmonic_fields": [{"name": "harmonic"}],
            "gravity": [{"name": "gravity"}],
            "solar_radiation_pressure": {"name": "radiation"},
            "relativity": {"name": "relativity"},
            "collision_resource": {"name": "collision"},
        },
        "runtime": {"spice": {"fixture": "pinned"}, "versions": {"fixture": "1"}},
        "initial_state": dict(
            target, epoch_tdb_s=100.0, epoch_utc="2000-01-01T00:00:00Z"
        ),
        "target_state": target,
        "trials": [copy.deepcopy(row) for _ in range(88)],
    }
    model = {
        "x0_hex": [v.hex() for v in (0.0, 0.0, 0.2, 0.0, 0.0, 0.5)],
        "h_hex": [(0.001).hex()] * 6,
        "u16_hex": (0.0001).hex(),
        "B_hex": [[float(i == j).hex() for j in range(6)] for i in range(6)],
        "context": {
            k: prior[k]
            for k in ("candidate", "scenario", "environment", "target_state")
        },
    }
    proposal = {"status": "ready", "model": model}
    proposal_pin = _sha(_raw(proposal))
    result = {
        "status": "completed",
        "model": model,
        "proposal": proposal,
        "proposal_raw_sha256": proposal_pin,
        "baseline_comparability": {"matches": True},
        "expected_integrator_settings": native.expected_settings()["nominal"],
        "trials": [copy.deepcopy(row) for _ in range(3)],
    }
    records = {
        "proposal": proposal,
        "result": result,
        "audit": {
            "status": "passed-result-evidence-only",
            "first_error": None,
            "result_sha256": _sha(_raw(result)),
            "proposal_sha256": proposal_pin,
        },
        "prior": prior,
        "nominal": {"trials": [copy.deepcopy(row)]},
        "sixteenth": {"trials": [copy.deepcopy(row)]},
        "preflight": {
            "first_error": None,
            "proposal_sha256": proposal_pin,
            "resource_sha256": resources,
            "conda_record_sha256": conda,
        },
    }
    records["staging"] = {
        "proposal_sha256": proposal_pin,
        "input_sha256": {
            k: _sha(_raw(records[k])) for k in ("prior", "nominal", "sixteenth")
        },
    }
    if change == "audit-pin":
        records["audit"]["result_sha256"] = "0" * 64
    elif change == "failed":
        records["result"]["status"] = "partial"
    elif change == "context":
        records["proposal"]["model"]["context"]["candidate"] = {"wrong": True}
    files = {native._MEMBERS[k]: _raw(v) for k, v in records.items()}
    pins = {k: _sha(v) for k, v in files.items()}
    if change == "member-pin":
        pins[native._MEMBERS["prior"]] = "0" * 64
    manifest = {
        "schema": "ariadna-e219-closed-evidence-manifest-v1",
        "base_revision": "artificial",
        "member_sha256": pins,
    }
    capsule = tmp_path / "artificial.zip"
    with zipfile.ZipFile(capsule, "w") as z:
        for n, value in files.items():
            z.writestr(n, value)
        z.writestr("evidence-manifest.json", _raw(manifest))
    return capsule, _sha(capsule.read_bytes()), records


def _inputs(tmp_path: Path) -> dict[str, Any]:
    capsule, pin, _ = _archive(tmp_path)
    return native.load_retained_inputs(capsule, pin, tmp_path / "repo")


def _api(
    monkeypatch: pytest.MonkeyPatch, inputs: dict[str, Any], *, fail: str = ""
) -> list[object]:
    calls: list[object] = []
    prior = inputs["native"]["prior"]

    class Budget:
        def __init__(self, candidate: str, duration: float) -> None:
            self.control_attempts = self.native_arc_propagations = (
                self.completed_arcs
            ) = 0
            self.deadline_monotonic_s = time.monotonic() + duration
            calls.append(("budget", candidate))

        def check(self) -> None:
            if time.monotonic() >= self.deadline_monotonic_s:
                raise TimeoutError("test shared deadline")

    def compose(
        budget: Budget,
        scenario: object,
        env: object,
        initial: object,
        target: object,
        controls: tuple[float, ...],
        *,
        tighter: bool,
        register_control: bool,
    ) -> SimpleNamespace:
        calls.append(
            (
                "compose",
                tighter,
                register_control,
                budget.deadline_monotonic_s,
                controls,
            )
        )
        budget.control_attempts, budget.native_arc_propagations = (
            1,
            2 if fail == "native" else 3,
        )
        budget.completed_arcs = 1 if fail == "native" else 3
        if fail == "native":
            raise RuntimeError("artificial native failure")
        profile = "tighter" if tighter else "nominal"
        settings = native.expected_settings()[profile]
        if fail == "settings":
            settings = {"bad": True}
        return SimpleNamespace(
            profile="wrong" if fail == "profile" else profile,
            outcome="completed",
            reason=None,
            integrator_settings_json=json.dumps(settings),
            boundaries=[
                SimpleNamespace(
                    position_m=(1.0, 2.0, 3.0), velocity_m_s=(4.0, 5.0, 6.0)
                )
            ],
            boundary_masses_kg=[100.0, 90.0],
        )

    def coverage(*args: object) -> None:
        calls.append(("coverage", args))

    def runtime(seed: int) -> dict[str, Any]:
        calls.append(("runtime", seed))
        return prior["runtime"] if fail != "runtime" else {"spice": {}, "versions": {}}

    scenario = SimpleNamespace(
        to_dict=lambda: prior["scenario"],
        limits=SimpleNamespace(random_seed=42),
        spacecraft=SimpleNamespace(),
    )
    api = SimpleNamespace(
        scenario=lambda path: scenario,
        reference=lambda path, value: {
            "provenance": {"environment": prior["environment"]}
        },
        candidate=ImpulsiveTransferCandidate,
        boundary=TrajectoryBoundaryState,
        budget=Budget,
        compose=compose,
        lock=nullcontext(),
        runtime=runtime,
        ephemeris=SimpleNamespace(
            _ensure_standard_kernels=lambda: calls.append("ensure-kernels")
        ),
        physical=SimpleNamespace(
            _validate_direct_spice_coverage=coverage,
            _build_physical_environment=lambda *a, **kw: _environment(),
        ),
    )
    monkeypatch.setattr(native, "_dependencies", lambda: api)
    return calls


def test_closed_artificial_capsule_exposes_fixed_inputs(tmp_path: Path) -> None:
    inputs = _inputs(tmp_path)
    assert inputs["schema"] == "ariadna-e22-input-v1"
    assert inputs["maximum_burn_s"] == 500.0
    assert len(inputs["historical_nominal"]) == 93
    history = inputs["historical_nominal"]
    assert history[0]["source_member"] == native._MEMBERS["prior"]
    assert history[0]["source_row_index"] == 0
    assert history[-1]["source_member"] == native._MEMBERS["result"]
    assert history[-1]["source_row_index"] == 2
    from space_nav.research_sensitivity import build_plan

    assert build_plan(inputs)[0]["historical_matches"] == list(range(93))
    assert inputs["nominal_baseline"]["final_mass_kg"] == 90.0
    assert set(inputs["settings"]) == {"nominal", "tighter"}
    assert inputs["context"]["time_scale"] == "TDB seconds since J2000"


@pytest.mark.parametrize("change", ["audit-pin", "failed", "context", "member-pin"])
def test_retained_identity_and_completion_fail_closed(
    tmp_path: Path, change: str
) -> None:
    capsule, pin, _ = _archive(tmp_path, change=change)
    with pytest.raises(ValueError):
        native.load_retained_inputs(capsule, pin, tmp_path / "repo")


def test_wrong_capsule_digest_refused(tmp_path: Path) -> None:
    capsule, _, _ = _archive(tmp_path)
    with pytest.raises(ValueError, match="capsule SHA256"):
        native.load_retained_inputs(capsule, "0" * 64, tmp_path / "repo")


@pytest.mark.parametrize("profile", ["nominal", "tighter"])
def test_prepare_and_evaluate_use_existing_engine_with_original_deadline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    profile: str,
) -> None:
    inputs = _inputs(tmp_path)
    calls = _api(monkeypatch, inputs)
    evaluate = native.prepare(inputs, time.monotonic() + 10)
    row = {
        "index": 51,
        "profile": profile,
        "controls_hex": [float(v).hex() for v in (0, 0, 50, 0, 0, 50)],
    }
    deadline = time.monotonic() + 10
    evaluate(row, deadline)
    assert row["outcome"] == "completed" and row["final_mass_kg"] == 90.0
    assert (
        row["control_attempts"] == 1
        and row["attempted_arcs"] == row["completed_arcs"] == 3
    )
    assert row["scaled_residual"] == [0.001, 0.002, 0.003, 400.0, 500.0, 600.0]
    composed = [v for v in calls if isinstance(v, tuple) and v[0] == "compose"]
    assert composed[0][1:4] == (profile == "tighter", True, deadline)
    assert len([v for v in calls if isinstance(v, tuple) and v[0] == "coverage"]) == 1


@pytest.mark.parametrize("fail", ["native", "settings", "profile"])
def test_evaluation_failure_preserves_actual_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fail: str
) -> None:
    inputs = _inputs(tmp_path)
    _api(monkeypatch, inputs, fail=fail)
    evaluate = native.prepare(inputs, time.monotonic() + 10)
    row = {
        "index": 0,
        "profile": "nominal",
        "controls_hex": [float(v).hex() for v in (0, 0, 50, 0, 0, 50)],
    }
    with pytest.raises((RuntimeError, ValueError)):
        evaluate(row, time.monotonic() + 10)
    assert row["attempted_arcs"] == (2 if fail == "native" else 3)
    assert row["completed_arcs"] == (1 if fail == "native" else 3)


def test_pinned_file_failure_precedes_dependencies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inputs = _inputs(tmp_path)
    p = tmp_path / "repo/src/space_nav/physical_0.py"
    p.write_text("changed")
    monkeypatch.setattr(
        native, "_dependencies", lambda: pytest.fail("must stop before imports")
    )
    with pytest.raises(ValueError, match="pinned file changed"):
        native.prepare(inputs, time.monotonic() + 10)


def test_input_override_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inputs = _inputs(tmp_path)
    inputs["target_state_si"][0] = 900.0
    monkeypatch.setattr(
        native, "_dependencies", lambda: pytest.fail("must stop before imports")
    )
    with pytest.raises(ValueError, match="input bundle"):
        native.prepare(inputs, time.monotonic() + 10)


def test_coverage_runtime_mismatch_stops_before_collection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inputs = _inputs(tmp_path)
    calls = _api(monkeypatch, inputs, fail="runtime")
    with pytest.raises(ValueError, match="runtime spice"):
        native.prepare(inputs, time.monotonic() + 10)
    assert not any(isinstance(v, tuple) and v[0] == "compose" for v in calls)


def test_expired_preparation_stops_before_retained_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        native, "load_retained_inputs", lambda *a: pytest.fail("expired preparation")
    )
    with pytest.raises(TimeoutError):
        native.prepare({}, time.monotonic() - 1)


def test_cold_module_import_does_not_load_native_dependencies() -> None:
    code = "import sys; from space_nav.research_sensitivity_native import _dependencies; api=_dependencies(); assert callable(api.compose); assert not any(n.startswith(('tudatpy','spiceypy')) for n in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("profile", ["nominal", "tighter"])
def test_frozen_profile_matches_existing_pure_settings(profile: str) -> None:
    from space_nav.trajectory import _arc_integrator_profile

    actual = {
        arc: _arc_integrator_profile("artificial", arc, tighter=profile == "tighter")
        for arc in ("departure-burn", "coast", "arrival-burn")
    }
    assert json.loads(json.dumps(actual)) == native.expected_settings()[profile]


def test_expired_collection_never_calls_engine(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inputs = _inputs(tmp_path)
    calls = _api(monkeypatch, inputs)
    evaluate = native.prepare(inputs, time.monotonic() + 10)
    with pytest.raises(TimeoutError, match="collection deadline"):
        evaluate({"profile": "nominal"}, time.monotonic() - 1)
    assert not any(isinstance(v, tuple) and v[0] == "compose" for v in calls)


def test_trial_final_resource_check_is_explicit_without_fake_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    inputs = _inputs(tmp_path)
    _api(monkeypatch, inputs)
    checked = []
    original = native._current_file

    def record(path: Path, pin: str, deadline_s: float) -> None:
        checked.append((path, deadline_s))
        original(path, pin, deadline_s)

    monkeypatch.setattr(native, "_current_file", record)
    evaluate, verify_final = native.prepare_trial(inputs, time.monotonic() + 10)
    assert len(checked) == 65
    deadline = time.monotonic() + 10
    row = {"index": 2, "profile": "nominal", "controls_hex": [float(v).hex() for v in (0, 0, 50, 0, 0, 50)]}
    evaluate(row, deadline)
    assert len(checked) == 65
    verify_final(deadline)
    assert len(checked) == 130
    assert all(value == deadline for _, value in checked[65:])


def test_trial_finalizer_detects_resource_change_after_last_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    inputs = _inputs(tmp_path)
    _api(monkeypatch, inputs)
    evaluate, verify_final = native.prepare_trial(inputs, time.monotonic() + 10)
    row = {"index": 2, "profile": "nominal", "controls_hex": [float(v).hex() for v in (0, 0, 50, 0, 0, 50)]}
    evaluate(row, time.monotonic() + 10)
    resource = Path(next(iter(inputs["native"]["preflight"]["resource_sha256"])))
    resource.write_text("changed after last trial row")
    with pytest.raises(ValueError, match="pinned file changed"):
        verify_final(time.monotonic() + 10)


def test_original_prepare_keeps_final_index_51_behavior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    inputs = _inputs(tmp_path)
    _api(monkeypatch, inputs)
    evaluate = native.prepare(inputs, time.monotonic() + 10)
    resource = Path(next(iter(inputs["native"]["preflight"]["resource_sha256"])))
    resource.write_text("changed after preparation")
    command = [float(v).hex() for v in (0, 0, 50, 0, 0, 50)]
    evaluate({"index": 2, "profile": "nominal", "controls_hex": command}, time.monotonic() + 10)
    row = {"index": 51, "profile": "nominal", "controls_hex": command}
    with pytest.raises(ValueError, match="pinned file changed"):
        evaluate(row, time.monotonic() + 10)
    assert row["control_attempts"] == 1 and row["attempted_arcs"] == 3
