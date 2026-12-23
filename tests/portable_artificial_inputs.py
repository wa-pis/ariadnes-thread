"""Fresh artificial source inventories, confined to an explicitly trusted root."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from hashlib import sha256
from pathlib import Path, PurePosixPath


def source_snapshot(root: Path, relative_paths: Iterable[str]) -> dict[str, str]:
    """Hash distinct regular files addressed by full paths relative to ``root``."""
    trusted = root.resolve(strict=True)
    result: dict[str, str] = {}
    for relative in relative_paths:
        name = PurePosixPath(relative)
        if (not relative or name.is_absolute() or '..' in name.parts
                or str(name) != relative):
            raise ValueError('artificial source path outside trusted root or noncanonical')
        path = trusted.joinpath(*name.parts)
        if any(parent.is_symlink() for parent in (path, *path.parents) if parent != trusted):
            raise ValueError('artificial source symlink refused')
        resolved = path.resolve()
        if not resolved.is_relative_to(trusted):
            raise ValueError('artificial source path outside trusted root')
        if str(resolved) in result:
            raise ValueError('duplicate artificial source path')
        if not resolved.is_file():
            raise ValueError('missing artificial source file: '+relative)
        result[str(resolved)] = sha256(resolved.read_bytes()).hexdigest()
    return result


def verify_snapshot(root: Path, snapshot: Mapping[str, str]) -> None:
    """Reject missing, escaping or changed artificial source bytes."""
    trusted = root.resolve(strict=True)
    names = []
    for name in snapshot:
        path = Path(name)
        if not path.is_absolute() or not path.is_relative_to(trusted):
            raise ValueError('artificial source path outside trusted root')
        names.append(path.relative_to(trusted).as_posix())
    if source_snapshot(trusted, names) != dict(snapshot):
        raise ValueError('artificial source byte mismatch')


def campaign_command(lock_root: Path, request: Path, output: Path) -> list[str]:
    """Run the actual cold CLI with only its artificial lock directory relocated."""
    import sys
    lock_root.mkdir(exist_ok=True)
    launcher = """
import json
from pathlib import Path
import sys
from space_nav import research_native_closure_cli as entry
from space_nav import research_orbit_campaign as campaign
lock_root = Path(sys.argv[1])
request, output = sys.argv[2:]
assert json.loads(Path(request).read_bytes())['data_profile'] == 'synthetic-qualification'
original_path = Path
campaign.Path = lambda value: lock_root if str(value) == '/private/tmp' else original_path(value)
raise SystemExit(entry.main(['orbit-campaign', request, output]))
"""
    return [sys.executable, '-IB', '-c', launcher, str(lock_root), str(request), str(output)]


def continuous_command(lock_root: Path, request: Path, output: Path) -> list[str]:
    """Keep the real cold supervisor and worker; relocate its synthetic lock only."""
    import sys
    lock_root.mkdir(exist_ok=True)
    launcher = """
import json
from pathlib import Path
import sys
from space_nav import research_continuous_cli as entry
from space_nav import research_orbit_campaign as campaign
lock_root = Path(sys.argv[1])
request, output = sys.argv[2:]
wrapper = json.loads(Path(request).read_bytes())
admission = json.loads(Path(wrapper['admission_request']['path']).read_bytes())
assert admission['data_profile'] == 'synthetic-qualification'
original_path = Path
campaign.Path = lambda value: lock_root if str(value) == '/private/tmp' else original_path(value)
raise SystemExit(entry.main([request, output]))
"""
    return [sys.executable, '-IB', '-c', launcher, str(lock_root), str(request), str(output)]
