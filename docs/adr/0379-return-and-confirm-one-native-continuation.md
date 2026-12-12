# 0379 — Return and confirm one native continuation

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within the existing six-hour authority
Implementation / verification: E27.2 qualified;189 targeted/9043 portable/413 live,Ruff PASS; E27.3 consumed in [ADR0380](0380-record-confirmed-native-continuation.md)
Scope / milestone: M3; final identified native continuation in the current window
Base revision: `c1cefd19ba6be9d8d43d49a3147ec522616af8e0`
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e27-confirmed-native-continuation), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-return-and-confirm-one-authenticated-native-continuation)
Supersedes / Superseded by: none; earlier evidence and E26 refusal remain immutable

## Question, evidence and constraints

Does one continuation from E26's last callback-recorded iterate reach the fixed
target or a genuine normal solver return with independently checked endpoint,
replays, resources and improvement relative to its new seed?

[ADR0378](0378-record-bounded-native-central-targeting.md) records an imposed20-J
stop, not the bad-sign derivative/xtol failure in ADR0307. Last four recorded cost
quality ratios are approximately0.97,0.91,1.14,1.05 with positive actual reductions.
This supports a fresh central-model continuation; it does not prove a derivative
bound, convergence or reachability. Some internal trials trade position against
velocity. A near-dry mass ledger does not prove infeasibility.

The original M2 candidate, initial/target epochs and states, spacecraft, forces,
kernels, numerical profiles and scientific tolerances stay exact. Only the six
existing TNW angle/duration chart coordinates are free. The original user window
ends2026-12-12 18:05:31 Europe/Samara (14:05:31UTC); qualification and one complete
run plus retention must fit it. No date, target, phase, hardware or model change.

## Options and decision

Use one `native-trf-central-continuation-v1` through the same maintained E26
solver, admission, independent auditor and cold entry. Start from exactly the
last callback row251, not the best unreturned trial264 or probe191. E26 is never
rewritten as successful. Its observation is admitted prospectively as a new seed;
it is not a returned or confirmed endpoint.

Keep the original E26 central spans, actual-offset rounded-once arithmetic,
residual scales, TRF exact solver, linear loss, x_scale, tolerances1e-8, inset
bounds and fresh per-center derivatives. Change only fixed max_nfev from40 to18.
With at most one Jacobian per solver evaluation in pinned TRF,18 normal residual
requests fit below the existing20-J ceiling. This makes normal return and reserved
confirmation possible without enlarging work caps. Pin/verify the installed
SciPy behavior and cover actual cold/artificial cap exhaustion. A status0 return
is a work-limited return, not convergence or target closure.

A blind larger cap, unaccepted best-point fallback, smaller one-off affine step,
new optimizer or new physical freedom is unnecessary for this question. This is
the final native continuation in the current six-hour window, not a restart chain.

## Input and observation admission

Keep original capsule0363 SHA256
`14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375`.
Authenticate E26 closed capsule0378 SHA256
`91facf9c803a180e869eac72d5ca961a27d2609c7cd477bbf520f2fd3f687022`,
its inventory, unchanged original input identity, raw/audit/request/phase/parent/
caller/outer receipts and independent saved-review joins. Require the exact
partial cap status, no optimizer return or selected command,265 complete rows,
20 complete central batches, and final callback row251 matching its complete
nominal nonprobe row. Bind the row/callback and source evidence hashes in
provenance. Do not execute archived code or reinterpret failed parent receipts.
Unknown method/callback, altered words, best/probe substitution, mismatched original
context/settings/pins, missing data or failed audit refuse before native dispatch.

Before the solver, repeat fresh original44 physical source/15 resource/four Conda
record admission, full inset64-corner preflight and an exact nominal seed replay.
Repeat every twelve-probe preflight and native derivative; the saved J19 is not
reused. The observation's prior settings and mass/event ledger must pass the same
independent row checks. All original native collision/domain/epoch/mass guards
remain; first failure is retained, no invented penalty or fallback.

## Return, confirmation and independent decisions

Select only actual SciPy returned x joined to a completed nonprobe row. Preserve
status/message/nfev/njev and all callbacks/probes. After normal return, repeat the
returned command, its frozen prediction center if present, and the new seed last.
Require original10m/0.0001m/s/1e-6kg replay gates and final resource verification.
Only nominal closure permits the same tighter-profile confirmation, with both
profiles<=1000m/0.01m/s and all four boundary differences within replay gates.

Independent Decimal90 auditing retains original0.001/0.25/both-SI-block local
criteria and separate paired improvement relative to the **new row251 seed**.
Do not relabel it an E25 comparison or promote weighted cost over the two SI blocks.
A returned endpoint with a tradeoff or no local predicted reduction remains
reported with actual signs/null reason; no fabricated pass. Evidence validity,
process success, local/global improvement, numerical agreement, terminal closure,
physical accuracy, continuous safety and M3 qualification stay separate.

## Budgets, qualification and termination

One solver call,18 objective requests,at most20 full central batches,285 native
evaluations/855 attempted arcs, one initial replay and four reserved confirmation
rows. Reserve capacity before each dispatch. Preparation120s, shared collection
1200s, native1320s, audit60s,inclusive1500s, all truncated by the original deadline.
E26 took746.3s for265 observations; the unchanged1500s parent retains measured
headroom without guaranteeing runtime. Require at least1800s remaining before
retained dispatch, covering run plus retention.

Qualify legacy absence behavior, explicit method matching, unknown/null methods,
complete artificial E26 seed capsule/receipts and all tampering/refusal cases,
exact seed replay,18-request normal status0 return with endpoint/center/seed replays,
resource checks, conditional closure and independent audit. Qualify actual cold
entry and pinned SciPy normal max_nfev behavior. Run targeted and completely frozen
full portable/live/Ruff/strict checks and push before one retained E27.3. Reuse
existing modules/dependencies; no wrapper chain. Durable raw evidence, stderr,
first error and all count/deadline guards remain unchanged.

Stop on first failure, actual completion or limit; retain complete/partial evidence
and no automatic retry. An unclosed normal return leaves reachability unresolved;
it is not proof of infeasibility. No further native continuation is authorized by
this campaign. Saved-data analysis may inform a later substantial question within
the remaining grant. Pause automation at confirmed audited closure, deadline,
required user choice/access/conflict or a needed fixed-contract change.

## Evidence and verification

E27.1 uses only retained facts and independent method review; no new numerical
experiment. [Design checks](experiments/0379-design-verification.json) record local
links, immutable sources/evidence/history, diff and strict OpenSpec. E26's full
qualification is retained in ADR0377; E27 implementation must earn its own tests.

## Implementation qualification

The existing three maintained modules now support the fixed continuation enum;
legacy absence preserves E26. Full closed partial-capsule/callback251 admission
keeps E26 failed, and binds the prospective row without executing archived code.
Fresh seed/derivative/return/center/seed/resource and scientific rules are unchanged.
The pinned source inventory additionally records the installed VectorFunction
implementation that mediates callable Jacobian caching and dispatch.

[Qualification](experiments/0379-qualification.json),
[closed source/test/check evidence](experiments/0379-qualification-evidence.zip),
[targeted log](experiments/0379-targeted-tests-final.log),
[full log](experiments/0379-required-tests.log) and
[independent review](experiments/0379-independent-review.json) pin the six source/
test files. 189 targeted/9043 portable/42 existing archive skips/413 live,
Ruff PASS; make check exits0 in992.881s. Every tracked/untracked
nonignored checkout file, Git status/diff and HEAD remain identical throughout
full testing. No documents/staging change during that check.

Artificial qualification includes actual cold entry and pinned SciPy normal
max_nfev18/status0 behavior, inherited confirmations/resources/independent auditing,
legacy/method mismatch, complete partial-seed capsule and tamper/refusal cases.
This established live regression does not run retained E27.3. No new retained
candidate propagation or optimizer campaign has occurred. After qualified push,
fresh input/resource checks and at least1800s before the original deadline, consume
one E27.3 only. [Implementation checks](experiments/0379-implementation-verification.json)
cover source/evidence/history, links, diff and strict OpenSpec.
