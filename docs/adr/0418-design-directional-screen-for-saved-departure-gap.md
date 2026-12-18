# 0418 — Refine the saved departure gap using directional position bounds

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — design for a separate saved-only diagnostic
Implementation: E29.52 fully qualified; E29.53 consumed once and audited, localization unresolved ([ADR0419](0419-retain-directional-screen-result.md))
Scope / milestone: M3, E29; 87 saved interior epochs after lunar ignition
Base revision: `003bb85af496ecd0b677020dcd351a3d18c0ac4b`, clean
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [directional-screen requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-refine-the-saved-departure-gap-with-directional-position-bounds)
Supersedes / Superseded by: none; extends the evidence of [ADR0417](0417-retain-powered-departure-common-grid.md) without replacing its result

## Context and constraints

[ADR0417](0417-retain-powered-departure-common-grid.md) independently
audited the one-second T2/T3 grid. The last below-level point before the
first sustained above-level sequence was 2610 s elapsed TDB. The
sequence starts at 2698 s, so the 88 s gap fails the 4 s anchor rule.
The original native endpoint bracket is still the accepted result.

Read-only checks confirmed all 87 saved records at 2611–2697 s are
`unresolved / overlaps-level`. Every one retains both four-node supports,
time boxes, local position boxes and the two screen contributions.
The time axes were admitted, and none of these records failed the limits
for timing/arithmetic or for the empirical screen. The obstacle is that
the saved screened intervals contain the 0.10 mm level. This does not
identify which contribution prevents a sign decision at each epoch.

Question: can the already audited **directional** bounds on the local
position difference resolve enough of these 87 samples to satisfy the
original rule? Preserve the knots, midpoint, interpolation, thresholds,
1 s grid, 10 µm timing/arithmetic limit, 20 µm empirical limit,
strict sign tests, three-successive-above rule and 4 s anchor limit.
No position or state is propagated, no clock is re-fit, and no new query
epoch is requested.

## Options considered

- Keep the original result. It remains valid and is the fallback if the
  tighter calculation cannot certify an anchor.
- Use the saved per-axis boxes to enclose the norm directly. The old
  timing contribution turned a directional box into an isotropic
  radius around the nominal norm; the box can carry a tighter constraint,
  especially for uncertainty transverse to the separation. This needs
  only the saved evidence, not another interpolation or time reconstruction.
- Tighten the empirical terms with shared-time bounds for the same
  wider-minus-primary and withheld-node functions. This would require new
  interpolation arithmetic and its own proof and qualification. Defer it
  unless the simpler check leaves a specific reason to pursue it.
- Densify the grid, search by bisection, or accept a farther anchor.
  A denser grid does not fix a threshold overlap, the trace has no
  monotonicity guarantee, and accepting a farther anchor relaxes the gate.
  None is part of this design.

## Decision and rationale

Pin the [ADR0417 outcome](experiments/0417-powered-departure-grid-outcome.json)
at SHA-256 `e1f142eb990484df32c8a86da4c39f373fcdc324c9c5a8a7ce12789edee5c475`
and [capsule](experiments/0417-powered-departure-grid-evidence.zip)
at `cab3e86991665745abd4b6430ba7e233af9248e7790745d5c0bcce14e74ca11f`.
Authenticate the member manifest, reviewed comparison and passing audit
bound to the comparison digest; bind the ADR0415 source and full E29.49
qualification identities, clock, endpoints, units and ordered 4594
classification records to the retained receipts. Require the exact 87
`unresolved / overlaps-level` rows in the declared window. Do not select
rows based on improvements.

For each eligible retained row, read the independently audited adjacent
Hermite position boxes of T2 and T3 in local J2000 metres. For coordinate
`i`, let `[l_i,u_i] = [T3_i.lo - T2_i.hi, T3_i.hi - T2_i.lo]`. The
difference between adjacent interpolants belongs to this Cartesian box
for every admitted choice of node times, even when coordinates or clocks
are correlated. The minimum and maximum squared norms over the box are
respectively

```text
L2 = sum(max(l_i, -u_i, 0)^2)
U2 = sum(max(abs(l_i), abs(u_i))^2)
```

The first picks the point closest to the origin in each coordinate; the
second picks the farthest. Use exact rational arithmetic and round the
square roots outward at the existing `10^-12 m` resolution to obtain
`L` and `U`. The point nominal contrast and the legacy timing bound
`B` are unchanged. Keep the four empirical residual bounds per profile,
their maximum per profile and the original combined `E` unchanged.
Use the full empirical radius in all directions:

```text
new_screen = old_screen ∩ [max(0, L - E), U + E]
```

A vector norm can change by at most the norm of an added vector.
Thus the directional part encloses the same time-uncertain interpolants;
adding the same `E` preserves the old empirical allowance. The
intersection can only tighten the two supported **screening** ranges.
This is not a bound on the continuous trajectory or an independent
validation of the empirical allowance. Do not cancel or project
empirical residuals, fit new states, or shrink clock boxes to force a
decision. At qualification and review, report the directional range,
old/new screened intervals, unchanged `B`/`E` and strict sign per row.

Verify finite, ordered, canonical rational operands, midpoint membership,
the saved support and eligibility checks. Reject bad pins, missing or
changed target operands, inconsistent bounds or an empty intersection;
the former endpoint result stays in force. Classify `below` only for
upper < 0.10 mm and `above` only for lower > 0.10 mm. Equality or overlap
leaves `unresolved`. Outside 2611–2697 s carry the original classification
and reason exactly, including the earlier unknowns. Apply the original
ordering rule to all 4594 combined classifications: first three
consecutive interior `above`, last prior `below` within 4 s. The first
run can move earlier. If that first run lacks an anchor, a later run
cannot substitute. Retain the endpoint bracket on refusal or no qualifying
anchor. Preserve earlier unknowns and isolated above-level points;
either prevents a first-grid-crossing claim.

## Consequences and revisit conditions

This gives one bounded test: authenticate all saved classifications and
tighten exactly 87 rows once, then audit separately. No improvement is
promised; the original empirical radius may still dominate. If the
check fails to find a qualifying bracket, record the remaining overlaps
and whether the directional timing range narrowed their screens, stop,
and keep the original bracket. An earlier unexamined overlap remains
unknown. Do not extrapolate to other burns, onset, mission closure or
physical accuracy. No retuning, repeat, alternative grid or successor
experiment is authorized. Automation remains paused.

## Evidence and verification

- Design facts verified by reading authenticated saved rows and the
  audit, not by recalculating intervals. The original comparison member
  SHA-256 is `ad87e86274c968d290f2ee409571c9d726919e1bd4351af5ee3d67cc363967df`;
  the independent audit member is `28bba9b36790f81d4ddde5aa27c9bee7a72f989595fd3e4de991348ad36597f4`.
  No retained refinement, SPICE, integration or pytest ran.
- E29.52: qualify on exact artificial bounds with a transverse-only
  improvement, a component crossing zero, an exact threshold touch,
  empirical overlap, inconsistent/tampered receipts, and ordered
  first-run cases including 4 s acceptance and 5 s refusal. Exercise a
  full-shape 87-row allowlist/4594-label replay and ensure non-target
  rows stay unchanged. A cold independent standard-library audit shall
  reconstruct each box and the extremal squared norms (clamp toward zero
  for the minimum; check corners for the maximum), verify outward
  rounding independently by integer-square comparisons, then reproduce
  the intersection, signs and full-sequence decision without importing
  the producer. Run required project checks before retained execution;
  scientific live tests need explicit authorization when excluded.
- E29.53: only after qualification and separate authorization, run one
  saved-only refinement and one independent audit, retain the first
  result or refusal with all exact bounds, merged classifications and
  process receipts. A valid unresolved result passes the experiment
  recording gate but does not narrow the accepted interval.

## E29.52 implementation and restricted verification

The separate `space_nav.research_departure_refinement` cold entry checks
the immutable E29.50 capsule and separates `check`, `refine` and
`audit`. It leaves the qualified E29.50 source inventory intact.
Static admission authenticated all 4594 saved labels, the 87 target
operands and both native endpoints without calculating a new retained
interval. The refinement output binds the old nominal positions and
empirical operands by digest to the immutable parent witness; it records
the original screen, original B and E, outward directional bound and
intersection for each replacement.

The independent auditor does not import the producer. It clamps the
origin to the difference box and enumerates its corners for the extrema,
verifies both rounded bounds by exact square comparisons and checks the
intersection, strict labels and first eligible bracket on the full
sequence. Four full-size artificial cases cover the 4 s acceptance
(`[2694, 2698] s`), 5 s refusal, a first unanchored run that a later
run cannot replace, and an earlier eligible run. All keep the 4507
untargeted labels unchanged. Unit and cold cases also cover transverse
improvement, zero crossing in a component, equality at the threshold,
empirical overlap, pinned-input corruption and a changed audit receipt.

[Restricted qualification](experiments/0418-directional-screen-qualification.json) and its
[immutable evidence capsule](experiments/0418-directional-screen-qualification-evidence.zip) record 33
focused passes and the frozen portable lane: 10641 passed,
42 existing historical skips, exact selected case coverage.
Ruff, local links, diff and strict OpenSpec passed.

The full scientific live suite needs SPICE/integration and was excluded
from this stage. The receipt is deliberately not retained-ready, and
`refine` and `audit` on retained inputs still require complete E29.52
qualification plus separate E29.53 authorization. The requested push
skips auto-CI for this commit because it would start SPICE; the workflow
configuration is unchanged. No SPICE, integration, or E29.53 ran.
The original endpoint bracket and automation PAUSED stay in force.

## E29.52 full live qualification

The [full qualification](experiments/0418-directional-screen-full-qualification.json) and
[immutable live evidence](experiments/0418-directional-screen-full-qualification-evidence.zip) record all 508
selected live regression tests passing without skips on frozen
`e5a3e71`. The executed case IDs match the full
live collection. Production code, tests, environment definition and
build recipe match the restricted checkpoint, which is independently
pinned and retains 33 focused passes and 10641 portable passes with
42 historical skips. No portable or directional comparison was rerun.

SPICE and integration were confined to the authorized full
`make test-live` run. CI was skipped for this evidence commit because
its separate SPICE smoke check is outside that authorization. The
E29.52 qualification gate is satisfied; separate E29.53 authorization
is still required. No retained refinement or audit ran, and the original
endpoint bracket and paused automation remain in force.

## E29.53 retained outcome

[ADR0419](0419-retain-directional-screen-result.md) records the single saved-only run and independent audit.
All 87 intervals narrowed and all still overlap the threshold. The 88 s
gap fails the 4 s rule. The original endpoint bracket stays in force.
