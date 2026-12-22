"""Saved A-9 admission, fail-closed scheduling, and controlled native continuity."""

from __future__ import annotations

from copy import deepcopy
import math
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import trajectory as physical
from space_nav.research_e33.admission import load_archive
from space_nav.research_e36 import trial as e36
from space_nav.research_e37 import flight, inputs, report, verify
from space_nav.research_e37.__main__ import _phase, _sequence

ROOT = Path(__file__).resolve().parents[1]


def test_cold_saved_entry_and_unqualified_run(tmp_path: Path) -> None:
    def launch(*args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, "-IB", "-m", "space_nav.research_e37", *args],
                              capture_output=True, check=False)

    saved = tmp_path / "saved.json"
    got = launch("saved", str(saved), str(ROOT))
    assert got.returncode == 0, got.stderr
    evidence = inputs.read(saved)
    t0, cut, day, ign, end = e36.decode(evidence["epochs"], 5)
    assert t0 < cut < day == t0 + 86400 < ign < end
    assert (end - t0) / 86400 == pytest.approx(183.18181818181856)
    assert e36.decode(evidence["controls_hex"], 6)[:2] == (math.radians(20), math.radians(15))
    assert all(len(evidence["prefix"][r]["states"]) == 3 for r in inputs.ROLES)
    out = tmp_path / "unqualified"
    got = launch("run", str(out), str(ROOT))
    assert got.returncode == 2 and b"qualified receipt" in got.stderr and not out.exists()


@pytest.mark.parametrize("allow", [False, True])
def test_once_only_order(allow: bool) -> None:
    events: list[str] = []

    def gate() -> bool:
        events.append("audit")
        return allow

    _sequence(events.append, gate)
    assert events == ["T2", "audit"] + (["T3"] if allow else [])


def test_checkpoint_cannot_accept_next_float_word() -> None:
    first = {"actual": 1.0.hex(), "scheduled": 1.0.hex()}
    cut = {"actual": 2.0.hex(), "scheduled": 2.0.hex()}
    day = {"actual": 3.0.hex(), "scheduled": 3.0.hex()}
    x, y, z = (e36.words((k,) * 7) for k in (1.0, 2.0, 3.0))
    arcs = [{"entry": x, "end": y, "native_epochs": [first, cut]},
            {"entry": y, "end": z, "native_epochs": [cut, day]}]
    prefix = {"epochs": [first, cut, day], "states": [x, y, z]}
    flight.require_checkpoint(arcs, prefix)
    broken = deepcopy(arcs)
    broken[-1]["end"][0] = math.nextafter(3.0, math.inf).hex()
    with pytest.raises(ValueError, match="E36 native checkpoint"):
        flight.require_checkpoint(broken, prefix)


def test_mars_diagnostics_separate_before_after_and_sample_ties() -> None:
    mars = e36.words((40.0, 5.0, 10.0, 2.0, 3.0, 4.0))
    a = {"epoch": 8.0.hex(), "mars": mars, "kind": "history",
         "vehicle": e36.words((44.0, 5.0, 10.0, 4.0, 4.0, 4.0, 9.0))}
    b = a | {"epoch": 9.0.hex()}
    c = a | {"epoch": 10.0.hex(), "vehicle": e36.words((43.0, 5.0, 10.0, 2.0, 4.0, 4.0, 8.0))}
    goal = {"gm_m3_s2": 100.0, "inclination_rad": math.pi / 2, "raan_rad": 0.0}
    r = flight.approach(a, goal)
    assert r["position_m"] == (4.0, 0.0, 0.0) and r["velocity_m_s"] == (2.0, 1.0, 0.0)
    assert r["distance_m"] == 4.0 and r["radial_m_s"] == 2.0
    assert r["energy_j_kg"] == pytest.approx(-22.5) and r["plane_angle_rad"] == pytest.approx(math.pi / 2)
    radial = a | {"vehicle": e36.words((44.0, 5.0, 10.0, 4.0, 3.0, 4.0, 9.0))}
    assert flight.approach(radial, goal)["plane_angle_rad"] is None
    arcs = [{"name": "transit-coast", "complete": True, "history": [a, b]},
            {"name": "arrival-burn", "complete": True, "history": [c]}]
    bundle = {"seed": {"goal": goal}, "ideal_m2": {k: {"state": mars} for k in inputs.BOUNDARIES[-2:]}}
    out = report.observations(arcs, bundle, (43.0, 5.0, 10.0, 2.0, 4.0, 4.0))
    assert out["sampled_minimum"]["epoch_tdb_s"] == 8.0 and out["samples"] == 2
    assert out["arrival-ignition"]["epoch_tdb_s"] == 9.0 and out["arrival-cutoff"]["epoch_tdb_s"] == 10.0
    assert out["closure"] == {"pass": True, "position_m": 0.0, "speed_m_s": 0.0}
    arcs[-1]["complete"] = False
    assert report.observations(arcs, bundle, None)["arrival-cutoff"] is None


def test_phase_admission_and_shared_exact_comparison() -> None:
    unfinished = {"status": "guard-refused"}
    assert verify.phase_target(_phase(unfinished, [], {}), {}, unfinished) is None
    with pytest.raises(ValueError, match="phase selection escaped"):
        verify.phase_target({"trace": {}, "target": None, "error": None}, {}, unfinished)
    epoch = {"actual": 100.0.hex(), "scheduled": 100.0.hex()}
    s = {"epoch": epoch, "state": e36.words((0.0,) * 7)}
    t = {"epoch": epoch, "state": e36.words((10.0, 0.0, 0.0, 1e-4, 0.0, 0.0, 1e-6))}
    assert verify.paired({"states": [s]}, {"states": [t]})[0]["pass"] is True
    t["state"][0] = math.nextafter(10.0, math.inf).hex()
    assert verify.paired({"states": [s]}, {"states": [t]})[0]["pass"] is False
    t["epoch"] = {**epoch, "actual": math.nextafter(100.0, math.inf).hex()}
    with pytest.raises(ValueError, match="native epoch differs"):
        verify.paired({"states": [s]}, {"states": [t]})


@pytest.mark.live
@pytest.mark.parametrize("profile", [e36.T2, e36.T3])
def test_native_four_arc_control_and_binding(profile: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup

    states = {name: (1e11 * (i + 1), 0.0, 0.0, 0.0, float(i), 0.0)
              for i, name in enumerate(physical.PHYSICAL_BODY_NAMES)}
    radii = [dict(body=name, guard_radius_m=max(vector)) for name, vector in physical._PINNED_COLLISION_RADII_M]
    settings = environment_setup.BodyListSettings("SSB", "J2000")
    for name, state in states.items():
        settings.add_empty_settings(name)
        settings.get(name).ephemeris_settings = environment_setup.ephemeris.constant(np.asarray(state), "SSB", "J2000")
        settings.get(name).gravity_field_settings = environment_setup.gravity_field.central(1.0)
    settings.add_empty_settings("Spacecraft")
    settings.get("Spacecraft").constant_mass = 2000.0
    t0 = 981189613.3699546
    epochs = (t0, t0 + 0.125, t0 + 0.5, t0 + 1, t0 + 1.125)
    moon = states["Moon"]
    start = (moon[0] + 1837400, 0.0, 0.0, 0.0, moon[4] + 1633.5, 0.0)
    rec = {"candidate_id": "d0004-t0001", "initial_state_si_hex": e36.words(start),
           "initial_mass_kg_hex": 2000.0.hex(), "dry_mass_kg_hex": 500.0.hex(),
           "thrust_n_hex": 1000.0.hex(), "isp_s_hex": 450.0.hex(),
           "resources": {"qualification_sha256": "b" * 64}}
    seed = SimpleNamespace(candidate=SimpleNamespace(candidate_id="d0004-t0001"), scenario=load_archive(ROOT).scenario,
                           epochs_tdb_s=(epochs[0], epochs[1], epochs[3], epochs[4]), initial_mass_kg=2000.0,
                           initial_state_si=start, resources=SimpleNamespace(qualification_sha256="b" * 64),
                           sha256=e36.digest(rec))

    def setup() -> Any:
        env = SimpleNamespace(bodies=environment_setup.create_system_of_bodies(settings), origin="SSB",
                              orientation="J2000", initial_epoch_tdb_s=t0, final_epoch_tdb_s=epochs[-1],
                              collision_resource=SimpleNamespace(surfaces=tuple(SimpleNamespace(**r) for r in radii)))
        return SimpleNamespace(seed=seed, environment=env)

    install = physical._install_tnw_engine
    installed: list[str] = []

    def engine(*args: Any, **kwargs: Any) -> Any:
        installed.append(install(*args, **kwargs))
        return installed[-1]

    def forces(candidate: str, env: Any, *, burn_id: str | None) -> Any:
        spec = {"Spacecraft": {body: [propagation_setup.acceleration.point_mass_gravity()]
                               for body in ("Moon", "Mars")}}
        if burn_id is not None:
            spec["Spacecraft"]["Spacecraft"] = [propagation_setup.acceleration.thrust_from_engine(installed[-1])]
        return propagation_setup.create_acceleration_models(env.bodies, spec, ["Spacecraft"], ["SSB"])

    monkeypatch.setattr(physical, "_install_tnw_engine", engine)
    monkeypatch.setattr(physical, "_build_arc_force_models", forces)
    monkeypatch.setattr(e36, "HORIZON_S", 0.5)
    old = tmp_path / "prefix"
    old.mkdir()
    control = e36.Command("test", (0.0, 0.0, 0.125, 0.0, 0.0, 0.125))
    first = e36.evaluate(setup(), control, profile, old)
    assert first["status"] == "complete", first["error"]
    burn, coast = first["arcs"]
    role = inputs.ROLES[inputs.PROFILES.index(profile)]
    saved = {"epochs": e36.words(epochs), "controls_hex": control.record()["controls_hex"], "prefix": {role: {
        "epochs": [*burn["native_epochs"], coast["native_epochs"][-1]],
        "states": [burn["history"][0]["vehicle"], burn["end_si_hex"], coast["end_si_hex"]]}}}
    arcs: list[dict[str, Any]] = []
    case = tmp_path / "flight"
    case.mkdir()
    row = flight.evaluate(setup(), saved, profile, case, lambda i, v: arcs.append(v))
    assert row["status"] == "complete" and row["attempted_arcs"] == 4, row["error"]
    bundle = {"seed": rec, "saved": saved, "manifest": {"forces": {"collision": {"surfaces": radii}}}}
    audited = verify.assess(row, arcs, bundle, role, case / "tnw-refusal.json")
    assert audited["E36_exact_match"] is True and len(audited["states"]) == 5
    assert len(row["capture"]["admissions"]) == 2
    damaged = deepcopy(arcs)
    damaged[2]["entry"][0] = 0.0.hex()
    with pytest.raises(ValueError, match="checkpoint carry"):
        verify.assess(row, damaged, bundle, role, case / "tnw-refusal.json")

    blocked = deepcopy(saved)
    blocked["prefix"][role]["states"][-1][0] = 0.0.hex()
    blocked_path = tmp_path / "checkpoint-refused"
    blocked_path.mkdir()
    partial: list[dict[str, Any]] = []
    rejected = flight.evaluate(setup(), blocked, profile, blocked_path, lambda i, v: partial.append(v))
    assert rejected["status"] == "blocked" and rejected["attempted_arcs"] == 2
    audited = verify.assess(rejected, partial, bundle | {"saved": blocked}, role,
                           blocked_path / "tnw-refusal.json")
    assert audited["E36_exact_match"] is False and audited["error"]["stage"] == "day-coast"
