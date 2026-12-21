# 0433 — Retain the single E33.10 lunar departure rejection

Date: 2026-12-22 (Europe/Samara)
Decision status: accepted — preserve the audited negative outcome and close the one-shot experiment
Implementation: E33.10 executed once and independently audited; physical transfer not demonstrated
Scope / milestone: E33.10, M3/task 3.9 remains open
Measured revision: 56f412a3f619ea965eab5bb188ff853c4f49183a
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-the-selected-e33-physical-seed-and-capture-the-first-tnw-refusal), [E33 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Supersedes / Superseded by: none; records the result of [ADR0429](0429-design-first-e33-physical-trial.md) after [ADR0432](0432-qualify-e33-native-ignition-and-entry.md).

## Context and decision

Execute only the selected legacy candidate `d0004-t0001` with the
original model, tolerances, fixed endpoint epochs and one canonical
six-control seed. Follow the design's choice between conditional T3
after a valid T2 and stopping after a refused T2. The departure guard
refused T2, so the one attempt is consumed; no T3, rerun, alternate
candidate, command fit or change to the model was made.

## Verified evidence

| Check | Retained result |
| --- | --- |
| Source, forces and seed | [Native manifest](experiments/0433/native-manifest.json) and [seed](experiments/0433/seed.json) retained the qualified source, 13 ordered kernel hashes, force/coverage receipts, exact epochs, six controls and 2,000 kg ignition state. |
| Process | [Process receipt](experiments/0433/process.json) verifies exit 0, no signal, 33.917 s wall time and empty original [stderr](experiments/0433/stderr.log) and [stdout](experiments/0433/stdout.log). Exit 0 means the worker returned a retained outcome. |
| Departure binding | The first readable T2 getter pair attested the independently frozen ignition operands bit for bit at callback ordinal 2. That ordinal identifies this observation only. |
| T2 | [Profile](experiments/0433/t2-profile.json): attempted 1 arc, completed 0, 7,842 state checks. At 981190256.6219733 TDB s since J2000 (643.252 s after ignition), the departure guard returned `rejected-impact:Moon`. Only the ignition boundary is retained. |
| T3, agreement and closure | T3 was not admitted. No common phase, paired boundaries or Mars target residuals exist. |
| TNW witness | [Trial](experiments/0433/trial.json) retains the armed ignition evidence and the original guard exception. No eligible basis refusal was observed before the stop and no sidecar was published. |
| Independent audit | [Cold audit](experiments/0433/audit.json) verified the evidence and process custody, including the first error and incomplete outcome, from the frozen files without SPICE or integration. The audit exited 0 with empty stdout/stderr. |

The Moon guard is a radius test at a checked sample, with the admitted
radius of 1,737,400 m. The triggering position and Moon-relative distance
are not in the ledger. The audit verifies the provenance and exact
recorded refusal; it cannot re-evaluate the distance at that sample,
localize a continuous surface crossing, or establish a cause beyond the
guard, physical accuracy or mission safety. This rejects the tested
fixed commands under the pinned model. Other command choices, other
candidates and the feasibility of the larger transfer problem have not
been assessed by this attempt.
