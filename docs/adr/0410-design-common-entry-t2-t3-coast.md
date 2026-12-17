# 0410 — Compare T2 and T3 on a common-entry coast

Date: 2026-12-17 (Europe/Samara)
Decision status: accepted — implemented and software-qualified
Implementation: E29.40 software qualification complete; E29.41 retained comparison unrun
Scope / milestone: M3, E29.39–E29.41, one unpowered coast at the retained fixed-command point
Base revision: `2f32b5554f3849aadc8d381f60b8441d9739ce1c`, clean before design
Related OpenSpec: [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-t2-and-t3-on-one-common-entry-coast), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; follows [ADR0409](0409-retain-step-only-precision-observations.md)

## Context and constraints

[ADR0409](0409-retain-step-only-precision-observations.md) found a T2–T3
difference of 20.617568826 m / 0.000978752813306 m/s at arrival ignition,
after both profiles had already used different departure-cutoff states.
The new question is whether changing the two coast step settings alone
exceeds the existing agreement thresholds at **one identical coast entry**.
The candidate, command/phase identity, physical model, resources and tolerances
stay fixed; this is a numerical diagnostic for one point.

## Options considered

- Compare archived coast ends alone: zero new integrations, but the entry
  state, mass and inertial translation differ between profiles.
- Compare fresh T3 directly with archived T2: one new integration, but an
  isolated restart may differ from a coast preceded by a burn. A fresh T2
  measures that discrepancy and gives T3 a reference under the same setup.
- Use one T2 coast and one T3 coast from the archived T2 input. Defer
  subdivision, another precision level, and physical correction until there
  is evidence they address the observed disagreement.

## Decision and rationale

Use `fixed-command-common-entry-coast-v1`, a distinct research method in the
existing campaign and audit path. Reuse the shared single-arc machinery
beneath the whole-route composer. Keep D5's restart-control idea
([ADR0082](0082-identical-start-coast.md)); its old profiles, launch recipe
and 300 s quota do not apply. This design adds no research time quota.

### Bind one immutable entry and both reference ends

Authenticate the original outcome and exact ZIP/member inventories, manifest
hashes, successful process/audit and repeated row identities before use.
The hashes are SHA-256; paths and row selectors are literal.

| Retained input | SHA-256 |
| --- | --- |
| [0407 outcome](experiments/0407-fixed-origin-precision-outcome.json) | `27ad69f3d8769a7df2fd2f99dc7dba3515ab55b5cad9355bd3cc28ab502fd1da` |
| [0407 capsule](experiments/0407-fixed-origin-precision-evidence.zip) | `b92641831f6c3a41e946eb291786c5cf31f6ea5f2f6cfd0ba25eb9cad5cec28f` |
| 0407 `run/science/records/000000000009.json`, T2 row ID 4 | `c9c958172e101140c75083bd04008ef104006e5b8ee0c2e37a9360114d8fbac9` |
| 0407 `run/science/records/000000000011.json`, T2 repeat ID 5 | `6d155fc3040fb56defb8d3d82fa8fe2b0f562245261de8045ddedcba2425961a` |
| [0409 outcome](experiments/0409-step-refinement-outcome.json) | `1b538ac02c9bc814d53c6298e1650ca412f7109b90cad5b58aac911e41a33aee` |
| [0409 capsule](experiments/0409-step-refinement-evidence.zip) | `4c708d711c0d161a4547536a0a3b30fcdc1b996e62011695f31d59e82791c6dc` |
| 0409 `run/science/records/000000000001.json`, T3 row ID 0 | `5ee434f1ade03f4e2a6e44562c800132eec736e27ff8d46b622bff365d2186c6` |
| 0409 `run/science/records/000000000003.json`, T3 repeat ID 1 | `09a4246ec21ebe67cf1f80f21b67d69222596cccf88bd60ea8ba60419c408e0c` |

Both fresh runs read only the T2 ID 4 entry. Take its `payload.row`,
`origin_ledger.arcs[1]` (name `coast`, origin `AriadnaResearchOrigin1`).
Decode the finite binary64 hex words of `origin_position_m_hex`,
`initial_local_state_si_hex` (three position, three velocity, one mass)
and `initial_epoch_tdb_s_hex`. Preserve the exact words: local position
is +0 in each component and the seventh word is `0x1.df7b89aef6cfcp+9` kg.
Cross-check the archived canonical SSB/J2000 cutoff and carry from departure;
do not rebase the local state or recalculate the epoch from UTC or burn duration.

The start constructor word is `0x1.d2d2d78a79c38p+29`; the end constructor
word comes from `boundary_epochs_tdb_s[2]` (arrival ignition), checked against
the following arc's initial ledger word `0x1.ded3028017aa6p+29`. Both are TDB
seconds since J2000. The archive stores scheduled constructor values and
terminal projections, not raw historical T2 Tudat `Time` objects. Neither
the saved T3 row nor the repeat rows supply a second fresh entry.

### Plan and qualify exactly two future coasts

Use the full registered IDs `precision-fixed-origin-rkdp87-t2-v1` and
`precision-fixed-origin-rkdp87-t3-v1`, in that order. Their RKDP87 coast
initial/max steps are **18.75/5400 s** and **9.375/2700 s** respectively.
Both keep min step 1e-5 s, rtol 1e-14, component atols
`[1e-6,1e-6,1e-6,1e-9,1e-9,1e-9,1e-12]` SI and existing native policies.
Treat both step changes together; this comparison does not isolate either.

Bind verified candidate, commands, phase, complete environment inventory,
kernel/resource and Conda/SciPy identities, and source ancestry. Use the same
original full environment coverage and force setup, with fresh bodies per
profile and serialized native access. Install the same constant origin/index
for each coast. Use `burn_id=None`, no engine installation, and the shared
zero mass-rate path. Check native initial state/mass and start time exactly
against the common decoded entry. Retain the original sampled guards, rejection
ordering and 1e-6 s completion guard. Every saved mass must equal the input.
Capture save-every-full-step native intervals for **both fresh coasts** using
native-Time differences, plus count/extrema/ceiling attainment and end offsets.
Prior T2 has no such trace. Keep the two fresh endpoint Time keys long enough
to check equality directly before conversion; equal float labels are not
sufficient. Retain the native comparison and signed offset/delta evidence.
An epoch mismatch makes the pair ineligible for numerical agreement; do not
interpolate or extend the interval.

Qualify offline actual-archive/profile admission first with zero native work.
Then verify the real cold campaign with injected successes and refusals,
tampered entry/epoch/origin, incomplete work, restart drift, gate edges and
independent saved-only audits. Exercise a native artificial coast with both
recipes, immutable handoffs, telemetry, sampled guards and rejection of
distinct native times with equal float labels. Run required frozen portable
and live tests, Ruff and strict OpenSpec before publishing qualification.
A retained run requires that qualification pushed, separately authorized
execution and fresh pinned admission. It starts at most one coast per profile,
with no retries or burn arcs. Preserve first failure/partial records; do not
start T3 after a T2 input, process, trajectory-guard or integrity failure.
A valid T2 with restart disagreement is still usable in the common-entry pair.

### Separate common-entry disagreement and the archive comparison

Let S2/S3 be the saved canonical arrival-ignition states and C2/C3 the fresh
ones. Report signed SI vectors and mass differences for R = C2 − S2 (restart),
D = C3 − C2 (common entry), and H = S3 − C3 (remainder to archived T3).
The independent offline checker re-reads operands and verifies the component
identity S3 − S2 = R + D + H and the norms/gates from original binary64
operands using exact fractions (squared position/velocity norms). Do not
attribute errors by adding or subtracting norms. Audit native time receipts
and what the archive does and does not retain. If the fresh comparison is
valid, apply the existing inclusive 10 m / 0.0001 m/s / 1e-6 kg gates to D.
Report R separately against the same gates and whether the T2 restart reproduced
the saved local and canonical endpoint/mass words at the archived epoch label.
An exact word match here does not prove raw historical native-time equality.
A restart mismatch limits the archival bridge, even when D is valid on its own.
If a fresh endpoint label differs from the archived label, report the archive
comparison as epoch-mismatched: R and H remain bookkeeping, with no restart
gate verdict. A coeval fresh D remains independently assessable.

## Consequences and revisit conditions

An over-gate D demonstrates disagreement from the two coast recipes at this
entry without changing the state handed off by departure. A within-gate D shows
only local agreement on this entry; revisit the handoff and run history to
explain the archived gap. H is not a pure initial-state sensitivity: it can
include changed entry/origin or native run history. This two-call experiment
does not measure fresh same-profile repeatability, contraction order, a truth
error bound, global feasibility, target closure or continuous safety.
No state reset, trajectory correction, T4/P3, optimization, or subdivision is
authorized. Original closure gates (1000 m / 0.01 m/s), M3/task 3.9,
false adoption flags and paused automation remain unchanged.

## Evidence and verification

- Offline design checks authenticated both retained outcome/capsule hashes,
  223 ZIP members (including manifests), all four row hashes and repeats,
  common scenario/candidate/commands/phase/inventory, handoff and schedule words,
  and the exact two-field coast recipe difference.
- Read-only design reviews checked archive operands and execution feasibility
  against [shared composer and telemetry](../../src/space_nav/research_propagation.py),
  [native setup and completion](../../src/space_nav/trajectory.py), and the
  [profile registry](../../src/space_nav/research_precision_profiles.py).
- At the design checkpoint, local links, diff and strict OpenSpec passed.
  No code or scientific execution was needed at that checkpoint.

### E29.40 implementation qualification — 2026-12-18

- Implemented `fixed-command-common-entry-coast-v1` using the shared force, frame, history and
  sampled-state guard machinery. The campaign binds both retained parents
  and schedules T2 then T3 from the same exact T2 entry, with thrust off.
  The independent saved-only audit verifies native time receipts before
  judging numerical agreement and reports restart drift, common-entry
  disagreement and archival remainder separately.
- The producer and independent auditor admitted the actual archived inputs:
  102 protected paths; zero heavy imports,
  scientific calls or retained evaluations. The producer and auditor also admitted the final qualification without scientific calls.
- 21 cold/artificial and saved-audit cases, 4 live common-entry cases, and 165 focused native regression cases passed. Coverage includes cold start,
  tampered evidence, partial failure, restart drift, exact native epoch
  discrimination, and unchanged gates; native artificial oracles cover
  frame, force, mass, maximum step and sampled guards.
- The first frozen attempt exposed a legacy T3 trace callback incompatibility
  and a timeout in a synthetic padded-episode test wrapper. The legacy call
  shape was restored, and the test wrapper now has the same 1500 s outer wait
  as the existing full-volume harness. No propagation deadline or gate changed.
  The evidence archive preserves that attempt and the new required runs.
- Required lanes on design base `1650387`: 10544 portable passed / 42 historical skips / 490 live passed;
  all 2312 checkout files frozen throughout the required
  run (3883.314 s). The live lane includes existing SPICE/TudatPy
  tests. Ruff and strict OpenSpec passed.
  After the frozen run, a trailing blank line was removed from the native
  test file. Its syntax tree and compiled code were identical.
- [Qualification receipt](experiments/0410-common-entry-coast-qualification.json) and
  [qualification evidence](experiments/0410-common-entry-coast-qualification-evidence.zip) retain the
  exact-source, required-lane and focused verification records.

This qualifies software only. E29.41 was not run and remains subject to
separate retained authorization. No prior retained evidence, physical model
or numerical gate was changed. No point-consistency, target-closure or
mission-safety conclusion was promoted. M3/task 3.9 remain open;
automation stays PAUSED.
