"""Finite historical-failure retention only; no project imports or workloads."""
import argparse
import hashlib
import json
from pathlib import Path
import re

BASE = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
HERE = Path(__file__).parent
FULL = BASE / 'numerical-ci-qualification-20261230-03'
DEST = REPO / 'docs/adr/experiments/0465/failed-full03-evidence'
CATALOG = HERE / 'selected-members.json'
PROPOSAL = HERE / 'proposal.json'
BAD_COMPONENTS = {'.git', '__pycache__', '.pytest_cache', 'pytest', 'pytest-cache', 'node_modules'}
SECRET = re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9]{40,}|AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')


def read(path):
    return json.loads(path.read_text())


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def descriptor(path):
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': digest_bytes(path.read_bytes())}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def screened(path):
    require(path.is_absolute() and path.is_relative_to(BASE), 'source outside fixed external workspace')
    require(not BAD_COMPONENTS.intersection(path.relative_to(BASE).parts), 'excluded source scope')
    require(path.is_file() and all(not p.is_symlink() for p in (path, *path.parents)), 'nonregular or symlink source')
    data = path.read_bytes()
    require(b'\0' not in data, 'binary/NUL source')
    data.decode('utf-8')
    require(not SECRET.search(data), 'credential signature requires manual exclusion/review')
    return data


def pin_matches(path, expected):
    require(descriptor(path) == expected, 'descriptor mismatch: ' + str(path))


def raw(prefix, success=True):
    receipt = read(prefix.with_suffix('.process.json'))
    if success:
        require(receipt['raw_wait_status'] == 0 and receipt['returncode'] == 0, 'raw receipt not successful')
    for stream in ('stdout', 'stderr'):
        data = prefix.with_suffix('.' + stream).read_bytes()
        require(digest_bytes(data) == receipt[stream + '_sha256'], 'raw stream pin mismatch')
    return receipt


def historical_guards():
    result = read(FULL / 'result.json')
    require(result['success'] is False and result['mode'] == 'full' and result['raw_wait_status'] == 512
            and result['exit_code'] == 2 and result['cancelled_signals'] == [], 'actual failed-full result required')
    require(result['elapsed_s'] == 10212.535633166 and result['maxrss_bytes'] == 1921613824,
            'actual Make measurements changed')
    require(result['cpu_user_s'] == 9520.67284 and result['cpu_system_s'] == 584.709301, 'actual Make CPU operands changed')
    for stream in ('stdout', 'stderr'):
        require(digest_bytes((FULL / ('make.' + stream)).read_bytes()) == result['log_sha256'][stream], 'Make stream mismatch')
    log = (FULL / 'make.stdout').read_text()
    require(log.count('FAILED tests/') == 1 and 'tests/test_research_central_trial_cli.py:208: AssertionError' in log,
            'actual unique watchdog traceback required')
    require('1 failed, 12844 passed, 53 skipped, 532 deselected in 10199.59s' in log
            and 'assert (120977.251116 - 120977.089244458) < 0.15' in log, 'actual pytest failure/counts changed')
    require((FULL / 'before.json').read_bytes() == (FULL / 'after.json').read_bytes(), 'failed full mutated frozen snapshot')
    before = read(FULL / 'before.json')
    require(before['head'] == 'ea9676c41b8e8c8bee094aca5467e86aaec9e5b4', 'historical head changed')
    original = HERE / 'original-test-from-git.py'
    saved_test = before['files']['tests/test_research_central_trial_cli.py']
    require(original.stat().st_size == saved_test['bytes'] and digest_bytes(original.read_bytes()) == saved_test['sha256'],
            'original Git test not identical to actual failed-full source map')
    integration = BASE / 'pareto-integration-01'
    raw(integration / 'full03-terminal-owner-audit-01')
    audit = read(integration / 'full03-terminal-owner-audit-01.stdout')
    require(audit['cleanup_complete'] is True and audit['context_replayed'] is True and audit['success'] is False,
            'actual owner cleanup audit required')
    pin_matches(FULL / 'result.json', {**descriptor(FULL / 'result.json'), **audit['raw_result']})
    pin_matches(FULL / 'owner-completion.json', {**descriptor(FULL / 'owner-completion.json'), **audit['completion']})
    raw(integration / 'full03-current-frozen-gate-01')
    gate = read(integration / 'full03-current-frozen-gate-01.stdout')
    require(gate['failed_full_safe_to_correct'] is True and gate['frozen_current_equals_before_after'] is True
            and gate['permanent_claims_unchanged'] is True and gate['qualification_passed'] is False
            and gate['scientific_execution_authorized_by_this_check'] is False, 'failed freeze-release gate required')
    require(len(gate['tracked_births_alive']) == 6 and not any(gate['tracked_births_alive'].values()),
            'actual six exact births must be recorded gone')
    completion = read(FULL / 'owner-completion.json')
    require(completion['worker_result'] == result and completion['success'] is False and completion['cancelled'] is False
            and completion['power_assertion_released'] is True and not any(completion['final_same_identities'].values()),
            'completion/result/power mismatch')
    require(all(row['print_after'] == 113 for row in completion['cleanup']), 'exact launch jobs not recorded removed')
    claims = before['permanent_claims']
    require(read(FULL / 'after.json')['permanent_claims'] == claims, 'historical claims changed')
    for path, expected in claims.items():
        current = Path(path)
        require(current.is_file() and not current.is_symlink() and current.stat().st_size == expected['bytes']
                and digest_bytes(current.read_bytes()) == expected['sha256'], 'permanent claim changed')
    claim_dirs = {Path(p).parent for p in claims}
    require({str(p) for root in claim_dirs for p in root.glob('*.claim')} == set(claims), 'new permanent claim present')
    raw(integration / 'full03-failure-collection-01')
    raw(integration / 'full03-owned-resources-02')
    raw(integration / 'watchdog-actual-focused-01')
    require('35 passed' in (integration / 'watchdog-actual-focused-01.stdout').read_text(), 'focused postpatch receipt changed')
    raw(integration / 'workflow-quality-final-02')
    require(not (REPO / 'docs/adr/experiments/0465-qualification.json').exists(), 'canonical Q now exists: retention window closed')
    require(not (BASE / 'numerical-ci-qualification-20261230-04/intent.json').exists(), 'Full04 freeze has begun')
    require(not (BASE / 'postfull-retention-readiness-01/retainer-process.process.json').exists(),
            'unexpected failed-Full03 retainer receipt: review required')


def validate_catalog():
    historical_guards()
    catalog = read(CATALOG)
    require(catalog['schema'] == 'ariadna-failed-full03-selected-members-v1' and catalog['qualification_passed'] is False,
            'wrong historical catalog schema')
    seen = set()
    for row in catalog['members']:
        relative = Path(row['destination'])
        require(not relative.is_absolute() and '..' not in relative.parts and not BAD_COMPONENTS.intersection(relative.parts)
                and row['destination'] not in seen, 'unsafe/duplicate destination')
        seen.add(row['destination'])
        data = screened(Path(row['source']))
        require(len(data) == row['bytes'] and digest_bytes(data) == row['sha256'], 'selected member changed')
    require(len(seen) == catalog['member_count'] and sum(r['bytes'] for r in catalog['members']) == catalog['total_bytes'],
            'catalog totals mismatch')
    proposal = read(PROPOSAL)
    require(proposal['schema'] == 'ariadna-failed-full03-retention-proposal-v1' and proposal['destination'] == str(DEST)
            and proposal['qualification_passed'] is False and proposal['canonical_copy_executed'] is False,
            'wrong proposal')
    pin_matches(CATALOG, proposal['catalog'])
    pin_matches(Path(__file__), proposal['helper'])
    return catalog, proposal


def reviewed(path, wanted):
    require(path.is_file() and not path.is_symlink() and digest_bytes(path.read_bytes()) == wanted, 'review pin mismatch')
    review = read(path)
    require(review['schema'] == 'ariadna-failed-full03-retention-review-v1' and review['reviewer'] == 'root'
            and review['verdict'] == 'PASS' and review['canonical_copy_authorized'] is True
            and review['qualification_passed'] is False and review['physical_execution_authorized'] is False,
            'explicit root historical-retention review required')
    for p, key in ((Path(__file__), 'helper'), (CATALOG, 'catalog'), (PROPOSAL, 'proposal')):
        pin_matches(p, review[key])
    return review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'copy'))
    parser.add_argument('--review', type=Path)
    parser.add_argument('--review-sha256')
    args = parser.parse_args()
    catalog, proposal = validate_catalog()
    if args.action == 'check':
        require(args.review is None and args.review_sha256 is None, 'check takes no approval operand')
        print(json.dumps({'passed': True, 'historical_failure_only': True, 'member_count': catalog['member_count'],
                          'total_bytes': catalog['total_bytes'], 'canonical_writes': 0, 'qualification_passed': False}, sort_keys=True))
        return
    require(args.review is not None and args.review_sha256 is not None, 'copy requires exact explicit root review')
    reviewed(args.review, args.review_sha256)
    require(not DEST.exists() and DEST.parent.is_dir() and all(not p.is_symlink() for p in (DEST.parent, *DEST.parent.parents)),
            'destination must be absent under real existing canonical parent')
    historical_guards()
    DEST.mkdir()
    copied = []
    for row in catalog['members']:
        target = DEST / row['destination']
        target.parent.mkdir(parents=True, exist_ok=True)
        data = screened(Path(row['source']))
        require(digest_bytes(data) == row['sha256'] and len(data) == row['bytes'], 'source changed before copy')
        with target.open('xb') as stream:
            stream.write(data)
        require(target.read_bytes() == data, 'copied bytes differ')
        copied.append(row)
    for source, relative in ((CATALOG, 'selected-members.json'), (PROPOSAL, 'proposal.json'), (args.review, 'root-review.json')):
        data = source.read_bytes()
        with (DEST / relative).open('xb') as stream:
            stream.write(data)
    validate_catalog()
    reviewed(args.review, args.review_sha256)
    final = {'schema': 'ariadna-failed-full03-historical-retention-v1', 'complete': True,
             'qualification_passed': False, 'physical_execution_authorized': False,
             'catalog': descriptor(CATALOG), 'proposal': descriptor(PROPOSAL), 'root_review': descriptor(args.review),
             'copied_members': copied, 'unarchived_scope': proposal['unarchived_scope'],
             'external_dependencies': proposal['external_dependencies'], 'self_excluded': True}
    with (DEST / 'retention-manifest.json').open('x') as stream:
        stream.write(json.dumps(final, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'complete': True, 'historical_failure_only': True, 'qualification_passed': False,
                      'destination': str(DEST), 'retention_manifest': descriptor(DEST / 'retention-manifest.json')}, sort_keys=True))


if __name__ == '__main__':
    main()
