# 0390 — Continue from an audited returned orbit command

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted within the user's renewed fixed-problem compute authority
Implementation: complete; optional maintained restart admission and both watchdog lifetimes repaired
Verification:130targeted/9507portable/413live/Ruff/strict PASS; no retained restart at qualification
Scope / milestone: M3; same physical problem and qualified TRF+LSMR recipe
Base revision: `2db726af883c8b4838c9d776398bbc3ad70816c2`; uncommitted watchdog repair separately under test
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-run-one-qualified-free-arrival-phase-targeting-campaign)
Supersedes / Superseded by: none; extends [ADR0388](0388-renew-calculation-without-a-global-compute-cap.md), preserves [ADR0389](0389-retain-first-real-free-phase-endpoint.md)

## Context and constraints

ADR0389 provides a genuine completed optimizer return136 and exact repeat151,
with independent complete numerical audit PASS. The original process failed at
an obsolete preparation watchdog check; its failure remains immutable. A repeat
of the existing request would deterministically start from E27 again. Continued
compute is authorized, but repeated identical initial work is not useful.

## Options considered and decision

Retain the existing numerical recipe and physical evaluator. Add an optional,
explicit hash-bound restart evidence record to the maintained request. Requests
without it preserve legacy behavior. Authenticate the saved original bundle,
complete result and independent numerical audit from a closed capsule. Require
unchanged canonical scientific inputs and orbit goal, matching data profile,
full original provenance joins, genuine nonprobe optimizer return, exact returned
repeat, valid mass/four-boundary/event/resource ledgers and on-time saved work.
Recompute the independent saved-only audit during admission. Bind the capsule,
old result/audit and selected repeated row in new provenance; include the restart
input in unchanged-input checks. Reject partial/no-return/probe/unrepeated or
changed-input/goal evidence before loading the native factory.

Original process evidence must remain accurately classified. The known watchdog
failure is recoverable as independently checked saved data, never as a successful
old episode. The new request and fresh native run have separate clocks, identity,
receipts and source pins. Retain the old failure and exact old data/source hashes.

Only the new bundle's six-control seed changes to the authenticated returned
repeat. A fresh seed replay must match its original F0 state/mass before fitting;
phase initialization and every Jacobian are fresh. This is a restart, not
restoration of SciPy's trust-region state. Original h/u16 secants, inset bounds,
settings/weights, vehicle, epochs, forces, kernels and1000m/0.01m/s gates remain
fixed. Do not select a best probe or transfer stale derivatives.

Keep the qualified18-request/239-evaluation/717-arc block as a checkpoint unit.
There is no global block-count/time cap. Useful returned progress can seed another
authenticated block under current authority; identical-seed replay is prohibited.
Inspect stagnation, changed prediction quality, active bounds and actual errors
before choosing a different numerical policy. Changes to physical inputs remain
outside this decision; derivative/method changes require their own measured
justification and qualification. Stop fitting at confirmed closure, then perform
the outstanding independent accuracy/safety checks. Unlimited compute is not a
claim of exact physical truth or guaranteed reachability.

## Consequences and revisit conditions

This avoids changing the integrator or expanding an adapter chain and retains
existing capacity qualification. Restarting loses internal trust-region state;
record that cost honestly. Fix the two watchdog enclosing lifetimes, immediately
arm the shorter preparation timer before any untrusted read, and retain every
authenticated transition/absolute full deadline. Do not remove the shared helper's
final deadline check or reinterpret old exit codes.

## Evidence and verification

Require manufactured nondefault-seed success and refusal tests, two chained cold
blocks proving a new seed is actually dispatched, separate complete independent
audit, current worst-volume/cold guards, targeted and frozen mandatory portable/
live/Ruff/strict checks. Include elapsed artificial time past120s and blocking
initial reads for both caller lifetimes. No retained restart before qualification.
Archive raw checks and source pins, update this record/CURRENT/OpenSpec, commit
and push the verified implementation, then continue actual calculation without
another compute-permission question. No new dependency or paid external service.

## Completed qualification — 2026-12-15

The optional request preserves legacy behavior. Closed generic capsules admit the
actual returned repeat after fresh independent saved-only audit; original inputs,
goal, source/runtime identity, four-boundary/mass/resource and process evidence
join before factory dispatch. Known tail-watchdog failure remains process=false;
unrelated failures and partial/probe/changed/unrepeated/identical seeds refuse.
No numerical span, solver recipe, physical bounds or science tolerance changed.

130targeted cases PASS:101 legacy CLI and29 restart cases, including two chained
actual cold artificial blocks, both closed-capsule schemas, known-failure recovery,
stationary-return refusal and closed-input/source drift. The two initial121s
watchdog regressions fail before the fix and pass after it; blocked initial reads
remain protected. The first artificial recovery assertion mixed shifted and old
clock metadata; raw failure/test source is preserved, and its expectation was
corrected without changing production acceptance.

Mandatory make test PASS:9507portable/42existing archive skips/413live. All
2172 files and Git status stay frozen; measured total
1295.700795750s within the prospective3000s qualification envelope.
Whole Ruff, unchanged44 physical sources/core solver/checker/goal/educational
script, links, diff and strict validation pass. No retained restart/optimizer was
executed in qualification; live tests exercise the required existing SPICE lane.

[Qualification and source pins](experiments/0390-qualification.json),
[targeted log](experiments/0390-targeted.txt), [full log](experiments/0390-full.txt),
and [closed evidence](experiments/0390-restart-qualification-evidence.zip) retain
raw checks, source/test bytes, red/green regressions, original artificial failure,
80 selected cold artifact members and saved-only E30 diagnostics. The latter
show slowing and full-span asymmetry, not a derivative-error bound or failure of
LSMR's augmented solve. One distinct authenticated restart is a useful test of
reinitialization; unchanged-block repetition is not a convergence remedy.

Implementation qualification is complete. Next execute one fresh actual block
from ADR0389 repeat151 under ADR0388 authority, inspect the genuine outcome and
independently audit it. If slowing recurs, qualify derivative locality before
chaining unchanged blocks. Confirmed closure stops fitting; M3 accuracy/safety
and original F0 remain separate. No more compute-permission question is required.
