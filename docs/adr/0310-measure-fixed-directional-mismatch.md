# 0310 — Measure the fixed directional mismatch

Date: 2026-12-04 (Europe/Samara)
Decision status: accepted; retains ADR0308's unchanged diagnostic contract
Implementation: E6 complete once; no optimizer or production change
Verification: six physical objectives, independent saved arithmetic audit and receipt review pass
Scope / milestone: M3 exploratory diagnosis, not dynamics qualification
Base revision: `ceb4792306cac0b2c2c0e8d528258d7da859f401`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#fixed-directional-response-2026-12-02), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0308](0308-check-a-fixed-directional-response.md) freezes the six probes;
[ADR0309](0309-qualify-directional-worksheet.md) qualified the unchanged worksheet
on37 artificial checks. This stage measures the physical directional response
without changing the force model,13 kernels, spacecraft, states, epochs, chart,
residual scales, integration settings, solver settings or closure tolerances.

## Options considered

- Continue optimization or add step sizes immediately: defer; the saved local
  prediction already disagrees with measured behavior and needs diagnosis.
- Execute the six admitted probes once and preserve both scale comparisons:
  selected under standing authority, using the exact qualified source bytes.

## Decision and rationale

The frozen plan SHA is
`26ebe807dffd5ce73bb4d5be7d3f6b6e2e63bec1e3f9aa66d5c4e75475a7dd6e`.
Fresh file admission checked all eight qualified source pins, physical source,
scenario/reference identities,13 kernel hashes and two harmonic-field resources.
The first metadata lookup failed before native work because Conda-only TudatPy
has no Python distribution metadata. The retained correction reads installed
Conda records; it changes no package/model and consumes no physical episode.
Actual runtime/environment equality was checked before propagation. Rehashes
and process-group cleanup were checked separately after the single run.

All six objectives/18 arcs completed:15.086549s shared physical work below120s,
15.245671s external below180s, exit0, no timeout or first error. No retry occurred.
The one separate independent Decimal60 saved auditor passed in0.001570s internal,
0.047789s external below60s. Maximum dimensionless arithmetic difference is
2.259065e-11; maximum mass-ledger arithmetic difference is1.208801e-8kg.
These are saved readback results, not bounds on the physical trajectory.

The first/last baseline and archived81/88 replay differences are all zero in
position, velocity and mass; the two baseline endpoint hex words and mass match
bit for bit. Existing10m/0.0001m/s/1e-6kg replay gates were not changed.

For A=r_plus−r_minus and B=J81*(actual rounded span), the table reports
norm((A−B)/(2s)) after converting the respective position/velocity components
back to SI. Percentages divide by norm(B/(2s)) for that component group.
These are finite responses along the fixed p, not unit-direction derivatives.

| Scale s | Position discrepancy | Relative to predicted position response | Velocity discrepancy | Relative to predicted velocity response |
| --- | --- | --- | --- | --- |
| 1 | 7782.914m | 0.578628% | 1.157993m/s | 38.996761% |
| 1/4 | 7470.940m | 0.555434% | 1.154535m/s | 38.880305% |

For the unchanged scaled cost f=norm(r)^2/2, saved-J directional slope predictions
are about−25,627,705.84 at both scales; observed symmetric finite cost slopes
are+6,692,781.79 and+6,684,746.60. Thus this saved linear prediction suggests
improvement while both measured finite responses point toward worsening cost.
The normalized responses at the two scales differ by793.010m and0.004196m/s;
these observations supply no general noise or truncation-error bound.

## Consequences and revisit conditions

This confirms disagreement of the saved local linear prediction with this
measured direction at both specified scales. It does not identify a faulty
column, finite-difference truncation, deterministic integration error, true
derivative, minimum or infeasibility. Exact replay does not exclude deterministic
numerical error. No new command pair was selected and closure remains unmet:
baseline115634569.63873115m/5013.442148329756m/s versus1000m/0.01m/s.
No99%, full-M3, F18, physical-accuracy or safety claim follows.

Next take the smallest saved/source-only step: attribute the six J81 column
contributions using actual saved finite-difference perturbations and check chart,
control conversion and local optimizer-source conventions. Record its bounded
contract before analysis; no new physical probes or optimizer execution follow
from this result. Any later method change needs its own justification and checks.
Automation stays ACTIVE; no user decision is currently required.

## Evidence and verification

[Result](experiments/0310-directional-response-result.json) and
[complete sources, frozen inputs, raw outputs, admission and process/audit receipts](experiments/0310-directional-response-evidence.zip)
retain the complete run, including empty stdout, the full239-byte TudatPy
deprecation warning in stderr and the pre-native metadata failure. The warning
is not suppressed or treated as a failed propagation. Prior raw evidence remains
bound to ADR0306's authenticated ZIP/member instead of duplicating its trace.
Independent read-only review found no receipt or interpretation blocker; the
saved arithmetic auditor explicitly does not certify the actual watchdog receipt.
Root checked that receipt/cleanup independently, without a second physical run.

Qualified-source/summary and fullsrc/tests Ruff pass. Runtime/tests/CI/dependencies
are unchanged; portable/live pytest and the37 artificial checks were not repeated.
[Documentation verification](experiments/0310-doc-verification.json) records archive
manifest/readback, source/previous-evidence pins, links, legacy file, diff and
strict OpenSpec. Earlier ADRs and evidence are unchanged.
