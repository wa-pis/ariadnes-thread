# 0360 — Record the retained proposal physical result

Date: 2026-12-10 (Europe/Samara)
Decision status: accepted within ADR0358
Implementation: E21.9 one conditional pipeline complete; no retry authorized
Verification: nominal observation and independent result-evidence audit PASS; strict progress and closure FAIL
Scope / milestone: M3; exact retained E21.3 half-step in the unchanged nominal model
Base revision: `86e68da153e837d0ac734f3c48bb0a30c8367045`, clean pushed dev throughout all phases
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-the-audited-retained-proposal-in-the-unchanged-nominal-physical-model), [design](../../openspec/changes/refine-physical-trajectory/design.md#retained-physical-observation-2026-12-10), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; executes [ADR0358](0358-design-retained-proposal-physical-check.md) using [ADR0359](0359-qualify-retained-physical-check.md); earlier evidence immutable

## Context and constraints

The user explicitly authorizes ONE E21.9 after input/resource/limit checks, followed
by independent audit, retention and commit/push. No previous attempt/process/claim
was present. The original0353 producer failure and consumed E21.6 audit are preserved.
No constructor, proposal-audit phase, optimizer, new commands/model/profile or
changed scientific threshold is used. Automation stays PAUSED.

## Options considered

- Reconstruct commands or relabel failed0353 as ordinary completion: reject.
- Reuse the qualified distinct physical path for these exact saved bytes: select.
- Retry or shrink the step after failed progress: reject within this authorization.

## Decision and rationale

Stage exactly36 qualified current controls and12 unchanged raw inputs in a fresh
root. Original proposal SHA remains `9383ad10a042aac571dd71c535f16a0e25f65e69343829120b4b7f92df407343`. Validate the
closed0357/nested0353 proof and48/57/60 joins without reopening consumed phases.
Current44 physical sources/15 resources (1,097,877,776 bytes)/2 repository inputs/
4 Conda records, pinned isolated Python3.12.14 and full frozen SPK epoch coverage
are verified. No fallback data or environment changes occur. A new distinct E21.9
grant and canonical episode/result-audit claims bind the exact current revision,
source/config/preflight/raw maps; both claims are now consumed.

The ONE nominal trial evaluates baseline-first, saved half-step, baseline-last:
3objectives/9attempted and completed arcs. New first-baseline SI AND scaled words
exactly match saved0344 full-first before candidate dispatch. Replay position,
velocity and mass differences are all0 for first versus retained and last versus
first. All original row/settings/runtime/mass/domain/source gates pass.

| Observation | Position miss (m) | Velocity miss (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: |
| Baseline first | 115634569.638731152 | 5013.442148329756 | 600.594785920623 |
| Saved half-step | 115633979.727827504 | 5013.438826043454 | 600.594778086779 |
| Baseline last | 115634569.638731152 | 5013.442148329756 | 600.594785920623 |

Both miss blocks decrease: position by 589.910903648m and velocity by
0.003322286301m/s. Decimal60 actual scaled-cost reduction is
`234774.766000922304320760865124419027104123169902294421` against EACH baseline;
reanchored prediction is `4251714.472373347935620387156267128494468905266960382354`.
The quality ratio is 0.055218845838880794 (5.521885%),
below the unchanged25% requirement. Actual reduction>.001 against both baselines
and SI-block nonregression hold, but model usefulness fails; consequently
improvement=false and joint_target_progress=false. Nominal closure also remains
false: about115633.980km and5013.438826m/s
miss, against1000m/0.01m/s. This candidate is not accepted by the strict criteria.

## Evidence and verification

One unchanged independent Decimal60 result audit returns
passed-result-evidence-only with first_error=null. It checks raw/source/word/ledger/
replay/classification joins and signed exact-rational block diagnostics without
propagation. Its proposal arithmetic subchecks belong to that single result audit;
no second proposal-audit phase or constructor is dispatched. Evidence PASS is
separate from the false improvement, joint-progress and closure decisions.

| Phase | Inclusive actual dispatch through finalizer tool return (s) | Limit (s) |
| --- | ---: | ---: |
| Preparation/preflight | 18.780 | <60 |
| Native trial | 28.636 | <180 |
| Conditional result audit | 13.087 | <60 |

Shared physical collection is11.211407542s<120. The child native
packet reports15.534981375s; guard15.646021875s.
The independent auditor itself reports0.036602875s; its guard
0.127431500s. These distinct clocks
are not equated. Each actual execution and finalizer outer tool exits0; all actual
exec/write_stdin chunks, stdout/stderr and observations are retained. The final
actual returns remain inside the original phase clocks with no deadline reset.
Later saved review/document retention is outside those observations.

Root readback verifies408 source/raw/resource/claim/
receipt/log bindings, all36 current source bytes, exact raw offline-audit stdout,
both absent current child groups and no veto. Independent saved review PASS checks
the actual observations, claims, transport and decision separation without another
scientific/helper dispatch. Original source44, scientific16/trial6, guards, inputs,
model, parameters, kernels and all gates are unchanged. Public runtime/tests/CI/
dependencies are unchanged; successful artificial cohorts are reused by identity,
public/full/live tests are not rerun for this evidence-only stage.

[Outcome](experiments/0360-retained-physical-result.json), [closed evidence capsule](experiments/0360-retained-physical-evidence.zip),
[independent saved review](experiments/0360-saved-review.json),
[independent draft review](experiments/0360-draft-review.json) and
[document verification](experiments/0360-document-verification.json).
Ruff, local links/anchors, scoped diff, legacy/history identities and strict OpenSpec
are checked before the separate stage commit/push.

## Consequences and revisit conditions

E21.9 completes one observation, including its negative strict-progress decision.
The historical E21.3 ordinary chain stays failed/incomplete; it is not retroactively
relabelled. A retained-proposal physical response now exists through the separate
E21.9 path. M3, target closure, physical accuracy and mission safety remain unproved.
The same nominal engine is not an independent force-model truth or99% probability.
All canonical claims and keyed Git outcome consume this exact capsule/proposal
pair; no automatic retry, alpha sweep, new candidate, model refit, tolerance/budget
change or subsequent experiment follows. A new scientific direction requires a
separate scoped decision; automation remains PAUSED.
