"""Cold ADR0396 transport using artificial closed evidence and evaluator boundaries."""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from typing import Any, Iterator

import pytest
from space_nav import research_native_closure_cli as maintained
from space_nav import research_orbit_cli as entry
from space_nav import research_orbit_closure as producer
from space_nav import research_sensitivity_cli as cli

import _e29_archives as archives
from test_research_orbit_locality_cli import invoke, put
from test_research_orbit_span_cli import empirical as _empirical, _failure, _request as _span_request

_METADATA = archives.metadata


@contextmanager
def _epochs(explicit: bool) -> Iterator[None]:
    def metadata() -> Any:
        prior, body, endpoint = _METADATA()
        if explicit:
            prior['candidate']['departure_epoch_tdb_s'] = 0.
        return prior, body, endpoint
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(archives, 'metadata', metadata)
        yield


@pytest.fixture(scope='module')
def empirical(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    # The complete artificial predecessor chain is admitted in cold processes;
    # add explicit epoch scalars at its manufactured data boundary only.
    with _epochs(True):
        return _empirical.__wrapped__(tmp_path_factory)


@pytest.fixture(scope='module')
def no_epoch_empirical(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    with _epochs(False):
        return _empirical.__wrapped__(tmp_path_factory)


def _request(tmp_path: Path, evidence: dict[str, Any], *, failure: str = '', explicit: bool = True) -> Path:
    with _epochs(explicit):
        path = _span_request(tmp_path, evidence, failure=failure)
    request = cli._read(path)
    request['method'] = entry.EPOCH_SPAN_METHOD
    factory = Path(request['native_factory']['path'])
    factory.write_text(factory.read_text().replace('ariadna-e29-anisotropic-policy-v1',
                                                  'ariadna-e29-epoch-span-policy-v1'))
    request['native_factory']['sha256'] = cli._digest(factory)
    put(path, request)
    return path


@pytest.mark.parametrize('failure', ['', 'native', 'finalizer', 'collection-deadline'])
def test_actual_cold_epoch_span_full239_by717_or_retained_partial(
    tmp_path: Path, empirical: dict[str, Any], failure: str,
) -> None:
    path = _request(tmp_path, empirical, failure=failure)
    request = cli._read(path)
    actual = invoke(path)
    output = Path(request['output'])
    assert (output / entry.FILES['orbit-native']).exists(), _failure(actual, output)
    raw = cli._read(output / entry.FILES['orbit-native'])
    assert (output / entry.FILES['orbit-audit']).exists(), _failure(actual, output)
    checked = cli._read(output / entry.FILES['orbit-audit'])
    parent = cli._read(output / 'episode-completion.json')
    assert raw['schema'] == 'ariadna-e29-span-result-v1' and raw['method'] == entry.EPOCH_SPAN_METHOD
    assert checked['schema'] == 'ariadna-e29-span-audit-v1'
    assert checked['passed'] and checked['timely'] and checked['qualification_only']
    assert raw['numerical_policy'] == producer.span_policy(method=entry.EPOCH_SPAN_METHOD)
    assert raw['numerical_policy']['epoch_guard_ulps_hex'] == (1.).hex()
    assert raw['provenance']['locality_basis']['profile_agreement_passed'] is False
    assert raw['rows'][0]['parameters_hex'] == empirical['seed']['parameters_hex']
    assert raw['rows'][0]['final_state_si'] == empirical['seed']['final_state_si']
    assert raw['preparation_deadline_s'] <= maintained._deadline(request['start_s'], 120.)
    assert raw['deadline_s'] <= maintained._deadline(request['start_s'], 1320.)
    assert parent['deadline_s'] <= maintained._deadline(request['start_s'], 1500.)
    assert not raw['scientific_acceptance'] and not parent['scientific_acceptance']
    if not failure:
        assert actual.returncode == 0, _failure(actual, output)
        assert raw['status'] == 'completed' and checked['complete'] and parent['passed']
        assert raw['native_evaluations'] == 239
        assert raw['attempted_arcs'] == raw['completed_arcs'] == 717
        assert raw['objective_requests'] == len(raw['jacobians']) == 18
        assert raw['nominal_closure'] is raw['tighter_closure'] is True
        assert raw['numerical_agreement'] is False and raw['closure_candidate'] is False
    else:
        assert actual.returncode == 2, _failure(actual, output)
        assert raw['status'] == 'partial-failed' and not checked['complete'] and not parent['passed']
        assert raw['first_error'] and parent['first_error'] and not raw['closure_candidate']
        if failure == 'native':
            assert raw['native_evaluations'] == 3
            assert raw['attempted_arcs'] == 8 and raw['completed_arcs'] == 7
        else:
            assert raw['native_evaluations'] == 239
            assert raw['attempted_arcs'] == raw['completed_arcs'] == 717
    entry._data_budget(output)
    Path('/private/tmp/ariadna-e29-epoch-cold-' + (failure or 'complete') + '-path.txt').write_text(str(output) + '\n')


def test_actual_cold_early_epoch_refusal_keeps_original_profile_and_error_without_factory_or_audit(
    tmp_path: Path, no_epoch_empirical: dict[str, Any],
) -> None:
    path = _request(tmp_path, no_epoch_empirical, explicit=False)
    request = cli._read(path)
    output = Path(request['output'])
    factory = Path(request['native_factory']['path'])
    marker = tmp_path / 'factory-was-imported'
    factory.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\nraise AssertionError('forbidden factory')\n")
    request['native_factory']['sha256'] = cli._digest(factory)
    put(path, request)
    actual = invoke(path)
    assert actual.returncode == 2, _failure(actual, output)
    raw = cli._read(output / entry.FILES['orbit-native'])
    phase = cli._read(output / 'orbit-native-completion.json')
    parent = cli._read(output / 'episode-completion.json')
    assert raw['status'] == 'preflight-refused' and raw['first_error']
    assert raw['qualification_only'] is phase['qualification_only'] is parent['qualification_only'] is True
    assert phase['passed'] is parent['passed'] is False
    assert parent['first_error'] == phase['first_error'] == raw['first_error']
    assert 'data profile' not in parent['first_error']
    assert raw['bundle_sha256'] == sha256(cli._bytes(entry.load_bundle(path))).hexdigest()
    assert raw['native_evaluations'] == raw['solver_calls'] == raw['attempted_arcs'] == 0
    assert raw['rows'] == [] and raw['initializer'] == {}
    assert not marker.exists() and not (output / entry.ADMISSION).exists()
    assert not (output / 'orbit-audit-claim.json').exists()
    assert len(parent['phases']) == 1 and parent['phases'][0]['process']['exit_code'] == 2
    assert phase['report_sha256'] == cli._digest(output / entry.FILES['orbit-native'])
    Path('/private/tmp/ariadna-e29-epoch-cold-preflight-refusal-path.txt').write_text(str(output) + '\n')


@pytest.mark.parametrize('damage', ['restart', 'locality_evidence', 'unknown-method', 'expanded-clock'])
def test_epoch_request_admission_remains_strict(
    tmp_path: Path, empirical: dict[str, Any], damage: str,
) -> None:
    path = _request(tmp_path, empirical)
    request = cli._read(path)
    if damage in ('restart', 'locality_evidence'):
        del request[damage]
    elif damage == 'unknown-method':
        request['method'] += '-changed'
    else:
        request['deadline_s'] = request['start_s'] + 1501.
    put(path, request)
    actual = invoke(path)
    assert actual.returncode == 2 and not Path(request['output']).exists()


def test_actual_cold_epoch_parent_deadline_remains_smaller_only(
    tmp_path: Path, empirical: dict[str, Any],
) -> None:
    path = _request(tmp_path, empirical)
    output = Path(cli._read(path)['output'])
    script = ('import json,sys\nfrom pathlib import Path\n'
              'from space_nav import research_orbit_cli as entry\n'
              'result=entry.run_episode(Path(sys.argv[1]),Path(sys.argv[2]),'
              "limits={'orbit-native':.2,'orbit-audit':.2,'total':1.})\n"
              'print(json.dumps(result));raise SystemExit(0 if result["passed"] else 2)\n')
    actual = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(path), str(output)],
                            capture_output=True, text=True, timeout=30.)
    assert actual.returncode == 2, _failure(actual, output)
    parent = cli._read(output / 'episode-completion.json')
    assert not parent['passed'] and parent['first_error']
    assert not (output / 'orbit-audit-claim.json').exists()
    Path('/private/tmp/ariadna-e29-epoch-cold-parent-deadline-path.txt').write_text(str(output) + '\n')
