"""Static real-input custody and manufactured native two-arc carry."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import trajectory as physical
from space_nav.research_e33.admission import load_archive
from space_nav.research_e36 import trial as e36
from space_nav.research_e37 import flight
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch import inputs, workflow
from space_nav.research_native_epoch.capture import qualified_clock

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.live
def test_saved_admission_keeps_case39_and_historical_center_separate() -> None:
    bundle = inputs.admit(ROOT)
    plan = workflow.saved_plan(bundle)
    assert plan['case'] == 'case-00000039' and plan['last_accepted'] == 'case-00000030'
    assert plan['arcs'] == ['departure-burn', 'day-coast']
    assert bundle['burn']['complete'] and bundle['burn']['native_epochs'][1]['actual'] == plan['epochs'][1]
    assert set(bundle['compatibility']['changed']) <= inputs.ALLOWED
    assert bundle['clock']['binding_source_sha256'] == dict(qualified_clock())['binding_source_sha256']


def test_scientific_prefix_includes_every_legacy_field() -> None:
    original = inputs.compressed(ROOT/'docs/adr/experiments/0445/campaign/observations/case-00000039/pair/left/arc-0.json.gz')
    assert workflow.scientific_prefix(original) == original
    damaged = deepcopy(original)
    damaged['checks'] += 1
    assert workflow.scientific_prefix(damaged) != original


@pytest.mark.live
def test_manufactured_native_two_arc_entry_and_independent_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import numpy as np
    from tudatpy.dynamics import environment_setup, propagation_setup

    states = {name: (1e11 * (i+1), 0., 0., 0., float(i), 0.)
              for i, name in enumerate(physical.PHYSICAL_BODY_NAMES)}
    radii = [dict(body=name, guard_radius_m=max(vector))
             for name, vector in physical._PINNED_COLLISION_RADII_M]
    settings = environment_setup.BodyListSettings('SSB', 'J2000')
    for name, state in states.items():
        settings.add_empty_settings(name)
        settings.get(name).ephemeris_settings = environment_setup.ephemeris.constant(np.asarray(state), 'SSB', 'J2000')
        settings.get(name).gravity_field_settings = environment_setup.gravity_field.central(1.)
    settings.add_empty_settings('Spacecraft')
    settings.get('Spacecraft').constant_mass = 2000.
    t0 = 981189613.3699546
    epochs = (t0, t0+.125, t0+.5, t0+1, t0+1.125)
    moon = states['Moon']
    initial = (moon[0]+1837400, 0., 0., 0., moon[4]+1633.5, 0.)
    controls = (0., 0., .125, 0., 0., .125)
    seed_record = {'candidate_id':'d0004-t0001', 'initial_state_si_hex':e36.words(initial),
                   'initial_mass_kg_hex':2000.0.hex(), 'dry_mass_kg_hex':500.0.hex(),
                   'thrust_n_hex':1000.0.hex(), 'isp_s_hex':450.0.hex(),
                   'resources':{'qualification_sha256':'b'*64}}
    seed = SimpleNamespace(candidate=SimpleNamespace(candidate_id='d0004-t0001'),
        scenario=load_archive(ROOT).scenario, initial_mass_kg=2000., initial_state_si=initial,
        resources=SimpleNamespace(qualification_sha256='b'*64), sha256=e36.digest(seed_record))

    def setup() -> Any:
        return SimpleNamespace(seed=seed, environment=SimpleNamespace(
            bodies=environment_setup.create_system_of_bodies(settings), origin='SSB', orientation='J2000',
            initial_epoch_tdb_s=t0, final_epoch_tdb_s=epochs[-1],
            collision_resource=SimpleNamespace(surfaces=tuple(SimpleNamespace(**r) for r in radii))))

    original_install = physical._install_tnw_engine
    installed: list[str] = []

    def install(*args: Any, **kwargs: Any) -> Any:
        installed.append(original_install(*args, **kwargs))
        return installed[-1]

    def forces(candidate: str, env: Any, *, burn_id: str | None) -> Any:
        spec = {'Spacecraft': {body:[propagation_setup.acceleration.point_mass_gravity()] for body in ('Moon','Mars')}}
        if burn_id is not None:
            spec['Spacecraft']['Spacecraft'] = [propagation_setup.acceleration.thrust_from_engine(installed[-1])]
        return propagation_setup.create_acceleration_models(env.bodies, spec, ['Spacecraft'], ['SSB'])

    monkeypatch.setattr(physical, '_install_tnw_engine', install)
    monkeypatch.setattr(physical, '_build_arc_force_models', forces)
    saved = {'epochs':e36.words(epochs),'controls_hex':e36.words(controls)}
    reference: list[dict[str, Any]] = []
    folder = tmp_path/'unarmed'
    folder.mkdir()
    row = flight.evaluate(setup(), saved, e36.T2, folder, lambda i,a:reference.append(a),
                          approach_only=True, stop_after_day=True)
    assert row['status'] == 'complete' and row['attempted_arcs'] == 2, row['error']
    bundle = {'trial': saved|{'phase_hex':0.0.hex()}, 'burn':reference[0],
              'clock':dict(qualified_clock()), 'last_accepted':'case-00000030'}
    base = {'seed':seed_record, 'manifest':{'forces':{'collision':{'surfaces':radii}}}}
    root = tmp_path/'armed'
    root.mkdir()
    identity = {'test':'manufactured-two-arc', 'profile':e36.T2}
    workflow.collect(root,bundle,base,setup(),workflow.NativeBoundary(),identity)
    result = read(root/'result.json')
    assert result['row']['status'] == 'complete' and result['attempted_arcs'] == 2, result
    assert result['prefix_match'] is True
    assert len(read(root/'capture.json')['checks']) == 6
    verdict = workflow.audit_records(root,bundle,base,identity)
    assert verdict['outcome'] == 'diagnostic-not-reproduced' and verdict['artifact_valid']
    assert all(r['artifact_valid'] and r['exact_witness_valid'] for r in verdict['checks'])
    assert not verdict['target_closure'] and not verdict['physical_validation']
