"""Cold saved-affine qualification uses only manufactured closed evidence."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import signal
import subprocess
import sys
import time
from typing import Any
import zipfile

import pytest
from space_nav import research_native_closure as native
from space_nav import research_native_closure_audit as native_audit
from space_nav import research_native_closure_cli as entry
from space_nav import research_sensitivity as sensitivity
from space_nav import research_sensitivity_archive as archive
from space_nav import research_sensitivity_cli as cli
from test_research_native_closure import fit
import test_research_native_closure_cli as native_fixtures
from test_research_native_closure_cli import (
    _close, _continuation_fixture, _deadline, _fill, _pin, _put, _read,
)


def _closed_e27(tmp_path: Path) -> tuple[dict[str, str], dict[str, bytes], dict[str, str]]:
    """Produce the complete 142-row/10-J/18-request shape without physics."""
    original_case = native_fixtures._case

    def manufactured_case() -> tuple[dict[str, Any], dict[str, Any]]:
        data, proposal = original_case()
        data['inputs']['native'] = {
            'prior': {'source_sha256': {f'/manufactured/physics/source_{i:02}.py': 'a'*64 for i in range(44)}},
            'preflight': {
                'resource_sha256': {f'/manufactured/kernels/resource_{i:02}.bsp': 'b'*64 for i in range(15)},
                'conda_record_sha256': {f'/manufactured/conda/package_{i:02}.json': 'c'*64 for i in range(4)}}}
        return data, proposal

    with pytest.MonkeyPatch.context() as factory_patch:
        factory_patch.setattr(native_fixtures, '_case', manufactured_case)
        path, _ = _continuation_fixture(tmp_path)
    old = _read(path)
    data = entry.load_bundle(path)
    seed = data['seed']

    def prepare(inputs: dict[str, Any], deadline_s: float) -> tuple[Any, Any]:
        def evaluate(row: dict[str, Any], deadline_s: float) -> None:
            if row['parameters_hex'] == seed['parameters_hex']:
                final = list(seed['final_state_si'])
            else:
                x = sensitivity.decode(row['parameters_hex'])
                x0 = sensitivity.decode(seed['parameters_hex'])
                scaled = [base+1000*(a-b) for base, a, b in
                          zip(seed['scaled_residual'], x, x0)]
                final = [target+r*unit for target, r, unit in
                         zip(inputs['target_state_si'], scaled, sensitivity.SCALES)]
            _fill(inputs, row, final)
        return evaluate, lambda _: None

    def solver(fun: Any, x: Any, **kw: Any) -> Any:
        for _ in range(9):
            residual = fun(x)
            kw['jac'](x)
        for _ in range(8):
            residual = fun(x)
        residual = fun(x)
        kw['jac'](x)
        return fit(x, residual, nfev=18, njev=10, status=0)

    raw = native.solve(data, factory=prepare, solver=solver, deadline_s=time.monotonic()+60.)
    assert raw['status'] == 'completed', raw['first_error']
    assert len(raw['rows']) == 142 and raw['selected_row_id'] == 126
    assert raw['jacobians'][-1]['center_id'] == 126
    assert raw['jacobians'][-1]['probe_ids'] == list(range(127, 139))
    checked = native_audit.audit(data, raw)
    assert checked['passed'] is True, checked
    base = raw['started_monotonic_s']-1.
    old.update(start_s=base, deadline_s=_deadline(base,1500.))
    prefix = 'episode/episode/'
    members: dict[str, bytes] = {}
    _put(members, 'episode/request.json', old)
    _put(members, prefix+'result.json', raw)
    _put(members, prefix+'audit.json', checked)
    parents = []
    at = raw['started_monotonic_s']-.2
    for phase, filename, limit in (('solve', 'result.json', 1320.), ('audit', 'audit.json', 60.)):
        finished = raw['finished_monotonic_s']+.1 if phase == 'solve' else at+.1
        receipt = {'schema': 'ariadna-e26-phase-v1', 'phase': phase, 'passed': True,
                   'first_error': None, 'request_sha256': _pin(old),
                   'report_sha256': sha256(members[prefix+filename]).hexdigest(),
                   'start_s': at, 'finished_s': finished, 'deadline_s': _deadline(at,limit),
                   'episode_deadline_s': old['deadline_s'], 'source_sha256': old['source_sha256']}
        claim = {'schema': 'ariadna-e26-claim-v1', 'phase': phase, 'request_sha256': _pin(old),
                 'start_s': at, 'deadline_s': _deadline(at,limit)}
        parent = {'phase': phase, 'start_s': at-.1, 'finished_s': finished+.1,
                  'deadline_s': _deadline(at,limit), 'process': {'exit_code': 0},
                  'completion_sha256': _pin(receipt), 'report_sha256': receipt['report_sha256']}
        for suffix, value in (('completion.json', receipt), ('claim.json', claim), ('parent.json', parent)):
            _put(members, prefix+phase+'-'+suffix, value)
        _put(members, prefix+phase+'.stdout.log', receipt)
        members[prefix+phase+'.stderr.log'] = b''
        parents.append(parent)
        at = finished+.3
    end = {'schema': 'ariadna-e26-episode-v1', 'status': 'passed-evidence-only', 'passed': True,
           'first_error': None, 'request_sha256': _pin(old), 'start_s': base+.1,
           'finished_s': at, 'deadline_s': old['deadline_s'], 'source_sha256': old['source_sha256'],
           'phases': parents, 'scientific_acceptance': False, 'model_adopted': False}
    _put(members, prefix+'episode-claim.json', {'schema': 'ariadna-e26-episode-claim-v1',
         'request_sha256': _pin(old), 'output': old['output'],
         'start_s': end['start_s'], 'deadline_s': end['deadline_s']})
    _put(members, prefix+'episode-completion.json', end)
    _put(members, 'episode/launcher.stdout.log', end)
    members['episode/launcher.stderr.log'] = b''
    caller = {'schema': 'ariadna-e27-caller-v1', 'passed': True, 'process': {'exit_code': 0},
              'episode': end, 'actual_stdout_matches_episode': True,
              'source_and_inputs_unchanged': True, 'within_external_limit': True,
              'within_user_window': True, 'request_sha256': _pin(old), 'episode_sha256': _pin(end),
              'start_s': base, 'returned_s': at+.1, 'elapsed_s': at+.1-base}
    _put(members, 'episode/caller-return.json', caller)
    _put(members, 'launcher/caller.stdout.log', caller)
    members['launcher/caller.stderr.log'] = b''
    _put(members, 'episode/caller-finalized.json', {'schema': 'ariadna-e27-finalized-v1',
         'passed': True, 'within_external_limit': True, 'within_user_window': True,
         'start_s': base, 'finished_s': at+.2, 'elapsed_s': at+.2-base,
         'caller_return_sha256': _pin(caller)})
    _put(members, 'launcher/process-observation.json',
         {'schema': 'ariadna-e27-external-process-observation-v1', 'observed_exit_code': 0,
          'stdout_sha256': _pin(caller), 'stderr_sha256': sha256(b'').hexdigest(),
          'started_s': base-.1, 'finished_s': at+.3, 'elapsed_s': at+.3-(base-.1),
          'command': ['manufactured-caller']})
    _put(members, 'episode/preflight.json', {'schema': 'ariadna-e27-preflight-v1', 'status': 'passed',
         'source_and_inputs_unchanged': True, 'no_new_scientific_work': True,
         'request_sha256': _pin(old), 'provenance': raw['provenance'],
         'native_factory_sha256': old['native_factory']['sha256']})
    members['review/saved-review.py'] = b'raise AssertionError("archived reviewer must never execute")\n'
    for index in range(3):
        members[f'sources/space_nav/artificial_{index}.py'] = b'raise AssertionError("archived source")\n'
    # Full historical member count and shape, with inert snapshots never interpreted.
    for index in range(320):
        _put(members, prefix+f'snapshots/{index:06}.json', raw)
    _put(members, 'review/saved-review.json', {'schema': 'ariadna-e27-saved-review-v1',
         'status': 'consistent-complete-evidence', 'first_error': None, 'originals_unchanged': True,
         'source_and_inputs_unchanged': True, 'episode_passed': True,
         'complete_external_success': True, 'confirmed_closure': False,
         'request_sha256': _pin(old), 'result_sha256': _pin(raw), 'audit_sha256': _pin(checked),
         'bundle_sha256': raw['bundle_sha256'],
         'preflight_sha256': sha256(members['episode/preflight.json']).hexdigest(),
         'review_source_sha256': sha256(members['review/saved-review.py']).hexdigest(),
         'outer_original_sha256': {'/manufactured/e27-0380-'+name: sha256(members['launcher/'+name]).hexdigest()
                                  for name in ('caller.stdout.log', 'caller.stderr.log', 'process-observation.json')},
         'original_sha256': {name.removeprefix('episode/'): sha256(value).hexdigest()
                            for name, value in members.items() if name.startswith('episode/')}})
    assert len(members) == 348
    capsule = tmp_path/'closed-e27.zip'
    pin = _close(capsule, members, 'ariadna-e27-closed-native-evidence-v1',
                 input_capsule_sha256={role: record['sha256'] for role, record in old['capsules'].items()})
    return {'path': str(capsule), 'sha256': pin}, members, old['capsules']['original']


def _fixture(tmp_path: Path) -> tuple[Path, dict[str, bytes]]:
    capsule, members, original = _closed_e27(tmp_path)
    started = time.monotonic()
    request = {'schema': 'ariadna-e28-request-v1', 'method': 'saved-affine-bvls-v1',
               'capsules': {'original': original, 'e27': capsule},
               'source_sha256': archive._sources(), 'scipy_source_sha256': entry._affine_scipy_sources(),
               'output': str(tmp_path/'e28'), 'start_s': started, 'deadline_s': _deadline(started,240.)}
    path = tmp_path/'affine-request.json'
    path.write_bytes(cli._bytes(request))
    return path, members


def _invoke(path: Path, *, verbose: bool = False) -> subprocess.CompletedProcess[str]:
    request = _read(path)
    return subprocess.run([sys.executable, '-I', '-B', *(['-v'] if verbose else []), '-m', entry.MODULE,
                           'affine-run', str(path), request['output']],
                          capture_output=True, text=True, timeout=60)


@pytest.fixture(scope='module')
def closed_e27(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, str], dict[str, bytes], dict[str, str]]:
    return _closed_e27(tmp_path_factory.mktemp('artificial-e28').resolve())


def _request_for(tmp_path: Path, evidence: tuple[dict[str, str], dict[str, bytes], dict[str, str]]) -> Path:
    capsule, _, original = evidence
    started = time.monotonic()
    request = {'schema': 'ariadna-e28-request-v1', 'method': 'saved-affine-bvls-v1',
               'capsules': {'original': original, 'e27': capsule},
               'source_sha256': archive._sources(), 'scipy_source_sha256': entry._affine_scipy_sources(),
               'output': str(tmp_path/'e28'), 'start_s': started, 'deadline_s': _deadline(started,240.)}
    path = tmp_path/'affine-request.json'
    path.write_bytes(cli._bytes(request))
    return path


def _reidentify(members: dict[str, bytes]) -> None:
    """Repair outer byte identities so inner scientific joins face admission."""
    prefix = 'episode/episode/'
    raw = json.loads(members[prefix+'result.json'])
    checked = json.loads(members[prefix+'audit.json'])
    checked['result_sha256'] = _pin(raw)
    _put(members, prefix+'audit.json', checked)
    parents = []
    for phase, filename in (('solve', 'result.json'), ('audit', 'audit.json')):
        receipt = json.loads(members[prefix+phase+'-completion.json'])
        receipt['report_sha256'] = sha256(members[prefix+filename]).hexdigest()
        parent = json.loads(members[prefix+phase+'-parent.json'])
        parent.update(completion_sha256=_pin(receipt), report_sha256=receipt['report_sha256'])
        _put(members, prefix+phase+'-completion.json', receipt)
        _put(members, prefix+phase+'-parent.json', parent)
        _put(members, prefix+phase+'.stdout.log', receipt)
        parents.append(parent)
    end = json.loads(members[prefix+'episode-completion.json'])
    end['phases'] = parents
    _put(members, prefix+'episode-completion.json', end)
    _put(members, 'episode/launcher.stdout.log', end)
    caller = json.loads(members['episode/caller-return.json'])
    caller.update(episode=end, episode_sha256=_pin(end))
    _put(members, 'episode/caller-return.json', caller)
    _put(members, 'launcher/caller.stdout.log', caller)
    final = json.loads(members['episode/caller-finalized.json'])
    final['caller_return_sha256'] = _pin(caller)
    _put(members, 'episode/caller-finalized.json', final)
    observation = json.loads(members['launcher/process-observation.json'])
    observation['stdout_sha256'] = _pin(caller)
    _put(members, 'launcher/process-observation.json', observation)
    review = json.loads(members['review/saved-review.json'])
    review.update(result_sha256=_pin(raw), audit_sha256=_pin(checked),
                  original_sha256={name.removeprefix('episode/'): sha256(value).hexdigest()
                                   for name, value in members.items() if name.startswith('episode/')},
                  outer_original_sha256={'/manufactured/e27-0380-'+name: sha256(members['launcher/'+name]).hexdigest()
                                         for name in ('caller.stdout.log', 'caller.stderr.log', 'process-observation.json')})
    _put(members, 'review/saved-review.json', review)


def _reclose(path: Path, members: dict[str, bytes]) -> None:
    request = _read(path)
    old = json.loads(members['episode/request.json'])
    capsule = path.parent/'changed-e27.zip'
    pin = _close(capsule, members, 'ariadna-e27-closed-native-evidence-v1',
                 input_capsule_sha256={role: record['sha256'] for role, record in old['capsules'].items()})
    request['capsules']['e27'] = {'path': str(capsule), 'sha256': pin}
    path.write_bytes(cli._bytes(request))


def test_full_shape_cold_affine_solve_and_independent_audit(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]],
) -> None:
    path = _request_for(tmp_path, closed_e27)
    request = _read(path)
    before = {role: cli._digest(Path(record['path'])) for role, record in request['capsules'].items()}
    started = time.monotonic()
    actual = _invoke(path, verbose=True)
    elapsed = time.monotonic()-started
    diagnostics = '\n'.join(log.read_text()[-4000:] for log in Path(request['output']).glob('*.stderr.log'))
    assert actual.returncode == 0, diagnostics+actual.stdout[:500]+actual.stderr[-2000:]
    episode = json.loads(actual.stdout)
    assert episode['passed'] is True
    assert [phase['phase'] for phase in episode['phases']] == ['affine-solve', 'affine-audit']
    output = Path(request['output'])
    raw, checked = _read(output/'affine-result.json'), _read(output/'affine-audit.json')
    assert checked['passed'] is True and checked['classification'] == 'affine-witness'
    assert raw['status'] == 'completed' and raw['solver_calls'] == 1
    assert raw['classification'] == 'affine-witness'
    assert all(record[key] == 0 for record in (raw, checked)
               for key in ('native_evaluations', 'spice_calls', 'integration_calls'))
    assert raw['scientific_acceptance'] is raw['model_adopted'] is False
    assert 'research_sensitivity_native' not in actual.stderr and 'tudatpy' not in actual.stderr
    assert not (output/'snapshots').exists()
    assert all(cli._digest(Path(request['capsules'][role]['path'])) == pin for role, pin in before.items())
    print(f'E28 artificial cold parent/producer/checker: {elapsed:.3f}s; '
          f'{len(closed_e27[1])} payload members; '
          f'{Path(request["capsules"]["e27"]["path"]).stat().st_size} stored bytes')
    second = _invoke(path)
    assert second.returncode == 2 and 'fresh exclusive' in second.stderr


@pytest.mark.parametrize('field', ['capsule', 'source', 'scipy', 'method', 'extra', 'deadline', 'start', 'factory'])
def test_request_identity_rejected_before_saved_solve(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]], field: str,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    request = _read(path)
    if field == 'capsule':
        request['capsules']['e27']['sha256'] = '0'*64
    elif field == 'source':
        request['source_sha256'][next(iter(request['source_sha256']))] = '0'*64
    elif field == 'scipy':
        request['scipy_source_sha256'][next(iter(request['scipy_source_sha256']))] = '0'*64
    elif field == 'method':
        request['method'] = None
    elif field == 'extra':
        request['selected_row_id'] = 1
    elif field == 'deadline':
        request['deadline_s'] = request['start_s']+241.
    elif field == 'start':
        request['start_s'] = request['deadline_s']
    else:
        request['native_factory'] = {'path': '/manufactured/forbidden.py', 'sha256': '0'*64}
    path.write_bytes(cli._bytes(request))
    actual = _invoke(path, verbose=True)
    assert actual.returncode == 2
    assert 'research_sensitivity_native' not in actual.stderr and 'tudatpy' not in actual.stderr
    assert not (Path(request['output'])/'affine-result.json').exists()


@pytest.mark.parametrize('damage', ['matrix', 'selected', 'center', 'probe', 'h', 'bounds', 'scaled', 'context'])
def test_reidentified_inner_model_forgery_is_refused(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]], damage: str,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    members = dict(closed_e27[1])
    name = 'episode/episode/result.json'
    raw = json.loads(members[name])
    if damage == 'matrix':
        raw['jacobians'][9]['matrix_hex'][0][0] = 999.0.hex()
        raw['jacobians'][9]['matrix'][0][0] = 999.
    elif damage == 'selected':
        raw['selected_row_id'] = 127
    elif damage == 'center':
        raw['jacobians'][9]['center_id'] = 125
    elif damage == 'probe':
        raw['jacobians'][9]['probe_ids'][0] = 126
    elif damage == 'h':
        raw['h_hex'][0] = .25.hex()
    elif damage == 'bounds':
        raw['bounds']['lower_hex'][0] = (-100.).hex()
    elif damage == 'scaled':
        raw['rows'][126]['scaled_residual'][0] += 1.
    else:
        raw['context']['origin'] = 'Earth'
    _put(members, name, raw)
    _reidentify(members)
    _reclose(path, members)
    with pytest.raises((ValueError, KeyError)):
        entry.load_affine_model(path)


@pytest.mark.parametrize('damage', ['review', 'claim', 'parent', 'stdout', 'caller', 'outer', 'preflight'])
def test_closed_e27_receipt_forgery_is_refused(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]], damage: str,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    members = dict(closed_e27[1])
    names = {'review': 'review/saved-review.json', 'claim': 'episode/episode/solve-claim.json',
             'parent': 'episode/episode/solve-parent.json', 'stdout': 'episode/episode/solve.stdout.log',
             'caller': 'episode/caller-finalized.json', 'outer': 'launcher/process-observation.json',
             'preflight': 'episode/preflight.json'}
    name = names[damage]
    value = json.loads(members[name])
    if damage == 'review':
        value['complete_external_success'] = False
    elif damage == 'claim':
        value['request_sha256'] = '0'*64
    elif damage == 'parent':
        value['process']['exit_code'] = 2
    elif damage == 'stdout':
        value['passed'] = False
    elif damage == 'caller':
        value['within_external_limit'] = False
    elif damage == 'outer':
        value['observed_exit_code'] = 2
    else:
        value['source_and_inputs_unchanged'] = False
    _put(members, name, value)
    _reclose(path, members)
    with pytest.raises((ValueError, KeyError)):
        entry.load_affine_model(path)



@pytest.mark.parametrize('role', ['caller', 'finalized', 'outer', 'preflight'])
def test_reidentified_external_e26_schema_is_refused(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]], role: str,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    members = dict(closed_e27[1])
    names = {'caller': 'episode/caller-return.json', 'finalized': 'episode/caller-finalized.json',
             'outer': 'launcher/process-observation.json', 'preflight': 'episode/preflight.json'}
    name = names[role]
    value = json.loads(members[name])
    assert value['schema'].startswith('ariadna-e27-')
    value['schema'] = value['schema'].replace('ariadna-e27-', 'ariadna-e26-', 1)
    _put(members, name, value)
    if role == 'preflight':
        review = json.loads(members['review/saved-review.json'])
        review['preflight_sha256'] = sha256(members[name]).hexdigest()
        _put(members, 'review/saved-review.json', review)
    _reidentify(members)
    _reclose(path, members)
    label = 'E28 original preflight' if role == 'preflight' else 'E28 original actual caller'
    if role == 'outer':
        label = 'E28 observed outer exit'
    with pytest.raises(ValueError, match=label):
        entry.load_affine_model(path)


def test_admission_reads_selected_members_and_never_opens_snapshots(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    opened: list[str] = []
    original = zipfile.ZipFile.open
    original_read = zipfile.ZipExtFile.read
    decompressed = 0

    def counted(stream: zipfile.ZipExtFile, *args: Any, **kwargs: Any) -> bytes:
        nonlocal decompressed
        value = original_read(stream, *args, **kwargs)
        decompressed += len(value)
        assert decompressed < 256*1024**2
        return value

    def tracked(stream: zipfile.ZipFile, name: Any, *args: Any, **kwargs: Any) -> Any:
        member = name.filename if isinstance(name, zipfile.ZipInfo) else str(name)
        opened.append(member)
        assert '/snapshots/' not in member
        return original(stream, name, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, 'open', tracked)
    monkeypatch.setattr(zipfile.ZipExtFile, 'read', counted)
    model = entry.load_affine_model(path)
    assert model['center']['id'] == 126 and model['jacobian']['id'] == 9
    assert [row['id'] for row in model['probes']] == list(range(127, 139))
    assert len(set(opened)) < 60 and decompressed < 4*1024**2
    print(f'E28 artificial admission: {decompressed} decompressed bytes, '
          f'{len(set(opened))} distinct members, zero snapshots opened')


@pytest.mark.parametrize('caps', [{'affine-solve': 121.}, {'affine-audit': 61.}, {'total': 241.},
                                  {'unknown': 1.}, {'affine-audit': True}])
def test_caps_cannot_be_extended(tmp_path: Path, caps: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        entry.run_affine_episode(tmp_path/'unused', tmp_path/'unused-output', limits=caps)


def test_output_identity_is_preserved(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]],
) -> None:
    path = _request_for(tmp_path, closed_e27)
    other = tmp_path/'other-output'
    with pytest.raises(ValueError):
        entry.run_affine_episode(path, other)
    assert not other.exists()


class _ParentClock:
    """Control only the supervisor clock; subprocess and test wall clocks stay real."""

    def __init__(self) -> None:
        self.now = time.monotonic()

    def monotonic(self) -> float:
        return self.now


def _controlled_cold_timeout(
    monkeypatch: pytest.MonkeyPatch, *, early_alarm: bool,
) -> tuple[_ParentClock, list[float], list[subprocess.Popen[bytes]]]:
    clock = _ParentClock()
    deadlines: list[float] = []
    timers: list[float] = []
    processes: list[subprocess.Popen[bytes]] = []
    original_popen, original_watch = subprocess.Popen, cli._watch_worker
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)

    def scheduled(which: int, delay: float, interval: float = 0.0) -> tuple[float, float]:
        # Avoid a wall-clock alarm racing the controlled monotonic predicate.
        # Genuine scheduled-alarm integration tests below remain unmodified.
        assert which == signal.ITIMER_REAL and interval == 0.0
        timers.append(delay)
        return 0.0, 0.0

    def watched(command: list[str], output: Path, errors: Path, deadline_s: float,
                evidence: cli._Logs, **options: Any) -> dict[str, Any]:
        deadlines.append(deadline_s)
        assert timers[-1] == deadline_s-clock.now
        return original_watch(command, output, errors, deadline_s, evidence, **options)

    def tracked(*args: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
        process = original_popen(*args, **kwargs)
        processes.append(process)
        assert len(processes) == len(deadlines) == 1
        assert clock.now < deadlines[0]
        if early_alarm:
            # This intentionally manufactured pending signal is not an attribution
            # of the historical failure. Use the actual spawn-deferral handler.
            handler = signal.getsignal(signal.SIGALRM)
            assert callable(handler) and handler.__name__ == 'defer_alarm'
            signal.raise_signal(signal.SIGALRM)
        else:
            # Advance only after the actual child is owned and recorded. The real
            # watcher must detect expiry, reap the child and close both pipes.
            clock.now = math.nextafter(deadlines[0], math.inf)
        return process

    monkeypatch.setattr(entry, 'time', clock)
    monkeypatch.setattr(cli, 'time', clock)
    monkeypatch.setattr(signal, 'setitimer', scheduled)
    monkeypatch.setattr(cli, '_watch_worker', watched)
    monkeypatch.setattr(subprocess, 'Popen', tracked)
    return clock, deadlines, processes


def test_cold_timeout_preserves_failure_and_stops_before_checker(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    output = Path(_read(path)['output'])
    clock, deadlines, processes = _controlled_cold_timeout(monkeypatch, early_alarm=False)
    started = time.monotonic()
    episode = entry.run_affine_episode(path, output, limits={'affine-solve': .1, 'total': 4.})
    assert time.monotonic()-started < 4.
    assert episode['passed'] is False and episode['first_error']
    assert (output/'affine-solve-veto.json').exists()
    assert (output/'affine-solve.stderr.log').exists()
    assert not (output/'affine-audit.json').exists()
    assert len(processes) == 1 and processes[0].returncode is not None
    assert processes[0].poll() == processes[0].returncode
    assert processes[0].stdout is not None and processes[0].stdout.closed
    assert processes[0].stderr is not None and processes[0].stderr.closed
    assert episode == _read(output/'episode-completion.json')
    assert episode['first_error'] == 'TimeoutError: original phase deadline exhausted'
    assert episode['request_sha256'] == _pin(_read(path))
    assert [phase['phase'] for phase in episode['phases']] == ['affine-solve']
    assert deadlines == [episode['phases'][0]['deadline_s']]
    assert clock.now > deadlines[0]
    assert 0 < Fraction(deadlines[0])-Fraction(episode['phases'][0]['start_s']) <= Fraction(.1)
    assert _read(output/'affine-solve-veto.json')['observed_s'] == clock.now


def test_artificial_pending_alarm_preserves_first_failure_before_clock_deadline(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise a declared early signal; do not infer the saved failure's cause."""
    path = _request_for(tmp_path, closed_e27)
    output = Path(_read(path)['output'])
    clock, deadlines, processes = _controlled_cold_timeout(monkeypatch, early_alarm=True)
    started = time.monotonic()
    episode = entry.run_affine_episode(path, output, limits={'affine-solve': .1, 'total': 4.})
    assert time.monotonic()-started < 4.
    assert episode == _read(output/'episode-completion.json')
    assert episode['passed'] is False
    assert episode['first_error'] == 'TimeoutError: outer derived phase/episode deadline exhausted'
    assert episode['request_sha256'] == _pin(_read(path))
    assert [phase['phase'] for phase in episode['phases']] == ['affine-solve']
    assert deadlines == [episode['phases'][0]['deadline_s']]
    assert clock.now < deadlines[0]
    assert not (output/'affine-solve-veto.json').exists()
    assert (output/'affine-solve.stderr.log').exists()
    assert not (output/'affine-audit.json').exists()
    assert len(processes) == 1 and processes[0].returncode is not None
    assert processes[0].poll() == processes[0].returncode
    assert processes[0].stdout is not None and processes[0].stdout.closed
    assert processes[0].stderr is not None and processes[0].stderr.closed


@pytest.mark.parametrize('damage', ['traversal', 'absolute', 'backslash', 'duplicate', 'symlink'])
def test_unsafe_zip_member_metadata_is_refused(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]], damage: str,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    members = dict(closed_e27[1])
    names = {'traversal': '../escaped.json', 'absolute': '/absolute.json',
             'backslash': 'episode\\escaped.json', 'symlink': 'links/artificial'}
    if damage != 'duplicate':
        members[names[damage]] = b'artificial member'
    _reclose(path, members)
    request = _read(path)
    capsule = Path(request['capsules']['e27']['path'])
    if damage in ('duplicate', 'symlink'):
        with zipfile.ZipFile(capsule, 'a') as stream:
            if damage == 'duplicate':
                with pytest.warns(UserWarning, match='Duplicate name'):
                    stream.writestr('episode/episode/result.json', members['episode/episode/result.json'])
            else:
                info = zipfile.ZipInfo('links/another-artificial')
                info.create_system = 3
                info.external_attr = (0o120777 << 16)
                stream.writestr(info, b'artificial-target')
        request['capsules']['e27']['sha256'] = cli._digest(capsule)
        path.write_bytes(cli._bytes(request))
    with pytest.raises(ValueError, match='safe unique capsule inventory'):
        entry.load_affine_model(path)


def test_selected_member_decompression_cap_is_checked_before_read(
    tmp_path: Path, closed_e27: tuple[dict[str, str], dict[str, bytes], dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _request_for(tmp_path, closed_e27)
    original_info = zipfile.ZipFile.getinfo
    original_open = zipfile.ZipFile.open
    selected = 'episode/episode/result.json'
    selected_opened = False

    def oversized(stream: zipfile.ZipFile, name: str) -> zipfile.ZipInfo:
        result = original_info(stream, name)
        if str(stream.filename) == closed_e27[0]['path'] and name == selected:
            result.file_size = 256*1024**2+1
        return result

    def tracked(stream: zipfile.ZipFile, name: Any, *args: Any, **kwargs: Any) -> Any:
        nonlocal selected_opened
        member = name.filename if isinstance(name, zipfile.ZipInfo) else str(name)
        if str(stream.filename) == closed_e27[0]['path'] and member == selected:
            selected_opened = True
        return original_open(stream, name, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, 'getinfo', oversized)
    monkeypatch.setattr(zipfile.ZipFile, 'open', tracked)
    with pytest.raises(ValueError):
        entry.load_affine_model(path)
    assert selected_opened is False


def test_parent_watchdog_covers_saved_request_read_and_preserves_signal_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    old = signal.getsignal(signal.SIGALRM)

    def stalled(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
        time.sleep(2.)
        raise AssertionError('watchdog did not interrupt saved request read')

    monkeypatch.setattr(entry, '_affine_request', stalled)
    with pytest.raises(TimeoutError):
        entry.run_affine_episode(tmp_path/'request.json', tmp_path/'output', limits={'total': .1})
    assert signal.getsignal(signal.SIGALRM) == old


def test_artificial_deadline_never_rounds_above_its_declared_duration() -> None:
    start = 2617.313309208
    assert (start+1500.)-start > 1500.
    assert 0 < _deadline(start,1500.)-start <= 1500.


@pytest.mark.parametrize('duration', [60., 120., 240., 1200., 1320., 1500.])
def test_phase_deadline_rounding_preserves_the_exact_budget(duration: float) -> None:
    base = 4096.-duration
    start = base+3*math.ulp(base)
    assert Fraction(start+duration)-Fraction(start) > Fraction(duration)
    deadline = entry._deadline(start, duration)
    assert 0 < Fraction(deadline)-Fraction(start) <= Fraction(duration)
    assert entry._deadline(1000., duration) == 1000.+duration
