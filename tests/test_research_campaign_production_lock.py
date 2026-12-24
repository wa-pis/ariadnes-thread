"""Exercise the shared production lock directory with unique artificial keys."""

from __future__ import annotations

import errno
from hashlib import sha256
import os
from pathlib import Path
import select
import stat
import subprocess
import sys

import pytest

from space_nav import research_orbit_campaign as campaign


_LOCK_CHILD = """
from pathlib import Path
import sys
from space_nav import research_orbit_campaign as campaign
try:
    with campaign._exclusive({'data_profile': 'synthetic-qualification'}, Path(sys.argv[1])):
        print('locked', flush=True)
        sys.stdin.readline()
except BlockingIOError:
    print('conflict', flush=True)
    raise SystemExit(7)
"""


def production_lock_path(key: Path) -> Path:
    """Use the production filename contract without relocating its directory."""
    return Path('/tmp') / ('ariadna-orbit-' + sha256(str(key).encode()).hexdigest() + '.lock')


def test_actual_shared_directory_conflicts_across_tmpdir_and_releases(tmp_path: Path) -> None:
    """The real cold-process path stays shared despite independent temp settings."""
    key, independent_key = tmp_path / 'shared-key', tmp_path / 'independent-key'
    temporary_a, temporary_b = tmp_path / 'tmp-a', tmp_path / 'tmp-b'
    temporary_a.mkdir()
    temporary_b.mkdir()
    first_environment = {**os.environ, 'TMPDIR': str(temporary_a)}
    other_environment = {**os.environ, 'TMPDIR': str(temporary_b)}
    command = [sys.executable, '-IB', '-c', _LOCK_CHILD]
    first = subprocess.Popen(command + [str(key)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, env=first_environment)
    paths = [production_lock_path(key), production_lock_path(independent_key)]
    try:
        assert first.stdout is not None
        ready, _, _ = select.select([first.stdout], [], [], 10)
        assert ready, 'cold production lock did not report readiness'
        assert first.stdout.readline().strip() == 'locked'
        assert stat.S_IMODE(paths[0].stat().st_mode) == 0o600
        refused = subprocess.run(command + [str(key)], input='\n', capture_output=True,
                                 text=True, timeout=10, env=other_environment)
        assert refused.returncode == 7 and refused.stdout.strip() == 'conflict', refused.stderr
        independent = subprocess.run(command + [str(independent_key)], input='\n',
                                     capture_output=True, text=True, timeout=10, env=other_environment)
        assert independent.returncode == 0 and independent.stdout.strip() == 'locked', independent.stderr
        _, error = first.communicate('\n', timeout=10)
        assert first.returncode == 0, error
        released = subprocess.run(command + [str(key)], input='\n', capture_output=True,
                                  text=True, timeout=10, env=other_environment)
        assert released.returncode == 0 and released.stdout.strip() == 'locked', released.stderr
        assert list(temporary_a.iterdir()) == list(temporary_b.iterdir()) == []
    finally:
        if first.poll() is None:
            first.kill()
            first.communicate(timeout=10)
        for path in paths:
            path.unlink(missing_ok=True)


def test_actual_shared_directory_refuses_symlink_and_preserves_target(tmp_path: Path) -> None:
    """The production O_NOFOLLOW guard rejects a real shared-directory symlink."""
    key = tmp_path / 'symlink-key'
    target = tmp_path / 'unchanged-target'
    target.write_bytes(b'unchanged production-lock target\n')
    lock = production_lock_path(key)
    lock.symlink_to(target)
    try:
        with pytest.raises(OSError) as caught:
            with campaign._exclusive({'data_profile': 'synthetic-qualification'}, key):
                pytest.fail('production lock admitted a symlink')
        assert caught.value.errno == errno.ELOOP
        assert target.read_bytes() == b'unchanged production-lock target\n'
        assert lock.is_symlink() and lock.resolve() == target.resolve()
    finally:
        lock.unlink(missing_ok=True)
