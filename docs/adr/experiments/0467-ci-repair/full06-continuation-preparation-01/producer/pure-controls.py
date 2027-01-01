"""Pure/synthetic guard controls; no real qualification or project API call.

Generic payloads and one harmless Python child are labelled nonauthorizing.
No native-control pack, Q, seed, validation plan or scientific proof is made.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).absolute().parent
SOURCE = HERE / 'produce-derived-selection.py'
spec = importlib.util.spec_from_file_location('derived_candidate_pure_controls', SOURCE)
assert spec is not None and spec.loader is not None
candidate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)
passed: list[str] = []


def yes(name: str, action: object) -> None:
    assert callable(action)
    action()
    passed.append(name)


def no(name: str, action: object, text: str | None = None) -> None:
    assert callable(action)
    try:
        action()
    except (ValueError, FileNotFoundError) as error:
        assert text is None or text in str(error), (name, str(error), text)
    else:
        raise AssertionError('missing refusal: ' + name)
    passed.append(name)


def equal(actual: object, expected: object) -> None:
    assert actual == expected, (actual, expected)


with tempfile.TemporaryDirectory(prefix='derived-selection-pure-') as name:
    root = Path(name).resolve()
    payload = root / 'harmless-payload.txt'
    payload.write_text('PURE CONTROL: no scientific authority\n')
    descriptor = candidate.desc(payload)
    yes('regular descriptor rehash', lambda: equal(candidate.pin(descriptor), payload))
    for label, bad in (
        ('missing path', {'sha256': descriptor['sha256']}),
        ('extra field', {**descriptor, 'claim': False}),
        ('null digest', {**descriptor, 'sha256': None}),
        ('short digest', {**descriptor, 'sha256': '0' * 63}),
        ('wrong digest', {**descriptor, 'sha256': '0' * 64}),
        ('relative without root', {**descriptor, 'path': payload.name}),
        ('traversal path', {**descriptor, 'path': str(root) + '/x/../' + payload.name}),
    ):
        no('descriptor ' + label, lambda bad=bad: candidate.pin(bad))
    yes('relative descriptor with explicit root', lambda: equal(
        candidate.pin({**descriptor, 'path': payload.name}, root), payload))
    link = root / 'link.txt'
    link.symlink_to(payload)
    no('symlink file refusal', lambda: candidate.pin({**descriptor, 'path': str(link)}), 'symlink')
    directory = root / 'directory'
    directory.mkdir()
    parent_link = root / 'linked-directory'
    parent_link.symlink_to(directory, target_is_directory=True)
    no('symlink ancestor refusal', lambda: candidate.absolute(str(parent_link / 'future.txt')), 'symlink')
    for value in ('../outside', '/absolute', 'x/../y', 'x//y', ''):
        no('relative path ' + repr(value), lambda value=value: candidate.relative(value))
    yes('canonical JSON ASCII and final newline', lambda: equal(
        candidate.encode({'text': '\u0434'}), b'{\n  "text": "\\u0434"\n}\n'))
    no('NaN canonical JSON refusal', lambda: candidate.encode({'x': float('nan')}))
    exclusive = root / 'exclusive.txt'
    candidate.put(exclusive, {'pure': True})
    try:
        candidate.put(exclusive, {'overwritten': True})
    except FileExistsError:
        passed.append('exclusive output cannot overwrite')
    else:
        raise AssertionError('exclusive output overwrote original')
    assert candidate.read(exclusive) == {'pure': True}
    source_root = root / 'source-closure-control'
    package = source_root / 'src/space_nav'
    package.mkdir(parents=True)
    harmless_source = package / 'harmless.py'
    harmless_source.write_text('# PURE text; never imported\n')
    source_map = {'src/space_nav/harmless.py': candidate.sha(harmless_source)}
    yes('stdlib source closure before imports', lambda: equal(
        candidate.rehash_sources(source_root, source_map), source_map))
    extra_source = package / 'extra.py'
    extra_source.write_text('# PURE unqualified added file; never imported\n')
    no('added source rejected before imports', lambda: candidate.rehash_sources(source_root, source_map), 'path set')
    extra_source.unlink()
    harmless_source.write_text('# PURE changed file; never imported\n')
    no('changed source rejected before imports', lambda: candidate.rehash_sources(source_root, source_map), 'bytes')

    # This is a genuine harmless child, never a synthetic scientific receipt.
    out, err = root / 'generic.stdout', root / 'generic.stderr'
    command = [str(candidate.PYTHON), '-IB', '-c', 'pass']
    with out.open('xb') as stdout, err.open('xb') as stderr:
        child = subprocess.Popen(command, stdout=stdout, stderr=stderr)
        _, wait, _ = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(wait)
    raw = {'argv': command, 'returncode': child.returncode, 'raw_wait_status': wait,
           'stdout_sha256': candidate.sha(out), 'stderr_sha256': candidate.sha(err),
           'pure_generic_control': True, 'scientific_authority': False}
    process = root / 'generic.process.json'
    candidate.put(process, raw)
    capture = {'process': candidate.desc(process), 'stdout': candidate.desc(out), 'stderr': candidate.desc(err)}
    yes('actual harmless raw capture passes', lambda: candidate.completed_capture(capture, command))
    yes('raw capture checkpoint includes every stream', lambda: equal(
        candidate.capture_custody(capture), capture))
    no('different raw command refused', lambda: candidate.completed_capture(capture, ['/usr/bin/false']), 'command')
    for label, change in (
        ('nonzero return', {'returncode': 1}), ('nonzero wait', {'raw_wait_status': 256}),
        ('boolean return', {'returncode': False}), ('boolean wait', {'raw_wait_status': False}),
        ('missing stream pin', {'stderr_sha256': None}),
    ):
        bad_path = root / (label.replace(' ', '-') + '.txt')
        candidate.put(bad_path, {**raw, **change})
        bad_capture = {**capture, 'process': candidate.desc(bad_path)}
        no('raw capture ' + label, lambda bad_capture=bad_capture: candidate.completed_capture(bad_capture))

    fingerprint = {'bytes': payload.stat().st_size, 'sha256': candidate.sha(payload)}
    different = {'bytes': fingerprint['bytes'] + 1, 'sha256': 'a' * 64}
    original = {'src/example.py': fingerprint, 'tests/example.py': fingerprint,
                'Makefile': fingerprint, 'docs/note.md': fingerprint}
    yes('unchanged entire checkout closure', lambda: candidate.check_scope(original, original, {}))
    updated = {**original, 'docs/note.md': different}
    declaration = {'docs/note.md': {'reason': 'PURE documented metadata control',
                    'previous': fingerprint, 'current': different, 'role': 'document-or-evidence'}}
    no('existing nonpublication markdown immutable', lambda:
       candidate.check_scope(original, updated, declaration), 'preexisting data')
    no('unlisted document change', lambda: candidate.check_scope(original, updated, {}), 'enumeration')
    no('surplus document declaration', lambda: candidate.check_scope(original, original, declaration), 'enumeration')
    for name in ('src/example.py', 'tests/example.py', 'Makefile', '.github/workflows/test.yml'):
        now = {**original, name: different}
        declared = {name: {'reason': 'cannot authorize active change', 'previous': original.get(name),
                          'current': different, 'role': 'document-or-evidence'}}
        no('active path change ' + name, lambda now=now, declared=declared:
           candidate.check_scope(original, now, declared), 'non-document')
    removed = {key: value for key, value in original.items() if key != 'tests/example.py'}
    no('removed test input', lambda: candidate.check_scope(original, removed, {
        'tests/example.py': {'reason': 'cannot delete test', 'previous': fingerprint,
                            'current': None, 'role': 'document-or-evidence'}}))
    copied = {**original, 'docs/evidence/snapshot.py': fingerprint}
    inert = {'docs/evidence/snapshot.py': {'reason': 'PURE inert exact-copy control', 'previous': None,
            'current': fingerprint, 'role': 'inert-evidence-copy', 'source': descriptor}}
    yes('new enumerated inert exact copy', lambda: candidate.check_scope(original, copied, inert))
    bad_inert = copy.deepcopy(inert)
    bad_inert['docs/evidence/snapshot.py']['source']['sha256'] = '0' * 64
    no('inert copy original damaged', lambda: candidate.check_scope(original, copied, bad_inert))
    existing_code = {**original, 'docs/existing.py': fingerprint}
    no('existing document code cannot change', lambda: candidate.check_scope(existing_code,
        {**existing_code, 'docs/existing.py': different}, {'docs/existing.py': {
            'reason': 'cannot change existing code', 'previous': fingerprint, 'current': different,
            'role': 'inert-evidence-copy', 'source': descriptor}}), 'preexisting data')
    for path in sorted(candidate.PUBLICATION_DOCS):
        now = {**original, path: different}
        declared = {path: {'reason': 'PURE exact publication-doc control', 'previous': None,
                           'current': different, 'role': 'document-or-evidence'}}
        yes('permitted exact publication document ' + path,
            lambda now=now, declared=declared, path=path:
            candidate.check_scope(original, now, declared, approved_publication={path}))
        no('publication declaration alone insufficient ' + path,
           lambda now=now, declared=declared: candidate.check_scope(original, now, declared), 'review missing')
        no('publication document still requires declaration ' + path,
           lambda now=now: candidate.check_scope(original, now, {}), 'enumeration')
    for path in ('CURRENT_STATE.py', 'CURRENT_STATE.md.toml', 'openspec/ROADMAP.yml',
                 'openspec/changes/refine-physical-trajectory/design.py',
                 'openspec/changes/refine-physical-trajectory/config.toml',
                 'openspec/specs/physical-trajectory/spec.md'):
        now = {**original, path: different}
        declared = {path: {'reason': 'PURE nearby path must remain forbidden', 'previous': None,
                           'current': different, 'role': 'document-or-evidence'}}
        no('nearby executable/config/spec refused ' + path,
           lambda now=now, declared=declared: candidate.check_scope(original, now, declared), 'non-document')
    for path in ('docs/adr/0465.md', 'docs/adr/experiments/0465/README.md'):
        old = {**original, path: fingerprint}
        now = {**old, path: different}
        declared = {path: {'reason': 'PURE reviewed publication markdown', 'previous': fingerprint,
                           'current': different, 'role': 'document-or-evidence'}}
        yes('reviewed existing ADR publication markdown ' + path,
            lambda old=old, now=now, declared=declared, path=path:
            candidate.check_scope(old, now, declared, approved_publication={path}))
        no('existing ADR markdown still needs independent review ' + path,
           lambda old=old, now=now, declared=declared: candidate.check_scope(old, now, declared), 'unreviewed')
    for path in ('docs/adr/experiments/0465-qualification.json',
                 'docs/adr/experiments/old/grant.txt', 'docs/adr/experiments/old/manifest.json',
                 'docs/adr/experiments/old/observations/data.bin',
                 'docs/adr/experiments/old/native-controls.tar', 'docs/fixtures/numbers.csv',
                 'docs/fixtures/samples.bin', 'docs/adr/experiments/old/review/report.md'):
        old = {**original, path: fingerprint}
        for removed in (False, True):
            now = {key: value for key, value in old.items() if key != path}
            if not removed:
                now[path] = different
            declared = {path: {'reason': 'cannot rewrite historical evidence', 'previous': fingerprint,
                               'current': None if removed else different, 'role': 'document-or-evidence'}}
            no(('deleted ' if removed else 'modified ') + 'prior fixture/evidence refused ' + path,
               lambda old=old, now=now, declared=declared: candidate.check_scope(old, now, declared), 'preexisting data')
    for path, immutable in ((candidate.DESIGN, set()), ('docs/frozen-runtime-input.json', {'docs/frozen-runtime-input.json'})):
        now = {**original, path: different}
        declared = {path: {'reason': 'cannot authorize qualified runtime-input change', 'previous': None,
                           'current': different, 'role': 'document-or-evidence'}}
        no('qualified retained/design bytes immutable ' + path,
           lambda now=now, declared=declared, immutable=immutable:
           candidate.check_scope(original, now, declared, immutable), 'retained input')

    # Structurally shaped input has no valid proof descriptors. It is never a
    # qualification fixture and can only reach the earliest refusal gate.
    shaped = {'schema': candidate.SCHEMA, 'repo': str(candidate.REPO),
        'output': str(root / 'must-remain-absent'), 'producer': None, 'producer_review': None,
        'after_actual_result': True, 'historical': {'qualification': {'path': str(candidate.REPO / candidate.BASE_Q), 'sha256': None},
            'local_head': 'a' * 40, 'full_root': str(candidate.FULL06),
            'retainer': {'path': str(candidate.FULL06 / 'retain-e47.py'), 'sha256': None},
            'retainer_configuration': None, 'retainer_capture': None, 'remote_capture': None},
        'fresh': copy.deepcopy(candidate.FRESH),
        'selection': {'axes': list(range(7)), 'rationale': 'PURE shape control; no real scope selected',
                      'cheaper_scope_inadequacy': 'PURE shaped all-seven rationale; no authority'},
        'intended_qualification_relative': 'docs/adr/experiments/PURE-NOT-ISSUED-qualification.json',
        'document_changes': {}, 'document_review': None}
    yes('shape alone grants no authority', lambda: candidate.check_shape(shaped))
    for label, transform in (
        ('result absent', lambda c: c.update(after_actual_result=False)),
        ('canonical output', lambda c: c.update(output=str(candidate.REPO / 'forbidden'))),
        ('claim output', lambda c: c.update(output=str(candidate.CLAIMS / 'forbidden'))),
        ('reused old Q path', lambda c: c.update(intended_qualification_relative='docs/adr/experiments/0465-qualification.json')),
        ('noncoordinate scope', lambda c: c['selection'].update(axes=[0, 1, 2])),
        ('boolean axis', lambda c: c['selection'].update(axes=[True, 4, 6])),
        ('empty rationale', lambda c: c['selection'].update(rationale='  ')),
        ('all-seven without actual reason', lambda c: c['selection'].update(cheaper_scope_inadequacy=None)),
        ('unknown flag', lambda c: c.update(skip_native_audit=True)),
    ):
        damaged = copy.deepcopy(shaped)
        transform(damaged)
        no('shape ' + label, lambda damaged=damaged: candidate.check_shape(damaged))
    called: list[str] = []
    def forbidden(*args: object, **kwargs: object) -> None:
        called.append('FORBIDDEN actual-data stage')
        raise AssertionError('pure control reached project/subprocess stage')
    candidate.project = forbidden
    candidate.capture_worker = forbidden
    candidate.load_module = forbidden
    config_path = root / 'pure-malformed-inputs.txt'
    candidate.put(config_path, shaped)
    no('produce guard precedes mkdir and project APIs', lambda: candidate.produce(
        shaped, config_path, candidate.sha(config_path), SOURCE), 'descriptor')
    yes('guard left output absent', lambda: equal((root / 'must-remain-absent').exists(), False))
    yes('guard left actual-data stages uncalled', lambda: equal(called, []))
    no('historical child repeats guards', lambda: candidate.main([
        'historical-worker', str(config_path), candidate.sha(config_path)]), 'descriptor')
    yes('child guard left stages uncalled', lambda: equal(called, []))

    class HarmlessDelegate:
        def __init__(self) -> None:
            self.received: object = None
        def prepare(self, *args: object) -> object:
            self.received = args
            return (object(), {'pure_delegation_control': True, 'scientific_authority': False})
    delegate = HarmlessDelegate()
    recording = candidate.RecordPreparation(delegate, root / 'delegation-control.txt')
    operands = ({'pure': True}, object(), {'harmless': True})
    returned = recording.prepare(*operands)
    yes('recording delegates original operands', lambda: equal(delegate.received, operands))
    yes('recording preserves actual return', lambda: equal(candidate.read(root / 'delegation-control.txt'), returned[1]))
    no('recording refuses repeated preparation', lambda: recording.prepare(*operands), 'repeated')
    out.write_bytes(b'changed harmless stream')
    no('checkpoint detects pinned stream mutation', lambda: candidate.capture_custody(capture), 'changed')

# Additional conditions are explicitly manufactured metadata, never real Q/API proof.
head, remote_head = 'a' * 40, 'b' * 40
remote_bytes = (remote_head + '\trefs/heads/dev\n').encode()
options = {'branch': b'dev\n', 'status': b'', 'remote_ancestor': True,
           'full_ancestor': True, 'parent_in_remote': True}
yes('qualification-only local x may differ from actual remote ancestor', lambda: equal(
    candidate.local_head_contract(head, head, remote_bytes, **options), remote_head))
for label, change in (
    ('dirty local tree', {'status': b' M src/example.py\n'}),
    ('wrong branch', {'branch': b'other\n'}),
    ('remote not ancestor', {'remote_ancestor': False}),
    ('full frozen head not ancestor', {'full_ancestor': False}),
    ('parent absent from actual remote history', {'parent_in_remote': False}),
    ('claimed rather than actual ancestry', {'remote_ancestor': 1}),
):
    no('local checkpoint ' + label, lambda change=change:
       candidate.local_head_contract(head, head, remote_bytes, **{**options, **change}))
for label, remote in (('missing remote', b''), ('wrong ref', (remote_head+'\trefs/heads/other\n').encode()),
                      ('multiple refs', remote_bytes*2), ('invalid remote SHA', b'bad\trefs/heads/dev\n')):
    no('local checkpoint ' + label, lambda remote=remote:
       candidate.local_head_contract(head, head, remote, **options))
no('local checkpoint exact head changed', lambda:
   candidate.local_head_contract(head, 'c'*40, remote_bytes, **options))
yes('fixed new Full06 and original accepted Pareto generation', lambda: candidate.fixed_generation(shaped))
for label, mutate in (
    ('Full04 substitution', lambda c: c['historical'].update(full_root=str(candidate.BASE/'numerical-ci-qualification-20261230-04'))),
    ('old Q substituted for fresh base', lambda c: c['historical']['qualification'].update(path=candidate.FRESH['qualification']['path'])),
    ('historical retainer substituted', lambda c: c['historical']['retainer'].update(path=str(candidate.BASE/'numerical-ci-qualification-20261230-04/retain-e47.py'))),
    ('parent Q replaced by0466', lambda c: c['fresh']['qualification'].update(path=str(candidate.REPO/'docs/adr/experiments/0466-qualification.json'))),
    ('parent published head changed', lambda c: c['fresh'].update(published_head='d'*40)),
    ('accepted seed replaced', lambda c: c['fresh']['seed'].update(sha256='0'*64)),
    ('selected actual all-seven plan replaced', lambda c: c['fresh']['starting_plan'].update(sha256='0'*64)),
    ('base reused as target', lambda c: c.update(intended_qualification_relative=candidate.BASE_Q)),
):
    damaged=copy.deepcopy(shaped)
    mutate(damaged)
    no('fixed generation ' + label, lambda damaged=damaged: candidate.fixed_generation(damaged))

with tempfile.TemporaryDirectory(prefix='derived-local-checkpoint-PURE-') as name:
    local_root=Path(name).resolve()
    repo=local_root/'repo'
    repo.mkdir()
    full=local_root/'full'
    full.mkdir()
    base_file=repo/'base.json'
    parent_file=repo/'parent.json'
    remote_file=local_root/'remote.txt'
    candidate.put(base_file, {'PURE_GENERIC': 'local base payload; not qualification'})
    candidate.put(parent_file, {'PURE_GENERIC': 'published parent payload; not qualification'})
    candidate.put(full/'before.json', {'head': 'c'*40})
    remote_file.write_bytes(remote_bytes)
    config={'historical': {'local_head':head,'qualification':candidate.desc(base_file),
                          'remote_capture': {'stdout':candidate.desc(remote_file)}}}
    saved=(candidate.REPO,candidate.FULL06,candidate.FRESH,candidate.git,candidate.completed_capture,
           candidate.subprocess.run)
    mode=['valid']
    calls=[]
    def pure_git(_repo, *args):
        calls.append(args)
        if args == ('rev-parse','HEAD'):
            return (head+'\n').encode()
        if args == ('branch','--show-current'):
            return b'dev\n'
        if args == ('status','--porcelain=v1','--untracked-files=all'):
            return b''
        if args[0]=='ls-remote':
            return remote_bytes if mode[0]!='remote_changed' else b'd'*40+b'\trefs/heads/dev\n'
        if args == ('show',head+':base.json'):
            return base_file.read_bytes() if mode[0]!='base_blob_changed' else b'PURE wrong local blob'
        if args == ('show',candidate.PARENT_HEAD+':parent.json'):
            return parent_file.read_bytes() if mode[0]!='parent_blob_changed' else b'PURE wrong parent blob'
        raise AssertionError('unexpected injected Git call: '+repr(args))
    def pure_ancestry(argv, **kwargs):
        first,last=argv[-2:]
        wrong=(mode[0]=='remote_diverged' and first==remote_head or
               mode[0]=='full_diverged' and first=='c'*40 or
               mode[0]=='parent_diverged' and first==candidate.PARENT_HEAD)
        return type('PureInjectedAncestry',(),{'returncode':int(wrong)})()
    try:
        candidate.REPO,candidate.FULL06=repo,full
        candidate.FRESH={**candidate.FRESH,'qualification':candidate.desc(parent_file)}
        candidate.git=pure_git
        candidate.completed_capture=lambda *args: {'PURE_INJECTED_CAPTURE':True}
        candidate.subprocess.run=pure_ancestry
        yes('actual local checkpoint code accepts only qualification preparation', lambda: equal(
            candidate.local_checkpoint(config)['published_or_physical_authority'],False))
        yes('local checkpoint does not equate origin and local HEAD', lambda: equal(
            any('origin/dev' in args for args in calls),False))
        for label in ('remote_changed','remote_diverged','full_diverged','parent_diverged',
                      'base_blob_changed','parent_blob_changed'):
            mode[0]=label
            no('injected local actual-boundary refusal '+label, lambda: candidate.local_checkpoint(config))
    finally:
        (candidate.REPO,candidate.FULL06,candidate.FRESH,candidate.git,candidate.completed_capture,
         candidate.subprocess.run)=saved

assert not any(name == 'space_nav' or name.startswith('space_nav.') for name in sys.modules)
assert not (set(sys.modules) & {'numpy', 'scipy', 'tudatpy', 'spiceypy'})
print(json.dumps({'schema': 'ariadna-e47-derived-producer-pure-controls-v1',
    'passed': True, 'checks_count': len(passed), 'checks': passed,
    'producer': {'path': str(SOURCE), 'sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest()},
    'project_api_imports': 0, 'real_data_modes_entered': 0, 'qualification_seed_or_plan_outputs': 0,
    'native_or_science_workloads': 0, 'canonical_writes': 0, 'claims': 0,
    'harmless_python_child_count': 1}, sort_keys=True, indent=2))
