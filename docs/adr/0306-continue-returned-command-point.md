# 0306 — Continue from the optimizer-returned command point

Date: 2026-12-01 (Europe/Samara)
Decision status: accepted (explicit user continuation request)
Implementation: one continuation worksheet episode complete; no production adoption
Verification: source/artificial/saved-data checks pass; physical target not closed
Scope / milestone: M3 exploratory research, not production solver adoption
Base revision: `d1682903c51d3f9320d215af69a681325f014595`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#continuation-from-the-returned-point-2026-12-01), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; extends the exploratory path without rewriting ADR0305

## Context and constraints

[ADR0305](0305-prioritize-direct-physical-exploration.md) stopped at max_nfev20,
not target closure. The user explicitly requested further command fitting from
the optimizer-returned point, more iterations, unchanged model/tolerances, and
ADR/OpenSpec/commit/push. The returned point is trial108; trial110 is a better
measured finite-difference probe and is not the selected seed.

## Options considered

- Resume from the best measured probe: reject for this episode; it differs from
  the explicitly requested optimizer-returned point.
- Change dates, physical model, tolerances or parameterization: reject; user
  requires these unchanged.
- Start one new SciPy call from the exact stored optimizer parameters with larger
  computational budgets: selected. Reuse the prior worksheet; no solver framework,
  native build, dependencies or production code change.

## Decision and rationale

Freeze the ADR0305 ZIP SHA256
`e96e702c18c96e5820c6e461199c7d690621c9e560cc4a0bd03a1650506d811d`
and its raw result SHA256
`1bfc51535d265e95a249d53d42574bd3ca55a4284722e683bebf8a73f7d31bff`.
The six seed parameters are copied directly from optimizer.parameters and must
uniquely equal trial108.parameters, not inferred from rounded displayed controls
or reconstructed through the inverse chart. A fresh SciPy invocation restarts its
internal trust region; it does not restore optimizer history.

Keep the six-variable chart, full-force environment, candidate, dates, orbital
boundaries, spacecraft, all13 kernel identities and physical source hashes exactly
as before. Keep nominal integration, residual scaling, diff_step1e-4, x_scale,
trf/2-point/linear loss and ftol=xtol=gtol=1e-8. Closure remains1000m/0.01m/s;
strict dry-mass/coast/domain checks and sampled-guard caveats remain unchanged.

Increase only max_nfev20 to100, actual objective-call cap140 to700, shared physical
deadline1200s to2400s, and external process-group timeout1260s to2460s. max_nfev
excludes finite-difference probes; it is not an iteration count. Prior median
2.152956s times700 is approximately1507s, so2400s provides empirical headroom,
not a guaranteed runtime bound. Retain complete logs without kilobyte quotas.
The first necessary objective must reproduce point108 commands exactly; its saved
position/velocity/mass differences must meet the existing10m/0.0001m/s/1e-6kg
numerical comparison gates before another objective starts. This repeat is a
same-input replay check, not an independent dynamics or error-bound validation.

No automatic retry, multi-start, fabricated rejected-trial penalties or changed
physical inputs. Stop on the first invalid/incomplete propagation. Save every
trial, first/best complete run, optimizer-returned measured point and first error
separately. Solver success alone cannot establish closure or mission qualification.

## Consequences and revisit conditions

This tests whether additional evaluations improve the same physical problem.
Failure or budget exhaustion does not prove infeasibility or a residual floor.
F18/native-owner, tighter replay, independent physical error bounds, continuous
safety and strict M3 remain open. Automation stays PAUSED; follow this task's
single process through completion. Further changes require a recorded scope,
without repeated user approval for already authorized reversible decisions.

## Evidence and verification

Before execution: exact prior archive/returned108 identity,46 reused pure
chart/optimizer checks,7 focused independent auditor-adapter checks, independent
source-delta review, Ruff and strict OpenSpec. The source delta changes seed,
provenance/replay instrumentation and budgets only. [The result](experiments/0306-returned-point-continuation-result.json) and
[complete evidence](experiments/0306-returned-point-continuation-evidence.zip)
retain the pre-result contract, source delta, original worksheet/watchdog,
46 chart checks,2 exact-seed/first-objective checks,7 auditor-adapter checks,
all94 trials, raw logs and independent stdlib-only audit. The original ADR0305
archive/result remain unchanged. The first new objective matches prior108 in
parameters, controls, six endpoint words and mass exactly: all differences zero.

One episode completed282/282 native arcs in218.829796s shared /218.958414s
external wall time; median trial2.310302s. First error null; no timeout or work
limit was hit. SciPy stopped with status3, success=true and message
`xtol termination condition is satisfied`, after22 counted evaluations and12
Jacobians (94 actual objectives), below the increased100/700 limits.
Exit1 deliberately indicates absent physical closure; it is not an uncaught error.

| Observation | Position residual (m) | Velocity residual (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: |
| Initial replay of prior returned108 | 176075240.38928667 | 5795.202523976575 | 700.4380909470993 |
| New optimizer-returned point81 | 115634569.63873115 | 5013.442148329756 | 600.5947859206228 |
| Best measured weighted probe62 | 118653882.59829676 | 5002.9049555688025 | 600.4555017715029 |

The returned point improves position/velocity residuals by factors1.522687 and
1.155933 relative to the selected starting point. Probe62 has a lower weighted
score but a larger position residual than returned81; it is a finite-difference
observation, not a substituted accepted command. Neither passes1000m/0.01m/s.
`success=true` reflects SciPy's step-size termination only. The observed stop
was not the old20-evaluation cap, the new100 cap or the wall deadline. Its cause
beyond the stated xtol condition is not established; no infeasibility, local/global
minimum, numerical error bound or percentage-accuracy conclusion follows.

The independent saved-only audit verifies all94 endpoint hex words, norms,
scaled scores,13 kernels, scientific/source/runtime identities, continuation
provenance, first/best8 boundaries and282/282 counts. Maximum Decimal60 mass
error2.5220337444628146e-08kg is below1e-6kg. The audit imports no scientific
runtime and performs no SPICE queries, propagation or optimization. It does not
independently reproduce dynamics, validate real accuracy or establish safety.

Observed retained source/data/log payload237073B; stdout4859B, stderr239B;
ZIP62321B. The existing TudatPy mass-rate deprecation warning remains in stderr.
Full src/tests and worksheets Ruff pass. Repository runtime/tests/CI/dependencies
are unchanged; portable/live pytest was not repeated for this archived worksheet
experiment, and no production implementation gate is marked complete.
[Documentation verification](experiments/0306-doc-verification.json) covers links,
archive/source pins, preserved files, diff and strict OpenSpec. Automation remains
PAUSED; no further episode or scientific change was launched.
