"""Bind actual cold admission to retained Full04 and saved parent receipts."""
import hashlib
import json
from pathlib import Path

REPO = Path('/Users/agrudin/dev/my/ariadna')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
ROOT = WORK / 'actual-full04-q-independent-admission-01'
Q_PATH = REPO / 'docs/adr/experiments/0465-qualification.json'
Q_SHA = '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40'


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def descriptor(item):
    path = Path(item['path'])
    path = path if path.is_absolute() else REPO / path
    assert not any(part.is_symlink() for part in (path, *path.parents))
    assert sha(path) == item['sha256']
    return path


def raw(prefix):
    receipt = read(Path(str(prefix) + '.process.json'))
    assert receipt['raw_wait_status'] == receipt['returncode'] == 0
    for stream in ('stdout', 'stderr'):
        assert sha(Path(str(prefix) + '.' + stream)) == receipt[stream + '_sha256']
    assert Path(str(prefix) + '.stderr').read_bytes() == b''
    return receipt


assert sha(Q_PATH) == Q_SHA
q = read(Q_PATH)
assert q['qualification_only'] and not any(q[k] for k in ('retained_executed', 'physical_validation', 'target_closure'))
summary_path = descriptor(q['test_evidence'])
summary = read(summary_path)
assert summary['schema'] == 'ariadna-e47-full-qualification-suites-v1'
before_path = descriptor(q['qualified_worktree_snapshot'])
before = read(before_path)
retained = summary_path.parent
after_path = retained / 'full/after.json'
assert before == read(after_path)
full_path = retained / 'full/result.json'
full = read(full_path)
assert full == summary['full_result']
assert full['raw_wait_status'] == full['exit_code'] == 0 and full['success']
assert full['frozen_checkout'] and full['diagnostic_lifecycle_frozen']
assert full['source_count'] == 184 and full['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
log_path = retained / 'full/make.stdout'
log = log_path.read_text()
assert sha(log_path) == full['log_sha256']['stdout']
assert (retained / 'full/make.stderr').read_bytes() == b''
for lane, expected in (('portable', (12845, 53, 532, 11104.89)), ('live', (532, 0, 12898, 1429.94))):
    item = summary[lane]
    assert (item['passed'], item['skipped'], item['deselected'], item['pytest_reported_elapsed_s']) == expected
    assert item['failed'] == item['errors'] == 0 and item['raw_summary'] in log
assert summary['same_pytest_generation']
assert not summary['native_collection_repeated'] and not summary['retained_mission_dispatch']
assert summary['controlled_audit'] == q['controlled_audit']
assert summary['dynamic_controlled_audit'] == q['dynamic_controlled_audit']
assert q['controlled_audit']['controller_arcs'] == summary['controlled_process']['returned_native_arcs'] == 8796
assert q['dynamic_controlled_audit']['controller_arcs'] == summary['dynamic_controlled_process']['returned_native_arcs'] == 50
assert Path(summary['fixed_fixture']).parent == Path(summary['dynamic_fixture']).parent
assert Path(summary['fixed_fixture']).parent.name == 'pytest-5'
verdict_path = descriptor(summary['root_owner_verdict'])
verdict = read(verdict_path)
assert sha(verdict_path) == '4fad01bc22f55271a514f7e294a7bcd7d591afecfde601ca4fd2795ea68a28de'
assert verdict['passed'] and verdict['frozen_checkout'] and verdict['same_pytest_generation']
assert verdict['permanent_claims_unchanged'] and not verdict['native_collection_repeated']
assert verdict['scientific_imports'] == [] and verdict['claims_consumed'] == verdict['checkout_writes'] == 0
assert verdict['source_sha256'] == full['source_sha256']
assert verdict['workflow_sha256'] == summary['workflow_sha256'] == before['files']['.github/workflows/ci.yml']['sha256']
completion_path = descriptor(summary['power_cleanup'][0])
completion = read(completion_path)
assert completion == read(retained / 'full/owner-completion.json')
assert completion['success'] and not completion['cancelled'] and completion['worker_result'] == full
assert completion['power_assertion_released'] and not any(completion['final_same_identities'].values())
assert completion['receipt']['raw_wait_status'] == completion['receipt']['returncode'] == 0
assert all(row['print_after'] == 113 for row in completion['cleanup'])
audit_receipt = raw(WORK / 'pareto-integration-01/full04-terminal-audit-01')
retainer_receipt = raw(WORK / 'postfull-retention-readiness-02/retainer-process')
retainer = read(WORK / 'postfull-retention-readiness-02/retainer-process.stdout')
assert retainer['sha256'] == Q_SHA and retainer['source_count'] == 184
assert retainer['saved_receipt_replayed'] and retainer['same_generation_native_packages']
assert retainer['scientific_imports'] == retainer['claims_consumed'] == 0
assert not retainer['native_recollected'] and not retainer['retained_mission_dispatch']
admission_receipt = raw(ROOT / 'maintained-receipt-01')
admission = read(ROOT / 'result.json')
assert admission['receipt_passed'] and admission['closure_before_after_equal']
assert admission['scientific_imports'] == admission['forbidden_import_attempts'] == admission['checkout_or_claim_write_attempts'] == []
assert admission['claims_consumed'] == 0 and admission['permanent_claims_before_after_equal']
with (ROOT / 'qualification.json').open('xb') as stream:
    stream.write(Q_PATH.read_bytes())
report = {'schema': 'ariadna-actual-full04-Q-saved-custody-review-v1', 'passed': True,
          'qualification': pin(Q_PATH), 'qualification_copy': pin(ROOT / 'qualification.json'),
          'maintained_admission': pin(ROOT / 'result.json'), 'maintained_admission_receipt': pin(ROOT / 'maintained-receipt-01.process.json'),
          'guard': pin(ROOT / 'guarded-qualify.py'), 'closure': pin(ROOT / 'closure-before.json'),
          'runtime': q['inputs']['runtime'], 'lifecycle_runtime': q['lifecycle_runtime'],
          'source_count': 184, 'source_sha256': full['source_sha256'],
          'qualified_profile_file_count': admission['profile_file_count'], 'qualified_test_python_count': admission['test_python_count'],
          'portable': summary['portable'], 'live': summary['live'], 'full_result': full,
          'fixed_audit': q['controlled_audit'], 'dynamic_audit': q['dynamic_controlled_audit'],
          'same_pytest_generation_paths': [summary['fixed_fixture'], summary['dynamic_fixture']],
          'native_pack_part_hashes': {'fixed': q['controlled_evidence'], 'dynamic': q['dynamic_controlled_evidence']},
          'lifecycle_proof': q['lifecycle_proof'],
          'actual_parent_terminal_audit': {'receipt': pin(WORK / 'pareto-integration-01/full04-terminal-audit-01.process.json'), 'elapsed_s': audit_receipt['elapsed_s']},
          'actual_retainer': {'receipt': pin(WORK / 'postfull-retention-readiness-02/retainer-process.process.json'), 'stdout': pin(WORK / 'postfull-retention-readiness-02/retainer-process.stdout'), 'elapsed_s': retainer_receipt['elapsed_s']},
          'pins': {name: pin(path) for name, path in {'suite_summary': summary_path, 'before': before_path, 'after': after_path,
              'full_result': full_path, 'full_stdout': log_path, 'owner_completion': completion_path, 'root_verdict': verdict_path,
              'source_review': descriptor(q['source_review']), 'standing_grant': descriptor(q['standing_user_authorization']),
              'latest_grant': descriptor(q['latest_user_authorization'])}.items()},
          'scope_limitations': ['Maintained receipt independently replays saved native controls/lifecycle and current input/runtime/source compatibility; it does not specially replay extra Q.test_evidence or qualified_worktree_snapshot fields. Those are authenticated here and by the separate peer custody review.',
              'Current post-retention documentation/evidence tree is expected to differ. The exact qualified source/test/scripts/workflow/config closure is stable; no full-tree equality after retention is asserted.',
              'Archive replay is saved-only and imports no scientific packages. It is not native recollection, a new physical correction, or physical validation.',
              'Q admission is distinct from committed-clean-current-head authorization, hosted CI, native science preflight and execution.',
              'Original pytest fixture paths and owner installation/evidence remain absolute external dependencies; canonical retention is not a self-contained replacement for them.']}
with (ROOT / 'custody-review.json').open('x') as stream:
    json.dump(report, stream, indent=2, sort_keys=True)
    stream.write('\n')
print(json.dumps({'passed': True, 'report': str(ROOT / 'custody-review.json'),
                  'sha256': sha(ROOT / 'custody-review.json'), 'maintained_raw_status': admission_receipt['raw_wait_status'],
                  'source_count': 184, 'same_generation': True, 'claims_consumed': 0}, sort_keys=True))
