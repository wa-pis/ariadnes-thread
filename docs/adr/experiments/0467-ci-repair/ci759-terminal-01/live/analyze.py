"""One-off read-only comparison of the two official retained live artifacts."""
import collections
import csv
import datetime
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import xml.etree.ElementTree as ET
import zipfile

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
O = B / 'ci759-live-analysis-01'
P = B / 'ci758-live-analysis-01'
HEAD = '0b47656641fd924956f07073c8f34a38424b8657'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pin(path):
    data = path.read_bytes()
    return {'path': str(path), 'bytes': len(data), 'sha256': sha(data)}

def load(path):
    return json.loads(path.read_bytes())

def write(name, value):
    with (O / name).open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')

request = load(O / 'request.json')
for row in request['existing_inputs']:
    assert pin(Path(row['path'])) == row
old_report = load(P / 'report.json')
old_manifest = load(P / 'archive-manifest.json')
assert sha((P / 'artifact-archive-01.stdout').read_bytes()) == old_manifest['archive_sha256']
for row in old_manifest['members']:
    assert pin(P / 'artifact' / row['path'])['sha256'] == row['sha256']
    assert (P / 'artifact' / row['path']).stat().st_size == row['bytes']
metadata = load(O / 'artifacts-metadata-01.stdout')
artifacts = [row for row in metadata['artifacts'] if row['name'] == 'validation-live-52989392437-1']
assert len(artifacts) == 1
artifact = artifacts[0]
assert artifact['workflow_run']['head_sha'] == HEAD and artifact['workflow_run']['id'] == 52989392437
assert not artifact['expired']
archive = O / 'artifact-archive-01.stdout'
assert pin(archive)['sha256'] == artifact['digest'].removeprefix('sha256:')
assert archive.stat().st_size == artifact['size_in_bytes']
job = load(O / 'job-metadata-01.stdout')
assert (job['id'], job['run_id'], job['head_sha'], job['status'], job['conclusion']) == (164067880349, 52989392437, HEAD, 'completed', 'success')
for stem in ['artifacts-metadata-01', 'artifact-archive-01', 'job-metadata-01']:
    process = load(O / (stem + '.process.json'))
    assert process['raw_wait_status'] == 0 and process['returncode'] == 0
    assert sha((O / (stem + '.stdout')).read_bytes()) == process['stdout_sha256']
    assert (O / (stem + '.stderr')).read_bytes() == b''
root = O / 'artifact'
root.mkdir(exist_ok=False)
members = []
with zipfile.ZipFile(archive) as source:
    names = source.namelist()
    assert len(set(names)) == len(names)
    for info in source.infolist():
        path = PurePosixPath(info.filename)
        assert path.parts and not path.is_absolute() and '..' not in path.parts
        assert '\\' not in info.filename and not info.is_dir()
        mode = info.external_attr >> 16
        assert not stat.S_ISLNK(mode)
        assert stat.S_IFMT(mode) in (0, stat.S_IFREG)
        data = source.read(info)
        dest = root.joinpath(*path.parts)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as stream:
            stream.write(data)
        assert dest.read_bytes() == data
        members.append({'path': info.filename, 'bytes': len(data), 'sha256': sha(data)})
write('archive-manifest.json', {'archive': pin(archive), 'artifact_metadata': artifact, 'member_count': len(members), 'member_bytes': sum(r['bytes'] for r in members), 'members': members, 'safe_relative_regular_files_only': True, 'all_extracted_bytes_rehashed': True})

def analyze(directory):
    result = load(directory / 'result.json')
    verified = load(directory / 'verified.json')
    summary = load(directory / 'pytest/summary.json')
    wrapper = load(directory / 'pytest.result.json')
    before = load(directory / 'snapshot.before.json')
    after = load(directory / 'snapshot.after.json')
    env = load(directory / 'environment.json')
    lock = load(directory / 'environment-verified.json')
    ordered = summary['selected']
    assert ordered == (directory / 'pytest/nodeids.txt').read_text().splitlines()
    assert ordered == (directory / 'collect-live.after/nodeids.txt').read_text().splitlines()
    assert ordered == (directory / 'live.after').read_text().splitlines()
    assert result == verified and result['success'] is True and result['lane'] == 'live'
    assert all(result['checks'].values())
    assert before == after and before['head'] == result['head'] == env['head']
    assert summary['complete'] and summary['exitstatus'] == 0 and not summary['incomplete'] and not summary['collection_errors']
    assert wrapper['returncode'] == 0 and len(ordered) == 532 and len(set(ordered)) == 532
    reports = summary['reports']
    assert set(ordered) == set(reports)
    tree = ET.fromstring((directory / 'junit.xml').read_bytes())
    suites = list(tree.iter('testsuite'))
    cases = list(tree.iter('testcase'))
    assert len(cases) == 532 and len(suites) == 1
    status_rows = []
    skip_rows = []
    for node in ordered:
        phases = reports[node]
        if 'skipped' in phases.values():
            status_rows.append({'nodeid': node, 'outcome': 'skipped', 'phases': phases})
        else:
            assert phases == {'call': 'passed', 'setup': 'passed', 'teardown': 'passed'}
            status_rows.append({'nodeid': node, 'outcome': 'passed', 'phases': phases})
    junit_order = []
    for case in cases:
        cls = case.attrib['classname'].split('.')
        candidates = [node for node in ordered if node.split('::')[0].removesuffix('.py').replace('/', '.') == case.attrib['classname'] and node.split('::', 1)[1] == case.attrib['name']]
        if not candidates:
            candidates = [node for node in ordered if (node.split('::')[0].removesuffix('.py').replace('/', '.') + '.' + '.'.join(node.split('::')[1:-1])) == case.attrib['classname'] and node.split('::')[-1] == case.attrib['name']]
        assert len(candidates) == 1, case.attrib
        node = candidates[0]
        junit_order.append(node)
        skipped = case.find('skipped')
        if skipped is not None:
            skip_rows.append({'nodeid': node, 'reason': skipped.attrib.get('message', ''), 'type': skipped.attrib.get('type')})
        assert case.find('failure') is None and case.find('error') is None
    assert junit_order == ordered
    counts = collections.Counter(row['outcome'] for row in status_rows)
    assert counts == {'passed': 484, 'skipped': 48}
    assert int(suites[0].attrib['skipped']) == len(skip_rows) == 48
    assert int(suites[0].attrib['failures']) == int(suites[0].attrib['errors']) == 0
    assert {row['nodeid'] for row in skip_rows} == {row['nodeid'] for row in status_rows if row['outcome'] == 'skipped'}
    match = re.search(r'(\d+) passed, (\d+) skipped, (\d+) deselected.*?in ([0-9.]+)s', (directory / 'pytest.stdout').read_text())
    assert match and tuple(map(int, match.groups()[:3])) == (484, 48, 12898)
    source_map = {path: digest for path, digest in before['files'].items() if path.startswith('src/')}
    assert len(source_map) == 184
    return {'head': result['head'], 'counts': {'selected': 532, 'passed': 484, 'skipped': 48, 'deselected': 12898, 'junit_errors': 0, 'junit_failures': 0}, 'pytest_summary_elapsed_s': float(match.group(4)), 'junit_suite_elapsed_s': float(suites[0].attrib['time']), 'pytest_wrapper_elapsed_s': wrapper['elapsed_s'], 'snapshot_file_count': len(before['files']), 'snapshot_before_after_equal': True, 'snapshot_sha256': pin(directory / 'snapshot.before.json')['sha256'], 'source_count': 184, 'source_map': source_map, 'environment': {k: env[k] for k in ['architecture', 'executable', 'head', 'platform', 'python']}, 'lock': {k: lock[k] for k in ['lock_sha256', 'packages', 'platform', 'package_payload_hashes_recorded', 'raw_inventory_matches']}, 'resources': wrapper['resources'], 'ordered': ordered, 'status_rows': status_rows, 'skips': skip_rows, 'skip_reasons': dict(collections.Counter(row['reason'] for row in skip_rows)), 'inventories': result['collections']}

old = analyze(P / 'artifact')
new = analyze(root)
assert new['head'] == HEAD and old['head'] == '6f523137e440defc64d8fa38eab77f4c5bedfa34'
same_order = old['ordered'] == new['ordered']
same_status = old['status_rows'] == new['status_rows']
same_skips = old['skips'] == new['skips']
same_source = old['source_map'] == new['source_map']
assert same_order and same_status and same_skips and same_source
write('ordered-node-comparison.json', {'same_ordered_live_nodes': same_order, 'same_ordered_phase_outcomes': same_status, 'same_skipped_nodes_and_reasons': same_skips, 'ordered_nodes': new['ordered'], 'outcomes': new['status_rows'], 'skips': new['skips']})
resource_rows = []
for family in ['self', 'reaped_children']:
    old_interval = old['resources']['process']['interval'][family]
    new_interval = new['resources']['process']['interval'][family]
    assert set(old_interval) == set(new_interval)
    for name in sorted(old_interval):
        resource_rows.append({'scope': 'process.interval.'+family, 'counter': name, 'ci758': old_interval[name], 'ci759': new_interval[name], 'difference_ci759_minus_ci758': new_interval[name]-old_interval[name]})
    for phase in ['before', 'after']:
        a = old['resources']['process']['lifetime_maxrss_bytes'][family][phase]
        b = new['resources']['process']['lifetime_maxrss_bytes'][family][phase]
        resource_rows.append({'scope': 'process.lifetime_maxrss_bytes.'+family, 'counter': phase, 'ci758': a, 'ci759': b, 'difference_ci759_minus_ci758': b-a})
for name in ['pytest_summary_elapsed_s', 'junit_suite_elapsed_s', 'pytest_wrapper_elapsed_s']:
    resource_rows.append({'scope': 'elapsed', 'counter': name, 'ci758': old[name], 'ci759': new[name], 'difference_ci759_minus_ci758': new[name]-old[name]})
for name in sorted(set(old['resources']['host']['cgroup_cpu_stat_delta']) & set(new['resources']['host']['cgroup_cpu_stat_delta'])):
    a = old['resources']['host']['cgroup_cpu_stat_delta'][name]
    b = new['resources']['host']['cgroup_cpu_stat_delta'][name]
    resource_rows.append({'scope': 'host.cgroup_cpu_stat_delta_not_exclusive', 'counter': name, 'ci758': a, 'ci759': b, 'difference_ci759_minus_ci758': b-a})
with (O / 'resource-comparison.csv').open('x', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=['scope', 'counter', 'ci758', 'ci759', 'difference_ci759_minus_ci758'])
    writer.writeheader()
    writer.writerows(resource_rows)
write('resource-comparison.json', {'rows': resource_rows, 'limits': new['resources']['process']['limits'] + new['resources']['host']['limits'], 'causal_speedup_or_hardware_claim': False})

def host_facts(data):
    result = {}
    for phase in ['before', 'after']:
        host = data['resources']['host'][phase]
        files = host['files']
        result[phase] = {'affinity_cpus': host['affinity_cpus'], 'logical_cpus': host['logical_cpus'], 'cpu_models': sorted(set(re.findall(r'model name\s*:\s*(.+)', files.get('/proc/cpuinfo', '')))), 'thread_environment': host['thread_environment'], 'cpu_max': {k:v for k,v in files.items() if k.endswith('/cpu.max')}, 'memory_events': {k:v for k,v in files.items() if k.endswith('/memory.events')}, 'recorded_at_utc': host['recorded_at_utc']}
    return result

def compact(data):
    return {k:v for k,v in data.items() if k not in ['source_map', 'ordered', 'status_rows', 'skips', 'resources']}

cpu = {}
for name, data in [('ci758',old),('ci759',new)]:
    proc = data['resources']['process']
    cpu[name] = {family: sum(proc['interval'][family][key] for key in ['user_cpu_s','system_cpu_s']) for family in ['self','reaped_children']}
report = {'schema': 'ariadna-ci759-live-official-artifact-analysis-v1', 'recorded_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'head': HEAD, 'run_id': 52989392437, 'run_attempt':1, 'job_id':164067880349, 'job_status':job['status'], 'job_conclusion':job['conclusion'], 'job_url':job['html_url'], 'official_artifact_id':artifact['id'], 'official_digest_verified':True, 'archive':pin(archive), 'ci758':compact(old), 'ci759':compact(new), 'comparison': {'same_ordered_532_live_nodes':same_order, 'same_all_532_phase_outcomes':same_status, 'same_48_skipped_node_ids_and_reasons':same_skips, 'same_184_source_file_pins':same_source, 'source_sha256_from_verified_ci758_report':old_report['ci758']['source_sha256'], 'same_environment_lock':old['lock']==new['lock'], 'process_interval_cpu_s':cpu, 'wrapper_elapsed_difference_s':new['pytest_wrapper_elapsed_s']-old['pytest_wrapper_elapsed_s'], 'host_facts':{'ci758':host_facts(old),'ci759':host_facts(new)}, 'interpretation':'Observed elapsed and like-named OS counters on two hosted executions; no causal speedup, optimizer efficacy, hardware, cache, storage or BLAS explanation established.'}, 'ci758_inputs':request['existing_inputs'], 'old_68_members_rehashed':len(old_manifest['members']), 'new_member_count':len(members), 'local_capture_resources':'Each GET process receipt records local gh client wait/CPU/RSS, separately from hosted pytest process resources.', 'resource_limits':new['resources']['process']['limits']+new['resources']['host']['limits'], 'overall_four_job_ci_verdict':None, 'remaining_gate':'Live lane only. Portable and the aggregate are not queried or asserted here; the existing watcher owns overall CI.', 'canonical_changes':0, 'claims_changes':0, 'scientific_or_test_execution':False}
write('report.json', report)
text = f'''CI759 live only: official job164067880349 completed successfully at HEAD{HEAD}.

Official artifact {artifact['id']} SHA256 {pin(archive)['sha256']} matches GitHub's published digest; all{len(members)} regular relative members were extracted and rehashed. CI758's original ZIP and all{len(old_manifest['members'])} retained members were rehashed before comparison.

Both runs select the same ordered532 nodes and have identical per-node phase outcomes:484 passed,48 skipped, zero failures/errors,12898 deselected. All48 skipped node IDs and reasons match. The184 source-file pins and389-package lock match.

Like-named resource scopes:
- pytest stdout elapsed: CI758 {old['pytest_summary_elapsed_s']}s; CI759 {new['pytest_summary_elapsed_s']}s.
- pytest wrapper elapsed: CI758 {old['pytest_wrapper_elapsed_s']}s; CI759 {new['pytest_wrapper_elapsed_s']}s.
- reaped-child interval CPU: CI758 {cpu['ci758']['reaped_children']}s; CI759 {cpu['ci759']['reaped_children']}s.
- reaped-child lifetime max RSS after: CI758 {old['resources']['process']['lifetime_maxrss_bytes']['reaped_children']['after']}B; CI759 {new['resources']['process']['lifetime_maxrss_bytes']['reaped_children']['after']}B.

Full matching counter names/values/differences are in resource-comparison.csv/JSON. RSS is process-lifetime high-water, not an interval peak or sum. Reaped-child CPU excludes still-running children; host/cgroup values are not exclusive test costs. This pair does not establish a causal speedup or a runner/BLAS/cache explanation.

Portable and aggregate completion are not asserted. No tests, native/scientific work, claims, workflow reruns or canonical mutations were performed by this analysis.
'''
with (O / 'report.md').open('x') as stream:
    stream.write(text)
print(json.dumps({'report':pin(O/'report.json'), 'live_counts':new['counts'], 'same_ordered_nodes':same_order,'same_outcomes_and_skip_reasons':same_status and same_skips,'pytest_wrapper_elapsed_s':new['pytest_wrapper_elapsed_s'],'reaped_child_interval_cpu_s':cpu['ci759']['reaped_children'],'overall_ci_verdict':None},sort_keys=True))
