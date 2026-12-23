"""Campaign routing and immutable evidence tests; no physical evaluator calls."""
from __future__ import annotations

from copy import deepcopy
import errno
from pathlib import Path
import os
import subprocess
import sys
import time
from typing import Any
import zipfile

import pytest
from space_nav import research_native_closure_cli as entry
from space_nav import research_orbit_campaign as campaign
from space_nav import research_sensitivity_cli as cli


@pytest.fixture(autouse=True)
def artificial_lock_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Keep the real lock implementation while isolating its filesystem boundary."""
    directory = tmp_path/'shared-locks'
    directory.mkdir()

    def isolated_path(value: str | os.PathLike[str]) -> Path:
        return directory if str(value) == '/private/tmp' else Path(value)

    monkeypatch.setattr(campaign, 'Path', isolated_path)
    return directory


def template(root: Path) -> dict[str, Any]:
    start = time.monotonic()
    return {'method': campaign.orbit.EPOCH_SPAN_METHOD, 'data_profile': 'synthetic-qualification',
            'source_sha256': {}, 'continuation': {'path': '/synthetic/source.zip', 'sha256': '1'*64},
            'restart': {'path': '/synthetic/anchor.zip', 'sha256': '2'*64},
            'locality_evidence': {'path': '/synthetic/locality.zip', 'sha256': '3'*64},
            'output': str(root/'block-000001'/'episode'), 'start_s': start,
            'deadline_s': entry._deadline(start, 1500.)}


def fake_block(request: dict[str, Any], directory: Path, *, eligible: bool,
               reason: str | None = None, failed: bool = False) -> dict[str, Any]:
    directory.mkdir()
    cli._write(directory/'request.json', request)
    finished = time.monotonic()
    owner = {'schema': campaign.OWNER, 'base_revision': 'manufactured-only',
             'entry_call_succeeded': not failed, 'first_error': 'manufactured-failure' if failed else None,
             'start_s': request['start_s'], 'deadline_s': request['deadline_s'], 'finished_s': finished,
             'inclusive_elapsed_s': finished-request['start_s'], 'within1500s': True,
             'frozen_checkout_unchanged': True}
    decision = None if failed else {'eligible': eligible, 'reason': reason, 'scientific_acceptance': False}
    cli._write(directory/'owner-completion.json', owner)
    return {'owner': owner, 'decision': decision}


def test_serial_campaign_keeps_anchor_and_chains_closed_direct_parents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path/'campaign'
    data = template(root)
    path = tmp_path/'request.json'
    cli._write(path, data)
    monkeypatch.setattr(campaign.orbit, '_request', lambda _: deepcopy(data))
    requests = []

    def block(request: dict[str, Any], directory: Path) -> dict[str, Any]:
        requests.append(deepcopy(request))
        return fake_block(request, directory, eligible=len(requests) < 3,
                          reason=None if len(requests) < 3 else 'not-solver-limit')

    monkeypatch.setattr(campaign, 'run_block', block)
    result = campaign.run_campaign(path, root)
    assert result['passed'] and result['blocks'] == 3 and result['reason'] == 'not-solver-limit'
    assert not result['scientific_acceptance'] and not result['model_adopted']
    previous_manifest = None
    for number, request in enumerate(requests, 1):
        assert request['restart'] == data['restart']
        assert request['locality_evidence'] == data['locality_evidence']
        manifest_path = root/f'block-{number:06d}-manifest.json'
        manifest = cli._read(manifest_path)
        assert manifest['previous_manifest'] == previous_manifest
        assert manifest['source'] == request['continuation']
        archive = Path(manifest['closed_block']['path'])
        assert archive.exists() and cli._digest(archive) == manifest['closed_block']['sha256']
        if number > 1:
            assert request['continuation'] == cli._read(root/f'block-{number-1:06d}-manifest.json')['closed_block']
            assert data['start_s'] < request['start_s'] < request['deadline_s']
        else:
            assert request['start_s'] == data['start_s']
        previous_manifest = {'path': str(manifest_path), 'sha256': cli._digest(manifest_path)}
    assert result['last_manifest'] == previous_manifest
    assert len(list(root.glob('*.zip'))) == 3
    assert not (root/'block-000004').exists()


@pytest.mark.parametrize('failed,reason', [(True, 'manufactured-failure'), (False, 'nominal-closure'),
                                         (False, 'nonpositive-weighted-cost-reduction')])
def test_terminal_block_is_retained_and_never_replayed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failed: bool, reason: str,
) -> None:
    root = tmp_path/'campaign'
    data = template(root)
    path = tmp_path/'request.json'
    cli._write(path, data)
    monkeypatch.setattr(campaign.orbit, '_request', lambda _: deepcopy(data))
    calls = []

    def block(request: dict[str, Any], directory: Path) -> dict[str, Any]:
        calls.append(request)
        return fake_block(request, directory, eligible=False, reason=reason, failed=failed)

    monkeypatch.setattr(campaign, 'run_block', block)
    result = campaign.run_campaign(path, root)
    assert len(calls) == result['blocks'] == 1 and result['reason'] == reason
    assert result['passed'] is (not failed)
    with zipfile.ZipFile(root/'block-000001.zip') as capsule:
        names = set(capsule.namelist())
        inventory = cli._read(zipfile.Path(capsule)/'inventory.json')
        assert inventory['schema'] == campaign.SCHEMA
        assert set(inventory['files']) == names-{'inventory.json'}
        assert 'episode/owner-completion.json' in inventory['files']
    assert cli._read(root/'campaign-outcome.json') == result
    with pytest.raises(FileExistsError):
        campaign.run_campaign(path, root)
    assert len(calls) == 1


def test_close_block_refuses_symlinks_and_never_overwrites(tmp_path: Path) -> None:
    directory = tmp_path/'block'
    directory.mkdir()
    path = directory/'data.json'
    cli._write(path, {'retained': 'bytes'})
    request = {'source_sha256': {}}
    owner = {'base_revision': 'manufactured-only'}
    destination = tmp_path/'closed.zip'
    first = campaign.close_block(directory, destination, request, owner)
    with pytest.raises(FileExistsError):
        campaign.close_block(directory, destination, request, owner)
    assert cli._digest(destination) == first['sha256']
    (directory/'link.json').symlink_to(path)
    with pytest.raises(ValueError, match='symlink'):
        campaign.close_block(directory, tmp_path/'unsafe.zip', request, owner)
    assert not (tmp_path/'unsafe.zip').exists()


def test_close_block_refuses_changed_runtime_source_payload(tmp_path: Path) -> None:
    directory = tmp_path/'block'
    directory.mkdir()
    source = tmp_path/'manufactured.py'
    source.write_text('changed')
    request = {'source_sha256': {str(source): '0'*64}}
    with pytest.raises(ValueError, match='closed measured source'):
        campaign.close_block(directory, tmp_path/'refused.zip', request, {'base_revision': 'synthetic'})


_LOCK_CHILD = """
from pathlib import Path
import sys
from space_nav import research_orbit_campaign as campaign
lock_root = Path(sys.argv[1])
original_path = Path
campaign.Path = lambda value: lock_root if str(value) == '/private/tmp' else original_path(value)
try:
    with campaign._exclusive({'data_profile': 'synthetic-qualification'}, Path(sys.argv[2])):
        print('locked', flush=True)
        sys.stdin.readline()
except BlockingIOError:
    print('conflict', flush=True)
    raise SystemExit(7)
"""


def test_real_campaign_locks_conflict_across_tmpdir_and_release(
    tmp_path: Path, artificial_lock_directory: Path,
) -> None:
    first_tmp, second_tmp = tmp_path/'tmp-a', tmp_path/'tmp-b'
    first_tmp.mkdir()
    second_tmp.mkdir()
    command = [sys.executable, '-IB', '-c', _LOCK_CHILD, str(artificial_lock_directory)]
    first = subprocess.Popen(command+['shared-key'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, env={**os.environ, 'TMPDIR': str(first_tmp)})
    assert first.stdout is not None
    try:
        assert first.stdout.readline().strip() == 'locked'
        refused = subprocess.run(command+['shared-key'], input='\n', capture_output=True, text=True,
                                 timeout=10, env={**os.environ, 'TMPDIR': str(second_tmp)})
        assert refused.returncode == 7 and refused.stdout.strip() == 'conflict', refused.stderr
        independent = subprocess.run(command+['independent-key'], input='\n', capture_output=True,
                                     text=True, timeout=10, env={**os.environ, 'TMPDIR': str(second_tmp)})
        assert independent.returncode == 0 and independent.stdout.strip() == 'locked', independent.stderr
    finally:
        first.communicate('\n', timeout=10)
    assert first.returncode == 0
    released = subprocess.run(command+['shared-key'], input='\n', capture_output=True, text=True,
                              timeout=10, env={**os.environ, 'TMPDIR': str(second_tmp)})
    assert released.returncode == 0 and released.stdout.strip() == 'locked', released.stderr
    assert list(first_tmp.iterdir()) == list(second_tmp.iterdir()) == []


def test_real_campaign_lock_refuses_symlink_without_modifying_target(
    tmp_path: Path, artificial_lock_directory: Path,
) -> None:
    from hashlib import sha256
    key = tmp_path/'campaign-key'
    target = tmp_path/'unchanged-target'
    target.write_bytes(b'unchanged')
    lock = artificial_lock_directory/('ariadna-orbit-'+sha256(str(key).encode()).hexdigest()+'.lock')
    lock.symlink_to(target)
    with pytest.raises(OSError) as refusal:
        with campaign._exclusive({'data_profile': 'synthetic-qualification'}, key):
            pytest.fail('symlink lock was admitted')
    assert refusal.value.errno == errno.ELOOP
    assert target.read_bytes() == b'unchanged' and lock.is_symlink()
