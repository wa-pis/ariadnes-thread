# 0457 — Balance proposal blocks while preserving strict physical acceptance

Date: 2026-12-26
Decision status: superseded (prospective E47 numerical policy only; historical E46 recipe retained)
Implementation: qualified E46.4; complete frozen portable/live/native qualification and guarded receipt pass; distinct E46.5 physical execution pending
Scope / milestone: E46.4–E46.5 / M3, existing seven-control continuation
Base revision: 7eb0a548a0c1400f0ebae3446e475958b1dcdd83 (audited partial-result commit)
Related OpenSpec: [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes: [ADR0456](0456-continue-accepted-seam-with-verified-surrogate.md), proposal-objective choice only; all physical construction, acceptance, refresh, reuse and confirmation decisions retained
Superseded by: [ADR0460](0460-constrain-closure-aware-trajectory-corrections.md), prospective E47 proposal policy only; E41–E46 receipts and all physical gates remain unchanged

## Context and constraints

The [audited partial E46 execution](experiments/0456-cancelled-run/result.json)
contains three complete T2 sensitivity probes and zero accepted corrections.
The -0.25-degree departure-azimuth probe improves actual position/speed by
100,364,384.015172 m / 8.568515958943 m/s. Its initial surrogate already
predicts robust joint progress. The original scalar optimizer instead chooses
speed worsening for a larger position gain. Gate-normalized position/speed
norm ratio is 147.040457: the squared objective strongly favors position.
A completed current response does not exist; its physical rank is unknown.
This selection defect and stale-predictor error are separate issues.

The user authorizes autonomous method adaptation and qualified execution in
this fixed scientific contract. Preserve d0004-t0001, 2000/500 kg vehicle,
forces, kernels, dates, seven controls, profiles, native epoch/domain checks,
all state/mass lineage and scientific tolerances. No arbitrary research quotas
or periodic automation. Never resume consumed E41/E45/E46 outputs or promote
a sensitivity observation into an accepted correction.

## Options considered

A [saved-model comparison](experiments/0457-proposal-design/interpretation.md)
uses the pinned existing SciPy SLSQP, authentic physical operands and genuine
raw returns, with zero native arcs:

| Proposal method | Fine position reduction (m) | Fine speed reduction (m/s) | Original strict prediction gates |
| --- | ---: | ---: | --- |
| Original objective + four descent halfspaces/final norm check | 39.530 | 0 | refuse |
| Relative block objective alone | 2,438,324,162.714 | 428.543099097 | pass |
| Original objective + four exact norm constraints | 2,525,894,883.635 | approximately -2.05e-12 | refuse |
| Relative objective + four exact norm constraints | 2,438,324,162.714 | 428.543099097 | pass |

A componentwise box also excludes the already useful physical probe (six
violated component bounds); block-norm improvement need not improve every
Cartesian component. Extra nonlinear constraints show no benefit on this
instance. A full response refresh could improve the predictor but does not
address the measured objective imbalance itself. A new optimizer/backend,
variational subsystem or mission change is unnecessary for this first test.

## Decision and rationale

Adapt the existing `numerics.solve` with keyword-only `balance_blocks=False`.
The legacy default/absent recipe retains exact existing arithmetic and receipt
shape. The maintained E46 caller selects `True` and records
`objective_kind="relative-block-v1"` on every return, including early stops.
Current E46 producer and independent cold replay require that exact recipe;
legacy E41 callers and records retain their original contract.

For the original signed gate-normalized baseline r and fine response B:

    s_b = max(1, norm(r_b)), b = position or velocity
    objective_r_i = r_i / s_b
    objective_B_ij = B_ij / s_b
    minimize 1/2 * norm(objective_r + objective_B*z)^2

Pass this temporary objective workview through the existing common scalar
normalization, analytic gradient, SLSQP, represented-domain ray contraction
and status9/32-ULP batch continuation. Keep the existing D control scales,
trust box and physical linear constraints. Do not invent user weights, mutate
an observation/model, or rescale physical residuals, noise or acceptance gates.
Cold ledger replay derives the same scales from the original frozen baseline,
checks recipe, common normalization, objective/gradient and continuation, and
never imports an optimizer. Unknown/typed-invalid recipes refuse.

All original fine/coarse forecasts and actual `step_result` checks use their
original physical operands. Both blocks must close or satisfy their existing
strict prediction/progress gates; a closed block cannot reopen. A passing
full T2 alone earns T3 with common actual T2 cutoff/mass. Every profile,
native endpoint, geometry, collision, eligibility and fuel gate remains.
Seam/profile gates are 10 m / 1e-4 m/s / 1e-6 kg; final actual unreset orbit
confirmation is 1000 m / 0.01 m/s. Good-Broyden learning, event-driven response
refresh, exact physical reuse and no-reset confirmation remain ADR0456.

The current E46 source review may additionally admit only the changed
`research_e41/numerics.py` objective/ledger adaptation. This is separate from
and must not widen the historical E45 whitelist. Independently review the
exact old/new source pair and unchanged physical helpers/default branch;
source-name admission alone grants no executable authority.

## Consequences and revisit conditions

This saved instance produces a robust proposal in 28 SLSQP evaluations; coarse
forecast is 2,438,338,422.970130 m / 428.544703757646 m/s reduction. These are
predictions, not a propagated result or global-convergence guarantee. Its
quarter-forecast actual thresholds alone are 609,581,040.678 m /
107.135774774 m/s unless closure occurs. Do not assume it will pass T2.

Relative weighting can still select a future trade-off. Original prediction
and physical gates remain decisive; retain failures, refresh only under the
existing declared events, and distinguish a measured local stall from global
mission infeasibility. No extra inequalities are justified yet. Revisit only
from actual proposal/trajectory evidence, without changing mission or gates.

## Evidence and verification

- [Prototype report/raw returns](experiments/0457-proposal-design/report.json)
  and [file pins](experiments/0457-proposal-design/files.json). B/C/D call
  timings are warm; A includes import overhead. This is not a speed benchmark.
- Before completion: independent artificial objective/gradient oracle,
  unbalanced counterexample, closed/zero blocks, default receipt parity,
  malformed/unknown/tampered recipe/common/gradient refusal, zero-import cold
  replay, maintained controller selection and source-admission counterexamples.
- Statically authenticate current saved domain before costly qualification;
  then focused tests, Ruff, strict OpenSpec and frozen complete portable/live
  Make with fresh current-source review/native packages/guarded receipt.
  Reuse that same live-generation evidence; no separate duplicate collection.
- Publish and verify current dev, preflight a distinct output/claim pair, run
  from the unchanged accepted center with existing physical entry and audit
  saved results independently. Continue to actual accepted progress/confirmed
  unreset closure or measured justified refusal. Preserve every partial/failure
  and report actual resources; physical validation/task3.9 remain separate.


### Implementation preparation and focused checks

At published design `3f4918b`, only `numerics.py`, `continuation.py` and
`continuation_entry.py` change production behavior. Independent AST/source
review confirms the original physical forecast body, progress/profile/domain
checks, raw SciPy retention semantics and all 167 other production files remain
unchanged. Current source compatibility matches the actual static inventory;
historical E45 whitelist is byte identical. The saved prototype command also
passes the actual pure 4,398-segment trial-plan domain without an optimizer,
SPICE or integration.

The 32 artificial/default/cold tests pass. Its first 31-pass/one-failure run had
an incorrect zero-baseline test expectation; the corrected test preserves
legacy admission. The first scoped Ruff encountered an ordinary cache-write
permission error; no-cache Ruff passes. A broad integration attempt passed 42
cases before intentional interruption during an unchanged full-volume detached
entry path; defer its remaining expensive cases to the single mandatory full
Make, not an arbitrary research quota or a scientific failure. It is partial,
not a passing full suite. Two new source-scope tests then pass after correcting
one expected-message assertion to the existing earlier descriptor guard.
Preserve all original logs and declared interruption. No production/gate change
was needed for those test expectations. Global no-cache Ruff, diff and strict
OpenSpec pass. Freeze all checkout bytes/index/status/HEAD through the complete
portable/live run before calling this implementation qualified.


### Completed E46.4 qualification

[Qualification](experiments/0457-qualification.json), SHA256
`0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d`,
and [verification](experiments/0457-qualification/verification-index.json)
retain the exact complete Make: 12,329 portable passes, 53 historical skips,
532 live passes with no skips; all 4,724 checkout entries, index, status and
HEAD are identical through both lanes. Independent source/API review and
current inventory agree: exactly three production files changed from the
previous E46 qualification, 167 unchanged; historical E45 admission remains
unchanged. No physical helper, forecast, gate, kernel or vehicle change.

The same fresh live pytest-832 generation supplies the complete fixed native
package (8,796 arcs / 17,590 controls / nine origin controls) and partial
dynamic package (50 arcs / four controls / two zero-ODE calls). Both saved
independent audits pass; the dynamic manufactured-prefix stop is intentional,
not full-mission evidence. Native packages are retained losslessly, not
recollected. One guarded actual receipt replay passes with zero scientific
imports and all 1,623 claims unchanged; actual outer exit is zero.

Measured aggregate Make wall/CPU is 9108.576532709063 / 9040.582451 s, peak
RSS 1,943,699,456 B; lane CPU/RSS and SPICE query count are unmeasured.
Separate receipt replay wall/CPU is 184.79351112502627 / 181.469708 s,
RSS 1,178,992,640 B (outer real 184.95 s). These are qualification costs,
not physical progress. Original failed focused assertions/cache warning and
the declared 42-pass partial integration interruption remain retained beside
the successful full checks. No full suite was repeated for this prose.

Publish and verify this qualified implementation/Q before the distinct E46.5
preflight and actual continuation. Accepted center/fuel and all mission/gate
conditions remain unchanged; no native mission result or closure is claimed.
