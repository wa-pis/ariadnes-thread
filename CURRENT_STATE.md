# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: fixed-origin cutoff test qualified

[ADR0412](docs/adr/0412-design-fixed-origin-cutoff-state-coast.md) implements E29.43 on the
existing campaign and independent saved-only audit. 10556 portable passed /
42 historical skips / 493 live passed; Ruff and strict OpenSpec
passed. [Qualification](docs/adr/experiments/0412-cutoff-state-coast-qualification.json) binds the exact
inputs, runtime and checks. Actual archive admission was offline;
A/B collection and failure cases were tested only on artificial states.

[ADR0411](docs/adr/0411-retain-common-entry-t2-t3-coast-result.md) remains the
latest retained result: 0.127734865835 m of same-entry T2/T3 disagreement.
The old T2/T3 arrival-ignition gap was 20.617568826 m. E29.43 supplied no
new retained endpoint or explanation of that gap.

Next only with separate authorization: E29.44 performs a single T3 replay
control A and, if exact, a single T3 coast B with the switched archived
cutoff at unchanged O2. E29.44 did not run. Automation PAUSED.
M3/task 3.9 remain open. No changed resources, physics or gates.
