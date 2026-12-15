# 0394 — Fit with measured anisotropic secants

Date: 2026-12-15 (Europe/Samara)
Decision status: superseded for the next actual fit by ADR0396; qualified historical method retained
Implementation / verification: artificial and mandatory full qualification PASS; actual span fit not yet executed
Scope / milestone: M3; numerical targeting policy, unchanged physical mission
Base revision: `98e02d1f3ca8ddc1cdd6f3c5d57fc287971f7c1d`, clean dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; new numerical variant of [ADR0386](0386-qualify-lsmr-for-free-arrival-phase-targeting.md)/[ADR0390](0390-continue-from-an-audited-orbit-return.md); old methods and [ADR0392](0392-measure-jacobian-locality-at-stagnated-return.md) remain frozen

## Context and constraints

[ADR0393](0393-retain-fixed-state-locality-and-profile-disagreement.md) measured
all172 fixed-state/profile/span evaluations. Large full-span asymmetry decreases
initially, while very small spans amplify profile differences on several axes.
The last genuine targeting return still misses16.34Mm/40.29m/s; xtol stopped it
before the outer-request ceiling. Its axis2 is close to the numerical inset,
not the original physical chart boundary. More runtime alone does not remove
this numerical termination; neither reachability nor a remedy is established.

The original44 physical source files,15 resources/four Conda records, normalized
scenario/candidate d0001-t0035, lunar initial state, epochs, forces/kernels,
spacecraft/masses, original physical LOWER/UPPER, canonical inputs/model h/u16,
residual scales and selected Mars orbit/phase convention remain unchanged.
SI/TDB/J2000/SSB and1000m/0.01m/s, dry mass strictly>500kg, all event/resource
checks and10m/0.0001m/s/1e-6kg profile agreement remain binding.

All86 old nominal/tighter pairs fail numerical agreement, including the center
211.676922m/0.008577999m/s apart. These differences are not error bounds. A new
fit is useful exploratory research at a much larger current miss, not proof
that integrator accuracy has been repaired. Preserve this warning and original
profiles in every new result. Numerical termination tolerances are distinct
from integration tolerances and scientific acceptance.

## Options considered and decision

Reject unchanged restarts/only higher max_nfev after xtol, uniform smallest spans,
and changing the physical bounds/vehicle. Exact TRF remains rejected for this
pinned6x7 route because ADR0385/0386 preserves its concrete m<n failure; no padded
residual, SciPy patch or changed dependency is introduced. Defer a new integration
profile interface until a useful candidate needs confirmation; do not make
another diagnostic ladder a prerequisite for the next physical fit.

Add one explicit method `native-trf-lsmr-locality-span-v1` to the maintained
orbit producer, separate checker and cold admission/supervision. Reuse the current
hash-bound restart from genuine ADR0391 returned111/repeat125; never start from
a selected diagnostic probe. Authenticate ADR0393's closed evidence and exact
source row/profile/phase joins as empirical method provenance before native dispatch.
Preserve genuine source/seed replay and the current deterministic phase initializer;
no saved Jacobian, trust state or optimizer selection is restored.

For axes0..5 set effective-span factors `[1/64,1/16,1/256,1,1,1/256]` against the
original h, including original u16 on axis1. These are empirical choices from
ADR0393, not optimal/error-certified steps. Axis0 h/64 and axis1 h/16 balance
observed curvature/profile sensitivity; axes2/5 h/256 reduce curvature without
using the noisier smallest level; axes3/4 retain their stable original spans.
Retain original h words separately from effective h, policy/factor hex words,
coordinate units and empirical evidence identity. Reject missing/changed policy
or evidence; legacy requests keep their old method, spans, schemas and settings.

Derive **new numerical inset** directly from unchanged original physical bounds:
`nextafter(float_exact(L+h_eff),+inf)` and
`nextafter(float_exact(U-h_eff),-inf)`. Do not shrink the already-inset box or
claim solver bounds unchanged. The solver's numerical domain expands on axes
with smaller padding; the physical domain does not expand. Check all64 corners
and every center/probe/returned command through unchanged physical/mass guards.
Freeze all12 signed probes before a batch; construct center±effective h by exact
rational arithmetic followed by one binary64 rounding. Reject collapse/domain
violations; record actual offsets. Recompute fresh physical columns from retained
final-state operands divided by actual offsets and existing residual scales;
use one final binary64 rounding of `(Fplus-Fminus)/(actual_span*scale)`
without first rounding an unscaled derivative, and use the unchanged analytic
target-phase column. The independent checker must reconstruct these with
separate exact/high-precision arithmetic.

Keep the qualified TRF+LSMR solver/inner7 iterations, loss, x_scale, regularization,
residual scales, gtol1e-8 and18 outer requests. Set only ftol/xtol to1e-12 so a
small numerical step/cost change is not immediately mistaken for completion at
the older1e-8 thresholds. This cannot fix an inaccurate integrator or guarantee
convergence. Existing18-request/239-evaluation/717-arc blocks and1320s native/
60s saved audit/1500s parent envelopes are operational checkpoint boundaries,
not a global research cap. Preserve checkpoints/first failures; a normal limit
may support a justified continuation, while new stagnation needs review rather
than an unchanged loop. Do not silently enlarge byte/time/work envelopes.

## Maintained wire contract

The new request keeps `ariadna-e29-request-v1`, requires `restart` and a separate
`locality_evidence` path/hash identity, and keeps legacy requests unchanged.
Use `ariadna-e29-span-input-v1`, `ariadna-e29-span-result-v1` and
`ariadna-e29-span-audit-v1` for the new mode. Input/result `numerical_policy` is a
fixed `ariadna-e29-anisotropic-policy-v1` record containing factor hex words and
ftol/xtol hex words. Result retains `original_h_hex` as the untouched input h words, `base_h_hex` as the
processed absolute h with axis1 replaced by absolute u16, and effective `h_hex`. The existing collector/checker dispatch by explicit method; avoid another
parallel engine. Preserve legacy schemas/fields and their exact arithmetic.

`provenance.locality_basis` binds empirical capsule/result/bundle hashes, source
restart capsule/row125/hash and delivered phase, with complete=true and the known
profile agreement=false. Exact basis keys are `capsule_sha256`,
`result_sha256`, `bundle_sha256`, `source_capsule_sha256`, `source_row_id`,
`source_row_sha256`, `phase_hex`, `complete` and `profile_agreement_passed`.
The fixed policy keys are `schema`, `factors_hex`, `ftol_hex`, `xtol_hex`.
Independently validate the bounded closed archive,
canonical bundle and saved audit/source/process joins before native dispatch.
Retained evidence uses fixed published pins; artificial qualification uses its
explicitly separate data identity. Reconstruct the genuine source through the
existing restart admission, never by copying a locality probe. Keep empirical
phase identity distinct from the newly verified deterministic initializer phase.

## Complete path and scientific decisions

After artificial qualification and verified commit/push, perform one identified
fit from the authenticated source. Retain the genuine returned nonprobe command,
exact repeat, prediction-center replay, seed replay, all rows and final resources;
independently audit the complete/partial evidence. Keep both strict progress
tracks and original F0 separate from free-phase closure and SciPy stop status.

If nominal closure passes, run the **same commands/phase** in existing tighter
numerics and require both1000m/0.01m/s closures plus all four-boundary agreement
gates. A failed agreement remains failed. The next necessary unit at that same
candidate is explicit integration-precision qualification, not an optimizer
retune or another command change. No99%/physical accuracy/safety claim follows
from a shared-model root or numerical convergence alone. M3/task3.9 remains open.
If genuine solver-limit progress is useful, continue under ADR0388 after auditing;
if it stagnates again, use the saved evidence to revise the numerical formulation.
No physical-input change is authorized by this decision.

## Qualification and evidence

Before actual use, test independent affine/nonlinear/unequal-offset endpoint
oracles, original/effective h separation, direct physical-box inset derivation,
all64 corners and invalid/collapsed/mass-floor/probe/return rejection. Include a
manufactured feasible6x7 problem requiring a point excluded by the old numerical
inset but admitted by the unchanged physical bounds/new padding. Independently prove
that the old inset cannot meet closure, using a phase-invariant endpoint
component and an analytic lower bound; require genuine
returned/repeated closure with pinned SciPy and both strict profiles. Cover known
profile disagreement honestly, tampered empirical/restart joins, original
phase/goal/input identity, exact zero arithmetic and full239/717 cold success/
partial/deadline routes plus legacy compatibility. Run targeted and frozen
mandatory portable/live/Ruff/strict, preserve failures and qualification evidence,
commit/push before the actual fit. No actual SPICE/optimizer campaign during
implementation qualification beyond the existing required live test lane.

This design records two independent read-only reviews of the measured data and
contract; a rejected direct exact-TRF suggestion was corrected against ADR0385.
Design-only checks: factual/source/evidence identity, links, diff and strict
OpenSpec. No new native work or calculations in this design stage; observed data
are in ADR0393. The implementation qualification below supersedes only the unverified implementation status; actual fitting remains unexecuted at this qualification stage.


## Implementation qualification

Measured base revision: `e37276c4945e544051af75ee2d7f589b45f6d509` with the eight changed
runtime/test files bound by [qualification](experiments/0394-qualification.json).
The maintained producer, independent checker, admission entry and supervisor now
implement this explicit method. Legacy successful arithmetic and scientific
gates, original44 physical sources/inputs/h/environment and moon_to_mars.py are
unchanged. A narrow shared checker repair admits one correctly accounted final
errored/unobserved tighter-confirmation row as **failed partial evidence**;
it cannot turn that row into a completed observation or scientific acceptance.

209 selected cases covered green; 9722 portable / 42 existing archive skips / 413 live / Ruff / strict PASS. The required full checkout stayed
frozen across 2196 files for 1872.362244s.
Selected coverage:30 producer,61 checker,28 cold/supervision and90 legacy cases;
the existing61 legacy checker cases were also repeated after the partial-tail fix.
These are unique covered cases, not a sum of every test execution.

The genuine pinned SciPy6x7 synthetic near-bound solve required8 objectives/8
Jacobians and passed nominal/repeat/tighter closure. An independent analytic
phase-invariant lower bound of96511.8408203125m excludes closure anywhere in the
old numerical inset for that artificial case. This qualifies the new numerical
strip; it does not prove a real Moon-to-Mars solution exists.

The first cold group produced27 passes/1 failure: an injected interruption after
physical row completion but before orbit readback exposed the checker's missing
partial-tail case. Preserve its original refusal and source bytes in the separate
[first-failure archive](experiments/0394-first-cold-qualification-evidence.zip).
After the narrow repair,24 new two-mode regressions and the failed cold case
passed; the required full run then exercised the final source, full239/717 cold
volume, actual isolated import path and deadline/partial cases. No retained
scientific episode was repeated or executed during implementation qualification.

Evidence: [qualification and exact source/test pins](experiments/0394-qualification.json),
[full log](experiments/0394-full.txt),
[focused corrected cold log](experiments/0394-focused.txt),
[complete qualification archive](experiments/0394-span-qualification-evidence.zip).
Primary archive SHA256 `bb2c323f0263c0aa80c366eb6243bc7e02c56290f2eee599e26a4669ef595735`;
27622836bytes/3391members.
First failure archive SHA256 `8926a8e18936f361c7443e2fd58628259e79cd2a7c36ccbfad1ea40312f4d32f`;
28073004bytes/4254members.
Archive CRC/inventories, source/input preservation, links/diff and strict OpenSpec
checks accompany publication. Actual fit follows only after this qualified stage
is committed/pushed and fresh input/resource/process admission succeeds.
ADR0393's old profile disagreement remains false/unresolved; M3/task3.9 stays open.


## Actual retained entry follow-up

[ADR0395](0395-retain-real-epoch-domain-preflight-refusal.md) preserves the first
retained attempt: static epoch-domain refusal before factory/native/SPICE/solver,
not a trajectory result. [ADR0396](0396-keep-burn-epochs-distinct-in-the-numerical-domain.md)
specifies an explicit epoch-aware numerical variant and first-error repair.
The qualified historical method and all evidence above remain unchanged.
