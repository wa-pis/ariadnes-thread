"""One saved-only incremental raw check; never dispatch or consume a claim."""
from importlib.abc import MetaPathFinder
from pathlib import Path
import datetime
import hashlib
import json
import os
import resource
import sys
import time

ROOT = Path('/Users/agrudin/ariadna/e46-recovery-20261228/science-01')
RUN = ROOT / 'run'
REPO = Path('/Users/agrudin/dev/my/ariadna')
PRIOR_PIN = '247b6c7e70cd2ba8aa5667f725fb7fd54385b1d28556046f16f182556bebf26d'
SCIENCE = {'tudatpy', 'spiceypy', 'numpy', 'scipy'}
READ_ONLY = True

class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in SCIENCE:
            raise AssertionError('saved-only check attempted science import: ' + fullname)

def read_only_hook(event, args):
    if not READ_ONLY:
        return
    if event == 'open':
        mode, flags = args[1:3]
        assert not (isinstance(mode, str) and any(c in mode for c in 'wax+'))
        assert not (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
    assert event not in {'subprocess.Popen', 'os.system', 'os.fork', 'os.forkpty',
        'os.exec', 'os.posix_spawn', 'os.spawn', 'os.kill', 'os.killpg', 'fcntl.flock',
        'fcntl.lockf', 'os.mkdir', 'os.remove', 'os.rmdir', 'os.rename', 'os.link',
        'os.symlink', 'os.chmod', 'os.chown', 'os.truncate', 'os.utime'}
    assert not event.startswith('socket.')

assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert not SCIENCE.intersection(n.split('.')[0] for n in sys.modules)
sys.meta_path.insert(0, ForbidScience())
sys.addaudithook(read_only_hook)
from space_nav.research_e41 import continuation_entry as entry
from space_nav.research_e41.continuation_store import FullObservations
from space_nav.research_e41.storage import files
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e38.evidence import verify_context
from space_nav.research_native_epoch import ignition_audit
from space_nav.research_native_epoch.ladder_entry import bridge

start, cpu = time.monotonic(), time.process_time()
started = datetime.datetime.now(datetime.timezone.utc).isoformat()
assert file_sha256(ROOT / 'current-status-02.json') == PRIOR_PIN
prior = read(ROOT / 'current-status-02.json')
for descriptor in prior['files']:
    path = Path(descriptor['path'])
    assert path.stat().st_size == descriptor['bytes'] and file_sha256(path) == descriptor['sha256']
check = read(ROOT / 'prefix-check-02-result.json')
assert check['child_exit_code'] == check['observer_exit_code'] == 0
assert check['claims_unchanged'] is True and check['errors'] == []
verdict_text = (ROOT / 'prefix-check-02.stdout').read_text()
verdict, stop = json.JSONDecoder().raw_decode(verdict_text)
assert verdict_text[stop:].strip() == 'scientific-imports:0'
assert verdict['prefix_valid'] is True and verdict['committed_events'] == 5
assert verdict['summary']['accepted_steps'] == 4
assert (verdict['summary']['last_t2'], verdict['summary']['last_t3']) == ('case-00000006', 'case-00000007')
request, base, q = (read(RUN / name) for name in ('request.json', 'base.json', 'qualification.json'))
assert file_sha256(RUN / 'qualification.json') == request['qualification_sha256'] == check['qualification_sha256']
assert digest(base) == read(RUN / 'observations/case-00000006/observation.json')['exact_context_sha256']
assert base['manifest']['head'] == request['qualified_head'] == check['qualified_head']
assert {k: base['manifest'][k] for k in ('sources', 'runtime')} == q['inputs']
assert entry.NativeBoundary.inputs(REPO) == q['inputs']
assert request['stage'] == 'E46.3' and request['baseline_sha256'] == entry.BASELINE_SHA256
assert request['execution_protocol'] == q['execution_protocol'] == entry.recovery.PROTOCOL
assert request['recovery_parent_qualification_sha256'] == q['recovery_parent_qualification_sha256'] == entry.recovery.PARENT_Q
claims = Path('/Users/agrudin/ariadna/e46-state/claims')
claim_paths = [Path(p) for p in check['claims_after']['run_claims']]
claim_before = {str(p): p.read_bytes() for p in claim_paths}
assert all(hashlib.sha256(claim_before[p]).hexdigest() == check['claims_after']['run_claims'][p]['sha256'] for p in claim_before)
audit_claim = claims / (request['qualification_sha256'] + '-audit.claim')
assert not audit_claim.exists()
event_pins = {p.name: file_sha256(p) for p in sorted((RUN / 'events').glob('event-*.json'))}
assert list(event_pins) == [f'event-{i:08d}.json' for i in range(5)]
refs = [f'case-{i:08d}' for i in range(17, 18)]
assert all((RUN / 'observations' / ref / 'observation.json').is_file() for ref in refs)
before = {}
for ref in refs:
    folder = RUN / 'observations' / ref
    case, row = read(folder / 'case.json'), read(folder / 'observation.json')
    assert case['role'] == row['role'] == 'T2' and case['frozen'] is None
    assert row['status'] == 'complete' and row['forward_source'] is None
    assert row['attempted_arcs'] == 4399 and row['reused_native_arcs'] == 0
    assert not (folder / 'left-reuse.json').exists()
    before[ref] = files(folder)
print(json.dumps({'phase': 'selected-fixed-complete-probes', 'utc': started, 'refs': refs}), flush=True)
boundary = entry.NativeBoundary()
bundle = boundary.saved(REPO)
reviewed = entry.reviewed_sources(REPO, q['source_review'], q['source_compatibility'])
assert request['source_compatibility'] == reviewed
authority = bridge(q['terminal_bridge'], bundle)
assert request['terminal_bridge_sha256'] == authority['canonical_record_sha256']
verify_context(base, bundle['original_base']['saved'], request['qualification_sha256'])
ignition_audit.admit(base, bundle, reviewed)
archive = boundary.archive(REPO)
assert archive.sha256 == q['archive_sha256']
store = FullObservations(RUN, bundle, base, archive, None, repo=REPO,
    invocation=request, bridge=authority, baseline_rows={}, baseline_report={}, allow_incomplete_tail=True)
observations = []
anchor = read(RUN / 'observations/case-00000006/observation.json')
for ref in refs:
    row = store.checked(ref, read(store.path(ref) / 'case.json')['raw_hex'], 'T2', None)
    assert encode(row) == (store.path(ref) / 'observation.json').read_bytes()
    observations.append({'ref': ref, 'marker_sha256': before[ref]['observation.json'],
        'case_tree_sha256': digest(before[ref]), 'case_tree_files': len(before[ref]),
        'role': row['role'], 'status': row['status'], 'attempted_arcs': row['attempted_arcs'],
        'reused_native_arcs': row['reused_native_arcs'], 'residual': row['residual'],
        'cutoff_reserve_kg': row['cutoff_reserve_kg'], 'seam_pass': row['seam_pass'],
        'native_audit': row['native_audit'], 'delta_vs_accepted_T2_case6': {
            'position_m': row['residual']['position_m'] - anchor['residual']['position_m'],
            'speed_m_s': row['residual']['speed_m_s'] - anchor['residual']['speed_m_s'],
            'cutoff_reserve_kg': row['cutoff_reserve_kg'] - anchor['cutoff_reserve_kg']}})
    print(json.dumps({'phase': 'probe-raw-verified', 'ref': ref}), flush=True)
assert store.evidence(refs) == {f'observations/{ref}/{name}': pin for ref, pins in before.items() for name, pin in pins.items()}
assert {p.name: file_sha256(p) for p in sorted((RUN / 'events').glob('event-*.json'))} == event_pins
assert entry.NativeBoundary.inputs(REPO) == q['inputs']
assert all(p.read_bytes() == claim_before[str(p)] for p in claim_paths) and not audit_claim.exists()
assert not SCIENCE.intersection(n.split('.')[0] for n in sys.modules)
result = {'schema': 'ariadna-e46-incremental-probe-check-v1', 'started_utc': started,
    'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'passed': True,
    'inherited_verified_status_sha256': PRIOR_PIN, 'inherited_last_state_sha256': verdict['last_state_sha256'],
    'qualification_sha256': request['qualification_sha256'], 'qualified_head': request['qualified_head'],
    'script_sha256': file_sha256(Path(__file__)), 'scientific_imports': 0, 'claims_unchanged': True,
    'audit_claim_consumed': False, 'retained_science_dispatched': False,
    'selected_case_trees_unchanged': True, 'committed_events_unchanged': True,
    'verified_probes': observations, 'elapsed_s': time.monotonic()-start, 'cpu_s': time.process_time()-cpu,
    'maximum_resident_set_size_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    'scope': 'Only selected completed original T2 raw probes; inherited committed-state proof from check02; no refreshed model, new accepted pair, T3 agreement, closure or resume claim.',
    'physical_validation': False, 'target_closure': False, 'refresh_committed': False}
READ_ONLY = False
entry.recovery.durable_write(ROOT / 'probe-check-06-result.json', result)
print(json.dumps({'phase': 'passed', 'refs': refs, 'scientific_imports': 0, 'claims_unchanged': True}), flush=True)
