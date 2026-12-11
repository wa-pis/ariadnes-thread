"""Authenticate the two immutable failed E22 audit histories without executing them."""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import math
from pathlib import Path, PurePosixPath
from typing import Any
import zipfile

from . import research_sensitivity_cli as cli
from .research_sensitivity_archive import _admit_archive


def _closed(capsule: Path, pin: str, schema: str) -> zipfile.ZipFile:
    payload = capsule.read_bytes()
    if sha256(payload).hexdigest() != pin:
        raise ValueError('closed capsule identity changed')
    archive = zipfile.ZipFile(BytesIO(payload))
    try:
        names = archive.namelist()
        if (len(set(names)) != len(names) or any(
                not name or name.startswith('/') or '\\' in name
                or str(PurePosixPath(name)) != name
                or '..' in name.split('/') for name in names)):
            raise ValueError('duplicate or unsafe capsule member')
        manifest = cli._read(zipfile.Path(archive) / 'evidence-manifest.json')
        pins = manifest['member_sha256']
        if (manifest['schema'] != schema or not isinstance(pins, dict)
                or set(pins) != set(names) - {'evidence-manifest.json'}):
            raise ValueError('closed capsule inventory required')
        for name, expected in pins.items():
            if sha256(archive.read(name)).hexdigest() != expected:
                raise ValueError(f'capsule member changed: {name}')
    except (KeyError, OSError, ValueError, zipfile.BadZipFile):
        archive.close()
        raise
    return archive


def _number(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _failure(directory: zipfile.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    claim = cli._read(directory / 'audit-claim.json')
    completion = cli._read(directory / 'audit-completion.json')
    start, finish, deadline = (completion[key] for key in ('start_s', 'finished_s', 'deadline_s'))
    if (completion['schema'] != 'ariadna-e22-audit-completion-v1'
            or completion['exit_code'] != 2 or type(completion['exit_code']) is not int
            or completion['passed'] is not False
            or not isinstance(completion['first_error'], str) or not completion['first_error']
            or completion['audit_sha256'] is not None
            or (directory / 'audit.json').exists() or (directory / 'audit-late.json').exists()
            or not all(_number(t) for t in (start, finish, deadline))
            or not start <= finish < deadline or not 0 < deadline - start <= 60
            or claim['start_s'] != start or claim['deadline_s'] != deadline):
        raise ValueError('original failed audit evidence required')
    return claim, completion


def admit_pair(capsule: Path, pin: str, failed_capsule: Path,
               failed_pin: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return original observations and joined failed-audit provenance, never old code."""
    with _closed(capsule, pin, 'ariadna-e223-closed-evidence-v1') as first:
        _failure(zipfile.Path(first) / 'episode/episode/')
    raw, proof = _admit_archive(capsule, pin)
    with _closed(failed_capsule, failed_pin, 'ariadna-e224-closed-audit-evidence-v1') as archive:
        root = zipfile.Path(archive)
        manifest = cli._read(root / 'evidence-manifest.json')
        directory = root / 'episode/audit/'
        request = cli._read(directory / 'archive-request.json')
        claim, completion = _failure(directory)
        if (manifest['source_capsule_sha256'] != pin
                or request['schema'] != 'ariadna-e22-archive-audit-request-v1'
                or request['capsule_sha256'] != pin
                or request['start_s'] != completion['start_s']
                or request['deadline_s'] != completion['deadline_s']
                or claim['request_sha256'] != cli._digest(directory / 'archive-request.json')):
            raise ValueError('second failed audit lineage changed')
        sources = request['source_sha256']
        if (not isinstance(sources, dict) or not sources
                or len({Path(p).name for p in sources}) != len(sources)):
            raise ValueError('unique archived source identities required')
        for filename, expected in sources.items():
            if cli._digest(root / ('sources/space_nav/' + Path(filename).name)) != expected:
                raise ValueError(f'archived failed audit source changed: {filename}')
        if cli._read(root / 'episode/stdout.log') != completion:
            raise ValueError('second failed audit stdout differs from completion')
        returned = cli._read(root / 'episode/return.json')
        elapsed, limit = returned['elapsed_s'], returned['limit_s']
        if (returned['exit_code'] != 2 or type(returned['exit_code']) is not int
                or returned['first_error'] is not None
                or returned['capsule_unchanged'] is not True
                or returned['within_external_limit'] is not True
                or not _number(elapsed) or not _number(limit)
                or not 0 <= elapsed < limit <= 60
                or elapsed < completion['finished_s'] - completion['start_s']):
            raise ValueError('second failed audit outer return inconsistent')
        dispatch = cli._read(root / 'episode/dispatch.json')
        command = dispatch['command']
        if (dispatch['capsule_sha256'] != pin
                or dispatch['base_revision'] != manifest['base_revision']
                or any(type(dispatch[key]) is not int or dispatch[key] != expected
                       for key, expected in (('dispatches', 1), ('new_native_calls', 0),
                                             ('new_spice_queries', 0)))
                or not isinstance(command, list) or len(command) != 9
                or not all(isinstance(part, str) and part for part in command)
                or command[1:6] != ['-I', '-B', '-m', cli.MODULE, 'audit-archive']
                or command[6] != request['capsule'] or command[7] != pin):
            raise ValueError('second failed audit dispatch inconsistent')
        proof.update({
            'failed_capsule_sha256': failed_pin,
            'failed_base_revision': manifest['base_revision'],
            'failed_source_sha256': sources,
            'second_failed_audit': {
                'request_sha256': cli._digest(directory / 'archive-request.json'),
                'claim_sha256': cli._digest(directory / 'audit-claim.json'),
                'completion_sha256': cli._digest(directory / 'audit-completion.json'),
                'stderr_sha256': cli._digest(directory / 'audit.stderr.log'),
                'completion': completion,
                'dispatch_sha256': cli._digest(root / 'episode/dispatch.json'),
                'return_sha256': cli._digest(root / 'episode/return.json'),
                'stdout_sha256': cli._digest(root / 'episode/stdout.log')},
        })
    return raw, proof
