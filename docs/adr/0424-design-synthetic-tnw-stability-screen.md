# 0424 — Screen TNW arithmetic stability on artificial operands

Date: 2026-12-19 (Europe/Samara)
Decision status: accepted — isolated artificial comparison
Implementation: E31.6 design only; E31.7 not started
Scope / milestone: M3, E31; TNW construction sensitivity with fixed guards
Base revision: `f8316cbaff93f4e5f0ef61f9be0b941ac53d09b3`, clean
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [stability requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-screen-tnw-arithmetic-stability-on-artificial-operands)
Supersedes / Superseded by: none; extends the artificial cases in [ADR0423](0423-design-tnw-failure-attribution.md)

## Context and constraints

E31.5 distinguishes subtraction, represented geometry, axis construction
and rounded predicate evaluation. Its two artificial orthogonality refusals
both first reject at T/W, for different reasons. The [historical E31.3
refusal](0422-retain-e31-450-kg-result.md) has no same-callback operands:
neither the artificial cases nor the saved cutoff controls explain it.

Can one change to normal-axis construction recover the known artificial
construction case without weakening the gates or changing signed TNW
geometry? Design this as a test-only comparison on fixed artificial SSB/J2000
SI words. No saved mission control is an input to this screen. The
[legacy builder and validator](../../src/space_nav/trajectory.py) remain
unchanged. Pin the separation threshold `τ_sep` and the validator tolerance
`τ_vec` separately to their existing binary64 words (both currently
`1e-12`). Preserve the strict separation check and all inclusive validator
limits, the unit/dot/handedness order, and the original first refusal.

## Options considered

- Sweep random near-radial inputs or compare several builders. This increases
  coverage without isolating the existing reproducible construction defect.
- Replace the separator or the rounded dot guard, or substitute a normal
  on failure. These changes confound construction with admission or
  evaluation and change behavior at the safety boundary.
- Compare one shadow construction on the known fixtures, with a separate
  exact-dot observation on the guard witness. Selected: it changes one
  construction step, and each hypothesis can fail independently.

## Decision and rationale

Use the [qualified artificial fixtures](../../tests/test_research_e31_tnw.py)
and independent arithmetic from the ADR0423 approach. Freeze the fixture
IDs, ordered roles, six-word getter inputs, expected baseline distinctions
and both tolerance words before implementation. Record the binary64 relative
state once; both paths consume those same words. With exact dyadic arithmetic
evaluate `D = ||r × v||² - τ_sep² ||r||² ||v||²` on both the exact getter
differences and the represented relative vectors. A zero norm is invalid.
The normalized-cross separator of the unchanged builder must also pass
strictly. Refuse the shadow before constructing axes if either exact `D`
is nonpositive, an input or original norm is invalid, or the original
rounded separator is at or below its threshold. Preserve a subtraction or
separator disagreement as its own result, even if the original guard
accepts one of those controls.

- **Construction comparison.** On the construction witness and signed
  controls only, keep the baseline T words. Replace the direction used
  to construct W with the exact `C = r × v` of the rounded relative
  words. Form exact ratios `C_i/max_j |C_j|`, round each once to binary64
  (nearest, ties to even, with exact zero encoded as positive zero), and
  use the original norm/division pattern on
  the resulting vector to make W. The positive scaling preserves the
  direction and guarantees a magnitude-one component before normalization.
  Construct and normalize N from `W × T` in the original order; N and W
  words may differ from baseline. Submit those axes to the unchanged
  binary64 basis validator. Do not feed the result into guidance.
- **Guard comparison.** On the evaluation witness, keep the original
  axes and replay through the first T/W rejection. Compare the signed
  exact dot of those same words with the same `τ_vec`. A rounded
  magnitude above and exact magnitude at or below `τ_vec` is disagreement
  at that predicate only. Keep the original refusal and leave the
  unreached predicates unobserved. Do not use the shadow builder for
  this witness or count it as a recovered frame.

| Artificial fixture | Required observation in a future verification |
| --- | --- |
| Existing `_CONSTRUCTION` and its declared zero-body getter | Baseline first refuses T/W with exact magnitude above `τ_vec`. The construction hypothesis succeeds only if the shadow passes the same ordered validator and all independent frame checks. |
| Existing `_EVALUATION` and its declared zero-body getter | Baseline first refuses T/W; rounded magnitude exceeds `τ_vec` and exact magnitude does not. No replacement frame or later predicate verdict. |
| Existing `_SIGNED`; its positive cyclic permutation `(x,y,z) → (y,z,x)`; separate exact scales `r → 2r`, `v → v/2` applied together to `_SIGNED` | All three pass both validators and the independent signed-frame checks. Permute the ideal axes for the permutation; preserve their directions for the positive scales. Preserve signed input zero words. |
| Existing zero velocity, parallel and antiparallel cases | Zero-norm invalidity and radial geometric refusal remain distinct. No shadow frame. |
| Existing subtraction flip and both separator-disagreement directions | Preserve the stage and direction of each discrepancy, including the rounded equality at the separation threshold on the subtraction fixture. No shadow frame on these cases. |
| Exact scalar `D = 0` policy and `|dot| = τ_vec` comparison | The separation tie rejects and the dot equality itself does not reject. These are predicate tests; the design claims no vector-derived exact `D = 0` example. |

A separate cold auditor SHALL independently reconstruct the exact reference
rays `v`, `(r × v) × v`, `r × v` and apply their positive normalizations
for comparison. Verify every component of the signed direction cosines
with the existing `rtol=0`, `atol=1e-12` reference-test convention
([Tudat parity test](../../tests/test_trajectory_guidance.py)), without
requiring Tudat for this screen. Use sign-aware exact squared comparisons
of each ideal normalized component to the rational endpoints
`axis_i ± atol`; no rounded square root is needed. Also check the
binary64 candidate axes' exact squared norms against
`[(1−τ_vec)², (1+τ_vec)²]`, all exact pair dots against `τ_vec` in
magnitude, and the exact squared `T × N − W` residual against
`τ_vec²`. These are independent test checks on dimensionless axis words,
not added or substituted production guards.

Keep the test receipt small: bind the revision and fixture manifest;
retain the input/relative hex words, both exact geometry decisions, original
rounded separator and reached guard words, first refusal, shadow words
only where admitted, and exact check outcomes for each fixture. The audit
must reconstruct admission, the recorded rounded operations, comparisons
and classification without importing the shadow producer or native
dynamics, and reject omitted, substituted or altered fixture rows. A
nonreproducible baseline is an invalid comparison. An admitted shadow
that fails any check is a negative result, not a reason to tune inputs
or tolerances. The positive outcome requires recovery on the designated
construction witness, all signed controls passing, all exclusion cases
staying excluded and the guard-only disagreement confirmed.

## Consequences and revisit conditions

This comparison could show that the particular artificial construction
refusal is avoidable at the existing tolerance. It cannot certify all
near-radial states or attribute E31.3, even on a passing suite. Exact
arithmetic here is a small reference experiment, not a proposed cost or
performance contract for guidance. A future production change, retained
run, new capture or revised scientific gate requires a separate decision
and qualification. E31.3 remains consumed and unattributed; M3/task 3.9
remains open.

## Evidence and verification

E31.6 verified the design statically against ADR0423, its existing fixture
names, the pinned guard order and tolerances, and the existing signed-axis
reference test. Reviewed local links, diff and strict OpenSpec. No code,
calculation, runtime tests, SPICE, integration, new snapshot or repeat of
E31.3. E31.7 implementation and artificial verification require separate
scope; no live suite is part of this design step.
