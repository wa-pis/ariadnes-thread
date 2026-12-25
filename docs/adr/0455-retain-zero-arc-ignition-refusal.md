# 0455 — Preserve the zero-arc ignition refusal and repair context admission

Date: 2026-12-25
Decision status: accepted within the user's practical-M3 authorization.
Implementation: E45.3 consumed with a technical process error; E45.4 repair and fresh full qualification complete, guarded receipt and independent 21/21 review complete, publication pending; retained recovery unstarted.
Scope / milestone: fixed-command E45 numerical baseline, M3/task 3.9.
Base revision: `604e155adc3dd5a4b22b68d849668072650c402c`.
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e45--rebaseline-the-accepted-ignition-seam), [contract](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-rebaseline-the-accepted-ignition-seam-with-fixed-commands).
Supersedes: none. Original ADR0452–0454 authority and consumed claims remain immutable.

## Context and constraints

The requested exact `2a57e25` [CI51746786608](https://github.com/wa-pis/ariadnes-thread/actions/runs/51746786608)
passed all four required jobs on attempt 2. Attempt 1 failed fetching official
Tudat packages with Curl28 before checks began; one unchanged operational retry
passed. Portable: 12,100 passes / 54 explicit skips; live: 484 passes / 47
explicit platform skips. Independent ZIP/API, complete ordered events/JUnit,
4,259-file freezes and source/Q identities pass. This does not claim CI success
for a different revision.

While CI ran, origin/dev advanced through `d9d9e8a` and `604e155`. An ordinary
fast-forward preserved both commits. Only the Streamlit test's startup/rerun
wait and status/check evidence changed. Its separately verified full Make had
12,101 portable passes / 53 skips and 531 live passes / no skips. All 164
scientific sources, two collectors, physical data and original Q stayed fixed.

Normal publication `7ba3fdf` restored two original raw HTTP response blobs
with their CRLF bytes after the first publication normalized them. All 81
original evidence pins are preserved; no Git history was rewritten.

One fresh preflight passed. The sole retained run then failed in
`ignition_audit.admit`, before profile directories or any native arc dispatch:
`E37: E45 physical resources changed`. The sole cold audit refused the
incomplete process, with zero scientific imports. Both claims are consumed.
There is no T2/T3 result or new trajectory; no numerical-baseline success.

## Observations and diagnosis

[Lossless evidence and resources](experiments/0455/result.json) retain raw
outputs, preflight, five-file process seal, consumed claims, both CI attempts,
independent reviews and the source of each retained artifact.

| Actual operation | Wall s | CPU user + system s | Peak RSS bytes | Native arcs |
| --- | ---: | ---: | ---: | ---: |
| Preflight | 192.86 | 154.69 + 31.91 | 1,198,424,064 | 0 |
| Sole run | 198.60 | 161.34 + 33.34 | 1,182,793,728 | 0 |
| Sole cold audit | 0.13 | 0.09 + 0.01 | 35,487,744 | 0 |

Outer Darwin time reports hundredths of seconds. The inner collection lasted
2.412086375 s / 2.029771 CPU s, retaining 952,795 bytes before `process.json`.
The outer interval also includes pre-collection authentication/preparation; their costs were not separately profiled. Mission
cost per arc and T2/T3 differences remain unavailable.

Independent saved comparison against the correct case30 context finds no
filtered scientific value/hash differences. Source inspection identifies a
representation bug: `dataclasses.asdict` preserves SRP occulting-body tuples,
collision-surface tuples and radius-vector tuples; archived JSON has lists.
The raw in-memory manifest equality rejects them, although canonical encoded
bytes are equal. This is a source-supported diagnosis, not a newly captured
runtime operand trace. Existing `verify_context` already uses canonical force
encoding; the synthetic tests must reproduce the real tuple shapes.

## Options considered

- Retry the consumed run, reuse its claim/Q, ignore resource fields or change
  physical gates: rejected; this would erase provenance or weaken admission.
- Add another context/audit subsystem: unnecessary for a container mismatch.
- Use existing canonical JSON for the manifest comparison, apply the same
  admission in preflight, then qualify one distinct recovery recipe: selected.

## Decision and rationale

E45.4 repairs only the existing manifest representation boundary and preflight
coverage. Preserve exact canonical scientific bytes, signed zeros, order,
field presence and numeric/boolean types; do not broaden metadata exclusions.
The seed, model, force/kernel/vehicle/goal data, commands, dates, profile words,
4,398-arc plan and every original predicate/tolerance remain unchanged.

First verify artificial dataclass/JSON equivalence, physical tamper refusals,
unchanged inputs, authenticated case30/31 contexts and actual cold preflight.
Then freeze the checkout through required full portable/live Make, Ruff and
strict OpenSpec. Use the fresh controlled package produced by that full live
suite for a new Q; no separate duplicate native collection. The old package
binds all old source pins and cannot qualify changed consumer files.
Independently review source compatibility and replay the new Q saved-only.
Publish/verify the qualified repair before any retained recovery dispatch.

The user's current sustained-work authorization covers one distinct E45.4
recovery with newly committed Q, exclusive new claims and fresh output, after
exact-input/runtime/resource preflight. It is not a replay/resume of consumed
E45.3. Preserve the old process and audit refusals unchanged. The distinct external episode is E45.4; its existing machine-stage selector
remains `E45.3` by design. Fresh qualification, exclusive claims and output
identify the recovery, while old claims remain immutable. Run the same
fixed T2 and conditional T3 recipe once, followed by one separate cold audit.
Any scientific refusal stops it. No arbitrary research quotas are added.

## Practical trajectory evidence and consequences

The independently authenticated E41 archives still give:

| Accepted point | Position seam m | Speed seam m/s | Cutoff reserve kg |
| --- | ---: | ---: | ---: |
| Before E41 correction | 15,663,230,377.587221 | 1,239.5425136584613 | 193.7836104 |
| case30 T2 | 14,393,288,539.423601 | 978.8658704760733 | 189.25153835915376 |
| case31 T3 confirmation | 14,393,288,536.86498 | 978.8658700196405 | 189.25153835915376 |

E41 improved position/speed by 8.10779% / 21.03007%, using 4.532072 kg more
fuel. Its prior-center full Jacobian had rank six / condition 682.18744;
current-center full rank is unknown because the later probe stopped. The
local failure does not prove mission infeasibility.

After a successful E45 baseline, use these saved sensitivity/conditioning and
cost reviews to design the separately authorized coherent optimization campaign
using the existing E41 controller, not a new optimizer. A safeguarded Broyden
predictor is a candidate, not qualified physical truth. Naive 28 × 4,398 forward
arcs is 123,144. Exact dependency-aware reuse could reduce that to 52,780,
but it requires qualified exact lineage; reverse independence cannot be
assumed because fresh cutoff mass words change. Actual E45 cost remains
unknown. Do not start that campaign before its prerequisite succeeds.

## Evidence and verification

[Final saved review](experiments/0455/independent-review-completion.json) retains the initial verifier 31/32 refusal and corrected 32/32 pass: the first verifier confused eight added sources with the complete 164-source inventory. Only that verifier assumption changed; no experiment was repeated.

The evidence inventory retains independent saved trajectory, CI, source-type
and qualification-path reviews. The initial negative-result publication did
not repeat full runtime suites. The subsequent repair changes only
`ignition_audit.py` and `ignition_entry.py`: encode both filtered manifests
with the existing canonical encoder, and invoke the same admission during
preflight. Metadata exclusions and all physical predicates remain fixed.

Focused checks pass: 41 saved-audit cases and 11 actual cold-entry cases.
Preserve the first 13 new fixture failures: those test helpers used compact
JSON hashes rather than the existing indented/newline canonical encoding.
Only the new fixture hashes were corrected; the original failure remains,
and no scientific run was repeated.

[Fresh full qualification](experiments/0455-recovery-qualification/suite-summary.json)
passes on the frozen repair worktree based at `7ba3fdf`: 12,116 portable
passes / 53 explicit historical skips, then 531 live passes / no skips.
All 4,352 files, status, HEAD and raw/semantic index identities remain
unchanged through both lanes, including the four declared source/test edits.
This measured worktree was not clean and is not relabeled as the committed
base tree. Aggregate Make elapsed/CPU are 8,669.581969/8,569.788658 s;
maximum reported RSS is 2,069,413,888 bytes (directly awaited Make, Darwin
bytes). Per-lane CPU/RSS were not separately measured.

That live suite produced one fresh manufactured native package: 8,796
controller arcs, 17,590 primitives and nine origin controls, with no first
error. Its [lossless archive](experiments/0455-recovery-qualification/controlled-evidence.json)
has 13 fresh chunks / 870,999,715 compressed bytes. No duplicate native
collection occurred during retention. This qualifies artificial numerical
controls, not a retained mission trajectory.

The [new qualification receipt](experiments/0455-recovery-qualification.json),
SHA256 `fe1374f866c512739451809d0f57125634d6e23b3ea674c1ecc2d8eca6aa9fb8`,
binds the changed consumers and fresh full/native evidence. The exact
[source/API review](experiments/0455-recovery-qualification/source-api-review.json)
passes; its first revision-only refusal remains in the attempt index.
[Guarded saved-only receipt replay](experiments/0455-recovery-qualification/checks/e45-recovery-qualification-replay-result.json) passes: 190.870360375 s elapsed,
187.687226 CPU s and 1,155,907,584 peak RSS bytes. No scientific imports,
new native collection, retained dispatch or claim changes occurred. The [independent final review](experiments/0455-recovery-qualification/checks/e45-recovery-qualification-independent-review-01.json)
passes 21/21. Publication checks remain pending. No new retained recovery dispatch has occurred;
E45.4 remains incomplete until its once-only run and separate audit.

[Exact focused logs and preservation scripts](experiments/0455-recovery-qualification/checks/index.json) retain the fixture failures and corrected checks without overwriting history.

This record never counts tests/documents as scientific improvement.
`physical_validation=false`, `target_closure=false`; M3/task 3.9 stays
open. Automation stays PAUSED.
