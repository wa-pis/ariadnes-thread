"""Seal completed repair evidence only; no project imports, tests or mutations."""
from __future__ import annotations
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

R = Path(__file__).resolve().parent
W = R.parent
C = Path('/Users/agrudin/dev/my/ariadna')

def load(p):
    return json.loads(p.read_text())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def desc(p):
    return {'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha(p)}

def put(p, value):
    with p.open('x') as f:
        f.write(json.dumps(value, indent=2, sort_keys=True) + '\n')

def result(prefix, expected):
    p = R / (prefix + '.process.json')
    v = load(p)
    for name in ('stdout', 'stderr'):
        assert sha(R / (prefix + '.' + name)) == v[name + '_sha256']
    j = R / ('linux-root/runs' if prefix.startswith('linux-') else 'runs') / prefix / 'junit.xml'
    tree = ET.parse(j).getroot()
    suites = list(tree) if tree.tag == 'testsuites' else [tree]
    counts = {k: sum(int(s.get(k, '0')) for s in suites) for k in ('tests', 'failures', 'errors', 'skipped')}
    assert counts == expected, (prefix, counts)
    assert v['returncode'] == (1 if counts['errors'] else 0)
    assert '"native_imports": []' in (R / (prefix + '.stdout')).read_text()
    return {'process': desc(p), 'junit': desc(j), 'counts': counts,
            **{k: v[k] for k in ('returncode', 'raw_wait_status', 'elapsed_s', 'resource_scope', 'cpu_s_host_recorder', 'maxrss_bytes_host_recorder')}}

def main():
    changes = load(R / 'changed-files-v3.json')
    for v in changes:
        assert sha(R / 'baseline' / v['path']) == v['before_sha256']
        assert sha(R / 'candidate-v3' / v['path']) == v['after_sha256']
        ast.parse((R / 'candidate-v3' / v['path']).read_text())
    guard = load(R / 'production-and-guard-before.json')
    assert len(guard['production_pins']) == 183
    for rel, pin in guard['production_pins'].items():
        assert all(sha(t / rel) == pin for t in (R / 'baseline', R / 'candidate', R / 'candidate-v3', C))
    assert sha(C / 'moon_to_mars.py') == guard['moon_to_mars_sha256']
    reviews = [W / 'ci755-independent-oracle-01/runtime-fixture-review-10.md',
               W / 'ci755-independent-oracle-01/runtime-session-fixture-review-12.md',
               W / 'ci756-v3-independent-source-review-01/review.json']
    mac = {p: result(p, {'tests': n, 'failures': 0, 'errors': 0, 'skipped': 0}) for p, n in
           [('mac-legacy-neighbors-01', 2), ('mac-green-01', 7), ('mac-v3-multimodule-01', 18)]}
    red = result('linux-red-02', {'tests': 4, 'failures': 0, 'errors': 4, 'skipped': 0})
    redtext = (R / 'linux-red-02.stdout').read_text()
    assert redtext.count('tests/test_e47_validation_entry.py:128: AssertionError') == 4
    assert 'Omitting 183 identical items' in redtext
    assert not (R / 'linux-green-02.process.json').exists(), 'Use new version after GREEN completes'
    report = {
        'schema': 'ariadna-ci756-test-fixture-publication-readiness-v1', 'created_utc': datetime.now(timezone.utc).isoformat(),
        'authorship': {'fix_and_execution': '/root/custody_ci', 'independent_source_review': ['/root/ci_oracle_review', '/root/successor_prep'], 'peer_scope': 'Source/AST/bytes only; not independent test execution.'},
        'actual_hosted_failure': desc(W / 'ci756-portable-failure-01/report-v2.json'),
        'cause': 'Manufactured E47 parent retained archived Mac runtime while persisted fixture demanded actual Linux qualification inputs. All183 production source items agree.',
        'exact_assertion_scope': 'Unchanged nested TEST helper _persisted_case.sources(), tests/test_e47_validation_entry.py:128; not a production-module assertion.',
        'fix': 'Deep-copy supplied actual runtime before resource/reference/Q hashes; dedicated lazy immutable current-runtime session parent and independent module copies; legacy None/default fixture unchanged.',
        'source': {'changed_files': desc(R / 'changed-files-v3.json'), 'patch': desc(R / 'changes-v3.patch'), 'static_contract': desc(R / 'v3-static-contract.json'), 'production183_equal_baseline_v2_v3_actual_canonical': True, 'production_digest': load(R / 'preparation.json')['production_source_digest_reported_by_frozen_current_state'], 'moon_to_mars_sha256': guard['moon_to_mars_sha256'], 'guard_record': desc(R / 'production-and-guard-before.json')},
        'completed_Mac': mac, 'actual_one_parent_two_modules': desc(R / 'mac-v3-multimodule-verification.json'),
        'independent_source_reviews': [desc(p) for p in reviews], 'completed_Linux_RED': red,
        'Linux_GREEN': {'version': 'v2', 'status': 'running', 'unsealed_streams_excluded': True},
        'Linux_V3_small': {'status': 'passed', 'result': result('linux-v3-small-01', {'tests': 12, 'failures': 0, 'errors': 0, 'skipped': 0}), 'scope': '11 tiny template-sharing/tamper tests + supplied-runtime deep-copy; no real builder/native_fixture requested; not full18/cold route'},
        'Linux_runtime_comparison': desc(R / 'linux-runtime-comparison.json'),
        'readiness': {'six_test_files_ready_for_parent_integration_review': True, 'local_QEMU_GREEN_is_mandatory_prepublication_gate': False, 'final_same_published_HEAD_hosted_all_four_complete_required': True, 'final_hosted_gate_passed': False, 'new_test_tree_full_Make_claim': False, 'Q_inheritance': 'Parent independently accepted unchanged183 production and3 collectors inheritance after actual full/Q retention; this report does not reconstruct or relabel that Q.'},
        'limitations': ['Local QEMU x86_64 on aarch64 Colima differs from hosted Ubuntu kernel/glibc/Python binary hash;389 package URL/build lock matches.', 'Manufactured logical fixtures use real common entry/auditors with synthetic evaluator/OS/Git/process evidence. No Linux native replay or actual science authority.', 'Linux wrapper wait4 covers direct host child, not VM CPU/peakRSS; guest current-process samples are separate.', 'Preserve earlier Linux01 editable-install harness failures and V1 lint failure; neither is runtime RED. V2 cold routes and V3 sharing checks are distinct generations.'],
        'operations': {'canonical_writes': 0, 'production_changes': 0, 'workflow_mutations': 0, 'actual_native_propagations': 0, 'genuine_campaign_claims': 0, 'Linux_runtime_cleanup': 'pending active checks; restore verified original stopped profile/config/context after our containers exit'}}
    put(R / 'publication-readiness-01.json', report)
    selected = {p for p in R.iterdir() if p.is_file() and p.suffix in ('.json', '.py', '.patch')}
    for p in R.glob('*.process.json'):
        v = load(p)
        for name in ('stdout', 'stderr'):
            stream = R / (p.name.removesuffix('.process.json') + '.' + name)
            assert sha(stream) == v[name + '_sha256']
            selected.add(stream)
    for name in ('changed-files-v2.json', 'changed-files-v3.json'):
        for v in load(R / name):
            selected.add(R / 'baseline' / v['path'])
            selected.add(R / ('candidate-v3' if 'v3' in name else 'candidate') / v['path'])
    selected.update([R / 'versions/lint-01-test_e47_validation_entry.py', R / 'linux-root/ci-linux-64.explicit'])
    for prefix in mac:
        selected.add(R / 'runs' / prefix / 'junit.xml')
    for prefix in ('linux-red-01', 'linux-green-01', 'linux-red-02', 'linux-v3-small-01'):
        selected.add(R / 'linux-root/runs' / prefix / 'junit.xml')
    members = []
    for p in sorted(selected):
        assert p.is_file() and not p.is_symlink() and p.stat().st_size < 64 * 1024 * 1024
        data = p.read_bytes()
        if p.suffix in ('.json', '.stdout', '.stderr'):
            assert all(q not in data for q in (b'X-Amz-Signature=', b'X-Amz-Credential=')), p
        members.append({'path': p.relative_to(R).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    put(R / 'safe-evidence-members-01.json', {'schema': 'ariadna-ci756-curated-completed-evidence-v1', 'scope': 'Completed repair/source/diagnostic evidence. External originals retain authority.', 'members': members, 'excluded': ['active Linux GREEN/V3-small streams without final receipt', 'Conda/mamba/cache/runtime-project/environment/build trees', 'huge pytest/control archives and full source snapshots', 'independent reviews and actual hosted raw log remain separately pinned at original paths']})
    print(json.dumps({'report': desc(R / 'publication-readiness-01.json'), 'manifest': desc(R / 'safe-evidence-members-01.json'), 'members': len(members), 'bytes': sum(v['bytes'] for v in members)}, sort_keys=True))

if __name__ == '__main__':
    main()
