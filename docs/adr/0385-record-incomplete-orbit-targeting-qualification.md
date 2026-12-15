# 0385 — Record incomplete free-arrival-phase artificial qualification

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted evidence; no method or budget revision selected
Implementation: working-tree prototype; excluded from this evidence-only checkpoint
Verification: targeted software checks and saved artificial audit; qualification incomplete
Scope / milestone: M3; E29.4 remains open; retained E29.5 has not started
Base revision: `c94e341708835c013cd7d65090cb88a9c779d7db` plus explicitly uncommitted source hashes
Related: [ADR0384](0384-design-one-free-arrival-phase-campaign.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting)
Supersedes / Superseded by: none; records partial qualification, preserves the design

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
about 71.182. These facts do not certify derivative accuracy. Six final rejected
trial states, steps, trust radii and raw probe-response states are unavailable.
A larger request allowance is therefore not a demonstrated solution. No
optimizer, benchmark, initializer, SPICE or mission integration was rerun for
this diagnosis or the protocol repair.

## Consequences, alternatives and next decision

Do not relax 0.1 m, mission gates or independent replay tolerances to obtain a
passing status. The saved diagnostic establishes budget termination, not global
nonlinear infeasibility or a proved derivative error. Options are to review the
saved diagnostics first, or revise ordinary solver-call allowance explicitly
within the original 239-evaluation / 717-arc / 18-batch / 1500 s shared budget.
No such revision is implemented by this record; the user-facing decision is
pending. No automatic retry, new retained experiment or automation restart.

The runtime prototype remains uncommitted while this gate is unresolved. This
checkpoint commits evidence/documentation only and is not implementation
completion or permission for retained use. Preserve earlier failures and all
original physical files; complete the mandatory checks after the approved
resolution. M3/task3.9 and original F0 remain open.
