# 0386 — Qualify LSMR for free-arrival-phase targeting

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted, conditional on the qualification below
Implementation: complete and qualified on manufactured data and required portable/live tests; retained E29.5 not executed
Scope / milestone: M3; E29.4 only; retained E29.5 remains separately reserved
Base revision: `4c626409316c1bdcea6ead789dfd34330da46268` plus the uncommitted prototype pinned in ADR0385
Related OpenSpec: [research requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [E29 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting)
Supersedes: [ADR0384](0384-design-one-free-arrival-phase-campaign.md) numerical solver recipe only; every other campaign clause remains binding
Superseded by: none

## Context and constraints

[ADR0385](0385-record-incomplete-orbit-targeting-qualification.md) independently
checks the artificial bounded/exact TRF path: m=6<n=7 suppresses the interior
augmented full-rank check; after row48 a step is inflated7436x and six trials
worsen cost as predicted. This local evidence does not prove a derivative error,
mission infeasibility or that a replacement will meet the unchanged strict gate.
The user requested the next step on2026-12-15. Reversible solver qualification
is authorized; another retained search or real mission propagation is not.

## Options considered

- Keep exact TRF and increase requests: does not address the observed poor-step
  mechanism and adds physical work; not selected.
- Append an identically zero seventh residual/Jacobian row: preserves the
  mathematical objective and dense solver, but introduces padding validation,
  callback/result projections and altered SVD rounding; reserve as an alternative.
- Patch the installed or vendor-copied SciPy dimension argument: narrow mathematically,
  but adds ownership of numerical library internals; not selected.
- Use existing TRF+LSMR: preserves six residuals, the6x7 hybrid Jacobian,
  callback/result dimensions and current boundaries. Its two-dimensional
  trust-subspace step bypasses the implicated exact solver branch. It is an
  approximate internal method, with no promise of equal steps or18-call closure.

## Decision and rationale

Select the existing pinned SciPy1.17.1 TRF+LSMR path for qualification. Identify
it as `native-trf-lsmr-free-mars-phase-v1`; never relabel an old exact-TRF artifact.
Keep the boundary `f0-free-mars-phase-v1`, all seven chart coordinates, existing
six residual scales and callable dense6x7 hybrid Jacobian unchanged. Retain
method=trf, loss=linear, x_scale=(.25,.25,.1,.25,.25,.1,.25),
ftol=xtol=gtol=1e-8, max_nfev=18, verbose=0, workers=None.
Set tr_solver=lsmr and explicit tr_options={regularize:true, damp:0.0,
atol:1e-12, btol:1e-12, conlim:1e8, maxiter:7, show:false} before any run.
Seven inner iterations bound work by the parameter dimension; these algebraic
stopping settings do not assert twelve-digit physical or derivative accuracy.
Regularization shapes the internal step only; no new residual, weight, penalty,
scientific tolerance, seed, physical probe or command bound is introduced.

Keep239 evaluations/717 arcs/18 batches/four confirmation reserves and all
120/1200/1320/60/1500s clocks and16MiB guards. The independent checker pins this
recipe separately. Pin the installed LSMR and LinearOperator sources in addition
to the existing SciPy sources before cold admission; refuse drift. Old E26/E27/
E28 code and contracts remain unchanged; old exact-E29 history remains immutable.

## Bounded qualification and stop conditions

1. First use manufactured algebra only: reproduce the exact m<n branch on a
   positive-definite augmented6x7 model with an independently known interior step;
   check its cost, feasibility and first-order conditions to1e-10 normalized error.
   Cover interior/exterior, rank deficiency, zero gradient and near-boundary
   cases with real pinned TRF+LSMR; independently reconstruct residual, gradient,
   cost and the declared bounded stopping metric to1e-10 normalized error,
   verify the fixed stopping rule and derive root/active-face error bounds from
   that rule on the identified block, without assuming coordinate accuracy1e-10.
   Verify genuine statuses or explicit failure,
   finite outputs, <=18 requests and unmodified callback/status/counts.
   Limit this focused algebra stage to32 tiny solver invocations and60s inclusive;
   no archive reads, initializer, trajectory integration or SPICE.
2. Only after these tests pass, exercise the revised maintained E29 artificial
   path, unchanged known-feasible uniform-field benchmark and cold full-volume/
   failure boundaries. Preserve raw diagnostics before strict assertions. The
   existing benchmark stays0.1m/1e-5m/s,210s producer/60s independent RK4/30s
   finalization within300s,400 residuals/1206 arcs/1000000 producer and300000
   auditor RHS/2MiB. This is new-method qualification, not replay of the consumed
   exact-method diagnostic or real E29.5. No solver retuning after a failure.
3. Run targeted compatibility cases and freeze every checkout mutation for the
   mandatory `make test` portable/live lanes. Allow2400s inclusive for both lanes,
   based on the previous899.993s qualified suite plus new artificial/cold tests;
   this test-owner ceiling changes no scientific campaign clock. Keep all failed
   logs. Full-suite benchmark execution is part of qualification, not a retained
   science grant. Finish with Ruff, strict OpenSpec, links/diff/source/evidence
   checks, then commit/push the verified unit. No implementation-complete claim
   unless all mandatory gates pass.

Do not repeat or retune a failed numerical qualification automatically. Preserve
its first result and diagnose within the saved evidence; no fallback to another
method, larger budget, relaxed gate or extra real experiment is implied.

## Preserved initial oracle failure and prospective correction

The first bounded algebra run consumed three invocations in0.396586s inclusive:
two direct trust-subproblem calls reproduce the exact-branch defect and validate
the independent interior solution; the first real LSMR case then fails a newly
introduced1e-10 coordinate-error assertion. Preserve the [raw failure](experiments/0386-algebra-first-failure.txt)
and [exact original test source](experiments/0386-algebra-first-test.py.txt).
The interior result has status1,4 function/4 Jacobian calls, reported optimality
8.441028347073147e-10 and measured root error6.366651972203098e-10. Four other
cases were not run. No initializer, benchmark, SPICE or integration followed.

The initial version of item1 incorrectly treated the1e-10 independent algebra
reconstruction threshold as a guaranteed optimizer coordinate accuracy. This is
a test-contract error: bounded TRF actually tests eta=max|g_i*v_i|<gtol=1e-8,
with v_i=u_i-x_i for g_i<0, x_i-l_i for g_i>0 and1otherwise. For this identity-
column fixture, independent g_i=x_i-b_i, so |error_i|<=eta/v_i on identified
interior coordinates. For an exterior upper-face optimum, its face gap is
bounded by eta/(b_i-u_i). Null coordinates have no uniqueness guarantee.
The measured result is consistent with the fixed stop condition; it does not
establish a new LSMR defect or qualification success.

The wording above is corrected prospectively after two independent read-only
reviews. Keep1e-10 for direct known subproblem optimality and independent returned-
quantity reconstruction; compare convergence with the existing declared stop
condition and its derived error bounds. Preserve the initial rejected check as
failed, never relabel it passed. Allow one corrected artificial algebra execution
with at most29 additional tiny solver invocations and a fresh60s software-test
owner, explicitly following the test-source correction. The total invocation
allowance remains32 including the consumed3; there is no restarted scientific
campaign clock. No LSMR setting,1e-10 reconstruction threshold, strict0.1m/
1e-5m/s benchmark gate, mission gate, physical input or work ceiling changes.

An independent pre-benchmark review also found an incidental assertion requiring
an accepted intermediate callback inside a particular error range. A new solver
may legitimately jump over that range. Replace only this history assumption with
a manufactured filter/StopIteration test; preserve every final event, mesh,
witness, count, position and velocity assertion.

## Consequences and revisit conditions

The residual and independent-oracle contracts stay small. A different numerical
trajectory and changed accepted steps are expected and must be retained honestly.
New method identity/source pins prevent an old exact result from masquerading as
LSMR evidence. Full-rank algebra or artificial closure does not certify the real
Moon-to-Mars problem, physical accuracy, continuous safety or original F0.
Revisit the selected numerical recipe only if the declared algebraic, strict
finite-burn or cold process qualification fails, or measured conditioning shows a
specific need. Any later retained E29.5 still requires a qualified push and its
separate explicit execution instruction. Automation stays PAUSED.

## Evidence and verification

Current evidence: ADR0385's complete saved rejection trace and independent audit,
plus an independent read-only method/API review. No new computation is claimed by
this initial design. Append measured qualification and source/log pins after work.
The [SciPy least-squares documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.optimize.least_squares.html)
describes TRF+LSMR's subspace method; [LSMR options](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.sparse.linalg.lsmr.html)
define the bounded iterative solve. Installed1.17.1 source identities, rather than
these1.17.0-series reference pages, govern execution. No new dependency is needed.

## Qualification checkpoint before the frozen full suite

The [corrected algebra run](experiments/0386-algebra-corrected-tests.txt) passes6
cases with7 additional tiny calls,10 total including the preserved3. All five
LSMR cases report status1 and their unchanged-gtol certificates pass. Preserve
its [test source](experiments/0386-algebra-corrected-test.py.txt). A final read-only
review tightened the future-facing test guard to require verified stationarity
rather than merely print a warning for possible status2/3/4. All measured
statuses already satisfy the tightened condition; the full suite must verify
the final test version. No numerical setting or oracle tolerance changed.

The [single revised-method benchmark](experiments/0386-lsmr-benchmark-invocation.json)
passes in11.231341s inclusive with a frozen2138-file checkout. Its
[raw log](experiments/0386-lsmr-benchmark.txt), [diagnostic](experiments/0386-lsmr-benchmark-diagnostic.json)
and [independent RK4 result](experiments/0386-lsmr-benchmark-independent-audit.json)
retain3 ordinary objectives/3 Jacobians,44 ledger evaluations/132 arcs,
46 fixture residuals/138 arcs/59616 producer RHS and294912 auditor RHS/12 arcs.
Independent miss is **0.025441743203462524m / 8.889092360670999e-7m/s**, below
the unchanged0.1m/1e-5m/s gate. Nominal/tighter, independent four-event/mesh/witness,
mass and work assertions pass. Status-2/success=false is the actual callback
closure return, not a stationarity claim. The11-event observer records2 radius
updates and no exact-subproblem returns; it is not a full inner LSMR trace.

Saved-only independent review confirms unchanged goal/model/seed/inputs/bounds/
physical spans versus0385, exact phase/control/diagnostic SHA joins and source
identity before/after/audit. This demonstrates artificial qualification, not a
real mission result. Zero SPICE, kernel, real archive or native propagation calls.

The [targeted cold/compatibility run](experiments/0386-lsmr-targeted-invocation.json)
passes346 tests in263.940936s inclusive, also frozen2138files; its
[raw log](experiments/0386-lsmr-targeted.txt) includes the actual cold solver,
separate checker, full239/717 volume, error/guard cases and legacy E26/E27/E28
entries. [31 earlier request/guard checks](experiments/0386-lsmr-admission-targeted.txt)
pass. Full portable/live,Ruff/strict/source/evidence checks still precede any
implementation completion, commit or retained admission.

## Completed mandatory qualification

The [required make test run](experiments/0386-lsmr-required-invocation.json)
completed both authoritative Conda lanes in **1178.898656s** within2400s.
The [unaltered full log](experiments/0386-lsmr-required-tests.txt) records
**9442 portable passed /42 existing historical-environment skips /413 live passed**.
The2147-file checkout and Git status are identical before/after; exact manifests,
owner source and phase receipts are retained in the
[qualification capsule](experiments/0386-qualification-evidence.zip).

The full suite also executes the final mandatory-stationarity algebra test and
unchanged strict benchmark. Its [new diagnostic](experiments/0386-lsmr-full-benchmark-diagnostic.json)
and [independent result](experiments/0386-lsmr-full-benchmark-independent-audit.json)
confirm the same returned words and2.544174cm miss with3ordinary objectives.
Algebra invocations total17 across the preserved initial3, corrected7 and
mandatory full-suite7, below32. Targeted checks did not repeat that algebra stage.
The initial invalid oracle remains a failed check; its source and log are intact.

The [qualification record](experiments/0386-qualification.json) pins final source,
tests, installed solver sources, logs and all evidence. Repository Ruff and
strict OpenSpec validation pass. Final link/diff/immutable-history checks precede
the stage commit/push. Live CI used the installed TudatPy/SPICE interfaces; the
artificial E29 benchmark itself made zero SPICE calls and no retained E29.5 or
real mission search/propagation was performed. These statuses are separate.

E29.4 implementation qualification is complete. This does not complete M3/task3.9,
original F0, real-force validation or mission safety. Retained E29.5 remains the
next separately instructed bounded execution after this qualified push.
