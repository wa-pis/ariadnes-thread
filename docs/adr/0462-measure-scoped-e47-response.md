# 0462 — Measure an explicit E47 response scope before further correction

Date: 2026-12-30 (Europe/Samara)
Decision status: accepted within the standing full-campaign grant
Implementation: fresh183-source/full/native Q retained and independently admitted; source/Q publication, preflight and scientific execution pending
Scope / milestone: E47 continuation / M3 task3.9, unchanged seven-control mission
Base revision: `9cc084f6e8886dd7f779404722b3d7f0648a274b`, first correction evidence published and actual origin/dev verified
Related OpenSpec: [proposal](../../openspec/changes/refine-physical-trajectory/proposal.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Related records: [ADR0460](0460-constrain-closure-aware-trajectory-corrections.md), [ADR0461](0461-first-correction-result.md)
Supersedes: no historical evidence, physical gate or first-source qualification

## Context and constraints

The first accepted E47 pair has position8.847 billion m and speed15.09 m/s.
The mixed secant invalidated its full surrogate; the forward endpoint dominates
the observed forecast defect. No individual control column or nonlinear
mechanism was identified. A direct28-probe full refresh is expensive because
many controls change the4,398-arc forward path. Arrival axes3/4/6 leave its
dependency inputs fixed and can be measured with one fresh forward family.
Their reverse position response remains physically nonzero.

The question is whether this cheaper measured subspace permits useful joint
progress under the original physical rules. Measure it, certify only its
restricted affine problem, then test proposals using actual independent
T2/T3. Failure in this subspace cannot establish failure of all seven controls.
Preserve the fixed mission, original physics/profiles/gates and complete old
source/Q/raw/claim identities. The full campaign continues across checkpoints.

## Options considered

- Reuse the invalid full surrogate or damp it until admitted: rejected; damping
  would not supply missing observations or validate its inherited columns.
- Buy a full signed two-width stencil immediately: retained as an explicit
  fallback after cheaper-scope inadequacy is demonstrated, not the default.
- Measure arrival-only columns and freeze the complement: selected for its
  conditional native cost reduction; no useful trajectory direction is assumed.
- Treat absent columns as measured zeros: rejected; their response is undefined
  outside the declared subspace.

## Decision and rationale

Use coordinate scope3/4/6 with exactly zero complementary offsets in the
existing seven-control chart. The accepted baseline plus12 fresh signed
two-width T2 observations supplies the scoped response. Check all actual
represented controls, physical Domain margins and endpoint dependencies.
Screen constant fresh forward shifts against the authenticated accepted
baseline as well as signed differences; fine/coarse agreement alone can hide
that common shift. Preserve even-response diagnostics without calling them
rigorous curvature bounds.

Declare unmeasured columns undefined. A computational zero extension is usable
only with the exact inactive-coordinate equality constraints. Limit active
local offsets to the measured fine width within the unchanged global radius.
Apply the same fine/coarse useful-progress or closed-block constraints and
independent exact-rational convex dual-gap witness over this restricted box.
Its certificate establishes numerical quality of the represented affine
problem, not physical rank, curvature, global mission feasibility or closure.
After an accepted movement, invalidate and remeasure the scoped response at
the new center. Never learn trustworthy complementary columns from that step.

Bind the selected initial action in a distinct continuous Q: frozen proposal,
model validation, explicit coverage expansion, or closed-parent actual unreset
confirmation. The first181 Q remains one-pair only. Admit the exact starting
plan through the maintained read-only production boundary before any new run
claim, repeat its admission under the actual run context, and replay it cold.
Write each validation plan durably before its probes; preserve partial failures.

Coverage expansion must bind a genuinely checked parent's last certified
restricted-subspace refusal at the unchanged accepted scoped center/model,
radius and full passing pair. Numerical failure is insufficient. Explicitly
select all seven axes and retain the cheaper-scope inadequacy and original
refusal. Force this selected initial refresh through symmetric drive/audit
policy hooks without falsifying the admitted scoped model or changing legacy
defaults. Reuse the existing full-stencil measurement and observed-model path.

Parent episodes open recursively under their original source/Q/request/raw
context. Preserve original observation aliases without importing native cache
authority. Refuse an unchanged repeat of the last parent attempted candidate
before physical dispatch. A closed imported E47 parent may use its exact
authenticated actual full-forward entry and prefix for the unchanged unreset
arrival engine; this specific terminal reuse does not import an observation
cache or fabricate a fresh full-forward baseline. Recheck physical closure,
profiles, mass, actual entry and final orbit through the original engine.
Only the declared terminal action may keep a deferred historical predictor
unused when its anchor precedes the closed accepted pair. Audit and preserve
that predictor exactly, require both full-profile seams closed before the
claim, and keep normal initialization anchor checks unchanged.

## Consequences and revisit conditions

For constant forward count `F`, the fresh scoped stencil costs `F+12` native
arcs versus `17F+28` for full coverage; duration probes can change `F`.
The benefit depends on exact within-store dependency reuse, not old-context
cache transfer. Scoped response maintenance introduces explicit model kinds,
scope/plan records and replay checks, while retaining seven mission controls
and the existing physical evaluator, storage and owner.

Revisit scope after authenticated restricted refusal, model/endpoint defects,
representability failure or demonstrated physical response. Keep those
categories distinct and preserve radius unless measured evidence justifies
changing it. An implementation gap or local refusal is work to resolve within
the grant; neither proves global infeasibility. No arbitrary iteration,
refresh, time or calendar limit is introduced.

## Evidence and verification

[ADR0461](0461-first-correction-result.md) retains the actual pair, signed
forecast/endpoint diagnostics, genuine original-generation cold check and
independent countersign. The integrated183-source inventory has digest
`9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c`.
Independent source/API review resolved five material admission/replay findings;
final terminal/controller focus passed6 checks. Genuine original-parent static
admission reopened the same seed/prefix through the maintained boundary,
reconstructed its review and admitted the13-point plan without scientific
imports, optimization, propagation or claims. Exact [inputs and plan](experiments/0462/input-custody.json)
retain the original binary64 center, model and radius1.5. The current-source
saved E46 static/propose/check roundtrip also passed; it is compatibility
evidence, not a scientific proposal to repeat the consumed first candidate.
Scoped model/optimizer and independent rational-oracle focused evidence is
retained alongside the completed integrated qualification below. Separate genuine cold processes passed model-validation and persisted
coverage/terminal routes on artificial evaluators, with production admission
and replay unchanged; these tests are not mission integrations.

The first integrated full attempt was deliberately interrupted after repeated
fixture failures:2,182 passed,42 failed,4 setup errors and10 historical skips;
the live lane did not run. All46 tracebacks identify the same unresolved Conda
Python alias rejected by the strict old-process file descriptor. The source,
runtime, checkout and permanent claims remained frozen. Raw tracebacks, actual
exit2, process absence and temporary power-job cleanup are retained externally
under `~/ariadna/e47-implementation-20261229/continuous-qualification-20261230/`.
This attempt is unsuccessful and incomplete, not qualification evidence.
Make reported4,135.838 monotonic seconds and4,109.791 wait4 CPU seconds; its
UTC envelope includes an observed approximately1,008-second clock difference
of undetermined cause. No uninterrupted-awake duration is asserted.

A test-only interpreter-target normalization preserves exact argv, executable
hash and custody checks and restores the caller's alias through MonkeyPatch.
Independent exact-diff review confirmed no production changes. The actual
Make Conda Python alias then passed115 focused checks, with8 other entry
cases left to the complete repeat; Ruff and strict OpenSpec passed.

The repeat exposed a second test-only defect: the cold inventory smoke test
derived an external output name solely from stable pytest basenames, colliding
with the first attempt's retained file. Exclusive publication correctly raised
`FileExistsError`. The repeat was interrupted with2,063 passes/one failure,
source/runtime/checkout/claims unchanged and no live lane. Its raw evidence,
actual exit2 and cleanup are in the distinct `continuous-qualification-20261230-retry01/`
directory under the same external root. The original inventory remains exact.
Moving only this test's output into its own fixture directory passed two actual
cold-process repetitions with identical basenames in distinct directories,
including the unchanged missing-confirmation refusal before dispatch. Ruff and
strict validation passed again. Actual wait4 resources and the repeat's separate
UTC/monotonic clock observation remain retained; neither attempt qualifies the
source or supplies mission integrations.

## Completed frozen qualification

The CQ2 full Make returned0/raw wait status0 with exact source/runtime,
checkout, index and claims held. Portable:12,703 passed,53 existing archive
skips and532 deselected in11,085.31 pytest-reported seconds. Live:532 passed,
zero skips and12,756 deselected in1,235.65 pytest-reported seconds. The
independent frozen/owner verdict passed; temporary power cleanup passed and
the observer returned0. The two unsuccessful test-only attempts above remain
immutable and are not used as completed qualification.

The [independent full countersign](experiments/0462/qualification-review/completed-full/countersign.json)
checks both raw suite summaries, all183 source bytes, frozen snapshots, unchanged
claims and completed ownership. It discloses prior code authorship; it is not a
claim of unaffiliated authorship. [Post-full process receipts and custody](experiments/0462/qualification-review/custody.json)
retain the actual configuration/retainer exits and resources. The reviewed
publication filter excludes17 generated pytest cache files in four exact roots;
their original external bytes remain unchanged, alongside all failure evidence.

The [retained-Q countersign](experiments/0462/qualification-review/retained-Q/countersign.json)
independently hashes all2,256 members (1,055,714,211 bytes), checks the exact
file set, source/runtime pins and same-generation native archive bytes. Its
limits and prior implementation authorship are explicit; it does not repeat
the internal native auditors or establish publication or scientific success.
The [custody supplement](experiments/0462/qualification-review/custody-supplement-01.json)
preserves that report outside the immutable Q member tree.

Make used12,352.394255958992 monotonic elapsed seconds and wait4 CPU
11,480.771606 user +754.219172 system =12,234.990778 total seconds; wait4
maximum RSS was1,732,067,328 bytes. Per-lane CPU and RSS were not measured.
UTC endpoints are Make launch2026-12-30 03:34:52.401798 and observer exit
2026-12-30 07:31:57.299864; the latter is not an exact Make-end timestamp.
Retained observations record UTC/monotonic differences935.239852 and
937.074448959 seconds, with causes undetermined. Keep these observations
separate; no uninterrupted-awake duration or clock/sleep cause is established.

Fresh continuous [Q](experiments/0462-qualification.json) SHA256
`26aeb75f091ff7a532ff3d423952ea6e45fb7cb151c5c4a965c93d23a363cc7b` binds the completed [full suite](experiments/0462-qualification/suite-summary.json),
exact183 source digest `9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c`,
original checked E47-parent seed, same-generation fixed/dynamic native evidence
and independent guarded admission. Q remains pre-execution evidence with
`retained_executed=false`; the first181 Q and actual first correction stay immutable.

Source/Q publication, actual origin/dev verification, new zero-arc preflight
and distinct observed one-shot ownership remain pending. Immediately after
those gates, execute the selected13-point arrival-only validation and continue
under the standing campaign grant. Actual scoped response/assimilation,
successor T2/conditional T3 and any final unreset result remain scientific work;
qualification establishes no seam/orbit closure, physical rank, physical
validation or mission safety.
