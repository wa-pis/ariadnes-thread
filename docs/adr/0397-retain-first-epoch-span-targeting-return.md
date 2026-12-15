# 0397 — Retain the first epoch-span targeting return

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted as a measured result record; no mission acceptance
Implementation / verification: actual complete fit, independent scientific evidence audit and saved-only review PASS; target closure false
Scope / milestone: M3; fixed Moon-to-Mars problem and free arrival phase
Measured revision: `b9299776be971c9b8b98a662090fc284f5c5a5e3` (clean and pushed before dispatch)
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Related decisions: [ADR0396](0396-keep-burn-epochs-distinct-in-the-numerical-domain.md), [ADR0388](0388-renew-calculation-without-a-global-compute-cap.md)

## Context and constraints

ADR0396 qualified the epoch-aware measured-span method after the original static
refusal in ADR0395. The user's renewed instruction removes the global compute
cap. This record retains one completed fit under the existing18/239/717 work
and120/1320/60/1500s operational envelope. Physical inputs, original44 physical
sources/15 resources/four Conda records, numerical profiles/h, orbit goal and
1000m/0.01m/s plus mass/event/resource/precision gates remained unchanged.

## Observations

The new static retained admission passed all832 corner/probe checks before
factory dispatch; preflight2.460433s. Parent entry/native/audit exits0; all
owned processes completed, checkout stayed frozen and final resources verified.
Owner elapsed638.444451s; native process632.492334s; audit process2.906387s.
There were226 complete evaluations/678 arcs,18 objectives and17 Jacobians.
The optimizer genuinely returned objective210; exact returned-repeat223,
center-last224 and seed-last225 replays agree exactly. No probe was adopted.

| State / target phase | Position miss (m) | Velocity miss (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: |
| Historical0391 return at its delivered phase | 16339941.134813989 | 40.29486890388888 | 500.1423899754011 |
| Fresh phase initializer, same physical seed, repeated225 | 16352626.214163031 | 38.77997168859011 | 500.1423899754011 |
| Genuine210 / exact repeat223 | 7806659.1418765085 | 23.456978047718575 | 500.0022159826649 |

Final canonical phase: `0x1.40ceedd6a7f7fp+1` rad; original physical six-control seed and
fresh initializer phase are distinct provenance roles. The selected final point
is inside the unchanged physical bounds and current numerical box. Nominal mass
headroom is about2.216g; it is a measured deterministic margin, not robustness.

SciPy status0 / success=false: maximum18 function evaluations, **not** xtol/ftol
stagnation or convergence. Raw status=completed and termination=solver-limit.
Process success and genuine returned data do not require optimizer convergence.
Nominal closure is false. No tighter-profile evaluation was attempted because
nominal closure failed; current numerical agreement remains unmeasured. The prior
ADR0393 profile disagreement is unresolved, not repaired by this fit.

Both existing strict last-step command/joint progress flags remain **false**:
the final accepted step improved weighted cost/velocity but regressed position
(7797468.022550m to7806659.141877m; velocity23.766218m/s to23.456978m/s).
Its saved joint quality ratio1.0189356407327146 only compares that local weighted
reduction with its forecast; it is not99% accuracy or probability. Separately,
the entire block improved **both** miss norms relative to its fresh-phase seed.
Do not relabel this block-global observation as a passing last-step criterion.

## Options considered and decision

Retain the complete outcome and all failures/history unchanged. Reject mission
acceptance, best-probe substitution, weakening tolerances or repeating the original
0391-seeded block unchanged. The actual function-evaluation limit interrupted a
valid returned optimization block; investigate reusable continuation from210/223
under existing compute authority, with a separate immutable empirical anchor and
latest-return identity. A next method must authenticate the saved return/phase,
preserve false gates and replay the new seed; this record alone changes no code.
Increasing iteration count cannot itself establish a feasible trajectory.

## Consequences and revisit conditions

This establishes useful block-global physical-state progress within the specified
model, not target closure, physical accuracy or mission safety. M3/task3.9 stays
open. At nominal closure, stop fitting and require same-command/phase tighter
closure and all four10m/0.0001m/s/1e-6kg agreements. A failed agreement calls for
same-candidate integration-precision qualification before another optimizer retune.
New stagnation or scientific guard failure requires analysis, not an unchanged
restart loop. Physical input/goal/vehicle changes still require user choice.

## Evidence and verification

[Outcome](experiments/0397-epoch-span-fit-outcome.json) and
[closed evidence](experiments/0397-epoch-span-fit-evidence.zip) retain the entire
actual root, snapshots, claims/process receipts/source/static checks, genuine
return/replays, numerical audit and independent saved-only review with frozen
input/output manifests. Independent saved-only review13405/13405 PASS; zero new
SPICE/propagation/optimizer work and no scientific audit replay during that review.
Archive: 12963057bytes/1166members,
SHA256 `12d95ee702f311c37999570d1b5b5b72931055454c329745525b3ae8d3668d80`. Original0395 failure is referenced, not overwritten.

Runtime remains the qualified b929977 implementation:9853portable/42existing
archive skips/413live/Ruff/strict passed in ADR0396. Full tests are not repeated
for this evidence/documentation-only stage. CRC/inventories/source preservation,
facts/local links/diff and strict OpenSpec checks accompany commit/push.
