# 0429 — Design the first E33 physical trial with TNW refusal capture

Date: 2026-12-21 (Europe/Samara)
Decision status: accepted — user selected `d0004-t0001`; design only
Implementation: [offline path verified in ADR0430](0430-verify-e33-tnw-capture-offline.md); native qualification and retained execution are separate gates
Scope / milestone: E33.8–E33.10 in M3
Reviewed revision: `34ba69c7109c7f10b934b16b6a491cf530d9e6f1`
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-the-selected-e33-physical-seed-and-capture-the-first-tnw-refusal), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Supersedes / Superseded by: none; follows [ADR0428](0428-retain-original-m2-grid-screen.md) and extends the capture contract of [ADR0425](0425-design-tnw-first-refusal-capture.md) for a separate native path.

## Question and fixed inputs

Can the unmodified M3 model propagate one deterministic finite-burn
seed for this candidate in both T2 and T3, do the profiles agree at the
four arc boundaries, and do both endpoints meet the same Mars orbit
target? If a TNW basis refusal stops the trial, retain the first operands
at the refusal so it can be attributed offline. This is a fixed-command
trial, with no fitting, correction or second candidate.

| Input role | Pinned identity |
| --- | --- |
| [ADR0119 M2 reference](experiments/0119-m2-reference.json) | `3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0` |
| [ADR0428 grid](experiments/0428/grid.json) | `a7f57d0bd6d0c17a8b37ded9309f82e080133813e64603ed9d3d17ca6e88c50d` |
| [ADR0428 audit](experiments/0428/audit.json) | `4d25ebb1503f4cb85a6f0638c09bc2c343e601243540e6b2ee8cb333cc361c50` |
| [M3 scenario](../../examples/m3_feasible_mission.toml) | `2c3b2a140d6e6ea00c2173caab5c51b1c4be87a112d2dec28a40cd1e2a0a9b42` |
| [R1/M2 scenario](../../examples/r1_m2_reserve_reference.toml) | `f54eddf329d602fb91ff04973acc025abb8cb61b284cf0ad6e6149e369dbed2b` |
| [Ordered kernel baseline](../../tests/data/reference_kernel_baseline.json) | `3e8f83250ecb068ac71311f187cc25a41a0230c511b881a4408f83fb9791ef9f` |

Authenticate these bytes, compare all `d0004-t0001` fields bitwise
across the two ADR0119 fronts, ADR0428 front and its unique solved row,
and check verified audit membership and normalized scenario equality.
Use a private admission for this one legacy member. Reuse shared
primitives rather than repinning the old E31/E22 runner. Leave public
M3 admission and the design-only off-front path unchanged; no M2 replay.
The candidate's two epochs below are authoritative binary64 TDB seconds
from J2000. UTC is a display label. Preserve the archived duration and
apply the existing epoch consistency tolerance of 1 µs.

| Boundary | Binary64 TDB (hex) | Archived UTC |
| --- | --- | --- |
| Departure ignition | `0x1.d3de1f6af5aacp+29` | `2031-02-03T20:39:04.185105Z` |
| Arrival cutoff | `0x1.db6a1e53afd95p+29` | `2031-08-06T01:00:53.277702Z` |

Archived ideal total Δv is 4,644.094975515896 m/s and ideal final mass
698.219697396218 kg. Neither estimates finite-burn performance. Preserve
the M3 vehicle (2,000/500 kg, 1,000 N, 450 s Isp, 20 m², Cr 1.3),
the 100 km circular lunar orbit and the 300 × 10,000 km Mars orbit,
including both planes and the lunar starting phase. Only the prograde
Mars true anomaly is free, at the same arrival cutoff epoch. Reuse the
goal definition in [ADR0384](0384-design-one-free-arrival-phase-campaign.md)
with a new case identity `e33-d0004-t0001-fixed-seed-v1`; do not reuse
the old case, endpoints or controls.

## Prepare one seed, then compare two profiles

1. After separate execution authorization, authenticate runtime and
   sources, the ordered SPICE kernels, harmonics/rotation and other
   force resources, and required coverage over the whole interval
   before dispatch. Obtain geometric Moon and Mars six-states from SPICE
   (no aberration correction, SSB/J2000 in SI) at the two exact epochs.
   The reviewed M2 grid has v∞, not those six-states; old R1/R2 control
   endpoints cannot substitute. Freeze the raw states and source
   digests. Independently reconstruct the initial and zero-phase target
   six-states and chart with the M3 orbit shape radii and harmonic GMs;
   check boundary agreement within 1 mm and 1 µm/s. Any missing coverage,
   drift or invalid seed stops before the trial.
2. Use the existing [M3 seed builder](../../src/space_nav/trajectory.py)
   with positive departure and negative arrival v∞ in the lunar and
   Mars zero-phase local TNW charts, and sequential rocket-equation
   durations from the archived individual Δv values. Freeze six
   canonical controls (azimuth, elevation, duration per burn), exact
   epochs for departure ignition/cutoff and arrival ignition/cutoff,
   initial SSB state, mass, force model and resources. Check finite
   controls, positive durations and coast, mass and actuator guards
   before dispatch. Carry the actual propagated state and mass through
   the three arcs; no reset at either join or the target.
3. Run T2 first and run T3 only if T2 completes all three arcs with
   valid history and guards and produces one valid phase. Choose that
   phase once with the existing [bounded algebraic initializer](../../src/space_nav/research_orbit_goal.py)
   from the unreset T2 endpoint (4,096 grid phases, up to 32 brackets and
   8,192 objective attempts). Freeze the phase and target six-state for
   scoring both profiles; do not reseed from it. A terminal miss alone
   does not skip T3. One T2 and one T3 at most, six arc attempts at most,
   with no retries, optimizer or E31.3 repeat. These are counts for this
   experiment, not a reinstated time or resource quota.
4. Use the [registered T2/T3 profiles](../../src/space_nav/research_precision_profiles.py)
   with unchanged RKDP87 tolerances and step settings. Only the registered
   step settings differ. Keep the existing M3 force model
   `ssb-j2000-nbody-gggrx1200-200x200-jgmro120d-120x120-cannonball-srp-schwarzschild-direct-spice-v2`,
   with the [existing force and collision-resource contract](../../openspec/changes/refine-physical-trajectory/specs/physical-trajectory-refinement/spec.md),
   including the direct SPICE point-mass terms, Moon/Mars harmonics,
   cannonball radiation pressure with occultation, and solar relativity.
   Use the existing stationary per-arc offsets in the
   [fixed-origin runner](../../src/space_nav/research_propagation.py);
   native integration coordinates are local, with one add-back for
   canonical SSB history. Record T2 (`precision-fixed-origin-rkdp87-t2-v1`) burn
   initial/max steps 0.0625/1.875 s, coast 18.75/5,400 s; T3
   (`precision-fixed-origin-rkdp87-t3-v1`) burn 0.03125/0.9375 s,
   coast 9.375/2,700 s. Both use rtol 1e-14 and absolute tolerances
   1e-6 m, 1e-9 m/s and 1e-12 kg.

| Gate | Existing limits to apply |
| --- | --- |
| Each profile | Retain impact/dry-mass guards; completion and joins within 1 µs, adjacent arc state joins within 1 mm, 1 µm/s and 1e-9 kg. Burn mass-law error ≤ max(1e-8 kg, 1e-11 × consumed mass); coast mass drift ≤ 1e-8 kg. |
| T2 versus T3 | At all four corresponding boundaries require the exact matching native epoch key, then ≤ 10 m, ≤ 1e-4 m/s and ≤ 1e-6 kg. Rounded UTC, interpolation or the 1 µs completion gate cannot establish coepoch equality. |
| Common target | At the fixed arrival epoch each unreset endpoint must be within 1,000 m and 0.01 m/s of the same frozen phase and six-state. |

## Arm capture at the actual native boundary

[ADR0431](0431-bind-e33-getters-at-native-ignition.md) amends the timing of the runtime getter check below.
The model, witness and retained-trial constraints remain intact.

The existing [ADR0425 capture](0425-design-tnw-first-refusal-capture.md)
accepts artificial SSB/no-add-back inputs. Its full live suite was
disarmed. The native engine installer does not pass the recorder and
sets up the callback before the fixed origin is installed. Qualify a
private, versioned binding and sidecar schema on the actual native entry
before the retained trial. Do not relabel artificial receipts. Create
the per-arc handle before engine install; arm only after verifying the
actual stationary origin/settings and before native dispatch. Establish
that the actual spacecraft and named Moon/Mars callback getters see
SSB/J2000 in SI while the integrator is local; prove that no second offset
is applied to those getters. Reference history add-back is a separate
path. If this contract cannot be demonstrated, refuse the armed path.

Both powered windows in T2 and their counterparts in T3 share one
campaign-wide, consumed first-attempt slot. Coast is disarmed. Trace only
the existing TNW basis builder after both finite raw getter six-states
and a finite rounded relative six-state exist. Keep getter counts,
operation order, guard thresholds including `1e-12`, decisions and
original errors identical. At the first eligible refusal, before unwind,
publish at most one exclusive, atomic, no-replace sidecar (≤ 16 KiB).
Record exact input/command digests, profile, arc, central body, actual
origin/frames, evaluation/callback ordinal, callback epoch label, raw
operand words and reached trace prefix. Record a native time key only if
actually available; repeated float labels do not identify accepted
native steps. Consume the slot even if publication fails. Retain the
first original error, its cause/child exit/signal/stderr and partial
trajectory evidence independently of sidecar publication. A preflight,
getter, nonfinite-relative, engine mapping, or other native refusal
outside the builder is not an eligible basis witness. No speculative
operand recovery, alternate W construction or fallback.

Qualify on artificial end-to-end entry cases first (including tampered
identity, wrong origin, repeated labels, paired armed/disarmed parity,
publication failure and no-repeat semantics), then separately qualify
the exact binding on a controlled native fixture, without running this
candidate. Prove real origin/getter semantics and armed/disarmed
direction/refusal parity through that same binding with a nonzero offset
and distinguishable local and global states. Verify cold replay of
a deliberately refused fixture and absence of a witness on a completed
fixture. The independent audit must recalculate reached arithmetic and
first refusal from raw words using the [ADR0423 diagnostic contract](0423-design-tnw-failure-attribution.md),
without importing the production capture or guidance builder. Reject any
mismatch in receipt linkage or provenance.

## Evidence and limits of the result

Retain manifests, frozen seed/resources, per-arc dispositions and raw
boundary states/epochs, mass and guard evidence, common-phase trace,
first error and sidecar or explicit capture status. The independent
offline auditor shall rederive identity, phase selection, time/state/mass
and target gates, ordering and refusal evidence from retained data,
without SPICE or propagation. Report completion, T2/T3 agreement,
closure and capture separately. Distinguish witnessed basis refusal,
armed completed with no refusal observed, not reached and
incomplete/unresolved/mismatched capture; claimed success with a refusal
witness is inconsistent. A T2 failure does not authorize T3. An audited
refusal is an audited trial outcome, not a successful trajectory or an
explanation of the unrelated E31.3 refusal.

Shared-model agreement and closure would establish a candidate for
further verification. They do not establish numerical convergence
under the production M3 rule, independent force-model accuracy,
continuous clearance, mission safety or M3/task 3.9 completion.
No SPICE, integration, implementation or trial is performed by this
decision.
