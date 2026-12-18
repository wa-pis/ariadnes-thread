# 0413 — Retain the fixed-origin cutoff state result

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — retain the measured cutoff response and archival residual
Implementation: E29.44 consumed; one A replay followed by one B switch
Scope / milestone: M3, E29.44; arrival ignition at the end of one unpowered coast per role
Base revision: `beb0486845d58bb8ae2818cacc180985bb653254`, clean and frozen
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [fixed-origin cutoff requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-isolate-the-departure-cutoff-state-at-one-fixed-origin)
Supersedes / Superseded by: none; records execution of [ADR0412](0412-design-fixed-origin-cutoff-state-coast.md)

## Context and constraints

The archived T2/T3 arrival-ignition disagreement was 20.617568826 m.
[ADR0411](0411-retain-common-entry-t2-t3-coast-result.md) measured just
0.127734865835 m from one common cutoff, leaving an archival remainder H
of 20.744876434483 m between fresh common-entry T3 and archived T3. E29.44
asks how much of H is reproduced by switching the saved entry in the same
T3 calculation.

Fresh offline producer and auditor admission verified the qualification and
107 protected paths before native startup. Both coasts used unchanged T3
RKDP87 settings (initial/max step 9.375/2700 s), forces, fixed O2, schedule
and tolerances. The switched B entry retained the exact rebased nonzero
position and all archived T3 velocity and mass words. Compared with A, the
saved entry differed by 0.612 mm, 0.460 µm/s and −1.146e-10 kg (signed
mass). Neither coast used thrust. The bitwise A replay was required before B began.

## Observations

Two evaluations, two completed coasts, five chained records, zero repeats
and no process error. Duration: 65.164615 s owner / 63.693349 s campaign.
The 108 pin entries (including the request) and 2321 checkout files were
unchanged; final resource verification passed. A reproduced C3's local
and canonical SI endpoint words, including mass, and four time words.
Fresh native start and terminal keys matched exactly; projected fresh and
historical endpoint labels matched. Historical raw native time was not
available. Both coasts kept constant mass and attained the 2700 s cap
(A: 9880 accepted steps; B: 9858).

| Difference at arrival ignition | Position norm (m) | Velocity norm (m/s) | Mass magnitude (kg) | Verdict |
| --- | ---: | ---: | ---: | --- |
| Replay drift K = A − C3 | 0 | 0 | 0 | Bitwise replay |
| Cutoff response P = B − A | 20.681552020308 | 0.000981917095233 | 1.145963324234e-10 | Fails position and velocity; mass passes |
| Archival residual J = S3 − B | 0.0645835398743 | 0.00000294035627923 | 0 | Passes all three gates |

P agrees exactly in local and canonical coordinates. P and J were eligible
for the unchanged inclusive gates of 10 m / 0.0001 m/s / 1e-6 kg. The audits
verified the signed vector identities H = K + P + J and
S3 − S2 = R + D + K + P + J component by component. Scalar norms are not
additive.

## Decision and rationale

Retain the complete outcome. At fixed origin and T3 settings, the archived
cutoff switch reproduced the historical T3 endpoint to 6.46 cm and
2.94 µm/s. The switch accounts for almost all of the archival remainder
in this comparison; changing origin or extrapolating the step-size ladder
is unnecessary to reproduce that endpoint within the local gates. Treat
P's failed gates as evidence of sensitivity to the saved cutoff, rather
than an audit failure.

Adopting T3 as truth or declaring a sole root cause would exceed the test.
The pair changes all seven entry words together; it does not separate
position, velocity and mass contributions, the dynamics from adaptive
integration effects, or the source of the original cutoff difference.

## Consequences and revisit conditions

This is local numerical evidence at arrival ignition. It does not
establish convergence, a physical error bound, acceptance on the target
orbit, or mission safety. Original 1000 m / 0.01 m/s closure gates and the
false model/acceptance/consistency flags remain unchanged. M3/task 3.9
remain open; automation remains PAUSED. No repeats, new profile, fitting or
follow-on run were authorized by this outcome.

## Evidence and verification

- [Outcome](experiments/0413-cutoff-state-coast-outcome.json) and
  [immutable evidence capsule](experiments/0413-cutoff-state-coast-evidence.zip)
  retain the launch claim, admission, receipts, journal, step traces, final
  pins and both saved-only audit reports.
- The maintained audit was reproduced cold with scientific imports blocked;
  all 17 run files were unchanged. A separate standard-library audit passed
  55285 checks from the archived and retained words, confirming replay
  ordering, native epoch receipts, telemetry and the exact signed
  differences and gates.
- Verified evidence hashes, local links, diff and strict OpenSpec. No
  runtime files changed; pytest was not repeated for this collection and
  documentation stage. The software qualification remains ADR0412.
