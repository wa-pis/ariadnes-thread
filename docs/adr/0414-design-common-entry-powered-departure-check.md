# 0414 — Locate departure-burn disagreement and design a common-entry check

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted design; no native execution authorized by this record
Implementation: E29.46 software-qualified; E29.47 consumed in [ADR0415](0415-retain-powered-departure-comparison.md)
Scope / milestone: M3, E29; departure ignition through scheduled departure cutoff
Base revision: `91c9ad823b854ad4396b46c43685a3b886cb13cd`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [powered departure requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-the-powered-departure-from-one-ignition)
Supersedes / Superseded by: none; follows [ADR0413](0413-retain-fixed-origin-cutoff-state-result.md)

## Context and saved observations

E29.44 reproduced the archive T3 coast endpoint within 6.46 cm by switching
only the saved cutoff state. The next narrower question is whether the two
registered burn recipes, from an identical ignition, reproduce the saved
cutoff difference at an identical native cutoff time.

Read the authentic [0407](0407-retain-contracting-constant-origin-observations.md)
T2 rows 4/5 and [0409](0409-retain-step-only-precision-observations.md) T3
rows 0/1 using the [literal archive and row pins](0410-design-common-entry-t2-t3-coast.md#bind-one-immutable-entry-and-both-reference-ends).
Commands, phase, point, environment inventory, fixed departure origin and
all seven ignition words agree; each profile repeats its own saved
boundaries. At the saved cutoff (4594.079032660 s after ignition, from the
constructor words), the signed differences T3 − T2 are:

| Record or representation | Position norm | Velocity norm | Signed mass |
| --- | ---: | ---: | ---: |
| Saved ignition | 0 mm | 0 µm/s | 0 kg |
| Cutoff before restoring SSB position | 0.607257409 mm | 0.459733928 µm/s | −1.145963324e-10 kg |
| Cutoff after restoring SSB position | 0.611732827 mm | 0.459733928 µm/s | −1.145963324e-10 kg |

Let `r_i = saved_SSB_i − (exact O1 + saved_local_i)` for each saved cutoff
position. The exact vector equation is `ΔSSB = Δlocal + (r_3 − r_2)`;
`‖r_3 − r_2‖` is 7.112630194 µm and velocity/mass are unchanged by add-back.
The saved difference therefore exists before restoring the coordinates. The
canonical endpoints match the two cutoff states used by E29.44 exactly.

**Localization limit:** ignition agrees; cutoff is the first *saved* place
with a difference. There are no paired interior states. T2 has no accepted
step trace; T3 retained 19362 departure intervals (first 0.03125 s, maximum
0.9375 s), without interior state words or raw keys. A step interval alone
cannot reveal a state difference. The cutoff float labels match and T3 has
zero native offset words, but there is no archived concurrent native-time
comparison. One label ULP near cutoff is about 119 ns; at the saved SSB
speed that duration is about 3.94 mm of linear displacement. This is a
scale comparison, not a measured offset or an error bound. The archives
bracket where the difference was first observed; they cannot locate the
first departure from agreement inside the burn.

## Decision and rationale

Reuse the campaign, independent audit and `_run_sampled_arc` machinery for
**one departure-only T2 control followed by at most one T3**. Authenticate
the two archives, selected/repeat rows, and E29.44 cutoff identity before
native setup. Pin the original candidate, source/qualification ancestry,
Tudat/Conda resources and entire original environment span. Both runs use
fresh identical environments, the same fixed departure origin
`AriadnaResearchOrigin0`, same 2000 kg ignition state, exact departure
constructor TDB words `0x1.d2d247f9d7e7ap+29` and `0x1.d2d2d78a79c38p+29`,
and the same Moon-relative TNW engine, thrust, Isp, mass-rate model and
force settings. Do not construct a new schedule from rounded times or
shift the commanded duration. No second burn, coast, optimizer or retry.

Use the existing RKDP87 departure profiles, preserving every setting:
T2 initial/max **0.0625/1.875 s** and T3 **0.03125/0.9375 s**; both use
min `1e-8 s`, rtol `1e-14`, and the same component atols
`[1e-6,1e-6,1e-6,1e-9,1e-9,1e-9,1e-12]` SI. Initial and maximum steps
change together; this comparison does not isolate either. Preserve the
sampled guards and 1 µs completion guard. Capture all accepted full-step
states, including both endpoints: seven local SI words, ordered native
history indices, projected labels, native adjacent-interval words and
endpoint offsets. Verify exact native ignition/readback in both runs,
finite positive mass above dry mass, and unchanged burn semantics. Reuse
the shared native arc and telemetry path rather than adding a second
integrator or splitting the burn.

### Replay and comparison decisions

1. Run T2 first. An invalid arc, scheduled native cutoff mismatch, or
   failure to reproduce the archived T2 local/canonical cutoff words and
   projected epoch labels stops before T3. Historical replay establishes
   equality of saved words only. Preserve the first failure/partial result.
2. For a valid pair, compare actual start/end `Time` keys directly and
   check both terminal keys against the scheduled native cutoff, before
   any projection. Keep raw differences as diagnostics on mismatch and
   withhold the scheduled-cutoff verdict. The existing completion guard
   still applies; passing it does not prove equal scheduled native keys.
3. For an eligible pair compute T3 − T2 in the shared local origin and in
   canonical SSB, including exact add-back residuals, velocity and mass.
   Separately verify T3's archive replay against its local/canonical
   cutoff words and projected labels. Report whether both archived
   cutoffs reproduce exactly. A valid fresh contrast can still be
   measured if T3 drifts, but drift leaves attribution to the historical
   cutoff unresolved. Apply the existing local numerical gates
   (10 m / 0.0001 m/s / 1e-6 kg) to the fresh scheduled-cutoff comparison
   only. This gate pass, native coepoch, and bitwise replays are separate
   decisions. No claim about the prior four-boundary contraction verdict.
4. Merge the two ordered histories by direct native-key comparison. Save
   a complete ordered receipt of paired and unpaired indices; each match
   cites both states and a zero native time difference. Use only actual
   shared keys to report the earliest observed nonzero state delta and
   the preceding observed agreement. If there are no informative shared
   interior keys, report the ignition-to-cutoff bracket only. An observed
   bracket describes saved samples; it cannot exclude an earlier
   excursion and reconvergence. No nearest-neighbor pairing, resampling,
   interpolation, imposed checkpoints, or binary search on rounded labels.

The independent saved-only audit verifies archive hashes/selections,
ordering and coverage of the native receipts, endpoint/entry bindings,
telemetry, counters, guards, exact signed differences and gate arithmetic.
Receipt equality is sourced from the live native comparator; a projected
label does not make it independently reconstructible offline. Qualify
that comparator on native artificial cases with distinct keys sharing one
projected label. Artificial checks also cover no shared interior keys,
replay refusal before T3, T3-only drift, unequal cutoff times, partial
work, add-back rounding and gate edges. Qualify the actual cold path and
required portable/live/Ruff/strict checks on frozen sources before any
separately authorized retained run. No research wall-time quota; the
scope is two departure arcs at most.

## Alternatives, consequences and revisit conditions

Subtracting only the archived cutoff words cannot resolve native timing;
searching through interval lengths cannot reveal the first different
state. Forced checkpoints change the accepted step sequence, so they
would answer a different numerical question. Consider a separate validated
same-epoch sampling design only if the unmodified pair leaves the interior
bracket too wide for a concrete next decision. No new profile, physical
model, tolerance or mission gate is adopted. Neither recipe becomes a
physical reference. M3/task 3.9 remain open and automation remains paused.

## Evidence and verification

- [Saved review](experiments/0414-departure-cutoff-archive-review.json) and
  [standard-library reproducer](experiments/0414-departure-cutoff-archive-review.py)
  verify three pinned archive pairs, 254 ZIP entries including manifests,
  four selected/repeat rows, the E29.44 cutoff joins and exact signed
  differences. Run the reproducer from the repository root with Python
  `-I -B`; it prints the report to stdout. No SPICE or integration ran.
- Checked facts, report reproducibility, links, diff and strict OpenSpec.
  No runtime changes; pytest was not repeated for this design.

## E29.46 implementation and verification

The shared campaign now admits the unchanged archived ignition and the
cutoffs that entered E29.44. Native departure collection saves every
accepted state and merges original `Time` keys, including when two distinct
keys have an identical float projection. The T2 archive replay gates T3.
The saved-only auditor verifies the ordered native receipts, exact
local/canonical differences and add-back correction, and distinguishes
scheduled native cutoff agreement from historical replay and local gates.

- **Actual inputs:** producer and independent auditor admitted 104
  protected paths before tests and 107 with the completed source
  qualification. Both checks performed zero scientific imports, calls or
  retained evaluations.
- **Artificial verification:** 13 cold campaign/audit cases, 2
  portable factory cases and 8 live native artificial cases cover
  changed and coinciding time keys, no informative overlap, analytic
  powered state/mass, replay refusal before T3, partial records, T3 drift,
  exact rounding and inclusive numerical gates.
- **Required suite:** 10571 portable passed / 42 existing
  historical skips / 501 live passed. JUnit case identities match the
  complete portable collection. 2329 checkout files
  remained frozen; runtime source hashes, Ruff, diff and strict OpenSpec
  passed. The existing time-sensitive E28 timeout tests ran separately
  before the parallel shards, with their original limits.

[Qualification](experiments/0414-powered-departure-qualification.json) and
[immutable evidence capsule](experiments/0414-powered-departure-qualification-evidence.zip) bind the exact measured
sources, test logs and cases, static receipts and artificial result records.
No physical model, tolerances or mission gates changed. E29.47 was not run;
it still requires separate explicit authorization and fresh pinned admission.

The later authorized E29.47 result is recorded in [ADR0415](0415-retain-powered-departure-comparison.md).
