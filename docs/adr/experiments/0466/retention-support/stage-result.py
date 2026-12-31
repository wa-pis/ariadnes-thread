"""Build only a fresh external original-byte publication staging packet."""

from __future__ import annotations

import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import tarfile
import time
from typing import Any

HERE = Path('/Users/agrudin/ariadna/e47-implementation-20261229/pareto01-result-publication-staging-01')
STAGE = HERE / 'staging' / '0466'
SELECTION_SHA = '25f2d3eb4aad17b6f69ccf96b977e2831890f6665e41e2f94636ce01874da57e'
ARCHIVER = HERE.parent / 'pareto01-result-retention-preparation-01/archive-run.py'
ARCHIVER_SHA = 'b302d4bfb4da78ee58586497845ead2350430975bf071a2eb9d8fa083be800fa'
CHUNK = 1024 * 1024
LIMIT = 100 * 1024 * 1024


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def encode(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def write(path: Path, value: object) -> None:
    with path.open('xb') as stream:
        stream.write(encode(value))
        stream.flush()
        os.fsync(stream.fileno())


def safe(name: str) -> Path:
    value = PurePosixPath(name)
    if not name or value.is_absolute() or value.as_posix() != name:
        raise ValueError(f'noncanonical name: {name!r}')
    if '..' in value.parts or any(ord(x) < 32 or ord(x) == 127 for x in name):
        raise ValueError(f'unsafe name: {name!r}')
    return Path(name)


def plain(path: Path) -> None:
    if not path.is_absolute() or any(x.is_symlink() for x in (path, *path.parents)):
        raise ValueError(f'noncanonical/symlink source: {path}')
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f'nonregular source: {path}')


def signature(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mode, info.st_uid,
            info.st_gid, info.st_mtime_ns, info.st_ctime_ns)


def copy(row: dict[str, Any]) -> dict[str, Any]:
    source = Path(row['source'])
    destination = STAGE / safe(row['destination'])
    plain(source)
    if not 0 <= row['bytes'] < LIMIT:
        raise ValueError('publication size limit')
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    count = 0
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as incoming, destination.open('xb') as outgoing:
        before = signature(os.fstat(incoming.fileno()))
        while data := incoming.read(CHUNK):
            outgoing.write(data)
            digest.update(data)
            count += len(data)
        outgoing.flush()
        os.fsync(outgoing.fileno())
        if signature(os.fstat(incoming.fileno())) != before:
            raise ValueError(f'source changed during copy: {source}')
    if count != row['bytes'] or digest.hexdigest() != row['sha256'] or sha(destination) != row['sha256']:
        raise ValueError(f'copy bytes/hash mismatch: {source}')
    if signature(source.lstat()) != before:
        raise ValueError(f'source changed after copy: {source}')
    return dict(row)


def archive_group(group: dict[str, Any], helper: Any) -> dict[str, Any]:
    original = Path(group['original_root'])
    destination = STAGE / safe(group['destination'])
    destination.mkdir(parents=True, exist_ok=False)
    extracted = HERE / 'verification' / group['label']
    extracted.mkdir(parents=True, exist_ok=False)
    rows = group['members']
    names = {r['member'] for r in rows}
    actual = helper.inventory(original)
    if {n for n, r in actual.items() if r['type'] == 'file'} != names:
        raise ValueError('archive-group exact file set differs')
    helper.OUT = destination
    parts = helper.Parts()
    identities: dict[str, tuple[int, ...]] = {}
    with gzip.GzipFile(filename='', mode='wb', fileobj=parts, mtime=0, compresslevel=6) as compressed:
        with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
            for row in rows:
                name = row['member']
                path = Path(row['source'])
                if path != original / safe(name):
                    raise ValueError('archive original/member mismatch')
                plain(path)
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                with os.fdopen(fd, 'rb') as stream:
                    info_stat = os.fstat(stream.fileno())
                    identities[name] = signature(info_stat)
                    info = tarfile.TarInfo(name)
                    info.size = row['bytes']
                    info.mode = row['mode']
                    info.uid = info_stat.st_uid
                    info.gid = info_stat.st_gid
                    seconds, nanos = divmod(row['mtime_ns'], 1_000_000_000)
                    info.mtime = seconds
                    info.pax_headers = {'mtime': f'{seconds}.{nanos:09d}'}
                    reader = helper.HashReader(stream)
                    archive.addfile(info, reader)
                    if reader.count != row['bytes'] or reader.digest.hexdigest() != row['sha256']:
                        raise ValueError('archive source hash mismatch')
                    if signature(os.fstat(stream.fileno())) != identities[name]:
                        raise ValueError('archive source changed')
    parts.seal()
    joined = helper.Joined(parts.records)
    verified = verified_bytes = 0
    with io.BufferedReader(joined, buffer_size=CHUNK) as raw:
        with gzip.GzipFile(fileobj=raw, mode='rb') as decoded:
            with tarfile.open(fileobj=decoded, mode='r|') as archive:
                for member, row in zip(archive, rows, strict=True):
                    name = row['member']
                    if member.name != name or not member.isfile() or member.size != row['bytes']:
                        raise ValueError('archive member identity mismatch')
                    seconds, nanos = divmod(row['mtime_ns'], 1_000_000_000)
                    if member.mode != row['mode'] or member.pax_headers.get('mtime') != f'{seconds}.{nanos:09d}':
                        raise ValueError('archive member metadata mismatch')
                    path = extracted / safe(name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    stream = archive.extractfile(member)
                    if stream is None:
                        raise ValueError('missing decompressed archive member')
                    digest = hashlib.sha256()
                    count = 0
                    with stream, path.open('xb') as outgoing:
                        while data := stream.read(CHUNK):
                            outgoing.write(data)
                            digest.update(data)
                            count += len(data)
                    os.chmod(path, row['mode'])
                    os.utime(path, ns=(row['mtime_ns'], row['mtime_ns']))
                    if count != row['bytes'] or digest.hexdigest() != row['sha256'] or sha(path) != row['sha256']:
                        raise ValueError('extracted member bytes/hash mismatch')
                    verified += 1
                    verified_bytes += count
            while decoded.read(CHUNK):
                pass
        while raw.read(CHUNK):
            pass
    if joined.checked != parts.records or joined.total != parts.total or joined.digest.hexdigest() != parts.digest.hexdigest():
        raise ValueError('compressed part stream differs')
    if verified != len(rows) or verified_bytes != group['uncompressed_bytes']:
        raise ValueError('archive coverage differs')
    if helper.inventory(original) != actual:
        raise ValueError('archive source namespace/metadata changed')
    for row in rows:
        p = Path(row['source'])
        if signature(p.lstat()) != identities[row['member']] or sha(p) != row['sha256']:
            raise ValueError('archive source changed after extraction')
    result = {
        'schema': 'ariadna-e47-pareto01-support-lossless-archive-v1',
        'original_root': str(original), 'destination': group['destination'],
        'members': rows, 'member_count': verified, 'uncompressed_bytes': verified_bytes,
        'parts': parts.records, 'joined_archive_bytes': parts.total,
        'joined_archive_sha256': parts.digest.hexdigest(),
        'full_member_decode_and_disk_extraction_verified': True,
        'source_after_byte_hashes_and_identities_unchanged': True,
        'external_extraction': str(extracted), 'part_limit_bytes': 64 * 1024 * 1024,
        'determinism': 'Sorted relative members; original mode/uid/gid/nanosecond mtime; empty uname/gname; gzip empty filename/mtime0/level6.',
        'authority': 'Original absolute descriptors remain unchanged; archive members are archival copies, not rebased scientific authority.',
    }
    write(destination / 'custody.json', result)
    print(json.dumps({'phase': 'support-archive-verified', 'label': group['label'],
                      'members': verified, 'compressed_bytes': parts.total}), flush=True)
    return result


def main() -> None:
    started = time.monotonic()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise ValueError('require -IB')
    if HERE.resolve() != HERE or STAGE.exists() or HERE.is_symlink():
        raise ValueError('only fresh external staging allowed')
    selection_path = HERE / 'selection.json'
    if sha(selection_path) != SELECTION_SHA or sha(ARCHIVER) != ARCHIVER_SHA:
        raise ValueError('input/helper pin changed')
    selection = json.loads(selection_path.read_bytes())
    rows = selection['rows']
    if len({r['destination'] for r in rows}) != len(rows):
        raise ValueError('duplicate copy destination')
    for row in rows:
        path = Path(row['source'])
        plain(path)
        safe(row['destination'])
        if path.stat().st_size != row['bytes'] or sha(path) != row['sha256']:
            raise ValueError('precopy original pin changed')
    spec = importlib.util.spec_from_file_location('pinned_external_archive_storage', ARCHIVER)
    if spec is None or spec.loader is None:
        raise ValueError('archive helper unavailable')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    STAGE.mkdir(parents=True, exist_ok=False)
    copied = [copy(row) for row in rows]
    archive_results = [archive_group(g, helper) for g in selection['archive_groups']]
    support = [('selection.json', selection_path), ('stage-result.py', Path(__file__))]
    for name, source in support:
        copied.append(copy({'source': str(source), 'destination': 'retention-support/' + name,
                            'bytes': source.stat().st_size, 'sha256': sha(source),
                            'role': 'executed-external-staging-support'}))
    (STAGE / '.gitattributes').write_bytes(b'# Preserve original evidence bytes and raw diagnostic whitespace.\n* -text !eol whitespace=-blank-at-eol,-blank-at-eof\n')
    note = {
        'schema': 'ariadna-e47-pareto01-retained-external-dependencies-v1',
        'intended_repo_destination': selection['target_relative_to_repo'],
        'staging_only': True, 'not_self_contained_qualification': True,
        'external_dependencies': selection['external_dependencies'],
        'selective_exclusions': selection['excluded_selectively'],
        'new_seed_plan_builder_or_Q_created': False,
        'original_descriptor_spelling_rewritten': False,
        'archive_groups': [{'destination': x['destination'], 'original_root': x['original_root']} for x in archive_results],
    }
    write(STAGE / 'external-dependencies.json', note)
    for row in rows:
        if sha(Path(row['source'])) != row['sha256']:
            raise ValueError('poststaging original pin changed')
    source_map = {r['destination']: r for r in copied}
    files = []
    for path in sorted(STAGE.rglob('*')):
        if not path.is_file():
            continue
        plain(path)
        relative = path.relative_to(STAGE).as_posix()
        safe(relative)
        size = path.stat().st_size
        if size >= LIMIT:
            raise ValueError('staged file exceeds100MiB')
        row = {'destination': relative, 'bytes': size, 'sha256': sha(path)}
        if relative in source_map:
            row.update(source_map[relative])
        else:
            row['role'] = 'generated-lossless-archive-or-publication-manifest-policy'
        files.append(row)
    manifest = {
        'schema': 'ariadna-e47-pareto01-result-staged-members-v1',
        'intended_repo_destination': selection['target_relative_to_repo'],
        'staging': str(STAGE), 'staging_only': True, 'canonical_writes': 0,
        'original_byte_copies': copied, 'support_archives': archive_results,
        'members': files, 'files_excluding_manifest': len(files),
        'bytes_excluding_manifest': sum(r['bytes'] for r in files),
        'max_file_bytes': max(r['bytes'] for r in files),
        'embedded_original_absolute_identities_rewritten': False,
        'all_source_copy_hashes_verified_before_and_after': True,
        'no_new_scientific_check_qualification_dispatch_or_claim': True,
        'elapsed_s': time.monotonic() - started,
    }
    write(STAGE / 'retained-members.json', manifest)
    result = {
        'schema': 'ariadna-e47-pareto01-result-publication-staging-delivery-v1',
        'passed': True, 'canonical_writes': 0, 'staging': str(STAGE),
        'manifest': {'path': str(STAGE / 'retained-members.json'), 'sha256': sha(STAGE / 'retained-members.json')},
        'files_including_manifest': len(files) + 1,
        'bytes_including_manifest': manifest['bytes_excluding_manifest'] + (STAGE / 'retained-members.json').stat().st_size,
        'max_file_bytes': manifest['max_file_bytes'], 'outer_owner_files': selection['outer_owner_files'],
        'new_seed_plan_builder_Q_placeholders_absent': True,
        'script_sha256': sha(Path(__file__)), 'selection_sha256': SELECTION_SHA,
        'elapsed_s': time.monotonic() - started,
    }
    write(HERE / 'result.json', result)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
