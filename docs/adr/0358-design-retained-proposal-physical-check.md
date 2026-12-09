# 0358 — Design the retained proposal's nominal physical check

Date: 2026-12-09 (Europe/Samara)
Decision status: accepted for design only
Implementation: E21.7 design complete; E21.8 implementation and E21.9 execution not started
Verification: source/byte facts and independent contract/document review; no scientific evaluation
Scope / milestone: M3; physical continuation of saved E21.3 after E21.6
Base revision: `883a3a9e6ff01ed82e8c496cc13ace025f16e16e`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-the-audited-retained-proposal-in-the-unchanged-nominal-physical-model), [design](../../openspec/changes/refine-physical-trajectory/design.md#retained-proposal-physical-check-design-2026-12-09), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; extends [ADR0348](0348-design-one-fixed-half-step.md) and [ADR0357](0357-record-retained-proposal-audit.md), preserves all earlier evidence

## Context and constraints

E21.6 independently audited the saved half-step proposal; it did not measure its
physical response. The user requests this design only: no tests, scientific
evaluation, new physical preflight/resource-content reads, SPICE or integration.
Automation remains PAUSED. No real execution authority or claim is created here.

The question is unchanged: do these exact saved commands improve the actual nominal
model response with the original model-usefulness and joint nonregression gates?
No scientific variable is free. Freeze the original scenario/reference/candidate,
dates, initial/target SI states, planes/phases, flight span, mass/thrust/Isp, force
inventory, kernels/Conda, nominal integrator settings, commands, B/x0/r0/box/Cp/rho
and all tolerances. Use SI, SSB/J2000, TDB seconds since J2000. No new search,
midpoint, alpha, command repair, model refit, solver or tighter-profile experiment.

Static source inspection finds two incompatible old orchestration prerequisites:
fixed_parent.run_phase insists on all prior ordinary successful completions, and
fixed_caller.authority hardcodes E21.3 with four-phase1/1/1/1 authority. The saved
parent exit1/completionfalse must continue to fail both ordinary continuation
assumptions. E21.6's consumed adapter itself must not be rerun to admit its verdict.

## Options considered

- Manufacture successful old producer/audit completions or relabel a new grant
  E21.3: reject; destroys failure and execution provenance.
- Repeat constructor/audit or build a new propagation/optimization framework:
  reject; consumed work and unchanged scientific kernels already suffice.
- Add one narrow retained-physical proof/controller/entry around unchanged kernels:
  select. New orchestration has separate provenance and a native-only grant.

## Decision and rationale

### Closed saved prerequisite and separate current admission

Pin original0353 capsule/proposal and completed0357 outcome/capsule. Exact SHA256
values are in the [source facts](experiments/0358-retained-physical-source-facts.json).
The0357 capsule remains `a13ec3e1681126c1cece372787b99d69efbc9563a65e0a68163f9cd25740d5c0`;
proposal `9383ad10a042aac571dd71c535f16a0e25f65e69343829120b4b7f92df407343`;
audit `956a7adb9077e68598dabdc47dcf4a08025ee2387a499c04e0386aae8a688aab`;
verdict `f332a173f65b255130ba400eb7b3442aff754349d4d920be9f6766ef3ae88c31`.

A read-only verifier authenticates closed71-member0357 evidence, original0353
closed proof, raw proposal/audit, source/input/config/authority/claim/receipt/stdout
and exact48/57/60-pin joins, successful actual finalizer exit/output/readback,
recorded inclusive clocks, cleanup and absence of vetoes. Use a fixed archive-member
map after relocation, never follow historical absolute paths or probe old PIDs as
current processes. Require the exact qualified0356 source31 and proposal science16
cohorts; preserve original0353 parent/tool exit1, completionfalse and consumed claim.
Never call retained_adapter.prepare/execute/finalize or dispatch proposal-audit again.

A distinct `ariadna-retained-fixed-physical-admission-v1` record binds that immutable
proof plus current clean pushed dev, exact pinned isolated Python/runtime, new
qualified controller/source/config/input/output maps and physical preflight hash.
It records producer_completion_eligible=false, proposal_evidence_audited=true,
eligible_for_separately_authorized_trial=true and native_authorized=false. It cannot
satisfy ordinary prior_completion or itself authorize native work. Missing, extra,
unknown, aliased, mutated, late or inconsistent evidence stops before native imports.

E21.8 must qualify a thin separate controller/entry, not change old authority or
completion predicates. Reuse unchanged fixed_admission.admit_archives,
fixed_trial.admit/packet/collect, fixed_native.execute and physical_admission checks;
reuse fixed_result_audit.audit_result only on complete qualified output. Keep all
numerical/force/guard sources byte-identical. Bind new orchestration outside the
closed existing trial/result-audit packets and their exact six-source trial map.
Explicitly bootstrap dependencies in fresh -I -B processes without preload assumptions.
An orchestration-only versioned trial.py shim may connect the new retained entry
to unchanged probe.py/watch.py. Preserve its old bytes in old capsules; pin the new
shim separately in the future qualified controller cohort. It is not one of the
unchanged six trial-kernel sources and must not be presented as historical code.

### Future one-use physical grant and preflight

Only after qualified E21.8 commit/push and later explicit E21.9 instruction, create
a distinct `ariadna-retained-fixed-physical-authority-v1`, grant E21.9. Bind current
revision/runtime, original0353 and0357 identities, exact raw proposal/audit/verdict,
closed immutable scientific and new orchestration source maps, current config,
preflight and exclusive outputs, limits and canonical claims. Maximum counts are
prepare1/native1/result-audit1, constructor0/proposal-audit0/optimizer0. A single
instruction covers that conditional pipeline; do not request another approval
between already authorized phases, or advance through a failed phase.

Future preparation checks unchanged physical sources44/resources15/repository
inputs2/Conda records4, original scenario/reference bytes, exact runtime/kernel
identities and complete epoch coverage. Reuse original physical_admission checks,
plus current proof and source joins; no fallback kernel/constants, invented coverage
or altered target/state is allowed. Hashing and native admission occur only in the
later authorized phase, not this design. Current native setup still checks actual
environment/model/runtime/settings equality against the saved prior at evaluation.

Use the contract-fixed canonical namespace
`/private/tmp/ariadna-e213-retained-physical-claims/<original0353-capsule-SHA>/<proposal-SHA>/`.
Atomically reserve one episode claim before native dispatch and a separate exclusive
result-audit subclaim only when that phase becomes eligible. Neither grant filename
nor output relocation changes these keys. Retain/check claims and reachable Git
history for `NNNN-retained-physical-result.json`, schema
`ariadna-retained-fixed-physical-outcome-v1`, keyed capsule_sha256/proposal_sha256;
any attempted outcome consumes the episode. Missing/inconsistent recorded claims
require review, never automatic renewal. Original E21.6 claims stay consumed.
This is a local/Git replay guard, not a distributed deletion-resistant ledger.

### One bracketed nominal observation and unchanged decisions

Run only baseline-first, saved candidate, baseline-last; each objective has the
same departure/coast/arrival three arcs. Do not propagate the old full-step endpoint.
Before candidate dispatch require new baseline-first SI AND scaled residual words
to match saved0344 full-first exactly, in addition to original replay gates.
A mismatch yields inconclusive-comparability after at most1objective/3attempted
arcs: no candidate, final baseline or ordinary full-result audit. It is not proof
of physical inaccuracy. Other first errors, partial/failed/late outputs, bad hashes,
stdout/receipt mismatch or cleanup failure also stop without retry or another point.

For complete comparable3row/9arc data preserve all mass/domain/runtime/settings/
word/ledger checks and replay gates10m/0.0001m/s/0.000001kg. Preserve reanchored
Decimal60 prediction and independent signed residual/block-defect diagnostics.
Report these classifications separately:

| Classification | Unchanged criterion / limit of the claim |
| --- | --- |
| Result evidence audit | One independent offline complete-result audit passes raw/source/word/ledger/decision joins; may PASS even when progress flags are false. |
| Nominal improvement | Actual scaled-cost reduction >0.001 against BOTH bracketing baselines and first reduction >=0.25 of first-baseline prediction. |
| Joint target progress | Nominal improvement plus neither SI position nor velocity miss block increases against EITHER baseline. |
| Nominal closure | Original1000m/0.01m/s checks, reported separately; not required to call the observation complete. |
| Physical accuracy / safety | Not established by these nominal engine evaluations or arithmetic audit. |

The unchanged nominal engine is the measured response for the saved affine model;
the offline auditor is independent arithmetic/evidence validation, not an independent
force-model truth. No new ratio-ordering threshold, inferred derivative/order,
99% success probability, mission feasibility or M3-completion claim follows.
The result auditor may reconstruct qualified proposal arithmetic inside its one
result audit; that is not another proposal-audit phase or constructor dispatch.

### Inclusive budgets, retained outcomes and qualification

| Phase | Wall-clock budget and reason |
| --- | --- |
| Preparation/preflight | elapsed <60s through final actual outer exit/readback; bounded proof/source/resource/coverage admission, no arcs. |
| One native trial | elapsed <180s from outer startup/import/admission through actual final exit/readback/cleanup; unchanged watchdog, at most3objectives/9attempted arcs. |
| Physical collection within trial | shared elapsed <120s across all rows; no per-row reset. Three rows bracket one candidate, each with three inherited arcs. |
| Conditional result audit | elapsed <60s through actual outer exit/receipt/stdout/readback/cleanup and final observation; only after timely complete comparable native evidence. |

These are elapsed compute-time ceilings, not simulated flight durations. Preserve
the original limits;180s allows native admission/import/persistence/cleanup around
the shared120s physical budget, with no excluded post-processing or deadline reset
within a phase. A saved completed/PASS packet never defeats a late/caller-error veto
or failed actual outer exit. Recheck all current source/raw/preflight/grant/claim
identities after readback and immediately before native import; use real monotonic
clocks, returned==stored watchdog receipts and actual current group absence.
For offline audit entries require raw payload==stdout. Native result.json instead
requires exact hash/readback with unchanged stdout/stderr logs retained; the native
result is not its stdout transport. Do not change the inherited watchdog contract.
Retain every preparation/refusal/partial/complete/late outcome with original first
error, actual counts, full logs/receipts and final outer observations, then pause.
Full-result audit follows complete comparable evidence even if progress is false;
partial results receive metadata review only and cannot be relabelled audited complete.

E21.8 artificial qualification must cover fresh cold entry/complete pipeline with
guarded substitutions: original failure preservation, consumed E21.6 admission
without reopening its phase, exact relocated member/hash/source/schema/authority
joins, mixed grants, no E21.3 masquerade, aliases/mutation/replay/Git/claim faults,
source drift, missing resources/coverage, exact-SI and scaled-only one-ulp mismatch
before candidate, failed/partial/late native and audit outcomes, actual outer exit,
inclusive finalization/no reset and cleanup. Inject deterministic three-row/9arc
responses and arithmetic boundary oracles; assert zero constructor/proposal-audit/
optimizer/genuine resource/native/SPICE/integration calls. Run the complete NEW
affected cohort, independent source/draft review, Ruff/docs/strict; reuse unchanged
successful cohorts by identity. Public portable/live suites are required if public
runtime/tests/CI/dependencies change, not for this archived controller-only design.

## Consequences and revisit conditions

E21.7 completes only this design. E21.8 and E21.9 remain unchecked; no native grant,
preflight or claim is issued. E21.3 physical trial/M3 stay incomplete and automation
PAUSED. Later success, refusal, comparability stop or model/progress failure is one
retained observation, not permission to retry, shrink alpha, change budgets/gates,
refit B or launch another candidate. Changed contracts require a new scoped decision.

## Evidence and verification

[Source facts](experiments/0358-retained-physical-source-facts.json),
[independent contract review](experiments/0358-contract-review.json),
[independent draft review](experiments/0358-draft-review.json) and
[document verification](experiments/0358-document-verification.json).
Check artifact identities, source/AST anchors, local links/anchors, scoped diff,
protected history/legacy and strict OpenSpec. Source inspection imports no archived
helper, evaluates no science and reads no genuine physical resources. Runtime,
tests, CI and dependencies are unchanged; no tests or scientific phases are run.
