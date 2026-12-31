"""Add completed staging raw receipts and pin the final external packet."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import stat

HERE = Path('/Users/agrudin/ariadna/e47-implementation-20261229/pareto01-result-publication-staging-01')
STAGE = HERE / 'staging' / '0466'


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path: Path, value: object) -> None:
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')


def main() -> None:
    old_path = STAGE / 'retained-members.json'
    old = json.loads(old_path.read_bytes())
    raw = json.loads((HERE / 'stage-command-01.process.json').read_bytes())
    if raw['raw_wait_status'] != 0 or raw['returncode'] != 0:
        raise ValueError('staging command did not return raw0')
    if (HERE / 'stage-command-01.stderr').stat().st_size != 0:
        raise ValueError('nonempty staging stderr')
    original_rows = {r['destination']: r for r in old['members']}
    added = []
    for source_name, name in (
        ('stage-command-01.process.json', 'stage-command-01.process.json'),
        ('stage-command-01.stdout', 'stage-command-01.stdout'),
        ('stage-command-01.stderr', 'stage-command-01.stderr'),
        ('result.json', 'staging-execution-result.json'),
        ('close-packet.py', 'close-packet.py'),
    ):
        source = HERE / source_name
        destination = STAGE / 'retention-support' / name
        before = sha(source)
        with source.open('rb') as incoming, destination.open('xb') as outgoing:
            while data := incoming.read(1024 * 1024):
                outgoing.write(data)
        if sha(source) != before or sha(destination) != before:
            raise ValueError('receipt copy differs')
        added.append({'source': str(source), 'destination': str(destination.relative_to(STAGE)),
                      'bytes': source.stat().st_size, 'sha256': before,
                      'role': 'actual-staging-raw-receipt-or-closure-source'})
    note = '''# E47 Pareto pair: retained result evidence

This packet preserves the completed pareto-01 result. It is an archival copy,
not a self-contained executable qualification or authority to resume a run.
Original absolute descriptors and spellings remain unchanged.

- [Complete run archive](archive-01/custody.json):52,807 files/1,562,649,526 bytes;
  seven ordered parts, each at most64MiB, fully decoded/extracted/rehashed.
- [Selected native view](selected-native/result.json): original-byte run core,
  ordered events, solver records and both case/observation/resource triples.
- [Outer owner](owner/owner-completion.json): all64 original raw owner files.
- [Genuine cold receipt](parent-check-01/receipt.json): exact before/after,
  inner process/streams and Q; full184 old-source bytes are retained in the
  [source archive](support-archives/parent-check-old-source-184/custody.json).
- [Independent countersign](reviews/independent-cold/countersign.json):691,564
  checks; the complete133,970,421-byte seven-file output, including the full
  verification log and checked source operands, is losslessly retained in the
  [review archive](support-archives/independent-cold-full-output/custody.json).
- [CI758 and execution](publication-and-preflight/ci758-root-admission/binding.json),
  actual preflight/materialization/freeze/launch/owner-audit/cold raw receipts,
  comparison arithmetic and its failed first attempt are preserved separately.

Both support archives were fully decoded into external disk extractions and
every extracted/original member hash was checked. They avoid184 inert raw
source copies and a raw101,678,016-byte verification log in Git. Those external
extractions remain outside this publication packet.

Expected service-absence probe return113 records remain raw; independent
arithmetic attempt01 returned1 and is preserved alongside successful02.
No failed record is promoted. Parent/countersign success establishes its stated
saved custody, not final physical accuracy, physical rank or unreset closure.

[External dependencies](external-dependencies.json) records remaining original
operands and selective telemetry exclusions. No successor seed, maintained plan,
builder or newQ placeholder is created here. Root adds only actual successful
next-stage artifacts. No source/canonical mutation, new scientific check,
native execution, physics, runtime suite, network or claim was performed.
'''
    with (STAGE / 'README.md').open('x') as stream:
        stream.write(note)
    sources = {r['destination']: r for r in added}
    files = []
    for path in sorted(STAGE.rglob('*')):
        if not path.is_file():
            continue
        if path.is_symlink() or not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError('unexpected staged special file')
        name = path.relative_to(STAGE).as_posix()
        row = {'destination': name, 'bytes': path.stat().st_size, 'sha256': sha(path)}
        if name in original_rows:
            prior = original_rows[name]
            if row['bytes'] != prior['bytes'] or row['sha256'] != prior['sha256']:
                raise ValueError('completed staged member changed')
            row.update(prior)
        elif name in sources:
            row.update(sources[name])
        else:
            row['role'] = 'original-staging-manifest-or-generated-publication-note'
        if row['bytes'] >= 100 * 1024 * 1024:
            raise ValueError('publication member reaches100MiB')
        files.append(row)
    final = {'schema': 'ariadna-e47-pareto01-final-publication-members-v1',
             'staging_only': True, 'intended_repo_destination': 'docs/adr/experiments/0466',
             'canonical_writes': 0, 'original_staging_manifest_sha256': sha(old_path),
             'actual_staging_command_raw_wait_status': 0, 'actual_staging_command_returncode': 0,
             'all_current_staged_members_hash_verified': True,
             'files_excluding_this_manifest': len(files),
             'bytes_excluding_this_manifest': sum(r['bytes'] for r in files),
             'max_file_bytes': max(r['bytes'] for r in files), 'members': files,
             'source_copy_map': 'retained-members.json',
             'archive_member_source_maps': [x['destination'] + '/custody.json' for x in old['support_archives']],
             'new_seed_plan_builder_Q_placeholders_absent': True,
             'scientific_authority_or_new_qualification_issued': False}
    target = STAGE / 'publication-members.json'
    write(target, final)
    result = {'schema': 'ariadna-e47-pareto01-final-publication-staging-v1',
              'staging': str(STAGE), 'publication_manifest_sha256': sha(target),
              'files_including_manifest': len(files) + 1,
              'bytes_including_manifest': final['bytes_excluding_this_manifest'] + target.stat().st_size,
              'max_file_bytes': final['max_file_bytes'],
              'canonical_writes': 0, 'new_qualification_or_physical_authority': False,
              'actual_stage_command': raw}
    write(HERE / 'final-result.json', result)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
