"""Pure archive admission rejects fabricated failed-audit lineage corruption."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any
import zipfile

import pytest
from space_nav import research_sensitivity_cli as cli
from space_nav.research_sensitivity_lineage import admit_pair
from test_research_sensitivity_derived import _pair, _second_capsule
import test_research_sensitivity_derived as derived_tests

manufactured_pair = derived_tests.manufactured_pair


def test_joined_lineage_accepts_missing_or_empty_optional_stdout(
        tmp_path: Path,
        manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path]) -> None:
    first, first_pin, second, second_pin, trace = _pair(tmp_path, manufactured_pair)
    original, evaluations = (first.read_bytes(), second.read_bytes()), trace.read_bytes()
    raw, proof = admit_pair(first, first_pin, second, second_pin)
    assert len(raw['rows']) == 52
    assert proof['original_audit']['exit_code'] == 2
    assert proof['second_failed_audit']['completion']['exit_code'] == 2
    assert proof['failed_capsule_sha256'] == second_pin
    with zipfile.ZipFile(second) as capsule:
        members = {n: capsule.read(n) for n in capsule.namelist() if n != 'evidence-manifest.json'}
    members['episode/audit/audit.stdout.log'] = b''
    second_pin = _second_capsule(second, members, first_pin)
    assert admit_pair(first, first_pin, second, second_pin)[1]['failed_capsule_sha256'] == second_pin
    assert first.read_bytes() == original[0]
    assert trace.read_bytes() == evaluations


@pytest.mark.parametrize('damage', [
    'whole-pin', 'claim-pin', 'claim-clock', 'failure-exit', 'failure-error', 'failure-late',
    'late-marker', 'request-pin', 'return-exit', 'return-negative', 'return-short', 'return-limit',
    'return-false', 'dispatch-count', 'dispatch-command', 'manifest-join', 'duplicate-json',
    'nonfinite-json', 'unsafe-alias', 'duplicate-member', 'manifest-member-pin',
])
def test_repacked_second_lineage_is_not_trusted(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        damage: str) -> None:
    first, first_pin, second, second_pin, trace = _pair(tmp_path, manufactured_pair)
    with zipfile.ZipFile(second) as capsule:
        members = {n: capsule.read(n) for n in capsule.namelist() if n != 'evidence-manifest.json'}
    if damage.startswith('claim-'):
        name = 'episode/audit/audit-claim.json'
        value = json.loads(members[name])
        value['request_sha256' if damage == 'claim-pin' else 'start_s'] = '0' * 64
        members[name] = cli._bytes(value)
    elif damage.startswith('failure-'):
        name = 'episode/audit/audit-completion.json'
        value = json.loads(members[name])
        if damage == 'failure-exit':
            value['exit_code'] = 0
        elif damage == 'failure-error':
            value['first_error'] = True
        else:
            value['finished_s'] = value['deadline_s']
        members[name] = cli._bytes(value)
    elif damage == 'late-marker':
        members['episode/audit/audit-late.json'] = b'{"observed_s":999}\n'
    elif damage == 'request-pin':
        name = 'episode/audit/archive-request.json'
        value = json.loads(members[name])
        value['capsule_sha256'] = '0' * 64
        members[name] = cli._bytes(value)
    elif damage.startswith('return-'):
        name = 'episode/return.json'
        value = json.loads(members[name])
        if damage == 'return-exit':
            value['exit_code'] = 0
        elif damage == 'return-negative':
            value['elapsed_s'] = -1
        elif damage == 'return-short':
            value['elapsed_s'] = 0
        elif damage == 'return-limit':
            value['limit_s'] = 61
        else:
            value['capsule_unchanged'] = False
        members[name] = cli._bytes(value)
    elif damage.startswith('dispatch-'):
        name = 'episode/dispatch.json'
        value = json.loads(members[name])
        if damage == 'dispatch-count':
            value['dispatches'] = True
        else:
            value['command'][6] = '/different/from/request.zip'
        members[name] = cli._bytes(value)
    elif damage == 'duplicate-json':
        name = 'episode/audit/archive-request.json'
        members[name] = members[name].rstrip()[:-1] + b', "capsule_sha256":"duplicate"}\n'
    elif damage == 'nonfinite-json':
        name = 'episode/audit/archive-request.json'
        members[name] = members[name].rstrip()[:-1] + b', "overflow":1e999}\n'
    elif damage == 'unsafe-alias':
        members['sources//alias.py'] = b'never executed'
    second_pin = _second_capsule(second, members, first_pin)
    if damage in ('manifest-join', 'manifest-member-pin', 'duplicate-member'):
        with zipfile.ZipFile(second) as capsule:
            manifest: dict[str, Any] = json.loads(capsule.read('evidence-manifest.json'))
        if damage == 'manifest-join':
            manifest['source_capsule_sha256'] = '0' * 64
        if damage == 'manifest-member-pin':
            manifest['member_sha256']['episode/return.json'] = '0' * 64
        with zipfile.ZipFile(second, 'w') as capsule:
            for name, value in members.items():
                capsule.writestr(name, value)
            capsule.writestr('evidence-manifest.json', cli._bytes(manifest))
            if damage == 'duplicate-member':
                with pytest.warns(UserWarning, match='Duplicate name'):
                    capsule.writestr('episode/return.json', members['episode/return.json'])
        second_pin = sha256(second.read_bytes()).hexdigest()
    before, calls = (first.read_bytes(), second.read_bytes()), trace.read_bytes()
    with pytest.raises(ValueError):
        admit_pair(first, first_pin, second, '0' * 64 if damage == 'whole-pin' else second_pin)
    assert (first.read_bytes(), second.read_bytes()) == before
    assert trace.read_bytes() == calls
