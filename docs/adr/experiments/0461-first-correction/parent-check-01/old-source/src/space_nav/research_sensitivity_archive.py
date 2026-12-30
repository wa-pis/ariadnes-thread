"""Read-only re-audit of a closed E22 capsule, with a separate offline budget."""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import time
from typing import Any
import zipfile

from . import research_sensitivity_cli as cli


def _sources() -> dict[str, str]:
    return {str(p.resolve()): cli._digest(p)
            for p in Path(__file__).parent.glob('*.py')}


def _admit_archive(capsule: Path, pin: str) -> tuple[dict[str, Any], dict[str, Any]]:
    payload = capsule.read_bytes()
    if sha256(payload).hexdigest() != pin:
        raise ValueError('closed capsule identity changed')
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        names = archive.namelist()
        if (len(set(names)) != len(names) or any(
                name.startswith('/') or '\\' in name or '..' in name.split('/')
                or name.endswith('/') for name in names)):
            raise ValueError('duplicate or unsafe capsule member')
        root = zipfile.Path(archive)
        manifest = cli._read(root / 'evidence-manifest.json')
        pins = manifest['member_sha256']
        if (manifest['schema'] != 'ariadna-e223-closed-evidence-v1'
                or set(pins) != set(names) - {'evidence-manifest.json'}):
            raise ValueError('closed capsule inventory required')
        for name, expected in pins.items():
            if sha256(archive.read(name)).hexdigest() != expected:
                raise ValueError(f'capsule member changed: {name}')
        directory = root / 'episode/episode/'
        request = cli._read(directory / 'request.json')
        sources = request['source_sha256']
        if not sources or len({Path(p).name for p in sources}) != len(sources):
            raise ValueError('unique original source identities required')
        for filename, expected in sources.items():
            if cli._digest(root / ('sources/space_nav/' + Path(filename).name)) != expected:
                raise ValueError(f'original source identity changed: {filename}')
        evaluator = 'sources/space_nav/' + Path(request['evaluator']).name
        if cli._digest(root / evaluator) != request['evaluator_sha256']:
            raise ValueError('original evaluator identity changed')
        if sha256(cli._bytes(request['inputs'])).hexdigest() != request['input_sha256']:
            raise ValueError('original input identity changed')
        raw, parent = cli._admit_receipts(directory)
        previous_claim = cli._read(directory / 'audit-claim.json')
        previous_audit = cli._read(directory / 'audit-completion.json')
        if (previous_claim['request_sha256'] != cli._digest(directory / 'request.json')
                or previous_audit['schema'] != 'ariadna-e22-audit-completion-v1'
                or previous_audit['passed'] is not False
                or not previous_audit['first_error']
                or previous_audit['audit_sha256'] is not None
                or (directory / 'audit.json').exists()):
            raise ValueError('original failed audit evidence required')
        proof = {'capsule_sha256': pin, 'base_revision': manifest['base_revision'],
                 'request_sha256': cli._digest(directory / 'request.json'),
                 'raw_sha256': cli._digest(directory / 'raw.json'),
                 'original_source_sha256': sources,
                 'original_evaluator_sha256': request['evaluator_sha256'],
                 'original_audit_claim_sha256': cli._digest(directory / 'audit-claim.json'),
                 'original_audit_completion_sha256': cli._digest(directory / 'audit-completion.json'),
                 'original_audit': previous_audit,
                 'original_audit_stderr_sha256': cli._digest(directory / 'audit.stderr.log'),
                 'process_succeeded': parent['process_succeeded'],
                 'recovered_artifact': not parent['process_succeeded'],
                 'new_native_calls': 0, 'new_spice_queries': 0}
    return raw, proof


def audit_worker(directory: Path) -> int:
    """Authenticate old bytes; execute only the maintained independent analyzer."""
    from .research_sensitivity_audit import audit_result

    request = cli._read(directory / 'archive-request.json')
    claim = cli._read(directory / 'audit-claim.json')
    if (request['schema'] != 'ariadna-e22-archive-audit-request-v1'
            or claim['request_sha256'] != cli._digest(directory / 'archive-request.json')
            or request['source_sha256'] != _sources()):
        raise ValueError('new audit source/request identity changed')
    deadline = request['deadline_s']
    cli._check(deadline)
    raw, proof = _admit_archive(Path(request['capsule']), request['capsule_sha256'])
    cli._check(deadline)
    report = audit_result(raw)
    report.update(proof)
    report['auditor_source_sha256'] = request['source_sha256']
    if _sources() != request['source_sha256']:
        raise ValueError('audit sources changed during readback')
    cli._check(deadline)
    cli._write(directory / 'audit.json', report)
    cli._check(deadline)
    return 0


def audit_archive(capsule: Path, pin: str, directory: Path) -> dict[str, Any]:
    """Consume one new 60-second offline audit; never renew the native grant."""
    start = time.monotonic()
    deadline = start + cli.LIMITS['audit']
    capsule, directory = capsule.resolve(), directory.resolve()
    request = {'schema': 'ariadna-e22-archive-audit-request-v1',
               'capsule': str(capsule), 'capsule_sha256': pin,
               'start_s': start, 'deadline_s': deadline, 'source_sha256': _sources()}
    directory.mkdir(parents=False, exist_ok=False)
    cli._write(directory / 'archive-request.json', request)
    cli._write(directory / 'audit-claim.json',
               {'request_sha256': cli._digest(directory / 'archive-request.json'),
                'start_s': start, 'deadline_s': deadline})
    command = [sys.executable, '-I', '-B', '-m', cli.MODULE,
               '_archive-audit-worker', str(directory)]
    return cli._supervise_audit(directory, command, start, deadline)
