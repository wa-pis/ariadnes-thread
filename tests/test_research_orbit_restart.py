"""E29 restart admission and cold chained blocks on manufactured closed evidence."""
from __future__ import annotations

from contextlib import nullcontext
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any
import zipfile

import pytest
from space_nav import research_native_closure_cli as maintained
from space_nav import research_orbit_audit as checker
from space_nav import research_orbit_cli as entry
from space_nav import research_sensitivity_cli as cli

from _e29_archives import closed_evidence, request_for
from test_research_native_closure_cli import _FACTORY
from artificial_clock import bounded_deadline


def _read(path: Path) -> dict[str, Any]:
    return cli._read(path)


def _put(path: Path, value: Any) -> None:
    path.write_bytes(cli._bytes(value))


def _invoke(path: Path) -> subprocess.CompletedProcess[str]:
    request = _read(path)
    return subprocess.run([sys.executable, '-I', '-B', '-m', maintained.MODULE,
                           'orbit-run', str(path), request['output']],
                          capture_output=True, text=True, timeout=1500)


def _close(path: Path, members: dict[str, bytes], *, schema: str = 'ariadna-e29-restart-closed-evidence-v1',
           ) -> dict[str, str]:
    inventory = {'schema': schema, 'base_revision': 'manufactured-only',
                 'files': {name: {'bytes': len(payload), 'sha256': sha256(payload).hexdigest()}
                           for name, payload in members.items()}}
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as capsule:
        for name, payload in members.items():
            capsule.writestr(name, payload)
        capsule.writestr('inventory.json', cli._bytes(inventory))
    return {'path': str(path), 'sha256': cli._digest(path)}


def _members(path: Path, bundle: dict[str, Any], process: subprocess.CompletedProcess[str],
             ) -> dict[str, bytes]:
    request = _read(path)
    output = Path(request['output'])
    result = {f'episode/episode/{item.name}': item.read_bytes() for item in output.iterdir() if item.is_file()}
    result['episode/request.json'] = path.read_bytes()
    result['episode/entry.stdout.log'] = process.stdout.encode()
    result['episode/entry.stderr.log'] = process.stderr.encode()
    result['saved-audit/bundle.json'] = cli._bytes(bundle)
    result['saved-audit/audit.json'] = (output/entry.FILES['orbit-audit']).read_bytes()
    # Synthetic historical checkout records describe only manufactured source roles.
    frozen = {'head': 'manufactured-only', 'status': '', 'files': {
        'src/space_nav/'+Path(name).name: pin for name, pin in request['source_sha256'].items()}}
    for name in ('before', 'after'):
        result['episode/frozen-'+name+'.json'] = cli._bytes(frozen)
    finished = time.monotonic()
    owner = {'schema': 'ariadna-e29-restart-owner-v1', 'base_revision': frozen['head'],
             'entry_exit_code': process.returncode, 'frozen_checkout_unchanged': True,
             'start_s': request['start_s'], 'deadline_s': request['deadline_s'], 'finished_s': finished,
             'inclusive_elapsed_s': finished-request['start_s'], 'within1500s': finished < request['deadline_s']}
    result['episode/owner-completion.json'] = cli._bytes(owner)
    return result


_STEP_SOLVER = '''
def qualification_solver(fun, initial, **kw):
    from types import SimpleNamespace
    x = list(initial)
    x[0] += 1e-5
    residual = fun(x)
    kw['jac'](x)
    return SimpleNamespace(x=x, fun=residual, grad=[0.]*7, active_mask=[0]*7,
                           cost=sum(v*v for v in residual)/2, optimality=0.,
                           nfev=1, njev=1, status=0, success=False,
                           message='manufactured nondefault returned command')
'''


def _restart_request(tmp_path: Path, evidence: Any, record: dict[str, str],
                     seed: dict[str, Any]) -> Path:
    tmp_path.mkdir(exist_ok=True)
    path = request_for(tmp_path, evidence)
    request = _read(path)
    request['restart'] = record
    factory = Path(request['native_factory']['path'])
    factory.write_text('qualification_only = True\n'+_FACTORY.replace('__SEED__', repr(seed)).replace('__FAIL__', "''")+_STEP_SOLVER)
    request['native_factory']['sha256'] = cli._digest(factory)
    _put(path, request)
    return path


@pytest.fixture(scope='module')
def first(tmp_path_factory: pytest.TempPathFactory) -> tuple[Any, dict[str, bytes], dict[str, Any]]:
    root = tmp_path_factory.mktemp('synthetic-e29-restart').resolve()
    evidence = closed_evidence(root)
    path = request_for(root, evidence)
    bundle = entry.load_bundle(path)
    actual = _invoke(path)
    assert actual.returncode == 0, actual.stdout+'\n'+actual.stderr
    raw = _read(Path(_read(path)['output'])/entry.FILES['orbit-native'])
    seed = raw['rows'][raw['verification']['returned_repeat_id']]
    assert seed['parameters_hex'] != bundle['seed']['parameters_hex']
    return evidence, _members(path, bundle, actual), seed


def test_two_actual_cold_restarts_dispatch_nondefault_seeds_and_independent_audits(
    tmp_path: Path, first: Any,
) -> None:
    evidence, members, seed = first
    for index in range(2):
        previous = deepcopy(seed)
        record = _close(tmp_path/f'restart-{index}.zip', members)
        path = _restart_request(tmp_path/f'block-{index}', evidence, record, seed)
        bundle = entry.load_bundle(path)
        assert bundle['seed'] == seed
        assert bundle['provenance']['restart_process_passed'] is True
        assert bundle['provenance']['restart_capsule_sha256'] == record['sha256']
        actual = _invoke(path)
        assert actual.returncode == 0, actual.stdout+'\n'+actual.stderr
        output = Path(_read(path)['output'])
        raw, audit = [_read(output/entry.FILES[phase]) for phase in entry.PHASES]
        assert raw['seed_parameters_hex'][:6] == previous['parameters_hex']
        assert raw['seed_parameters_hex'][-1] == 0.0.hex()
        assert raw['rows'][0]['final_state_si'] == previous['final_state_si']
        assert raw['rows'][0]['final_mass_kg'] == previous['final_mass_kg']
        assert raw['provenance']['restart_seed_row_sha256'] == sha256(cli._bytes(previous)).hexdigest()
        assert audit['passed'] is True and audit['complete'] is True and audit['timely'] is True
        assert audit['qualification_only'] is True and raw['scientific_acceptance'] is False
        assert raw['native_evaluations'] <= 239 and raw['attempted_arcs'] <= 717
        seed = raw['rows'][raw['verification']['returned_repeat_id']]
        members = _members(path, bundle, actual)


@pytest.mark.parametrize('damage', [
    'partial', 'no-return', 'probe', 'unrepeated', 'changed-input', 'changed-goal',
    'wrong-profile', 'mass', 'source', 'resources', 'missing-receipt', 'changed-checkout',
    'audit', 'native-receipt', 'process', 'provenance', 'old-seed', 'chain', 'scipy',
])
def test_reidentified_invalid_saved_evidence_refuses_before_factory(
    tmp_path: Path, first: Any, damage: str,
) -> None:
    evidence, original, seed = first
    members = deepcopy(original)

    def change(name: str, edit: Any) -> None:
        data = json.loads(members[name])
        edit(data)
        members[name] = cli._bytes(data)

    raw_name = 'episode/episode/orbit-result.json'
    if damage == 'partial':
        change(raw_name, lambda d: d.update(status='partial-failed', first_error='manufactured'))
    elif damage == 'no-return':
        change(raw_name, lambda d: d.update(optimizer=None))
    elif damage == 'probe':
        change(raw_name, lambda d: d.update(selected_row_id=d['jacobians'][0]['probe_ids'][0]))
    elif damage == 'unrepeated':
        change(raw_name, lambda d: d['verification'].update(returned_repeat_id=None))
    elif damage == 'changed-input':
        change('saved-audit/bundle.json', lambda d: d['inputs'].update(initial_mass_kg=9999.))
    elif damage == 'changed-goal':
        change('saved-audit/bundle.json', lambda d: d['goal'].update(inclination_rad=0.1))
    elif damage == 'wrong-profile':
        change('episode/request.json', lambda d: d.update(data_profile='retained'))
    elif damage == 'mass':
        def mass(d: Any) -> None:
            row = d['rows'][d['verification']['returned_repeat_id']]
            row['final_mass_kg'] = 0.
            row['boundary_masses_kg'][-1] = 0.
        change(raw_name, mass)
    elif damage == 'source':
        change('episode/request.json', lambda d: d['source_sha256'].update({'/injected.py': '0'*64}))
    elif damage == 'resources':
        change(raw_name, lambda d: d['resource_sha256'].update({'/injected.bsp': '0'*64}))
    elif damage == 'missing-receipt':
        members.pop('episode/episode/orbit-native-completion.json')
    elif damage == 'changed-checkout':
        change('episode/frozen-after.json', lambda d: d.update(status=' M injected.py'))
    elif damage == 'audit':
        change('saved-audit/audit.json', lambda d: d.update(confirmed_closure=not d['confirmed_closure']))
    elif damage == 'native-receipt':
        change('episode/episode/orbit-native-completion.json', lambda d: d.update(report_sha256='0'*64))
    elif damage == 'process':
        change('episode/owner-completion.json', lambda d: d.update(entry_exit_code=2))
    elif damage == 'provenance':
        change('saved-audit/bundle.json', lambda d: d['provenance'].update(original_raw_sha256='0'*64))
    elif damage == 'old-seed':
        change('saved-audit/bundle.json', lambda d: d['seed'].update(final_mass_kg=0.))
    elif damage == 'scipy':
        change('episode/request.json', lambda d: d['scipy_source_sha256'].update({'/injected.py': '0'*64}))
    elif damage == 'chain':
        change('episode/request.json', lambda d: d.update(restart={'path': '/synthetic/old.zip', 'sha256': '0'*64}))
    record = _close(tmp_path/'changed.zip', members)
    path = _restart_request(tmp_path/'request', evidence, record, seed)
    request = _read(path)
    factory = Path(request['native_factory']['path'])
    factory.write_text('raise AssertionError("invalid restart must precede factory import")\n')
    request['native_factory']['sha256'] = cli._digest(factory)
    _put(path, request)
    with pytest.raises((ValueError, KeyError, TypeError)):
        entry.load_bundle(path)
    assert not Path(request['output']).exists()


@pytest.mark.parametrize('damage', ['pin', 'unclosed', 'duplicate', 'traversal', 'schema'])
def test_capsule_damage_is_rejected_without_extraction(tmp_path: Path, first: Any, damage: str) -> None:
    evidence, original, seed = first
    members = deepcopy(original)
    if damage == 'traversal':
        members['../outside'] = b'never extract'
    record = _close(tmp_path/'capsule.zip', members,
                    schema='wrong' if damage == 'schema' else 'ariadna-e29-restart-closed-evidence-v1')
    if damage == 'pin':
        record['sha256'] = '0'*64
    elif damage in ('unclosed', 'duplicate'):
        with zipfile.ZipFile(record['path'], 'a') as capsule:
            with pytest.warns(UserWarning) if damage == 'duplicate' else nullcontext():
                capsule.writestr('episode/request.json' if damage == 'duplicate' else 'unclosed', b'{}')
        record['sha256'] = cli._digest(Path(record['path']))
    path = _restart_request(tmp_path/'request', evidence, record, seed)
    with pytest.raises(ValueError):
        entry.load_bundle(path)
    assert not (tmp_path/'outside').exists()


def test_restart_capsule_remains_in_final_source_and_input_checks(tmp_path: Path, first: Any) -> None:
    evidence, members, seed = first
    record = _close(tmp_path/'capsule.zip', members)
    path = _restart_request(tmp_path/'request', evidence, record, seed)
    request = _read(path)
    entry._sources(request)
    Path(record['path']).write_bytes(b'changed after admission')
    with pytest.raises(ValueError, match='saved input unchanged'):
        entry._sources(request)


@pytest.mark.parametrize('schema', ['ariadna-e29-renewed-closed-evidence-v1',
                                    'ariadna-e29-restart-closed-evidence-v1'])
def test_known_tail_failure_is_recovered_as_data_without_promoting_process(
    tmp_path: Path, first: Any, schema: str,
) -> None:
    evidence, original, seed = first
    members = deepcopy(original)
    prefix = 'episode/episode/'
    raw = json.loads(members[prefix+'orbit-result.json'])
    bundle = json.loads(members['saved-audit/bundle.json'])
    # Artificially delayed collection crosses120s while retaining original full clocks.
    for row in raw['rows']:
        for key in ('started_monotonic_s', 'finished_monotonic_s'):
            row[key] += 256.
        row['elapsed_s'] = row['finished_monotonic_s'] - row['started_monotonic_s']
    for key in ('collection_finished_monotonic_s', 'finished_monotonic_s'):
        raw[key] += 256.
    raw['collection_elapsed_s'] = raw['collection_finished_monotonic_s'] - raw['collection_started_monotonic_s']
    raw['elapsed_s'] = raw['finished_monotonic_s'] - raw['started_monotonic_s']
    members[prefix+'orbit-result.json'] = cli._bytes(raw)
    checked = checker.audit(bundle, raw, deadline_s=bounded_deadline(time.monotonic(), 60.))
    members['saved-audit/audit.json'] = cli._bytes(checked)
    receipt = json.loads(members[prefix+'orbit-native-completion.json'])
    receipt['finished_s'] += 256.
    receipt['report_sha256'] = sha256(members[prefix+'orbit-result.json']).hexdigest()
    members[prefix+'orbit-native-completion.json'] = cli._bytes(receipt)
    end = json.loads(members[prefix+'episode-completion.json'])
    end.update(passed=False, status='failed', first_error='ValueError: E26 orbit-native child failure')
    end['finished_s'] += 256.
    end['phases'] = [end['phases'][0]]
    end['phases'][0]['process']['exit_code'] = 2
    members[prefix+'episode-completion.json'] = cli._bytes(end)
    owner = json.loads(members['episode/owner-completion.json'])
    owner['finished_s'] += 256.
    owner['inclusive_elapsed_s'] = owner['finished_s'] - owner['start_s']
    owner['entry_exit_code'] = 2
    members['episode/owner-completion.json'] = cli._bytes(owner)
    for name in list(members):
        if name.startswith(prefix+'orbit-audit') or name == prefix+'orbit-native-parent.json':
            del members[name]
    error = b'TimeoutError: original phase deadline exhausted\n'
    members['episode/entry.stderr.log'] = members[prefix+'orbit-native.stderr.log'] = error
    members['episode/entry.stdout.log'] = members[prefix+'orbit-native.stdout.log'] = b''
    record = _close(tmp_path/'failed.zip', members, schema=schema)
    path = _restart_request(tmp_path/'request', evidence, record, seed)
    restored = entry.load_bundle(path)
    assert restored['seed'] == raw['rows'][raw['verification']['returned_repeat_id']]
    assert restored['provenance']['restart_process_passed'] is False
    assert json.loads(members[prefix+'episode-completion.json'])['passed'] is False
    # An unrelated failed process cannot use this narrowly qualified recovery path.
    members['episode/entry.stderr.log'] = b'RuntimeError: another failure\n'
    request = _read(path)
    request['restart'] = _close(tmp_path/'other-failure.zip', members)
    _put(path, request)
    with pytest.raises(ValueError, match='diagnosed tail-watchdog'):
        entry.load_bundle(path)


def test_genuine_but_identical_return_is_not_a_new_seed(tmp_path: Path, first: Any) -> None:
    evidence, members, seed = first
    record = _close(tmp_path/'previous.zip', members)
    path = _restart_request(tmp_path/'stationary', evidence, record, seed)
    request = _read(path)
    factory = Path(request['native_factory']['path'])
    factory.write_text(factory.read_text().replace('x[0] += 1e-5', 'x[0] += 0.'))
    request['native_factory']['sha256'] = cli._digest(factory)
    _put(path, request)
    bundle = entry.load_bundle(path)
    actual = _invoke(path)
    assert actual.returncode == 0, actual.stdout+'\n'+actual.stderr
    stationary = _members(path, bundle, actual)
    next_record = _close(tmp_path/'stationary.zip', stationary)
    next_path = _restart_request(tmp_path/'next', evidence, next_record, seed)
    with pytest.raises(ValueError, match='identical six-control seed replay'):
        entry.load_bundle(next_path)
