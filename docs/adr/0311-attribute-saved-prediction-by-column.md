# 0311 — Attribute the saved prediction by column

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted under standing bounded research authority
Implementation: design complete; worksheet and artificial checks pending
Verification: source/input identity and independent design review; no attribution run
Scope / milestone: M3 saved-data diagnosis, no new physical experiment
Base revision: `a2e66f5f0e2adf3e29708290ebd36e99c3371b60`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#saved-column-attribution-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0310](0310-measure-fixed-directional-mismatch.md) measured disagreement
between saved J81 and the same fixed direction at both specified scales. It
cannot identify an erroneous column or cause. Before buying more propagations,
we can identify which saved column terms produce that prediction and whether
actual finite-difference operands agree with the documented chart/source path.

## Options considered

- Retune finite differences or restart optimization now: defer; no cause or
  tested numerical replacement has been established.
- Reuse the two authenticated archives in one small stdlib report: selected;
  expose the prediction's operands and cancellation without another propagation.
- Add a new campaign/controller or general sensitivity framework: reject;
  six columns and two already recorded spans do not need either.

## Decision and rationale

Freeze [input/source pins](experiments/0311-column-attribution-input-pins.json):
ADR0306 ZIP/raw member and ADR0310 ZIP/raw member, with CRC/manifest checks.
Read only base81, six ordered one-coordinate probes82..87, direction-defining88,
and the six completed E6 rows. Verify exact coordinate/control words, context,
target, chart/source identities and scaled residual ordering before arithmetic.
Read three named installed SciPy1.17.1 source files and two retained worksheet
sources, all hash-pinned; inspect these files as text, never import SciPy/project
or scientific runtime. No kernel/resource load or rehash is needed for saved math.

Bind r0 to E6's first baseline, requiring its frozen x81/context/scales and
saved residual equality to archived81. For column j retain actual saved
h_j=x_(82+j),j−x81,j and residual differences; form J_ij=delta_r_i/h_j.
Exactly one coordinate must differ in each ordered probe. Zero/nonfinite h,
ambiguous ordering or changed identities refuse analysis without dropping or
zero-filling a column. Use actual stored control deltas, with angles in radians
and burn durations in seconds; chart coordinates2/5 remain dimensionless.

For each s=1 or1/4, use the actual E6 span q_s=x_plus−x_minus and retain the six
signed column terms C_ij=J_ij*q_s,j/(2s). Report scaled terms and separate SI
position/velocity vectors, their sums and the existing measured response and
prediction. Normalization is by2s, not norm(p); these are finite responses,
not true unit-direction derivatives. Report six signed contributions to the
scaled linear cost slope r0 dot C_j, plus their sum. Source-text readback follows
relative diff_step=1e-4 through least_squares/VectorFunction/_numdiff, including
sign, zero-step fallback, bounds adjustment and actual rounded denominator;
do not assume ideal h or replay/replace the optimizer.

Optional descriptive ratios (step relative to x/p or contribution cancellation)
require a finite nonzero denominator; otherwise retain null plus a reason.
A zero q component or zero residual-difference column is valid and contributes
exact zero. Ratios/rankings are descriptive, never grounds to identify a bad
column, omit a term or choose a new step size. Do not rank discrepancy by column:
only the total measured directional response is available for comparison.

Completion requires all six column sums reproduce both retained normalized
predictions within the existing dimensionless1e-7 absolute plus1e-12 relative
arithmetic tolerance, elementwise abs(actual−expected) <=1e-7 +1e-12*abs(expected),
where expected is the independently reconstructed Decimal60 scaled value. Compare
full precision before SI conversion. Signed scaled-cost sums use the existing0.001 readback
tolerance from ADR0307. These apply only to saved arithmetic. Physical/replay/
integration/solver tolerances, fixed inputs and1000m/0.01m/s closure stay fixed.

Qualify the minimal worksheet and a separately written Decimal60 saved auditor
before real archived analysis. The auditor independently reconstructs columns,
terms, sums and r0 dot C_j from exact saved binary64 operands (Decimal.from_float
and hex-word checks), without importing the worksheet or sharing its arithmetic
helper. Manufactured affine/diagonal, cancelling and
zero-column, zero q, asymmetric rounded spans, bool/nonfinite/ambiguous/zero-h,
changed source/context and tampering cases must pass independent or exact-rational
checks. Keep first error, fresh full logs/results and source pins. Then one report
process and one separate independent audit each have an enforced external60s
limit, including their own final writes. The finite work is8 prior records,
6 E6 records,6 columns and2 spans; retain full evidence without byte quotas.
These watchdogs catch runaway code, not statistical uncertainty. No elapsed
model-preparation estimate is a scientific gate; avoid another administrative
budget campaign. This design stage runs neither process nor manufactured tests.

## Consequences and revisit conditions

This can expose dominant predicted terms, cancellation, step magnitudes and
source/operand inconsistencies. It cannot infer individual column error from
one measured direction, separate truncation/nonlinearity/deterministic integration
error, prove a derivative/minimum/infeasibility or select a feasible command pair.
Do not add scales, SPICE/native work, integrations or optimizer calls, change
settings, or repeat E6/audits under this contract. A new physical diagnostic or
method change needs its own justified contract and applicable checks.
Automation may perform ordinary preparation without a new user permission.

## Evidence and verification

Current design only: pinned archives/raw/source files, independent review,
links/protected history/diff and strict OpenSpec. No new attribution calculation,
artificial execution, scientific import, SPICE query, propagation or optimization.
Runtime/tests/CI/dependencies and earlier evidence remain unchanged; full pytest
and previous successful checks are not repeated. [Design verification](experiments/0311-design-verification.json)
records the exact scope. Implementation/artificial qualification is E8; one
saved-data report/audit is E9 only after E8 and fresh input/source admission.
