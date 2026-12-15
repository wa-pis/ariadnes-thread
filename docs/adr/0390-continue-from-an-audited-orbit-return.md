# 0390 — Continue from an audited returned orbit command

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted within the user's renewed fixed-problem compute authority
Implementation: pending; includes the ordinary two-caller watchdog repair
Verification: artificial, cold-entry and mandatory full qualification pending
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
