# 0408 — Design one step-only precision continuation

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted
Implementation: E29.37 implemented and software-qualified; E29.38 result retained in [ADR0409](0409-retain-step-only-precision-observations.md)
Verification: E29.37 artificial cold/native, saved static and frozen portable/live qualification PASS; separate E29.38 verification in [ADR0409](0409-retain-step-only-precision-observations.md)
Scope / milestone: M3, E29.36–E29.38; unchanged returned commands and delivered phase
Base revision: `3eaeb7c5442795d910df7d00cc354b239ddf184f`, clean before design edits
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; follows [ADR0407](0407-retain-contracting-constant-origin-observations.md), preserving its consumed observations

## Context and constraints

Does one smaller-step profile, at the exact same commands and **unchanged T2
integrator tolerances**, preserve contraction and satisfy the existing four-boundary
numerical gates? The original E29.36 request was a design, not an instruction to run this campaign. The later E29.37 request authorizes implementation and qualification only, explicitly excluding E29.38.

ADR0407 retains contracting T0/T1/T2 differences with exact repeats. T1–T2
arrival disagreement is 5.671821101 m / 0.000143216444 m/s; coast velocity
0.000247731142 m/s also fails the unchanged 0.0001 m/s gate. Position and mass
pass. The end of the qualified ladder is not proof of an arithmetic floor.
T2 still misses the actual delivered-phase target by 7353563.765909195 m /
20.460915293766792 m/s. Numerical disagreement does not explain that entire miss.

Keep the candidate, epochs, seven q words, six physical command words, delivered
phase/target, vehicle, force selections, constants, kernels and resource pins
exactly as authenticated in ADR0407. Keep SI, TDB seconds since J2000, canonical
SSB/J2000, the existing three arcs and constant inertial origin at each arc start.
Carry the actual terminal position, velocity, native epoch and mass to the next
arc; no extra node, state correction, maneuver, fuel reset, optimizer or initializer.
Scientific closure gates stay 1000 m / 0.01 m/s. No research resource quotas are
introduced; counters and durable first-failure evidence remain mandatory.

## Options considered

- Tighten relative/absolute tolerances: not selected; the user explicitly keeps
  tolerances unchanged, and the old P3 recipe is not qualified.
- Halve initial and maximum steps, preserving T2 tolerances: selected as one
  directly testable numerical change through the same shared engine. A smaller
  ceiling may be inactive under adaptive error control, so improvement is unknown.
- Subdivide the coast or use multiple shooting: defer. First isolate coast error
  with one identical incoming state/time/mass if this question is inconclusive;
  whole-route comparisons currently inherit different departure endpoints.

## Decision and rationale

### Exact successor recipe

Use profile `precision-fixed-origin-rkdp87-t3-v1` and campaign method
`fixed-command-constant-inertial-step-refinement-v1`. This is a new complete
identity, not old P3 or an automatic extension of the consumed campaign.

| Setting | Saved T2 | Proposed T3 |
| --- | ---: | ---: |
| Burn initial / maximum step (s) | 0.0625 / 1.875 | 0.03125 / 0.9375 |
| Coast initial / maximum step (s) | 18.75 / 5400 | 9.375 / 2700 |
| Burn / coast minimum step (s) | 1e-8 / 1e-5 | unchanged |
| Relative tolerance | 1e-14 | unchanged |
| Absolute position / velocity / mass tolerance (m / m/s / kg) | 1e-6 / 1e-9 / 1e-12 | unchanged |

Use RKDP87, seven component absolute tolerances
`[1e-6,1e-6,1e-6,1e-9,1e-9,1e-9,1e-12]`, throw below minimum, reject NaN/infinite
steps, full-step termination and the existing exact final-native-epoch checks
and 1e-6 s time guard. Preserve every other controller/termination/origin setting.
Bind the recipe by its full ID, never by appending an index to the shared recipe
tuple: index 3 currently selects the tighter, unqualified P3 tolerances.

Extend the existing profile, composer/native factory, campaign, independent
auditor and CLI entry; no dependency, extra runtime module or wrapper chain is
planned. Keep old profile IDs, methods, omission behavior and historical admission
literal. Keep `p3_qualified=false`; a separate `step_refinement_qualified=true`
qualification and exact eligible-profile/settings whitelist are required for T3.
Registration or the old T2 qualification alone cannot authorize retained T3 execution.

### Authenticated saved baseline, without replay

Pin these existing files before implementation and verify their complete members:

| Input | SHA-256 |
| --- | --- |
| [0407 outcome](experiments/0407-fixed-origin-precision-outcome.json) | `27ad69f3d8769a7df2fd2f99dc7dba3515ab55b5cad9355bd3cc28ab502fd1da` |
| [0407 capsule](experiments/0407-fixed-origin-precision-evidence.zip) | `b92641831f6c3a41e946eb291786c5cf31f6ea5f2f6cfd0ba25eb9cad5cec28f` |
| [0406 qualification02](experiments/0406-fixed-origin-qualification-02.json) | `ea15062424bf4548547e8c7c34fda1d40405abd0e504f8628a36fc28f1310c93` |

The 0407 capsule is 1052551 bytes / 118 members. Its manifest has `schema` and
`members`, schema `ariadna-0407-fixed-origin-precision-evidence-v1`. Import
`payload.row` from `run/science/records/000000000005.json` and `000000000007.json`
(T1/repeat), and `000000000009.json` and `000000000011.json` (T2/repeat), with
original IDs, hash-chain references, settings, origin ledgers and exact values.
The saved decision is record `000000000012.json`; recompute d1 from operands,
not its rounded summary. The saved completion has no invented schema field.

Add one explicit `baseline_source` archive reference for this new campaign method.
Authenticate the original owner/child/audit/frozen/resource receipts, row ordering,
exact repeats, q/control/phase/target/epochs/state/mass/settings/origin joins.
The same capsule contains all 72 runtime sources and qualification02; use them
directly for the baseline, without a new historical-reader chain. Preserve
qualification02's literal `prior_qualification` (original ADR0404), original
44-source ancestry and all older outcomes. Publish a new exact current-72 map
and file-by-file differences from qualification02; do not broaden old admission.
The 40 unchanged physical originals and separate engineering source remain pinned;
numerical/factory extensions must be named and qualified separately. Original
15 resources, four Conda records and seven SciPy source pins remain unchanged.

Import four saved rows with **zero new native calls**. Distinguish the source's
six evaluations/eighteen arcs, four imported rows/twelve historical arcs, and
fresh work. No replay of retained T0/T1/T2, no fresh SSB comparison and no demand
for a nonexistent saved SSB-T3 row. Existing old campaign schedules stay unchanged.

### Qualification before retained use

First run cheap, science-free static joins against the authenticated actual 0407
capsule/qualification02 as well as artificial fixtures. Refuse wrong shapes,
hashes, source transitions, row roles, phases, settings and missing provenance
before costly qualification. No scientific imports, SPICE or propagation in
these static checks. Preserve losses or absent metadata rather than fabricating it.

Then qualify the actual cold CLI and independent saved-only checker on artificial
data through the evaluator boundary: exact recipe dispatch, both manifest shapes,
native-shaped nested tuples/lossless finite JSON, saved-row import with zero calls,
two fresh roles, exact repeats, tampering, partial counters and first errors.
The checker derives settings by explicit identity independently; neither a shared
ordinal nor the producer's success flag is a qualification oracle.

Native qualification must exercise the real builders, exact seven tolerance
arguments/coefficient/initial steps and native validation minimum/maximum/handling
readback. The pinned binding exposes these validation fields, not a component
controller-matrix getter: do not claim new matrix readback, no-clamping or
below-T2-tolerance qualification. Keep the existing T2 tolerance qualification
and analytic bounds 0.01 m / 1e-6 m/s / 1e-8 kg, state-dependent global RHS/force
and callback frame tests, exact zero-local incoming reconstruction, generic static
add-back within 1e-4 m, exact velocity/mass and unchanged native-time checks.

Add a controlled artificial **21600.25 s constant-state, zero-RHS coast**, with
zero velocity/mass-rate, retained-scale global positions and the actual translated
builders, at epoch zero and retained TDB epoch 1004169273.4122404 s. Compare
artificial T2 and T3 only: verify saving every accepted full step, positive native
Time progress, every interval at most its exact ceiling, and actual attainment
of 5400 s / 2700 s respectively. This tests that the ceiling can bind; it is not
replay of the retained T2 mission. Existing short state-dependent oracles alone
cannot demonstrate enforcement of a 2700 s coast ceiling.

Read `state_history_time_object` and compute `(next_time - previous_time).to_float()`;
never subtract rounded absolute float epochs. Verify
`processing_settings.results_save_frequency_in_steps == 1`. Preserve an ordered
per-arc interval trace with exact float words, count/extrema and native endpoint
coverage for each fresh T3 row, so the independent checker can check progress,
coverage and ceilings. Interval words are binary64 conversions of differences
formed in native Time. Validate coverage using native start/final epoch checks
and the unchanged 1e-6 s guard; do not require the exact Fraction sum of rounded
interval words to equal a subtraction of rounded absolute epoch labels. That sum
is diagnostic only. These are accepted full-step intervals, not RK stages or
rejected attempts. The original 0407 guard counts are **not** accepted-step data;
no retrospective T2 cap-activation telemetry may be invented. An inactive actual
T3 ceiling remains an explicit diagnostic limitation, even if agreement passes.

Complete focused checks, frozen required full portable/live tests, global Ruff,
strict OpenSpec validation and exact source/resource proof; commit/push the
qualified implementation before fresh retained admission. Freeze all checkout
mutations throughout full tests. Retain every failed qualification unchanged.
No bound or guard may be loosened to qualify this profile.

### One future observation question and independent decision

After qualification and explicit retained-run authorization, execute only T3 and
its exact repeat in fresh native environments: **two evaluations / six arcs** if
complete. This finite schedule defines one question, not a time/work quota.
Preserve attempted/completed counters, origins, interval telemetry, endpoint
states/masses/epochs, stderr/first error, resources and frozen-source receipts.

At departure ignition/cutoff and arrival ignition/cutoff define d2=T2 versus T3.
Independently derive saved d1=T1 versus T2 from exact float operands; compare
squared position/velocity norms and absolute mass with exact Fraction arithmetic
before display rounding. Require d2 <= 10 m / 0.0001 m/s / 1e-6 kg at **all four
boundaries**. Every previously above-gate d1 group must strictly decrease; each
within-gate group must remain within gate. Require exact same-profile canonical
state/mass/epoch/settings/origin repeats; retain actual delivered-target misses
separately, without substituting the older fixed-target native residual.

Save process/integrity status, agreement, contraction, repeatability and step-cap
activity separately. Native/integrity failures may stop collection early; decide
agreement/contraction only after the completed exact T3 repeat. Stop and retain
the first partial/failure, noncontraction, unsatisfied gate or end of this one level; no automatic retry, T4, P3, fitting or
new route. Passing agreement with an inactive ceiling is still only pointwise
agreement; it does not prove that the ceiling caused improvement or that the
physical solution is accurate. Unchanged paths cannot demonstrate a new accuracy
order. Even a contracting pass proves neither a truncation-error bound nor an
arithmetic floor, derivative adequacy, target closure, feasibility or safety.

## Consequences and revisit conditions

This changes only initial and maximum integration steps. It can cost more without
improving the adaptive path. Halving both cannot separately identify their causal
contributions. No expected runtime or improvement factor is promised. If the level
cannot qualify, loses contraction or still fails, preserve that result and design
a fixed-entry coast diagnosis before subdivision; do not extend the ladder by
default. A prospective design is not implementation or native eligibility.

M3/task 3.9 remain open. Science/model/safety adoption flags remain false; original
closure gates and physical conditions remain unchanged. Automation ariadna-m3
stays PAUSED. This record neither reactivates scheduling nor launches a calculation.

## Evidence and verification

- Existing [profile registry](../../src/space_nav/research_precision_profiles.py),
  [shared builder](../../src/space_nav/trajectory.py),
  [composer](../../src/space_nav/research_propagation.py),
  [campaign](../../src/space_nav/research_precision_campaign.py),
  [auditor](../../src/space_nav/research_precision_audit.py) and
  [native frame/time tests](../../tests/test_research_fixed_origin_native.py)
  establish the current seams and the positional P3-alias risk.
- Read-only installed TudatPy 1.0.0 source review: integrator/expose_integrator.cpp
  lines 444–450 exposes validation fields; simulator/expose_simulator.cpp lines
  140–149 exposes native-Time history; propagator/expose_propagator.cpp line 508
  exposes results-save frequency (all under dynamics/propagation_setup except
  dynamics/simulator). At the design checkpoint these interfaces still required native tests; E29.37 qualification below exercises them.
- This design checks saved file hashes/manifest/member shapes, pinned local source
  facts, independent scientific/design review, local links, diff and strict OpenSpec
  validation. No runtime source, historical artifact or moon_to_mars.py changes.
  No implementation, new SPICE, propagation, optimizer, native probe or retained
  scientific run; unchanged pytest/Ruff qualification is not rerun for prose edits.

Design-stage checks: baseline hashes/118-member shape and unchanged 72-runtime
map PASS; two independent read-only reviews PASS after clarifying native-Time
coverage, retained eligibility and repeat-before-decision. Local links, diff and
`openspec validate refine-physical-trajectory --strict` PASS. E29.36 is complete;
At that design checkpoint E29.37 implementation/qualification and E29.38 retained execution were unstarted.


## E29.37 implementation and qualification — 2026-12-16

The existing registry/composer/native factory/campaign/independent checker and
CLI now implement `precision-fixed-origin-rkdp87-t3-v1` and
`fixed-command-constant-inertial-step-refinement-v1`. Dispatch is by explicit
identity, preserving the original three-profile tuple and unqualified P3 behavior.
T3 changes only initial/maximum steps relative to T2; all relative/component
absolute tolerances, physical inputs, origin rules, termination and 1e-6 s native
time guard remain unchanged. No dependency or runtime module was added.

The collector authenticates all six saved ADR0407 rows, imports only the four
T1/T2/repeat rows with their original references, and records zero new work for
import. Saved source work (six evaluations/eighteen arcs), imported historical
work (four/twelve) and prospective fresh work are distinct. The independent
checker derives the exact recipe separately, authenticates the literal original
ADR0404/Q2 ancestry, and checks saved d1 plus the four-boundary d2 gates and trend.
Historical admission and original receipts are not rewritten.

Fresh T3 rows retain native-Time accepted-step interval words, count/extrema,
save-every-step setting and endpoint/span evidence. The checker verifies progress,
coverage and ceilings without subtracting rounded absolute epochs or imposing
an exact sum of rounded interval words. `audit.json` separately reports step-cap
activity and the actual final miss against `plan.target_state_si`; it does not
substitute the old fixed-target residual or infer that a ceiling caused improvement.
No retained T3 telemetry, numerical agreement or physical accuracy is invented.

### Verification and source proof

Measured base `da5cb552f87024466b9a97e62f62ea72f783b664` with uncommitted implementation; the frozen
snapshots preserve literal checkout status and exact measured source bytes.

- [Qualification](experiments/0408-step-refinement-qualification.json),
  [evidence capsule](experiments/0408-step-refinement-qualification-evidence.zip)
  and [final static admission](experiments/0408-step-refinement-static-admission.json)
  preserve exact sources, logs, receipts, failed attempts and member hashes.
- Cheap authenticated actual ADR0407/Q2 joins preceded costly full qualification.
  The final published qualification also passes producer and independent static
  admission against those actual saved parents, without scientific imports,
  native calls, SPICE or propagation in that static check.
- Artificial evaluator-boundary cold tests cover both manifest shapes, exact
  nested tuple/finite-word handling, four-row zero-call import, two fresh roles,
  complete/partial/first-error accounting, repeats, tampering and refusal.
  The final independent-auditor/cold focused set passes 121 cases; earlier combined
  focused checks pass 295 cases, and focused profile/composer checks pass 191.
- Real native artificial oracles pass 73 cases, including exact T3 builders and
  exposed minimum/maximum/handling readback, frame/state/mass/time/force checks.
  The 21600.25 s constant-state zero-RHS coast at epochs 0 and
  1004169273.4122404 s attains the T2/T3 5400/2700 s ceilings with positive
  native-Time steps. Original 0.01 m / 1e-6 m/s / 1e-8 kg analytic bounds,
  1e-4 m generic static add-back and native-time guard are unchanged.
  The binding still exposes no component controller-matrix getter; no new
  no-clamping or below-T2-tolerance claim is made.
- Required full `make test` succeeds: **10521 portable / 42 existing historical skips / 486 live**;
  **2302 checkout files frozen; 3963.623824 s**. Both portable and live lanes ran on the frozen checkout.
  Existing live qualification includes real SPICE parity; the new artificial
  T3 native oracles do not load retained mission ephemerides.
- Global Ruff and strict OpenSpec pass. Exact 72-runtime and current-to-Q2 maps,
  original 40+3 numerical+1 engineering ancestry, 15 resources, four Conda records
  and seven SciPy source pins are preserved in qualification. `moon_to_mars.py`
  and previous retained evidence remain unchanged.

### Interrupted attempts and recovery

The first cold synthetic campaign fixture used the wrong archived Q2 name;
its failures/log/original test source are retained, then corrected to the canonical
fixture name. Its old raw pytest-264 files had already been removed by pytest
retention, so this record does not claim that those raw fixtures were archived.
The first native scoped Ruff attempt reported twelve E402/E701 diagnostics;
those logs remain, and the corrected focused native/profile checks pass.

Required full01 was deliberately stopped after 5514 passing tests when final
review found missing derived target-miss/cap-activity reports. Its frozen snapshot,
pre-fix auditor source, interruption receipt and log remain. The reports and their
artificial tests were added; the final focused 121-case check passes. This was an
incomplete software qualification, not a consumed scientific observation.

Required full02 was interrupted after filesystem exhaustion: test output showed
failures/setup errors, and creating a temporary publication script failed with
`ENOSPC`. The log has no detailed pytest failure summary, so no individual test
or scientific root cause is asserted. The checkout remained frozen. Logs and
post-interruption/source receipts remain separately identified.
Only our generated temporary fixtures from interrupted full01/full02 were removed,
with inventories. The focused final synthetic fixtures were first archived and
verified byte-for-byte. To make room for a fresh required run, the completed
ADR0406 temporary `pytest-temp` tree was also removed after an independent check
of the canonical archive, five full-run receipts, 11909 archived new-test members
and 553 archived new-input members. Parent logs/receipts and all immutable repo
artifacts remain. Successful legacy temporary fixture copies were discarded;
they are not claimed to be archived in full. Full03 above is a distinct successful
qualification; neither interrupted attempt is relabeled successful.

### Outcome and remaining authority

E29.37 is implemented and software-qualified. Explicit T3 eligibility is separate
from `p3_qualified=false`. E29.38 remains **unstarted**: no retained T3 or replay
of retained T0/T1/T2, new mission optimization, initializer or propagation occurred.
Fresh retained admission/execution still requires the qualified push and explicit
user authorization. This qualification does not resolve ADR0407's failed numerical
speed gates, prove an accuracy order or arithmetic floor, reduce the delivered
miss, close the target, establish feasibility, adopt the model or certify safety.
M3/task 3.9 stay open, original gates/physical inputs remain fixed and automation
ariadna-m3 remains PAUSED. No T4/P3, new search or automatic retry is authorized.
