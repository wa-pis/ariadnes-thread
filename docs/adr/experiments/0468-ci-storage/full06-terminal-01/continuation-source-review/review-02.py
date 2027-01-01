"""Saved small-byte and AST review only; never imports or runs the retainer."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat

WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
PACKET = WORK / 'full06-continuation-retention-preparation-01'
OUT = Path(__file__).absolute().parent
checks: list[str] = []


def check(value: object, label: str) -> None:
    if not value:
        raise AssertionError(label)
    checks.append(label)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    return {'path': str(path), 'sha256': sha(path)}


def regular(path: Path) -> None:
    check(path.is_absolute() and '..' not in path.parts, 'absolute normalized path: ' + str(path))
    check(not any(p.is_symlink() for p in (path, *path.parents)), 'no symlink: ' + str(path))
    check(stat.S_ISREG(path.lstat().st_mode), 'regular file: ' + str(path))


def load(path: Path) -> dict:
    return json.loads(path.read_bytes())


def pinned(value: dict) -> Path:
    path = Path(value['path'])
    regular(path)
    check(desc(path) == value, 'descriptor bytes: ' + str(path))
    return path


def capture(prefix: Path) -> dict:
    raw = load(prefix.with_suffix('.process.json'))
    check(type(raw['raw_wait_status']) is int and raw['raw_wait_status'] == 0
          and type(raw['returncode']) is int and raw['returncode'] == 0,
          'actual preparation raw0: ' + str(prefix))
    for key in ('stdout', 'stderr'):
        check(sha(prefix.with_suffix('.' + key)) == raw[key + '_sha256'],
              'actual preparation stream binding: ' + str(prefix) + '.' + key)
    check(prefix.with_suffix('.stderr').read_bytes() == b'', 'empty preparation stderr: ' + str(prefix))
    return raw


source = PACKET / 'retain.py'
plan_path = PACKET / 'copy-plan.json'
check(sha(source) == 'ae0a445ceae8f4774aec301076f45b6993ead8ae9603911a1d1f1fcb82f314c4', 'exact source')
check(sha(plan_path) == '9592a8ac61b384c292881cd0f42912bdc6c60f2140becf485383c71fcd5d7baf', 'exact plan')
check(sha(PACKET / 'delivery.json') == 'e0a5eaad6ff67cfa5d349898d2cf30a1072010d05fe87cc12ec7ac71ffc77afa', 'exact delivery')
check(sha(PACKET / 'members.json') == 'b9be2dee420324b6037798d6c9222402bd1dc253d21edf9ad66a9b6db126685b', 'exact preparation members')
plan = load(plan_path)
delivery = load(PACKET / 'delivery.json')
readiness = load(PACKET / 'readiness.json')
template = load(PACKET / 'config.template.json')
members = load(PACKET / 'members.json')
roots = plan['canonical_roots']
check(roots == ['docs/adr/experiments/0467-ci-repair/full06-continuation-preparation-01',
                'docs/adr/experiments/0468-ci-storage/full06-operational-01'], 'exact two new roots')
for root in roots:
    check(not (REPO / root).exists() and not (REPO / root).is_symlink(), 'new canonical root absent: ' + root)
check(len(plan['members']) == plan['file_count'] == 218, '218 selected files')
check(len({r['source']['path'] for r in plan['members']}) == 218, 'unique selected sources')
check(len({r['target'] for r in plan['members']}) == 218, 'unique selected destinations')
future_targets = [roots[0] + '/retention/' + n for n in ('retain.py', 'copy-plan.json', 'config.actual.json')]
future_targets += [roots[1] + '/extra-power-start/assertion.' + n for n in ('process.json', 'stdout', 'stderr')]
future_targets += [roots[0] + '/retention-map.json']
check(len(set([r['target'] for r in plan['members']] + future_targets)) == 225,
      '225 final destinations distinct including six actual additions and generated map')
check(not {r['source']['path'] for r in plan['members']} &
      {str(WORK / 'full06-extra-system-sleep-assertion-01' / ('assertion.' + n)) for n in ('process.json', 'stdout', 'stderr')},
      'live actor terminal capture excluded from frozen selection')
total = 0
for row in plan['members']:
    path = pinned(row['source'])
    check(path.is_relative_to(WORK), 'external source under WORK: ' + str(path))
    data = path.read_bytes()
    check(len(data) == row['bytes'] < 2_000_000, 'small exact source size: ' + str(path))
    data.decode('utf-8')
    check(path.suffix in {'.md', '.json', '.py', '.stderr', '.stdout', '.diff', '.txt', '.nul', '.8'},
          'explicit text suffix: ' + str(path))
    relative = PurePosixPath(row['target'])
    check(not relative.is_absolute() and '..' not in relative.parts and str(relative) == row['target'],
          'normalized target: ' + row['target'])
    target = REPO / row['target']
    check(any(target.is_relative_to(REPO / root) for root in roots), 'target confined: ' + str(target))
    check(not any(p.is_symlink() for p in (target, *target.parents)) and not target.exists(),
          'exclusive absent target: ' + str(target))
    check(not any(p in {'__pycache__', '.git', '.pytest_cache', 'node_modules'} for p in path.parts),
          'no cache or repository payload: ' + str(path))
    total += len(data)
check(total == plan['total_bytes'] == readiness['selected_bytes'] == delivery['selected_bytes'] == 1752093,
      'selected byte total')
check(max(r['bytes'] for r in plan['members']) == 435711, 'maximum selected file 435711 bytes')
check(len(members['files']) == members['file_count'] == 15, '15 preparation manifest files')
for row in members['files']:
    path = PACKET / row['name']
    regular(path)
    check(sha(path) == row['sha256'] and path.stat().st_size == row['bytes'], 'preparation member: ' + row['name'])
check(sum(r['bytes'] for r in members['files']) == members['total_bytes'] == 129527, 'preparation byte total')
for key in ('source', 'copy_plan', 'template', 'readiness', 'validation', 'members'):
    pinned(delivery[key])
prior_map = pinned(plan['existing_canonical_packet'])
check(prior_map == REPO / 'docs/adr/experiments/0468-ci-storage/full06-preparation-01/retention-map.json',
      'prior canonical packet reference only')
check(not {r['target'] for r in plan['members']} & {r['retained'] for r in load(prior_map)['members']},
      'no prior canonical destination reused')
for key in ('future_base_qualification', 'future_base_retainer_capture', 'future_extra_actor_exit', 'future_full_success'):
    check(plan[key] is None, 'future plan value null: ' + key)
check(template['root_freeze_released_after_successful_base_retainer'] is False, 'template refuses initial freeze gate')
for key in ('full_result', 'owner_completion', 'native_terminal', 'base_qualification', 'base_members', 'base_retainer_config'):
    check(template[key]['sha256'] is None, 'future descriptor null: ' + key)
for key in ('base_retainer_capture', 'extra_actor_capture'):
    check(all(v['sha256'] is None for v in template[key].values()), 'future raw capture null: ' + key)
check(template['additional_publication_documents'] == [], 'additional docs not invented')
for key in ('actual_baseQ', 'actual_base_retainer_success', 'actual_extra_actor_exit', 'actual_full_success'):
    check(delivery[key] is None, 'future delivery value null: ' + key)
check(delivery['canonical_retention_executed'] is False and delivery['scientific_or_publication_authority'] is False,
      'no retention or authority represented')

text = source.read_text()
tree = ast.parse(text)
functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
imports = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
check(all((isinstance(n, ast.Import) and all(a.name in {'argparse', 'hashlib', 'json', 'stat'} for a in n.names))
          or (isinstance(n, ast.ImportFrom) and n.module in {'__future__', 'pathlib'}) for n in imports),
      'stdlib imports only')
check(not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {'eval', 'exec', '__import__'}
              for n in ast.walk(tree)), 'no dynamic imports or executable payloads')
main = functions['main']
gate_line = next(n.lineno for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'gates')
writes = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
          and (n.func.attr == 'mkdir' or (n.func.attr == 'open' and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == 'xb'))]
check(all(n.lineno > gate_line for n in writes), 'all mkdir/exclusive writes after gates')
first_write = min(n.lineno for n in writes)
for fragment in ('duplicate destinations refused', 'exclusive selected small-file copy required',
                 'both new canonical roots must be absent', 'fresh direct external report directory required',
                 'original 777-path NUL changed', 'only explicit actual nine publication documents may be appended'):
    check(text.index(fragment) < text.index('    out.mkdir()'), 'pre-mkdir validation: ' + fragment)
gates = ast.get_source_segment(text, functions['gates'])
for fragment in ('root_freeze_released_after_successful_base_retainer', 'actual successful frozen Full06 required',
                 'actual owner cleanup required', 'native terminal differs', 'original full before/after closure differs',
                 'actual qualification-only source184 base required', 'bound final Full06 base-retainer config required',
                 'actual base-retainer argv/raw differs', 'actual saved-only retainer success required',
                 'actual self-ending extra actor terminal required', 'original extra actor receipt/streams required',
                 'actual base members required'):
    check(fragment in gates, 'actual operand gate: ' + fragment)
check('open("xb")' in text and 'target.open("wb")' not in text, 'exclusive file copies only')
check('descriptor(source) == row["source"]' in text and 'pin(row["source"])' in text,
      'source and destination hashes rechecked after copy')
check('Path(config["extra_actor_capture"][key]["path"]) == EXTRA / ("assertion." + suffix)' in gates,
      'extra actor uses original fixed terminal streams')
check('extra["argv"] == start["argv"] == ["/usr/bin/caffeinate", "-s", "-w", "46628"]' in gates
      and 'extra["pid"] == 53260' in gates, 'exact existing actor PID and argv')
check('start["watched_identity"] == completion["known"]["observer"]' in gates, 'actor watched identity tied to completed owner')
check('large_base_payloads_rehashed' in text and 'False' in text, 'large payload replay limit declared')
check(not any(isinstance(n, ast.Attribute) and n.attr in {'unlink', 'rmdir', 'rename', 'replace'} for n in ast.walk(tree)),
      'no deletion or replacement calls')

# Execute only extracted pure checks, never the module, main, filesystem or actual gates.
pure_tree = ast.Module(body=[functions['need'], functions['relative']], type_ignores=[])
pure = {'PurePosixPath': PurePosixPath}
exec(compile(pure_tree, '<isolated-pure-path-checks>', 'exec'), pure)
for value in ('docs/adr/one.json', 'CURRENT_STATE.md', 'a/b'):
    check(pure['relative'](value) == value, 'manufactured positive exact path: ' + value)
for value in ('', '.', '..', '/abs', 'a/../b', 'a//b', './a', 'a/'):
    try:
        pure['relative'](value)
    except ValueError:
        checks.append('manufactured invalid path refused: ' + repr(value))
    else:
        raise AssertionError('unsafe path accepted: ' + repr(value))
gate_env = {'need': pure['need']}
exec(compile(ast.Module(body=[functions['gates']], type_ignores=[]), '<isolated-first-gate>', 'exec'), gate_env)
for flag in (False, None, 0, 1, 'true'):
    try:
        gate_env['gates']({'schema': template['schema'], 'root_freeze_released_after_successful_base_retainer': flag})
    except ValueError:
        checks.append('manufactured unreleased freeze refused before pin/write: ' + repr(flag))
    else:
        raise AssertionError('unreleased freeze accepted')
for raw_status, returncode in ((15, 0), (0, 1), (False, 0), (0, False), (None, 0), (0, None)):
    raw_env = {'need': pure['need'], 'pin': lambda v: v,
               'read': lambda p, a=raw_status, b=returncode: {'raw_wait_status': a, 'returncode': b}}
    exec(compile(ast.Module(body=[functions['capture']], type_ignores=[]), '<isolated-raw-refusal>', 'exec'), raw_env)
    try:
        raw_env['capture']({'process': 'in-memory', 'stdout': 'in-memory', 'stderr': 'in-memory'})
    except ValueError:
        checks.append('manufactured non-natural raw refused before stream access: ' + repr((raw_status, returncode)))
    else:
        raise AssertionError('non-natural raw accepted')

pathspec = WORK / 'full06-first-postterminal-handoff-01/local-x-pathspec.nul'
check(sha(pathspec) == '3893fbe8b9fb4954ca121ce1455ca56b0f99d111ac3593ef5a2f499e6826b8a2', 'original 777 NUL bytes preserved')
raw_paths = pathspec.read_bytes().split(b'\0')
check(raw_paths[-1] == b'' and len(raw_paths[:-1]) == len(set(raw_paths[:-1])) == 777, '777 exact distinct final-NUL entries')
original_paths = [v.decode() for v in raw_paths[:-1]]
check('docs/adr/experiments/0467-qualification' in original_paths
      and 'docs/adr/experiments/0467-base-qualification.json' in original_paths, 'original two future base targets present')
check(not any(any(c in value for c in '*?[') for value in original_paths), 'no wildcard original entries')
check('if name == BASE_DATA:' in text and 'for child, value in base_members["files"].items():' in text
      and 'paths.add(BASE_DATA + "/" + child)' in text and 'paths.add(BASE_DATA + "/members.json")' in text,
      'base directory replaced with exact manifest files and members file')
check('stat.S_ISREG(path.lstat().st_mode)' in text and 'path.stat().st_size == value["bytes"]' in text,
      'expanded base files regular and size checked before writes')
check('for value in config["additional_publication_documents"]:' in text
      and 'name in DOCS' in text and 'paths.add(name)' in text, 'new publication docs individually pinned and allowlisted')
check('paths.add(row["target"])' in text and 'paths.add(str(mapping.relative_to(REPO)))' in text,
      'every new retained file and generated map appended explicitly')
check('for name in sorted(paths)' in text and 'name.encode() + b"\\0"' in text,
      'new stage list uses explicit distinct sorted final-NUL filenames')

base_retainer = WORK / 'numerical-ci-qualification-20261231-06/retain-e47.py'
check(sha(base_retainer) == 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0', 'unchanged actual base-retainer source')
base_text = base_retainer.read_text()
check("read(full / 'native-owner-terminal.json')['termination_reason'] == 1" in base_text,
      'inherited real base-retainer enforces natural native terminal reason')
check("'schema': 'ariadna-e47-qualification-retention-members-v1', 'files': members" in base_text
      and "{'bytes': p.stat().st_size, 'sha256': sha(p)}" in base_text,
      'actual base-retainer manifest shape matches expansion')
static_raw = capture(PACKET / 'static-checks-01')
ruff_raw = capture(PACKET / 'ruff-01')
check(static_raw['argv'] == ['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12', '-IB', str(PACKET / 'static-checks.py')],
      'author checks actual argv')
static_result = load(PACKET / 'static-checks-result.json')
check(static_result['checks'] == 1337 and static_result['static_checks_passed'] is True
      and static_result['retainer_source_imported_or_main_executed'] is False,
      'author 1337 source-only checks authenticated')
check(sha(source) == delivery['source']['sha256'] and sha(plan_path) == delivery['copy_plan']['sha256'],
      'held source and plan stable after review')
for root in roots:
    check(not (REPO / root).exists(), 'canonical new root remains absent: ' + root)
report = {
    'schema': 'ariadna-full06-continuation-retention-independent-source-review-v1',
    'source_review_passed': True,
    'verdict': 'CONDITIONAL_SOURCE_PASS_NO_RETENTION_OR_AUTHORITY',
    'source': desc(source), 'copy_plan': desc(plan_path), 'packet_delivery': desc(PACKET / 'delivery.json'),
    'review_source': desc(Path(__file__).absolute()),
    'checks': len(checks), 'selected_files': 218, 'selected_bytes': total,
    'maximum_selected_file_bytes': 435711, 'source_files_unique': True, 'destination_files_unique': True,
    'canonical_destination_roots_absent': roots,
    'gates_before_first_mkdir_or_write': True,
    'original_stage_pathspec': desc(pathspec), 'original_stage_paths': 777,
    'base_members_expansion': 'Pinned real successful-retainer members manifest supplies exact file paths; regular-file/size checks replace the one directory path before writing an explicit NUL list. No large payload rehash in this helper.',
    'inherited_native_terminal_guard': {'source': desc(base_retainer), 'termination_reason': 1,
        'note': 'The new helper checks terminal status/PIDs directly; reason=1 is enforced by the pinned base retainer whose actual raw0 capture is mandatory.'},
    'actual_full06_success': None, 'actual_base_retainer_success': None,
    'actual_base_qualification': None, 'actual_extra_actor_natural_exit': None,
    'canonical_retention_executed': False, 'retention_main_executed': False,
    'project_native_science_calls': 0, 'canonical_writes': 0, 'claims_written': 0,
    'findings': [],
    'preserved_reviewer_attempt': {'source': desc(OUT / 'review.py'), 'raw': desc(OUT / 'actual-review-01.process.json'), 'reason': 'Old canonical retention map uses retained, not target; only the independent reviewer assumption was corrected.'},
    'limitations': [
        'This review authenticates only saved small selected files and source logic. Full06/base-Q/base-retainer/extra-actor terminal gates remain actual future inputs.',
        'No retention helper import, main, actual gates or copy was executed. Only isolated pure path and first freeze-refusal predicates used manufactured in-memory inputs.',
        'The copy operation is exclusive but not atomic; a later I/O failure preserves partial new copies and a failure report. Existing destination roots refuse retry.',
        'Root must supply genuine pinned completed receipts and explicitly confirm release after the base retainer last frozen check; a caller-provided root flag is an authorization assertion, not an OS observation.',
        'Original absolute dependency descriptors remain verbatim and may refer outside the retained tree. No publication, CI, preflight or scientific execution authority follows.'
    ],
    'grounded_source_lines': {'actual_gates': 96, 'all_plan_validation_before_write': 183,
        'exact_base_expansion': 215, 'individual_publication_docs': 225, 'first_mkdir': 230,
        'exclusive_copy_and_recheck': 234, 'explicit_stage_NUL': 253},
    'author_raws': {'static': desc(PACKET / 'static-checks-01.process.json'), 'ruff': desc(PACKET / 'ruff-01.process.json')},
}
(OUT / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
(OUT / 'checks.json').write_text(json.dumps(checks, indent=2) + '\n')
print(json.dumps({'report': desc(OUT / 'report.json'), 'source_review_passed': True,
                  'checks': len(checks), 'canonical_writes': 0}, sort_keys=True))
