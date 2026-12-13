"""Cold saved-capsule audits use manufactured observations, never ephemerides."""
from __future__ import annotations

from hashlib import sha256
from fractions import Fraction
import json
import math
from pathlib import Path
import time
from typing import Any
import zipfile

import pytest
from space_nav import research_sensitivity_archive as archive
from space_nav import research_sensitivity_cli as cli
from test_research_sensitivity_cli import FACTORY, invoke, manufactured, packet

EPISODE = 'episode/episode/'


def _json_member(members: dict[str, bytes], name: str) -> dict[str, Any]:
    return json.loads(members[EPISODE + name])


def _pin_request(members: dict[str, bytes], request: dict[str, Any]) -> None:
    members[EPISODE + 'request.json'] = cli._bytes(request)
    pin = sha256(members[EPISODE + 'request.json']).hexdigest()
    for name in ('claim.json', 'worker-completion.json', 'parent.json', 'audit-claim.json'):
        value = _json_member(members, name)
        value['request_sha256'] = pin
        members[EPISODE + name] = cli._bytes(value)


def _capsule(path: Path, members: dict[str, bytes], *, bad_manifest: bool = False,
             duplicate: bool = False) -> str:
    pins = {name: sha256(value).hexdigest() for name, value in members.items()}
    if bad_manifest:
        pins[EPISODE + 'raw.json'] = '0' * 64
    manifest = {'schema': 'ariadna-e223-closed-evidence-v1',
                'base_revision': 'manufactured-only', 'member_sha256': pins}
    with zipfile.ZipFile(path, 'w') as stream:
        for name, value in members.items():
            stream.writestr(name, value)
        stream.writestr('evidence-manifest.json', cli._bytes(manifest))
        if duplicate:
            with pytest.warns(UserWarning, match='Duplicate name'):
                stream.writestr(EPISODE + 'raw.json', members[EPISODE + 'raw.json'])
    return sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope='module')
def retained(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, bytes], Path]:
    root = tmp_path_factory.mktemp('manufactured-closed-e22')
    evaluator, trace = root / 'evaluator.py', root / 'evaluations.jsonl'
    evaluator.write_bytes(FACTORY.read_bytes())
    inputs, output = root / 'input.json', root / 'episode'
    inputs.write_bytes(cli._bytes(manufactured(trace_path=str(trace))))
    run = invoke('run', inputs, output, '--evaluator', evaluator)
    assert run.returncode == 0, run.stderr
    raw = packet(output / 'raw.json')
    assert (raw['objective_calls'], raw['completed_arcs']) == (52, 156)
    assert len(raw['inputs']['historical_nominal']) == 3
    members = {EPISODE + path.name: path.read_bytes() for path in output.iterdir()}
    request = _json_member(members, 'request.json')
    for source in request['source_sha256']:
        members['sources/space_nav/' + Path(source).name] = Path(source).read_bytes()
    members['sources/space_nav/' + evaluator.name] = evaluator.read_bytes()
    started = packet(output / 'parent.json')['finished_s']
    previous = {'schema': 'ariadna-e22-audit-completion-v1', 'exit_code': 2,
                'start_s': started, 'finished_s': started + 0.01, 'deadline_s': started + 60,
                'first_error': 'ValueError: E22 audit: frozen plan',
                'passed': False, 'audit_sha256': None}
    members[EPISODE + 'audit-completion.json'] = cli._bytes(previous)
    members[EPISODE + 'audit-claim.json'] = cli._bytes(
        {'request_sha256': '', 'start_s': started, 'deadline_s': started + 60})
    members[EPISODE + 'audit.stderr.log'] = b'E22 audit: frozen plan\n'
    # Archived code differs from maintained code and must never be executed.
    old_auditor = next(p for p in request['source_sha256']
                       if Path(p).name == 'research_sensitivity_audit.py')
    key = 'sources/space_nav/' + Path(old_auditor).name
    members[key] = b'raise AssertionError("archived code executed")\n' + members[key]
    request['source_sha256'][old_auditor] = sha256(members[key]).hexdigest()
    _pin_request(members, request)
    evaluator.write_text('raise AssertionError("evaluator executed again")\n')
    return members, trace


def test_cold_archive_audit_preserves_failure_without_reexecution(
        tmp_path: Path, retained: tuple[dict[str, bytes], Path]) -> None:
    members, trace = retained
    capsule, output = tmp_path / 'closed.zip', tmp_path / 'audit'
    pin = _capsule(capsule, members)
    before, calls = capsule.read_bytes(), trace.read_bytes()
    result = invoke('audit-archive', capsule, pin, output)
    assert result.returncode == 0, result.stderr + (output / 'audit.stderr.log').read_text()
    report = packet(output / 'audit.json')
    assert report['status'] == 'passed-comparison-evidence-only'
    assert (report['rows_checked'], report['attempted_arcs_checked']) == (52, 156)
    assert report['scientific_acceptance'] is report['model_adopted'] is False
    assert report['new_native_calls'] == report['new_spice_queries'] == 0
    assert report['process_succeeded'] is True and report['recovered_artifact'] is False
    assert report['original_audit'] == _json_member(members, 'audit-completion.json')
    assert report['original_audit_completion_sha256'] == sha256(
        members[EPISODE + 'audit-completion.json']).hexdigest()
    assert report['original_source_sha256'] != report['auditor_source_sha256']
    assert packet(output / 'audit-completion.json')['passed'] is True
    assert capsule.read_bytes() == before and trace.read_bytes() == calls
    output_before = {p.name: p.read_bytes() for p in output.iterdir()}
    assert invoke('audit-archive', capsule, pin, output).returncode == 2
    assert {p.name: p.read_bytes() for p in output.iterdir()} == output_before
    assert capsule.read_bytes() == before and trace.read_bytes() == calls


@pytest.mark.parametrize('damage,message', [
    ('whole-hash', 'closed capsule identity'), ('manifest', 'capsule member changed'),
    ('source', 'original source identity'), ('receipt', 'complete artifact/receipt identity'),
    ('input', 'original input identity'), ('false-audit', 'original failed audit evidence'),
    ('late-native', 'late or inconsistent original phase timing'),
    ('late-marker', 'late parent'), ('duplicate', 'duplicate or unsafe'),
])
def test_archive_rejects_repacked_corruption(
        tmp_path: Path, retained: tuple[dict[str, bytes], Path], damage: str, message: str) -> None:
    members, trace = retained
    members = dict(members)
    if damage == 'source':
        members['sources/space_nav/research_sensitivity.py'] += b'\n# changed\n'
    elif damage == 'input':
        request = _json_member(members, 'request.json')
        request['input_sha256'] = '0' * 64
        _pin_request(members, request)
    elif damage in ('receipt', 'late-native'):
        value = _json_member(members, 'parent.json')
        if damage == 'receipt':
            value['raw_sha256'] = '0' * 64
        else:
            began = value['campaign_start_s']
            value['finished_s'] = math.nextafter(began+1320, math.inf)
            assert Fraction(value['finished_s'])-Fraction(began) >= 1320
        members[EPISODE + 'parent.json'] = cli._bytes(value)
    elif damage == 'false-audit':
        value = _json_member(members, 'audit-completion.json')
        value['passed'] = True
        members[EPISODE + 'audit-completion.json'] = cli._bytes(value)
    elif damage == 'late-marker':
        members[EPISODE + 'parent-late.json'] = b'{"observed_s":999}\n'
    capsule, output = tmp_path / 'closed.zip', tmp_path / 'audit'
    pin = _capsule(capsule, members, bad_manifest=damage == 'manifest', duplicate=damage == 'duplicate')
    before, calls = capsule.read_bytes(), trace.read_bytes()
    result = invoke('audit-archive', capsule, '0' * 64 if damage == 'whole-hash' else pin, output)
    assert result.returncode == 2
    assert message in (output / 'audit.stderr.log').read_text()
    assert packet(output / 'audit-completion.json')['passed'] is False
    assert not (output / 'audit.json').exists()
    assert capsule.read_bytes() == before and trace.read_bytes() == calls


@pytest.mark.parametrize('damage,message', [('source', 'source/request identity'),
                                           ('deadline', 'phase deadline exhausted')])
def test_archive_worker_checks_current_identity_and_deadline_before_reading_capsule(
        tmp_path: Path, damage: str, message: str) -> None:
    sources = archive._sources()
    if damage == 'source':
        sources[next(iter(sources))] = '0' * 64
    request = {'schema': 'ariadna-e22-archive-audit-request-v1',
               'capsule': str(tmp_path / 'must-not-be-read.zip'), 'capsule_sha256': '0' * 64,
               'source_sha256': sources, 'deadline_s': time.monotonic() - 1}
    cli._write(tmp_path / 'archive-request.json', request)
    cli._write(tmp_path / 'audit-claim.json',
               {'request_sha256': cli._digest(tmp_path / 'archive-request.json')})
    result = invoke('_archive-audit-worker', tmp_path)
    assert result.returncode == 2 and message in result.stderr
    assert not (tmp_path / 'audit.json').exists()
