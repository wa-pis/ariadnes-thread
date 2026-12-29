# 0459 — Retain the E46 recovery partial after application-coalition termination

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
Both scientific PID 16236 and observer PID 16226 disappeared before any returned
process seal, final controller result or normal observer exit receipt.
The permanent raw package survives. This stage diagnoses the interruption and
preserves independently checked partial evidence; it performs no restart.

[Selected OS records](experiments/0459-interruption/host-forensics/process-kill-selected.log)
directly prove the immediate cause: at **2026-12-29 08:43:51.944 UTC**
(12:43:51.944 +04), macOS LaunchServices/Dock application-quit cleanup
successfully killed both PIDs as members of the ChatGPT/Codex application
coalition. The [launch evidence](experiments/0459-interruption/host-forensics/launch-and-exit-evidence.json)
maps the exact PIDs to this run. Application PID 24757 exited with code 0 at
08:43:49.078 UTC; PID 26684 relaunched at 08:44:04.834 UTC.

The supervisor used `start_new_session=True`, but POSIX session separation did
not remove these processes from the application coalition. Its result receipt
is written after `wait4`; killing it with the worker prevents normal receipt
publication. The [host findings](experiments/0459-interruption/host-forensics/findings.json)
preserve this source/OS evidence and its limits. The actor/reason for the app
quit and the numeric signal are unknown; the internal helper name and `hard=NO`
do not establish them. Boot time stayed 1798451849. The nearby Jetsam record
identifies unrelated PID 967; the disk-write diagnostic says `Action taken: none`.
Neither establishes an E46 resource-limit stop or scientific refusal.

The previous [qualification](experiments/0458-qualification/verification-index.json)
passed 12,361 portable tests / 53 historical skips and 532 live tests / no skips.
It qualified the exact implementation based at 16c64a2, published at 9e74fa0,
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
and six committed decisions. Events 0–4 consume cases 0–8; the refresh consumes
case 6 and28 probes9–36. All **37 complete observations (33T2 +4T3)** passed.
The prefix contains **four accepted corrections, one physical rejection and
one admitted observed-model refresh**. The refresh is not a fifth correction.

Last accepted observations, at the original SI/TDB-J2000/SSB/J2000 contract:

| Observation | Position residual, m | Speed residual, m/s | Cutoff reserve, kg |
| --- | ---: | ---: | ---: |
| T2 case 6 | 8,918,743,382.35913 | 47.483507719436666 | 159.93371319725225 |
| T3 case 7 | 8,918,743,383.945583 | 47.483507431943956 | 159.93371319725225 |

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
file. Its 46 parts are at most 64 MiB; joined compressed bytes3,025,943,073,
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

Keep candidate d0004-t0001,2000/500 kg, dates, engines/forces/kernels, seven
controls, ADR0457 objective, full T2/conditional T3, strict prediction/progress,
seam/profile10 m /1e-4 m/s /1e-6 kg and final unreset1000 m /.01 m/s unchanged.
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
  child/observer exit 0; six events and37 complete observations replayed;
  case 37 and solver attempt6 unconsumed; zero scientific imports/native calls
  or claim acquisition. Wall1374.469394 s / CPU 1260.696003 s,
  maximum RSS2611445760 bytes (Darwin `wait4`).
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
