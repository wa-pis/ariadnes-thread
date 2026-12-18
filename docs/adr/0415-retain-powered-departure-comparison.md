# 0415 — Retain the single T2/T3 powered-departure comparison

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — preserve the first authorized result
Implementation: E29.47 consumed; 2 departure arcs attempted, 2 completed
Scope / milestone: M3, E29.47; lunar departure ignition through scheduled cutoff only
Base revision: `aece5d0b2d7dd421167560fee283e31da1948ee0`, measured on a clean checkout
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [powered departure requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-the-powered-departure-from-one-ignition)
Supersedes / Superseded by: none; records collection under [ADR0414](0414-design-common-entry-powered-departure-check.md)

## Context and constraints

ADR0414 found a 0.607257409 mm local difference at cutoff with no historical
paired interior states. The authorized check used one T2 departure first;
only exact T2 replay at the scheduled native cutoff could permit one T3.
The fixed ignition, origin, commands, mass, force model, native resources,
profile settings and all tolerances were bound to E29.46. No coast, arrival,
optimization or retry was requested. Offline preflight authenticated
107 protected paths without scientific calls.

## Observations

2 departure arcs attempted, 2 completed; 5 journal
records and zero repeats. Owner elapsed 170.603227 s;
campaign elapsed 168.505073 s. Process status:
`completed` (`departure-compared`). Accepted-state counts include
ignition. Both native ignition and cutoff keys agree, and each terminal
key equals the scheduled native cutoff. The replay classifications concern archive words, while coepoch
concerns the native receipts from this run.

- `departure-t2`: 21970 retained states (including ignition); native cutoff offset `0x0.0p+0` s.
- `departure-t3`: 19363 retained states (including ignition); native cutoff offset `0x0.0p+0` s.

The largest accepted intervals were 1.45916538086 s for T2 (below its 1.875 s cap) and 0.9375 s for T3 (at its cap). Both the initial step and maximum step differ between recipes; this comparison does not isolate either.

At the same scheduled native cutoff, T3 − T2 is 0.607257409 mm locally, 0.611732827 mm in SSB, and 0.459733928 µm/s. The canonical comparison passes all gates.

| T3 − T2 | Position norm (m) | Velocity norm (m/s) | Signed mass (kg) |
| --- | ---: | ---: | ---: |
| Local cutoff | 0.000607257408844 | 4.59733928144e-07 | -1.14596332423e-10 |
| Canonical SSB cutoff | 0.000611732827313 | 4.59733928144e-07 | -1.14596332423e-10 |
| Add-back correction | 7.11263019403e-06 | 0 | 0 |

The independent audit verified the signed component identity `ΔSSB =
Δlocal + Δadd-back` from the saved words. The canonical fresh contrast
passes all gates (10 m / 0.0001 m/s / 1e-6 kg). Neither the local difference nor the
add-back term carries its own gate verdict.

Both historical cutoffs replayed bitwise. This reproduces the saved difference at a common scheduled epoch; it does not supply raw historical native keys.

41331 ordered merge receipts contain 2 shared native keys, of which 0 are interior. Preceding agreement: indices `[0, 0]` at `0x1.d2d247f9d7e7ap+29` TDB seconds since J2000 (projected +0.000000000 s after ignition). First observed nonzero difference: indices `[21969, 19362]` at `0x1.d2d2d78a79c38p+29` TDB seconds since J2000 (projected +4594.079032660 s after ignition). No shared interior keys; only the endpoint bracket is supported. This is a bracket from observed samples: an earlier excursion and reconvergence remain possible.

## Decision and rationale

Keep this first result attached to the qualified checkout. Comparing
rounded epochs or retrying until the archive matches would answer a
different question. Local numerical comparison; no convergence or target closure claim.

## Consequences and revisit conditions

This evidence concerns one fixed departure only. It does not establish a
continuous onset, convergence, target closure, physical accuracy or
mission safety. No new profile, tolerance, or model is adopted; M3/task
3.9 remain open and automation remains paused. No further run is authorized
by this result.

## Evidence and verification

- [Outcome](experiments/0415-powered-departure-outcome.json) and
  [immutable evidence capsule](experiments/0415-powered-departure-evidence.zip) retain the one-shot
  claim, inputs, receipts, journal, accepted states and offline audits.
- The maintained audit was reproduced separately with scientific imports
  blocked, and the independent standard-library review checked the saved
  receipts without rerunning either profile. The run inventory was
  unchanged across both auditors. Offline checks verified
  108 pinned entries (including the request) and
  2331 frozen checkout files.
- Facts, links, diff and strict OpenSpec were checked. No runtime source
  changed; pytest was not repeated for this collection stage.
