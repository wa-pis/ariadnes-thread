"""Static real-input custody and manufactured native two-arc carry."""

from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import trajectory as physical
from space_nav.research_e33.admission import load_archive
from space_nav.research_e36 import trial as e36
from space_nav.research_e37 import flight
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch import inputs, workflow
from space_nav.research_native_epoch.capture import CaptureSession, EpochCaptureError, qualified_clock
from native_epoch_clock_contract import Refusal, assert_exact_refusal, installed_clock_refusal
from test_native_terminal_workflow import epoch_source_compatibility, static_terminal_plan

ROOT = Path(__file__).resolve().parents[1]


def assert_saved_plan(bundle: dict[str, Any]) -> None:
    """Keep every original saved-plan assertion independent of clock admission."""
    plan = workflow.saved_plan(bundle)
    assert plan['case'] == 'case-00000039' and plan['last_accepted'] == 'case-00000030'
    assert plan['arcs'] == ['departure-burn', 'day-coast']
    assert bundle['burn']['complete'] and bundle['burn']['native_epochs'][1]['actual'] == plan['epochs'][1]
    if bundle.get('current_source_refusal') is None:
        assert set(bundle['compatibility']['changed']) <= inputs.ALLOWED
    else:
        expected, refusal = epoch_source_compatibility()
        assert bundle['compatibility'] == expected
        assert bundle['current_source_refusal'] == refusal
        assert_saved_source_refusal(bundle['compatibility'], refusal)


def assert_saved_source_refusal(compatibility: dict[str, Any], refusal: str | None) -> None:
    """Keep the original first source guard; additions precede existing changes."""
    disallowed_additions = {name for name in compatibility['new']
                            if not name.startswith('src/space_nav/research_native_epoch/')}
    if disallowed_additions:
        assert refusal == 'ValueError: E37: unrelated new source'
    else:
        assert refusal == 'ValueError: E37: unrelated physical/source modification'
        assert not set(compatibility['changed']) <= inputs.ALLOWED


@pytest.mark.parametrize('addition, changed, expected', [
    ('src/space_nav/research_e41/continuation.py', 'src/space_nav/trajectory.py',
     'ValueError: E37: unrelated new source'),
    ('src/space_nav/research_e41/continuation.py', 'src/space_nav/research_e37/flight.py',
     'ValueError: E37: unrelated new source'),
    ('src/space_nav/research_native_epoch/allowed_probe.py', 'src/space_nav/trajectory.py',
     'ValueError: E37: unrelated physical/source modification'),
])
def test_saved_source_refusal_preserves_first_actual_guard_and_rejects_wrong_reason(
    tmp_path: Path, addition: str, changed: str, expected: str,
) -> None:
    """Compare independent delta operands with the unchanged production guard."""
    for name in ('src/space_nav/trajectory.py', 'src/space_nav/research_e37/flight.py'):
        path = tmp_path/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'original manufactured source\n')
    original = {p.relative_to(tmp_path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (tmp_path/'src/space_nav').rglob('*.py')}
    (tmp_path/changed).write_bytes(b'changed manufactured source\n')
    added = tmp_path/addition
    added.parent.mkdir(parents=True, exist_ok=True)
    added.write_bytes(b'added manufactured source\n')
    delta = {'new': {addition: hashlib.sha256(added.read_bytes()).hexdigest()},
             'changed': {changed: {'old': original[changed],
                                  'new': hashlib.sha256((tmp_path/changed).read_bytes()).hexdigest()}}}
    with pytest.raises(ValueError) as caught:
        inputs.source_compatibility(tmp_path, original)
    actual = f'{type(caught.value).__name__}: {caught.value}'
    assert actual == expected
    assert_saved_source_refusal(delta, actual)
    # The other original message must fail even when both source categories
    # violate the historical scope: a later refusal cannot replace the first.
    wrong = ('ValueError: E37: unrelated physical/source modification'
             if expected.endswith('unrelated new source') else 'ValueError: E37: unrelated new source')
    with pytest.raises(AssertionError):
        assert_saved_source_refusal(delta, wrong)


def test_saved_source_refusal_cannot_claim_changed_existing_failure_for_allowed_delta(tmp_path: Path) -> None:
    name = 'src/space_nav/research_e37/flight.py'
    path = tmp_path/name
    path.parent.mkdir(parents=True)
    path.write_bytes(b'original manufactured source\n')
    original = {name: hashlib.sha256(path.read_bytes()).hexdigest()}
    path.write_bytes(b'changed manufactured source\n')
    delta = inputs.source_compatibility(tmp_path, original)
    assert set(delta['changed']) <= inputs.ALLOWED and not delta['new']
    with pytest.raises(AssertionError):
        assert_saved_source_refusal(delta, 'ValueError: E37: unrelated physical/source modification')


def static_saved_bundle() -> dict[str, Any]:
    """Authenticate historical custody without manufacturing current clock authority."""
    historical = static_terminal_plan()
    design = read(ROOT / inputs.DESIGN)
    assert design['base_revision'] == inputs.OLD_HEAD
    campaign = ROOT / 'docs/adr/experiments/0445/campaign'
    base = read(campaign / 'base.json')
    case = campaign / 'observations/case-00000039'
    observation, trial = read(case / 'observation.json'), read(case / 'pair/trial.json')
    burn, coast = (inputs.compressed(case / f'pair/left/arc-{i}.json.gz') for i in (0, 1))
    assert read(case / 'context.json') == base and observation['trial'] == trial
    assert observation['status'] == 'blocked' and observation['attempted_arcs'] == 2
    assert observation['error'] == {
        'type': 'ValueError', 'stage': 'day-coast',
        'message': 'actual native boundary differs from the scheduled constructor'}
    assert burn['complete'] is True and coast['complete'] is False
    assert burn['end'] == coast['entry']
    assert burn['native_epochs'][1] == {'actual': trial['epochs'][1], 'scheduled': trial['epochs'][1]}
    result = read(campaign / 'result.json')
    assert result['last_accepted'] == 'case-00000030' and result['orbit_closure'] is False
    binding = [pin for name, pin in design['installed_source_sha256'].items()
               if name.endswith('/tudatpy/astro/time_representation/expose_time_representation.cpp')]
    assert binding == [historical['clock']['binding_source_sha256']]
    return {'original_base': base, 'trial': trial, 'burn': burn,
            'last_accepted': result['last_accepted'],
            'compatibility': historical['compatibility']['E41'],
            'current_source_refusal': historical['consumed_epoch_scope_refusal'],
            'historical_clock': historical['clock']}


def saved_admission_refusal() -> Refusal | None:
    """Account for installed source checks that precede the real clock guard."""
    design = read(ROOT / inputs.DESIGN)
    installed = ('include/tudat/basics/timeType.h',
                 'lib/python3.12/site-packages/tudatpy/astro/time_representation/expose_time_representation.cpp')
    for name, pin in design['installed_source_sha256'].items():
        suffix, = (suffix for suffix in installed if name.endswith('/' + suffix))
        try:
            raw = (Path(sys.prefix) / suffix).read_bytes()
        except OSError as error:
            return Refusal(type(error), str(error))
        if hashlib.sha256(raw).hexdigest() != pin:
            return Refusal(ValueError, 'E37: installed Time source changed')
    _, source_refusal = epoch_source_compatibility()
    if source_refusal is not None:
        assert source_refusal.startswith('ValueError: ')
        return Refusal(ValueError, source_refusal.removeprefix('ValueError: '))
    return installed_clock_refusal(Path(sys.prefix))


@pytest.mark.live
def test_saved_admission_keeps_case39_and_historical_center_separate() -> None:
    assert_saved_plan(static_saved_bundle())
    refusal = saved_admission_refusal()
    if refusal is not None:
        assert_exact_refusal(lambda: inputs.admit(ROOT), refusal)
        return
    bundle = inputs.admit(ROOT)
    assert_saved_plan(bundle)
    assert bundle['clock']['binding_source_sha256'] == dict(qualified_clock())['binding_source_sha256']


def test_scientific_prefix_includes_every_legacy_field() -> None:
    original = inputs.compressed(ROOT/'docs/adr/experiments/0445/campaign/observations/case-00000039/pair/left/arc-0.json.gz')
    assert workflow.scientific_prefix(original) == original
    damaged = deepcopy(original)
    damaged['checks'] += 1
    assert workflow.scientific_prefix(damaged) != original


def manufactured_native_two_arc_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, require_qualified: bool = False,
) -> None:
    """Always execute native propagation; arm capture only with genuine qualification."""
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
    refusal = installed_clock_refusal(Path(sys.prefix))
    if refusal is not None and not require_qualified:
        assert_exact_refusal(qualified_clock, refusal)
        capture_dir = tmp_path / 'refused-capture'
        capture_dir.mkdir()
        with pytest.raises(EpochCaptureError, match='^native epoch capture clock qualification failed$') as caught:
            with CaptureSession(capture_dir, {'test': 'manufactured-two-arc-refusal'}):
                pytest.fail('unqualified native clock entered a capture session')
        cause = caught.value.__cause__
        assert type(cause) is refusal.error_type and str(cause) == refusal.message
        assert list(capture_dir.iterdir()) == []
        assert not (tmp_path / 'armed').exists()
        return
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


@pytest.mark.live
def test_manufactured_native_two_arc_entry_and_independent_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    manufactured_native_two_arc_entry(tmp_path, monkeypatch)


@pytest.mark.archive
def test_strict_historical_saved_epoch_positive() -> None:
    """Require original saved admission and binding assertions on the qualified build."""
    bundle = inputs.admit(ROOT)
    assert_saved_plan(bundle)
    assert bundle['clock']['binding_source_sha256'] == dict(qualified_clock())['binding_source_sha256']


@pytest.mark.archive
def test_strict_historical_manufactured_native_epoch_positive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Require all six genuine native witnesses and the original independent audit."""
    manufactured_native_two_arc_entry(tmp_path, monkeypatch, require_qualified=True)
