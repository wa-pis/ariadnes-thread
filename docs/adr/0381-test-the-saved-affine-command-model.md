# 0381 — Test the saved affine command model before more native targeting

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted as a bounded diagnostic design
Implementation / verification: not started; design review only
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

Only E28.1 design is authorized for the remaining original six-hour window.
No E28 implementation or retained solve is started now. Implementation/execution
requires renewed work authority after the original 18:05:31 Europe/Samara stop;
no automatic window extension or new native continuation follows this design.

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
from the nonnegative quadratic remainder, and will have independent analytic tests.

Design review verifies saved identities / row and matrix lineage, mathematical
argument, source meanings, local links, protected history/source/evidence, diff
and strict OpenSpec. No implementation, linear solve, native work, SPICE or
integration is performed. Full tests are not repeated on unchanged runtime;
ADR0379's 189 targeted / 9043 portable / 413 live / Ruff qualification remains.
