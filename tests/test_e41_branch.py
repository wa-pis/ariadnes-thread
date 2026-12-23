"""Independent artificial and controlled-native E41 branch adapter checks."""

from copy import deepcopy
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import trajectory as physical
from space_nav.research_e33.admission import load_archive
from space_nav.research_e36.trial import decode, digest, mass_rate, words
from space_nav.research_e37.inputs import ARCS, PROFILES, SETTINGS, read
from space_nav.research_e38.__main__ import write
from space_nav.research_e40.branch import Trial, publish_arc
from space_nav.research_e41 import branch
from space_nav.research_precision_profiles import get_profile

ROOT = Path(__file__).resolve().parents[1]


def artificial() -> tuple[Trial, dict[str, Any], dict[str, Any]]:
    """Use a declared circular orbit and independent scalar mass-flow operands."""
    trial = Trial((0., 0., 1., -math.pi, 0., 2.), (10., 11., 12., 13., 15.), 0., 90.)
    seed = {"initial_mass_kg_hex": 100.0.hex(), "dry_mass_kg_hex": 10.0.hex(),
            "thrust_n_hex": 9.80665.hex(), "isp_s_hex": 1.0.hex(),
            "resources": {"source_sha256": "a" * 64, "qualification_sha256": "b" * 64,
                          "kernels": [["toy", "c" * 64]]}, "resources_sha256": "d" * 64,
            "goal": {"schema": "ariadna-e29-orbit-goal-v1", "boundary": "f0-free-mars-phase-v1",
                     "origin": "SSB", "orientation": "J2000", "time_scale": "TDB",
                     "position_unit": "m", "velocity_unit": "m/s", "epoch_tdb_s": 15.,
                     "body_state_si": [0.] * 6, "semi_major_axis_m": 100., "eccentricity": 0.,
                     "gm_m3_s2": 100., "inclination_rad": 0., "raan_rad": 0.,
                     "argument_of_periapsis_rad": 0.}}
    base = {"seed": seed, "mass_rate": 1.0.hex(),
            "manifest": {"schema": "toy", "head": "old", "sources": {},
                         "qualification_sha256": "b" * 64, "runtime": {"id": "toy"},
                         "forces": {"gm": 100., "collision": {"surfaces": []}}}}
    left = {"epoch": 13.0.hex(), "vehicle": words((0., 0., 0., 0., 0., 0., 99.))}
    return trial, base, left


def profile_row(role: str, *, mass: float = 99.) -> dict[str, Any]:
    trial, base, left = artificial()
    state = words((0., 0., 0., 0., 0., 0., mass))
    boundaries = [{"epoch": {"actual": t.hex(), "scheduled": t.hex()}, "state": state}
                  for t in trial.epochs[:4]]
    return {"status": "complete", "role": role, "profile": PROFILES[("T2", "T3").index(role)],
            "trial": trial.record(), "resource_sha256": branch._resource(base),
            "engine_sha256": branch._engine(base), "left_boundaries": boundaries,
            "left_state_hex": state, "right_state_hex": left["vehicle"],
            "right_boundary": boundaries[-1] | {"state": left["vehicle"]},
            "cutoff": branch.right_plan(trial, base, left)["cutoff"]}


def test_frozen_t2_mass_does_not_replace_actual_t3_mass() -> None:
    trial, base, left = artificial()
    target = branch.right_plan(trial, base, left)["cutoff"]
    assert decode(target, 7) == (100., 0., 0., 0., 1., 0., 97.)
    changed = left | {"vehicle": words((0.,) * 6 + (98.,))}
    plan = branch.right_plan(trial, base, changed, role="T3", frozen_target=target)
    assert plan["cutoff"] == target
    assert plan["saved"]["left"]["T3"]["vehicle"][-1] == 98.0.hex()
    assert not branch.compare_profiles(profile_row("T2"), profile_row("T3", mass=98.))["pass"]
    for role, frozen in (("T3", None), ("T2", target), ("T7", None)):
        with pytest.raises(ValueError, match="role|cutoff"):
            branch.right_plan(trial, base, left, role=role, frozen_target=frozen)
    damaged = [*target]
    damaged[0] = 101.0.hex()
    with pytest.raises(ValueError, match="orbit state"):
        branch.right_plan(trial, base, left, role="T3", frozen_target=damaged)
    with pytest.raises(ValueError, match="mass flow"):
        branch.right_plan(trial, base | {"mass_rate": 2.0.hex()}, left)


def test_profile_boundaries_and_resource_provenance_are_independent() -> None:
    t2, t3 = profile_row("T2"), profile_row("T3")
    paired = branch.compare_profiles(t2, t3)
    assert paired["pass"] and len(paired["boundaries"]) == 5
    assert paired["profile_anchor"]["states"]["T2"] == t2
    for index in range(4):
        broken = deepcopy(t3)
        broken["left_boundaries"][index]["state"] = words((11., 0., 0., 0., 0., 0., 99.))
        assert not branch.compare_profiles(t2, broken)["pass"]
    broken = deepcopy(t3)
    broken["right_state_hex"] = words((0., 0., 0., 0.001, 0., 0., 99.))
    assert not branch.compare_profiles(t2, broken)["pass"]
    refused = deepcopy(t3)
    refused["status"] = "blocked"
    refused["left_boundaries"] = refused["left_boundaries"][:2]
    result = branch.compare_profiles(t2, refused)
    assert not result["pass"] and len(result["boundaries"]) == 2
    broken = deepcopy(t3)
    broken["left_boundaries"][1]["epoch"]["actual"] = 11.5.hex()
    with pytest.raises(ValueError, match="epoch"):
        branch.compare_profiles(t2, broken)
    _, base, _ = artificial()
    newer = deepcopy(base)
    newer["manifest"].update(head="new", qualification_sha256="e" * 64)
    newer["manifest"]["sources"] = {"new-adapter.py": "f" * 64}
    newer["seed"]["resources"].update(source_sha256="e" * 64, qualification_sha256="e" * 64)
    newer["seed"]["resources_sha256"] = "e" * 64
    branch._same_context(newer, base)
    for key in ("goal", "kernel", "forces", "engine"):
        broken = deepcopy(newer)
        if key == "goal":
            broken["seed"]["goal"]["gm_m3_s2"] = 101.
        elif key == "kernel":
            broken["seed"]["resources"]["kernels"][0][1] = "e" * 64
        elif key == "forces":
            broken["manifest"]["forces"]["gm"] = 101.
        else:
            broken["manifest"]["sources"]["src/space_nav/research_e38/flight.py"] = "e" * 64
        with pytest.raises(ValueError, match="resources|engine"):
            branch._same_context(broken, base)


def test_artificial_first_refusal_and_unaccounted_right_are_retained(tmp_path: Path) -> None:
    trial, base, _ = artificial()
    ldir = tmp_path / "left"
    ldir.mkdir()
    write(tmp_path / "trial.json", trial.record())
    base["seed"].update(initial_state_si_hex=words((0.,) * 6), candidate_id="toy")
    error = {"type": "ValueError", "message": "independent manufactured refusal"}
    publish_arc(ldir / "arc-0.json.gz", {
        "name": ARCS[0], "settings": get_profile(PROFILES[0]).settings_for(SETTINGS[0]),
        "entry": words((0.,) * 6 + (100.,)), "attempted": False, "complete": False,
        "end": None, "checks": 0, "history": [], "termination_samples": [],
        "last_admissible": None, "first_rejected": None,
    })
    write(ldir / "profile.json", {
        "profile": PROFILES[0], "status": "blocked", "arc_records": 1, "attempted_arcs": 0,
        "error": error | {"stage": ARCS[0]}, "capture": {
            "status": "not-reached", "admissions": [], "sidecar_sha256": None,
            "first_error": {"causes": [error], "arc": ARCS[0], "profile": PROFILES[0],
                            "native_arc_started": False}}})
    row = branch.audit_pair(trial, base, tmp_path, (1., 0., 0.))
    assert row["status"] == "blocked" and row["attempted_arcs"] == 0
    assert row["error"]["message"] == error["message"] and row["left_boundaries"] == []
    (tmp_path / "right").mkdir()
    with pytest.raises(ValueError, match="after left refusal"):
        branch.audit_pair(trial, base, tmp_path, (1., 0., 0.))


def _orbit_from_planar_state(state: tuple[float, ...], mars: tuple[float, ...],
                             epoch: float) -> tuple[dict[str, Any], float]:
    """Independent eccentricity-vector inversion of a declared planar analytic state."""
    x, y = state[0] - mars[0], state[1] - mars[1]
    vx, vy = state[3], state[4]
    mu, radius, speed2 = 4.28e13, math.hypot(x, y), vx * vx + vy * vy
    radial = x * vx + y * vy
    ex, ey = ((speed2 - mu / radius) * x - radial * vx) / mu, ((speed2 - mu / radius) * y - radial * vy) / mu
    eccentricity = math.hypot(ex, ey)
    phase = math.atan2(ex * y - ey * x, ex * x + ey * y) % math.tau
    return {"schema": "ariadna-e29-orbit-goal-v1", "boundary": "f0-free-mars-phase-v1",
            "origin": "SSB", "orientation": "J2000", "time_scale": "TDB",
            "position_unit": "m", "velocity_unit": "m/s", "epoch_tdb_s": epoch,
            "body_state_si": list(mars), "semi_major_axis_m": 1 / (2 / radius - speed2 / mu),
            "eccentricity": eccentricity, "gm_m3_s2": mu, "inclination_rad": 0., "raan_rad": 0.,
            "argument_of_periapsis_rad": math.atan2(ey, ex) % math.tau}, phase


@pytest.mark.live
def test_controlled_native_profiles_and_actual_prefix_confirmation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup

    from space_nav.research_e33 import native

    states = {b: (1e11 * (i + 1), 0., 0., 0., 0., 0.)
              for i, b in enumerate(physical.PHYSICAL_BODY_NAMES)}
    mars = states["Mars"]
    t0 = 981189613.3699546
    epochs = (t0, t0 + .125, t0 + .5, t0 + 1., t0 + 1.125)
    controls = (0., 0., .125, -math.pi, 0., .125)
    scenario = load_archive(ROOT).scenario
    vehicle, initial_mass = scenario.spacecraft, 2000.
    start = (mars[0] + 5e6, 0., 0., -1000., 3000., 0.)
    q = mass_rate(vehicle)
    exhaust = vehicle.max_thrust_n / q
    m1, m2 = initial_mass - q * .125, initial_mass - q * .25
    initial_speed = math.hypot(*start[3:])
    unit = tuple(v / initial_speed for v in start[3:])
    v1 = initial_speed + exhaust * math.log(initial_mass / m1)
    final_speed = v1 - exhaust * math.log(m1 / m2)
    # Exact collinear finite-thrust displacement, with constant mass coasts.
    # The toy GM=1 force changes position by <3e-14 m over this interval;
    # the independent ellipse below only defines the terminal target point.
    distance = initial_speed * .125 + exhaust / q * (initial_mass - m1 - m1 * math.log(initial_mass / m1))
    distance += v1 * .875 + v1 * .125 - exhaust / q * (m1 - m2 - m2 * math.log(m1 / m2))
    analytic = tuple(start[i] + distance * unit[i] for i in range(3)) + tuple(final_speed * v for v in unit)
    goal, phase = _orbit_from_planar_state(analytic, mars, epochs[-1])
    radii = [dict(body=b, guard_radius_m=max(r)) for b, r in physical._PINNED_COLLISION_RADII_M]
    settings = environment_setup.BodyListSettings("SSB", "J2000")
    for body, state in states.items():
        settings.add_empty_settings(body)
        settings.get(body).ephemeris_settings = environment_setup.ephemeris.constant(np.asarray(state), "SSB", "J2000")
        settings.get(body).gravity_field_settings = environment_setup.gravity_field.central(1.)
    settings.add_empty_settings("Spacecraft")
    settings.get("Spacecraft").constant_mass = initial_mass
    rec = {"candidate_id": "d0004-t0001", "initial_state_si_hex": words(start),
           "initial_mass_kg_hex": initial_mass.hex(), "dry_mass_kg_hex": vehicle.dry_mass_kg.hex(),
           "thrust_n_hex": vehicle.max_thrust_n.hex(), "isp_s_hex": vehicle.isp_s.hex(),
           "target_state_si_hex": words(start), "goal": goal,
           "resources": {"qualification_sha256": "b" * 64}}
    manifest = {"forces": {"collision": {"surfaces": radii},
                            "harmonics": [{"body": "Mars", "orbit_shape_radius_m": 3389500.}]}}
    seed = SimpleNamespace(candidate=SimpleNamespace(candidate_id=rec["candidate_id"]), scenario=scenario,
                           sha256=digest(rec), resources=SimpleNamespace(**rec["resources"]),
                           initial_state_si=start, initial_mass_kg=initial_mass, as_record=lambda: rec)

    def setup(*args: object) -> Any:
        env = SimpleNamespace(bodies=environment_setup.create_system_of_bodies(settings), origin="SSB",
                              orientation="J2000", initial_epoch_tdb_s=t0, final_epoch_tdb_s=epochs[-1],
                              collision_resource=SimpleNamespace(surfaces=tuple(SimpleNamespace(**r) for r in radii)))
        return SimpleNamespace(seed=seed, environment=env, manifest=manifest)

    def forces(candidate: str, env: Any, *, burn_id: str | None) -> Any:
        acc = propagation_setup.acceleration
        models = {body: [acc.point_mass_gravity()] for body in ("Moon", "Mars")}
        if burn_id is not None:
            models["Spacecraft"] = [acc.thrust_from_all_engines()]
        return propagation_setup.create_acceleration_models(env.bodies, {"Spacecraft": models}, ["Spacecraft"], ["SSB"])

    monkeypatch.setattr(native, "prepare", setup)
    monkeypatch.setattr(physical, "_build_arc_force_models", forces)
    archive = SimpleNamespace(candidate=seed.candidate, scenario=scenario)
    base = {"seed": rec, "manifest": manifest, "mass_rate": q.hex()}
    trial = Trial(controls, epochs, phase, m2 - vehicle.dry_mass_kg)
    pairs: dict[str, dict[str, Any]] = {}
    cutoff = None
    confirmations: dict[str, dict[str, Any]] = {}
    for role in ("T2", "T3"):
        pair = tmp_path / role
        pair.mkdir()
        write(pair / "trial.json", trial.record())
        branch.fly(trial, base, archive, manifest, pair, role=role, frozen_cutoff=cutoff)
        row = branch.audit_pair(trial, base, pair, (1000., 0., 0.), role=role, frozen_target=cutoff)
        assert row["status"] == "complete" and row["attempted_arcs"] == 4, row
        assert decode(row["left_state_hex"], 7)[-1] == pytest.approx(m1, abs=1e-8, rel=0)
        assert decode(row["cutoff"], 7)[-1] == pytest.approx(m2, abs=1e-8, rel=0)
        pairs[role] = row
        confirmed = tmp_path / f"{role}-confirmation"
        confirmed.mkdir()
        branch.confirm_forward(trial, base, archive, manifest, pair, confirmed, role=role, frozen_target=cutoff)
        checked = branch.audit_confirmation(trial, base, pair, confirmed, role=role, frozen_target=cutoff)
        assert checked["confirmed"], checked
        confirmations[role] = checked
        write(confirmed / "verdict.json", checked)
        assert branch.audit_confirmation(trial, base, pair, confirmed, role=role, frozen_target=cutoff) == checked
        assert checked["attempted_arcs"] == 1 and checked["reused_native_arcs"] == 3
        assert checked["fixed_point_difference"]["position_m"] > 3000.
        assert math.dist(decode(checked["terminal_state_hex"], 7)[:3], analytic[:3]) < .001
        assert math.dist(decode(checked["terminal_state_hex"], 7)[3:6], analytic[3:]) < 1e-7
        assert read(confirmed / "reuse.json")["entry"] == row["left_state_hex"]
        if role == "T2":
            cutoff = row["cutoff"]
            bad_trial = Trial(controls, epochs, (phase + .01) % math.tau, trial.analytic_reserve_kg)
            wrong = tmp_path / "wrong-phase-prefix"
            wrong.mkdir()
            (wrong / "left").mkdir()
            for path in (pair / "left").iterdir():
                (wrong / "left" / path.name).write_bytes(path.read_bytes())
            write(wrong / "trial.json", bad_trial.record())
            failed = tmp_path / "wrong-phase-confirmation"
            failed.mkdir()
            branch.confirm_forward(bad_trial, base, archive, manifest, wrong, failed)
            refused = branch.audit_confirmation(bad_trial, base, wrong, failed)
            assert not refused["confirmed"] and refused["closure"]["position_m"] > 1000.
        extra = confirmed / "forward" / "unexpected.json"
        extra.touch()
        with pytest.raises(ValueError, match="unaccounted confirmation"):
            branch.audit_confirmation(trial, base, pair, confirmed, role=role, frozen_target=None if role == "T2" else cutoff)
        extra.unlink()
        altered = read(confirmed / "reuse.json")
        altered["entry"][0] = 0.0.hex()
        (confirmed / "reuse.json").unlink()
        write(confirmed / "reuse.json", altered)
        with pytest.raises(ValueError, match="reuse receipt"):
            branch.audit_confirmation(trial, base, pair, confirmed, role=role, frozen_target=None if role == "T2" else cutoff)
    assert branch.compare_profiles(pairs["T2"], pairs["T3"])["pass"]
    assert branch.compare_confirmations(confirmations["T2"], confirmations["T3"])["confirmed"]
    incomplete = branch.compare_confirmations(confirmations["T2"], None)
    assert not incomplete["confirmed"]
    assert incomplete["attempted_arcs"] == 1 and incomplete["reused_native_arcs"] == 3
    damaged = deepcopy(confirmations["T3"])
    damaged["endpoint"]["vehicle"][0] = (float.fromhex(damaged["endpoint"]["vehicle"][0]) + 11.).hex()
    assert not branch.compare_confirmations(confirmations["T2"], damaged)["confirmed"]
    damaged = deepcopy(confirmations["T3"])
    damaged["cutoff"][-1] = 1000.0.hex()
    with pytest.raises(ValueError, match="target|lineage"):
        branch.compare_confirmations(confirmations["T2"], damaged)




def test_terminal_orbit_gates_use_exact_stored_binary64_operands() -> None:
    target = words((0.,) * 6 + (100.,))
    actual = [1000., 0., 0., .01, 0., 0., 100.]
    assert branch._terminal_closure(words(tuple(actual)), target)["pass"]
    for index in (0, 3):
        broken = actual.copy()
        broken[index] = math.nextafter(broken[index], math.inf)
        assert not branch._terminal_closure(words(tuple(broken)), target)["pass"]



def test_cancellation_keeps_published_arc_and_stops_before_next_native_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    trial, base, _ = artificial()
    archive = SimpleNamespace(candidate=SimpleNamespace(candidate_id="manufactured"),
                              scenario=SimpleNamespace(spacecraft=None))
    prepared: list[object] = []
    cancel = False

    def setup(*args: object) -> Any:
        prepared.append(args)
        return SimpleNamespace(seed=SimpleNamespace(as_record=lambda: base["seed"]),
                               manifest=base["manifest"])

    def evaluate(*args: Any, **kwargs: Any) -> None:
        nonlocal cancel
        cancel = True  # Notification arrives during the manufactured first arc.
        args[4](0, {"attempted": True, "entry": "independent manufactured raw arc"})
        pytest.fail("another forward arc started after cancellation")

    monkeypatch.setattr(branch.native, "prepare", setup)
    monkeypatch.setattr(branch.trajectory, "_prepare_burn_controls", lambda *args: trial.controls)
    monkeypatch.setattr(branch.forward, "evaluate", evaluate)
    with pytest.raises(KeyboardInterrupt, match="cancellation requested"):
        branch.fly(trial, base, archive, base["manifest"], tmp_path, cancelled=lambda: cancel)
    assert len(prepared) == 1
    assert branch.evidence.compressed(tmp_path / "left/arc-0.json.gz") == {
        "attempted": True, "entry": "independent manufactured raw arc"}
    assert {p.name for p in (tmp_path / "left").iterdir()} == {"arc-0.json.gz"}
    assert not (tmp_path / "right").exists()
    with pytest.raises(KeyboardInterrupt, match="cancellation requested"):
        branch.fly(trial, base, archive, base["manifest"], tmp_path / "never-started",
                   cancelled=lambda: True)
    assert len(prepared) == 1 and not (tmp_path / "never-started").exists()


def test_cancelled_confirmation_retains_exact_prefix_without_starting_new_arc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    trial, base, left = artificial()
    source = tmp_path / "source"
    (source / "left").mkdir(parents=True)
    original = b"independent exact prefix bytes\n"
    (source / "left/profile.json").write_bytes(original)
    output = tmp_path / "confirmation"
    output.mkdir()
    monkeypatch.setattr(branch, "_read_left", lambda *args: (
        {"status": "complete", "attempted_arcs": 3}, [{"history": [left]}]))

    def forbidden(*args: object) -> None:
        pytest.fail("cancelled confirmation started native preparation")

    monkeypatch.setattr(branch.native, "prepare", forbidden)
    with pytest.raises(KeyboardInterrupt, match="cancellation requested"):
        branch.confirm_forward(trial, base, SimpleNamespace(), base["manifest"], source,
                               output, cancelled=lambda: True)
    assert (output / "left/profile.json").read_bytes() == original
    assert read(output / "reuse.json")["entry"] == left["vehicle"]
    assert not (output / "forward").exists()
