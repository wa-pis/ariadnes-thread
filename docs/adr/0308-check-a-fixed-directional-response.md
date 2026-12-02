# 0308 — Check a fixed directional response

Date: 2026-12-02 (Europe/Samara)
Decision status: accepted under standing bounded research authority
Implementation: design complete; worksheet and artificial checks pending
Verification: independent design review; no physical or artificial execution
Scope / milestone: M3 exploratory diagnosis, not optimization or qualification
Base revision: `d51d7c2368b50cdaf056714ea69a8bb45c1b9d7f`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#fixed-directional-response-2026-12-02), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; ADR0305–0307 remain immutable

## Context and constraints

[ADR0307](0307-diagnose-saved-xtol-stop.md) found that all six final measured
trials worsen the cost while the saved one-sided secant model predicts improvement.
It did not identify a cause. More optimizer iterations do not address this
observation. The next physical question is whether a small symmetric directional
response agrees with that saved linear model at two fixed step sizes.

## Options considered

- Raise max_nfev or loosen tolerances: reject; neither tests this hypothesis.
- Recompute every Jacobian column at several scales: defer; more physical calls
  than one known problematic direction needs.
- Freeze one observed direction, two symmetric scales and repeat controls:
  selected; six objectives, no optimizer or parameter search.

## Decision and rationale

Authenticate ADR0306 ZIP SHA256
`8aa1def3091ad5bf5fc6ab0cb9837a46c5ba33c7d942c996868e26f51e9d4f1f`
and raw `episode/result.json` SHA256
`9a145c3f895db18baefabacc977100f38c9305db40c1f373de5fc2b75073bdb6`.
Use exact stored returned parameters x0=trial81, p=trial88.parameters−x0.
Do not choose bestprobe62 or normalize/reconstruct the direction from controls.
Freeze all six binary64 coordinate rows and their hashes before native work.

| Order | Fixed parameters | Purpose |
| --- | --- | --- |
| 0 | exact x0 | baseline and same-input replay |
| 1 | exact saved trial88 parameters | positive full-scale response and replay |
| 2 | x0−p | negative full-scale response |
| 3 | x0+p/4 | positive quarter-scale response |
| 4 | x0−p/4 | negative quarter-scale response |
| 5 | exact x0 | observed repeat drift |

Use the existing chart, control conversion and nominal three-arc full-force
propagator. Model,13 kernels, spacecraft, initial/target states, epochs, angles,
phases, integration profiles and all tolerances remain unchanged. No optimizer
is called or retuned. Existing X_SCALE only reports step sizes. Reject invalid
or collapsed spans/bounds/controls before native work; do not clip or add probes.

Bind r0 to the first baseline; the final baseline is only the repeat-drift control.
For scaled six-component residual r, reconstruct J81 from its six authenticated
one-coordinate saved probes using actual stored coordinate changes. For each
s=1 or1/4 retain the actual span q_s=x_plus−x_minus, measured response
A_s=r_plus−r_minus, prediction B_s=J81*q_s and discrepancy A_s−B_s.
Report A_s/(2s), B_s/(2s), one-sided prediction errors, and the even remainder
r_plus+r_minus−2*r0−J81*(x_plus+x_minus−2*x0). This last term removes the
linear effect of unequal rounded offsets; it is an observed even response,
not an independently validated curvature or second derivative.
Report all signed vectors and separate position/velocity units before scaling.
No ideal2s*p substitution is allowed for the actual rounded span.

The first baseline must reproduce archived81, positive full-scale must reproduce
archived88, and the last baseline must reproduce archived81 and the first baseline
within the existing10m/0.0001m/s/1e-6kg same-input replay gates. Stop at the first
failed replay, invalid/incomplete propagation or changed identity; preserve it
without retry. These gates are comparison rules, not finite-difference error bars.

One future episode has at most6 objectives/18 attempted arcs, a shared120s physical
deadline and180s external process-group backstop, including preparation/final
result within the external limit. Historical median2.310302s/objective suggests
about14s for six, an estimate rather than a speed guarantee. Require all six
complete for a complete diagnostic. Use the existing watchdog/propagation path,
full logs, first error and fresh output; no byte-quota controller or fallback.
An independent saved-only audit has a separate60s enforced process timeout.

## Consequences and revisit conditions

This can measure directional response, scale sensitivity and observed repeat
drift without changing an optimizer. Two scales do not prove a true derivative,
noise bound, integration accuracy, minimum, infeasibility or mission safety.
A smaller disagreement at quarter scale is an observation supporting a later
step-size hypothesis, not a derivative-accuracy acceptance gate. No tolerance
will be chosen after seeing results. If the observations remain ambiguous,
preserve that result before defining another question; no automatic extra scale.

Physical closure remains1000m/0.01m/s, separately reported and not expected from
these fixed probes. No full-M3/F18 qualification follows. This record selects the
diagnostic; implementation/artificial qualification precedes any native run.
Standing authority covers that bounded preparation, without another permission
request for routine reversible work. Pause only for a genuine user decision.

## Evidence and verification

Current design stage: raw hashes, independent source/design review, local links,
protected history, diff and strict OpenSpec; zero artificial execution, scientific
imports, SPICE queries, propagation or optimization. Runtime/tests/CI/dependencies
are unchanged; pytest is not repeated for this documentation stage.
[Documentation verification](experiments/0308-doc-verification.json) retains checks.

E5 must qualify the exact six-row plan, actual-span arithmetic and independent
Decimal60 saved auditor on affine/quadratic manufactured residuals, rounded
asymmetric spans, exact-zero responses, invalid/nonfinite/bool/domain inputs,
failed replay, first-error retention and6-call/18-arc/time-limit refusal cases.
The independent auditor must not import the producer or scientific runtime.
It reconstructs matrix/response arithmetic from exact saved binary64 operands;
readback tolerance1e-7 absolute plus1e-12 relative is dimensionless and applies
only to reported scaled arithmetic, never to physical gates. Raw endpoint hex
words, component SI residuals, mass ledger, all source/kernel/model pins and
counts require independent readback before claiming diagnostic completion.
E6 remains unexecuted pending E5, frozen identities and fresh resource admission.
