# Current State

Updated: 2026-12-05 (Europe/Samara). Keep under60lines.

## Current decision
[ADR0322](docs/adr/0322-design-one-bounded-command-trial.md): E17.1 design complete.
H16 gives smaller one-axis finite-response contrast, not a qualified Jacobian.
Next: one experimental model (H16 column1 + five archived81 forward columns),
one bounded linear proposal and a baseline/candidate/baseline progress test.
Local envelope comes from saved81→88, angle1 also capped by actual H16 offsets;
original six-variable chart, physical data/model and nominal profile stay fixed.
Predictions use actual rounded commands; invalid/repeated/no-improvement proposal
stops before native work. Measured improvement and physical closure stay separate.

## Next boundary
E17.2: future manufactured-only implementation/independent qualification,
review/Ruff/strict and commit/push. No real saved-data solve during qualification.
E17.3: later explicit execution instruction, ONE60s saved proposal + ONE60s
independent check before fresh native admission, then at most3objectives/9arcs/
shared120s/external180s and ONE60s result audit. No per-step reconfirmation after
that explicit instruction while prerequisites pass. No fallback/second candidate,
backtracking or automatic nonlinear iteration. Automation ariadna-m3 PAUSED.
Current stage performs no scientific arithmetic/solve/candidate/native/SPICE/
integration or kernel reads. Implementation/execution have not started.

## Retained facts and limits
E16.2 completed once in ADR0321:4objectives/12arcs/11.645791s physical, audit PASS,
zero nominal replays. Baseline miss115634569.639m/5013.442148m/s; goal unmet.
Closure remains1000m/.01m/s plus physical validity; lower weighted cost can worsen
one norm and does not establish an admissible pair/accuracy/safety/strict M3.
Docs/source/independent design review, links/history/diff/strict verified; runtime/
tests/CI/deps and older ADR/evidence/moon_to_mars.py unchanged. No pytest rerun.
Dev only; main/remotes/history unchanged. E17.1 base a4722d2.
