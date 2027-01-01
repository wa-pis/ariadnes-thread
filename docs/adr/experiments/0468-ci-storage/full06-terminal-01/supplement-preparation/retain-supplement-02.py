"""Copy explicit small saved evidence after actual Full06/base retention success.

Source preparation only until root independently reviews the exact operands.
No project imports, subprocess, Git, signals, native work or claim writes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
from pathlib import Path, PurePosixPath

HERE = Path(__file__).absolute().parent
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
TARGET = 'docs/adr/experiments/0468-ci-storage/full06-terminal-01'
FULL = WORK / 'numerical-ci-qualification-20261231-06'
ACTUAL_CONFIG = WORK / 'full06-continuation-retention-actual-config-01.json'
ACTUAL_CONFIG_SHA = '38a37779062f342f7c2292c2744efd3da47023920abc8b2217cbf8754d687e60'
BASE_SHA = '3fd4bc47b1758ee54f10754901e14ba878acb44d8a2b42d6b38e9476a9efd6b7'
MEMBERS_SHA = '3d71ad45ede4ac8036894900b93c60d2d52f5dae76c817665374cf2775ed67b7'
MAP_SHA = '6e3b95b04b6ca084a16e22ce9ce2b6e43421d34852d0e8686e977fc739c3edd1'
PATHSPEC_SHA = 'dc033cee2abe3a8f2b0efd09b19c9b9971fc779855ba2592e4b4d3926e73b968'
INTENT_SHA = '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
SOURCE_SHA = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
LIMIT = 2_000_000
LARGER_NAMES = ('git-semantic-index.stdout', 'second-git-semantic-index.stdout',
                'third-git-semantic-index.stdout')
LARGER_EXACT_PATHS = {WORK / 'full06-terminal-independent-review-01' / name for name in LARGER_NAMES}
LARGER_EXACT_PATHS.update(REPO / TARGET / 'terminal-independent-review' / name for name in LARGER_NAMES)


def need(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def safe(path: Path) -> Path:
    need(path.is_absolute() and '..' not in path.parts
         and not any(p.is_symlink() for p in (path, *path.parents)), 'unlinked absolute path required')
    return path


def relative(value: str) -> str:
    need(type(value) is str, 'relative string required')
    p = PurePosixPath(value)
    need(value not in ('', '.') and not p.is_absolute() and '..' not in p.parts
         and str(p) == value and '.git' not in p.parts, 'exact relative file required')
    return value


def allowed_size(path: Path, size: int) -> bool:
    return size < LIMIT or (path in LARGER_EXACT_PATHS and size <= 3_000_000)


def small(path: Path) -> bytes:
    safe(path)
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and allowed_size(path, info.st_size),
         'selected regular file below2MB or one of three exact raw streams at most3MB required')
    return path.read_bytes()


def descriptor(path: Path) -> dict:
    data = small(path)
    return {'path': str(path), 'sha256': hashlib.sha256(data).hexdigest()}


def pin(value: dict) -> Path:
    need(type(value) is dict and set(value) == {'path', 'sha256'}
         and type(value['path']) is str and type(value['sha256']) is str,
         'filled exact descriptor required')
    path = Path(value['path'])
    need(descriptor(path) == value, 'saved bytes changed: ' + str(path))
    return path


def read(path: Path) -> dict:
    result = json.loads(small(path))
    need(type(result) is dict, 'JSON object required')
    return result


def capture(prefix: Path) -> tuple[dict, bytes, bytes]:
    raw = read(prefix.with_suffix('.process.json'))
    stdout, stderr = small(prefix.with_suffix('.stdout')), small(prefix.with_suffix('.stderr'))
    need(type(raw['raw_wait_status']) is int and raw['raw_wait_status'] == 0
         and type(raw['returncode']) is int and raw['returncode'] == 0,
         'actual completed raw0/return0 required')
    for key, data in (('stdout', stdout), ('stderr', stderr)):
        need(hashlib.sha256(data).hexdigest() == raw[key + '_sha256'], 'raw stream pin differs')
    need(stderr == b'', 'empty actual stderr required')
    return raw, stdout, stderr


def gates(config: dict) -> tuple[dict, dict]:
    need(config['schema'] == 'ariadna-full06-terminal-supplement-inputs-v1'
         and config['root_freeze_released_after_actual_base_retainer'] is True,
         'root actual-base freeze release required')
    need(pin(config['source']) == Path(__file__).absolute(), 'exact held source required')
    need(pin(config['plan']) == HERE / 'copy-plan.json', 'exact held plan required')
    old = read(pin({'path': str(ACTUAL_CONFIG), 'sha256': ACTUAL_CONFIG_SHA}))
    need(old['root_freeze_released_after_successful_base_retainer'] is True,
         'prior actual root release differs')
    qpath = pin(old['base_qualification'])
    need(qpath == REPO / 'docs/adr/experiments/0467-base-qualification.json'
         and old['base_qualification']['sha256'] == BASE_SHA, 'actual Full06 base Q required')
    q = read(qpath)
    need(q['qualification_only'] is True and q['retained_executed'] is False
         and q['physical_validation'] is False and q['target_closure'] is False
         and q['portable_passed'] is True and q['live_passed'] is True
         and q['native_controls_passed'] is True and len(q['inputs']['sources']) == 184,
         'qualification-only actual base differs')
    members = read(pin(old['base_members']))
    need(old['base_members']['sha256'] == MEMBERS_SHA, 'actual base member pin differs')
    rcpath = pin(old['base_retainer_config'])
    rc = read(rcpath)
    need(rc['full'] == str(FULL) and rc['ready_for_retention'] is True
         and rc['pending_external_inputs'] == []
         and rc['root_make_exit_and_frozen_verdict_confirmed'] is True,
         'completed final base-retainer config required')
    raw, stdout, _ = capture(WORK / 'postfull-retention-readiness-06/retainer-process')
    need(raw['argv'][-2:] == [str(FULL / 'retain-e47.py'), str(rcpath)],
         'actual base-retainer argv differs')
    retained = json.loads(stdout)
    need(retained['qualification'] == str(qpath) and retained['sha256'] == BASE_SHA
         and retained['same_generation_native_packages'] is True
         and retained['scientific_imports'] == 0 and retained['claims_consumed'] == 0,
         'actual saved-only base-retainer success required')
    result, completion = read(pin(old['full_result'])), read(pin(old['owner_completion']))
    need(result['success'] is True and result['exit_code'] == 0 and result['raw_wait_status'] == 0
         and result['intent_sha256'] == INTENT_SHA and result['source_sha256'] == SOURCE_SHA
         and result['frozen_checkout'] is True and result['cancelled_signals'] == [],
         'actual successful frozen Full06 required')
    need(completion['worker_result'] == result and completion['success'] is True
         and completion['cancelled'] is False and completion['power_assertion_released'] is True
         and set(completion['final_same_identities']) == {'observer', 'worker', 'power'}
         and all(value is False for value in completion['final_same_identities'].values())
         and len(completion['cleanup']) == 2
         and all(item['print_after'] == 113 for item in completion['cleanup']),
         'actual owner cleanup required')
    native = read(pin(old['native_terminal']))
    need(native['termination_reason'] == 1 and native['termination_status'] == 0,
         'natural native terminal required')
    capture(WORK / 'full06-extra-system-sleep-assertion-01/assertion')
    capture(WORK / 'full06-continuation-retention-bind-01')
    _, copied_stdout, _ = capture(WORK / 'full06-continuation-retention-copy-01')
    copied = read(WORK / 'full06-continuation-retention-actual-01/result.json')
    need(json.loads(copied_stdout) == copied and copied['copy_completed'] is True
         and copied['file_count'] == 224 and copied['total_bytes'] == 1868753
         and copied['pathspec_count'] == 1243
         and copied['retention_map']['sha256'] == MAP_SHA
         and copied['local_x_pathspec']['sha256'] == PATHSPEC_SHA,
         'actual completed prior224 retention required')
    mapping = read(pin(copied['retention_map']))
    need(mapping['file_count'] == 224 and len(mapping['members']) == 224,
         'prior224 member map differs')
    return mapping, members


def pathspec(path: Path, expected_sha: str, repo: Path, count: int) -> set[str]:
    need(descriptor(path)['sha256'] == expected_sha, 'prior exact NUL pin differs')
    raw = small(path).split(b'\0')
    need(raw[-1] == b'' and len(raw) - 1 == count, 'prior exact NUL count/final delimiter differs')
    names = [relative(value.decode()) for value in raw[:-1]]
    need(len(set(names)) == count, 'duplicate prior paths refused')
    for name in names:
        need(stat.S_ISREG(safe(repo / name).lstat().st_mode), 'prior file-only path missing')
    return set(names)


def validate_rows(rows: list, repo: Path, work: Path, target_root: str) -> None:
    need(len({row['target'] for row in rows}) == len(rows), 'duplicate target refused')
    need(len({row['source']['path'] for row in rows}) == len(rows), 'duplicate source refused')
    need(not safe(repo / relative(target_root)).exists(), 'new canonical root must be absent')
    for row in rows:
        source, target = pin(row['source']), safe(repo / relative(row['target']))
        need(source.is_relative_to(work) and source.stat().st_size == row['bytes']
             and target.is_relative_to(repo / target_root) and target != repo / target_root
             and not target.exists(),
             'exclusive exact selected copy required')


def copy_rows(rows: list, repo: Path) -> None:
    for row in rows:
        source, target = pin(row['source']), repo / row['target']
        data = small(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(data)
        need(descriptor(target)['sha256'] == row['source']['sha256']
             and descriptor(source) == row['source'], 'source/target bytes differ')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--config-sha256', required=True)
    parser.add_argument('--packet-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--copy', required=True, action='store_true')
    args = parser.parse_args()
    config_path = pin({'path': str(args.config), 'sha256': args.config_sha256})
    need(config_path == HERE / 'config.actual.json', 'exact external config required')
    config = read(config_path)
    previous, _ = gates(config)
    plan_path = pin(config['plan'])
    plan = read(plan_path)
    need(plan['schema'] == 'ariadna-full06-terminal-supplement-plan-v1'
         and plan['target_root'] == TARGET, 'exact supplemental root required')
    packet_path = pin({'path': str(HERE / 'delivery.json'), 'sha256': args.packet_sha256})
    packet = read(packet_path)
    for row in packet['members']:
        path = HERE / relative(row['path'])
        need(path.stat().st_size == row['bytes'] and descriptor(path)['sha256'] == row['sha256'],
             'held preparation packet changed')
    rows = list(plan['members'])
    for path in (plan_path, config_path, packet_path):
        rows.append({'source': descriptor(path), 'bytes': path.stat().st_size,
                     'target': TARGET + '/supplement-preparation/' + path.name,
                     'role': 'inert-preparation-evidence'})
    old_sources = {row['source']['path']: row['source']['sha256'] for row in previous['members']}
    need(all(row['source']['path'] not in old_sources for row in rows),
         'source already retained by prior224 map')
    for skipped in plan['already_retained_exact_sources']:
        need(old_sources[skipped['source']['path']] == skipped['source']['sha256'],
             'existing-source dedup differs')
    validate_rows(rows, REPO, WORK, TARGET)
    prior = WORK / 'full06-continuation-retention-actual-01/local-x-pathspec.nul'
    paths = pathspec(prior, PATHSPEC_SHA, REPO, 1243)
    output = safe(args.output)
    need(output.parent == WORK and not output.exists(), 'fresh direct external output required')
    # All actual gates, source pins, exact prior paths and exclusive destinations precede writes.
    output.mkdir()
    try:
        copy_rows(rows, REPO)
        for row in rows:
            pin(row['source'])
        mapping = REPO / TARGET / 'retention-map.json'
        payload = {'schema': 'ariadna-full06-terminal-supplement-retention-v1', 'members': rows,
                   'already_retained_exact_sources': plan['already_retained_exact_sources'],
                   'file_count': len(rows), 'total_bytes': sum(row['bytes'] for row in rows),
                   'original_descriptor_paths_rebased': False, 'qualification_or_execution_authority': False}
        with mapping.open('xb') as stream:
            stream.write(encode(payload))
        paths.update(row['target'] for row in rows)
        paths.add(str(mapping.relative_to(REPO)))
        with (output / 'local-x-pathspec.nul').open('xb') as stream:
            stream.write(b''.join(name.encode() + b'\0' for name in sorted(paths)))
        result = {'schema': 'ariadna-full06-terminal-supplement-result-v1', 'copy_completed': True,
                  'file_count': len(rows), 'total_bytes': payload['total_bytes'],
                  'retention_map': descriptor(mapping), 'pathspec_count': len(paths),
                  'local_x_pathspec': descriptor(output / 'local-x-pathspec.nul'),
                  'prior_pathspec': descriptor(prior), 'directory_pathspecs': 0,
                  'canonical_claims_or_science_dispatches': 0, 'git_staging_or_commit_performed': False,
                  'qualification_or_execution_authority': False}
        with (output / 'result.json').open('xb') as stream:
            stream.write(encode(result))
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, KeyError) as error:
        with (output / 'failure.json').open('xb') as stream:
            stream.write(encode({'error': str(error), 'partial_copies_preserved': True}))
        raise


if __name__ == '__main__':
    main()
