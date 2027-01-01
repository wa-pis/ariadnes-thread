"""Qualification-only local Full06-base candidate for one accepted Pareto/all7 Q.

No canonical write, claim, preflight, retained run, native collector or trajectory
evaluation is available. Actual entry imports are lazy and require genuine
completed historical/fresh inputs. This candidate has not used those APIs.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import time
from typing import Any

Record = dict[str, Any]
REPO = Path('/Users/agrudin/dev/my/ariadna')
BASE = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
CLAIMS = Path('/Users/agrudin/ariadna/e46-state/claims')
SOURCE_SHA = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
RETAINER_SHA = 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0'
PYTHON = Path('/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12')
MAKE = ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda', 'ENV=space-nav', 'check']
SCHEMA = 'ariadna-e47-derived-selection-producer-inputs-v1'
SCOPE = 'unchanged184-full06-local-accepted-pareto-all7'
FULL06 = BASE / 'numerical-ci-qualification-20261231-06'
BASE_Q = 'docs/adr/experiments/0467-base-qualification.json'
FULL06_INTENT_SHA = '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
PARENT_HEAD = '6f523137e440defc64d8fa38eab77f4c5bedfa34'
FRESH = {'countersign': {'path': '/Users/agrudin/ariadna/e47-implementation-20261229/pareto01-cold-independent-review-01/countersign.json',
                 'sha256': '482acd7b11c20f75cc4f14085c8eb768c8dab05c588b33ae0d1b2f2f8f75c879'},
 'descriptive_base': {'path': '/Users/agrudin/ariadna/e47-implementation-20261229/pareto-accepted-all7-assembly-actual-01/descriptive-new-base.json',
                      'sha256': 'a90ad28dd6e34b27f8d7c9ea1cc2ced439cff671cf87d1d57498dc00938ca77f'},
 'descriptive_request': {'path': '/Users/agrudin/ariadna/e47-implementation-20261229/pareto-accepted-all7-assembly-actual-01/descriptive-new-request.json',
                         'sha256': '53c65bcef16e724c910991a3ce4f647f61de1552a7b296a2aff34d483af9b400'},
 'parent_check': {'path': '/Users/agrudin/ariadna/e47-science-20261230/pareto-01/parent-check-01/receipt.json',
                  'sha256': '0c32d7de019a5f97de7ad22f5e3c3b48b250adc9c407000b343f9f6c987992a7'},
 'parent_run': '/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run',
 'prefix': {'path': '/Users/agrudin/ariadna/e47-implementation-20261229/pareto-accepted-all7-assembly-actual-01/checked-prefix.json',
            'sha256': '86561880dcdb0c153691e2a30ddd138f3334aa633c5034b27e35fb602a87e707'},
 'published_head': '6f523137e440defc64d8fa38eab77f4c5bedfa34',
 'qualification': {'path': '/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0465-qualification.json',
                   'sha256': '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40'},
 'science_owner_intent': {'path': '/Users/agrudin/ariadna/e47-science-20261230/pareto-01/intent.json',
                          'sha256': '02a501385b711a6a836f133abdfa801343fab77dd8e095d1f7503636c01db772'},
 'seed': {'path': '/Users/agrudin/ariadna/e47-implementation-20261229/pareto-accepted-all7-assembly-actual-01/accepted-e47-seed.json',
          'sha256': '09af9f536219b1c59022bbc31448131b3e9d2fd01a12d7cfbdac4004d23adcf4'},
 'seed_review': {'path': '/Users/agrudin/ariadna/e47-implementation-20261229/pareto-accepted-all7-assembly-actual-01/seed-review.json',
                 'sha256': 'bec5e973d55cc3894a833f1926c612b6ab4f4ea23a6fd65d944d78283954471c'},
 'starting_plan': {'path': '/Users/agrudin/ariadna/e47-implementation-20261229/pareto-accepted-all7-assembly-actual-01/starting-plan.json',
                   'sha256': '2dd1974c1411a25ae4504123be2f8bb8f5a043c24888c2c3f4ce203ab9415233'}}
DESIGN = 'docs/adr/experiments/0452-ignition-rebaseline-design.json'
DESIGN_SHA = 'a3ac08c957550a191c1ad9b9cb6e36f52594644f78f1d10a31e3659f5ba3e905'
CODE_SUFFIXES = {'.py', '.pyi', '.sh', '.bash', '.zsh', '.m', '.c', '.h', '.cpp',
                 '.yml', '.yaml', '.toml', '.ini', '.cfg', '.lock'}
PUBLICATION_DOCS = {
    'CURRENT_STATE.md', 'openspec/ROADMAP.md',
    'openspec/changes/refine-physical-trajectory/design.md',
    'openspec/changes/refine-physical-trajectory/proposal.md',
    'openspec/changes/refine-physical-trajectory/tasks.md',
}
PINS = {
    str(REPO / DESIGN): DESIGN_SHA,
    str(REPO / 'scripts/e47_science_owner.py'):
        '8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334',
    str(REPO / 'tests/test_e47_science_owner.py'):
        '6985e4d023a0bbd7263e452cd37ae8ad422e2810cada2a425fdba3e37015e0c3',
    str(REPO / 'scripts/e47_qualification_owner.py'):
        '960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc',
    str(REPO / '.github/workflows/ci.yml'):
        '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae',
    str(BASE / 'ci-portable-sharding-preparation-02/prospective-hosted-ci-gate.py'):
        '9d59aae4790137354bcd7348ab37ff8689634f54c6ac8b239bee71daa3d8877e',
    str(BASE / 'full06-support-preparation-01/bound-01/support-sources/retain-e47.py'): RETAINER_SHA,
    str(BASE / 'next-model-validation-selection-01/selection.json'):
        'baca9ecbe9993be3b8cecd19c016c04c188a6dd3e39161e06b90d33dd7fedf4b',
    str(BASE / 'qualification-owner-installation-01/ProductionOwner.app/Contents/MacOS/ProductionOwner'):
        'fbb19d42f8abf6fa01351661a7fc96cfd1b3e7e1c14a43d322a68d847f648326',
    str(PYTHON): '795d8316b7dabff1c64e56d5f5787caf0fe1b1e18580d34fc3a4956d501475c2',
}


def need(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def digest(value: object) -> str:
    return hashlib.sha256(encode(value)).hexdigest()


def absolute(value: object) -> Path:
    need(type(value) is str and bool(value), 'absolute path missing')
    path = Path(value)
    need(path.is_absolute() and os.path.normpath(value) == value, 'unsafe absolute path')
    need(not any(part.is_symlink() for part in (path, *path.parents)), 'symlink operand')
    return path


def relative(value: object) -> str:
    need(type(value) is str and bool(value), 'relative path missing')
    path = PurePosixPath(value)
    need(not path.is_absolute() and '..' not in path.parts and path.as_posix() == value,
         'unsafe relative path')
    return value


def sha(path: Path) -> str:
    absolute(str(path))
    need(path.is_file(), 'regular file missing: ' + str(path))
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def pin(raw: object, repo: Path | None = None) -> Path:
    need(type(raw) is dict and set(raw) == {'path', 'sha256'}, 'descriptor fields differ')
    need(type(raw['sha256']) is str and re.fullmatch('[0-9a-f]{64}', raw['sha256']),
         'descriptor digest missing')
    name = raw['path']
    need(type(name) is str, 'descriptor path missing')
    path = absolute(name) if Path(name).is_absolute() else (
        absolute(str(repo / relative(name))) if repo is not None else absolute(name))
    need(sha(path) == raw['sha256'], 'descriptor bytes changed: ' + str(path))
    return path


def desc(path: Path) -> Record:
    return {'path': str(path), 'sha256': sha(path)}


def read(path: Path) -> Record:
    absolute(str(path))
    value = json.loads(path.read_bytes())
    need(type(value) is dict, 'JSON object required: ' + str(path))
    return value


def put(path: Path, value: object) -> None:
    absolute(str(path))
    need(path.parent.is_dir(), 'output parent missing')
    with path.open('xb') as stream:
        stream.write(encode(value))


def git(repo: Path, *args: str) -> bytes:
    result = subprocess.run(['/usr/bin/git', '-C', str(repo), *args],
                            stdin=subprocess.DEVNULL, capture_output=True, check=False,
                            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
    need(result.returncode == 0, 'read-only Git command failed: ' + repr(args))
    return result.stdout


def completed_capture(value: object, argv: list[str] | None = None) -> Record:
    need(type(value) is dict and set(value) == {'process', 'stdout', 'stderr'},
         'raw capture descriptors differ')
    process, stdout, stderr = (pin(value[key]) for key in ('process', 'stdout', 'stderr'))
    raw = read(process)
    need(type(raw.get('returncode')) is int and raw['returncode'] == 0
         and type(raw.get('raw_wait_status')) is int and raw['raw_wait_status'] == 0,
         'raw process is not terminal success')
    need(raw.get('stdout_sha256') == sha(stdout) and raw.get('stderr_sha256') == sha(stderr),
         'raw process stream binding differs')
    if argv is not None:
        need(raw.get('argv') == argv, 'raw process command differs')
    return raw


def rehash_sources(repo: Path, expected: Record) -> Record:
    need(type(expected) is dict and bool(expected), 'source map missing')
    names = {path.relative_to(repo).as_posix() for path in (repo / 'src/space_nav').rglob('*.py')}
    need(names == set(expected), 'source path set differs before imports')
    actual = {name: sha(repo / relative(name)) for name in sorted(names)}
    need(actual == expected, 'source bytes differ before imports')
    return actual


def fixed_generation(config: Record) -> None:
    """Only new Full06 base plus the exact completed original Pareto parent."""
    historical, fresh = config['historical'], config['fresh']
    need(historical['full_root'] == str(FULL06)
         and historical['qualification'].get('path') == str(REPO / BASE_Q)
         and historical['retainer'].get('path') == str(FULL06 / 'retain-e47.py'),
         'only genuine Full06 base qualification is supported')
    need(fresh == FRESH, 'actual accepted Pareto parent/seed/all-seven plan bindings differ')
    need(config['intended_qualification_relative'] not in (
        'docs/adr/experiments/0465-qualification.json', 'docs/adr/experiments/0466-qualification.json', BASE_Q),
        'planned Q must differ from all predecessor qualifications')


def local_head_contract(head: str, expected: str, remote: bytes, *, branch: bytes,
                        status: bytes, remote_ancestor: bool, full_ancestor: bool,
                        parent_in_remote: bool) -> str:
    """Clean local qualification checkpoint; no published execution authority."""
    need(re.fullmatch('[0-9a-f]{40}', head) and head == expected and branch == b'dev\n'
         and status == b'', 'clean exact local dev checkpoint required')
    rows = remote.decode('ascii').splitlines()
    need(len(rows) == 1 and len(rows[0].split()) == 2, 'one exact actual remote ref required')
    remote_head, ref = rows[0].split()
    need(re.fullmatch('[0-9a-f]{40}', remote_head) and ref == 'refs/heads/dev'
         and remote_ancestor is True and full_ancestor is True and parent_in_remote is True,
         'actual remote/full/parent history is not integrated in local checkpoint')
    return remote_head


def local_checkpoint(config: Record) -> Record:
    historical = config['historical']
    head = git(REPO, 'rev-parse', 'HEAD').decode().strip()
    before = read(FULL06 / 'before.json')
    argv = ['/usr/bin/git', '-C', str(REPO), 'ls-remote', '--exit-code', 'origin', 'refs/heads/dev']
    completed_capture(historical['remote_capture'], argv)
    recorded = pin(historical['remote_capture']['stdout']).read_bytes()
    remote = git(REPO, 'ls-remote', '--exit-code', 'origin', 'refs/heads/dev')
    need(remote == recorded, 'fresh actual remote differs from root-captured bytes')
    rows = remote.decode('ascii').splitlines()
    need(len(rows) == 1 and len(rows[0].split()) == 2, 'malformed actual remote')
    remote_head = rows[0].split()[0]
    def ancestor(first: str, last: str) -> bool:
        need(re.fullmatch('[0-9a-f]{40}', first) and re.fullmatch('[0-9a-f]{40}', last),
             'invalid ancestry operand')
        result = subprocess.run(['/usr/bin/git', '-C', str(REPO), 'merge-base', '--is-ancestor', first, last],
                                stdin=subprocess.DEVNULL, capture_output=True, check=False,
                                env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
        need(result.returncode in (0, 1), 'read-only ancestry query failed')
        return result.returncode == 0
    remote_head = local_head_contract(head, historical['local_head'], remote,
        branch=git(REPO, 'branch', '--show-current'),
        status=git(REPO, 'status', '--porcelain=v1', '--untracked-files=all'),
        remote_ancestor=ancestor(remote_head, head), full_ancestor=ancestor(before['head'], head),
        parent_in_remote=ancestor(PARENT_HEAD, remote_head))
    base_path = pin(historical['qualification'])
    need(git(REPO, 'show', head + ':' + str(base_path.relative_to(REPO))) == base_path.read_bytes(),
         'new Full06 base Q is not the exact local committed blob')
    parent_path = pin(FRESH['qualification'])
    need(git(REPO, 'show', PARENT_HEAD + ':' + str(parent_path.relative_to(REPO))) == parent_path.read_bytes(),
         'original published parent Q blob changed')
    return {'scope': 'qualification-only local checkpoint; final publication remains required',
            'local_head': head, 'actual_remote_head': remote_head, 'full_before_head': before['head'],
            'root_remote_capture': historical['remote_capture'],
            'fresh_remote_query': {'argv': argv, 'stdout': remote.decode('ascii'),
                                   'observed_time_ns': time.time_ns(), 'git_helper_requires_returncode_zero': True},
            'fresh_remote_stdout_sha256': hashlib.sha256(remote).hexdigest(),
            'base_qualification': desc(base_path), 'original_parent_qualification': FRESH['qualification'],
            'published_or_physical_authority': False}


def outer_owner_custody() -> Record:
    """Rehash the exact independently countersigned64-file original owner namespace."""
    raw = read(pin(FRESH['countersign']))['outer_scientific_owner']
    owner_map_path = pin(raw['owner_files'])
    need(sha(owner_map_path) == '652f37462be2bfcdd38036f51e6cddd71a66b46a128398a3b15a821c7d875a4d',
         'original outer-owner map differs')
    expected = read(owner_map_path)
    root = Path(FRESH['parent_run']).parent
    files: Record = {}
    for folder, directories, names in os.walk(root, followlinks=False):
        current = Path(folder)
        absolute(str(current))
        if current == root:
            directories[:] = [name for name in directories if name not in ('run', 'parent-check-01')]
        for name in directories:
            absolute(str(current / name))
        for name in names:
            path = absolute(str(current / name))
            files[str(path.relative_to(root))] = sha(path)
    need(len(expected) == 64 and files == expected, 'original64 outer-owner bytes/namespace changed')
    return {'map': desc(owner_map_path), 'files': files}


def check_shape(config: Record) -> None:
    need(set(config) == {'schema', 'repo', 'output', 'producer', 'producer_review',
         'after_actual_result', 'historical', 'fresh', 'selection',
         'intended_qualification_relative', 'document_changes', 'document_review'}, 'input fields differ')
    need(config['schema'] == SCHEMA and config['repo'] == str(REPO), 'input schema/repo differs')
    need(config['after_actual_result'] is True, 'actual first result is not supplied')
    output = absolute(config['output'])
    need(not output.is_relative_to(REPO) and not output.is_relative_to(CLAIMS),
         'canonical/claim output forbidden')
    target = relative(config['intended_qualification_relative'])
    need(target.startswith('docs/adr/experiments/') and target.endswith('-qualification.json')
         and target != 'docs/adr/experiments/0465-qualification.json',
         'distinct planned qualification path required')
    historical, fresh = config['historical'], config['fresh']
    need(type(historical) is dict and set(historical) == {'qualification', 'local_head',
         'full_root', 'retainer', 'retainer_configuration', 'retainer_capture', 'remote_capture'},
         'historical fields differ')
    need(type(historical['local_head']) is str
         and re.fullmatch('[0-9a-f]{40}', historical['local_head']), 'exact local qualification checkpoint missing')
    need(type(fresh) is dict and set(fresh) == {'parent_run', 'parent_check', 'countersign',
         'prefix', 'seed', 'seed_review', 'descriptive_base', 'descriptive_request',
         'starting_plan', 'science_owner_intent', 'qualification', 'published_head'}, 'fresh fields differ')
    fixed_generation(config)
    for root in (absolute(historical['full_root']), absolute(fresh['parent_run'])):
        need(not output.is_relative_to(root) and not root.is_relative_to(output), 'overlapping protected output')
    selected = config['selection']
    need(type(selected) is dict and set(selected) == {'axes', 'rationale', 'cheaper_scope_inadequacy'},
         'selection fields differ')
    need(selected['axes'] == list(range(7))
         and all(type(axis) is int for axis in selected['axes']), 'unsupported selected axes')
    need(type(selected['rationale']) is str and bool(selected['rationale'].strip()),
         'actual selection rationale missing')
    cheaper = selected['cheaper_scope_inadequacy']
    need(cheaper is None or type(cheaper) is str, 'scope inadequacy explanation differs')
    if selected['axes'] == list(range(7)):
        need(type(cheaper) is str and bool(cheaper.strip()), 'all-seven rationale missing')
    need(type(config['document_changes']) is dict, 'document-change map differs')


def preproject(config: Record, producer: Path, *, require_new: bool = True) -> None:
    """All gates here precede mkdir, imports and any actual entry API call."""
    check_shape(config)
    historical = config['historical']
    retainer = pin(historical['retainer'])
    need(sha(retainer) == RETAINER_SHA, 'historical retainer source differs')
    configuration = pin(historical['retainer_configuration'])
    completed_capture(historical['retainer_capture'],
                      [str(PYTHON), '-IB', str(retainer), str(configuration)])
    qpath = pin(historical['qualification'])
    need(qpath == REPO / BASE_Q, 'new successful Full06 base Q required')
    need(sha(FULL06 / 'intent.json') == FULL06_INTENT_SHA, 'actual Full06 frozen intent differs')
    recorded = read(pin(historical['retainer_capture']['stdout']))
    need(recorded.get('qualification') == str(qpath) and recorded.get('sha256') == sha(qpath)
         and recorded.get('source_count') == 184 and recorded.get('native_recollected') is False
         and recorded.get('claims_consumed') == 0 and recorded.get('retained_mission_dispatch') is False
         and recorded.get('same_generation_native_packages') is True
         and recorded.get('saved_receipt_replayed') is True and recorded.get('scientific_imports') == 0,
         'successful retainer output does not bind original Q')
    sources = rehash_sources(REPO, read(qpath)['inputs']['sources'])
    need(len(sources) == 184 and digest(sources) == SOURCE_SHA, 'unchanged184 source gate failed')
    need(pin(config['producer']) == producer, 'producer source differs')
    review = read(pin(config['producer_review']))
    need(review.get('schema') == 'ariadna-e47-derived-selection-producer-review-v1'
         and review.get('producer') == config['producer'] and review.get('scope') == SCOPE
         and all(review.get(k) is True for k in ('reviewed', 'passed', 'future_actual_inputs_required'))
         and review.get('canonical_retention_authorized') is False
         and review.get('physical_execution_authorized') is False,
         'independent producer review is missing or out of scope')
    controls_source = pin(review['pure_control_source'])
    completed_capture(review['pure_controls'], [str(PYTHON), '-IB', str(controls_source)])
    controls = read(pin(review['pure_controls']['stdout']))
    need(controls.get('schema') == 'ariadna-e47-derived-producer-pure-controls-v1'
         and controls.get('passed') is True and controls.get('producer') == config['producer']
         and type(controls.get('checks_count')) is int and controls['checks_count'] > 0
         and all(type(controls.get(key)) is int and controls[key] == 0 for key in (
             'project_api_imports', 'real_data_modes_entered', 'qualification_seed_or_plan_outputs',
             'native_or_science_workloads', 'canonical_writes', 'claims')),
         'producer controls do not bind this source or are not pure')
    for name, expected in PINS.items():
        need(sha(absolute(name)) == expected, 'held implementation pin differs: ' + name)
    for key, value in config['fresh'].items():
        if key not in ('parent_run', 'published_head'):
            pin(value)
    document_approval(config)
    local_checkpoint(config)
    outer_owner_custody()
    output = absolute(config['output'])
    if require_new:
        need(not output.exists(), 'exclusive external output already exists')
    else:
        need(output.is_dir() and read(output / 'actual-inputs.json') == config,
             'historical child lacks the parent-bound actual inputs')
    need(output.parent.is_dir(), 'exclusive output parent missing')
    need(not (REPO / config['intended_qualification_relative']).exists(), 'planned canonical Q already exists')


def active(name: str) -> bool:
    relative(name)
    if name in PUBLICATION_DOCS:
        return False
    return not name.startswith('docs/') or PurePosixPath(name).suffix in CODE_SUFFIXES


def publication_markdown(name: str) -> bool:
    relative(name)
    parts = PurePosixPath(name).parts
    return name in PUBLICATION_DOCS or (name.startswith('docs/adr/') and (
        (len(parts) == 3 and parts[-1].endswith('.md'))
        or name == 'docs/adr/experiments/README.md'
        or (len(parts) == 5 and parts[2] == 'experiments'
            and parts[-1] in ('README.md', 'STATUS.md', 'status.md'))))


def document_approval(config: Record) -> set[str]:
    changes = config['document_changes']
    required = {name for name, item in changes.items()
                if name in PUBLICATION_DOCS or (type(item) is dict
                    and item.get('previous') is not None and publication_markdown(name))}
    review = read(pin(config['document_review']))
    approved = review.get('publication_markdown_paths')
    need(review.get('schema') == 'ariadna-e47-derived-document-changes-review-v1'
         and all(review.get(key) is True for key in ('reviewed', 'passed',
             'no_preexisting_data_or_retained_evidence_changed'))
         and review.get('source_full_before') == desc(absolute(config['historical']['full_root']) / 'before.json')
         and review.get('document_changes_sha256') == digest(changes)
         and type(approved) is list and all(type(name) is str and publication_markdown(name) for name in approved)
         and len(approved) == len(set(approved)) and set(approved) == required
         and review.get('canonical_retention_authorized') is False
         and review.get('physical_execution_authorized') is False,
         'exact independent publication-document review missing')
    return set(approved)


def check_scope(before: Record, current: Record, declarations: Record,
                immutable_names: set[str] | frozenset[str] = frozenset(),
                approved_publication: set[str] | frozenset[str] = frozenset()) -> Record:
    """Require exact active closure and enumerate every document/evidence change."""
    changed = {name for name in set(before) | set(current) if before.get(name) != current.get(name)}
    need(set(declarations) == changed, 'document-change enumeration differs')
    for name in sorted(changed):
        need(name not in immutable_names and name != DESIGN,
             'qualified design/retained input changed')
        item = declarations[name]
        need((name.startswith('docs/') or name in PUBLICATION_DOCS) and type(item) is dict
             and {'reason', 'previous', 'current', 'role'} <= set(item)
             and set(item) <= {'reason', 'previous', 'current', 'role', 'source'}
             and type(item['reason']) is str and bool(item['reason'].strip())
             and item['previous'] == before.get(name) and item['current'] == current.get(name),
             'non-document or unbound checkout change')
        if name in before:
            need(name in current and publication_markdown(name) and name in approved_publication,
                 'preexisting data/evidence or unreviewed markdown changed')
        if name in PUBLICATION_DOCS:
            need(name in approved_publication, 'publication document review missing')
        if active(name):
            need(name not in before and item['role'] == 'inert-evidence-copy' and 'source' in item,
                 'qualified executable/test/config path or bytes changed')
            source = pin(item['source'])
            need(current[name] == {'bytes': source.stat().st_size, 'sha256': sha(source)},
                 'inert evidence is not an exact source copy')
        else:
            need(item['role'] == 'document-or-evidence' and 'source' not in item,
                 'document-change role differs')
    return {'historical_files': len(before), 'current_files': len(current),
            'document_changes': declarations, 'active_inputs_unchanged': True,
            'whole_checkout_frozen_asserted': False}


def current_files(repo: Path, *, only_active: bool = False) -> Record:
    names = {os.fsdecode(name) for name in git(repo, 'ls-files', '-z', '--cached', '--others',
                                             '--exclude-standard').split(b'\0') if name}
    return {name: {'bytes': (repo / name).stat().st_size, 'sha256': sha(repo / name)}
            for name in sorted(names) if not only_active or active(name)}


def claim_custody() -> Record:
    absolute(str(CLAIMS))
    need(CLAIMS.is_dir(), 'permanent claim registry missing')
    result: Record = {}
    for path in sorted(CLAIMS.rglob('*')):
        absolute(str(path))
        if path.is_file():
            result[str(path)] = {'bytes': path.stat().st_size, 'sha256': sha(path)}
    return result


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    need(spec is not None and spec.loader is not None, 'module loading unavailable')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def project() -> tuple[Any, Any, Any, Any]:
    """Only called after real-input/review/raw-terminal guards."""
    sys.path.insert(0, str(REPO / 'src'))
    from space_nav.research_e47 import native_entry, parent_check, seed, validation
    need(Path(native_entry.__file__).resolve() == REPO / 'src/space_nav/research_e47/native_entry.py',
         'actual maintained entry was not loaded')
    return native_entry, parent_check, seed, validation


def historical_worker(config: Record, output: Path) -> None:
    """Isolate the old retainer's global ForbidScience hook in this process."""
    sys.path.insert(0, str(REPO / 'src'))
    historical = config['historical']
    module = load_module(pin(historical['retainer']), 'e47_derived_historical_retainer')
    full = absolute(historical['full_root'])
    result = read(full / 'result.json')
    configuration = read(pin(historical['retainer_configuration']))
    need(configuration['full'] == str(full) and configuration['repo'] == str(REPO)
         and pin(configuration['retainer']) == pin(historical['retainer'])
         and configuration['schema'] == 'ariadna-e47-continuous-retention-config-v1'
         and configuration['ready_for_retention'] is True
         and configuration['root_make_exit_and_frozen_verdict_confirmed'] is True
         and configuration['pending_external_inputs'] == []
         and REPO / relative(configuration['qualification_relative']) == pin(historical['qualification']),
         'historical retainer configuration differs')
    owner_verdict = module.completed_owner(full, configuration, result)
    before, after = read(full / 'before.json'), read(full / 'after.json')
    need(before == after and result['frozen_checkout'] is result['success'] is True
         and result['mode'] == 'full' and result['cancelled_signals'] == []
         and result['raw_wait_status'] == result['exit_code'] == 0,
         'historical full did not complete frozen')
    need(result['command'] == MAKE and read(full / 'workload-start.json')['argv'] == MAKE,
         'historical full workload differs')
    need(result['source_count'] == 184 and result['source_sha256'] == SOURCE_SHA,
         'historical full source generation differs')
    need(set(result['log_sha256']) == {'stdout', 'stderr'}, 'historical full streams missing')
    for key, expected in result['log_sha256'].items():
        need(sha(full / ('make.' + key)) == expected, 'historical full log binding differs')
    stdout = (full / 'make.stdout').read_text(errors='replace')
    summaries = re.findall(r'^\d+ passed[^\n]* in \d+(?:\.\d+)?s(?: \([^\n]+\))?$', stdout, re.MULTILINE)
    need(len(summaries) == 2, 'historical full lane summaries differ')
    portable, live = map(module.suite, summaries)
    need(live['skipped'] == live['xfailed'] == portable['xfailed'] == 0
         and portable['deselected'] == live['passed']
         and live['deselected'] == portable['passed'] + portable['skipped'],
         'historical full lane accounting differs')
    prefix = '/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra '
    need(stdout.count(prefix + '--offline\n') == stdout.count(prefix + '-m live\n') == 1,
         'historical full lane commands differ')
    fixed = module.fixture(full, 'test_frozen_ignition_clock_ori*', 'native-controls-pack.json')
    dynamic = module.fixture(full, 'test_dynamic_native_prefix_*', 'dynamic-native-controls-pack.json', fixed.parent)
    need(Path(owner_verdict['fixed_package']) == fixed / 'native-controls-pack.json'
         and Path(owner_verdict['dynamic_package']) == dynamic / 'dynamic-native-controls-pack.json',
         'fresh Full06 same-generation native fixtures differ')
    q = read(pin(historical['qualification']))
    summary = read(pin(q['test_evidence'], REPO))
    need(summary['schema'] == 'ariadna-e47-full-qualification-suites-v1'
         and summary['full_result'] == result and summary['portable'] == portable
         and summary['live'] == live and summary['frozen_base_head'] == before['head']
         and summary['same_pytest_generation'] is True
         and summary['fixed_fixture'] == str(fixed) and summary['dynamic_fixture'] == str(dynamic)
         and summary['retained_mission_dispatch'] is False
         and summary['native_collection_repeated'] is False,
         'inherited test evidence is not the actual historical full')
    need(read(pin(q['qualified_worktree_snapshot'], REPO)) == before,
         'inherited qualified snapshot differs from original full')
    put(output / 'historical-verification.json', {
        'schema': 'ariadna-e47-derived-historical-verification-v1',
        'passed': True, 'original_full_root': str(full), 'original_full_head': before['head'],
        'original_before': desc(full / 'before.json'), 'original_after': desc(full / 'after.json'),
        'original_result': desc(full / 'result.json'), 'portable': portable, 'live': live,
        'completed_owner_verdict': owner_verdict, 'old_snapshot_relabelled_as_current': False,
        'native_recollected': False, 'claims_consumed': 0,
        'scientific_imports': sorted(set(sys.modules) & {'numpy', 'scipy', 'tudatpy', 'spiceypy'}),
    })


def capture_worker(config_path: Path, config_pin: str, output: Path, producer: Path) -> Record:
    argv = [str(PYTHON), '-IB', str(producer), 'historical-worker', str(config_path), config_pin]
    started = time.monotonic()
    stdout, stderr = output / 'historical-worker.stdout', output / 'historical-worker.stderr'
    with stdout.open('xb') as out, stderr.open('xb') as err:
        child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        pid, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    raw = {'argv': argv, 'pid': pid, 'raw_wait_status': status, 'returncode': child.returncode,
           'elapsed_s': time.monotonic() - started, 'cpu_s_direct_child': usage.ru_utime + usage.ru_stime,
           'stdout_sha256': sha(stdout), 'stderr_sha256': sha(stderr)}
    put(output / 'historical-worker.process.json', raw)
    need(raw['returncode'] == raw['raw_wait_status'] == 0, 'historical verifier failed; raw attempt retained')
    return raw


def countersign(raw: Record, config: Record, prefix: Record, custody: Record) -> None:
    fresh = config['fresh']
    need(raw.get('schema') == 'ariadna-e47-derived-selection-parent-countersign-v1'
         and all(raw.get(key) is True for key in ('reviewed', 'passed', 'independent_review'))
         and raw.get('parent_run') == fresh['parent_run']
         and raw.get('qualification') == fresh['qualification']
         and raw.get('parent_check') == fresh['parent_check']
         and raw.get('checked_prefix_sha256') == digest(prefix)
         and raw.get('accepted_state_sha256') == digest(prefix['last_state'])
         and raw.get('parent_custody_sha256') == digest(custody)
         and raw.get('source_sha256') == SOURCE_SHA
         and raw.get('native_dispatch_authorized') is False
         and raw.get('resumption_authorized') is False,
         'genuine fresh independent parent countersign differs')


def capture_custody(captured: Record) -> Record:
    return {key: desc(pin(value)) for key, value in captured.items()}


def historical_custody(config: Record) -> Record:
    """Re-pin the original raw/full/native/lifecycle operands at checkpoints."""
    historical = config['historical']
    full = absolute(historical['full_root'])
    files = {str(path): desc(path) for directory in (full, full / 'supervisor', full / 'power')
             for path in sorted(absolute(str(directory)).iterdir()) if path.is_file()}
    for name in ('before.json', 'after.json', 'result.json', 'workload-start.json', 'make.stdout', 'make.stderr'):
        need(str(full / name) in files, 'original full operand missing: ' + name)
    intent = read(full / 'intent.json')
    operands = list(intent['pins'].values())
    operands.append(intent['component_proof'])
    evidence_path = pin(intent['diagnostic_evidence'])
    files[str(evidence_path)] = desc(evidence_path)
    evidence = read(evidence_path)
    operands.extend(evidence['implementation'].values())
    for item in evidence['cases'].values():
        path = pin(item)
        files[str(path)] = desc(path)
        case = read(path)
        operands.extend(case['artifacts'])
        operands.extend(case['implementation'].values())
        operands.append(case['intent'])
    configuration = read(pin(historical['retainer_configuration']))
    operands.append(configuration['owner_verdict'])
    for item in operands:
        path = pin(item, REPO)
        files[str(path)] = desc(path)
    q = read(pin(historical['qualification']))
    for key in ('source_review', 'test_evidence', 'qualified_worktree_snapshot', 'lifecycle_proof',
                'standing_user_authorization', 'proposal', 'proposal_input'):
        path = pin(q[key], REPO)
        files[str(path)] = desc(path)
    for key in ('controlled_evidence', 'dynamic_controlled_evidence'):
        for item in q[key]['parts']:
            path = pin({'path': item['path'], 'sha256': item['sha256']}, REPO)
            need(type(item['bytes']) is int and path.stat().st_size == item['bytes'], 'native part size differs')
            files[str(path)] = desc(path)
    proof = read(pin(q['lifecycle_proof'], REPO))
    operands = [proof[key] for key in ('helper_descriptor', 'template_descriptor', 'runtime_descriptor')]
    operands.append(proof['cleanup']['operations'])
    for value in proof['cases'].values():
        path = pin(value, REPO)
        files[str(path)] = desc(path)
        operands.extend(read(path)['artifacts'])
    for value in operands:
        path = pin(value, REPO)
        files[str(path)] = desc(path)
    return files


def snapshot(entry: Any, parent_check: Any, config: Record, boundary: Any, bundle: Record) -> Record:
    historical = config['historical']
    review = read(pin(config['producer_review']))
    return {'head': git(REPO, 'rev-parse', 'HEAD').decode().strip(),
            'status_hex': git(REPO, 'status', '--porcelain=v1', '--untracked-files=all').hex(),
            'semantic_index_hex': git(REPO, 'ls-files', '-s', '-z').hex(),
            'inventory': entry.inventory(REPO, boundary, bundle),
            'active_files': current_files(REPO, only_active=True), 'permanent_claims': claim_custody(),
            'parent_custody': parent_check.custody(absolute(config['fresh']['parent_run'])),
            'historical_q': desc(pin(historical['qualification'])),
            'parent_q': desc(pin(config['fresh']['qualification'])),
            'original_outer_owner': outer_owner_custody(),
            'root_remote_capture': capture_custody(historical['remote_capture']),
            'retainer': desc(pin(historical['retainer'])),
            'retainer_configuration': desc(pin(historical['retainer_configuration'])),
            'retainer_capture': {key: desc(pin(value)) for key, value in historical['retainer_capture'].items()},
            'original_full_native_lifecycle_custody': historical_custody(config),
            'held_dependency_pins': {name: desc(absolute(name)) for name in sorted(PINS)},
            'producer': desc(pin(config['producer'])),
            'producer_review': desc(pin(config['producer_review'])),
            'document_review': desc(pin(config['document_review'])),
            'pure_control_source': desc(pin(review['pure_control_source'])),
            'pure_control_receipts': capture_custody(review['pure_controls']),
            'fresh_input_pins': {key: desc(pin(value)) for key, value in config['fresh'].items()
                                 if key not in ('parent_run', 'published_head')},
            'planned_canonical_q_absent': not (REPO / config['intended_qualification_relative']).exists()}


class RecordPreparation:
    """Record the real preparation result; delegate every operation unchanged."""

    def __init__(self, actual: Any, output: Path) -> None:
        self.actual = actual
        self.output = output
        self.calls = 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self.actual, name)

    def prepare(self, manifest: Record, archive: Any, bundle: Record) -> Any:
        self.calls += 1
        need(self.calls == 1, 'genuine preparation unexpectedly repeated')
        result = self.actual.prepare(manifest, archive, bundle)
        put(self.output, result[1])
        return result


def produce(config: Record, config_path: Path, config_pin: str, producer: Path) -> None:
    need(pin({'path': str(config_path), 'sha256': config_pin}) == config_path
         and read(config_path) == config, 'producer input bytes differ')
    preproject(config, producer)
    # First mutation: all preproject guards have passed. Only external writes.
    output = absolute(config['output'])
    output.mkdir()
    put(output / 'actual-inputs.json', config)
    put(output / 'producer-source.json', desc(producer))
    try:
        entry, parent_check, seed, validation = project()
        boundary = entry.NativeBoundary()
        bundle = boundary.saved(REPO)
        before = snapshot(entry, parent_check, config, boundary, bundle)
        put(output / 'before.json', before)
        put(output / 'local-checkpoint.json', local_checkpoint(config))

        def stable(label: str) -> None:
            need(sha(config_path) == config_pin and read(config_path) == config,
                 'actual producer input bytes changed')
            observed = snapshot(entry, parent_check, config, boundary, bundle)
            put(output / ('custody-' + label + '.json'), observed)
            need(observed == before, 'short custody changed at ' + label)

        capture_worker(config_path, config_pin, output, producer)
        stable('after-historical')
        historical, fresh = config['historical'], config['fresh']
        old_path = pin(historical['qualification'])
        old_raw = old_path.read_bytes()
        old_q, authority, reviewed = entry.receipt(REPO, old_raw, sha(old_path), boundary, bundle)
        stable('after-inherited-receipt')
        need(len(before['inventory']['inputs']['sources']) == 184
             and digest(before['inventory']['inputs']['sources']) == SOURCE_SHA,
             'current source184 differs')
        need(all(old_q.get(key) == value for key, value in before['inventory'].items()),
             'inherited qualification inventory differs')
        need(before['head'] == historical['local_head']
             and git(REPO, 'show', before['head'] + ':' + str(old_path.relative_to(REPO))) == old_raw,
             'new Full06 base is not the exact local qualification blob')
        parent_q_path = pin(fresh['qualification'])
        parent_q_raw = parent_q_path.read_bytes()
        parent_q, parent_authority, parent_reviewed = entry.receipt(
            REPO, parent_q_raw, sha(parent_q_path), boundary, bundle)
        need(parent_authority == authority and parent_reviewed == reviewed
             and all(parent_q.get(key) == value for key, value in before['inventory'].items()),
             'original parent maintained qualification/authority differs')
        stable('after-original-parent-receipt')
        all_files = current_files(REPO)
        need(before['inventory']['design_sha256'] == DESIGN_SHA, 'manufactured design identity differs')
        scope = check_scope(read(absolute(historical['full_root']) / 'before.json')['files'],
                            all_files, config['document_changes'],
                            set(before['inventory']['retained_inputs_sha256']), document_approval(config))
        put(output / 'unchanged-scope.json', scope)
        stable('after-complete-scope')
        parent = absolute(fresh['parent_run'])
        parent_request = read(parent / 'request.json')
        need(sha(parent / 'qualification.json') == sha(parent_q_path)
             and parent_request['qualification_sha256'] == sha(parent_q_path)
             and parent_request['qualified_head'] == fresh['published_head']
             and parent_request['qualification_path'] == str(parent_q_path.relative_to(REPO)),
             'fresh original parent is not the actual published0465 episode')
        owner_intent = pin(fresh['science_owner_intent'])
        science = load_module(REPO / 'scripts/e47_science_owner.py', 'e47_derived_science_cold')
        actual_intent = science.load_intent(owner_intent, sha(owner_intent))
        need(actual_intent['mode'] == 'science'
             and absolute(actual_intent['output']) / 'run' == parent,
             'actual parent scientific owner binding differs')
        owner_audit = science.audit(owner_intent, sha(owner_intent))
        need(owner_audit['mode'] == 'science' and owner_audit['worker_started'] is True
             and owner_audit['success'] is True and owner_audit['cancelled'] is False,
             'parent scientific owner has not completed and cleaned up successfully')
        put(output / 'parent-owner-audit.json', owner_audit)
        stable('after-parent-owner')
        checked = parent_check.load(fresh['parent_check'])
        prefix = parent_check.validate(checked, parent=parent, prefix=read(pin(fresh['prefix'])))
        state = prefix['last_state']
        need(state['model']['kind'] == 'coordinate-invalidated'
             and state['model']['admitted'] is False and state['model']['validation_required'] is True,
             'actual result is not the narrowly supported unresolved accepted state')
        countersign(read(pin(fresh['countersign'])), config, prefix, before['parent_custody'])
        stable('after-parent-check')
        source, review = read(pin(fresh['seed'])), read(pin(fresh['seed_review']))
        need(source['schema'] == seed.E47_INPUT and source['model'] == seed._model_projection(state['model'])
             and source['center_hex'] == state['center_hex'] and source['radius_hex'] == state['radius_hex']
             and source['provenance']['parent_check'] == fresh['parent_check']
             and source['provenance']['independent_saved_countersign'] == fresh['countersign'],
             'fresh seed is not the actual checked accepted model')
        base, request = read(pin(fresh['descriptive_base'])), read(pin(fresh['descriptive_request']))
        need(request.get('qualified') is False and request.get('retained_execution_authorized') is False,
             'descriptive assembly has alleged authority')
        archive = boundary.archive(REPO)
        original = boundary.parent_store(parent, REPO, bundle, archive)
        need(seed.review_inputs(original, prefix, source, base, request, authority) == review,
             'fresh actual seed review does not reconstruct')
        lineage = {'parent_run': str(parent), **{key: copy.deepcopy(fresh[key])
                   for key in ('prefix', 'seed', 'seed_review')}}
        readonly = output / 'descriptive-readonly'
        store, initial = boundary.store(readonly, REPO, bundle, base, archive, None,
                                        request, authority, lineage)
        need(not readonly.exists() and not store.cache, 'read-only assembly created a store/cache')
        selected = config['selection']
        plan = validation.starting_plan(initial, store.bundle, base, store,
             axes=selected['axes'], rationale=selected['rationale'],
             cheaper_scope_inadequacy=selected['cheaper_scope_inadequacy'],
             purpose='model-validation', refusal=None)
        plan_path = pin(fresh['starting_plan'])
        need(encode(plan) == plan_path.read_bytes() and plan['admitted'] is True
             and validation.audit_starting_plan(plan, initial, store.bundle, base, store) == plan,
             'caller-selected actual starting plan is refused or changed')
        put(output / 'initial.json', initial)
        stable('after-seed-and-selection')
        # All references precede the Q; no referenced packet embeds its hash.
        provenance = {'schema': 'ariadna-e47-derived-selection-provenance-v1',
            'scope': SCOPE, 'producer': desc(producer), 'producer_review': config['producer_review'],
            'actual_inputs': desc(output / 'actual-inputs.json'),
            'historical_qualification': historical['qualification'],
            'historical_local_head': historical['local_head'],
            'local_qualification_checkpoint': desc(output / 'local-checkpoint.json'),
            'original_parent_qualification': fresh['qualification'],
            'original_parent_published_head': fresh['published_head'],
            'historical_verification': desc(output / 'historical-verification.json'),
            'historical_test_evidence': old_q['test_evidence'],
            'historical_qualified_worktree_snapshot': old_q['qualified_worktree_snapshot'],
            'inherited_inventory': before['inventory'], 'unchanged_scope': desc(output / 'unchanged-scope.json'),
            'fresh': fresh, 'selection': selected, 'initial': desc(output / 'initial.json'),
            'before': desc(output / 'before.json'),
            'old_full_relabelled_as_current': False, 'native_collection_repeated': False,
            'parent_claim_transferred': False, 'scientific_selection_execution_authorized': False}
        put(output / 'derived-provenance.json', provenance)
        keys = ('standing_user_authorization', 'source_review', 'terminal_bridge',
                'controlled_evidence', 'controlled_audit', 'dynamic_controlled_evidence',
                'dynamic_controlled_audit', 'test_evidence', 'qualified_worktree_snapshot', 'lifecycle_proof')
        q = {'schema': entry.CONTINUOUS_SCHEMA, **before['inventory'], **dict.fromkeys(entry.FLAGS, True),
             **{key: copy.deepcopy(old_q[key]) for key in keys}, 'initial_action': 'model-validation',
             'proposal': copy.deepcopy(fresh['starting_plan']), 'proposal_input': copy.deepcopy(fresh['seed']),
             'lineage': lineage, 'derived_selection_provenance': desc(output / 'derived-provenance.json'),
             'qualification_only': True, 'retained_executed': False,
             'physical_validation': False, 'target_closure': False}
        if 'latest_user_authorization' in old_q:
            q['latest_user_authorization'] = copy.deepcopy(old_q['latest_user_authorization'])
        raw, qpin = encode(q), digest(q)
        need(qpin != sha(old_path) and q['proposal_input'] == q['lineage']['seed'], 'new Q digest/seed differs')
        admitted, authority, reviewed = entry.receipt(REPO, raw, qpin, boundary, bundle)
        stable('after-final-receipt')
        manifest = {'schema': 'ariadna-e33-native-manifest-v1', 'head': before['head'],
                    'qualification_sha256': qpin, **admitted['inputs']}
        planned = REPO / config['intended_qualification_relative']
        invocation = entry.invocation(planned, REPO, qpin, manifest, admitted, authority, reviewed, None)
        cold_root = output / 'final-q-readonly'
        # Genuine prepare may load scientific libraries and query real SPICE
        # resources. No ForbidScience hook from the historical child leaks here.
        observed_boundary = RecordPreparation(boundary, output / 'genuine-prepared-base.json')
        preparation = entry.readonly_initial_action(cold_root, REPO, observed_boundary, bundle,
                                                    manifest, admitted, authority, reviewed, invocation)
        need(preparation['kind'] == 'model-validation' and preparation['proposal'] is None
             and encode(preparation['validation_plan']) == plan_path.read_bytes()
             and observed_boundary.calls == 1 and not cold_root.exists(),
             'actual final-Q common action admission differs')
        stable('after-genuine-preparation')
        need(current_files(REPO) == all_files, 'checkout document/evidence bytes changed during production')
        stable('before-candidate-write')
        put(output / 'final-q-cold-admission.json', {
            'schema': 'ariadna-e47-derived-final-q-cold-admission-v1', 'passed': True,
            'qualification_sha256': qpin, 'initial_action': preparation['kind'],
            'selected_plan': fresh['starting_plan'], 'seed_review': fresh['seed_review'],
            'actual_readonly_initial_action': True, 'genuine_preparation_used': True,
            'genuine_prepared_base': desc(output / 'genuine-prepared-base.json'),
            'scientific_imports': sorted(set(sys.modules) & {'numpy', 'scipy', 'tudatpy', 'spiceypy'}),
            'spice_query_count': None, 'trajectory_arc_dispatches_by_producer': 0,
            'claims_consumed': 0, 'canonical_writes': 0, 'retained_execution_authorized': False,
            'before': desc(output / 'before.json'),
            'after': desc(output / 'custody-before-candidate-write.json')})
        put(output / 'candidate-qualification.json', q)
        put(output / 'result.json', {'schema': 'ariadna-e47-derived-selection-candidate-result-v1',
            'candidate_validated': True, 'candidate_qualification': desc(output / 'candidate-qualification.json'),
            'cold_admission': desc(output / 'final-q-cold-admission.json'),
            'canonical_retention_performed': False, 'canonical_retention_authorized': False,
            'intended_qualification_relative': config['intended_qualification_relative'],
            'absolute_external_dependencies_preserved': True,
            'new_claim_availability_authoritative_only_at_run': True,
            'required_next_steps': ['independent actual-data candidate review',
                'explicit canonical retention with unchanged durable absolute descriptors or reviewed rebasing/replay',
                'final publication and exact-head hosted CI', 'genuine new maintained preflight',
                'fresh science-owner inputs/intent/native plan/confirmation and ordinary claim admission'],
            'native_collections': 0, 'trajectory_arc_dispatches_by_producer': 0,
            'claims_consumed': 0, 'canonical_writes': 0})
        members = {path.name: {'bytes': path.stat().st_size, 'sha256': sha(path)}
                   for path in sorted(output.iterdir()) if path.is_file()}
        put(output / 'members.json', {'schema': 'ariadna-e47-derived-candidate-members-v1', 'files': members})
    except (OSError, ValueError, RuntimeError, AssertionError, KeyError) as error:
        if not (output / 'failure.json').exists():
            put(output / 'failure.json', {'type': type(error).__name__, 'message': str(error),
                'candidate_success': False, 'canonical_writes': 0,
                'existing_partial_attempt_preserved': True})
        raise


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('produce', 'historical-worker'))
    parser.add_argument('configuration', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args(argv)
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize,
         'pinned isolated nonoptimized Python -IB is required')
    producer = Path(__file__).absolute()
    path = pin({'path': str(args.configuration.absolute()), 'sha256': args.sha256})
    config = read(path)
    if args.mode == 'historical-worker':
        preproject(config, producer, require_new=False)
        historical_worker(config, absolute(config['output']))
    else:
        produce(config, path, args.sha256, producer)


if __name__ == '__main__':
    main()
