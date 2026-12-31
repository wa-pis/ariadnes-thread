"""Independent stdlib byte/path review of the CURRENT pre-retention document map."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import time

REPO = Path('/Users/agrudin/dev/my/ariadna')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = Path(__file__).parent
MAP = WORK / 'published-derived-q-document-map-01/document-changes.json'
BEFORE = WORK / 'numerical-ci-qualification-20261230-04/before.json'
PRODUCER = WORK / 'derived-selection-q-producer-01/produce-derived-selection.py'
Q = REPO / 'docs/adr/experiments/0465-qualification.json'
HEAD = '6f523137e440defc64d8fa38eab77f4c5bedfa34'
DESIGN = 'docs/adr/experiments/0452-ignition-rebaseline-design.json'
ROOT_PUBLICATION = {
    'CURRENT_STATE.md', 'openspec/ROADMAP.md',
    'openspec/changes/refine-physical-trajectory/design.md',
    'openspec/changes/refine-physical-trajectory/proposal.md',
    'openspec/changes/refine-physical-trajectory/tasks.md',
}
EXPECTED_PUBLICATION = ROOT_PUBLICATION | {
    'docs/adr/0465-select-e47-pareto-gains-with-conic-certificates.md'}
CODE_SUFFIXES = {'.py', '.pyi', '.sh', '.bash', '.zsh', '.m', '.c', '.h', '.cpp',
                 '.yml', '.yaml', '.toml', '.ini', '.cfg', '.lock'}
CHECKS = 0


def require(value, message):
    global CHECKS
    if not value:
        raise ValueError(message)
    CHECKS += 1


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def safe_file(path):
    require(path.is_absolute() and '..' not in path.parts
            and not any(p.is_symlink() for p in (path, *path.parents)), 'unsafe input: ' + str(path))
    require(stat.S_ISREG(path.stat().st_mode), 'nonregular input: ' + str(path))
    return path


def fingerprint(path):
    safe_file(path)
    with path.open('rb') as stream:
        first = os.fstat(stream.fileno())
        result = hashlib.file_digest(stream, 'sha256').hexdigest()
        last = os.fstat(stream.fileno())
    require((first.st_dev, first.st_ino, first.st_size, first.st_mtime_ns)
            == (last.st_dev, last.st_ino, last.st_size, last.st_mtime_ns),
            'file changed while hashing: ' + str(path))
    return {'bytes': first.st_size, 'sha256': result}


def descriptor(path):
    return {'path': str(path), 'sha256': fingerprint(path)['sha256']}


def read(path):
    return json.loads(safe_file(path).read_bytes())


def git(*args):
    result = subprocess.run(['/usr/bin/git', '-C', str(REPO), *args],
                            stdin=subprocess.DEVNULL, capture_output=True, check=False,
                            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
    require(result.returncode == 0 and not result.stderr, 'read-only Git query failed')
    return result.stdout


def state():
    result = {name: git(*args) for name, args in {
        'head': ('rev-parse', 'HEAD'), 'origin_dev': ('rev-parse', 'origin/dev'),
        'branch': ('branch', '--show-current'),
        'status': ('status', '--porcelain=v1', '--untracked-files=all'),
        'names': ('ls-files', '-z', '--cached', '--others', '--exclude-standard'),
        'index': ('ls-files', '--stage', '-z'),
    }.items()}
    require(result['head'] == result['origin_dev'] == (HEAD + '\n').encode()
            and result['branch'] == b'dev\n' and result['status'] == b'',
            'current pre-retention checkout is not clean pushed6f/dev')
    return result


def relative(name):
    value = PurePosixPath(name)
    require(type(name) is str and not value.is_absolute() and '..' not in value.parts
            and value.as_posix() == name, 'unsafe relative profile name')
    return value


def active(name):
    path = relative(name)
    return name not in ROOT_PUBLICATION and (not name.startswith('docs/') or path.suffix in CODE_SUFFIXES)


def publication(name):
    parts = relative(name).parts
    return name in ROOT_PUBLICATION or (name.startswith('docs/adr/') and (
        (len(parts) == 3 and parts[-1].endswith('.md'))
        or name == 'docs/adr/experiments/README.md'
        or (len(parts) == 5 and parts[2] == 'experiments'
            and parts[-1] in ('README.md', 'STATUS.md', 'status.md'))))


def modes(raw):
    result = {}
    for row in raw.split(b'\0'):
        if row:
            data, name = row.split(b'\t', 1)
            mode, _, stage = data.split(b' ')
            require(stage == b'0', 'unmerged index entry')
            result[os.fsdecode(name)] = mode.decode('ascii')
    return result


require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize,
        'requires isolated/no-bytecode normal Python')
started = time.monotonic()
input_descriptors = {'document_map': descriptor(MAP), 'source_full_before': descriptor(BEFORE),
                     'reviewed_producer': descriptor(PRODUCER), 'current_qualification': descriptor(Q)}
require(input_descriptors['document_map']['sha256'] == '45145e4c69de1dca618b9aa653ebeddd9d44470bf57ea9f5ce4018db501038ca', 'exact author document map45145')
require(input_descriptors['source_full_before']['sha256'] == '7f9354e0a3e54ba4b62f96aa89f7f9797eea07c8c81478098047a05e71ae3c54', 'actual genuine Full04 before7f935')
require(input_descriptors['reviewed_producer']['sha256'] == 'e891ada650b9c5629619344fc4e378da5009c11e9bbe7871de1b3f1876087f47', 'exact producer05 source contract')
require(input_descriptors['current_qualification']['sha256'] == '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40', 'actual original Q8f545')
declarations, full, q = read(MAP), read(BEFORE), read(Q)
before = full['files']
git_before = state()
names = {os.fsdecode(name) for name in git_before['names'].split(b'\0') if name}
current = {name: fingerprint(REPO / str(relative(name))) for name in sorted(names)}
changed = {name for name in set(before) | set(current) if before.get(name) != current.get(name)}
require(set(declarations) == changed, 'actual complete file-set/byte diff equals declared map exactly')
required = {name for name, item in declarations.items()
            if name in ROOT_PUBLICATION or (isinstance(item, dict)
                and item.get('previous') is not None and publication(name))}
require(required == EXPECTED_PUBLICATION, 'exact six current publication markdown paths; no wildcard')
immutable = set(q['retained_inputs_sha256']) | {DESIGN}
copies = []
for name in sorted(changed):
    item = declarations[name]
    require(name not in immutable, 'qualified design/retained operand unchanged: ' + name)
    require((name.startswith('docs/') or name in ROOT_PUBLICATION) and type(item) is dict
            and {'reason', 'previous', 'current', 'role'} <= set(item)
            and set(item) <= {'reason', 'previous', 'current', 'role', 'source'}
            and type(item['reason']) is str and bool(item['reason'].strip())
            and item['previous'] == before.get(name) and item['current'] == current.get(name)
            and item['previous'] != item['current'], 'exact bound non-noop declaration: ' + name)
    if name in before:
        require(name in current and name in required and publication(name),
                'no preexisting data/evidence/deletion or unreviewed markdown change: ' + name)
    if active(name):
        require(name not in before and item['role'] == 'inert-evidence-copy'
                and set(item['source']) == {'path', 'sha256'}, 'new exact inert source-copy declaration: ' + name)
        source = Path(item['source']['path'])
        observed_source = fingerprint(source)
        require(observed_source['sha256'] == item['source']['sha256']
                and current[name] == observed_source, 'inert copy actual bytes equal original pinned source: ' + name)
        copies.append({'path': name, 'source': item['source'], 'fingerprint': observed_source})
    else:
        require(item['role'] == 'document-or-evidence' and 'source' not in item,
                'exact passive document/evidence role: ' + name)
protected_existing = set(before) - required
require(all(current.get(name) == before[name] for name in protected_existing),
        'every preexisting nonpublication file unchanged, including all retained data')
require(all(current[name] == before[name] for name in before if active(name)),
        'every preexisting active source/test/config input unchanged')
require(all(name in current and current[name]['sha256'] == expected
            for name, expected in q['retained_inputs_sha256'].items()),
        'all current qualification retained-input byte pins rechecked')
source_map = {name: value['sha256'] for name, value in current.items()
              if name.startswith('src/space_nav/') and name.endswith('.py')}
require(source_map == q['inputs']['sources'] == full['sources'] and len(source_map) == 184
        and digest(source_map) == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de',
        'actual source184/a2db unchanged from genuine full and original Q')
old_modes, now_modes = modes(bytes.fromhex(full['semantic_index_hex'])), modes(git_before['index'])
mode_scope = {name for name in protected_existing if active(name) and name in old_modes}
require(all(name in now_modes and old_modes[name] == now_modes[name] for name in mode_scope),
        'preexisting active tracked Git modes unchanged where original snapshot records them')
require(not (set(before) - set(current)), 'no original full-profile path deleted')
require(len(changed) == 1771 and len(copies) == 116, 'actual1771 changes/116 byte-identical inert source copies')
require(state() == git_before, 'clean HEAD/branch/origin/status/file-list/index unchanged throughout review')
require({key: descriptor(Path(value['path'])) for key, value in input_descriptors.items()} == input_descriptors,
        'all initial bound input descriptors unchanged throughout review')
with (OUT / 'current-files.json').open('xb') as stream:
    stream.write(encode(current))
with (OUT / 'inert-copies.json').open('xb') as stream:
    stream.write(encode(copies))
report = {
    'schema': 'ariadna-e47-derived-document-changes-review-v1',
    'reviewed': True, 'passed': True,
    'no_preexisting_data_or_retained_evidence_changed': True,
    'source_full_before': input_descriptors['source_full_before'],
    'document_changes_sha256': digest(declarations),
    'publication_markdown_paths': sorted(required),
    'canonical_retention_authorized': False, 'physical_execution_authorized': False,
    'independent_review': True, 'reviewer_authored_document_map': False,
    'reviewed_current_head': HEAD, 'reviewed_before_head': full['head'],
    'scope': 'CURRENT clean published6f pre-retention document/evidence map only',
    'input_descriptors': input_descriptors,
    'current_files': descriptor(OUT / 'current-files.json'),
    'inert_copies': descriptor(OUT / 'inert-copies.json'),
    'counts': {'historical_files': len(before), 'current_files': len(current),
               'changes': len(changed), 'added': len(set(current) - set(before)),
               'deleted': len(set(before) - set(current)),
               'modified_preexisting_publication': len(required),
               'unchanged_preexisting_protected': len(protected_existing),
               'unchanged_preexisting_active': sum(active(n) for n in before),
               'unchanged_preexisting_active_modes_available': len(mode_scope),
               'inert_source_copies': len(copies), 'source_count': len(source_map),
               'retained_inputs_rehashed': len(q['retained_inputs_sha256']),
               'current_profile_bytes_hashed': sum(x['bytes'] for x in current.values()),
               'checks': CHECKS},
    'elapsed_s': time.monotonic() - started,
    'limitations': [
        'This review does not cover future0466 Q/data retention, later publication markdown, later HEAD or CI/preflight. Those later changes require a separate exact closure review.',
        'The qualified source/test/config and every preexisting nonpublication data/evidence file were compared by complete saved file set, exact size and streaming SHA256; new active-suffix files are only byte-identical pinned inert copies under docs.',
        'Profile scope follows the maintained producer cached/other/exclude-standard Git file list. Ignored build/cache/git internals are not included. Original snapshot has no permission metadata for originally untracked files; recorded active tracked modes were separately compared.',
        'Allowed publication markdown changes are not new physical measurements and this report grants neither native/scientific dispatch nor publication/retention authority.',
        'No producer/project API imports, tests, native calls, scientific workloads, claims, network calls or canonical writes occurred.',
    ],
}
path = OUT / 'review.json'
with path.open('xb') as stream:
    stream.write(encode(report))
print(json.dumps({'review': descriptor(path), 'counts': report['counts'],
                  'document_changes_sha256': report['document_changes_sha256'],
                  'elapsed_s': report['elapsed_s']}, sort_keys=True))
