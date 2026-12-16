# 0400 — Compare dense bounded TRF on the same orbit problem

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted
Implementation: not started; qualification and retained execution pending
Scope / milestone: M3; E29 numerical method comparison, not mission acceptance
Base revision: `c4583adca2d71bdb32ee029f71f21579a2ce8d76` (ADR0399 published evidence)
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md)
Supersedes / Superseded by: none; earlier methods and evidence remain immutable

## Context and constraints

[ADR0399](0399-retain-serial-targeting-pilot-and-operator-stop.md) preserves six complete independently audited LSMR epoch-span blocks,
followed by deliberate operator interruption of block7 for a numerical-method
comparison. Position remains 7355896.115505239m and velocity20.474516543268354m/s
from the selected orbit point. Weighted cost decreases but recent gains are
smaller. This is neither a numerical-stagnation nor an infeasibility finding.
The sixth block's actual genuine222/repeat235 is research-eligible; block7 is
failed unaudited checkpoint evidence and cannot supply a new seed.

The local problem has a dense6x7 physical Jacobian. Pinned SciPy1.17.1 bounded
TRF augments it to13x7. LSMR uses an approximate GN direction and two-dimensional
trust subspace; dense exact uses the full SVD trust subproblem. The current
LSMR maxiter7 equals the dimension-based default, not an artificially smaller
cap. The retained scaled-J condition is not the bound-scaled LSMR operator's
condition, and no retained LSMR inner-stop data prove that its cap binds.
`exact` names a numerical algorithm, not exact arithmetic or physical accuracy.

Existing ADR0386 has a stronger concrete warning than dimensional mismatch:
its retained analytic regression shows unadapted m6/n7 exact trust solving
returning a nonoptimal radius step with negative alpha when the augmented
problem has a valid interior GN solution. Reintroducing that known path
without qualification is rejected. Pinned SciPy uses the original residual m
for its augmented-fullrank shortcut; it cannot take that shortcut when m<n.

## Options considered

- Continue LSMR unchanged: observed progress remains real, but six pilot blocks
  give a useful baseline for a small dense alternative.
- Increase LSMR inner iterations: plausible only if inner truncation matters;
  that cause is not established by the saved evidence.
- Use dense bounded TRF: matches the small dense problem, changes one solver
  subproblem choice and preserves bounds, derivative protocol and scientific gates.
- Change physics, fuel, candidate or dates: outside this numerical comparison.

## Decision and rationale

Add explicit method `native-trf-padded-exact-epoch-span-v1` in the maintained producer,
separate saved-only checker, loader, supervisor and existing serial campaign.
Use `tr_solver='exact'` and empty `tr_options`, with the explicit zero-row adapter
defined below. Preserve current outerTRF,
ftol=xtol1e-12,gtol1e-8, max_nfev18, x_scale, S-normalization, originalh/u16,
anisotropic spans and representable epoch box, physical inputs/bounds, forces,
vehicle, all profile/event/mass/closure/numerical/safety gates. The same18/239/717
per-checkpoint work envelope and no global compute/block-count cap apply.

At the SciPy seam only, append one positive-zero residual and one seven-element
positive-zero Jacobian row. Under linear loss, this preserves the mathematical
objective, gradient and normal equations while m=n7 admits the actual augmented
rank test. Original six physical observations,6x7 derivative ledger, native work
and callback closure are unchanged. Keep genuine optimizer.fun seven words in
the new result; both producer and independent checker must require the last word
exactly positive zero and match the first six to the selected physical residual.
Do not silently trim or replace a solver return. Record the adapter through the
explicit method identity; old methods retain their original unpadded shapes.
Floating summation and rank-threshold choices can differ; truly rank-deficient
augmented problems retain the secular branch. This only addresses the identified
dimension bookkeeping path; artificial analytic
interior/boundary/rank cases and actual pinned cold execution must prove the
claimed equivalence and exclude changed costs/gradients or invented work.

Explicit permitted source-to-child pairs are LSMR-epoch→LSMR-epoch,
LSMR-epoch→exact-epoch and exact-epoch→exact-epoch. Do not silently reinterpret
source methods, recipes, reports or capsule bytes. Authenticate parent request,
bundle, result, audit and eligibility using its own method, while child recipe
uses the separately declared method. Immutable0391/0393 anchor remains fixed;
only fully successful eligible block6 supplies the first exact seed. No fallback
from failed7, stationary-source exception, best-probe adoption or unchanged replay.
Subsequent exact blocks use the current independent exact-cost research merit,
all old false scientific flags literal, fresh phase/TRF/Jacobians and exact saved
seed replay. Stop and diagnose non-cap termination, ineligibility or failure.
At nominal closure consume the existing once-only same-block tighter check and
all four boundary gates; failed precision agreement stays failed.

Qualify artificial recipe/type/identity refusals, preserved old paths, the retained negative-alpha analytic regression with correctly padded m7,
an actual pinned near-bound dense6x7 physical/seven-row solver feasible root, full239/717 cold success/partial/limits,
LSMR→exact→exact direct-parent chain with original source identities and fresh
phases, and invalid/failed7 rejection. Before the frozen mandatory portable/live/
Ruff/strict suite, run authenticated saved block6/anchor832 static domain guards
with zero factory/SPICE/propagation/optimizer work. Preserve all qualification
failures; commit/push qualified code before fresh retained admission.

After qualification, start one explicitly identified exact serial campaign from
published block6 under existing ADR0388 no-global-cap authority. Independently
audit each block before successors, retain all actual counters/returns/checkpoints
and complete/partial outcomes. Do not rerun consumed LSMR blocks or failed7.
Record one consolidated result, then continue useful same-problem numerical or
precision work if needed; no new user approval for ordinary authorized methods.

## Consequences and revisit conditions

This comparison may reduce cost faster, stagnate, fail or find another local
branch. It gives no global feasibility certificate. Historical ADR0385 exact
qualification failures and ADR0386 dimension regression remain; the padded
variant and current epoch/spans must pass fresh
artificial qualification. Existing ADR0393 profile disagreement is unresolved.
A nominal root alone is not target confirmation, physical accuracy, M3 completion
or mission safety. Preserve all negative outcomes and review actual evidence
before choosing a further numerical recipe; do not change tolerances for success.

## Evidence and verification

Design only: no new optimizer, native/SPICE evaluation or integration here.
Use pinned installed SciPy sources `optimize/_lsq/trf.py`, `common.py` and
`least_squares.py`, plus ADR0399's saved pilot diagnostics. Check facts, links,
unchanged runtime/history, diff and strict OpenSpec before implementation.
Qualification and retained execution results will be added after verification.
