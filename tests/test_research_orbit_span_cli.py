"""Cold ADR0394 admission, native transport and saved audit on artificial data."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import pytest
from space_nav import research_native_closure_cli as maintained
from space_nav import research_orbit_cli as entry
from space_nav import research_orbit_closure as producer
from space_nav import research_sensitivity_cli as cli

from _e29_archives import closed_evidence, request_for
from test_research_native_closure_cli import _FACTORY
from test_research_orbit_cli import _STRESS_SOLVER
from test_research_orbit_locality_cli import invoke, put, request as locality_request
from test_research_orbit_restart import _close, _members, _STEP_SOLVER


def _profile_offset(source: str) -> str:
    """Keep the deliberately unqualified precursor profile pair visibly failed."""
    needle = "        residual = [a-b for a,b in zip(final,inputs['target_state_si'])]"
    assert needle in source
    return source.replace(needle, "        if row['profile'] == 'tighter': final[0] += 11.\n" + needle)


def _failure(actual: subprocess.CompletedProcess[str], output: Path) -> str:
    messages = [actual.stdout, actual.stderr]
    for path in sorted(output.glob('*completion.json')):
        messages.append(path.name + ': ' + str(cli._read(path).get('first_error')))
    messages.extend(path.read_text()[-3000:] for path in output.glob('*.stderr.log'))
    return '\n'.join(messages)


@pytest.fixture(scope='module')
def empirical(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    """Build both genuine source and 172-row basis through the maintained cold entry."""
    root = tmp_path_factory.mktemp('synthetic-span-source').resolve()
    evidence = closed_evidence(root)
    path = request_for(root, evidence)
    request = cli._read(path)
    factory = Path(request['native_factory']['path'])
    factory.write_text(factory.read_text() + _STEP_SOLVER)
    request['native_factory']['sha256'] = cli._digest(factory)
    put(path, request)
    bundle = entry.load_bundle(path)
    actual = invoke(path)
    assert actual.returncode == 0, _failure(actual, Path(request['output']))
    raw = cli._read(Path(request['output']) / entry.FILES['orbit-native'])
    seed = raw['rows'][raw['verification']['returned_repeat_id']]
    restart = _close(root / 'manufactured-source.zip', _members(path, bundle, actual))
    assert seed['parameters_hex'] != bundle['seed']['parameters_hex']

    local_root = root / 'empirical'
    local_root.mkdir()
    local_path = locality_request(local_root, (evidence, restart, seed))
    local = cli._read(local_path)
    factory = Path(local['native_factory']['path'])
    factory.write_text(_profile_offset(factory.read_text()))
    local['native_factory']['sha256'] = cli._digest(factory)
    put(local_path, local)
    local_bundle = entry.load_bundle(local_path)
    actual = invoke(local_path)
    output = Path(local['output'])
    assert actual.returncode == 0, _failure(actual, output)
    local_raw = cli._read(output / entry.FILES['orbit-native'])
    assert local_raw['native_evaluations'] == 172
    assert local_raw['attempted_arcs'] == local_raw['completed_arcs'] == 516
    assert all(pair['agreement_passed'] is False
               for pair in local_raw['diagnostics']['profile_boundary_comparisons'])
    members = _members(local_path, local_bundle, actual)
    owner = json.loads(members['episode/owner-completion.json'])
    owner['within7500s'] = owner.pop('within1500s')
    members['episode/owner-completion.json'] = cli._bytes(owner)
    record = _close(root / 'manufactured-locality.zip', members,
                    schema='ariadna-e29-locality-closed-evidence-v1')
    Path('/private/tmp/ariadna-e29-span-artificial-basis-path.txt').write_text(record['path'] + '\n')
    return {'evidence': evidence, 'restart': restart, 'seed': seed,
            'locality_evidence': record, 'locality_members': members, 'locality': local_raw}


def _request(tmp_path: Path, empirical: dict[str, Any], *, failure: str = '') -> Path:
    path = request_for(tmp_path, empirical['evidence'])
    data = cli._read(path)
    data.update(method=entry.SPAN_METHOD, restart=empirical['restart'],
                locality_evidence=empirical['locality_evidence'])
    factory = Path(data['native_factory']['path'])
    snapshot = Path(data['output']) / 'snapshots' / '000000.json'
    text = ('qualification_only = True\nfrom pathlib import Path\nimport json\n'
            + f'_saved = json.loads(Path({str(snapshot)!r}).read_bytes())["header"]\n'
            + "assert _saved['numerical_policy']['schema'] == 'ariadna-e29-anisotropic-policy-v1'\n"
            + f"assert _saved['provenance']['locality_basis']['capsule_sha256'] == {empirical['locality_evidence']['sha256']!r}\n"
            + _FACTORY.replace('__SEED__', repr(empirical['seed'])).replace('__FAIL__', repr(failure)))
    text = _profile_offset(text)
    if failure == 'collection-deadline':
        needle = "        row.update(control_attempts=1, attempted_arcs=3, completed_arcs=3)"
        assert needle in text
        text = text.replace(needle, needle + "\n        if row['id'] == 238: raise TimeoutError('manufactured final-row collection deadline')")
    factory.write_text(text + _STRESS_SOLVER)
    data['native_factory']['sha256'] = cli._digest(factory)
    put(path, data)
    return path


@pytest.mark.parametrize('failure', ['', 'native', 'finalizer', 'collection-deadline'])
def test_actual_cold_span_parent_native_checker_complete_or_retained_partial(
    tmp_path: Path, empirical: dict[str, Any], failure: str,
) -> None:
    path = _request(tmp_path, empirical, failure=failure)
    request = cli._read(path)
    actual = invoke(path)
    output = Path(request['output'])
    raw = cli._read(output / entry.FILES['orbit-native'])
    checked = cli._read(output / entry.FILES['orbit-audit'])
    parent = cli._read(output / 'episode-completion.json')
    assert raw['schema'] == 'ariadna-e29-span-result-v1', _failure(actual, output)
    assert checked['schema'] == 'ariadna-e29-span-audit-v1'
    assert checked['passed'] and checked['timely'] and checked['qualification_only']
    assert raw['method'] == entry.SPAN_METHOD and raw['numerical_policy'] == producer.span_policy()
    assert raw['solver_settings']['ftol'] == raw['solver_settings']['xtol'] == 1e-12
    assert raw['solver_settings']['gtol'] == 1e-8
    basis = raw['provenance']['locality_basis']
    assert basis['capsule_sha256'] == empirical['locality_evidence']['sha256']
    assert basis['result_sha256'] == sha256(empirical['locality_members']['episode/episode/orbit-result.json']).hexdigest()
    assert basis['bundle_sha256'] == sha256(empirical['locality_members']['saved-audit/bundle.json']).hexdigest()
    assert basis['source_capsule_sha256'] == empirical['restart']['sha256']
    assert basis['source_row_id'] == empirical['seed']['id']
    assert basis['source_row_sha256'] == sha256(cli._bytes(empirical['seed'])).hexdigest()
    assert basis['phase_hex'] == empirical['locality']['phase_hex']
    assert basis['complete'] is True and basis['profile_agreement_passed'] is False
    assert raw['rows'][0]['parameters_hex'] == empirical['seed']['parameters_hex']
    assert raw['rows'][0]['final_state_si'] == empirical['seed']['final_state_si']
    bundle = entry.load_bundle(path, audit_deadline_s=time.monotonic() + 60.)
    assert raw['original_h_hex'] == bundle['inputs']['model']['h_hex']
    base_h = [abs(float.fromhex(word)) for word in raw['original_h_hex']]
    base_h[1] = abs(float.fromhex(bundle['inputs']['model']['u16_hex']))
    assert raw['base_h_hex'] == [value.hex() for value in base_h]
    assert raw['h_hex'] == [float(Fraction(value) * Fraction(factor)).hex()
                            for value, factor in zip(base_h, producer.SPAN_FACTORS)]
    assert raw['preparation_deadline_s'] <= maintained._deadline(request['start_s'], 120.)
    assert raw['deadline_s'] <= maintained._deadline(request['start_s'], 1320.)
    assert parent['deadline_s'] <= maintained._deadline(request['start_s'], 1500.)
    assert not raw['scientific_acceptance'] and not parent['scientific_acceptance']
    assert (output / entry.ADMISSION).is_file()
    for phase in entry.PHASES:
        assert cli._read(output / (phase + '-completion.json'))['passed']
        assert (output / (phase + '.stderr.log')).read_bytes() == b''
    if not failure:
        assert actual.returncode == 0, _failure(actual, output)
        assert raw['status'] == 'completed' and checked['complete'] and parent['passed']
        assert raw['native_evaluations'] == 239
        assert raw['attempted_arcs'] == raw['completed_arcs'] == 717
        assert raw['objective_requests'] == len(raw['jacobians']) == 18
        assert raw['nominal_closure'] is raw['tighter_closure'] is True
        assert raw['numerical_agreement'] is False and raw['closure_candidate'] is False
        assert len(raw['boundary_agreement']) == 4
        assert raw['boundary_agreement'][-1]['position_m'] == 11.
    else:
        assert actual.returncode == 2, _failure(actual, output)
        assert raw['status'] == 'partial-failed' and not checked['complete'] and not parent['passed']
        assert raw['first_error'] and not raw['closure_candidate']
        if failure == 'native':
            assert raw['native_evaluations'] == 3
            assert raw['attempted_arcs'] == 8 and raw['completed_arcs'] == 7
            assert raw['rows'][-1]['error']
        else:
            assert raw['native_evaluations'] == 239
            assert raw['attempted_arcs'] == raw['completed_arcs'] == 717
            if failure == 'collection-deadline':
                assert 'TimeoutError: manufactured final-row collection deadline' in raw['first_error']
                assert raw['rows'][-1]['error']
    entry._data_budget(output)
    Path('/private/tmp/ariadna-e29-span-cold-' + (failure or 'complete') + '-path.txt').write_text(str(output) + '\n')


@pytest.mark.parametrize('damage', ['missing-evidence', 'missing-restart', 'wrong-hash',
                                    'wrong-inventory', 'partial', 'profile-pass',
                                    'source-row', 'phase', 'inputs', 'goal', 'seed', 'owner-clock'])
def test_empirical_basis_refuses_before_factory(
    tmp_path: Path, empirical: dict[str, Any], damage: str,
) -> None:
    path = _request(tmp_path, empirical)
    request = cli._read(path)
    factory = Path(request['native_factory']['path'])
    marker = tmp_path / 'factory-was-imported'
    factory.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\nraise AssertionError('forbidden evaluator')\n")
    request['native_factory']['sha256'] = cli._digest(factory)
    if damage == 'missing-evidence':
        del request['locality_evidence']
    elif damage == 'missing-restart':
        del request['restart']
    elif damage == 'wrong-hash':
        request['locality_evidence'] = {**request['locality_evidence'], 'sha256': '0' * 64}
    else:
        members = deepcopy(empirical['locality_members'])
        role = 'episode/episode/orbit-result.json'
        changed = json.loads(members[role])
        if damage == 'partial':
            changed['status'] = 'partial-failed'
        elif damage == 'profile-pass':
            changed['diagnostics']['profile_boundary_comparisons'][0]['agreement_passed'] = True
        elif damage == 'source-row':
            role = 'saved-audit/bundle.json'
            changed = json.loads(members[role])
            changed['provenance']['restart_seed_row_sha256'] = '0' * 64
        elif damage == 'phase':
            changed['phase_hex'] = (1.).hex()
        elif damage == 'inputs':
            role = 'saved-audit/bundle.json'
            changed = json.loads(members[role])
            changed['inputs']['initial_mass_kg'] += 1.
        elif damage in ('goal', 'seed'):
            role = 'saved-audit/bundle.json'
            changed = json.loads(members[role])
            if damage == 'goal':
                changed['goal']['semi_major_axis_m'] += 1.
            else:
                changed['seed']['parameters_hex'][0] = (1.).hex()
        elif damage == 'owner-clock':
            role = 'episode/owner-completion.json'
            changed = json.loads(members[role])
            changed['within7500s'] = False
        members[role] = cli._bytes(changed)
        schema = ('ariadna-e29-restart-closed-evidence-v1' if damage == 'wrong-inventory'
                  else 'ariadna-e29-locality-closed-evidence-v1')
        request['locality_evidence'] = _close(tmp_path / 'changed-basis.zip', members, schema=schema)
    put(path, request)
    with pytest.raises((ValueError, KeyError)):
        entry.load_bundle(path)
    assert not marker.exists() and not Path(request['output']).exists()


def test_actual_cold_short_parent_deadline_preserves_first_failure(
    tmp_path: Path, empirical: dict[str, Any],
) -> None:
    path = _request(tmp_path, empirical)
    output = Path(cli._read(path)['output'])
    # Only reduce the supervisor envelope. This fresh interpreter still owns
    # request reading, exact same saved-evidence admission and child dispatch.
    script = (
        'import json,signal,sys\nfrom pathlib import Path\n'
        'from space_nav import research_orbit_cli as entry\n'
        'before=(signal.getsignal(signal.SIGALRM),signal.getitimer(signal.ITIMER_REAL))\n'
        'result=entry.run_episode(Path(sys.argv[1]),Path(sys.argv[2]),'
        "limits={'orbit-native':.2,'orbit-audit':.2,'total':1.})\n"
        'assert (signal.getsignal(signal.SIGALRM),signal.getitimer(signal.ITIMER_REAL))==before\n'
        'print(json.dumps(result));raise SystemExit(0 if result["passed"] else 2)\n'
    )
    actual = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(path), str(output)],
                            capture_output=True, text=True, timeout=30.)
    assert actual.returncode == 2, _failure(actual, output)
    result = json.loads(actual.stdout)
    assert result['passed'] is False and result['first_error']
    assert len(result['phases']) == 1
    assert not (output / 'orbit-audit-claim.json').exists()
    assert not (output / entry.ADMISSION).exists()
    assert cli._read(output / 'episode-completion.json') == result
    Path('/private/tmp/ariadna-e29-span-cold-parent-deadline-path.txt').write_text(str(output) + '\n')
