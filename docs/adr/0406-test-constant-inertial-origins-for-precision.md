# 0406 — Test constant inertial origins for precision

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted within unchanged-problem numerical authority
Implementation / verification: corrected archive readers qualified; completed observations in ADR0407, numerical speed gates still fail
Scope / milestone: M3; exact continuous returned commands and delivered phase
Measured inputs: initial P0 on `d77acc637575b443b10c2354e1c92467f0ea7f3f`; remaining P1/P2 on `c14833641e73e5ca1c30e398ec9510226121066b`
Implementation base: `3bbc97f417c68d1a8c8ea4ceaba97dcf0dc86ffa`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Follows: [ADR0405](0405-retain-partial-precision-and-complete-observations.md); no historical outcome or scientific gate is superseded

## Question and evidence

Does a constant inertial translation at each existing arc start give a convergent
forward response at the unchanged fixed command, while preserving the original
SSB equation, outputs and scientific gates?

[Remaining-observation outcome](experiments/0405-remaining-precision-outcome.json)
and [evidence](experiments/0405-remaining-precision-evidence.zip) retain four
completed P1/P2 observations with exact repeats, about303.84s fresh work, and
noncontracting coast/arrival differences. At coast d1 is178.480096m/0.008374748m/s
versus d0=75.990121m/0.003548832m/s; at arrival191.922975m/0.004949547m/s versus
81.520270m/0.001969709m/s. Both remain above the original gates. Departure
differences remain within gate. Tightening qualified tolerances did not establish
convergence; these observations do not uniquely identify roundoff or a causal arc.
The failed original consumer and imported P0 history remain unchanged in ADR0405.
P3 stays unqualified. Further fitting waits for a qualified forward response.

## Options and decision

Retain current SSB propagation as the comparison evidence, not a truth baseline.
Select one constant-origin Cowell experiment through the existing shared engine.
A moving Moon/Sun/Mars origin would require origin-acceleration equivalence work;
Encke requires a central GM/reference orbit. Neither is needed for this question.
No extra step-cap recipe, mesh/control branch or coast segmentation is selected.

Keep global bodies and physical force assembly SSB/J2000. At each of the existing
three arc starts derive R from that run's canonical incoming SSB position. Keep
R constant until that arc ends and integrate rho=r-R, with unchanged SSB velocity
and mass. Then rho''=F_SSB(t,rho+R,m); no origin acceleration or force is added.
Offsets follow one immutable rule, are recorded, and are not new free variables.

## Minimal shared-engine and API change

Extend existing composer/factory/profile/campaign/checker modules, without a new
wrapper chain or duplicate dynamics. The omitted origin option preserves the
legacy SSB path, labels/settings and strict report pairing. The new method is
`fixed-command-constant-inertial-origin-precision-v1`; reject unsupported modes
or mixed identities before native preparation.

Use a validated origin-mode keyword in `_compose_research_run` and the common
native API. Add an optional integration-origin name to
`trajectory._build_coupled_arc_settings`, defaultSSB. Keep
`_build_arc_force_models`, its selected forces and centralSSB argument unchanged.
For each arc create an auxiliary empty body with no gravity/radiation/collision/
occultation role. The pinned direct native ephemeris constructor is:

```python
bodies.create_empty_body(origin_name, process_body=True)
bodies.get(origin_name).ephemeris = environment.ConstantEphemeris(
    np.array([R[0], R[1], R[2], 0.0, 0.0, 0.0]),
    reference_frame_origin="SSB",
    reference_frame_orientation="J2000",
)
```

This is `tudatpy.dynamics.environment.ConstantEphemeris`. Its default orientation
is ECLIPJ2000, so both frames must be explicit. Supply `[r-R,v]` to Cowell with
the auxiliary integration origin. Native global environment updates add `[R,0]`
while the prebuilt acceleration map remains unchanged.

Processed state history is still in the propagation frame. Add R to position
only before every SSB history guard, boundary record, terminal handoff, target
residual and public output; preserve velocity/mass/epochs and native-Time terminal
checks. Verify the initial local row `[0,0,0,v,m]` and exact reconstructed SSB
handoff. Native termination/TNW callbacks already read global `body.state` and
must not receive a second offset. Record actual origin words in immutable run/
row metadata. Normalize tuple/list JSON containers losslessly at the observation
boundary and retain partial failures without altering the historical snapshot.

## Distinct translated recipes and unchanged acceptance

| Recipe ID | Inherited integrator | rtol | atol m / m/s / kg | burn initial/max s | coast initial/max s |
| --- | --- | ---: | --- | --- | --- |
| precision-fixed-origin-rkdp87-t0-v1 | P0 |1e-13|1e-5 /1e-8 /1e-11|0.25 /7.5|75 /21600|
| precision-fixed-origin-rkdp87-t1-v1 | P1 |3e-14|3e-6 /3e-9 /3e-12|0.125 /3.75|37.5 /10800|
| precision-fixed-origin-rkdp87-t2-v1 | P2 |1e-14|1e-6 /1e-9 /1e-12|0.0625 /1.875|18.75 /5400|

All use RKDP87 and the original burn1e-8s/coast1e-5s minimum steps, seven SI
component tolerances, throw-below-minimum, no accepted NaN/infinity, full-step
termination and exact final epochs. Integrator settings inherit P0/P1/P2 exactly;
complete T identities also specify the new coordinate prescription and never
alias an old complete SSB recipe. T0 is a new translated observation, not replay
of the consumed unchanged SSB-P0 invocation.

After qualification, collect T0/repeat, T1/repeat, T2/repeat in fresh environments:
six new evaluations/eighteen arcs if complete. Same-profile state/mass/epoch and
origin words must repeat exactly. Define d0(B)=T0 versus T1 and d1(B)=T1 versus
T2 in the same coordinate prescription. Require d1 at all four boundaries to
pass10m/0.0001m/s/1e-6kg; every above-gate d0 group must strictly decrease and
every within-gate group stay within gate. Do not mix an SSB-P0 difference into
this trend. Independently record T0/T1/T2 versus existing saved SSB P0/P1/P2 at
all four canonical SSB boundaries without new SSB observations. Cross-mode
agreement is diagnostic; the nonconvergent old map is not an accuracy reference.

## Source ancestry, qualification and execution

Preserve literal historical44-source pins. The new trajectory builder seam means
**40 unchanged originals plus three numerical extensions and one engineering fix**:
trajectory.py, research.py and research_propagation.py are the numerical changes;
_owner_endpoint_run.py is a separately pinned process-cleanup correction. Treat
research_sensitivity_native.py as the separate factory extension. The initial
41+3 design was amended after full qualification exposed the cleanup race;
do not relabel this40+3+1 transition as old42+2 or rewrite old receipts.
Retain72 runtime identities and extend existing versioned source admission; bind
prior qualified72 maps and explicit diffs. Original15 resources/four Conda records,
seven SciPy sources, physical inputs, candidate, forces, phase and gates stay fixed.

The first required full attempt was stopped after an unrelated historical
stream-cap test failed (5480passed/1failed/14skipped/462deselected; live not
started). An unmodified focused run reproduced it. An isolated live-child trace
succeeded, while a deterministic Darwin zombie-group probe returned EPERM before
reaping and ESRCH after reaping. Preserve all attempts. Apple XNU
[killpg1](https://raw.githubusercontent.com/apple-oss-distributions/xnu/xnu-12377.121.6/bsd/kern/kern_sig.c)
filters zombies from process-group delivery. Prospectively correct only Darwin
own-group EPERM: wait for/reap the leader under the existing1s cleanup wait,
then retry the same group SIGKILL. Ignore only ESRCH; a live-leader timeout or
continued permission denial remains a failure. Never skip descendants merely
because the leader exited. Qualify deterministic recovery/denial/timeout cases
and existing descendant-cleanup tests before a fresh frozen full attempt.

The translated profile alone requires an explicit exact-one
`engineering_source_sha256` map for this file, distinct from the numerical3.
The consumer and independent checker must prove40+3+1 disjoint coverage,
old69 changed5/prior72 changed8 identities and current bytes. Historical SSB
admission remains44/42+2 and refuses this current checkout. No numerical or
physical formula, tolerance, input, or scientific gate changes.

Before retained propagation, authenticate the actual saved q/control/phase,
settings/epochs/states/masses, offset/add-back words and source transition without
science imports or SPICE/integration/optimizer. Qualify actual native construction,
analytic translation/RHS/time/mass behavior at retained SSB magnitude/epochs,
state-dependent global callback inputs, force/frame parity, history/terminal
conversion, sampled guards and legacy omission. Analytic constant-force alone
must not be the only state-frame oracle: include a known state-dependent RHS.
Use native-Time differences in time/mass oracles rather than rounded absolute
float-epoch subtraction. Never loosen a profile or oracle bound to pass.

Qualification uses the unchanged analytic bounds0.01m/1e-6m/s/1e-8kg
at both zero and retained TDB epochs, including SSB positions of order1e11m.
Include a known state-dependent RHS and observe native global `body.state`;
identical global state/epoch/mass and force inputs must give identical forces.
The zero-local incoming reconstruction must be bitwise exact; generic static
subtract/add-back round trips must stay within1e-4m with exact velocity/mass.
Do not use a rounded absolute epoch difference as the native-Time oracle.
The immutable ledger records mode, rule, SSB/J2000, and ordered attempted arcs:
actual origin name/three position words, initial epoch/seven local-state words,
and completed terminal epoch/seven local-state words or explicit partial absence.

Actual cold artificial cases must cover T identities, origin/frame/source/phase/
settings substitutions, exact repeats, tuple preservation, partial counters and
first failures with an independent saved-only checker. Freeze the checkout for
required full portable/live/Ruff/strict qualification, retain failures, publish
qualified source identities, commit/push, then use fresh pinned admission for the
six retained observations. Native analytic qualification does not consume those
retained observations; do not execute them once as tests and again as science.

Stop on native/integrity/repeat failure, noncontraction or qualified-ladder
exhaustion; preserve the first complete/partial outcome with no automatic failed
retry. The finite profile/repeat schedule defines the question, not a resource
quota. Publish the outcome and independent saved-only review in this same ADR,
with new immutable artifacts and separate process/scientific classifications.

## Consequences and limits

This can reduce integrated burn-position scale and change relative error control;
it does not remove global reconstruction or force-evaluation rounding and may
not help a long coast. Convergence is measured, not assumed from the name.
No P3, moving origin, Encke, optimizer, initializer, physical/gate change or
unchanged SSB-P0 replay is authorized. Consistency at this command would not prove
physical accuracy, local derivative adequacy, target closure, nonlinear feasibility
or continuous safety. Original1000m/0.01m/s closure gates and all science/model/
safety flags remain unchanged/false; M3/task3.9 remain open and automation PAUSED.

## Checkpoints and revisit conditions

The user's2026-12-16 checkpoint suggestion distinguishes sequential integration
from multiple shooting. Current propagation already carries state/velocity/mass
through three arcs and uses adaptive internal steps. This experiment adds a
constant inertial rebase at those existing boundaries, without correcting a
state, resetting mass or adding a maneuver. Its small departure disagreement
and larger coast/arrival differences do not isolate which integration contributes
the latter. The numerical disagreement also does not explain the much larger
7353km target miss.

If this isolated representation test still fails, consider a prospective fixed
coast subdivision with exact state/time/mass carry and reorigining at each node.
Compare refinement levels and final endpoints: local segment accuracy alone
cannot establish whole-route accuracy. A later multiple-shooting solve can make
node states auxiliary unknowns with zero continuity defects; it does not add
physical maneuvers or permit endpoint state jumps. Real correction burns would
change the current two-command physical problem and require a distinct choice.
No extra segment, optimizer, dependency or control is added by this decision.

Reference concepts were checked against [ESA's multiple-shooting explanation](https://esa.github.io/pykep/notebooks/leg_zoh_ms.html)
and [Tudat's propagation setup](https://docs.tudat.space/en/stable/user-guide/state-propagation/propagation-setup.html).
They support the distinction; installed pinned native source/API reviews govern
this implementation. Pinned-source review and exact design/qualification evidence
will be retained with the implementation result, without replacing earlier files.

## Implementation qualification (2026-12-16)

[Qualification](experiments/0406-fixed-origin-qualification.json) and
[exact evidence](experiments/0406-fixed-origin-qualification-evidence.zip) bind
all72 runtime sources, separate numerical3/engineering1 pins, original40
unchanged sources, old69diff5/prior72diff8,15resources/fourConda/sevenSciPy.
The full02 snapshot on78806a0 plus recorded working-tree source bytes remained
unchanged across2290 files:10412portable PASS/42existing historical skips and
462live PASS, ownerexit0/3797.348198s/nullerror. Global Ruff, diff and strict
OpenSpec validation passed. No retained translated observation was collected.

Focused evidence includes179core portable/43native cases (42new artificial
native arcs plus6legacy control arcs),83admission pure/43cold cases,199owner
tests and2434independent saved-domain checks with zero science imports/calls.
State-dependent global callbacks, force parity, exact origin/add-back, native
time/mass, tuple preservation, partial counters, first errors and strict legacy
refusals are covered. The original full01/cap failure, successful trace, two
zombie-probe attempts and initial Ruff cache-permission error remain retained.
Its exact failing fixture and full generated-file manifest are in the canonical
archive; unrelated passing generated fixtures are preserved in a separately
byte-verified local capsule before removing their duplicate temporary tree.

A duplicate secondary archive-reader proposal was not executed: independent
review caught phase-offset/phase and manifest-shape assumptions before use.
Keep the already-qualified maintained independent auditor and a small separate
saved-row arithmetic/state/ledger review for the actual result. This does not
change any scientific gate or replace a consumed observation.

Only T0/T1/T2 numerical recipes are ready for their declared once-only campaign.
No convergence, derivative adequacy, target closure, physical accuracy, model
adoption or continuous safety is asserted by software qualification.

## Saved-admission refusal and prospective reader correction

After verified pushd250579, the first fresh saved admission stopped before
prepare_precision_trial: _capsule expected `member_manifest`, while the
authenticated0405remaining capsule uses `members`. Native evaluations/SPICE/
integration and retained T observations remain zero. Preserve the published
qualification, first request and traceback; this is not a failed propagation
or permission to retry a consumed scientific observation.

The synthetic capsule fixture repeated the older manifest shape. Correct only
the maintained producer/independent checker readers to accept the two declared
historical shapes with unchanged schema/hash/member/inventory validation, and
use fixtures matching the actual0405 structure. Before another expensive full
run, exercise the entire saved-domain joins on the authenticated real archives
without scientific imports or calls, separately from current-source admission
readiness. No new wrapper/observer chain or rewritten source archive. Qualify
focused/cold/refusal/source checks and a fresh frozen required full portable/live
run before new qualification/push/fresh admission and the unconsumed T campaign.
Original40+3+1/source counts, physical inputs, commands, gates and six-observation
prescription remain unchanged. Publish a new qualification version; never
overwrite the first qualification or its successful/failed evidence.

## Corrected archive-reader qualification

The two maintained readers now require exactly one `member_manifest` or `members`
mapping, complete member inventory, exact size/hash metadata and original byte
pins. Both historical shapes pass; missing, mixed, ambiguous, malformed, missing
or extra members and changed sizes/hashes fail. Artificial translated fixtures
use the actual0405 schema and records2/4/6/8 payload structure. A separate unit
joins all actual authenticated saved operands through producer and independent
auditor without native preparation; oldQ1 is not relabelled for new source bytes.

[Qualification02](experiments/0406-fixed-origin-qualification-02.json) and its
[immutable evidence](experiments/0406-fixed-origin-qualification-evidence-02.zip)
retain105 pure/44 campaign cases,2450 static checks, standard globalRuff/strict/
diff PASS and full03:10435portable/42existing historical skips/462live,
2292files frozen,3783.862235s,exit0/nullerror. Only the two readers differ from
Q1's runtime72; all70 other runtime files, numerical3/engineering1, native
factory,15resources/fourConda/sevenSciPy and physical point remain unchanged.
The original qualification, request01, saved-admission failure and all earlier
full/diagnostic/Ruff failures remain immutable in the versioned evidence.
The duplicate full02 generated tree was archived and byte-verified before
removal; full02 logs/freezes and publishedQ1 evidence remain intact.

This completes software readiness, not numerical consistency or target closure.
Fresh request02 must pin qualification02 after verified commit/push and pass actual
saved admission before the still-unconsumed T0/repeat,T1/repeat,T2/repeat campaign.
No physical commands, force model, tolerances, scientific gates or quotas changed.

## Completed retained observations

[ADR0407](0407-retain-contracting-constant-origin-observations.md) retains the
once-only six evaluations / eighteen arcs on clean632f7bf after qualification02,
verified push and fresh admission. Exact repeats/resources/freeze and both saved
audits pass; contraction holds, but d1 coast/arrival velocity exceeds0.0001m/s.
Position disagreements are5.274429m/5.671821m; velocity0.000247731/0.000143216m/s.
The qualified ladder is exhausted, not a proven arithmetic floor. T2 actual target
miss remains7353563.766m/20.460915m/s. No numerical adoption or mission closure.
