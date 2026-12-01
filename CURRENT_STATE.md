# Current State

Updated: 2026-12-01 (Europe/Samara). Keep under60lines.

## Current result
[ADR0305](docs/adr/0305-prioritize-direct-physical-exploration.md) follows the user's
compute-first decision: direct physical shooting, no F18 quota controller or
kilobyte metadata/log restrictions. Scientific inputs/model/gates unchanged.
One pilot:116 full-force trials,348/348 native arcs,254.768868s external wall.
SciPy max_nfev20/16Jacobians reached, success=false; no operational timeout/error.

## What improved and what remains
Seed miss197851062193.609m/31160.146688m/s.
Best measured weighted probe110:176973011.209273m/5764.852310339m/s,
700.438091kg; optimizer-returned point108 separately retained, not conflated.
Neither meets1000m/0.01m/s. No infeasibility or residual-floor proof.
[Result](docs/adr/experiments/0305-direct-shooting-result.json),
[raw worksheet/logs/states/audit](docs/adr/experiments/0305-direct-shooting-evidence.zip).
46 artificial checks and independent saved-only audit PASS:13kernel pins,
all116 endpoint words/norms/scores,348counts and mass error<=2.52204e-08kg.
This audits arithmetic/accounting; no independent dynamics/tighter replay/safety.
Next: investigate actual shooting residual/continuation, rather than metadata
qualification. No automatic retry of this pilot; future runs need an explicit
recorded compute scope, not necessarily a new user permission for routine choices.

## Preserved boundaries
Repository runtime/tests/CI/dependencies unchanged; src/tests+worksheet Ruff and
strict OpenSpec pass. Portable/live pytest not repeated for archived evidence.
Legacy and previous evidence unchanged. F18 tasks remain incomplete historical
qualification; its quota proofs no longer block separately scoped exploration.
R1/R2 remain ideal-transfer evidence only. Strict M3/F0 qualification, independent
physical error bounds, admissible mission commands and safety remain open.
Automation ariadna-m3 PAUSED;5min configuration preserved. No M4–M6/ML/UI work.
Dev only; no main/remotes/history change. Measured base4a05aa886e7275de0cd11fb8608780f20e3375d6.
