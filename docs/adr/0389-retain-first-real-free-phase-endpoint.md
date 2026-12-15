# 0389 — Retain the first real free-phase endpoint and watchdog failure

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted as evidence, not target success
Implementation / verification: native data complete; original process failed; separate saved-only audit PASS
Scope / milestone: M3; fixed Moon-to-Mars problem with free Mars arrival phase
Measured revision: `0adbb455ceaa24f296d40f3411234c0ebde699b8`, clean frozen checkout
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting)
Supersedes / Superseded by: none; [ADR0388](0388-renew-calculation-without-a-global-compute-cap.md) continues to govern compute authority

## Context and constraints

The user renews actual computation without a global compute cap. A fresh request
passed original44 physical source/15 resource/four Conda record checks, qualified
source/test pins and actual native SPICE/kernel coverage admission. Vehicle,
initial lunar state, candidate, dates, forces, bounds and1000m/0.01m/s gates stayed
fixed. This is the first actual free-arrival-phase run, not a replay of ADR0387's
pre-native refusal. The retained failures remain immutable.

## Observations

One actual SciPy TRF+LSMR call returned status0/success=false after18 objectives
and11 fresh central Jacobians. All154 native evaluations/462 attempted arcs
completed, final resource verification passed, and genuine returned objective136
was repeated exactly in151. Center152 and seed153 also replay exactly.

| Paired observation | Shared Mars phase (rad) | Position miss (m) | Velocity miss (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: | ---: |
| Fresh seed0 | 2.1435010253109548 | 72174102.95291875 | 815.6016750589462 | 500.4326106030531 |
| Returned136 / repeat151 | 2.1847376791975246 | 19444239.452019036 | 54.78740939690912 | 500.64144458997504 |

Both blocks improve across the paired run, while phase is a permitted free
variable shared by position and velocity. This is not a same-phase physical
command attribution. Against the original fixed F0, the returned miss is
21946309.366791185m/4862.694880811085m/s; old F0 remains unsatisfied.
The last local paired step reduces velocity but increases position from
19421851.00937032m to19444239.452019036m. Joint and command strict progress are
therefore false, despite diagnostic quality ratios about0.9235. The selected
point is the genuine optimizer return, not a cheaper probe.

Nominal closure is false. No tighter-profile propagation was dispatched, so
four-boundary nominal/tighter agreement remains untested. Returned active_mask
is all zero, not a stationarity certificate. Mass stays strictly above500kg dry;
0.6414445899750376kg remaining headroom is not a proof of global infeasibility.

## Process failure and independent check

The native phase saved a complete result and passing completion receipt after
438s, but its process exited2 before successful stdout/parent receipt. The outer
owner took439.414742416s. Independent audit was not dispatched by that failed
original episode. The first error is `TimeoutError: original phase deadline exhausted`.

The local caller passed its preparation120s deadline to a fixed-lifetime watchdog.
Admission correctly rearmed the active signal to the native deadline, but the
watchdog's post-yield check still used the expired120s argument. The episode
caller has the same defect. Actual1200s collection/1320s native/1500s parent caps
were not exhausted. Preserve this failed process; a passing data receipt cannot
turn exit2 into process success.

A separate saved-only invocation reconstructed the exact original bundle pin
and used the unchanged independent Decimal90/exact checker. Complete numerical
evidence PASS in1.006452s checker time/1.239557s overall, still inside the original
request window. It made zero native, SPICE or optimizer calls and changed no
request/result words. This authenticates saved numerical evidence only; it does
not repair the original process, prove force-model accuracy or establish safety.

## Options, decision and next work

Do not replay the same deterministic E27 seed or discard this useful return.
Repair the two watchdog lifetimes while retaining the original preparation alarm,
authenticated readiness transition and scientific checks. Qualify artificial
operation beyond120s within the full enclosing deadline, plus blocked initial
reads and existing cold paths, before further retained execution.

Then use a prospectively specified authenticated restart from the actual returned
and repeated command, with fresh phase initialization and Jacobians. This is not
restoration of SciPy trust-region state. Inspect real stagnation rather than
blindly spending more iterations. The user's continued compute authority remains
active; no new permission is needed solely for computational effort. Physical
inputs, scientific tolerances and every failed artifact remain unchanged.

## Evidence and verification

[Outcome and exact returned commands](experiments/0389-renewed-outcome.json),
[separate saved numerical audit](experiments/0389-saved-audit.json), and
[closed raw evidence](experiments/0389-renewed-native-evidence.zip) retain716
members, all690 compact snapshots, original receipts/logs, request, preflight,
source bytes, owner and before/after hashes. The checkout stayed frozen.
The closed archive SHA256 is
`f3e345427ef48836baf9f5bd3ef8ef95b594cd566b7e33bf5f3857bbefd76baf`.
Existing runtime qualification is ADR0387's291targeted/9474portable/413live/Ruff;
no full test rerun for this evidence-only stage. Links, archive inventory/facts,
diff and strict OpenSpec validation are required. Repair qualification is pending
and must be recorded separately. M3/task3.9 remains open.
