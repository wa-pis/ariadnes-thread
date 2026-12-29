"""Read-only frozen E47 API review; external outputs, no dispatch or claims."""
from importlib.abc import MetaPathFinder
import hashlib
import json
import os
from pathlib import Path
import sys

class NoScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            raise AssertionError('Review attempted scientific import: ' + fullname)

sys.meta_path.insert(0, NoScience())
os.environ['GIT_OPTIONAL_LOCKS'] = '0'
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e47 import native_entry as entry
from space_nav.research_e41 import continuation_entry as legacy

repo = Path('/Users/agrudin/dev/my/ariadna')
root = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
out = root / 'qualification'
before_path = out / 'before.json'
before = json.loads(before_path.read_bytes())
boundary = entry.NativeBoundary()
bundle = boundary.saved(repo)
inventory = entry.inventory(repo, boundary, bundle)
current = inventory['inputs']['sources']
previous = json.loads((repo / entry.PRIOR_Q).read_bytes())['inputs']['sources']
compatibility = inventory['source_compatibility']
unchanged = {name: pin for name, pin in previous.items() if current.get(name) == pin}
assert len(current) == 181 and len(previous) == 171 and len(unchanged) == 170
assert len(compatibility['new']) == 10
assert set(compatibility['changed_from_E46']) == {'src/space_nav/research_e41/continuation.py'}
assert current == inventory['proposal_sources']
assert digest(current) == '5cf7123d737fd45e293f722a1b57cba6349876753cfeefbee50239e09565569e'
for collection in (current, inventory['collector_source_sha256'], inventory['dynamic_collector_source_sha256']):
    for name, pin in collection.items():
        assert file_sha256(repo / name) == before['files'][name]['sha256'] == pin, name
try:
    legacy.compatibility(repo, current, bundle)
except ValueError as error:
    assert str(error) == 'E37: E46 undeclared executable change', str(error)
    historical_refusal = str(error)
else:
    raise AssertionError('Historical E46 source guard accepted prospective E47 code')

def descriptor(path):
    assert path.is_file() and not any(p.is_symlink() for p in (path, *path.parents))
    return {'path': str(path), 'sha256': file_sha256(path)}

independent_path = out / 'custody-independent-final-review.json'
independent = json.loads(independent_path.read_bytes())
assert independent['source_count'] == 181 and independent['new_sources_sha256'] == digest(current)
assert independent['passed'] is True and independent['material_new_issues_found'] == []
assert file_sha256(independent_path) == '6d90ecac06499b43411bd539b0187ebfb0a69ddd812b5e656eb263ed7f18f7b5'
cold_path = root / 'optimization/cold-final-03/result.json'
cold = json.loads(cold_path.read_bytes())
assert cold['passed'] is True and cold['sources_before'] == cold['sources_after'] == current
assert cold['physical_integrations'] == cold['claims_consumed'] == 0
lifecycle_path = root / 'lifecycle/qualified-03/proof.json'
assert file_sha256(lifecycle_path) == 'da880cffe15f27b6d593c2ff1f97d4dece2d05fbc0ef99b6dffd7fa5cdff42a4'
scientific_imports = sorted(name for name in sys.modules if name.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'})
assert scientific_imports == []
inventory_path = out / 'inventory-final.json'
review_path = out / 'source-api-review.json'
assert not inventory_path.exists() and not review_path.exists()
with inventory_path.open('xb') as stream:
    stream.write(encode(inventory))
review = {
    'schema': 'ariadna-e47-source-api-review-v1',
    'compatibility': compatibility,
    'reviewed': True,
    'passed': True,
    'physical_helpers_settings_and_gates_unchanged': True,
    'numerical_policy_change_explicit': True,
    'reviewer': 'model collaborating agent; final byte/API review with disclosed authorship overlap and separate custody countersign',
    'review_author_overlap': [
        'src/space_nav/research_e47/model.py',
        'src/space_nav/research_e47/native_entry.py',
        'src/space_nav/research_e47/owner.py',
        'associated model/native-entry tests and earlier ADR0460/OpenSpec documentation'
    ],
    'independent_scope': 'This reviewer did not author seed.py, optimization.py, trust.py, policy.py, one_shot.py or the shared continuation.py hooks. The separate custody reviewer independently reviewed owner/native-entry/controller/trust, discloses seed/test authorship, and relies on root seed review. This is collaborating-agent review, not unaffiliated certification.',
    'independent_countersign': descriptor(independent_path),
    'source_inventory': descriptor(inventory_path),
    'source_count': len(current),
    'new_sources_sha256': digest(current),
    'prior_source_count': len(previous),
    'unchanged_prior_source_count': len(unchanged),
    'unchanged_prior_sources_sha256': digest(unchanged),
    'changed_prior_sources': compatibility['changed_from_E46'],
    'new_sources': compatibility['new'],
    'all_source_and_collector_bytes_match_full_before': True,
    'measured_dirty_worktree_base_head': before['head'],
    'source_identity_provenance': 'Exact frozen working-tree bytes; base HEAD is historical provenance and does not claim the E47 implementation was committed there.',
    'prior_qualification': descriptor(repo / entry.PRIOR_Q),
    'historical_E46_guard': {'accepted_current_E47_sources': False, 'observed_refusal': historical_refusal, 'production_whitelist_widened': False},
    'reviewed_api_contracts': [
        {'api': 'research_e41.continuation.drive/audit optional policy', 'result': 'PASS', 'evidence': 'Default None retains legacy model, prediction, radius2, unresolved-H guard, update and trust branches. E47 hooks select the prospective numerical recipe, share the physical store and native control path, and mirror every event in replay.'},
        {'api': 'research_e47.model.observed/accepted_update/propose_update/audit', 'result': 'PASS', 'evidence': 'Endpoint L support0,1,2,5 and R support2,3,4,5,6; residual L-R. Observed29 complete rows and actual left/right words remain operands. Physical arrival position is never zeroed. Supported Broyden defects, column drift against original observed anchor, rank resolution, reason list and targeted validation plan are reconstructible with saved spectra. Rejected learning keeps the accepted physical baseline and stops before automatic full refresh.'},
        {'api': 'research_e47.optimization.solve/audit_prediction', 'result': 'PASS', 'evidence': 'Two-open-block useful constraints and symmetric fine/coarse closed-block caps are checked for the seven-control trust box and physical control domain. Exact Fraction primal feasibility and nonnegative dual witness/gap certify only the convex affine surrogate. Complete solver return ledger and arithmetic operands are independently replayed without SciPy.'},
        {'api': 'research_e47.trust.step_result/transition and policy', 'result': 'PASS', 'evidence': 'Calls unchanged numerics.step_result for physical acceptance; raw eligibility, mass, cutoff reserve, block progress, profile/pair/native and later unreset-confirmation gates remain. Measured forecast error and conditional nonlinearity classification are explicitly empirical. Validation refusal cannot silently trigger29 new observations.'},
        {'api': 'research_e47.seed.review_inputs/open_seed/initial', 'result': 'PASS', 'evidence': 'Read-only original E46 parent keeps original Q/base/request/bridge and authentic raw rows. Prefix and exact observed case6/7 seed are pinned; normalized physical contexts and runtime/forces must be identical while only reviewed source/Q metadata differ. New store center/anchor match seed, fixed epochs0/2/4 remain exact. Fresh trials use inherited FullObservations and empty new caches. Original partial37 and cross-context forward reuse are excluded.'},
        {'api': 'research_e47.native_entry.inventory/receipt/authorize', 'result': 'PASS', 'evidence': 'Fresh E47 Q binds all181 source bytes, installed runtime/resources, maintained collector bytes, reviewed exact compatibility, checked parent prefix/seed/review, terminal bridge, proposal and both unchanged real raw fixed/dynamic qualification auditors. Run requires clean pushed dev and exact committed Q bytes. Historical E46 authority remains separate and read-only.'},
        {'api': 'research_e47.native_entry.confirmation/ownership_expected/main', 'result': 'PASS', 'evidence': 'Separate canonical confirmation binds exact fresh Q/proposal and concrete plan descriptor. Actual raw ownership facts are admitted before recovery.active_run, run-root creation or permanent claim. Missing confirmation/plan, foreground app ownership, changed argv/birth/coalitions/plist, schedules or restart configuration refuse before those effects.'},
        {'api': 'research_e47.owner.qualification/collect/admit/audit', 'result': 'PASS', 'evidence': 'Common pure admission validates raw libproc parentPID1, birth, executable, exact worker/observer argv, both coalition identities, app separation, launchctl PID/path/argv, whole fixed plist, observer-start and helper/plan pins. Q proof replays six artificial episodes: app quit/relaunch, SIGTERM cancellation, SIGKILL worker/observer deaths, active/consumed refusal; raw status/signal/claim/cleanup descriptors are checked. Concrete plan carries fresh actual app birth; Q historical app PID need not remain alive. Cold replay uses saved context and re-pinned runtime bytes.'},
        {'api': 'research_e47.one_shot.observe', 'result': 'PASS', 'evidence': 'Maintained exact pinned helper is manually kickstarted once after idle bootstrap; KeepAlive=false, RunAtLoad=false, LaunchOnlyOnce=true, AbandonProcessGroup=false, no triggers/schedule. One child shares job ownership; wait4 raw status and resource/hash receipts are durable/exclusive. Explicit cancellation records and forwards SIGTERM; observer death leaves truthful receipt absence and launchd group cleanup. No retry path exists.'},
        {'api': 'research_e47.native_entry.frozen_proposal/_solver/_run/audit', 'result': 'PASS', 'evidence': 'Exact canonical model/baseline endpoints, source/runtime/domain/radius and independently admitted saved proposal are frozen. Shared physical controller receives a one-use solver. FirstExperimentPolicy stops durably after the single discriminating T2/conditionalT3 attempt; cold nonclaiming replay permits at most one matching attempt and authenticates archived ownership. No closure or physical-validation claim follows this stop.'},
        {'api': 'research_e47.__main__.static/propose/check', 'result': 'PASS', 'evidence': 'Saved input entry loads no ephemeris or native dispatcher; propose may use numerical packages only. Static/check and model/optimization audit use saved operands. Exact full source/runtime hashes remain required; measured HEAD must be a valid ancestor so documentation/Q publication does not create a self-hash cycle. All entry outputs explicitly deny retained execution authority and physical validation.'}
    ],
    'evidence': {
        'full_before': descriptor(before_path),
        'cold_saved_03': descriptor(cold_path),
        'real_seed_03': descriptor(root / 'qualification/real-seed-03/result.json'),
        'lifecycle_03': descriptor(lifecycle_path),
        'lifecycle_common_cold_audit': descriptor(root / 'lifecycle/qualified-03/cold-audit.json'),
        'native_owner_smoke': descriptor(root / 'native-owner-smoke/verdict.json'),
        'historical_default_parity': descriptor(root / 'custody/default-parity-02/comparison.json'),
        'review_producer': descriptor(Path(__file__))
    },
    'material_new_issues_found': [],
    'limits': [
        'Full Make is still running; this static review does not claim full-suite success or complete fresh Q qualification.',
        'No retained scientific integration, production claim, actual interactive Codex shutdown or automatic launch occurred in this review. Lifecycle quit/relaunch controls use a synthetic LaunchServices client; live admission checks coalition separation from a fresh actual interactive app identity.',
        'Darwin libproc/launchctl layout and exact runtime are qualified on this measured OS only; no general OS portability claim.',
        'Source hashes and observed process facts are operational evidence under a frozen local checkout, not adversarial executable attestation against a concurrent privileged writer.',
        'Fine/coarse/noise envelopes and nonlinear attribution are empirical screens, not a proof of nonlinear curvature or physical progress. Exact dual gap applies to the affine surrogate only; physical rank is unknown.',
        'Retained raw lifecycle plans/argv/plists preserve absolute original paths; standalone Git checkout is not a replacement for pinned external raw evidence custody.',
        'Separate explicit user confirmation of a concrete qualified proposal and manual launch plan remains required for the first actual retained experiment; later continuation/closure requires its own authorization and confirmation gates.'
    ],
    'scientific_imports': scientific_imports,
    'native_dispatches': 0,
    'physical_integrations': 0,
    'claims_consumed': 0,
    'checkout_writes': 0,
    'full_qualification_claimed': False,
    'retained_execution_authorized': False,
    'physical_validation': False
}
with review_path.open('xb') as stream:
    stream.write(encode(review))
assert inventory_path.read_bytes() == encode(inventory)
assert review_path.read_bytes() == encode(review)
entry.reviewed_sources(repo, descriptor(review_path), compatibility)
assert all(file_sha256(repo / name) == pin for name, pin in current.items())
print(json.dumps({'passed': True, 'inventory': descriptor(inventory_path), 'source_review': descriptor(review_path),
                  'source_count': len(current), 'source_sha256': digest(current), 'scientific_imports': scientific_imports,
                  'native_dispatches': 0, 'claims_consumed': 0, 'checkout_writes': 0}, sort_keys=True))
