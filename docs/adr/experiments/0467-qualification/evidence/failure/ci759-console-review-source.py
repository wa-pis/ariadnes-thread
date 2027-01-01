"""Static source and the one saved log only; no project execution or GET."""
import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
R = Path('/Users/agrudin/dev/my/ariadna')
L = B / 'ci759-portable-running-log-observation-01'
O = B / 'ci759-console-tail-source-review-01'

def pin(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def write(name, value):
    with (O / name).open('x') as output:
        json.dump(value, output, indent=2, sort_keys=True)
        output.write('\n')

raw = (L / 'job-log-01.stdout').read_bytes()
assert hashlib.sha256(raw).hexdigest() == '433cc1ada682ab6d0c1f8734fc83fe9198376e3543b323c690b1022bf5a7c6f5'
snapshot = json.loads((B / 'ci759-live-analysis-01/artifact/snapshot.before.json').read_bytes())
assert snapshot['head'] == '0b47656641fd924956f07073c8f34a38424b8657'
source_names = ['tests/test_r1_oem_reader.py', 'docs/adr/experiments/0124-oem-reader.py',
                'scripts/ci_runner.py', 'scripts/ci_report.py', 'scripts/ci_common.py',
                'tests/test_ci_observability.py', '.github/workflows/ci.yml']
sources = []
for name in source_names:
    row = pin(R / name)
    assert row['sha256'] == snapshot['files'][name], name
    row['relative_path'] = name
    row['matches_actual_ci759_head_snapshot'] = True
    sources.append(row)
lines = raw.decode('utf-8').splitlines()
batches = []
current = None
for number, line in enumerate(lines, 1):
    match = re.match(r'(\S+Z) CI console part (\d+)/(\d+): (.*)', line)
    if not match:
        continue
    timestamp, ordinal, total, payload = match.groups()
    ordinal, total = int(ordinal), int(total)
    if ordinal == 1:
        current = {'first_line': number, 'parts_declared': total, 'parts': []}
        batches.append(current)
    assert current is not None and current['parts_declared'] == total
    current['parts'].append((number, ordinal, timestamp, payload))
safe = []
for batch in batches:
    parts = batch['parts']
    assert [part[1] for part in parts] == list(range(1, len(parts) + 1))
    payload = ''.join(part[3] for part in parts)
    complete = len(parts) == batch['parts_declared']
    decoded = json.loads(payload) if complete else None
    if complete:
        assert type(decoded) is str
    safe.append({'first_line': batch['first_line'], 'parts_declared': batch['parts_declared'],
        'parts_observed': len(parts), 'ordinals_contiguous': True,
        'first_timestamp': parts[0][2], 'last_timestamp': parts[-1][2], 'complete': complete,
        'json_decodable_complete_record': True if complete else None,
        'observed_encoded_payload_chars': len(payload),
        'observed_payload_sha256': hashlib.sha256(payload.encode()).hexdigest(),
        'decoded_record_chars': len(decoded) if decoded is not None else None})
assert len(safe) == 9 and all(item['complete'] for item in safe[:-1])
tail = batches[-1]
joined = ''.join(part[3] for part in tail['parts'])
assert len(tail['parts']) == 852 and tail['parts_declared'] == 993
assert {len(part[3]) for part in tail['parts']} == {4032}
assert joined.startswith('"tests/test_r1_oem_reader.py::test_file_limits_and_truncation[')
first, separator, second = joined[1:].partition(' CI start: ')
assert separator and len(first) == 2_000_063
base = 'tests/test_r1_oem_reader.py::test_file_limits_and_truncation'
assert first.startswith(base + '[') and first.endswith(']')
parameter = first[len(base) + 1:-1]
assert len(parameter) == 2_000_001 and set(parameter) == {'X'}
assert second.startswith(base + '[')
expected_encoded_chars = 2 * len(first) + len(' CI start: ') + len(' \n') + 3
assert (expected_encoded_chars + 4031) // 4032 == 993

def clock_seconds(value):
    hour, minute, seconds = value.split('T')[1].removesuffix('Z').split(':')
    return Decimal(hour) * 3600 + Decimal(minute) * 60 + Decimal(seconds)

span = clock_seconds(tail['parts'][-1][2]) - clock_seconds(tail['parts'][0][2])
assert span == Decimal('24.6704646')
mtime = (L / 'job-log-01.stdout').stat().st_mtime_ns
local_mtime = datetime.datetime.fromtimestamp(mtime / 1e9, datetime.timezone.utc).isoformat()
write('fragment-batches.json', {'batches': safe, 'tail': {
    'complete_first_nodeid_sha256': hashlib.sha256(first.encode()).hexdigest(),
    'complete_first_nodeid_chars': len(first), 'parameter_kind': 'ASCII X',
    'parameter_chars': len(parameter), 'test_base': base,
    'nodeid_base_occurrences_observed': joined.count(base),
    'CI_start_occurrences': joined.count('CI start:'), 'observed_X_chars': joined.count('X'),
    'expected_parts_consistent_with_source_format': 993,
    'expected_encoded_record_chars_from_source_format': expected_encoded_chars,
    'expected_missing_parts': 141, 'observed_log_timestamp_span_s': str(span),
    'observed_span_is_not_exclusive_function_runtime': True,
    'raw_response_ends_with_LF': raw.endswith(b'\n')}})
report = {
    'schema': 'ariadna-ci759-console-tail-source-review-v1',
    'recorded_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'status': 'STATIC_SOURCE_AND_ONE_SAVED_RESPONSE_ONLY',
    'run_id': 52989392437, 'job_id': 164067880874, 'head': snapshot['head'],
    'original_log': pin(L / 'job-log-01.stdout'),
    'original_official_get_process': pin(L / 'job-log-01.process.json'),
    'prior_observation': pin(L / 'report-02.json'),
    'local_capture_final_stdout_mtime_utc': local_mtime,
    'local_mtime_limit': 'Filesystem metadata after the single GET, not a GitHub HTTP/server timestamp.',
    'sources': sources,
    'facts': [
        'tests/test_r1_oem_reader.py:116-120 passes bX*2000001 without explicit short parameter IDs; the test expects ValueError.',
        '0124-oem-reader.py:77-80 rejects length greater than 2000000 before ASCII decoding and parsing. The huge text is the node ID, not reader diagnostic output.',
        'The complete first node ID is present in the saved prefix: 2000063 characters, containing 2000001 X characters. It is repeated by the pytest -vv prefix and ci_report CI start label.',
        'ci_runner.py:68-86 JSON-encodes each long original line once and emits 4032-character payload chunks, flushing each. The approximately 4 MB doubled node-ID record is consistent with the declared 993 parts.',
        'The previous eight batches are complete and JSON-decodable. The tail has consecutive parts 1-852 of 993, each observed payload 4032 characters; the last physical line has LF. The final JSON record cannot be reconstructed because 141 parts are unavailable in this response.'
    ],
    'source_order_and_buffering': [
        'ci_report.py:24-36 writes, flushes and closes the structured start event before writing/flushing its CI start console label. logstart runs before setup; this record does not establish entry into the test body.',
        'ci_runner.py:104-115 reads a full text line from the child pipe, redacts it, writes/flushes the separate stream, then acquires the shared lock, writes/flushes the combined stream and calls console_write.',
        'This orders complete local artifact-line writes before the console batch. It is source reasoning, not fresh observation of pending CI759 artifact files or fsync/HTTP publication proof.',
        'Each synchronous console part is flushed while the reader holds the shared stdout/stderr lock. Slow stdout consumption could stop that reader draining its pipe; the other reader can flush its separate line but then wait for the lock. Child output could encounter pipe backpressure. No intrinsic lock cycle or exclusive cost is demonstrated.',
        'Python flush does not guarantee immediate availability via the GitHub job-log API. This repository does not implement that remote publication boundary, so its timing cannot be derived from this source.'
    ],
    'observed_tail_timestamp_span_s': str(span),
    'limits': [
        '24.6704646 seconds is the interval between assigned log timestamps on observed parts, not a function/CPU timer or the whole test time.',
        'An incomplete encoded batch in this response does not establish malformed actual output or prove that unobserved parts were never emitted.',
        'No observation separates delayed server visibility, append/upload/transport behavior or a blocked producer. The 19:34 tail versus later local capture gap remains unexplained.',
        'Enormous node-ID output and flush/lock work are concrete possible I/O/performance contributions, not an established CI-duration cause, hang or deadlock.',
        'No final test/job/aggregate success or failure is inferred. The existing watcher owns that verdict.'
    ],
    'existing_regression_source': 'tests/test_ci_observability.py:908-938 checks two-megabyte node-ID fragment round-trip and physical line limits. Source read only; no test ran.',
    'independent_source_sanity_check': 'A second agent independently confirmed the exact ordering/backpressure caveats and that the source does not establish the snapshot-lag cause.',
    'actions': {'additional_gets': 0, 'polling': 0, 'project_or_test_imports': 0,
        'tests_or_benchmarks': 0, 'native_or_physical_work': 0, 'canonical_writes': 0,
        'claims_changes': 0, 'unrelated_continued_source_script_access': False}
}
for row in sources:
    assert pin(Path(row['path']))['sha256'] == row['sha256']
write('report.json', report)
with (O / 'report.md').open('x') as output:
    output.write('Source and saved bytes explain the volume: an unlabelled 2,000,001-byte X parameter becomes a 2,000,063-character pytest node ID. The verbose pytest prefix and CI start hook duplicate it into an approximately 4 MB line. The OEM reader itself is specified to reject this input at its first length check.\n\nThe wrapper JSON-encodes the line and synchronously emits 4032-character payload parts, flushing each. Consecutive parts 1-852 of 993 span 24.6704646 seconds in assigned log timestamps; 141 parts are unavailable in this one response. Its last physical line has LF; the previous eight batches decode correctly. This is an incomplete captured batch, not proof of malformed actual output or a deadlock.\n\nSource orders structured-event and separate/combined artifact flushes before the console batch. The shared reader lock and per-part flushing permit I/O backpressure, but no retained profiler measures its cost. Python flush does not establish when GitHub exposes text through its API. The 19:34 tail versus later local capture gap therefore remains unexplained. No stop, retry or final verdict follows.\n\nSeven source files match the actual CI759-head snapshot. No new GET, project/test import, test, benchmark, native work, canonical change, claim or unrelated continued-source script access occurred.\n')
print(json.dumps({'report': pin(O / 'report.json'), 'sources_verified': len(sources),
    'tail_parts': '852/993', 'timestamp_span_s': str(span),
    'full_first_nodeid_chars': len(first), 'local_capture_stdout_mtime_utc': local_mtime,
    'snapshot_lag_cause': 'UNKNOWN'}, sort_keys=True))
