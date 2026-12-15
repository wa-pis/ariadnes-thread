# 0385 — Record incomplete free-arrival-phase artificial qualification

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted evidence; no method or budget revision selected
Implementation: working-tree prototype; excluded from this evidence-only checkpoint
Verification: targeted software checks, complete rejection trace and saved-only audits; strict qualification fails
Scope / milestone: M3; E29.4 remains open; retained E29.5 has not started
Base revision: `c94e341708835c013cd7d65090cb88a9c779d7db`; diagnostic collection on `3a4a5b8bf4da409fafc197ab4ba4a7519e55079c`, each with explicitly uncommitted source hashes
Related: [ADR0384](0384-design-one-free-arrival-phase-campaign.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting)
Supersedes / Superseded by: none; records partial qualification, preserves the design
Follow-up: [ADR0386](0386-qualify-lsmr-for-free-arrival-phase-targeting.md) records the later LSMR remedy and qualification; this record preserves the earlier exact-method status and failures.

## Context and decision

The E29.4 prototype adds an orbital goal, deterministic initializer, seven-variable
solver observations, independent saved-evidence audit and maintained cold-entry
modes. Original six-control native rows and physical inputs remain separate.
Targeted component checks pass, but the specified known-feasible finite-burn
qualification has NOT passed. Preserve that finding; do not mark E29.4 complete
or admit the separately reserved retained E29.5. No real E29 initializer, search,
SPICE query or physical mission propagation was executed.

## Observed results and limits

The first artificial setup combined the production 1000 m / 0.01 m/s stopping
callback with the benchmark's stricter 0.1 m / 1e-5 m/s requirement. It stopped at
487.4126956610854 m. This was an inconsistent qualification setup, not evidence
of physical infeasibility. A synthetic-only wrapper at the existing solver seam
then forwarded the callback only at the original stricter benchmark target.
It changed no seed, model, solver tolerances, work caps or scientific gate.
The first two attempts lacked full saved diagnostics; those unavailable fields
cannot be reconstructed or claimed verified.

One instrumented artificial recheck after diagnostic retention was added saved
[the returned point and matrices](experiments/0385-synthetic-diagnostic.json).
It exhausted 18 function evaluations with four Jacobians, status 0 and success
false. The saved position miss is **0.13104496716811806 m**, velocity miss
**4.839827020615671e-6 m/s**. The production gate passes; the stricter artificial
position gate fails. Neither status establishes real Moon-to-Mars closure.

The [independent saved-artifact RK4 audit](experiments/0385-synthetic-rk4-audit.json)
ran once without another optimizer or producer run. Its 4096/8192 meshes used
294912 RHS calls and 12 arcs, with [durable finalization](experiments/0385-synthetic-rk4-finalization.json)
within 60 s. Four-event/mesh checks pass 0.001 m / 1e-6 m/s / 1e-9 kg.
Independent target miss at the same delivered phase is 0.1310414463725751 m /
4.839045477917823e-6 m/s. Thus the stricter position failure is independently
confirmed. Numerical replay agreement does not establish real-force accuracy,
continuous safety or mission feasibility. Unavailable native witness/tighter
records remain labeled unavailable in the audit.

The [qualification checkpoint](experiments/0385-qualification-checkpoint.json)
retains source hashes and available logs. Raw failure logs keep their original
pytest padding through narrowly scoped Git whitespace attributes; their pinned
SHA-256 values and bytes are unchanged. Root/goal tests: 58 pass. Independent
auditor: 42 unique cases reported passing. All 34 new cold-entry cases were
covered successfully before the final byte-guard patch; a 108-test correction
run also covers legacy E26/E27/E28 entry regressions. Seven final byte-guard
cases pass. The [full-volume artificial chain](experiments/0385-cold-full-volume.json)
completed 239 evaluations / 717 arcs / 18 batches / four confirmations and its
separate audit: 1033 compact checkpoints total 22848059 bytes, other output
4533800 bytes, inclusive parent 91.398498083 s. These are artificial process
measurements, not a retained experiment or runtime guarantee. The final strict
prewrite-lock patch has only targeted guard coverage; its full cold/regression
qualification and the mandatory frozen portable/live suite are still pending.

A follow-up read-only protocol review found that the original 120 s preparation
cutoff could temporarily reset across child startup and source hashing. The local
repair keeps that original cutoff through initialization and callable factory
readiness; the parent extends only on a timely atomic pinned readiness receipt.
The [follow-up checkpoint](experiments/0385-preparation-watchdog-checkpoint.json)
preserves new working-source hashes, 23 passing focused preparation/byte checks
and the earlier 14-case subset, plus the owned-file Ruff log. The final focused
command used the pinned Python with `-m pytest -q -p no:cacheprovider
tests/test_research_orbit_cli.py -k 'preparation or guard'`; 33 other cases
were deselected. Repository-wide `ruff check --no-cache src tests` also passed.
An independent read-only patch review
found no remaining confirmed blocker in this inspected handoff. This repair
remains uncommitted with the prototype; full cold/regression qualification is pending.

Read-only analysis of the saved artificial matrices found no established sign,
order or scaling defect. The final analytic phase column and gradient are
internally consistent; the final scaled Jacobian has rank six and condition
about 71.182. These facts do not certify derivative accuracy. At that checkpoint, six final rejected
trial states, steps, trust radii and raw probe-response states were unavailable.
A larger request allowance is therefore not a demonstrated solution. No
optimizer, benchmark, initializer, SPICE or mission integration was rerun for
this diagnosis or the protocol repair.

## Authorized artificial diagnostic collection

On 2026-12-15 the user selected collection of the missing rejected-trial data.
The following allowance was consumed once by the result below: one artificial
benchmark replay solely to obtain a complete trace;
this does not authorize retained E29.5 or another scientific method. Preserve
the seed, target, uniform-field dynamics, solver settings, 18 ordinary requests,
239/717/18-batch production ceilings and all strict qualification gates. Keep
the original artificial 210 s producer / 60 s audit / 30 s finalization within
300 s, producer 400 residual / 1206 arc / 1000000 RHS and 2 MiB evidence limits.

Before strict assertions, retain all native rows, orbit observations, probe
plans/responses and the unfiltered objective/Jacobian/callback/return chronology.
A test-only observer may copy actual pinned SciPy trust-step/radius locals on
exact function-code returns, with at most 256 events and no replaced function,
frame mutation, new model evaluation or changed return value. Refuse an
unexpected existing profiler; restore it on every exit. An observer failure
makes collection incomplete, preserves the first error and cannot promote
qualification or trigger an automatic retry. Observer overhead counts toward
the existing clock. Pin observer, benchmark and SciPy source identities.

The falsifiable local question is whether rejected steps reflect bad predicted
reductions, actual radius/step behavior, or exhausted requests. In particular,
the pinned bounded TRF passes original m=6,n=7 to its augmented trust solver,
whose general branch normalizes a step to its radius. Observe that branch;
do not assume it explains this case. Independently audit saved event joins,
central/one-sided probe slopes and actual versus predicted changes, without
another evaluator/optimizer. Retain sorted compact finite JSON within the same
2 MiB cap; formatting does not change scientific operands. Collection succeeds
only when its saved trace
is complete, bounded and consistent; the 0.1 m / 1e-5 m/s benchmark remains
a separate unchanged gate. Preserve every earlier artifact and outcome.

## Collected result and independently checked mechanism

The [collection checkpoint](experiments/0385-diagnostic-collection-checkpoint.json)
pins all 15 working source files and six new evidence files. The
[raw complete trace](experiments/0385-synthetic-full-trace.json) is 441571 bytes;
70 source identities match before and after the replay. Goal, model, seed,
settings and returned control/residual words match the earlier diagnostic.
No production source changed during this collection. The test observer records
61 complete events: 18 objectives, four Jacobians, four callbacks, 17 trust-step
returns, 17 radius updates and one optimizer return. No observation error occurred.

The [55 manufactured observer/auditor checks](experiments/0385-diagnostic-observers-targeted.txt)
pass, as do repository-wide Ruff and strict OpenSpec validation. The
[single benchmark invocation](experiments/0385-synthetic-full-trace-invocation.json)
finished in 16.04945225 s inclusive; its [raw pytest log](experiments/0385-synthetic-full-trace-pytest.txt)
records exit 1 at the unchanged 0.1 m assertion. Native ledger work is 71 evaluations /
213 arcs; the artificial fixture includes witness and seed, totaling 73 residual
calls / 219 arcs / 94632 RHS calls. The returned miss remains exactly
0.13104496716811806 m / 4.839827020615671e-6 m/s. Collection succeeded; strict
qualification did not. No SPICE, retained archive reads or real mission propagation
occurred. The earlier saved-control RK4 audit was not repeated.

The [separate saved-trace audit](experiments/0385-synthetic-full-trace-audit.json)
completed in 0.058773 s without a new evaluator, solver or integration. It verifies
all objective/probe/Jacobian/return joins and 34 trust-step/radius events, including
actual-offset secants, saved factorization and rounded arithmetic reconstruction.
Its checked numerical reconstruction tolerance remains 1e-10. Producer/auditor
finalization deadlines passed. All seven newly archived evidence files together
occupy 511238 bytes, within 2 MiB. Trace consistency does not prove true derivative
accuracy, mission closure or physical feasibility.

The [18-trial table](experiments/0385-diagnostic-trials.csv) exposes a concrete
local failure mechanism. All six final trials after accepted row 48 worsen cost;
both the plain-Jacobian model and SciPy's bound-scaled quadratic already predict
that worsening. Relative linear-response error decreases from 5.147102e-4 to
6.190994e-7 across those trials. The preceding accepted step 34 -> 48 has
actual/predicted reduction ratio 0.9999989583. Thus unexpected local evaluator
behavior does not explain these six rejections.

The pinned bounded/exact TRF forms a 13x7 augmented matrix, but supplies its
original m=6,n=7 to the trust solver. All 17 observed subproblems select
full_rank=false despite the saved augmented spectrum having numerical rank seven.
That branch skips the check that could accept an interior unregularized solution;
all six final trials have such a solution inside the current radius. Of 17 returned
alpha values, 15 are negative. Negative alpha alone is not a failure classifier:
one such trial was accepted. In the first trial after row 48, the unregularized
step norm is 4.708259e-8, inside the 3.458270e-4 radius. The regularized step norm
4.650508e-8 is nevertheless normalized to that radius, multiplying it by
**7436.327762**. This produces a 974.389080 m position miss, with an increase
already predicted by the model. Six rejected trials quarter the radius; the last
normalization still enlarges its step by 7.262031 and gives a 0.820616 m miss.
All returned control active-mask entries are zero; trust-radius hits are not
control-bound hits. These are observations of this pinned artificial path, not
a general SciPy correctness claim or a guarantee about a replacement method.

## Consequences, alternatives and next decision

The collection allowance is consumed; do not repeat it or the earlier saved RK4
audit automatically. Keep 0.1 m / 1e-5 m/s, mission gates, independent replay
tolerances, physical inputs and all work caps unchanged. A larger call allowance
is not the supported first remedy: the measured final trials are poor steps for
the available local model before evaluation.

The next bounded design should reproduce the augmented-rank branch on a small
algebraic example and qualify a solver-side remedy. Options include the existing
TRF+LSMR path, or a public adapter with an identically zero seventh residual and
Jacobian row, which preserves mathematical cost but changes the numerical
contract. A narrow vendored dimension correction is another option; do not patch
the installed dependency silently. No option is selected, implemented or qualified
by this evidence record. None is proved to pass the artificial gate or solve the
real mission. No automatic replay, retained experiment or automation restart.

The runtime prototype and diagnostic test helpers remain uncommitted while this
gate is unresolved. This checkpoint commits evidence/documentation only and is
not implementation completion or permission for retained use. The full frozen
portable/live suite and final cold regression have not been run on this prototype.
Preserve every earlier failure and all original physical files; complete the
mandatory checks after the numerical issue is resolved. E29.4, retained E29.5,
M3/task3.9 and original F0 remain open.
