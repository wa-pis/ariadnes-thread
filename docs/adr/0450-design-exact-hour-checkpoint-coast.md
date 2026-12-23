# 0450 — Construct exact coast endpoints with a fixed hour ladder

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted under standing in-scope continuation authorization.
- Implementation: E44.2 qualified and pushed as `238e523`; E44.3 consumed once with complete profiles and a passing independent cold audit in [ADR0451](0451-retain-exact-hour-checkpoint-coast.md).
- Scope: E44, M3/task 3.9; fixed `d0004-t0001`, 2000/500 kg, original forces/kernels, TNW, commands, dates and scientific gates.
- Base revision: `c51cfc76d941f368ad1af9dab47bf68b609c5bdc` (clean, pushed).
- Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e44--construct-exact-native-coast-endpoints), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-construct-native-coast-endpoints-through-fixed-gated-checkpoints).
- Supersedes: none. Consumed E41/E42/E43 results and original refusals remain immutable.

## Context and constraints

[ADR0449](0449-retain-native-terminal-time-roundtrip.md) retains a
source-consistent terminal-step round trip: rounding a multihour scalar
step adds 2⁻⁴¹ s to the native day endpoint. Its equality gate still refuses.
The saved/internal rollback bridge is conditional; hidden C++ operands were
not directly observed. Repeating that recipe or accepting its shared float
label cannot repair the endpoint.

The falsifiable question is: **can a fixed hour-checkpoint coast reach the
original day endpoint through every unchanged native gate, with the same
case39 commands and T2/T3 words, and pass their numerical agreement gates?**
This is a numerical endpoint-construction method, not a new force model or
a claim of target closure. Restarting adaptive integration is a method change
and needs fresh qualification; unchanged settings do not imply an unchanged
adaptive trajectory. Success on the retained case39 endpoint was unknown at design time; the separate result is retained in [ADR0451](0451-retain-exact-hour-checkpoint-coast.md).

The [design inventory](experiments/0450-exact-hour-coast-design.json) pins
source/API reviews, installed sources/binary, actual case39 trial, scientific
burn archive, commands, five epoch words, state/mass and force resources.
The actual trial is `0445/campaign/observations/case-00000039/pair/trial.json`;
`0449/run/base.json` also contains older seed/reference controls that SHALL
NOT substitute for it. No installed library, dependency, profile or gate changes.

## Options considered

- Relabel/snap/reset a native epoch, shift the target, accept float-label
  equality or interpolate: rejected; none proves state at the original epoch.
- Lower the T2 maximum step, use a different ABI or implement a new RK backend:
  broader changes to fixed settings/authority; not selected.
- Pass arbitrary native initial times: exposed templates support this, but
  it does not repair scalar terminal stepping; generic handoff broadening is
  unnecessary for constructor-representable checkpoints.
- Fixed exact-hour checkpoints and a final same-hour partial segment: selected.
  Existing simulator factories, exact gates and direct local-state return
  support a small optional path; source arithmetic has sufficient restricted
  domains and counterexamples that can be qualified before physical use.

## Decision and rationale

### Frozen schedule and source-level argument

Keep the original fresh departure burn. Its cutoff is native
`(272553, 0x1.69f8b76100000p+10)`. End the next 23 coast segments at exact
hours **272554 through 272576**, then one final partial segment at the
original day endpoint `(272576, 0x1.2dabd6ab00000p+11)`. Absolute scheduled
words are frozen in the inventory; every whole-hour absolute integer is
binary64-exact. No adaptive checkpoint search, retry or failed-state recovery.

The independent [arithmetic review](experiments/0450-design/endpoint-domain-proof.txt)
models the pinned 53-bit RN/even split-Time normalization, internal subtraction,
scalar projection, step construction and addition. Its sufficient domains are:

1. Target `(H+1,+0)`, actual predecessor `(H,p)`, with `p==0` or
   `binary64(1e-5) <= p < 3600`. For positive p, `d=RN(3600-p)` lies inside
   the hour. The error of d is at most half an ULP of 3600; `RN(p+d)=3600`
   including even-target ties, then normalization gives `(H+1,+0)`.
2. Final target `(272576,s)`, predecessor `(272576,p)`, `0<=p<=s`, where
   `s=0x1.2dabd6ab00000p+11` has an even significand. `d=RN(s-p)` stays in
   the same hour, and `RN(p+d)=s` including ties. Sterbenz gives an additional
   exact-subtraction subdomain `s/2<=p<=s`, but is not needed for this even s.

These are conditional source proofs, not empirical global guarantees.
The hour lemma fails for tiny positive p such as `2^-42`; a generic odd final
word also has counterexamples. A configured minimum step alone does not prove
an observed remainder bound. Retain the actual final adjacent keys/rows and
qualified copy/rollback bridge for each segment; after the original epoch
witness is sealed, verify predecessor ordering/period/domain. Missing or
inapplicable proof stops the method even if a projected label matches.
No original predicate, error priority, saving cadence or equality is replaced.

### Exact native and local-state handoff

Each prior endpoint must first pass the original constructor equality,
native-zero and projected-word gates. Only then pass the SAME scheduled
binary64 word to the next existing factory; require its actual first native
key to equal the previous actual key and independently pass original start
gates/component proofs. This restricted identity does not license projection
of an arbitrary native key. No `trajectory.py` native-Time interface is needed.

Keep the first logical coast's original constant inertial origin for all 24
segments **within that profile**. `_run_sampled_arc` already returns terminal
local Cartesian6 and mass: carry those exact seven words directly, including
signed zeros, to its next call. Do not recover local position by subtracting
SSB positions or reset it to zero. Use existing add-back solely for guards and
reported SSB values; first saved local7 and restored SSB7 must match inputs.
Coast mass must remain word-identical at every native row, not just endpoints.

Add one explicit optional install-once/reuse-origin path, default off. First
install `AriadnaResearchOrigin1`; later segments retain that logical binding,
original position triple, same bodies, constant ephemeris and SSB/J2000 frame.
Check provenance and exact original position3/zero-velocity3 readback before
reuse. Skip creation, assignment and `update_constant_state` on reuse; forbid
replacement/mutation/rebasing. Reinstalling the same name is not reuse. Native
wrapper identity, if relied on, requires controlled binding qualification;
Python `is` alone is not proof of native identity. Origins never enter the
physical acceleration-source inventory.

### One maintained campaign, with explicit admission

Extend `python -IB -m space_nav.research_native_epoch` with a mutually exclusive
`--checkpoint-ladder` selector and existing `saved`, `inventory`, `preflight`,
`run`, `audit` modes. The optional selector/schema is implemented and qualified
in E44.2; its sole retained execution and audit are recorded separately in
[ADR0451](0451-retain-exact-hour-checkpoint-coast.md).
Reuse optional flight/helper paths, ordinary scientific guards and the
stdlib auditor; do not make a new ad-hoc launcher chain. E42/E43 modes and
unarmed default behavior stay unchanged. Fresh E44 authority must bind the
new source inventory, 25-segment scope, origin and handoff receipts; E43's
consumed authority is a prior oracle, not permission for new dispatch.

Execute only after E44.2 qualification is committed, pushed and independently
remote-verified, exact inputs are admitted, and resources/cancellation are
checked. Use one exclusive run claim and one separate cold audit claim:

1. Fresh T2 environment with original full mission span/setup order; one
   original burn. Require exact scientific prefix parity against retained
   E43 case39 before the first coast. Keep the same physical context/guards.
2. The 24 fixed coast segments, each using unchanged T2 settings. Validate
   exact gate, arithmetic domain, raw local7/origin custody and constant mass
   before any next dispatch. Retain raw native history, adjacent keys, all
   gate outcomes and first errors; never restart from a refused endpoint.
3. Only after complete T2, fresh independent T3 environment/burn and the SAME
   schedule with unchanged T3 words. T3 carries its OWN fresh state/mass/origin,
   never T2's. At cutoff and every coast endpoint require inclusive T2/T3
   **10 m / 0.0001 m/s / 1e-6 kg** agreement before its next dispatch.
4. Stop after the day endpoint or first guard/epoch/domain/custody/comparison/
   cancellation failure. No optimizer, long transit, reverse branch, arrival
   burn, resumed E41 or automatic retry. Audit saved data in one independent
   cold JSON process without TudatPy/SPICE/NumPy/SciPy imports.

A complete profile has one burn plus 24 coast segments = 25 simulator attempts;
two complete profiles imply 50. These are intrinsic recipe counts, not quotas.
Use the existing per-evaluation override 25 (already within its allowed 1..32),
one accounting evaluation per profile; do not reset counters between segments.
Preserve attempted versus returned calls, first errors/partials, actual wall,
CPU, RSS and disk. Query counts remain unknown absent genuine telemetry.
No artificial time/iteration/resource limit is introduced.

### Qualification before physical dispatch

E44.2 first authenticates actual retained epoch/command/source words and the
static constructor schedule without native imports. An independent Fraction
oracle must check both restricted domains, floor/normalization and ties,
including the rejected tiny-p/odd-target cases. Freeze controlled inputs before
native execution; no synthetic-only retained-domain admission.

Test the ACTUAL optional controller/helper/cold entry and auditor on artificial
full-size two-profile archives: exact local7 carry, all 24 native handoffs,
one origin installation/profile, reuse without mutation, signed-zero/row/
frame/source/phase/schedule tampering, duplicate/reordered/missing segments,
float aliases, gate/proof/refusal order, cancellation and publication failures.
Earlier failures must prevent later simulator calls and remain first errors.

### Prospective controlled-fixture clarification

Before any E44 native qualification, source inspection identified that a
constant seven-coordinate burn would contradict the original nonzero thrust
and mass law. Keep the immutable initial design inventory, and distinguish
two manufactured fixtures in the [frozen controlled inputs](experiments/0450-checkpoint-controlled-inputs-v2.json):

- Native Time challenges and a constant seven-coordinate auxiliary zero-ODE
  ladder cover the 24 fixed coast intervals. Use the supported auxiliary
  mass-state backend, not the previously refused custom-state backend.
  Include restricted-domain boundaries/ties and expected tiny-positive/odd-word
  refusals, binding actual native settings, history and original gates.
- The actual optional controller/helper runs fresh T2 and T3 ladders with the
  original spacecraft, case39 commands/epochs/profile words and real TNW
  engine, coupled translational/mass settings and original guards. Only the
  declared fixture environment/force boundary is manufactured: fixed inertial
  ephemerides, thrust-only burn and force-free coast. Check the original burn
  mass law and each coast's analytic constant velocity/mass from its own
  accepted cutoff; do not claim constant acceleration during the TNW burn.
  Verify actual origin install/reuse/readbacks, raw local7/native handoffs,
  proof order and original profile gates through this path.

This qualification clarification changes no retained mission physics,
commands, settings, schedule or scientific tolerance. Constant-state controls
are nonphysical primitives; the controller fixture is a separate manufactured
system, not a physical Moon-to-Mars measurement. Both source-bound raw control
records and their independent audits belong in the fresh E44 authority.
The saved-only controller audit verifies original guards, constant ephemeris
readbacks, powered mass law, exact local/native joins and profile agreement.
The separate uniform-motion oracle is asserted during the controlled test and
retained in its decisions; it is not misrepresented as a second force-model
implementation or independent physical Moon-to-Mars validation.
The two explicit outside-domain Time challenges keep original start/end
witnesses and actual native operands, with terminal replay disabled: the tiny
counterexample can form a noncanonical internal subtraction remainder, so a
complete qualified replay capsule is not asserted outside its domain. In-domain
Time/zero-ODE controls still require complete source-bound capsules and the
conditional bridge. Direct manufactured Time operations are distinguished from
hidden integrator reconstruction.
Freeze exact inputs before native execution and retain all failures/resources;
neither synthetic fixture can license an out-of-domain retained endpoint.

Finally focused checks, frozen complete portable/live lanes, Ruff, strict
OpenSpec and independent reviews must pass. Freeze all nonignored files,
status and HEAD through full suites; logs outside the checkout. Publish a
fresh authority only after actual cold-path and controlled proofs pass.

## Consequences and revisit conditions

This can unblock the exact day endpoint without altering physics or T2/T3
words, while introducing 23 numerical coast restarts. It may change numerical
error and can fail a checkpoint/domain/profile comparison. Such a failure is
retained, not silently retried with another schedule. Revisit only with a
specific new source or numerical finding and a distinct prospective contract.
Even complete exactness and profile agreement do not establish absolute
physical accuracy, continuous safety, seam/orbit closure or M3/task 3.9.
The last accepted case30 seam remains 14,393,288,539.423601 m /
978.8658704760733 m/s. Case39 is a diagnostic input, not a new accepted fit.

## Evidence and verification

- [API/source review](experiments/0450-design/api-feasibility.txt) and
  [handoff/origin review](experiments/0450-design/local-handoff-origin.txt)
  independently support the restricted interface; selected installed/current
  source hashes were byte-verified. The arithmetic review includes proofs and
  explicit counterexamples, not new trajectory observations.
- The inventory pins the actual case39 trial and all 24 scheduled coast stops;
  its initial/reference controls are kept distinct. E44.1 performs only reads,
  byte hashes and static specification serialization; **zero native imports,
  SPICE, integration, optimization, runtime tests or retained scientific runs**.
- E44.1 documentation checks: JSON/digests, local links, unchanged runtime,
  diff and strict OpenSpec. E43's already successful full suites were not
  repeated at that design-only stage. Subsequent E44.2 qualification is
  recorded below. Retained E44.3 was unstarted at the design-only stage; its
  subsequent result is retained in [ADR0451](0451-retain-exact-hour-checkpoint-coast.md).

### E44.2 controlled qualification, first attempt retained

The first native qualification captured the complete 24 Time / 24 auxiliary
zero-ODE / 2 outside-domain / 4 origin challenge records. Its independent
auditor accepted the time/ODE/outside sections and stable-origin observation,
then refused the negative-origin error type: the test serializer emitted
`TrajectoryRefinementError`, while the protocol requires
`space_nav.errors.TrajectoryRefinementError`. The helper had made the expected
replacement/mutation refusals; this is a serialization qualification failure,
not an accepted control report. The actual 50-arc controller fixture and any
retained E44.3 work were not reached.

The original raw records, false audit, process result and stdout/stderr remain
unchanged. All 3,806 nonignored files, Git status and HEAD were identical
before/after this attempt. A narrowly qualified test-serializer correction
with a real error-instance regression precedes any new controlled dispatch;
no scientific input, profile, gate or auditor tolerance is changed.

### E44.2 second qualification: clock controls accepted, controller unqualified

After the qualified serializer correction and five passing pure regressions,
a new frozen qualification run independently accepted all 24 Time, 24
zero-ODE, two expected outside refusals and four native origin challenges.
The first actual manufactured controller burn made one simulator attempt and
returned a simulator with unsuccessful integration. Native stderr reports
that the TNW callback cannot retrieve the Moon's current translational state;
the helper retained its original integration failure and stopped. No later
controller arc or T3 profile was constructed. This attempt is not qualified.

Source review now examines whether the thrust-only manufactured force/data
boundary failed to declare the Moon's required environment update. The
production mission already includes lunar gravity; no change to that model
or any TNW/guard/epoch predicate is selected. Any fixture correction must be
prospectively explicit, tested and frozen before another native qualification.
Both original attempts and all snapshots remain unchanged; the second also
kept all 3,806 files/status/HEAD identical. Complete portable/live suites and
retained E44.3 remain unstarted.

### Prospective correction of the manufactured environment dependency

Source and installed-binary review identify the second fixture failure: its
thrust-only force boundary never requested the Moon's current Cartesian state
before the unchanged TNW callback. Construction-time `multitype.output_variables`
can declare relative position and velocity of Moon to SSB. The installed binding
uses the native-Time specialization; the exposed later
`add_dependent_variable_settings` instead selects double time and is not used.
The output dependencies request translational updates before rotational/TNW
updates. They add no acceleration or propagated state coordinate.

The new immutable [v3 controlled inputs](experiments/0450-checkpoint-controlled-inputs-v3.json)
(SHA256 `84688bee159fc9ba83f6850a92559a421bcc17302e9842a6bc9b342588fd0d67`)
retain the executed v2 ancestor and eight additional installed-source pins.
A fixture-only interceptor forwards the original child settings, integrator,
termination, initial epoch and processing objects to the same original native
factory; only its previously empty output list gains those two declarations.
It neither prefills a body nor changes the TNW implementation, force boundary,
original guards or original decisions. Pure forwarding, duplicate/nonempty
output refusal and cancellation tests precede new frozen native qualification.

After the original gate witnesses and raw arc publication, retain the actual
constructor declaration and all native six-coordinate Moon dependent-variable
rows in a separate qualification sidecar. Bind their ordered native keys/counts
to the original state history, first/end operands and frozen constant Moon
words; an independent cold audit must reject any missing/changed receipt.
This observation is not a new force or real mission evidence. The updater's
callback time is internally projected to double; the fixture's constant six
coordinates are independent of that projection, so no broader native-Time
callback claim is made. Preserve both failed attempts and their exact sources.

### E44.2 v3 controlled qualification and independent cold audit

The new frozen v3 fixture passes its 24 direct Time controls, 24 supported
seven-coordinate auxiliary zero-ODE controls, two expected outside-domain
refusals and four origin controls. Both actual controller profiles then
complete all 25 native arcs, including raw local7/origin reuse, original
native predicates, ordered native Moon6 output custody and the declared
analytic coast/profile comparisons. All 3,807 nonignored files, Git status
and HEAD are identical before/after this qualification; no retained mission
run occurs. The original two failed attempts remain unchanged.

The directly awaited qualification process returns success in 34.332460541 s,
using 30.580101 CPU seconds and a recorded peak RSS of 891,699,200 bytes.
The actual controller records 50 attempts and 50 returns; the separate 24
auxiliary ODE controls are distinct simulator calls. Direct constructed Time
controls are not labeled integrations, and no unknown SPICE-query count is
invented. A new isolated saved-only audit with scientific imports forbidden
passes in 1.904015083 s, checking both controlled packets and native dependency
history. Source review also verifies that original interruptions/refusals
survive secondary publication failures; 25 focused fixture tests pass.

At this third controlled attempt, complete frozen portable/live regressions
remained prerequisites to E44.2 readiness, commit/push and any retained E44.3
dispatch. These manufactured observations establish controlled numerical behavior, not physical accuracy,
case39 target closure or M3 completion.

### Qualification interruption for top-level error priority

Independent source review then found the same publication-priority class in
the new maintained E44 entry: a failure writing its first-error receipt or
final process/file inventory could replace an active interruption or original
native failure. The first complete portable lane was explicitly interrupted
before source repair; its 1,559 passes and 10 skips are partial observations,
not full qualification. The lane records 104.370939958 s, 102.054594 CPU seconds,
peak RSS 1,014,628,352 bytes and unchanged 3,807 files/status/HEAD. Its original
logs, interruption reason and source snapshot remain immutable; live was not
started and no E44.3 occurred.

The correction must preserve the active original exception across secondary
publication/inventory failures, keeping a first new custody failure fatal.
Artificial actual-entry tests and independent source review precede fresh
source-bound controlled qualification and both complete frozen suites. The
successful v3 controlled records above remain evidence for their exact old
source inventory and are not relabeled as qualification of changed code.

The narrow maintained-entry repair uses explicit per-invocation original-error
tracking. Secondary first-error/process/inventory failures cannot replace it;
a first new cleanup failure remains fatal, including a successful invocation
inside a caller's unrelated exception handler. Existing successful schemas,
scientific gates and unknown-exception publication behavior are unchanged.
All 79 artificial actual-entry cases pass (156.14 s), including the new error,
interruption, filesystem and caller-context seams; Ruff and independent source
review pass at entry SHA256
`c626cb6ae9cd6dc95e30e2d190d4d1c1a96fda1eb13f5fd01858238365550e86`.
At this repair stage, fresh source-bound controlled qualification and full
suites remained pending.

The fourth controlled qualification binds that repaired source inventory and
passes all declared clock/origin controls and both 25-arc controller profiles.
The 3,807-file/status/HEAD snapshot remains identical; all 162 selected runtime
and checkpoint-test source files are also preserved as exact bytes. Its process
returns success in 34.414938750 s, using 30.944221 CPU seconds and peak RSS
877,101,056 bytes. A new isolated saved-only audit with scientific imports
forbidden passes in 1.954879000 s. All 50 full native arc
records and 50 dependency histories exactly equal the third qualification's
numeric outputs; the fourth has its own freshly checked source authority.
This comparison does not relabel the older qualification. At this fourth
controlled stage, both complete frozen regression lanes remained pending;
E44.3 was still unstarted.

### Full portable qualification refusal: historical test expectation

The complete portable lane returns one failure, 11,511 passes, 42 historical
skips and 531 live deselections in pytest's 3,819.88 s. The directly awaited
process records 3,821.144577917 s elapsed, 3,777.936954 CPU seconds and peak RSS
1,341,243,392 bytes. All 3,807 nonignored files, Git status and HEAD remain
identical before/after; live was not started. Original logs, failure source,
process result and snapshots are preserved in the second full-lane evidence.
No E44.3 dispatch or successful qualification authority was published by
that failed full attempt.

The single failed assertion expected the old real-retained E43 `--terminal
saved` admission to succeed in the current maintenance checkout. Its original
source-inventory guard correctly refuses the five new E44 modules as
`unrelated E43 source addition or removal`, before native/scientific access.
This is an obsolete historical-success expectation, not a physical experiment
or permission to broaden E43 authority. Independent read-only review selects
a test-only split: preserve exact historical-checkout success as an explicit
archive check, retain portable cold current-source refusal coverage, and verify
the maintained success path on its declared inputs. No runtime source, allowed
module set, consumed claim, scientific gate, model or tolerance is changed.
Focused tests and independent review must pass before fresh frozen complete
portable/live qualification; this failed lane cannot be relabeled successful.

The test-only correction is verified at SHA256
`620ace4ea1015f564cb0bc416b8492ccf5339fa7891f97a73eb7cb5bca2a13e2`:
30 focused portable cases pass, one explicit historical case is skipped, Ruff
and independent read-only review pass. The original historical test body and
assertions remain byte-equivalent apart from its marker/docstring; its original
source is retained with the failed full lane. New actual cold processes prove
both the precise E43 refusal without output and current E44 static admission
with actual case39 commands, frozen profiles and all 25 scheduled segments,
while forbidding TudatPy/SPICE/NumPy/SciPy imports on success and refusal.
All runtime sources and the six E44 controlled collector/test source files
remain identical to the fourth qualification; no controlled or retained native
run is repeated. Fresh complete frozen portable/live regressions on this
corrected test baseline were still required before readiness and E44.3 dispatch.


### Full portable qualification refusal: timer notification versus observed deadline

The third full portable attempt returns one failure, 11,512 passes, 43 explicit
historical skips and 531 live deselections in pytest's 3,785.94 s. The awaited
process records 3,786.736816208 s, 3,746.856122 CPU seconds and peak RSS
1,860,042,752 bytes. All 3,807 nonignored files, Git status and HEAD remain
identical. Live did not start. Its failed result, original test bytes and five
original failure artifacts remain preserved; that failed lane supplies no
qualification authority and made no E44.3 dispatch.

The 100 ms cold-timeout test expected a phase veto marker after an outer
SIGALRM-handler TimeoutError. The saved child claim proves actual dispatch;
the parent preserves a failed episode and its first TimeoutError without
starting the checker. A phase veto additionally depends on a separate finalizer
clock sample reaching the phase deadline. Neither that sample nor pending-signal
provenance was recorded, so the exact historical timing path is unresolved.
Missing this particular marker alone does not establish a cleanup failure,
false scientific acceptance or a defect in the physical model. The failed
assertion also preceded the test's reaping/pipe checks; saved files alone do
not prove those later observations.

The test-only correction separates the two questions with supervisor-local
controlled clocks. A late case advances past the original phase deadline only
after actual cold Popen returns; the original watcher must refuse, reap and
close the child, preserve the first failure, write its phase veto and stop
before checking. Every original late-veto and cleanup assertion is retained.
A separate manufactured early/pending real SIGALRM exercises the original
spawn-deferral handler while the controlled clock remains before the deadline;
it must preserve the original TimeoutError, durable failed episode, request
identity, only-solve phase and actual cleanup without inventing a clock crossing.
This reproduces a permissible branch class, not the unobserved historical cause.
Scheduled timers are controlled only inside these artificial cases; existing
real scheduled-alarm integration checks remain unchanged. No production cap,
source, model, input, scientific tolerance or consumed episode is changed.

Both targeted cases pass in 1.49 s; all 57 focused saved-affine and genuine
scheduled-watchdog cases pass in 10.66 s. Ruff and independent read-only review
pass at test SHA256
`d3609d7465ed94e60434a745bd49b9fff8461984cbc6070aa9a993b0362d7bc7`.
All 156 runtime source pins remain identical to controlled qualification four.
Fresh complete frozen portable/live regressions on this reviewed test baseline
were still mandatory before E44.2 readiness, commit/push and E44.3 dispatch.
Earlier failed full runs cannot supply successful qualification authority.


### Final E44.2 qualification on the reviewed baseline

The fourth full attempt completes both required lanes with zero failures:
11,514 portable passes, 43 explicit historical skips and 531 live deselections;
then 531 live passes, 11,557 deselections and no skips. All 3,807 nonignored
files, Git status and HEAD remain identical through both lanes, and the saved
completion record reports `complete=true`, `checkout_identical=true` and
`retained_mission_dispatch=false`. The directly awaited process resources are:

| Lane | Elapsed seconds | CPU seconds | Peak RSS bytes |
| --- | ---: | ---: | ---: |
| Portable | 3838.988747042 | 3796.175775 | 1,553,121,280 |
| Live | 682.305138375 | 679.712863 | 1,145,995,264 |

RSS is the directly awaited pytest process's `wait4` high-water value in Darwin
bytes; these are qualification resources, not retained mission measurements.
The two test-only corrections above preserve the runtime, consumed E43 source
refusal and production timeout semantics. All 156 runtime source pins and the
controlled collector remain identical to successful controlled qualification
four. Earlier controlled failures, the interrupted first full lane and both
failed complete portable lanes retain their original evidence and separate
source identities; none is relabeled successful.

The [fresh E44 receipt](experiments/0450-checkpoint-qualification.json), SHA256
`c33a1904efc14dbe060de83678040a8ad159400986cd932ea01d9fdd9f3fba21`,
binds the actual current inventory and fourth controlled raw packets, with all
required pass flags backed by the complete fourth full lanes. The maintained receipt validator accepts it in an isolated
cold process with TudatPy/SPICE/NumPy/SciPy imports forbidden. The
[verification record](experiments/0450-checkpoint-verification.json) records
admission and documentary checks; the
[evidence index](experiments/0450-checkpoint-evidence-index.json) locates the
immutable attempts, raw resources, source bytes and reviews. Earlier E43
qualification remains only the authenticated conditional bridge oracle; it is
not reused as E44 dispatch authority or a direct observation of hidden C++
operands.

E44.2 implementation qualification was committed and pushed as
`238e52338bbcebedbbe14864c9e1595b4ed0935b`; an independent actual remote
lookup and fresh exact-input/runtime/resource preflight preceded E44.3.
[ADR0451](0451-retain-exact-hour-checkpoint-coast.md) retains that sole run
and its one guarded independent cold audit: both 25-arc profiles complete,
all endpoints and original gates accepted. This separate native observation
does not turn the manufactured controls or regression results into physical
accuracy, mission target closure or M3/task 3.9 completion. E44.3 and its
audit are consumed; neither is queued for replay.
