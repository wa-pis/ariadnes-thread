# 0322 — Design one bounded command trial after H/16

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted as a research design; implementation/execution deferred
Implementation: E17.1 documentation only; E17.2/E17.3 not started
Verification: source/saved-evidence and independent design review; no numerical test
Scope / milestone: M3 exploratory command fitting; no production/F18 adoption
Base revision: `a4722d2768621a4a67dd1ade8ad46ea0c8c6bafe`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-bounded-command-proposal-after-the-h16-diagnosis), [full contract](../../openspec/changes/refine-physical-trajectory/design.md#one-bounded-command-trial-after-h16-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence/consumed execution remains intact

## Context and constraints

The user requests interpretation and a next-step design, without new calculations,
followed by OpenSpec/ADR, commit and push. The near-term goal remains an admissible
pair of finite-burn commands with independent audit, not a percentage score.

[ADR0321](0321-measure-sixteenth-response.md) measured the original-nominal H/16
response once. The existing values below are copied, not newly calculated:

| Centered-response contrast | Position norm, m/rad | Velocity norm, (m/s)/rad |
| --- | ---: | ---: |
| Retained D(H/4)−D(H) | 84,445,085.67067061 | 12,554.59703641021 |
| D(H/16)−D(H/4) | 8,970,452.596428625 | 791.0075965221258 |

Both baseline replays were exactly zero. A smaller observed contrast at one angle
is useful finite-span evidence, not a derivative-error estimate or six-column
repair. [ADR0316](0316-measure-fixed-angular-responses.md) already showed that a
quarter-column1 substitution partly improved old directional discrepancies but
left substantial disagreement. [ADR0319](0319-measure-profile-sensitivity.md)
changed the numerical bundle without eliminating H/H4 dependence; it does not
select the accurate profile or prove a unique cause. The tighter bundle is not
adopted. [ADR0307](0307-diagnose-saved-xtol-stop.md) established an xtol stop while
all six tail points worsened cost, rather than exhaustion of max_nfev100.
More iterations with the same model disagreement are not an evidenced repair.

The fixed81 baseline still misses by115634569.63873115m/5013.442148329756m/s, mass
600.5947859206228kg. Six existing variables describe four TNW angles and two
coupled duration fractions. Dates, phases, planes, boundary states, spacecraft,
13kernels, force and nominal integration model remain fixed. Closure stays
1000m/.01m/s with physical validity; strict M3 and independent accuracy remain open.

## Options considered

- Continue H/64/other-axis/profile ladders: may investigate derivatives, but no
  next actual command progress is guaranteed. Defer rather than make another
  diagnostic campaign a prerequisite.
- Restart the nonlinear optimizer or rebuild all six finite-difference columns:
  a larger experiment with a new complete step recipe and accounting; defer.
  One-axis evidence does not justify shrinking every relative diff_step.
- Use only the angular column: fewer assumptions, but leaves the already declared
  coupled six-control adjustment unexplored and can end at an already measured
  angular endpoint. A bounded six-control proposal is a more direct test of the
  intended command-pair problem, with actual propagation deciding its merit.
- One experimental saved hybrid model, one bounded linear proposal, one measured
  candidate: selected. Reuse installed SciPy and the existing three-arc engine;
  add no solver framework, stack, production API, quota controller or dependency.

## Decision and rationale

The linked OpenSpec design is the authoritative complete recipe. In future E17.2,
qualify a minimal saved-model/proposal path, three-row adapter and independent
Decimal60 checks on manufactured inputs only. In future explicitly authorized
E17.3, use nominal H16 for model column1 and the five old81 forward columns under
explicit uncertainty, never as an adopted Jacobian. Freeze one local envelope
from saved81→88 component magnitudes, restricting angle1 additionally to actual
H16 offsets, and intersect it with the original chart. This is a declared
proposal policy, not a numerically optimal radius or error bound.

Generate one box-constrained linear least-squares proposal with installed
`lsq_linear(method='bvls',lsq_solver='exact',tol=1e-10,max_iter=100)` under60s;
initialization also consumes the deadline. The [primary documentation](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.optimize.lsq_linear.html)
and [pinned1.17.1 source](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/lsq_linear.py)
support this small dense bounded problem. Any convexity statement belongs to that
linear proposal only. The physical transfer remains nonlinear and may be infeasible.

Before native work, freeze and independently check the final rounded parameter/
control words, actual displacement/prediction, domains and positive model decrease.
Do not re-solve or silently clip an invalid/collapsed/already measured proposal.
Require both parameter-word and actual six-control-word novelty; altered duration
fractions mapping to an old physical control tuple are refused too.
Then measure only baseline-first,candidate,baseline-last, at most3objectives/9arcs
under unchanged120s physical/180s external plus one60s result audit. Existing
10m/.0001m/s/1e-6kg replay, full mass/domain/source/settings/cleanup gates remain.
The first new baseline anchors prediction; model and candidate remain frozen.

Accept exploratory nominal-model improvement only with positive cost reductions
against both bracketing baselines above the .001 arithmetic sign margin and
actual-first reduction>=.25*predicted reduction. This new .25 policy tests whether
this one proposal is useful; it does not certify derivatives, SciPy convergence
or physical error. The independent Decimal60 decision reconstructs predicted/
actual reductions and their model-usefulness difference from raw binary64
operands, using exact Decimal('0.001')/Decimal('0.25') constants. Readback tolerance
checks reported values only; it cannot soften acceptance inequalities. Producer/
independent decision disagreement is inconclusive, stops pre-candidate admission
when encountered there, and cannot qualify improvement. Report both norms and any position/velocity trade-off, since
weighted cost may improve while one worsens. Record nominal target closure
separately under the original physical gates, even when the proxy predicts it
poorly; strict numerical/physical/safety qualification remains separate.

## Consequences and revisit conditions

This moves from explaining old secants to a falsifiable actual command-change
question. A successful trial could justify designing a later bounded sequence;
this record authorizes no automatic next candidate, adaptive backtracking,
optimizer continuation or mission claim. Failure may reflect the five old
columns, a restrictive box, local nonlinearity or other model errors; it does
not isolate the cause, prove infeasibility or justify relaxing mission criteria.
If no distinct valid predicted-improving proposal exists, stop before native work.
Preserve all negative/aborted outcomes and reconsider the model or formulation
from saved evidence. Do not silently enlarge the envelope or change physics.

Current authority ends with documentation. No B/p/scales/candidate assembly,
ratios, linear solve, response/audit arithmetic, scientific/native import, kernel
read, SPICE or propagation occurs in E17.1. Automation stays PAUSED; E17.2 and
one E17.3 require subsequent implementation/execution instructions. Within an
explicitly authorized E17.3 pipeline, passing stated prerequisites does not require
another permission request for each already scoped substep.

## Evidence and verification

Read ADR0305/0306/0307/0313/0316/0319/0320/0321, the authenticated0306/0313/0316/0321
archive text and saved summaries, the qualified existing chart/response/auditor
sources, pinned SciPy linear-solve/numdiff source, and primary documentation.
Archive CRC/pins and review use file bookkeeping only; no scientific arithmetic.
[Design verification](experiments/0322-design-verification.json) records exact
input/draft/source identities, independent scientific/design reviews, links,
WHEN/THEN scenarios, sole active change, protected history, legacy file, diff and
strict OpenSpec validation. CURRENT_STATE remains under60lines. Only new records
and current Markdown planning files change; earlier ADR/evidence, runtime/tests/
CI/dependencies and moon_to_mars.py remain intact. Runtime tests and successful
prior science/qualification are not rerun for this documentation-only stage.
