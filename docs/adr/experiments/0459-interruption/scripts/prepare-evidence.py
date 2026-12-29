"""Assemble immutable documentation evidence; never edit the scientific run."""
from __future__ import annotations

import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import tarfile

ROOT = Path('/Users/agrudin/ariadna/e46-interruption-20261229')
SCIENCE = Path('/Users/agrudin/ariadna/e46-recovery-20261228/science-01')
DEST = ROOT / 'publication/docs/adr/experiments/0459-interruption'


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def copy(source: Path, relative: str) -> None:
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as original, target.open('xb') as retained:
        shutil.copyfileobj(original, retained)
    assert sha(source) == sha(target)


def split(source: Path, relative: str) -> dict:
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    parts = []
    with source.open('rb') as stream:
        while data := stream.read(64 * 1024 * 1024):
            path = Path(str(target) + '.part-%03d' % len(parts))
            with path.open('xb') as retained:
                retained.write(data)
            parts.append({'path': path.relative_to(DEST).as_posix(), 'bytes': len(data), 'sha256': sha(path)})
    return {'original_bytes': source.stat().st_size, 'joined_sha256': sha(source), 'parts': parts}


def write(relative: str, value: object) -> None:
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def main() -> None:
    receipt = json.loads((ROOT / 'final-prefix-result.json').read_text())
    custody = json.loads((ROOT / 'custody-verification.json').read_text())
    assert receipt['child_exit_code'] == receipt['observer_exit_code'] == 0
    assert receipt['claims_unchanged'] and custody['complete']
    raw = (ROOT / 'final-prefix.stdout').read_text()
    verdict, end = json.JSONDecoder().raw_decode(raw)
    assert raw[end:].strip() == 'scientific-imports:0'
    assert verdict['prefix_valid'] is True and verdict['complete'] is False
    assert verdict['committed_events'] == 6
    assert verdict['summary']['accepted_steps'] == 4
    assert verdict['summary']['last_t2'] == 'case-00000006'
    assert verdict['summary']['last_t3'] == 'case-00000007'
    assert verdict['resume_authorized'] is False and verdict['physical_validation'] is False
    assert verdict['summary']['orbit_closure'] is False
    assert verdict['unconsumed_observations'] == ['case-00000037']
    assert verdict['unconsumed_solver_directories'] == ['attempt-00000006']
    assert verdict['uncommitted_event_files'] == []
    assert verdict['last_state']['model']['kind'] == 'observed'
    assert verdict['last_state']['model']['admitted'] is True
    inventory = json.loads((ROOT / 'observation-inventory.json').read_text())
    assert len(inventory['rows']) == inventory['completed'] == 37
    assert {row['case'] for row in inventory['rows']} == {'case-%08d' % n for n in range(37)}
    assert sum(row['profile'].endswith('-t2-v1') for row in inventory['rows']) == 33
    assert sum(row['profile'].endswith('-t3-v1') for row in inventory['rows']) == 4
    reduced = {key: value for key, value in verdict.items() if key != 'last_state'}
    reduced['last_state'] = {key: value for key, value in verdict['last_state'].items() if key != 'model'}
    reduced['last_model'] = {key: value for key, value in verdict['last_state']['model'].items()
                           if key in ('kind', 'admitted', 'reason', 'rank', 'method', 'spectra')}
    del raw, verdict
    DEST.mkdir(parents=True, exist_ok=False)
    write('prefix-summary.json', reduced)
    for source in sorted((ROOT / 'host-forensics').iterdir()):
        if source.is_file():
            copy(source, 'host-forensics/' + source.name)
    for name in ('observation-inventory.json', 'during-check-snapshot.json',
                 'final-prefix-started.json', 'final-prefix-result.json', 'final-prefix.stderr',
                 'prefix-check-preparation.json', 'custody-verification.json',
                 'selected-metadata-members.json', 'archive.stdout', 'archive.stderr',
                 'custody-verification.stdout', 'custody-verification.stderr'):
        copy(ROOT / name, name)
    for name in ('archive-run.py', 'verify-custody.py', 'prefix-check-observer.py', 'prepare-evidence.py', 'prepare-docs.py'):
        copy(ROOT / name, 'scripts/' + name)
    copy(ROOT / 'archive/custody.json', 'custody.json')
    copy(ROOT / 'archive/members.jsonl.gz', 'members.jsonl.gz')
    for source in sorted(SCIENCE.iterdir()):
        if source.is_file():
            copy(source, 'execution/' + source.name)
    for source in sorted((ROOT / 'partial-review').iterdir()):
        if source.is_file():
            copy(source, 'reviews/' + source.name)
    metadata = json.loads((ROOT / 'selected-metadata-members.json').read_text())
    expected = {row['path']: row for row in metadata['members']}
    seen = set()
    with tarfile.open(ROOT / 'selected-metadata.tar.gz', mode='r|gz') as archive:
        for member in archive:
            row = expected[member.name]
            assert member.name not in seen and member.isfile() and member.size == row['bytes']
            stream = archive.extractfile(member)
            assert stream is not None
            with stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == row['sha256']
            seen.add(member.name)
    assert seen == set(expected)
    selected = split(ROOT / 'selected-metadata.tar.gz', 'selected-metadata.tar.gz')
    selected['members_verified'] = len(seen)
    write('selected-metadata.json', selected)
    compressed = ROOT / 'final-prefix.stdout.gz'
    with (ROOT / 'final-prefix.stdout').open('rb') as source, compressed.open('xb') as target:
        with gzip.GzipFile(filename='', mode='wb', fileobj=target, mtime=0, compresslevel=6) as zipped:
            shutil.copyfileobj(source, zipped)
    with gzip.open(compressed, 'rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == sha(ROOT / 'final-prefix.stdout')
    log = split(compressed, 'final-prefix.stdout.gz')
    log['uncompressed_bytes'] = (ROOT / 'final-prefix.stdout').stat().st_size
    log['uncompressed_sha256'] = sha(ROOT / 'final-prefix.stdout')
    write('check-output.json', log)
    accepted = [row for row in inventory['rows'] if row['case'] in ('case-00000006', 'case-00000007')]
    result = {'schema': 'ariadna-e46-interruption-result-v1', 'record_kind': 'verified-interrupted-prefix',
              'qualified_head': '9e74fa07831fad3b283495308df186c7b9173f86',
              'qualification_sha256': 'af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d',
              'original_run': str(SCIENCE / 'run'), 'execution_complete': False,
              'stop': json.loads((ROOT / 'host-forensics/findings.json').read_text()),
              'prefix_valid': True, 'committed_events_verified': 6,
              'completed_observations_verified': 37, 'completed_T2': 33, 'completed_T3': 4,
              'accepted_steps': 4, 'rejected_T2_attempts': 1, 'committed_refreshes': 1,
              'last_accepted': accepted, 'summary': reduced['summary'],
              'incomplete_tail': {'case': 'case-00000037', 'sealed_forward_indices': 2957,
                                  'observation_complete': False, 'reverse_complete': False,
                                  'new_native_call_total': None},
              'attempted_arcs_completed_rows': inventory['attempted_arcs_completed_rows'],
              'reused_native_arcs_completed_rows': inventory['reused_native_arcs_completed_rows'],
              'resource_accounting': {'complete_process_wall_s': None, 'complete_process_cpu_s': None,
                                      'complete_process_maximum_rss_bytes': None,
                                      'reason': 'Observer and scientific process were killed before final receipts.'},
              'checks': {'mode': 'maintained saved-only nonclaiming check', 'scientific_imports': 0,
                         'native_calls': 0, 'claims_acquired': 0,
                         'source_tree_equal_after_check': custody['source_tree_equal_after_check'],
                         'production_sources_unchanged': custody['production_sources_unchanged'],
                         'permanent_claims_unchanged': custody['permanent_claims_unchanged']},
              'archive': {'external_lossless_raw_archive': str(ROOT / 'archive'),
                          'raw_archive_in_git': False, 'raw_tree_bytes': custody['verified_bytes'],
                          'raw_tree_files': custody['verified_files'], 'member_manifest_in_git': 'members.jsonl.gz'},
              'original_process_success': False, 'orbit_closure': False, 'physical_validation': False,
              'mission_safety_assessed': False, 'resume_authorized': False, 'scientific_dispatch': False,
              'runtime_suites_rerun': False}
    write('result.json', result)
    print(json.dumps({'stage': str(DEST), 'prefix_check_passed': True, 'selected_archive_bytes': selected['original_bytes'],
                      'check_log_gz_bytes': compressed.stat().st_size, 'source_files_verified': custody['verified_files']}))


if __name__ == '__main__':
    main()
