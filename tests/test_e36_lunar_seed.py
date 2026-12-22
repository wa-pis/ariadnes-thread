"""E36 saved preflight, independent analytic reference and sampled guard contract."""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e36 import audit, trial as seed
from space_nav import trajectory as physical
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e33.admission import load_archive
from space_nav.research_precision_profiles import get_profile

ROOT = Path(__file__).resolve().parents[1]


def test_real_archive_admits_exactly_eighteen_positive_work_commands() -> None:
    raw = seed.archived_seed(ROOT)
    archive = load_archive(ROOT)
    start, _, _, end = seed.decode(raw["epochs_tdb_s_hex"], 4)
    commands = seed.commands(raw)
    assert [c.id for c in commands] == ["A-5", *(
        f"{series}-{i}" for series in "AB" for i in range(1, 10) if (series, i) != ("A", 5)
    )]
    assert len({c.values for c in commands}) == 18
    assert commands[0].values[:3] == (0.0, 0.0, seed.decode(raw["controls_hex"], 6)[2])
    for command in commands:
        cutoff, horizon, arrival_span = seed.admit_command(
            archive.candidate.candidate_id, archive.scenario.spacecraft, start, end, command)
        assert horizon-start == 86400
        assert command.values[3:] == seed.decode(raw["controls_hex"], 6)[3:]
        reserve = 1500-1000/(9.80665*450)*((cutoff-start)+arrival_span)
        assert reserve == pytest.approx(198.2196974 if command.id[0] == "A" else 65.5469677, abs=1e-6)
    coeff = [physical._direction_tnw_from_angles(*c.values[:2]) for c in commands[:5]]
    assert min(c[0] for c in coeff) >= 0.90767
    assert coeff[0] == (1, 0, 0)
    assert coeff[1][1] < 0 < coeff[3][1]  # N points inward at the fixed ignition.


@pytest.mark.parametrize("ecc", [0.0, 0.42, 0.9])
def test_independent_analytic_reference_recovers_known_eccentric_anomaly(ecc: float) -> None:
    a, gm, E = 1.57e11, 1.327e20, 0.734
    init = (a*(1-ecc),0.0,0.0,0.0,math.sqrt(gm/a*(1+ecc)/(1-ecc)),0.0)
    dt = (E-ecc*math.sin(E))*math.sqrt(a**3/gm)
    factor = math.sqrt(1-ecc*ecc)
    velocity_scale = math.sqrt(gm/a)/(1-ecc*math.cos(E))
    expected = (a*(math.cos(E)-ecc),a*factor*math.sin(E),0.0,
                -velocity_scale*math.sin(E),velocity_scale*factor*math.cos(E),0.0)
    got = audit._elliptic_fg(init,dt,gm)
    assert math.dist(got[:3],expected[:3]) < 0.001
    assert math.dist(got[3:],expected[3:]) < 1e-6


def _arc() -> dict[str, Any]:
    return {"checks": 0, "accepted_checks": [], "history": [], "last_admissible": None,
            "lowest_sample": None, "first_rejected": None}


def _guard_fixture() -> tuple[Any, dict[str, tuple[float, ...]], dict[str, float], list[str]]:
    order: list[str] = []
    states = {name: (1e11*(i+1), 0.0, 0.0, 0.0, float(i), 0.0)
              for i, name in enumerate(physical.PHYSICAL_BODY_NAMES)}
    radii = {name: max(vector) for name, vector in physical._PINNED_COLLISION_RADII_M}

    def body(name: str) -> Any:
        def array(epoch: float) -> tuple[float, ...]:
            assert 0.0 <= epoch <= 10.0
            order.append(name)
            return states[name]
        return SimpleNamespace(ephemeris=SimpleNamespace(cartesian_state=array))

    environment = SimpleNamespace(bodies=SimpleNamespace(get=body),
        origin="SSB", orientation="J2000", initial_epoch_tdb_s=0.0, final_epoch_tdb_s=10.0,
        collision_resource=SimpleNamespace(surfaces=tuple(
            SimpleNamespace(body=name, guard_radius_m=radii[name]) for name in states)))
    return environment, states, radii, order


@pytest.mark.parametrize("mass,why", [(510.0,"rejected-impact:Moon"), (500.0,"rejected-dry-mass")])
def test_first_guard_sample_and_no_extra_body_reads(mass: float, why: str) -> None:
    environment, states, radii, reads = _guard_fixture()
    budget = physical._RefinementBudget("artificial", 30.0)
    arc = _arc()
    ledger = seed.SampleLedger(500.0, arc)
    moon = states["Moon"]
    ignition = (moon[0]+1_837_400, *moon[1:5], 1633.0)
    guard_sample = (moon[0]+1_737_400, *moon[1:5], 1700.0)
    assert physical._classify_environment_trial_state(
        budget,environment,0.0,ignition,2000.0,500.0,observer=ledger.record) is None
    ledger.kind = "termination"
    unobserved = physical._classify_environment_trial_state(budget,environment,1.0,guard_sample,mass,500.0)
    observed = physical._classify_environment_trial_state(
        budget,environment,1.0,guard_sample,mass,500.0,observer=ledger.record)
    assert observed == unobserved == "rejected-impact:Moon"
    assert reads == list(states)*3
    assert arc["checks"] == 2 and arc["last_admissible"]["epoch"] == 0.0.hex()
    rejected = arc["first_rejected"]
    assert rejected["reason"] == audit.guard_reason(rejected,radii,500.0) == why
    assert rejected["epoch"] == 1.0.hex() and rejected["moon"] == seed.words(moon)
    assert audit.sample_metrics(rejected)[0] == 0.0


def test_audit_forbids_an_unsampled_or_changed_tnw_guard() -> None:
    environment, states, radii, _ = _guard_fixture()
    arc = _arc()
    ledger = seed.SampleLedger(500.0, arc)
    moon = states["Moon"]
    state = (moon[0]+10.0, *moon[1:])
    physical._classify_environment_trial_state(physical._RefinementBudget("artificial", 30.0),
        environment, 0.0, state, 501.0, 500.0, observer=ledger.record)
    refused = arc["first_rejected"]
    assert audit.guard_reason(refused,radii,500.0) == "rejected-impact:Moon"
    refused["bodies"]["Moon"][0] = 0.0.hex()
    with pytest.raises(ValueError,match="Moon mismatch"):
        audit.guard_reason(refused,radii,500.0)


@pytest.mark.live
@pytest.mark.parametrize("profile,impact", [(seed.T2,False), (seed.T3,False), (seed.T2,True)])
def test_native_two_arc_armed_guard_observer_on_artificial_moon(
    profile: seed.IntegrationProfileId, impact: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup

    env, states, radii, _ = _guard_fixture()
    settings = environment_setup.BodyListSettings("SSB", "J2000")
    for body, state in states.items():
        settings.add_empty_settings(body)
        settings.get(body).ephemeris_settings = environment_setup.ephemeris.constant(np.asarray(state), "SSB", "J2000")
        settings.get(body).gravity_field_settings = environment_setup.gravity_field.central(1.0)
    settings.add_empty_settings("Spacecraft")
    settings.get("Spacecraft").constant_mass = 2000.0
    env.bodies = environment_setup.create_system_of_bodies(settings)
    t0 = 981189613.3699546
    env.initial_epoch_tdb_s, env.final_epoch_tdb_s = t0, t0+100000.0
    normalized = load_archive(ROOT).scenario
    moon = states["Moon"]
    ignition = (moon[0]+(1_737_400.5 if impact else 1_837_400), 0.0, 0.0,
                -500.0 if impact else 0.0, moon[4] + 1633.5, 0.0)
    epochs = (t0,t0+0.125,t0+99999.875,t0+100000.0)
    receipt = {"candidate_id":"d0004-t0001", "epochs_tdb_s_hex":seed.words(epochs),
               "initial_state_si_hex":seed.words(ignition),"initial_mass_kg_hex":2000.0.hex(),
               "dry_mass_kg_hex":500.0.hex(), "thrust_n_hex":1000.0.hex(), "isp_s_hex":450.0.hex(),
               "resources":{"qualification_sha256":"b"*64,"moon_state":{
                   "position_m":[{"binary64":v.hex()} for v in moon[:3]],
                   "velocity_m_s":[{"binary64":v.hex()} for v in moon[3:]],
               }}}
    artificial_seed = SimpleNamespace(
        candidate=SimpleNamespace(candidate_id="d0004-t0001"), scenario=normalized,
        epochs_tdb_s=epochs, initial_mass_kg=2000.0, initial_state_si=ignition,
        resources=SimpleNamespace(qualification_sha256="b"*64), sha256=seed.digest(receipt))
    install = physical._install_tnw_engine
    installed = []

    def engine(*args: Any, **kwargs: Any) -> Any:
        installed.append(install(*args, **kwargs))
        return installed[-1]

    def accelerations(candidate: str, env: Any, *, burn_id: str | None) -> Any:
        spec = {"Spacecraft": {"Moon": [propagation_setup.acceleration.point_mass_gravity()]}}
        if burn_id is not None:
            spec["Spacecraft"]["Spacecraft"] = [propagation_setup.acceleration.thrust_from_engine(installed[-1])]
        return propagation_setup.create_acceleration_models(env.bodies, spec, ["Spacecraft"], ["SSB"])

    monkeypatch.setattr(physical,"_install_tnw_engine",engine)
    monkeypatch.setattr(physical,"_build_arc_force_models",accelerations)
    cmd = seed.Command("qualified-control",(0.0,0.0,0.125,0.0,0.0,0.125))
    data = seed.evaluate(SimpleNamespace(seed=artificial_seed, environment=env),cmd,profile,tmp_path)
    if impact:
        assert data["status"] == "guard-refused", data["error"]
        assert data["attempted_arcs"] == 1
        assert audit.check_row(data,cmd.record(),profile,receipt,{},radii,tmp_path/"tnw-refusal.json") is None
        first = audit.sample_summary(data["arcs"][0]["first_rejected"], cmd.values, powered=True)
        assert first["height_m"] <= 0 and first["direction_j2000"] is not None
        return
    assert data["status"] == "complete", data["error"]
    assert data["attempted_arcs"] == 2 and list(radii)[4] == "Moon"
    dep, coast = data["arcs"]
    assert dep["history"][0]["vehicle"] == seed.words((*artificial_seed.initial_state_si,2000.0))
    assert dep["end_si_hex"] == coast["history"][0]["vehicle"]
    assert dep["native_epochs"][-1] == coast["native_epochs"][0]
    assert dep["settings"] == get_profile(profile).settings_for("departure-burn")
    assert len(data["capture"]["admissions"]) == 1

    assert audit.check_row(data,cmd.record(),profile,receipt,{"state_si_hex":seed.words(ignition)},
                           radii,tmp_path/"tnw-refusal.json") is not None
    coast["native_epochs"][0]["actual"] = 0.0.hex()
    with pytest.raises(ValueError,match="epoch receipts"):
        audit.check_row(data,cmd.record(),profile,receipt,{},radii,tmp_path/"tnw-refusal.json")


def test_cold_entry_refuses_unqualified_dispatch_and_failed_process(tmp_path: Path) -> None:
    module = "space_nav.research_e36"
    output = tmp_path / "campaign"
    attempt = subprocess.run([sys.executable,"-IB","-m",module,"run",str(output),str(ROOT)],
                             capture_output=True,check=False)
    assert attempt.returncode != 0 and b"qualified receipt" in attempt.stderr and not output.exists()
    output.mkdir()
    (output / "process.json").write_bytes(encode({"status":"process-error","digests":{}}))
    blocked = subprocess.run([sys.executable,"-IB","-m",module,"audit",str(output),str(ROOT)],
                             capture_output=True,check=False)
    assert blocked.returncode != 0 and b"failed process" in blocked.stderr
    assert not (output / "audit.json").exists()
