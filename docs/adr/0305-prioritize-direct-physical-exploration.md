# 0305 — Prioritize direct physical exploration

Date: 2026-12-01 (Europe/Samara)
Decision status: accepted (user requested removing premature operational limits)
Implementation: one exploratory worksheet episode complete; no production adoption
Verification: 46 artificial checks and independent saved-data audit pass; target closure absent
Scope / milestone: M3 research, not production refinement qualification
Base revision: `4a05aa886e7275de0cd11fb8608780f20e3375d6`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#direct-physical-exploration-2026-12-01), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: replaces F18-first scheduling and byte-proof prerequisites for this new exploratory episode only; earlier qualification contracts/results remain historical and incomplete

## Context and constraints

The user asked to compute first and profile/improve later. Recent F18 work
qualified infrastructure rather than a mission trajectory. ADR0304 stopped on a
metadata-size proof, before executing any candidate. By contrast,
[ADR0079](0079-research-reference.md) already completed six real
physical arcs in 20.10 seconds with about 198 million km terminal miss. This
suggests a targeting problem, not evidence that the 300-second budget caused
that miss. Neither old propagation nor the new exploration is flight qualified.

## Options considered

- Continue proving metadata byte envelopes before science: defer; disproportionate
  to one local exploratory calculation and the user's current priority.
- Replay the unchanged analytic seed: useful as a current-run baseline, insufficient
  alone; the previous known miss is not a new solution.
- Use existing full-force propagation and installed SciPy least_squares for one
  direct six-variable exploratory shooting attempt: selected. No new framework,
  native build, production API, dependencies or general solver adoption.

## Decision and rationale

The linked design fixes inputs, six-variable mapping, model, method and stopping
policy. Run one fresh episode, with no F18 quota controller or metadata-envelope
prerequisite. Save complete stdout/stderr and trial records as files. Measure
storage and elapsed time after execution rather than proving their maximum first.
Keep one 1200-second shared physical-work deadline and a 1260-second external
process-group timeout; these prevent an unattended runaway, not scientific pass
criteria. Resource-read and failed native work consume the same deadline.

Preserve original scientific gates: target position <=1000 m, velocity <=0.01 m/s,
positive durations/coast and mass strictly above 500 kg, pinned full force model,
SI/SSB/J2000/TDB, resource hashes and explicit dates. A solver stop or lower cost
is not closure, numerical validation or safety. Unsafe/incomplete propagation
stops the attempt, without fake residuals. Record the first error and any complete
best trial separately. No automatic episode retry. A frozen tighter replay is
not part of this initial exploration; promising commands still need independent
physical/numerical checks before a mission claim.

## Consequences and revisit conditions

This intentionally removes operational qualification from the critical path to an
exploratory result. Existing private propagation uses sampled guards and native
history readback; F18 owner/carry and continuous safety remain unqualified. They
are not bypassed for production admission. Six fixed-boundary controls may still
be insufficient or poorly conditioned. Failure leads to inspecting actual residuals
and model/parameter sensitivity, not silently freeing phases, dates, mass or planes.
Automation stays PAUSED; this task follows its single process to completion.

## Evidence and verification

[The result](experiments/0305-direct-shooting-result.json) and
[complete evidence archive](experiments/0305-direct-shooting-evidence.zip) retain
the original pre-result contract, actual runner/watchdog, artificial checks,
all116 trial states, raw stdout/stderr and the independent stdlib-only auditor.
Before execution: strict OpenSpec passed; independent review caught JSON-list
constructor incompatibility and missing kernel binding, both fixed before native
entry. All46 artificial chart/optimizer/error checks and worksheet Ruff passed.
Exact saved inputs also match ADR0098/0135's fixed orbital endpoint contract.

One episode completed348/348 native arcs in254.632077s shared /254.768868s
external wall time; median trial2.152956s. No resource/byte/time failure occurred.
SciPy stopped at max_nfev=20 with16 Jacobians (116 actual objective calls) and
success=false. Exit1 deliberately signals absent scientific closure. The first
error is null. A TudatPy mass-rate deprecation warning remains in full stderr.

| Observation | Position residual (m) | Velocity residual (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: |
| Current-run analytic seed, trial0 | 197851062193.60904 | 31160.14668810916 | 887.9664640618066 |
| Best measured weighted score, trial110 | 176973011.209273 | 5764.852310339013 | 700.4380909470992 |
| Optimizer returned point, trial108 | 176075240.38928667 | 5795.202523976575 | 700.4380909470993 |

Trial110 is a fully propagated finite-difference probe, not the optimizer's
accepted point or a production command. Both are retained distinctly. The
position-error reduction factor1117.97 is relative to this poor seed, not a
percentage accuracy or confidence claim. Neither point passes1000m/0.01m/s.
Stopping at20 evaluations proves neither infeasibility nor a residual floor;
this pilot does not establish what further iterations would achieve.

The separate saved-only audit passes all116 endpoint hex words, independent
norms/scaled scores,13 kernel identities, source/input/runtime pins, first/best
four-boundary states and348/348 counts. Decimal60 analytic mass accounting has
maximum error2.5220337444628146e-08kg, below1e-6kg. The audit ran no scientific
imports, SPICE, integration or optimization; it checks saved arithmetic and
accounting, not independent dynamics. Tighter replay, actual error bounds,
continuous safety and strict M3 remain open.

Observed retained source/data/log payload254453B; stdout6002B, stderr239B;
archive61220B. These are measurements, not future upper bounds or proof that the
old F18 wrapper fits. All earlier evidence and code remain unchanged. Full
src/tests plus both worksheets Ruff pass; portable/live pytest was not repeated
because no repository runtime/test/CI/dependency code was changed or adopted.
Final [documentation checks](experiments/0305-doc-verification.json) cover local links,
archive pins/readback, protected files, diff and strict validation; independent
read-only review found no blocking issue.
Automation remains PAUSED. The next useful numerical question concerns the
actual residual and further shooting progress, not compact metadata design.
