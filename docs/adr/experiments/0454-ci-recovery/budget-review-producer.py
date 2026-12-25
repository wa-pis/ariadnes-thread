"""Reproduce the read-only operational CI budget review from retained reports."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


REPO = Path('/Users/agrudin/dev/my/ariadna')
OUTPUT = Path('/private/tmp/e45-integration-ci-budget-review-post-push-v1.json')
EVENTS = Path('/private/tmp/e45-integration-ci-artifact-portable/pytest/events.jsonl')
BASE = Path('/private/tmp/ariadna-ci-recovery-20261223')
PRIOR = Path('/private/tmp/e45-integration-ci-budget-review.json')


def identity(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}


def main() -> None:
    selected: list[str] = []
    starts: list[str] = []
    completed: set[str] = set()
    reported_calls: set[str] = set()
    totals: Counter[str] = Counter()
    phases: Counter[str] = Counter()
    module_calls: Counter[str] = Counter()
    failures: list[dict[str, object]] = []
    final_reports: list[dict[str, object]] = []
    for line in EVENTS.open(encoding='utf-8'):
        row = json.loads(line)
        if row.get('event') == 'collection':
            assert not selected
            selected = row['nodeids']
        elif row.get('event') == 'start':
            starts.append(row['nodeid'])
        elif row.get('event') == 'report':
            node = row['nodeid']
            totals[node.split('::', 1)[0]] += row['duration_s']
            phases[row['outcome']] += 1
            if row['phase'] == 'call':
                reported_calls.add(node)
                module_calls[node.split('::', 1)[0]] += 1
            if row['phase'] == 'teardown':
                completed.add(node)
            if row['outcome'] == 'failed':
                failures.append(row)
            final_reports.append(row)
    assert len(selected) == len(set(selected))
    remaining = set(selected) - completed
    partial_seconds = sum(totals.values())
    references: list[dict[str, object]] = []
    for name in ('full-65f4', 'full-c73e'):
        directory = BASE / name / 'portable'
        junit = directory / 'junit.xml'
        cases = ET.parse(junit).findall('.//testcase')
        remainder = Decimal(0)
        prefix = Decimal(0)
        all_times = Decimal(0)
        matched_remaining: list[dict[str, str]] = []
        absent: list[str] = []
        for case in cases:
            node = case.attrib['classname'].replace('.', '/') + '.py::' + case.attrib['name']
            elapsed = Decimal(case.attrib.get('time', '0'))
            all_times += elapsed
            if node in remaining:
                remainder += elapsed
                matched_remaining.append({'nodeid': node, 'junit_time_s': str(elapsed)})
            elif node in completed:
                prefix += elapsed
            else:
                absent.append(node)
        matching = json.dumps(matched_remaining, sort_keys=True, separators=(',', ':')).encode()
        manifest_path = OUTPUT.with_name('e45-integration-ci-budget-post-push-v1-' + name + '-remaining.json')
        with manifest_path.open('xb') as stream:
            stream.write(json.dumps(matched_remaining, indent=2, sort_keys=True).encode() + b'\n')
        environment = json.loads((directory / 'environment.json').read_bytes())
        result = json.loads((directory / 'result.json').read_bytes())
        references.append({
            'reference': name,
            'head': environment['head'],
            'platform': environment['platform'],
            'reported_complete_success': result['success'],
            'reported_lane_elapsed_s': result['elapsed_s'],
            'junit_case_count': len(cases),
            'all_junit_time_s_exact_decimal': str(all_times),
            'matched_completed_junit_time_s_exact_decimal': str(prefix),
            'matched_remaining_junit_time_s_exact_decimal': str(remainder),
            'matched_remaining_junit_time_minutes': float(remainder / Decimal(60)),
            'matched_remaining_count': len(matched_remaining),
            'unmatched_current_remaining_count': len(remaining) - len(matched_remaining),
            'historical_nodes_outside_current_completed_or_remaining': absent,
            'conditional_current_partial_plus_historical_remainder_min':
                (partial_seconds + float(remainder)) / 60,
            'matching_node_manifest': identity(manifest_path),
            'matching_nodes_canonical_json_sha256': hashlib.sha256(matching).hexdigest(),
            'sources': {part: identity(directory / part) for part in
                        ('junit.xml', 'environment.json', 'result.json', 'pytest.result.json')},
        })
    source_lines = {
        'scripts/ci_runner.py': {'snapshot': [143, 155], 'completion_gates_and_lane': [234, 271]},
        '.github/workflows/ci.yml': {'portable_matrix': [80, 84], 'live_matrix': [85, 87],
                                      'step_timeout': [132, 135]},
        'tests/test_ci_observability.py': {'budget_assertion': [441, 451]},
        'tests/test_native_ignition_entry.py': {'template_copy_scope': [133, 143],
                                               'per_test_pack_copy': [175, 179],
                                               'independent_failure_cancel_audits': [237, 270]},
        'tests/ignition_entry_data.py': {'full_manufactured_pack': [285, 395]},
        'src/space_nav/research_orbit_campaign.py': {'synthetic_source_only_freeze': [27, 33],
                                                   'retained_git_freeze': [34, 41]},
        'src/space_nav/research_continuous_cli.py': {'full_checkout_freeze': [90, 102]},
        'CONTRIBUTING.md': {'infrastructure_verification': [81, 93]},
    }
    report = {
        'schema': 'ariadna-e45-integration-ci-budget-review-v2',
        'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
        'reviewer': 'independent child agent /root/ci_timeout_source_review',
        'scope': 'Read-only operational CI budget review; saved report generation only.',
        'repository_head_at_report_generation': subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
        'prior_prospective_review_preserved': identity(PRIOR),
        'reproducer': identity(Path(__file__)),
        'partial_report': {
            'source': identity(EVENTS), 'selected_node_count': len(selected),
            'started_node_count': len(starts), 'completed_teardown_node_count': len(completed),
            'reported_call_count': len(reported_calls), 'remaining_node_count': len(remaining),
            'phase_outcomes': dict(phases), 'reported_phase_sum_s': partial_seconds,
            'reported_phase_sum_min': partial_seconds / 60,
            'slowest_modules': [{'module': module, 'reported_phase_sum_s': seconds,
                                 'reported_phase_sum_min': seconds / 60,
                                 'reported_calls': module_calls[module]}
                                for module, seconds in totals.most_common(10)],
            'failed_reports': failures,
            'last_started_nodes': starts[-3:], 'last_report_records': final_reports[-6:],
        },
        'method': {
            'partial': 'Sum duration_s for every flushed report event (setup/call/teardown); no inferred duration for the interrupted call.',
            'completed': 'A current node is complete only if its teardown report exists; remaining=current collection minus those nodes.',
            'reference_mapping': 'Convert each historical JUnit classname dots to slashes, append .py:: and testcase name; retain its time iff that exact nodeid is in current remaining.',
            'reference_sum': 'Add matching JUnit time attributes as Decimal seconds. JUnit time includes the phases recorded by that historical run.',
            'projection': 'Current flushed phase sum plus historical matching remainder. It combines different executable revisions/runners and is conditional engineering context, not a measured final completion, bound or scientific claim.',
            'unmatched_nodes': 'Unmatched historical/current node counts are explicit; no duration is invented for new or unmatched nodes.',
        },
        'historical_remaining_references': references,
        'findings': [
            'The partial 149.2074-minute flushed phase sum is dominated by test_native_ignition_entry.py at 67.509 minutes, not by padded-chain checkout hashing.',
            'The padded old-to-padded-to-padded chain completed setup/call/teardown successfully; cancellation occurred during the next padded cold invocation.',
            'Hypothesis that new multi-GB retained archives cause repeated whole-checkout hashing in these E45/padded fixtures is not supported by source or timings. E45 templates copy src plus two collectors, and the synthetic padded campaign freeze hashes only declared source_sha256 paths.',
            'The continuous supervisor hashes all checkout files on invocation, but its complete module accounts for only 5.269 minutes in this partial run; CI runner whole-checkout snapshots occur only before/after the lane.',
            'Historical matching remainder sums are 38.1965 and 49.8083 minutes, yielding conditional approximately 187–199-minute totals. They are not a measured current final duration or upper bound.',
            'No caching optimization is recommended: independent current pack authentication, mutation and cold-audit assertions are deliberately exercised. Sharding changes report/collection semantics and has larger scope than operational timeout configuration.',
        ],
        'recommended_operational_caps_minutes': {
            'portable_step': 300, 'portable_job': 330,
            'live_step_unchanged': 60, 'live_job_unchanged': 90,
            'optional_exact_make_step_unchanged': 180,
            'optional_quality_job_unchanged': 210,
            'selection': '300/330 is conservative operational headroom of approximately 50% over the 199-minute conditional estimate; 240/270 would have approximately 20%, but no smaller setting is demonstrably safe from the incomplete data.',
        },
        'minimal_change_and_verification': {
            'changed_configuration': 'Only portable pytest_minutes, portable job_minutes and matching static expectation/comment; separate test-only exact-prefix-refusal correction addresses the real platform digest failure.',
            'focused_required': 'Run the entire tests/test_ci_observability.py module, as CONTRIBUTING requires, plus appropriate focused admission test checks, Ruff/static YAML/diff checks.',
            'final_required': 'Require genuine full portable/live CI on the exact final commit with complete selected node inventories, JUnit, frozen snapshots and explicit all-job success.',
            'preserved': 'All 164 production source pins, native collectors, runtime/Q/native evidence, native inputs, test selection, scientific deadlines/tolerances, installed dependency pins and completion gates remain unchanged.',
            'prior_local_receipt_scope': 'Existing successful Mac full03/native/Q proves its recorded unchanged executable and runtime inventory; it is not relabeled as an exact whole-checkout test of subsequent YAML/test edits.',
        },
        'code_references_at_report_generation': {
            name: {'identity': identity(REPO / name), 'lines': lines}
            for name, lines in source_lines.items()
        },
        'reviewer_actions': {'repository_edits': False, 'tests': False,
                             'native_or_science': False, 'spice': False,
                             'raw_archive_scans': False,
                             'saved_review_and_reproduction_artifacts_only': True},
        'E45_3_started': False, 'physical_validation': False, 'target_closure': False,
    }
    with OUTPUT.open('xb') as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True).encode() + b'\n')
    print(json.dumps({'report': identity(OUTPUT), 'references': [
        {k: item[k] for k in ('reference', 'matched_remaining_count',
                              'matched_remaining_junit_time_s_exact_decimal',
                              'conditional_current_partial_plus_historical_remainder_min')}
        for item in references]}, sort_keys=True))


if __name__ == '__main__':
    main()
