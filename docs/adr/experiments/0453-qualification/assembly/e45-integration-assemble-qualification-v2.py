"""Assemble a fresh completed E45 CI qualification; never launch a mission."""
from __future__ import annotations

import hashlib
from importlib.abc import MetaPathFinder
import json
from pathlib import Path
import shutil
import sys


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('qualification assembly imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode
from space_nav.research_native_epoch import ignition_entry, ignition_workflow
from space_nav.research_e31.tnw_refusal_contract import encode

REPO = Path('/Users/agrudin/dev/my/ariadna')
EVIDENCE = REPO/'docs/adr/experiments/0453-qualification'
QUALIFICATION = REPO/'docs/adr/experiments/0453-integrated-ignition-qualification.json'
REVIEW = Path('/private/tmp/e45-integration-final-source-review.json')


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def descriptor(path):
    return {'path':path.relative_to(REPO).as_posix(), 'sha256':sha(path)}


completion = read(EVIDENCE/'full/completion-resolution.json')
assert completion['make_check_completed'] is completion['portable_and_live_passed'] is completion['checkout_and_index_identical'] is True
assert completion['observer_process_success'] is False and completion['observer_exit_code'] == 1
assert completion['physical_native_fixture_count'] == 1 and completion['raw_result_rewritten'] is False
summary = read(EVIDENCE/'suite-summary.json')
assert summary['full_observer_result']['exit_code'] == 0
assert summary['checkout_and_index_frozen_through_both_suites'] is True
assert sha(REPO/'docs/adr/experiments/0452-ignition-qualification.json') == 'b82cbb04bd5ccf5b3a34462bfb2d1546f881f7b765f27a65a7907f535390410b'
boundary = ignition_workflow.NativeBoundary()
bundle = boundary.saved(REPO)
inventory = ignition_entry.inventory(REPO, boundary, bundle)
assert inventory == read(EVIDENCE/'inventory.json')
review = read(REVIEW)
assert REVIEW.read_bytes() == encode(review)
assert review['schema'] == 'ariadna-e45-source-api-review-v1'
assert review['compatibility'] == inventory['source_compatibility']
assert review['reviewed'] is review['passed'] is review['scientific_helpers_settings_and_gates_unchanged'] is True
target = EVIDENCE/'source-api-review.json'
assert not target.exists()
shutil.copyfile(REVIEW, target)
audit = read(EVIDENCE/'native-controls/original-native-controls-audit.json')
assert audit['artifact_valid'] is audit['qualified'] is True
assert audit['first_error'] is None
value = {
    'schema':ignition_entry.SCHEMA, **inventory,
    **{flag:True for flag in ignition_entry.FLAGS},
    'source_review':descriptor(target),
    'terminal_bridge':read(EVIDENCE/'terminal-bridge.json'),
    'controlled_evidence':read(EVIDENCE/'controlled-evidence.json'),
    'controlled_audit':audit,
    'test_evidence':descriptor(EVIDENCE/'suite-summary.json'),
    'qualified_worktree_snapshot':descriptor(EVIDENCE/'full/snapshot-before.json'),
    'merge_parents':[summary['measured_base_revision'], summary['merged_upstream_revision']],
    'qualification_only':True, 'retained_executed':False,
    'physical_validation':False, 'target_closure':False,
}
assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)
with QUALIFICATION.open('xb') as stream:
    stream.write(encode(value))
print(json.dumps({'qualification':str(QUALIFICATION), 'sha256':sha(QUALIFICATION),
                  'scientific_imports':0, 'retained_mission_dispatch':False}))
