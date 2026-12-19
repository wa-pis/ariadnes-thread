# 0422 — Retain the single E31 450 kg vehicle attempt

Date: 2026-12-19 (Europe/Samara)
Decision status: accepted — preserve the audited partial result
Implementation: E31.3 consumed once; prefit collection incomplete; no optimizer
Scope / milestone: M3, E31.3; real ephemerides for one 450 kg dry-mass scenario
Base revision: `65cb20579510d120157054d0cdf854319357aa5b`, clean and published to origin/dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [E31 requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-separate-450-kg-vehicle-variant)
Supersedes / Superseded by: none; records the result of [ADR0421](0421-design-450-kg-vehicle-variant.md)

## Context and constraints

The user authorized one E31.3 invocation after input checks, with one
fit permitted only if the probe response strictly exceeded the fixed
comparator in both terminal blocks. The
[qualification](experiments/0421-e31-450-kg-qualification.json), exact
seed/probe chart, phase and T2/T3 settings were unchanged. Preflight
matched the remote revision and checked 44 physical sources, 15
resources and four Conda records; native admission passed SPICE
coverage before the first dispatch. No model or tolerance changed.

## Observations

The initial command completed in T2 and T3, including all three arcs in
each profile. The fuel probe in T2 completed departure and coast.
Its arrival burn started at 1004167246.6612865 TDB s since J2000.
Native stderr reports a finite-burn guidance refusal at callback epoch
1004169094.6318852 TDB s: the Mars-relative TNW axes failed the
mutual orthogonality check. The campaign preserved the native
integration failure separately; its event label is `None`. This is a
guidance error, not evidence that a collision event occurred. The third
dispatch has three exact native boundary receipts and no terminal
arrival state. The saved output does not contain the Mars-relative
vectors at the failing callback, so it cannot distinguish adverse
geometry from numerical conditioning or a frame-construction issue.

Three evaluations were attempted; two completed. Eight of nine
dispatched arcs completed. Probe T3, the response verdict, fit, exact
T2 replay and T3 confirmation were not reached. Solver calls, objective
requests and Jacobians were zero. Campaign status `partial-failed`,
owner exit `2`, owner elapsed 352.440 s. Final source and resource
verification passed; checkout freeze held.

## Decision and consequences

Keep the first refusal and both completed observations. The strict
signal criterion is unassessed: a missing endpoint cannot be treated
as either a weak signal or a failed target fit. No inference about
whether the added propellant would enable an admissible transfer,
the 500 kg scenario, the original fixed-point F0, continuous safety or
physical accuracy. Leave E31.3 incomplete and consumed, with no
automatic retry. A separate diagnostic could first specify which TNW
operands must be retained and how to distinguish geometry from
floating-point effects without relaxing the orthogonality gate.
M3/task 3.9 remains open. Automation remains paused.

## Evidence and verification

The [outcome](experiments/0422-e31-450-kg-outcome.json) and
[immutable evidence capsule](experiments/0422-e31-450-kg-evidence.zip)
retain admission, inputs, complete journal, first native stderr, exits
and audits. The cold independent checker validated seven records and
two completed observations, with process completion false. The saved
inventory of 11 files remained byte-identical across the audits. The
first offline wrapper wrongly blocked the package's lazy ephemeris
module import before the audit could start; the refusal is retained.
The corrected wrapper blocked the producer, optimizer, native evaluator
and SPICE libraries; only the audit was retried.

Manifest, facts, local links, diff and strict OpenSpec were checked.
Runtime and tests were unchanged, so pytest was not repeated. The
evidence commit skips CI because that workflow invokes SPICE.
