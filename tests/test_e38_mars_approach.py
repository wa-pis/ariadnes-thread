"""E38 archive and native signed-time controls; no retained arc is dispatched."""

from copy import deepcopy
import math
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from test_historical_ci_admission import admitted_or_static, cold_saved_result

from space_nav import trajectory as physical
from space_nav.research_e33.admission import load_archive
from space_nav.research_e36.trial import decode, digest, mass_rate, words
from space_nav.research_e37.inputs import read
from space_nav.research_e38 import evidence as ev, flight
from space_nav.research_e38.__main__ import assess_role
from space_nav.research_e39.screen import DAY_S, verify_coast

ROOT = Path(__file__).resolve().parents[1]


def test_archive_tangent_and_cold_unqualified_dispatch(tmp_path: Path) -> None:
    def launch(*args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, "-IB", "-m", "space_nav.research_e38", *args],
                              capture_output=True, check=False)

    output = tmp_path/"saved.json"
    status = launch("saved", str(output), str(ROOT))
    saved = cold_saved_result(status, output, ROOT, "E38-output")
    assert saved["tangential_fraction"] == pytest.approx(0.856008, abs=1e-6)
    thrust = float.fromhex(saved["original"]["thrust_n_hex"])
    old = ev.measure(saved["left"]["T2"], saved["original"]["goal"], 0.0, saved["tangential_fraction"], thrust)
    assert old["thrust_only_power_w_kg"] == pytest.approx(1942, abs=1)
    assert saved["phase_rad"] == 2.0096973415706563
    assert decode(saved["saved"]["epochs"][3:], 2) == (997013392.2303905, 997016522.4608637)
    denied = tmp_path/"denied"
    status = launch("run", str(denied), str(ROOT))
    assert status.returncode == 2 and b"qualified receipt" in status.stderr and not denied.exists()


def test_archive_phase_mass_and_resource_drift() -> None:
    saved = admitted_or_static(ROOT, "E38", ev.anchor)
    prior = read(ROOT/"docs/adr/experiments/0437/inputs.json")
    vehicle = load_archive(ROOT).scenario.spacecraft
    direction = physical._direction_tnw_from_angles(*decode(saved["saved"]["controls_hex"][3:5], 2))
    frozen = ev.freeze(saved, prior["seed"], prior["manifest"], mass_rate(vehicle), direction[0])
    pin = prior["manifest"]["qualification_sha256"]
    ev.verify_context(frozen, saved, pin)
    for key in ["phase", "mass", "force"]:
        row = deepcopy(frozen)
        if key == "phase":
            row["saved"]["phase_rad"] = math.nextafter(saved["phase_rad"], math.inf)
        if key == "mass":
            row["cutoff"][-1] = saved["left"]["T2"]["vehicle"][-1]
        if key == "force":
            row["manifest"]["forces"]["harmonics"] = []
        with pytest.raises(ValueError, match="seed|mass|resources"):
            ev.verify_context(row, saved, pin)


def test_independent_local_geometry_and_exact_limits() -> None:
    sample = {"epoch": 12.0.hex(), "mars": words((40., 5., 10., 2., 3., 4.)),
              "vehicle": words((44., 5., 10., 0., 4., 4., 9.))}
    goal = {"gm_m3_s2": 1.0, "inclination_rad": math.pi/2, "raan_rad": 0.0}
    out = ev.measure(sample, goal, 2.0, -0.5, 18)
    assert out["radius_m"] == 4 and out["height_above_guard_m"] == 2
    assert out["angular_momentum_m2_s"] == (0, 0, 4)
    assert out["radial_m_s"] == -2 and out["energy_j_kg"] == pytest.approx(2.25)
    assert out["thrust_only_power_w_kg"] == pytest.approx(-math.sqrt(5))
    assert out["plane_angle_rad"] == pytest.approx(math.pi/2)
    assert out["local_approach"] == "incoming-positive-energy"
    bound = ev.measure(sample, goal | {"gm_m3_s2": 100.0}, 2.0, 0.5, 18)
    assert bound["energy_j_kg"] == pytest.approx(-22.5)
    assert bound["local_approach"] == "not-incoming-positive-energy"
    origin = words((0.,)*7)
    boundary = (10., 0., 0., 1e-4, 0., 0., 1e-6)
    assert ev.compare(words(boundary), origin)["pass"] is True
    for i in [0, 3, 6]:
        excess = list(boundary)
        excess[i] = math.nextafter(boundary[i], math.inf)
        assert ev.compare(words(tuple(excess)), origin)["pass"] is False


@pytest.mark.parametrize("eligible", [True, False])
def test_forward_must_use_frozen_target_and_follow_reverse_gate(
    eligible: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from space_nav.research_e38 import __main__ as cli

    (tmp_path/"T3/reverse").mkdir(parents=True)
    frozen = words((0.,)*7)
    computed = words(((1. if eligible else 11.), 0., 0., 0., 0., 0., 0.))
    cutoff = words((100., 0., 0., 0., 0., 0., 0.))

    def leg(root: Path, context: dict[str, Any], role: str, kind: str, entry: list[str]) -> dict[str, Any]:
        assert root == tmp_path and role == "T3" and context["cutoff"] == cutoff
        assert entry == (cutoff if kind == "reverse" else frozen)
        return {"end": computed if kind == "reverse" else cutoff}

    monkeypatch.setattr(cli, "read_leg", leg)
    if eligible:
        with pytest.raises(ValueError, match="missing forward"):
            assess_role(tmp_path, {"cutoff": cutoff}, "T3", frozen)
        (tmp_path/"T3/forward").mkdir()
    result = assess_role(tmp_path, {"cutoff": cutoff}, "T3", frozen)
    assert result["round_trip_pass"] is eligible
    if not eligible:
        (tmp_path/"T3/forward").mkdir()
        with pytest.raises(ValueError, match="extra dispatch"):
            assess_role(tmp_path, {"cutoff": cutoff}, "T3", frozen)


@pytest.mark.live
@pytest.mark.parametrize("role", ev.ROLES)
def test_controlled_native_reverse_forward_and_guards(
    role: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup

    states = {b: (i * 3e10, 0., 0., 0., 0., 0.) for i, b in enumerate(physical.PHYSICAL_BODY_NAMES, 1)}
    mars = states["Mars"]
    radii = [dict(body=b, guard_radius_m=max(r)) for b, r in physical._PINNED_COLLISION_RADII_M]
    t = 997013392.2303905
    span = 997016522.4608637-t
    epochs = (t-100., t-99., t-98., t, t+span)
    control = (0., 0., 1., 0., 0., span)
    scenario = load_archive(ROOT).scenario
    vehicle = scenario.spacecraft
    initial = (mars[0]+5e6, 0., 0., 0., 3000., 0., 1400.)
    q = mass_rate(vehicle)
    mf = initial[-1]-q*span
    ratio = math.log(initial[-1]/mf)
    exhaust = vehicle.max_thrust_n/q
    # Analytic velocity-aligned thrust with variable mass. The fixture's Mars
    # gravity (GM = 1 SI) changes the speed by < 1.3e-10 m/s over this interval.
    target = words((initial[0], initial[4]*span+exhaust/q*(initial[-1]-mf-mf*ratio), 0.,
                    0., initial[4]+exhaust*ratio, 0., mf))
    settings = environment_setup.BodyListSettings("SSB", "J2000")
    for body, state in states.items():
        settings.add_empty_settings(body)
        settings.get(body).ephemeris_settings = environment_setup.ephemeris.constant(np.asarray(state), "SSB", "J2000")
        settings.get(body).gravity_field_settings = environment_setup.gravity_field.central(1.)
    settings.add_empty_settings("Spacecraft")
    settings.get("Spacecraft").constant_mass = initial[-1]
    rec = {"candidate_id": "d0004-t0001", "thrust_n_hex": vehicle.max_thrust_n.hex(),
           "dry_mass_kg_hex": vehicle.dry_mass_kg.hex(), "resources": {"qualification_sha256": "b"*64},
           "goal": {"gm_m3_s2": 1., "inclination_rad": 0., "raan_rad": 0., "body_state_si": list(mars)}}
    seed = SimpleNamespace(candidate=SimpleNamespace(candidate_id=rec["candidate_id"]), scenario=scenario,
                           sha256=digest(rec), resources=SimpleNamespace(**rec["resources"]))
    data = {"saved": {"epochs": words(epochs), "controls_hex": words(control)},
            "left": {role: {"mars": words(mars), "vehicle": words(initial)}}}
    context = {"saved": data, "seed": rec, "cutoff": target, "mass_rate": q.hex(),
               "manifest": {"forces": {"collision": {"surfaces": radii},
                                       "harmonics": [{"body": "Mars", "orbit_shape_radius_m": 3389500.}]}}}

    def setup() -> Any:
        env = SimpleNamespace(bodies=environment_setup.create_system_of_bodies(settings), origin="SSB",
                              orientation="J2000", initial_epoch_tdb_s=t-DAY_S-1., final_epoch_tdb_s=epochs[-1],
                              collision_resource=SimpleNamespace(surfaces=tuple(SimpleNamespace(**r) for r in radii)))
        return SimpleNamespace(seed=seed, environment=env)

    def forces(candidate: str, env: Any, *, burn_id: str | None) -> Any:
        acc = propagation_setup.acceleration
        models = {"Mars": [acc.point_mass_gravity()]}
        if burn_id is not None:
            models["Spacecraft"] = [acc.thrust_from_all_engines()]
        return propagation_setup.create_acceleration_models(env.bodies, {"Spacecraft": models}, ["Spacecraft"], ["SSB"])

    monkeypatch.setattr(physical, "_build_arc_force_models", forces)
    reverse_path = tmp_path/"reverse"
    reverse_path.mkdir()
    backward = flight.evaluate(setup(), context, role, "reverse", target, reverse_path)
    assert backward["status"] == "complete", backward["error"]
    result = ev.check_leg(backward, context, role, "reverse", target, reverse_path/"tnw-refusal.json")
    assert result["geometry"]["epoch"] == t.hex()
    assert result["geometry"]["thrust_only_power_w_kg"] > 0
    assert result["approach_difference"]["position_m"] < 1e-4
    assert result["approach_difference"]["speed_m_s"] < 1e-8
    assert result["approach_difference"]["mass_kg"] < 1e-8
    assert result["minimum_sampled_height_above_guard_m"] > 0

    forward_path = tmp_path/"forward"
    forward_path.mkdir()
    forward = flight.evaluate(setup(), context, role, "forward", result["end"], forward_path)
    assert forward["status"] == "complete", forward["error"]
    checked = ev.check_leg(forward, context, role, "forward", result["end"], forward_path/"tnw-refusal.json")
    assert ev.compare(checked["end"], target)["pass"] is True
    assert decode(forward["end"], 7)[-1] < decode(backward["end"], 7)[-1]
    for key in ["epoch", "mass", "frame"]:
        altered, ctx = deepcopy(backward), deepcopy(context)
        if key == "epoch":
            altered["epochs"][-1]["actual"] = math.nextafter(t, math.inf).hex()
        elif key == "mass":
            ctx["mass_rate"] = (-q).hex()
        else:
            altered["history"][-1]["mars"][3] = 100.0.hex()
        with pytest.raises(ValueError, match="epoch|endpoint|mass|frame"):
            ev.check_leg(altered, ctx, role, "reverse", target, reverse_path/"tnw-refusal.json")

    bad = [*target]
    bad[0] = (mars[0]+1e6).hex()
    bad[1] = 0.0.hex()
    rejected_path = tmp_path/"rejected"
    rejected_path.mkdir()
    rejected = flight.evaluate(setup(), context, role, "reverse", bad, rejected_path)
    assert rejected["status"] == "guard-refused" and rejected["attempted"] is False
    checked = ev.check_leg(rejected, context, role, "reverse", bad, rejected_path/"tnw-refusal.json")
    assert checked["end"] is None and checked["rejected"]["reason"] == "rejected-impact:Mars"


    degenerate = words((*decode(target[:3], 3), 0., 0., 0., mf))
    refusal_path = tmp_path/"tnw"
    refusal_path.mkdir()
    refusal = flight.evaluate(setup(), context, role, "reverse", degenerate, refusal_path)
    assert refusal["status"] == "tnw-refused", refusal["error"]
    verified = ev.check_leg(refusal, context, role, "reverse", degenerate, refusal_path/"tnw-refusal.json")
    assert verified["status"] == "tnw-refused" and verified["attempted"] and verified["end"] is None

    coast_path = tmp_path/"coast"
    coast_path.mkdir()
    co = flight.evaluate(setup(), context, role, "reverse", initial_words := words(initial), coast_path,
                         coast_duration_s=DAY_S)
    assert co["status"] == "complete", co["error"]
    # With GM=1 and radius >=5 Mm, the acceleration is at most 4e-14 m/s².
    # Its endpoint displacement stays below 0.00015 m in this toy coast.
    ideal = words((initial[0], -DAY_S*initial[4], 0., *initial[3:6]))
    ref = {"epoch": (t-DAY_S).hex(), "ssb": ideal}
    verified = verify_coast(co, context, role, initial_words, ref, (1., 0., 0.), -1.)
    assert verified["position_m"] < 2e-4 and verified["speed_m_s"] < 4e-9
    assert verified["end"][-1] == initial_words[-1]
    co["epochs"][-1]["actual"] = math.nextafter(t-DAY_S, math.inf).hex()
    with pytest.raises(ValueError, match="native boundaries"):
        verify_coast(co, context, role, initial_words, ref, (1., 0., 0.), -1.)
