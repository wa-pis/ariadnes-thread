# 0387 — Record the retained arrival-phase admission refusal

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted (retain failure evidence; no scientific acceptance)
Implementation: E29.5 consumed and incomplete; runtime unchanged; no repair or retry
Verification: saved receipt/source/identity review passes; native result and orbit audit absent
Scope / milestone: M3; one instructed retained E29.5 under ADR0384/ADR0386
Base revision: `2153df171a9ab3bf6a5cedf048abfb937cbd788d`, clean dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [design](../../openspec/changes/refine-physical-trajectory/design.md#e29-free-arrival-phase-campaign), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-run-one-qualified-free-arrival-phase-targeting-campaign)
Supersedes / Superseded by: none; preserves ADR0384/0386 and every earlier episode

## Context and constraints

After the qualified push the user instructed “ок го”, authorizing the one
reserved E29.5. Use the existing cold `orbit-run` entry and authoritative Conda
Python, retained input pins and native factory. No initializer or physical
preflight was run separately. Static checks authenticated the four retained
operands, original44physical sources,15resources,fourConda records,16qualified
source/test files and seven installed solver sources. About25.75GB disk was free;
no competing scientific process was present. The original120/1200/1320/60/1500s
and18/239/717/four-reserve limits were unchanged. Automation stayed PAUSED.

## Observed result

The owner ran from **2026-12-15 14:03:53.652057 to14:03:54.594836 Europe/Samara**.
Inclusive elapsed was **0.9427983339992352s**, within1500s. All2154tracked-file
hashes and Git status were identical before/after. The entry and child exited2.
The parent preserved `ValueError: E26 orbit-native child failure`; the earlier,
specific child error was **`ValueError: E26 R1 scenario digest differs`**.
Both original errors and their stdout/receipts are unchanged; both stderr logs
are empty. `report_sha256` is null.

There is no admission-ready marker, snapshots directory, orbit result, audit
claim or orbit audit. The source order establishes failure inside `_goal`, before
constructing an orbit target, importing/calling `solve`, initializing phase,
loading the native factory, optimizer/SVD work or SPICE/integration. Thus this
attempt made **zero initializer/optimizer/SVD/native/SPICE calls**; these zeros
are a control-flow conclusion, not fabricated native counters. The independent
scientific result auditor was never admitted. The later saved-file forensic
review is distinct from that scientific audit.

## Cause and qualification gap

[The faulty join](../../src/space_nav/research_orbit_cli.py:135) compares an R1
manifest's raw TOML hash with a different file's raw TOML hash:

| Role | Exact SHA256 |
| --- | --- |
| Original `m3_feasible_mission.toml` | `2c3b2a140d6e6ea00c2173caab5c51b1c4be87a112d2dec28a40cd1e2a0a9b42` |
| R1 `r1_m2_reserve_reference.toml` | `f54eddf329d602fb91ff04973acc025abb8cb61b284cf0ad6e6149e369dbed2b` |

Both hashes correctly match their own current files and the saved R1 identity
maps. The files differ only in their first two comment lines. Parsed TOML values
and all three saved R1 normalized-scenario copies equal the original prior;
selected candidate and kernel inventories also agree. The
[historical R1 producer](experiments/0119-run-m2-reference.py) intentionally uses
the separate fixture and records both raw identities, as explained in
[ADR0119](0119-positive-ideal-m2-reference.md). This is a false cross-file byte
identity requirement, not evidence of changed mission parameters or kernels.

[The synthetic fixture](../../tests/_e29_archives.py:187) assigns the original
hash to the R1 manifest, masking the real distinction. ADR0386's passing cold,
artificial and live tests remain factual; they did not qualify this retained
provenance join. The preflight source review also missed it. More unchanged
numerical tests would not repair the missing representative input semantics.

## Options considered

- Replace hashes, remove authentication or automatically repeat the entry:
  rejected. These lose the pinned lineage or replay the consumed attempt.
- Retain the refusal and identify the minimal repair before requalification:
  selected. No scientific inference or parameter/tolerance change is justified.

## Decision and rationale

Preserve the complete first attempt and keep E29.5 unchecked/incomplete. No
second request, changed seed, fallback, continuation or automatic E31–E35 work.
No runtime code or scientific requirement changes in this evidence stage.
The repair scope is to authenticate each R1 manifest against its own fixture
identity, independently join the recorded M3-template identity to the original
prior, and keep normalized-scenario/candidate/kernel/coepoch/target checks.
Qualification must represent two distinct raw-file identities with identical
values, plus damaged/missing/swapped identity refusals. Requalification and a
separately instructed new retained episode must precede further scientific work.
This record specifies the identified gap; it does not claim that repair tested.

## Consequences and revisit conditions

This trial answers no question about real-target convergence, LSMR performance,
physical accuracy or safety. No new endpoint or phase was produced. The last
physical result remains [ADR0380](0380-record-confirmed-native-continuation.md):
78046376.661m/4302.204227m/s miss. M3/task3.9 and original F0 remain open.
Keep automation PAUSED. Revisit retained admission only after the join and its
representative cold tests are repaired and qualified, without altering these
failure receipts or assuming the original one-shot instruction grants a retry.

## Evidence and verification

The [result/review record](experiments/0387-retained-admission-refusal.json) pins
[the closed evidence capsule](experiments/0387-retained-admission-refusal-evidence.zip).
It contains the exact request, stdout/stderr, claims/receipts, preflight, owner,
before/after frozen inventories, offline review and measured source/fixture text.
A separate read-only reviewer confirmed receipt/stdout/request joins, both valid
raw identities, equal saved scenarios/candidate/kernels and zero-dispatch order.

Runtime/tests/dependencies/inputs/resources and previous evidence are unchanged.
Do not repeat the successful ADR0386 suite for an evidence/documentation-only
stage. New checks cover JSON/ZIP/member hashes, factual/source/identity claims,
local links, immutable-history/runtime diff and strict OpenSpec validation.
Passing forensic review does not turn the failed episode into a success.

## Routine repair follow-up — 2026-12-15

The user's subsequent “делай” instructed the identified admission repair and
qualification, not a repeat of the consumed retained episode. Measured base is
`1c0b4375ed621358af04559f02d27b443653974d` plus this scoped runtime/test/spec patch.
The original observed result, receipts and evidence above remain unchanged.
This is a routine provenance fix, not a new scientific method or campaign ADR.

Authenticate the two exact relative file roles in the top-level R1 identity;
require canonical lowercase SHA256, join each selected provenance/run0 pair to
those roles, bind each manifest to its own R1-fixture hash and the original
M3-template hash to the prior. Preserve every normalized scenario, candidate,
kernel, epoch, boundary and target-parity check. Do not require the two raw
hashes to differ; only the qualification fixture deliberately differs.

The fixture now parses two artificial TOML texts differing only in a comment.
Its values stay unchanged and it records both raw identities, mirroring the
retained data structure. The before-fix regression reproduces the original error;
it is retained, not counted as a passing qualification. Added32cases cover that
success plus27missing/malformed/damaged/swapped identity cases across three
snapshots, two independently reidentified manifest-role refusals and two actual
cold-process coordinated-identity refusals. Factory import sentinels, absent
admission/snapshot/result/audit artifacts and original child errors establish
that damaged records refuse before scientific work.

The complete artificial cold success uses the real pinned seven-variable solver
and separate checker;31evaluations/93arcs pass. The separate maximum-volume cold
case and checker pass239/717/18batches. Both use distinct raw hashes; physics,
method, scientific tolerances and all work/time/byte caps are unchanged.
Independent read-only review found no patch blocker and checked22remaining
saved equality/shape joins without executing formulas or retained admission.

[Repair qualification](experiments/0387-admission-repair-qualification.json) and
[its closed evidence](experiments/0387-admission-repair-evidence.zip) retain the
before-fix regression, targeted/full logs, source pins, frozen inventories and
selected artificial requests/results/receipts/checkers (snapshots are omitted).
**291targeted/9474portable/42existing archive skips/413live PASS**.
The required make test owner observed1224.409291s within2400s; all2158files
and Git status stayed frozen. Required live tests used TudatPy/SPICE; there was
no new retained initializer/optimizer/search/propagation or retry.
Ruff, strict OpenSpec, local links, archive hashes and protected-history checks
complete the repair verification. E29.5a is qualified; original E29.5 and M3
remain incomplete. Any new retained episode needs a fresh instruction and
input/resource/source/time admission; automation stays PAUSED.
