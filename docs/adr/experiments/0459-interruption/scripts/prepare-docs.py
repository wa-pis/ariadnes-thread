"""Build reviewed documentation drafts from completed immutable proof."""
from pathlib import Path
import json
import re

ROOT = Path('/Users/agrudin/ariadna/e46-interruption-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
STAGE = ROOT / 'publication'
ADR = '0459-retain-coalition-terminated-recovery.md'
EVIDENCE = STAGE / 'docs/adr/experiments/0459-interruption'


def put(relative, text):
    original = text
    for old, new in (
        ('code0', 'code 0'), ('all171', 'all 171'), ('passed12,', 'passed 12,'),
        ('passes/53', 'passes / 53'), (' /53', ' / 53'), ('and532', 'and 532'),
        ('passes/no', 'passes / no'), (' /no', ' / no'), ('based at16', 'based at 16'),
        ('at9e74', 'at 9e74'), ('at16c64', 'at 16c64'), ('on published9e74', 'on published 9e74'),
        ('stayed179', 'stayed 179'), ('at08:', 'at 08:'), ('at2026-', 'at 2026-'),
        ('code0;', 'code 0;'), ('at most64', 'at most 64'), ('Its46', 'Its 46'),
        ('all677,', 'all 677,'), ('plus188', 'plus 188'), ('archive at', 'archive at'),
        ('contain the raw archive', 'contain the raw archive'), ('under60', 'under 60'),
        ('case6', 'case 6'), ('case7', 'case 7'), ('case37', 'case 37'),
        ('case 6/case 7', 'case 6 / case 7'), ('event3', 'event 3'), ('event5', 'event 5'),
        ('Events0', 'Events 0'), ('event 5 consumes\ncase6', 'event 5 consumes\ncase 6'),
        ('cases0', 'cases 0'), ('cases9', 'cases 9'), ('PID162', 'PID 162'),
        ('PID247', 'PID 247'), ('PID266', 'PID 266'), ('PID967', 'PID 967'),
        ('Wall', 'Wall'), (' / CPU', ' / CPU '), ('fullT2', 'full T2'),
        ('conditionalT3', 'conditional T3'), ('exit0', 'exit 0'),
    ):
        text = text.replace(old, new)
    text = re.sub(r'(?<=\d)(?=(?:kg|MiB|UTC|m/s|m|s)\b)', ' ', text)
    if relative not in ('docs/adr/' + ADR, 'CURRENT_STATE.md',
                         'docs/adr/experiments/0459-interruption/README.md'):
        text = original
    target = STAGE / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x') as stream:
        stream.write(text)


def replace_once(text, old, new):
    assert text.count(old) == 1, old[:100]
    return text.replace(old, new)


def main():
    result = json.loads((EVIDENCE / 'result.json').read_text())
    check = json.loads((EVIDENCE / 'final-prefix-result.json').read_text())
    custody = json.loads((EVIDENCE / 'custody-verification.json').read_text())
    assert result['prefix_valid'] and custody['complete']
    assert check['observer_exit_code'] == 0
    adr = f'''# 0459 — Retain the E46 recovery partial after application-coalition termination

Date: 2026-12-29 (Europe/Samara)
Decision status: accepted
Implementation: evidence preservation complete; lifecycle repair not implemented
Verification: saved-only prefix and independent custody checks passed; original process incomplete
Scope / milestone: E46 recovery interruption / M3
Base revision: `9e74fa07831fad3b283495308df186c7b9173f86`; production sources unchanged
Related OpenSpec: [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-preserve-interrupted-continuation-without-replaying-consumed-authority), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [roadmap](../../openspec/ROADMAP.md)
Supersedes / Superseded by: none; records the execution under [ADR0458](0458-preserve-interrupted-balanced-continuation.md)

## Context and constraints

The distinct qualified recovery from E45.4 ran at
`/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run`.
Both scientific PID16236 and observer PID16226 disappeared before any returned
process seal, final controller result or normal observer exit receipt.
The permanent raw package survives. This stage diagnoses the interruption and
preserves independently checked partial evidence; it performs no restart.

[Selected OS records](experiments/0459-interruption/host-forensics/process-kill-selected.log)
directly prove the immediate cause: at **2026-12-29 08:43:51.944 UTC**
(12:43:51.944 +04), macOS LaunchServices/Dock application-quit cleanup
successfully killed both PIDs as members of the ChatGPT/Codex application
coalition. The [launch evidence](experiments/0459-interruption/host-forensics/launch-and-exit-evidence.json)
maps the exact PIDs to this run. Application PID24757 exited with code0 at
08:43:49.078 UTC; PID26684 relaunched at08:44:04.834 UTC.

The supervisor used `start_new_session=True`, but POSIX session separation did
not remove these processes from the application coalition. Its result receipt
is written after `wait4`; killing it with the worker prevents normal receipt
publication. The [host findings](experiments/0459-interruption/host-forensics/findings.json)
preserve this source/OS evidence and its limits. The actor/reason for the app
quit and the numeric signal are unknown; the internal helper name and `hard=NO`
do not establish them. Boot time stayed1798451849. The nearby Jetsam record
identifies unrelated PID967; the disk-write diagnostic says `Action taken: none`.
Neither establishes an E46 resource-limit stop or scientific refusal.

The previous [qualification](experiments/0458-qualification/verification-index.json)
passed12,361 portable tests /53 historical skips and532 live tests /no skips.
It qualified the exact implementation based at16c64a2, published at9e74fa0,
with fresh Q `af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d`.
Those historical test results are preserved, not rerun or relabeled here.

## Options considered

- Restart the stopped tree or fabricate a returned seal: rejected; process
  death supplies neither unused authority nor a complete observation.
- Preserve the stopped package and replay committed decisions with the
  maintained nonclaiming checker: selected; it preserves measurable progress
  without changing the original process outcome.

## Decision and rationale

Use the maintained cold E46 **check** route through the unchanged scientific
import guard. Its prefix mode independently replays the complete raw evidence
and six committed decisions. Events0–4 consume cases0–8; the refresh consumes
case6 and28 probes9–36. All **37 complete observations (33T2 +4T3)** passed.
The prefix contains **four accepted corrections, one physical rejection and
one admitted observed-model refresh**. The refresh is not a fifth correction.

Last accepted observations, at the original SI/TDB-J2000/SSB/J2000 contract:

| Observation | Position residual, m | Speed residual, m/s | Cutoff reserve, kg |
| --- | ---: | ---: | ---: |
| T2 case6 | 8,918,743,382.35913 | 47.483507719436666 | 159.93371319725225 |
| T3 case7 | 8,918,743,383.945583 | 47.483507431943956 | 159.93371319725225 |

Case37 remains unconsumed:2,957 sealed forward index files, no completed
observation or reverse result. Five solver directories belong to committed
attempts; `attempt-00000006` is an unconsumed trailing solver return.
No orphan, refresh probe or unfinished physical work advances the center.

The [observation inventory](experiments/0459-interruption/observation-inventory.json)
records **109,987 attempted arcs and52,776 reused arc dependencies** in the
complete rows. Their sum162,763 counts dependency occurrences, not new native
calls. Partial file counts are separate. Final run CPU, peak memory, complete
wall time and total SPICE queries are unavailable because receipts were not
published. Verification timing has a separate measured scope.

Keep the original package and claims unchanged. A [lossless local archive](experiments/0459-interruption/custody.json)
at `/Users/agrudin/ariadna/e46-interruption-20261229/archive/` preserves
**677,745 files /19,197,909,813 bytes**, including every partial and solver
file. Its46 parts are at most64MiB; joined compressed bytes3,025,943,073,
SHA256 `19078102257534be40be5f34aeadf3abf4b6c4911896015f79968b20904ef4ce`.
All members passed readback; a separate strict final source-tree comparison
and joined-part rehash passed. The [complete member manifest](experiments/0459-interruption/members.jsonl.gz)
is published in Git, along with [selected metadata](experiments/0459-interruption/selected-metadata.json),
host evidence and check output. **Full native raw archive parts remain local,
outside Git**; Git alone cannot reconstruct them. This is not a separate-host
backup. No original scientific or historical evidence was overwritten.

## Consequences and revisit conditions

The prefix is valid; the original process remains interrupted and incomplete.
The result supplies no consumed-drive resume grant or final audit. The final
one-shot audit claim remains absent; both permanent run claims are unchanged.
M3/task3.9, actual unreset orbit closure, current physical rank, independent
physical validation and mission safety remain open.

Keep candidate d0004-t0001,2000/500kg, dates, engines/forces/kernels, seven
controls, ADR0457 objective, fullT2/conditionalT3, strict prediction/progress,
seam/profile10m /1e-4m/s /1e-6kg and final unreset1000m /.01m/s unchanged.
All171 production source pins still match Q; tests/dependencies and
`moon_to_mars.py` are unchanged. No new scientific run or periodic automation.

Before a future scientific episode, design and qualify lifecycle ownership
independent of the interactive application using artificial workers: app
quit/relaunch must preserve worker/observer operation, while explicit cancel,
worker/observer death and duplicates preserve truthful durable evidence and
consumed authority. This is a next operational design question, not an
implemented service or a change to scientific gates. Compatible partial reuse
needs a distinct reviewed execution contract; this record authorizes no resume.

## Evidence and verification

- [Prefix receipt](experiments/0459-interruption/final-prefix-result.json),
  [summary](experiments/0459-interruption/prefix-summary.json) and
  [lossless guarded stdout](experiments/0459-interruption/check-output.json):
  child/observer exit0; six events and37 complete observations replayed;
  case37 and solver attempt6 unconsumed; zero scientific imports/native calls
  or claim acquisition. Wall{check['elapsed_s']:.6f}s / CPU{check['cpu_s']:.6f}s,
  maximum RSS{check['maximum_resident_set_size_bytes']} bytes (Darwin `wait4`).
- [Independent custody verification](experiments/0459-interruption/custody-verification.json):
  exact final file/directory sets, all source bytes/SHA256 and ordered joined
  part hashes verified;171 production pins and two permanent claims unchanged;
  manifest and new directory entries synchronized. The full archive underwent
  member readback without extracting or changing source files.
- [Partial result](experiments/0459-interruption/result.json),
  [publication checks](experiments/0459-interruption/publication-checks.json)
  and [evidence index](experiments/0459-interruption/artifact-index.json)
  preserve scientific scope, hashes, links, diff and strict OpenSpec checks.
  Runtime pytest/live suites were not repeated for this documentation/evidence
  stage. A passing partial checker does not establish mission feasibility,
  physical accuracy, safe flight or process completion.
'''
    put('docs/adr/' + ADR, adr)
    put('CURRENT_STATE.md', f'''# Current State

Updated: 2026-12-29 (Europe/Samara). Keep under60 lines.

## Current: preserve verified interrupted E46 recovery; lifecycle design next

[ADR0459](docs/adr/{ADR}) records the qualified E45.4 recovery's partial result and proven stop cause. macOS Dock/LaunchServices killed scientific PID16236 and observer PID16226 with the ChatGPT/Codex application coalition at2026-12-29 08:43:51.944UTC. Separate POSIX sessions did not escape app lifecycle ownership. App-quit actor/reason and numeric signal remain unknown; no reboot or E46 resource-limit cause is established.
[Saved-only verification](docs/adr/experiments/0459-interruption/prefix-summary.json) replayed all six committed events and37 complete observations (33T2/4T3): four accepted corrections, one rejected T2 and one admitted observed-response refresh. Last accepted pair6/7: T2 position8,918,743,382.35913m /speed47.483507719436666m/s; T3 position8,918,743,383.945583m /speed47.483507431943956m/s; reserve159.93371319725225kg. This is a seam residual, not a completed Moon-to-Mars route.
Case37 has2,957 sealed forward indices and no complete observation/reverse result; solver attempt6 is unconsumed. Complete rows account109,987 newly attempted arcs /52,776 reused dependencies. No final controller/process/observer receipt exists; full run resources are unavailable. Original process remains interrupted, prefix valid, final audit unspent, no resume grant or closure.
[Custody](docs/adr/experiments/0459-interruption/custody-verification.json) verifies all677,745 files /19,197,909,813 bytes plus188 directories. Full original tree remains at `/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run`; lossless verified46-part archive at `/Users/agrudin/ariadna/e46-interruption-20261229/archive`. Git retains the full member manifest, selected metadata and proof; full native archive remains local, not backed up to a separate host by this publication.
Next: design/qualify application-independent lifecycle ownership on artificial workers, then establish any distinct compatible-reuse/execution contract. Do not restart this consumed tree or requeue old Q; no new scientific execution in this evidence-only stage. CI branch stays separate.

## Qualified source and unchanged scientific gates

[ADR0458](docs/adr/0458-preserve-interrupted-balanced-continuation.md) qualified durable custody and nonclaiming check on published9e74fa0. [Q](docs/adr/experiments/0458-qualification.json) SHA256 `af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d`:12,361 portable passes/53 historical skips and532 live/no skips; exact frozen source tree based at16c64a2. [Verification](docs/adr/experiments/0458-qualification/verification-index.json) preserves all failures and same-generation native fixtures. Runtime suites were not repeated for this documentation stage; all171 production pins and permanent claims remain unchanged.
Fixed d0004-t0001,2000/500kg, mission dates, engines/forces/kernels, seven controls, [ADR0457](docs/adr/0457-balance-proposal-blocks-with-strict-physical-gates.md) relative-block objective and original progress/prediction. FullT2/conditionalT3; seam/profile10m /1e-4m/s /1e-6kg; final actual unreset orbit1000m /.01m/s. M3/task3.9, target closure/current physical rank/physical validation/safety remain open.

## Earlier evidence remains immutable

[E45.4](docs/adr/experiments/0455-recovery-result/result.json) is the authenticated launch baseline: T2 position14,393,288,539.23319m /speed978.8658704565202m/s, reserve189.25153835915376kg. New checked partial controls do not receive automatic reuse authority.
The pre-reboot temporary E46 package remains unavailable. [ADR0458 inventory](docs/adr/experiments/0458-recovery-inventory.json) preserves surviving logs; reported312 observations/13 accepted corrections and position8,261,978,882.487957m lack original raw custody and cannot be promoted. Consumed0457 and0458 run rights remain permanent at `~/ariadna/e46-state/claims/`.
Foreground practical M3 only; periodic automation PAUSED. No arbitrary research quotas, UI/ML/later milestones or automatic restart.
''')
    relative = 'docs/adr/README.md'
    text = (REPO / relative).read_text()
    text = f'- [0459 — Retain the E46 recovery partial after application-coalition termination]({ADR}) — OS kill cause proven; six events/37 complete observations independently replayed, four accepted corrections retained; process incomplete, gates unchanged.\n\n' + text
    text = replace_once(text, '— post-reboot inventory preserved; permanent custody/claims and distinct qualified recovery pending, all scientific gates unchanged.', '— durable custody qualified; distinct recovery interrupted by application cleanup and checked partial retained in ADR0459, scientific gates unchanged.')
    put(relative, text)
    relative = 'docs/adr/0458-preserve-interrupted-balanced-continuation.md'
    text = (REPO / relative).read_text()
    text = replace_once(text, 'Implementation: verified and qualified; distinct scientific execution pending', f'Implementation: verified and qualified; distinct execution interrupted, checked partial in [ADR0459]({ADR})')
    text = replace_once(text, 'Next: publish/verify the qualified tree,', f'Historical next action at qualification publication (executed; outcome in [ADR0459]({ADR})): publish/verify the qualified tree,')
    put(relative, text)
    relative = 'openspec/ROADMAP.md'
    text = (REPO / relative).read_text()
    start = text.index('## Immediate priority')
    end = text.index('## Qualified method', start)
    text = text[:start] + f'''## Immediate priority — recover interrupted E46.5

[ADR0459](../docs/adr/{ADR}) retains the independently checked interrupted
recovery: six events /37 complete observations /four accepted corrections.
macOS application-coalition cleanup killed worker and observer; separate
POSIX sessions did not provide independent lifecycle ownership. Original
process is incomplete; case37 and solver attempt6 remain unconsumed.
The full raw tree and lossless archive survive in permanent local storage;
Git retains the complete member manifest, selected metadata and proof.
Next operational question: qualify application-independent ownership with
artificial workers before any distinct reviewed scientific continuation.
Do not restart consumed episodes. All171 production pins and original
physics/objective/gates remain unchanged; M3/task3.9/closure stay open.

''' + text[end:]
    text = replace_once(text, 'Publish/verify before E46.5 runs a distinct physical\ncontinuation with full T2/conditional T3/unreset confirmation.', 'The distinct recovery was executed from E45.4; its interrupted, independently\nchecked partial is retained in ADR0459. Full T2/conditional T3/unreset gates remain.')
    text = replace_once(text, '## Current result and next step', '## Prior audited partial result and historical next step')
    put(relative, text)
    current = f'''## Current — checked interrupted E46 recovery

[ADR0459](../../../docs/adr/{ADR}) retains the consumed qualified recovery
from E45.4: all six committed events and37 complete observations independently
replayed, four accepted corrections, one rejected T2 and one admitted refresh.
Case37 and solver attempt6 remain unconsumed. macOS application-coalition
cleanup killed worker and observer; the process is incomplete, not a numerical
refusal or target closure. Complete raw custody survives permanently, with
the full member manifest and selected proof published in Git; raw archive
parts remain local. No resume or new scientific execution follows.
Next operational design is application-independent lifecycle qualification on
artificial workers. ADR0458 qualification, ADR0457 objective, all171 production
pins, physical/numerical model and every scientific gate remain unchanged.
M3/task3.9 and physical validation remain open; periodic automation stays paused.

'''
    for relative in ('openspec/changes/refine-physical-trajectory/proposal.md', 'openspec/changes/refine-physical-trajectory/design.md'):
        text = (REPO / relative).read_text()
        index = text.index('## Current — balanced E46')
        text = current + text[index:]
        text = replace_once(text, 'Publish/verify before E46.5 distinct native execution from the unchanged accepted baseline.', 'The qualified recovery was executed from E45.4; its interrupted checked partial is retained in ADR0459.')
        put(relative, text)
    relative = 'openspec/changes/refine-physical-trajectory/tasks.md'
    text = (REPO / relative).read_text()
    lines = text.splitlines(keepends=True)
    index = next(i for i, line in enumerate(lines) if line.startswith('- [ ] E46.R3:'))
    lines[index] = f'- [x] E46.R3: publish/verify qualified dev, perform exact runtime/SPICE/space/scientific preflight and one distinct recovery from E45.4. **Executed/interrupted; checked partial retained in [ADR0459](../../../docs/adr/{ADR})**: six events /37 complete observations, four accepted corrections, one rejected T2 and one admitted refresh. No complete process/result, final audit, unreset closure or reuse grant. Model and gates unchanged.\n'
    lines.insert(index + 1, f'- [x] E46.R4: diagnose the stop from direct OS/launch records; independently replay all committed raw evidence through the guarded nonclaiming check; retain all partials and lossless archive, strict final source/part/member hashes, unchanged source/claims, links/diff/strict OpenSpec; publish the evidence-only result. **Verified [ADR0459](../../../docs/adr/{ADR})**: application-coalition cleanup killed both PIDs; actor/signal unknown; case37/solver attempt6 unconsumed. No scientific replay or runtime change.\n')
    put(relative, ''.join(lines))
    relative = 'openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md'
    text = (REPO / relative).read_text()
    anchor = '#### Scenario: Qualify distinct recovery before science'
    addition = '''#### Scenario: Retain an application-owned process interruption truthfully

- **WHEN** application-quit cleanup stops the worker and observer before a final process receipt
- **THEN** available OS kill/launch records, the complete raw tree including partials, exact member hashes and lossless custody SHALL be preserved; a saved-only nonclaiming prefix check SHALL distinguish committed accepted pairs, refreshes and trailing observations/solver returns.
- **AND** the record SHALL retain the original interrupted process, consumed authority, unknown signal/actor when not logged and all original scientific gates; a valid prefix SHALL NOT imply process completion, numerical refusal, global infeasibility, safe flight, final audit or permission to resume.

'''
    text = replace_once(text, anchor, addition + anchor)
    put(relative, text)
    put('docs/adr/experiments/0459-interruption/README.md', '''# Verified interrupted E46 recovery evidence

`result.json` is a new diagnosis/partial-evidence record, not a replacement for
the absent original process result. `prefix-summary.json` is a reduced view
of the maintained nonclaiming checker; `check-output.json` authenticates the
complete compressed stdout, including the zero-scientific-import marker.
Concatenate its ordered parts and decompress to recover exact stdout bytes.

`selected-metadata.json` authenticates the ordered metadata archive parts;
`selected-metadata-members.json` lists its140 members. They preserve all six
events,37 complete observation summaries, case identities and solver outputs.
These selected bytes do not substitute for native raw evidence.

`members.jsonl.gz` lists every file/directory of the complete stopped run.
`custody.json` pins the local full archive's46 ordered parts. The original
tree and full raw archive remain at the permanent absolute paths in those
records. Full raw archive parts are outside Git. There is no independent-host
backup implied by this publication.

`custody-verification.json` verifies final source equality and the joined
archive; `host-forensics/` contains selected OS/launch evidence and unknowns.
`execution/` preserves earlier sibling logs/status snapshots with their own
timestamps; only the new result/check describe the final verified prefix.
`artifact-index.json` pins retained publication files, excluding itself and
later publication checks. No originals, claims or scientific inputs changed.
''')
    print(json.dumps({'drafts_complete': True, 'adr': ADR, 'source_unchanged': True}))


if __name__ == '__main__':
    main()
