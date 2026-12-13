# 0381 — Test the saved affine command model before more native targeting

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted as a bounded diagnostic design
Implementation / verification: E28.2/E28.2a qualified; E28.3 consumed once in [ADR0382](0382-record-the-saved-affine-box-exclusion.md)
Scope / milestone: M3; saved-data model diagnosis, no physical command admission
Base revision: `dbcc34880d87fa1c6ddd44c06f44e52c3103adc3`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e28--diagnose-the-saved-affine-model), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-diagnose-the-saved-affine-model-without-native-work)
Supersedes / Superseded by: none; preserves [ADR0380](0380-record-confirmed-native-continuation.md)

## Context and constraints

E27 returned and replayed a real command but stopped at its work limit, with
78046376.661 m / 4302.204227 m/s miss and 500.432611 kg final mass above 500 kg dry.
This is not convergence or infeasibility evidence. The final complete Jacobian
is J9 at returned row126, from probes127–138. J8 predicted the preceding step;
it is not the final-point model. All original physics, epochs, target, six chart
controls and terminal / repeat / local-progress gates remain unchanged.

Question: **Does this particular final-point affine model predict a command
meeting both terminal blocks anywhere in the existing feasible chart box?**
This tests whether more work on this model is justified; it does not test global
physical reachability. No numerical experiment is performed by this decision.

## Options considered

- Another short TRF continuation: does not isolate a cause and is prohibited in
  the remaining original window. A work-limit stop alone does not justify it.
- Immediate multiple shooting or basin search: plausible future methods, but a
  larger implementation before checking an already available six-variable model.
- One bounded affine least-squares diagnostic with an independently checked lower
  bound: uses saved measurements and installed SciPy, with zero native work.
  Select this smallest discriminating step; omit SVD plots and new frameworks.

## Decision and fixed inputs

E28 is one saved-data diagnostic campaign, not a new command constructor.
Authenticate [the closed E27 capsule](experiments/0380-native-continuation-evidence.zip)
SHA256 `bcb14626f8f6a93da6bde14682f4bd4c47ee38ed9c7e6d4cbf1837246a73f23e`,
its 348-member manifest, request, raw result, independent audit and source joins.
Pin row126, J9, all twelve original probes, raw `bounds.lower_hex/upper_hex`,
`h_hex`, scaled-residual words and unchanged original input capsule identities.
No alternate row, probe, matrix, box, seed or tuning after seeing the answer.

Independently reconstruct each actual-offset secant from saved binary operands
and verify its single-round `matrix_hex` word. Then interpret **that recorded
rounded J9 matrix** as exact rational operands throughout the certificate.
Let x0 be saved row126, r its stored scaled-residual words, and J this matrix.
The model is q(d)=r+Jd, d=x−x0, with the original closed inset bounds l<=x<=u.
Position components are scaled by 1000 m; velocity by 0.01 m/s. This is a model
of rounded stored residuals, not an exact-SI or native closure certificate.

Use one pinned SciPy1.17.1 `lsq_linear` call: method=bvls, lsq_solver=exact,
max_iter=100, tol=1e-10, verbose=0. Solve with z coordinates and D=diag(h):
A=J D, b=−r, bounds=(l−x0)/h,(u−x0)/h. These floating transforms are numerical
preconditioning only. Reconstruct the delivered binary x exactly as produced;
never clip or retry it. All certificate arithmetic uses the actual delivered
x words and original x-chart bounds, not a mixed rounded z-chart box.
Preserve the actual solver status, iteration count and all returned diagnostics.

## Independent decision and certificate

A separate saved-only checker must authenticate original operands without
importing producer arithmetic. Evaluate delivered d, q, both squared block norms,
C(d)=q(d)^T q(d)/2 and g=J^T q(d) using exact rational binary operands.
A feasible delivered point is an **affine witness** only if each block norm is
at most 1 separately and original chart/mapping/mass/coast checks pass. C<=1
alone is insufficient. Neither a witness nor solver success admits native work.

For this convex quadratic, every box point y satisfies
C(y−x0)>=C(d)+g^T(y−x). Therefore retain the exact supporting lower bound

`L = C(d) + sum_i g_i * (b_i - x_i)`,

where b_i=l_i for g_i>=0 and b_i=u_i otherwise. This supporting bound is valid
irrespective of solver convergence. Strict **L>1** excludes both-block closure
only in this fixed affine box, because both block norms<=1 imply C<=1.
Invalid delivered mapping or failed identities yield refusal. Without a valid
witness or strict L>1 certificate, equality, a nonclosing minimizer, weak bound
or solver limit yield inconclusive, never physical infeasibility. A valid exact
certificate remains decisive for this affine box regardless of solver status.
Preserve exact zero gradients/norms; add no epsilon to a gate.
The box is broad and affine extrapolation may be poor: neither the exclusion
nor witness establishes nonlinear feasibility, even if retrospective checks pass.

Report saved nonprobe prediction histories only against their corresponding
prior centers / matrices; do not fit final J9 backwards to selected outcomes.
Reuse retained auditor facts, with no second fit, response selection or tolerance
change. Keep local usefulness (>0.001 / >=0.25 / both SI blocks), global seed
improvement, affine classification and physical target closure separate.

## Qualification, budgets and stopping

Implementation must reuse the maintained capsule admission / saved-data entry
and installed dependencies; no new wrapper chain, process framework or backend.
Extend the existing research entry with an explicit saved-only mode rather than
silently changing E26/E27. Producer and checker remain arithmetically independent.
Before retained use, qualify the actual cold path on artificial closed capsules:
analytic affine witness; analytic box exclusion with exact bound; C<=1 but one
block>1; weak/equal bound; rank deficiency; exact zero; rounded near-bound words;
bad identity/matrix/row joins; iteration/time failure and forbidden native import.
Verify independent analytic oracles and strict preservation of E26/E27 behavior.
Run targeted and frozen mandatory portable/live/Ruff/strict checks, retaining logs
outside checkout; commit/push qualification before any retained diagnostic.

Future execution is one exclusive producer (120 s, one 100-iteration linear
solve), one conditional independent checker (60 s), and an inclusive 240 s
parent with active watchdog/readback/cleanup. At most the fixed six-variable
matrix / twelve probes / existing 18 objective requests may be interpreted;
read only admitted capsule members under a 256 MiB decompression cap, not all
snapshots. Zero native, SPICE, trajectory integration or nonlinear optimizer calls.
These are conservative startup/admission bounds for a 6x6 saved model, not an
assertion of measured runtime; full-volume artificial qualification must enforce
them. Preserve the first result/failure and all identities, without retry.

The original six-hour window authorized only E28.1 design and ended at18:05:31
Europe/Samara. On2026-12-13 the user renewed authority for E28.2 implementation,
artificial qualification, documentation and commit/push. E28.3 retained use remains
separately reserved and unstarted; automation remains PAUSED. No native continuation
or automatic extension of the original window follows this implementation.

## Consequences, sources and verification

A verified affine exclusion would justify investigating model locality / another
basin rather than repeating this model toward an impossible affine endpoint.
A witness would justify designing a separately bounded prospective physical
check; it is not such a check. An inconclusive result motivates reviewing the
bound/model, without automatic budget escalation or a reachability claim.
Multiple shooting can introduce numerical patch-state variables with equality
continuity constraints without adding physical controls; changing actual hardware,
epochs, target or maneuver freedom still requires the user's choice.

[SciPy1.17.1 least_squares source](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/least_squares.py)
distinguishes a work-limit status from convergence. The pinned
[linear solver source](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/lsq_linear.py)
defines the bounded convex problem and BVLS; its numerical result is not our
independent certificate. [JPL methodology, section2.6.5](https://descanso.jpl.nasa.gov/monograph/series12/LunarTraj--03Chapter2Methodology.pdf)
describes differential correction and basin dependence; it does not promise
convergence for Ariadna's fixed transfer. These sources motivate method choice,
not physical validation. The supporting-bound argument above follows directly
from the nonnegative quadratic remainder, and has independent analytic tests.

The original design review verified saved identities / row and matrix lineage, mathematical
argument, source meanings, local links, protected history/source/evidence, diff
and strict OpenSpec. That design-only stage performed no implementation or
calculation. E28.2 qualification will be recorded below after the mandatory
frozen portable/live/Ruff checks; previous qualification remains historical.


## Implementation qualification — 2026-12-13

E28.2 extends the maintained native research entry with explicit `affine-run`,
`affine-solve` and `affine-audit` modes. The fixed BVLS producer and separate
Fraction checker reconstruct original actual-offset secants and certify the
recorded rounded J9 on the delivered binary x chart. Witness, strict box exclusion,
inconclusive and refusal remain distinct; no physical command is admitted.
The saved history is retained from the corresponding historical audit, without
refitting J9 backwards. Producer diagnostics, first failures and identities persist.

Artificial qualification exercises the actual cold parent/producer/checker with
142 rows,10 Jacobians,18 objective requests and348 payload members including320
unopened snapshots. The manufactured capsule was136897612 bytes; admission opened
37 distinct members and decompressed1156134 bytes; the cold episode took0.705s,
inside unchanged120/60/240s caps and the256MiB decompression limit. No archived
factory or source executes. Independent analytic witness/exclusion/inconclusive,
exact-zero/rounding/boundary, corruption, deadline and forbidden-import tests pass.

Two compatibility defects exposed during qualification were repaired without
changing scientific gates: deadline addition can round beyond its exact declared
budget, so construction rounds inward only when necessary; an overlapping parent
alarm could interrupt child reaping, so cleanup defers that alarm until the killed
child is reaped and both pipes close, then restores the original signal mask.
Artificial old/new mode regressions verify the unchanged strict budgets, complete
and partial audits, causal receipts and durable timeout refusal. Earlier failing
development logs remain in the new evidence capsule; no old evidence was rewritten.

[Qualification](experiments/0381-qualification.json),
[closed source/test/check evidence](experiments/0381-qualification-evidence.zip),
[targeted log](experiments/0381-targeted-tests.log) and
[full log](experiments/0381-required-tests.log) bind the eight changed runtime/test
files to base17718aeb0db91b647ad17aa8da0923b8334398de. Targeted338 tests pass;
230 core/auditor results are console-reported explicitly,102 cold/legacy and6 shared
watchdog results have raw logs. Mandatory `make check` exits0 in909.269s:
9186 portable,42 existing archival skips,413 live and Ruff PASS. Before/after
snapshots of2078 tracked/untracked nonignored files, Git status/staging and HEAD
are identical. Only established live regression uses native/SPICE resources;
no retained E28 solve, new mission propagation or physical qualification occurred.

[Implementation checks](experiments/0381-implementation-verification.json) verify
strict OpenSpec, local links, protected history and original44 physical source
pins. E28.2 is qualified; E28.3 remains separately reserved and unstarted.
Automation stays PAUSED; target closure, physical accuracy, safety and M3 remain open.


## Retained-admission correction — 2026-12-13

After the user authorized E28.3, a read-only comparison with the closed0380
receipt metadata found that its external caller, finalization, outer-observation
and preflight schemas are E27, while the artificial fixture and saved admission
incorrectly required E26. Internal episode/claim/phase schemas really remain E26.
No retained mode, linear solver, SPICE or integration was executed; E28.3 is not
consumed. The original qualification proves its artificial paths, not this real
schema binding. Preserve that qualification and correct only these four external
schema requirements and manufactured records, adding reidentified wrong-version
refusal tests. Requalify the cold/legacy path and mandatory frozen portable/live/
Ruff/strict checks, then commit/push before the single retained diagnostic.
No new formula, physical operand, scientific gate, budget or retry is introduced.



Correction qualification exposed two independently reproduced lifecycle problems:
a timeout can interrupt child creation before cleanup owns its handle, and an
alarm delivered via another thread bypasses a main-thread signal mask. The shared
watcher therefore defers the Python alarm handler across creation and cleanup,
then restores/delivers it after ownership or reaping; an existing first failure
is preserved. The existing watchdog restores inherited/pending mask state inside
its protected scope. Deterministic main/worker delivery, inherited-mask and pending
entry tests verify the whole path. An unsafe process-directed signal in the pending
test itself killed the second portable run; that oracle now runs in an isolated
child and targets the blocked main thread, with an unblocked worker present.
Preserve both failed full runs and isolated reproductions without relabeling them.
No process/scientific budget is increased and no retained E28 attempt has started.


The next full run exposed an artificial negative-test clock oracle error: adding
1320 s rounded the fabricated end inward, leaving exact elapsed 1320−2^-40 s.
Acceptance was correct. Only that manufactured timestamp now rounds outward with
`nextafter`; an independent Fraction postcondition verifies elapsed>=1320 s.
The production timing predicate and all caps remain unchanged. Preserve this
third failed full run and its exact artificial reproduction alongside the first two.

The fourth full run passed9195 portable tests but two existing UI Calculate waits
hit their30s harness cap before the scenario's existing300s search cap. Test-only
Calculate waits now use that scenario budget plus the existing30s rendering grace;
ordinary reruns keep30s. All real search/sampling/provenance assertions and candidate
budgets remain. A subsequent targeted slider timeout did not reproduce in one
instrumented isolated check (slider0.382s, clocks agree within22µs). Preserve that
failure too: no causal explanation or permanent UI fix is claimed. One instrumented
group and the uninstrumented full suite below qualify the current code, not a UI SLA.

[Correction qualification](experiments/0381-admission-lifecycle-qualification.json),
[closed correction evidence](experiments/0381-admission-lifecycle-qualification.zip),
[targeted log](experiments/0381-admission-lifecycle-targeted.log) and
[full log](experiments/0381-admission-lifecycle-required.log) pin twelve runtime/test
files against base f7921727a14defaa100ff61fa72e6aca2e25abad. All 176 targeted,
9195 portable, 42 existing archival skips, 413 live and Ruff PASS. Mandatory full
`make check` exits0 in899.993s with identical before/after
snapshots of 2083 files, HEAD, status and staging.
Read-only metadata review verifies 45 joins against the actual pinned E27 capsule;
independent review accepts the scoped main-thread watchdog route. This is not a
hard-real-time or arbitrary external-signal guarantee. Established live regressions
use pinned SPICE/native resources; retained E28 solve/native/SPICE/integration
counts remain zero. [Document checks](experiments/0381-admission-lifecycle-verification.json)
verify links, strict OpenSpec, old evidence/history and original 44 physical pins.
E28.2a is qualified. The user authorized the single E28.3 on 2026-12-13;
commit/push this correction before dispatch. Automation remains PAUSED.


E28.3 was consumed once after the qualified correction push. [ADR0382](0382-record-the-saved-affine-box-exclusion.md)
records an independently verified exact affine-box exclusion; no physical successor
or nonlinear infeasibility claim follows. Earlier preparation states above are historical.
