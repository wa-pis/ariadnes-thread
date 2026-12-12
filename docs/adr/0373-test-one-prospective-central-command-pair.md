# 0373 — Test one prospective central-model command pair

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within the user's six-hour campaign
Implementation: E24.2 qualified;305 targeted/8769 portable/413 live,Ruff PASS; E24.3 refused before physical work; see ADR0374
Scope / milestone: M3; E24 one bounded proposal and prospective nominal trial
Base revision: `fd5f2379dc64199de4c5fd76be7ff2b49be1a08d`, clean pushed dev
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e24-prospective-command-trial), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-prospective-fixed-central-command-pair)
Supersedes / Superseded by: none; earlier failed candidates/episodes remain immutable

## Context and constraints

[ADR0372](0372-record-fixed-central-response-result.md) verifies a retrospective
response defect0.806245% versus old15.684625%, but the central cost prediction
underestimates actual improvement3.346194x. A genuinely new frozen command is needed
to test prospective usefulness. The user's six-hour grant ends2026-12-12 18:05:31
Europe/Samara. This campaign changes no force model, kernel, target, initial state,
spacecraft or scientific threshold. It makes no global convergence/accuracy promise.

## Options considered

- Uniformly damp a full Newton/SVD direction: defer; a weak singular direction
  can shrink useful components throughout the direction.
- One bounded affine least-squares SLSQP solve: select. Existing pinned SciPy and
  the earlier analytic objective/constraint recipe suffice; no new dependencies.
- Resume old hybrid B or choose columns using challenge outcomes: reject.

## Fixed model, proposal method and validation

Authenticate the original ADR0363 observations, ADR0369 comparison and ADR0360
mixed evidence through the maintained E23 admission. Also authenticate ADR0372's
closed result SHA256 `c3cfc572c4369ff92aeb37f7d0cdd3f1cb3bab52afd783ccdc171aa49847c65f`
and its successful primary/audit/receipt/source/input joins. Freeze all nominal/full
central columns from the original12 fitting rows, original x0 and r0. Other spans,
profiles and prior rejected commands are not alternatives in this solve.

Let s_i=effective E22 h_i/4 (axis1 uses abs(u16)); A=J_chart*diag(s).
Generate dimensionless z with x=x0+s*z. Predeclare literal chart-box endpoints by
exact rational x0_i +/- s_i rounded once to binary64; require the entire endpoints
inside the original angular/fraction domains and feasible mass/positive-coast box.
One pinned SciPy1.17.1 `minimize(method='SLSQP')` starts at z=0 with bounds[-1,1],
ftol=1e-10,maxiter=100,disp=false and analytic objective/constraint Jacobians.

Minimize C(r0+A*z)/C(r0), C(r)=sum(r_i^2)/2. Require normalized position-block
cost decrease>=1e-8 (the [E19 generation reserve](0342-design-position-generation-reserve.md))
and normalized velocity-block cost nonincrease>=0. This reserve is generation
policy, not a scientific acceptance threshold or an uncertainty bound. If a
baseline block cost is zero, require its predicted squared norm to remain zero;
no epsilon substitute. An already-zero total residual ends without a proposal.
[The SciPy SLSQP interface](https://docs.scipy.org/doc/scipy-1.17.0/reference/optimize.minimize-slsqp.html)
provides these existing bounds/constraints; success alone is not scientific proof.

Retain raw returned z, status/message/work counts and arguments even on refusal.
Require finite successful output within exact bounds; no clipping, wrapping, second
solve, radius sweep or silent scale repair. Round x0+s*z once using exact binary64
operands, then recompute controls with the original coupled fractions. Freeze
parameter/control/actual-delta words and all predictions BEFORE any native call.
Check literal x endpoints, physical chart, positive coast, fuel/mass ledger and
distinct commands from ALL52 E22 and107 retained historical control records.

Independently reconstruct J from original row words with Decimal90, validate the
actual rounded displacement, command mapping and box/ledger. Require predicted
weighted reduction>0.001, both predicted SI blocks nonregressing, and the declared
position reserve on actual rounded words. Verify all numeric displays under the
unchanged arithmetic tolerance. No optimizer rerun in the auditor. Rejected,
collapsed or unauthenticated proposals start no physical work.

## Prospective physical test and independent result audit

After successful proposal audit, freshly verify original44 physical source files,
15 resources, four Conda records, normalized scenario, reference, runtime, exact
force inventory and direct epoch coverage through the maintained native factory.
Keep the existing nominal profile and original initial/terminal conditions.
Expose explicit final resource verification for a three-row trial while preserving
E22's existing API/behavior; do not disguise a trial row as E22 index51.

Execute baseline-first, frozen new command, baseline-last: at most3 objectives /
9 attempted arcs. First baseline SI AND scaled words must exactly equal the saved
baseline before candidate dispatch; otherwise stop with at most1 objective/3 arcs.
All rows retain command words, settings, states, masses, counts, time, source pins,
stdout/stderr and first error. Existing baseline replay limits stay10m/0.0001m/s/
1e-6kg. Stop on first runtime/domain/mass/integration/evidence failure.

A separate cold offline auditor checks the saved proposal and actual result,
original contexts/words/counts/mass/settings, both baseline comparisons and frozen
predictions. Progress requires actual weighted reductions>0.001 against EACH
baseline, both actual SI blocks nonregressing and actual/predicted ratio>=0.25.
Closure remains a separate1000m/0.01m/s test. Report response-vector defects and
cost quality separately. Passing a local step does not complete M3 or prove
physical accuracy/safety; rejected/partial evidence is retained without retry.

## One bounded maintained campaign

| Phase | Inclusive cap |
| --- | ---: |
| One offline proposal construction |60s|
| Independent proposal audit |60s|
| Native preparation plus three-row collection/readback |180s|
| Within native: resource preparation / shared physical collection |60s/120s|
| Independent complete-result audit |60s|
| Whole campaign through final parent readback/cleanup |420s|
| Maximum optimizer calls / objectives / attempted arcs |1/3/9|

These prospective budgets do not extend any consumed grant. Prior E21 physical
collection measured11.21s and preflight18.78s; caps retain its existing headroom.
Use one canonical output/consumed request, maintained repository entries and the
qualified watchdog active before reads and through phase receipts/readback. Cold
auditors import no proposal-generator arithmetic/native adapter. All claims,
actual exit/log/receipt/hash/source joins and late vetoes remain authoritative.
No automatic retry, recovery, substitute namespace, native rerun or second solve.

Qualify the complete actual cold path at artificial full3-row/9-arc volume with
injected evaluator/data boundary, independent analytic manufactured responses,
rounding/zero/rank/cancellation/boundary/mass/source/receipt/import/timeout/failure
cases, first-baseline mismatch and final resource verification. Run focused tests,
required full portable/live lanes,Ruff,strict OpenSpec on a frozen checkout.
After qualified commit/push and fresh input/resource/canonical admission, the
current six-hour grant authorizes ONE retained campaign without another routine
permission request. Stop for needed scientific-condition changes or at deadline.

## Consequences, evidence and revisit conditions

This targets a concrete new measured improvement using a small bounded method.
A failure is information, not permission to change physics/gates or repeat the
attempt. A complete result determines whether another iteration is justified;
no automatic global model adoption is included. Automation remains PAUSED.
Design review uses ADR0372 and source/interface facts only; no E24 solver, new
candidate, SPICE or propagation is run here. Verify links/diff/strict and push
before implementation; retain qualification and the real result separately.

## Implementation qualification

The maintained [constructor](../../src/space_nav/research_central_trial.py),
[independent checker](../../src/space_nav/research_central_trial_audit.py),
[collector](../../src/space_nav/research_central_trial_native.py) and
[cold entry](../../src/space_nav/research_central_trial_cli.py) implement this fixed
campaign. E23's authenticated admission is reused through a backwards-compatible
internal extraction; E22's original index51 finalization remains unchanged while
`prepare_trial` explicitly returns evaluator and final resource verifier.
The literal box is checked at all64corners, both independently and by generation.

[Qualification record](experiments/0373-qualification.json),
[closed source/test/check evidence](experiments/0373-qualification-evidence.zip),
[targeted log](experiments/0373-targeted-tests.log),
[full log](experiments/0373-required-tests.log) and
[independent review](experiments/0373-independent-review.json) pin the exact12
changed/new source and test files. All305 integrated targeted tests pass;
8769 portable and413 established live regressions pass with42 existing opt-in
archive skips. `make check` exits0 in1284.020s with identical before/after
HEAD,status,diff and source/test hashes. No file mutation or staging occurs during
that full qualification.

Artificial qualification exercises the actual four cold phases at full3-row/9-arc
volume through one pinned injected evaluator boundary. It covers finite exact
bounds, coupled controls, all159observations, rank/zero/cancellation/block reserve,
independent result classifications, mass/settings/counters, first-baseline mismatch,
partial failures, failed imports, final resource changes, rehashed capsule/source/
receipt corruption, consumed paths and active before-read/phase/readback watchdogs.
Source review found three ordinary integration defects before any scientific run:
caller stdout was a caller receipt, not the episode object; late vetoes must retain
returned raw diagnostics; and factory import belongs inside preparation's60s.
These are fixed under the same contract with artificial regressions.

The full live lane tests existing SPICE behavior; it is not E24.3. No new real-data
proposal, physics or E24 objective has run. After qualified push and fresh admission,
the six-hour grant authorizes the single prospective E24.3 campaign; no repeat or
scientific-condition change is implied. [Implementation document checks](experiments/0373-implementation-verification.json)
cover links, original44physical sources, immutable history/evidence, diff and strict.
