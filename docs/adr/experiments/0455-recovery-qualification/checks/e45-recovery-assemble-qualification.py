"""Assemble the recovery E45 qualification from retained full-pass evidence.

Run only after root review, with the qualified space-nav interpreter and -IB:
    e45-recovery-assemble-qualification.py SOURCE_API_REVIEW_JSON
This performs saved identity assembly only; it does not replay a receipt or claim.
"""
from __future__ import annotations

import hashlib
from importlib.abc import MetaPathFinder
import json
from pathlib import Path
import sys


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('qualification assembly imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
from space_nav.research_native_epoch import ignition_entry, ignition_workflow
from space_nav.research_e31.tnw_refusal_contract import encode

REPO = Path('/Users/agrudin/dev/my/ariadna')
EVIDENCE = REPO/'docs/adr/experiments/0455-recovery-qualification'
QUALIFICATION = REPO/'docs/adr/experiments/0455-recovery-qualification.json'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def descriptor(path):
    return {'path': path.relative_to(REPO).as_posix(), 'sha256': sha(path)}


assert len(sys.argv) == 2 and not QUALIFICATION.exists()
review_path = Path(sys.argv[1]).resolve(strict=True)
completion = read(EVIDENCE/'full/complete.json')
assert completion == {'complete': True, 'exact_make_check_passed': True,
    'portable_and_live_passed': True, 'checkout_and_index_identical': True,
    'physical_native_fixture_count': 1, 'retained_mission_dispatch': False}
summary = read(EVIDENCE/'suite-summary.json')
assert summary['raw_make_result'] == read(EVIDENCE/'full/result.json')
assert summary['raw_make_result']['exit_code'] == 0 and summary['raw_make_result']['interruption'] is None
assert summary['raw_make_result']['complete_ordered_portable_and_live_summaries'] is True
assert summary['checkout_and_index_frozen_through_both_suites'] is True
assert summary['native_collection_repeated_during_retention'] is False
assert summary['completion'] == descriptor(EVIDENCE/'full/complete.json')
before = read(EVIDENCE/'full/snapshot-before.json')
assert read(EVIDENCE/'full/snapshot-after.json') == before
assert before['head'] == summary['measured_base_revision']
prior = summary['prior_0453_qualification']
assert prior == descriptor(REPO/'docs/adr/experiments/0453-integrated-ignition-qualification.json')
boundary = ignition_workflow.NativeBoundary()
bundle = boundary.saved(REPO)
inventory = ignition_entry.inventory(REPO, boundary, bundle)
assert inventory == read(EVIDENCE/'inventory.json')
assert all(before['files'][name] == pin for name, pin in inventory['inputs']['sources'].items())
assert all(before['files'][name] == pin for name, pin in inventory['collector_source_sha256'].items())
review = read(review_path)
accepted_review = summary['accepted_source_api_review']
assert accepted_review == descriptor(REPO/accepted_review['path'])
assert sha(review_path) == accepted_review['sha256']
assert review_path.read_bytes() == encode(review)
assert review['schema'] == 'ariadna-e45-source-api-review-v1'
assert review['compatibility'] == inventory['source_compatibility']
assert review['reviewed'] is review['passed'] is review['scientific_helpers_settings_and_gates_unchanged'] is True
audit = read(EVIDENCE/'native-controls/original-native-controls-audit.json')
assert audit['artifact_valid'] is audit['qualified'] is audit['capture_complete'] is True
assert audit['first_error'] is None and audit['errors'] == []
assert audit == summary['native_control_audit']
controlled = read(EVIDENCE/'controlled-evidence.json')
assert controlled['manifest_sha256'] == audit['manifest_sha256'] == sha(EVIDENCE/'native-controls/manifest.json')
assert read(EVIDENCE/'native-controls/manifest.json')['source_sha256'] == inventory['inputs']['sources']
assert all((REPO/part['path']).stat().st_size == part['bytes'] and sha(REPO/part['path']) == part['sha256']
           for part in controlled['parts'])
bridge = read(EVIDENCE/'terminal-bridge.json')
assert encode(bridge) == encode(bundle['prior_E43_qualification']['terminal_bridge'])
assert not any(k.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy') for k in sys.modules)
target = EVIDENCE/'source-api-review.json'
assert not target.exists()
with target.open('xb') as stream:
    stream.write(review_path.read_bytes())
assert sha(target) == sha(review_path)
value = {
    'schema': ignition_entry.SCHEMA, **inventory,
    **{flag: True for flag in ignition_entry.FLAGS},
    'source_review': descriptor(target), 'terminal_bridge': bridge,
    'controlled_evidence': controlled, 'controlled_audit': audit,
    'test_evidence': descriptor(EVIDENCE/'suite-summary.json'),
    'qualified_worktree_snapshot': descriptor(EVIDENCE/'full/snapshot-before.json'),
    'qualification_only': True, 'retained_executed': False,
    'physical_validation': False, 'target_closure': False,
}
with QUALIFICATION.open('xb') as stream:
    stream.write(encode(value))
print(json.dumps({'qualification': str(QUALIFICATION), 'sha256': sha(QUALIFICATION),
                  'scientific_imports': 0, 'retained_mission_dispatch': False,
                  'receipt_replayed': False}))
