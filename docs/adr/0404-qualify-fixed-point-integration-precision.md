# 0404 — Qualify fixed-point integration precision

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted within unchanged-problem numerical authority
Implementation / verification: native API qualified; first ladder invocation partial/failed in ADR0405; remaining observations pending
Scope / milestone: M3; exact continuous returned commands and delivered phase
Measured result revision: `fcee0a243df74075604b917d0f0bda670dde7196`, clean frozen dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes: no historical result or scientific gate; follows [ADR0403](0403-retain-continuous-stop-and-check-current-precision.md)

## Verified result and constraints

[Outcome](experiments/0404-profile-comparison-outcome.json) and
[exact evidence](experiments/0404-profile-comparison-evidence.zip) retain the
only existing-tighter invocation and its exact repeat:2 controls/6 arcs,
30.523770958s, actual exit0. All 69 runtime/seven SciPy/original 44 physical/
15 resource/four Conda identities and 2,266 checkout members stayed frozen.
Independent saved-only review passes 357 checks, with no scientific replay.

The scientific comparison fails, while the tighter output repeats bitwise:

| Boundary | Position difference m | Velocity difference m/s | Original gate |
| --- | ---: | ---: | --- |
| Departure ignition |0|0|PASS|
| Departure cutoff |0.007434805|0.000002899227|PASS|
| Coast end |294.952100930|0.013640152321|FAIL both|
| Arrival cutoff |315.317236198|0.007320816586|FAIL both|

All mass differences pass 1e-6 kg. Tighter target miss7353543.992673m/
20.461626405m/s still fails 1000 m / 0.01 m/s closure. Its exact repeat establishes
repeatability, not truth. The first sampled failing boundary is coast end;
nonzero departure differences prevent isolating coast error. Neither an
optimizer nor a finite-difference Jacobian was active, so they cannot cause
this same-command forward-map disagreement. No physical infeasibility follows.

## Options, decision and implementation boundary

Do not refit against the inconsistent old nominal map, relax gates or merely
repeat this consumed comparison. Select one coherent integration-precision
campaign at the identical commands/phase. Keep physical initial/target data,
candidate/dates/vehicle/mass/forces/resources/coordinates and all gates fixed.
There is no research wall-time/evaluation/archive quota or paid external compute.

Add an immutable validated explicit numerical-profile record and a single
optional profile seam to the shared `_compose_research_run`. The omitted-option
path retains the original boolean nominal/tighter builders/settings/labels.
Explicit profiles use `trajectory._build_integrator_from_profile` with the exact
saved settings; reject invalid or ambiguous boolean/custom input before science.
Do not duplicate the three-arc dynamics, monkeypatch globals or clone functions.
Fresh environments, exact epochs, guards, state/mass handoffs and budget-origin
counters stay unchanged. `ResearchRun` must accept explicit enumerated profile
IDs rather than mislabel a new numerical recipe as historical tighter; legacy
`ResearchReport` pairing remains strict.

This changes two original numerical orchestration/type files (`research.py` and
`research_propagation.py`), not the forces. The new separately versioned factory
must honestly authenticate42 unchanged original sources plus the two qualified
numerical extensions/diffs, all new runtime identities,15 original resources and
four Conda records. Preserve the literal historical44-source map/capsules; never
rewrite old pins. Legacy source admission remains literal and rejects a changed
checkout. Factor/reuse the common native preparation/evaluator path, retaining
the existing public API semantics. The new mode has its own explicit profile
identity/settings/epoch/environment evidence and independent saved-only checker.

## Fixed convergence ladder

All profiles use RKDP87, seven elementwise tolerances, no accepted NaN/infinity,
throw below minimum step, exact terminal epochs and full-step termination checks.
Burn minimum1e-8s/coast minimum1e-5s remain fixed. Absolute tolerances below mean
three position / three velocity / one mass components, in SI.

| ID | rtol | atol m / m/s / kg | burn initial/max s | coast initial/max s |
| --- | ---: | --- | --- | --- |
| P0 explicit baseline, precision-rkdp87-r0-v1 |1e-13|1e-5 /1e-8 /1e-11|0.25 /7.5|75 /21600|
| P1 precision-rkdp87-r1-v1 |3e-14|3e-6 /3e-9 /3e-12|0.125 /3.75|37.5 /10800|
| P2 precision-rkdp87-r2-v1 |1e-14|1e-6 /1e-9 /1e-12|0.0625 /1.875|18.75 /5400|
| P3 conditional precision-rkdp87-r3-v1 |1e-15|1e-7 /1e-10 /1e-13|0.03125 /0.9375|9.375 /2700|

One fresh explicit P0 observation must reproduce the archived existing-tighter
boundaries/masses/settings exactly; it checks extension parity, not a new fit.
Then collect P1 and its exact fresh-environment repeat, followed by P2 and its
repeat. These observations define the question rather than allocate a work quota.
Record every attempt and preserve native/partial/interrupt/integrity failures;
no failed observation is automatically retried.

For each boundary B, define d_k(B) as the position norm, velocity norm and
absolute mass difference between P_k and P_(k+1). Accept d_1 (P1 versus P2), or
conditional d_2 (P2 versus P3), against the original 10 m / 0.0001 m/s / 1e-6 kg
gates at all four boundaries, with exact per-profile state/mass/epoch repeats.
For contraction compare d_1 with d_0, or d_2 with d_1: a previously above-gate
group must strictly decrease; a previously within-gate group must stay within
its gate. New profiles need not agree with the old nominal or P0 within gate.
Zero initial differences are identities. Stronger requested tolerances alone
are not convergence evidence. Stop at the first qualifying pair and independent
review.

P3 is conditional: qualify the pinned native constructor/settings, analytic
native oracles and roundoff/epoch-progress behavior before any retained use.
Those oracles must include retained-scale SSB states and approximately 1e9 s TDB
epochs, verify requested native settings without silent tolerance clamping, and
fail P3 qualification if the relevant pinned behavior cannot be established.
Dispatch it and its repeat only if P0→P1→P2 contracts but P1/P2 still miss a gate,
with no observed numerical-floor/native pathology. Otherwise retain unresolved
precision rather than blindly tighten. No below-qualified-floor tolerance,
silent clamp, coefficient/frame/force change or unchanged failure replay.
Exhausting this scientifically qualified ladder or noncontracting above-gate
differences is a diagnostic stop, not a resource quota.

## Qualification and execution

Cheap authenticated saved-input/source-transition/domain checks precede costly
qualification without SPICE/propagation/optimizer. Test immutable/profile/result
identity, reported-versus-actual builder settings, legacy path parity, untyped
and source/clock/partial/failure refusals and actual cold orchestration with
independent artificial data. Use existing constant-force/constant-thrust/mass
analytic oracles with the actual pinned native builders and native time checks.
Then freeze checkout/Git for focused/full required portable/live/Ruff/strict
qualification, retain failures, commit/push qualified code before fresh actual
admission. Collect once through the maintained precision entry, independently
audit saved boundaries/settings/sources/epochs/mass/events/counters/contraction,
publish complete/partial outcome and continue justified same-problem work.

## Verified implementation qualification

[Qualification receipt](experiments/0404-precision-qualification.json) and
[exact evidence](experiments/0404-precision-qualification-evidence.zip) retain
E29.28: 10349 portable / 42 existing skips / 434 live, frozen full exit0/first_error null,
Ruff/strict/cold/native-oracle/retained-static checks PASS. Measurement used a
frozen working tree based on `29f0bdfda53474007adb3e85be24b5766f00d00b` with implementation
changes not yet committed; the exact72 runtime hashes bind the qualified code.
The qualified stage is committed/pushed before fresh retained admission.

The literal old69/original44 source maps are preserved:42 original sources are
unchanged, `research.py`/`research_propagation.py` are the two numerical extensions,
and `research_sensitivity_native.py` is the separate factory extension among
old69. Three explicit new modules produce72 runtime identities. Seven SciPy,
15 physical resources and four Conda records remain unchanged. The final
2261-check static report imports no science and performs no SPICE,
propagation or optimizer calls; source pins bind it to the full qualified snapshot.

All 21 corrected synthetic native checks pass. P0/P1/P2 are qualified;
P3 is registered but unqualified. Its actual retained-scale synthetic native
minimum-step refusals and unavailable tolerance-matrix/no-clamp readback are
preserved, as are earlier failed oracle attempts. Constructor argument capture
and artificial conditional-P3 orchestration do not establish native P3 eligibility.
No profile setting, physical value, historical capsule or scientific gate changed
to make qualification pass.

No actual retained precision ladder ran during qualification. E29.29 remains open:
after qualified commit/push and fresh exact receipt/source admission, collect
P0 parity/P1repeat/P2repeat once and independently audit its complete/partial
result. P3 must not run while unqualified. Qualification is not a fixed-point
convergence result, target closure, physical accuracy, feasibility or safety.

## Consequences, sources and limitations

Numerical consistency at one command is the intended result. It does not certify
true physical accuracy, local smoothness/derivatives, closure, feasibility or
safety, and does not erase the old failed comparison. A reliable forward map
is a prerequisite for later feasible-direction/curvature fitting. Scientific
and safety flags remain false; M3/task3.9 remain open.

[Tudat integration guidance](https://docs.tudat.space/en/stable/user-guide/state-propagation/propagation-setup/integration-setup.html)
describes local error control and typical relative tolerances down to1e-14;
an [older comparison](https://cpp.api.tudat.space/tutorials/applicationWalkthroughs/propagatorTypesComparison.html)
uses1e-15 as a problem-dependent reference, not a guarantee. Online1.1 guidance
does not qualify pinned1.0 behavior. Binary64 epsilon~2.22e-16 makes1e-15 only
about 4.5 eps; global trajectory error, rounding and epoch progress need measurement.
The profile bundle changes tolerances and step settings together and does not
identify one uniquely responsible setting. No accuracy or feasibility claim
comes from a source hash, exact repeat, optimizer success or smaller tolerance.

The earlier result/design record used evidence-only checks without repeating
unchanged runtime tests. The later E29.28 implementation qualification above
supersedes that readiness status; the failed scientific comparison is unchanged.
