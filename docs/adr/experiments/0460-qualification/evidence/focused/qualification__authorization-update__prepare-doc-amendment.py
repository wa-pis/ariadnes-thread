"""Prepare, never apply, authorization-only post-freeze documentation changes."""
from pathlib import Path
import difflib
import hashlib
import json

REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = Path(__file__).resolve().parent
AUTH = '0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'
LINK = 'docs/adr/experiments/0460/authorization-update/user-request.txt'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


changes = {
    'CURRENT_STATE.md': [(
        'Next: finish seeded physical cold entry, freeze the tree, run full qualification, publish verified implementation and present a concrete first experiment for separate confirmation BEFORE any retained E47 integration. Original E46/claims stay untouched; no intermediate approval is required.',
        'Next: complete the frozen full qualification, publish/verify the implementation and fresh Q, run native preflight, then launch E47 under the [explicit full-campaign authorization](' + LINK + ') without another approval prompt. Continue qualified iterations/validation until scientific result or an objective blocker; the first pair is a durable checkpoint, not campaign completion. Preserve original E46/claims and every physical gate.'
    )],
    'openspec/ROADMAP.md': [(
        'Full frozen portable/live/native/cold qualification precedes a concrete first\nexperiment; its first retained integration needs separate user confirmation.\nMission, vehicle, seven controls, physics and gates remain. M3 stays open;\nno arbitrary quotas or automation.',
        'Full frozen portable/live/native/cold qualification, published/remote-verified\nsource/Q and scientific preflight precede the concrete first integration. The\n[explicit full-campaign authorization](../' + LINK + ')\nrequires autonomous launch and continued qualified iterations without another\napproval prompt or arbitrary iteration/refresh/time quotas. The first pair is\na durable checkpoint; any successor needs a correctly admitted new episode.\nMission, vehicle, seven controls, physics and gates remain; M3 stays open and\nold periodic automation stays paused.'
    )],
    'docs/adr/0460-constrain-closure-aware-trajectory-corrections.md': [(
        'pair are checked before baseline aliases are admitted. A separate pinned\nconfirmation is mandatory before the first new run claim or retained integration.',
        'pair are checked before baseline aliases are admitted. A concrete pinned\nruntime confirmation remains mandatory before the first new run claim or\nretained integration. It may be derived directly from the user\'s later explicit\nfull-campaign authorization (request SHA256 `' + AUTH + '`;\n[retained request](experiments/0460/authorization-update/user-request.txt));\nit does not require another user reply. Q remains an immutable pre-execution\nqualification receipt with `retained_executed=false`.'
    ), (
        'runtime proof in Q and a concrete launch plan in the later separate confirmation,',
        'runtime proof in Q and a concrete launch plan in the runtime confirmation,'
    ), (
        'That stop defines the requested first experiment, not an arbitrary campaign quota.\nIt cannot claim actual unreset orbit closure; that unchanged gate remains required',
        'That stop is the first source\'s durable checkpoint, not termination of the\nnewly authorized full campaign. Independently check the pair, classify rejection\nor model defects and continue through the next correctly qualified episode;\nnever replay the consumed first claim or bypass missing successor admission.\nNo arbitrary iteration/refresh/time quota is introduced. The checkpoint cannot\nclaim actual unreset orbit closure; that unchanged gate remains required'
    ), (
        'criteria, exact-reuse compatibility and measured/conditional cost. Obtain the\nuser\'s separately reserved confirmation at that point. Preparation and testing\ncontinue autonomously; this decision grants no launch or consumed E46 retry.',
        'criteria, exact-reuse compatibility and measured/conditional cost. The later\nexplicit full-campaign user request supersedes the earlier reserved approval\nstep: after successful qualification/publication/preflight, derive the exact\nQ/proposal/launch-plan binding and launch without asking again. Continue until\na scientific result or objective blocker under the unchanged physical scope.\nOrdinary algorithm fixes/validation remain authorized but require appropriate\nfresh qualification before changed execution. Old E46 claims/receipts remain\nconsumed and immutable; no periodic schedule or automatic retry is enabled.'
    )],
    'openspec/changes/refine-physical-trajectory/proposal.md': [(
        'saved-matrix, cold-entry, portable/live and strict qualification before presenting\nthe first concrete retained physical proposal for separately reserved user\nconfirmation. No E46 restart, consumed-claim reuse, arbitrary quota or automation.',
        'saved-matrix, cold-entry, portable/live and strict qualification before\npublishing/remote-verifying the first source/Q and scientific preflight. The\n[explicit full-campaign authorization](../../../' + LINK + ')\nauthorizes immediate physical launch and subsequent qualified iterations\nwithout another approval prompt. A first-pair checkpoint, rejection, elapsed\ntime or lack of a new message SHALL NOT alone end the campaign. No E46 restart,\nconsumed-claim reuse, arbitrary quota or old periodic automation.'
    )],
    'openspec/changes/refine-physical-trajectory/design.md': [(
        'separate confirmation; validate actual ownership before any retained claim.',
        'runtime confirmation derived from the explicit full-campaign user request;\nvalidate actual ownership before any retained claim. The exact confirmation\nfile remains an executable binding, not another approval request.'
    ), (
        'center for separate user confirmation. The authenticated case6 speed is still\n47.48 m/s; missing near8.262-billion-m raw data cannot be reconstructed from norms.\nNo changed physics/gates, E46 restart, research quota, automation or later milestone.',
        'center and retain the user authorization source SHA256 `' + AUTH + '`.\nAfter passed qualification, published/verified source/Q and scientific preflight,\nlaunch without another user prompt. The qualified first-pair stop is a durable\ncheckpoint: audit it, select the next qualified proposal or minimum validation,\nand continue the campaign until a scientific result or objective blocker.\nCurrent first-source seed/entry accepts only the original E46 parent and one\nfrozen candidate; later accepted E47 state needs a distinct qualified successor\nbridge with preserved parent identity, current accepted model/radius and empty\nnew native cache. Preserve the immutable first source/Q for its later audits.\nDo not bypass consumed claims or call an unimplemented successor ready.\nThe authenticated case6 speed is still47.48 m/s; missing near8.262-billion-m raw\ndata cannot be reconstructed from norms. No changed physics/gates, E46 restart,\narbitrary iteration/refresh/time quota, old periodic automation or later milestone.'
    )],
    'openspec/changes/refine-physical-trajectory/tasks.md': [(
        'Present completed qualification/proposal and obtain the user\'s separately reserved confirmation before any new retained E47 integration; no arbitrary research quotas or automation.',
        'Publish/remote-verify completed qualification/proposal, check runtime/SPICE, disk, nonconflicting owner, permanent custody and scientific preflight, then derive a concrete pinned confirmation/launch plan from the explicit full-campaign authorization and launch without another user prompt. Verify exact native ownership and retain the first T2/conditional T3/audit checkpoint; no arbitrary research quotas or old periodic automation.\n- [ ] E47.7: automatically continue from each independently checked accepted E47 pair/model/radius through correctly qualified distinct episodes, minimal validation or necessary algorithm correction; preserve prior source/Q/raw evidence and consumed rights. Verify accepted/surrogate/validation-required successor admission, exact source/runtime lineage, no old cache/claim reuse, independent cold replay and the full source-change qualification required by the actual implementation. Stop the campaign only for authenticated final unreset result or a demonstrated objective scientific/technical blocker, never solely at the first pair, a single rejection, elapsed time or lack of another user message.'
    )],
    'openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md': [(
        '### Requirement: Qualify E47 on the maintained durable physical path before a reserved first experiment',
        '### Requirement: Qualify E47 on the maintained durable physical path before autonomous execution'
    ), (
        '- **THEN** exact authenticated-center controls, fine/coarse predicted SI effects and uncertainty, numerical certificate, original acceptance criteria, static physical plan, exact saved-reuse compatibility, resource estimate and independent verification SHALL be presented for the user\'s separately reserved confirmation before any new retained physical E47 integration.\n- **AND** preparation SHALL continue autonomously without arbitrary research quotas or automation; actual full T2/conditional independent T3, seam/profile10 m /1e-4 m/s /1e-6 kg and final actual unreset orbit1000 m /0.01 m/s SHALL remain unchanged, with M3/task3.9 and physical validation open until their own gates pass.',
        '- **THEN** exact authenticated-center controls, fine/coarse predicted SI effects and uncertainty, numerical certificate, original acceptance criteria, static physical plan, exact saved-reuse compatibility, resource estimate and independent verification SHALL be retained; passed qualification, published/remote-verified source/Q, runtime/SPICE, permanent storage, disk, nonconflicting owner and scientific preflight SHALL precede native dispatch.\n- **AND** the later explicit full-campaign user request SHA256 `' + AUTH + '` SHALL authorize the concrete pinned runtime confirmation and launch plan without another user reply. The pre-execution Q SHALL remain immutable and SHALL NOT falsely claim retained execution. Actual full T2/conditional independent T3, seam/profile10 m /1e-4 m/s /1e-6 kg and final actual unreset orbit1000 m /0.01 m/s SHALL remain unchanged, with M3/task3.9 and physical validation open until their own gates pass.'
    ), (
        '- **WHEN** the separately confirmed first E47 retained experiment is launched',
        '- **WHEN** the explicitly authorized first E47 retained experiment is launched with its exact runtime confirmation'
    ), (
        '### Requirement: Preserve interrupted continuation without replaying consumed authority',
        '### Requirement: Continue the authorized E47 campaign beyond a first-pair checkpoint\n\nE47 SHALL execute and monitor successive scientifically admitted work under the\nexplicit full-campaign authorization until a scientific result or objective blocker.\nIt SHALL preserve each source/Q/raw identity, independent audit and consumed right.\n\n#### Scenario: Continue after a completed or rejected candidate\n\n- **WHEN** the first pair or a later proposal completes or is rejected\n- **THEN** independently check the retained result, classify actual/predicted progress and model validity, and continue with the qualified next candidate, cheapest justified validation or appropriately requalified correction without asking the user again.\n- **AND** a first-pair stop event, single rejection, accepted correction, new ADR, elapsed time, calendar day or lack of a new user message SHALL NOT alone end the campaign; no arbitrary iteration, refresh or time quota SHALL be introduced.\n\n#### Scenario: Preserve identity when changing an executable episode\n\n- **WHEN** continuation needs a changed source, different accepted-center seed or model-validation recipe\n- **THEN** preserve the previous qualified source/Q and exact raw context for independent replay, qualify the actual maintained successor entry and its source/runtime/seed lineage, acquire only a distinct correctly admitted new execution right, and retain all failures.\n- **AND** broad user authorization SHALL NOT substitute for qualification, reuse a consumed claim, promote an orphan observation or relabel an old native prefix under new physics/context.\n\n#### Scenario: Finish only at a scientific result or objective blocker\n\n- **WHEN** numerical seam closure is obtained or further work appears blocked\n- **THEN** require the unchanged independent T3/profile and actual unreset orbit gates for a result, or retain concrete reproducible scientific/technical evidence of the unresolved blocker after the qualified checks and alternatives; no local failure SHALL prove global trajectory infeasibility.\n- **AND** update/publish the factual resource and convergence record without interrupting active computation solely for reporting; old periodic automation SHALL remain paused.\n\n### Requirement: Preserve interrupted continuation without replaying consumed authority'
    )],
}

before = json.loads((OUT.parent / 'before.json').read_bytes())
assert sha((OUT / 'user-request.txt').read_bytes()) == AUTH
patch, files = [], {}
for name, replacements in changes.items():
    path = REPO / name
    raw = path.read_bytes()
    assert before['files'][name]['sha256'] == sha(raw), name
    original = raw.decode()
    updated = original
    for old, new in replacements:
        assert updated.count(old) == 1, (name, old)
        updated = updated.replace(old, new)
    patch.extend(difflib.unified_diff(original.splitlines(True), updated.splitlines(True),
        fromfile='a/' + name, tofile='b/' + name))
    files[name] = {'frozen_before_sha256': sha(raw), 'proposed_after_sha256': sha(updated.encode()),
        'source_file_changed_in_checkout': False}
target = OUT / 'post-freeze-documentation.patch'
assert not target.exists()
target.write_text(''.join(patch))
manifest = {'schema': 'ariadna-e47-post-freeze-authorization-doc-amendment-v1',
    'authorization_sha256': AUTH, 'prospective_request_link': LINK,
    'frozen_base_head': before['head'], 'files': files,
    'patch': {'path': str(target), 'sha256': sha(target.read_bytes())},
    'applied': False, 'checkout_writes': 0, 'strict_openspec_run': False,
    'after_freeze_steps': ['Root verifies complete Make exit and exact frozen verdict.',
        'Retain request/receipt under the prospective repository evidence path.',
        'Apply/reconcile the authorization-only prose with actual qualification status.',
        'Check links/diff and run strict OpenSpec; these prose changes do not modify the qualified181 production sources.',
        'Publish/verify new Q and run scientific preflight, derive exact runtime confirmation from the existing explicit authorization, then launch first T2.',
        'Audit the first checkpoint and continue qualified successor work without another user prompt.'],
    'scope_limit': 'This patch changes authorization and states campaign requirements; it does not claim a continuous successor entry is already implemented/qualified.'}
dest = OUT / 'documentation-amendment.json'
assert not dest.exists()
dest.write_bytes((json.dumps(manifest, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii'))
print(json.dumps({'patch': manifest['patch'], 'manifest_sha256': sha(dest.read_bytes()),
    'checkout_writes': 0, 'applied': False}, indent=2))
