# 0383 — Allow arrival on the specified Mars orbit

Date: 2026-12-13 (Europe/Samara)
Decision status: accepted boundary choice; selected by the user on 2026-12-13
Implementation: documentation only; no new method or boundary implemented
Verification: source/fact/link/diff/strict checks; no scientific calculations
Scope / milestone: M3; separate research boundary, original F0 unchanged
Base revision: `5fdcb6c25bb87330970db765619a98ce29335a71`, clean dev
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e29-accepted-arrival-orbit-membership), [research requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-preserve-the-selected-arrival-boundary-and-original-fixed-point-problem), [physical requirement](../../openspec/changes/refine-physical-trajectory/specs/physical-trajectory-refinement/spec.md#requirement-keep-the-selected-research-orbit-goal-explicit), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting)
Supersedes / Superseded by: none; ADR0135/0247 and all consumed episodes remain intact

## Context and constraints

The user asked to continue after [ADR0382](0382-record-the-saved-affine-box-exclusion.md).
Its exact supporting bound excludes closure only in one recorded rounded affine
model over the original inset six-control box, not in the nonlinear mission.
[ADR0380](0380-record-confirmed-native-continuation.md) remains the last physical
result: 78046376.661 m / 4302.204227 m/s miss and 500.432611 kg final mass.
The original target tolerances remain 1000 m / 0.01 m/s. Neither result proves
physical infeasibility or identifies fuel alone as the cause.

[ADR0135](0135-fixed-orbit-boundary-contract.md) and
[ADR0247](0247-formulate-coupled-moon-mars-problem.md) explicitly freeze the
Mars true anomaly to zero at cutoff. This is an intentional reference-scenario
choice, not an implementation bug or a universal navigation requirement.
M2's body-centre Lambert seed did not enforce these parking-orbit phases/planes.
The [F0 ledger](../../openspec/changes/refine-physical-trajectory/design.history-through-e21.md#coupled-moon-to-mars-formulation-2026-11-25)
already identifies free arrival phase as a different problem requiring a choice.

The user explicitly selected **a chosen point on the same specified Martian
orbit** on 2026-12-13, after reviewing the boundary proposal. Record this as a
scientific goal change, not a bug fix. Implementation and a new trial remain
unselected; the old fixed-point F0 stays available for comparison.

## Options considered

| Option | Benefit | Limitation and disposition |
| --- | --- | --- |
| Continue the same local TRF solve | Reuses the qualified six-control path. | The work-limit return and affine exclusion do not justify another blind restart; not selected. |
| Terminal-state homotopy from row126 | Starts at a known physical endpoint and changes only auxiliary numerical targets. | A possible branch diagnostic, but the saved unbounded affine direction has z[2]=3920.1577211472427 while the bounded solution has z[2]=2.0806703260996695 at the upper total-burn-fraction bound. These are stored solver diagnostics, not a nonlinear bound. Significant continuation progress is uncertain; defer further implementation. |
| Three-arc multiple shooting | May improve conditioning without changing physical controls. | Exact continuity removes the auxiliary states back to the same physical map; the existing bridge/benchmark is artificial-only. No evidence yet that new native plumbing addresses the observed obstruction; defer. |
| Global or multiple-start search in F0 | Can explore another basin while preserving the original target. | Needs a justified seed policy, physical-invalidity semantics and shared compute budget. It is not automatically authorized or known to succeed. Retain as the alternative if the exact point is required. |
| Free only the arrival true anomaly | Replaces one fixed-point requirement with membership of the same orbit and reuses the same physical command family. | Changes the mission boundary; selected by the user; preserve the old fixed-point problem separately. It does not guarantee a feasible transfer. |

The earlier Mars-phase studies are relevant negative evidence:
[ADR0246](0246-record-bounded-retained-inconclusive.md) found no admitted command
in its evaluated analytical family (reported positive minimizer 6157.712787309595
m/s against 6117.706618414368 m/s). That family fixes its lunar impulse/excess
vectors; it is not the coupled finite-burn problem below. Do not repeat its
phase scan, claim that free phase is a new idea, or infer feasibility from it.

## Accepted boundary and fixed/free ledger

Accepted research boundary identity: `f0-free-mars-phase-v1`. The old fixed-point
F0 stays available under its original identity, inputs, failures and unresolved
gates. The selected goal is specified in the linked research and physical delta
requirements. This accepts the boundary, not an implemented solver or native run.

| Quantity | Original F0 | Accepted variant |
| --- | --- | --- |
| Start/cutoff epochs and candidate reference | Original exact stored TDB words, d0001-t0035 | Unchanged; no retiming or new M2 search. |
| Lunar initial state, phase and plane | Original fixed 100 km circular-orbit state | Unchanged; no departure-phase variable. |
| Mars orbit | Original 300 km periapsis / 10000 km apoapsis, stored eccentricity, inclination 25 degrees, RAAN and argument of periapsis zero | Same shape, plane, apsides, prograde motion, harmonic GM and shape radius. |
| Mars target phase | True anomaly zero at cutoff | One new variable phi on the circle, canonical output 0<=phi<2*pi radians. |
| Controls | Four TNW angles and two coupled total-burn/split fractions | The same six chart variables and bounds; seven unknowns including phi. |
| Vehicle, forces, kernels and numerical profiles | Original pinned inputs | Unchanged; mass remains physically propagated with strict above-dry guards. |
| Target gates | Euclidean 1000 m / 0.01 m/s against one six-state | The same two gates against the six-state at one shared delivered phi. |
| Event epochs/masses | Derived from commands and physical mass flow | Still derived, never independently fitted. |

Seven unknowns and six terminal components do not establish rank, reachability,
robustness or a successful search. No extra burn, throttle schedule, plane change,
propellant increase, force substitution or relaxed accuracy is added by this boundary choice.

## Mathematical boundary and verification contract

Let F(x) be the unchanged unreset three-arc physical terminal six-state.
Let M(tf) be the authenticated original Mars SSB six-state at the unchanged
cutoff epoch. Let Q be the fixed perifocal-to-J2000 rotation. Use the same
stored semimajor axis construction, normalized eccentricity e and harmonic GM
mu as the existing orbital conversion; do not reconstruct e from rounded displays.
For p=a*(1-e*e), the selected target family is

```text
r_rel(phi) = Q * [p*cos(phi)/(1+e*cos(phi)),
                  p*sin(phi)/(1+e*cos(phi)), 0]
v_rel(phi) = Q * sqrt(mu/p) * [-sin(phi), e+cos(phi), 0]
T(phi) = M(tf) + [r_rel(phi), v_rel(phi)]
R(x, phi) = F(x) - T(phi)
```

This describes one osculating Mars-relative orbit at cutoff. It does not promise
long-term orbit stability in the full force model. Phi is a boundary-design
variable, not elapsed time, an extra maneuver, or permission to translate old
planetary states to another epoch. Retain SI/SSB/J2000/TDB labels.

Before any future native use, an independently implemented analytic conversion
must check the target family on artificial orbital cases, phase zero recovery
of the original boundary, periodic/seam and prograde cases, energy/angular-momentum/
eccentricity-vector invariants, and a mismatch using different position/velocity
phases. Use existing 0.001 m / 1e-6 m/s orbital-conversion parity gates. Exact old
phase-zero boundary words remain the authoritative F0 data, never overwritten by
newly rounded reconstructions. The old point comparison stays in every report.

A future candidate must deliver one canonical phi with both command/state words
and provenance. Use this same phi for position, velocity, nominal repeat and
tighter-profile replay; no independent closest-point/closest-velocity choice and
no per-profile reoptimization. Both norms must pass separately. Propagate the
actual command unreset from the original lunar state, preserve all four physical
boundaries and mass/event/resource checks, and retain the existing numerical
agreement gates 10 m / 0.0001 m/s / 1e-6 kg. Existing local-progress/replay rules
are not bypassed by a phase fit; their application must be specified prospectively
with the chosen method. A new-orbit pass is never an old-F0 pass or an automatic
M3/task3.9 completion.

## Scope, next campaign and stopping

This stage is a bounded documentation/decision unit: zero optimizer calls,
retained-data numerical derivations, new kernel/SPICE queries, force evaluations
or integrations. The numbers above are transcribed from immutable results.
No code, dependencies, legacy model or prior evidence changes. No tests or
scientific experiments are launched. Automation remains PAUSED.

Next specify ONE coherent implementation,
artificial qualification and prospective trial campaign using existing entries,
evaluator/chart/resource/watchdog/auditor facilities. First qualify the boundary
adapter, residuals and derivative columns on an independently known-feasible
artificial case. No new framework or unqualified native multiple-shooting adapter.
Name the seed, derivative/globalization method, shared work/time/output budgets,
selection rule and independent terminal audit before implementation/execution;
this boundary decision is not an executable optimizer recipe. Do not reset prior1500 s /
285-evaluation /855-arc research limits or turn them into automatic per-stage caps.
Any prospective change must be justified before use. No retained run follows
merely from accepting this document or the existence of unused compute capacity.

The user chose orbit membership, so do not ask for this boundary choice again.
Proceed with ordinary reversible design/preparation under that choice, but no
retained run follows without a specified and qualified campaign. A request using
original F0 must still use its exact point. A branch failure, work limit,
nonclosing optimum or failed audit remains inconclusive about global physical
feasibility. No schedule restart, later milestone, ML, UI expansion, new hardware
or different dates is implied.

## Consequences, sources and verification

This exposes the mission-design choice before spending another native campaign.
It preserves reproducibility and comparable old-target misses, while selecting
the user's orbit-arrival goal. It cannot establish that this variant will solve
the transfer. Revisit on independently qualified method evidence or an explicit
revision of another physical constraint.

[NASA orbital-elements explanation](https://science.nasa.gov/learn/basics-of-space-flight/chapter5-1/#orbital-parameters-and-elements)
defines true anomaly as location on an orbit. [JPL methodology section2.6.5](https://descanso.jpl.nasa.gov/monograph/series12/LunarTraj--03Chapter2Methodology.pdf)
describes basin and patch-point dependence of correction. The
[NASA multiple-shooting paper, pp.3–5](https://ntrs.nasa.gov/api/citations/20160001644/downloads/20160001644.pdf)
provides a continuity/transcription precedent, not a validation of Ariadna's
finite-burn model. The boundary formula is the ordinary Keplerian conversion
already used in the project; the selected orbit-membership semantics are our
explicit design choice, not a claim that those sources endorse this mission.

Two independent read-only reviews checked method reuse and the formulation.
[Documentation verification](experiments/0383-final-document-verification.json)
records factual/link/diff/strict checks, unchanged runtime, original physical
sources, immutable evidence/history and still-open gates. Runtime tests were
not rerun: the qualified aa8c753 implementation and its retained qualification
remain unchanged. No new target state, command, feasibility or safety is claimed.
