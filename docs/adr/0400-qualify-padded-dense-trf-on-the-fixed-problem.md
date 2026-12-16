# 0400 — Compare dense bounded TRF on the same orbit problem

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted
Implementation: complete; artificial/static/live qualification passed, retained campaign pending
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
only fully successful eligible block6 supplies the first retained exact campaign's
explicitly pinned seed. The generic loader authenticates declared allowed
eligible parents; it does not globally hardcode this archive. No fallback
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

The original design step performed no new optimizer, native/SPICE evaluation or integration.
Use pinned installed SciPy sources `optimize/_lsq/trf.py`, `common.py` and
`least_squares.py`, plus ADR0399's saved pilot diagnostics. Check facts, links,
unchanged runtime/history, diff and strict OpenSpec before implementation.
Qualification results are recorded below; retained execution remains a separate campaign.


### Qualification observations before full verification

The first producer-only artificial focus retained31passes/twofailures in70.24s.
The padded m7 analytic interior-GN regression, genuine near-bound physical root,
seam algebra, full239/717 accounting and negative integrity paths passed. Two
additional affine exterior/truly rank-deficient cases reached the unchanged18
request cap with status0/successfalse and optimalities6.65305e-5/1.04622e-5,
not the original1e-8 KKT threshold. The initial assertion that all these cases
must be stationary within18 was unsupported; preserve that failed hypothesis
and exact first log/source. The regression for these two cases must explicitly
require bounded nonconvergence, independently measured KKT failure at the same
threshold and honest false success/closure claims. It cannot accept any outcome
conditionally or loosen KKT/mission tolerances. The positive interior/near-bound
root oracles stay mandatory. This comparative method is not qualified as a
universal solution for truly rank-deficient augmented trust subproblems.

The first cold-entry focus retained21passes/one test-expectation failure in
782.64s. A coherent failed-parent capsule was correctly refused before the
factory/solver and before any raw result existed; the test incorrectly required
that nonexistent raw result. The test-only repair binds the actual failed-phase
receipt, request/stdout/child-exit joins, absent raw/snapshots/admission/audit and
unimported factory. The isolated repaired case passed in113.96s; no runtime,
scientific tolerance or failed evidence changed. The frozen mandatory full suite
will exercise all22 cold cases again on the final implementation/test tree.

### Completed E29.21 qualification

[Qualification metadata](experiments/0400-qualification.json),
[common evidence](experiments/0400-padded-exact-qualification-evidence.zip) and
[cold evidence](experiments/0400-padded-exact-cold-evidence.zip) retain the exact
measurement, sources, inputs, failures and successful verification. Measured
base is e1d5b0e7c68054c6f81e5b44f1198fb4d801ca54 with the retained implementation
patch, not a falsely claimed clean runtime revision. All66 runtime SHA256 pins
identify the qualified code; original44 physical sources/15 resources/four Conda
records, environment and moon_to_mars.py are unchanged.

Authenticated saved block6/anchor832 static guards passed before full qualification
with zero factory/SPICE/native/optimizer work. Producer33 and separate checker42
focused cases pass. Cold focus21pass/1failure and repaired-case1pass remain
separate evidence; the final frozen full run passes all22 cold cases on the
final test source, including the two-block old→padded→padded chain, full239/717,
partial failures, deadline handling, legacy/source/return refusals and preserved
false precision flags. Positive pinned SciPy interior/near-bound root oracles
pass; the two capped negative analytic cases retain their unchanged KKT failure.

Actual make test in pinned Conda passes10139 portable cases/42 existing opt-in
archive skips and413 live cases. The entire2242-file checkout and Git status
remain frozen for3431.803414959s, exit0; no global owner time limit was imposed.
Ruff, diff, protected-model and strict OpenSpec checks pass. No retained scientific
campaign, target confirmation, physical accuracy or mission safety is claimed.

The first evidence publisher refused a137107308-byte ZIP_STORED artificial input
because it mistakenly applied Git's100MiB final-file boundary to a nested input.
The external packaging-only repair retains original256/320MiB validated role
caps and exact nested bytes while requiring each final ZIP below100MiB. Exact
first source/tool transcript and repair selfchecks are in the common evidence;
no runtime, tolerance, scientific calculation or full-test rerun changed.

Next E29.22 uses a fresh pinned request from published successful block6, after
qualified commit/push. Keep all original inputs/gates and once-only same-block
confirmation, audit every closed block and continue under ADR0388 without a
global compute/block-count cap. Failed7 remains inadmissible. Historical0393
profile disagreement is still unresolved; this qualification does not resolve it.
