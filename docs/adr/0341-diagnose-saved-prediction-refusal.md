# 0341 — Diagnose the saved final-prediction refusal

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted for one saved-point diagnosis only
Implementation / verification: one offline diagnosis and independent audit complete;31 manufactured checks PASS
Scope / milestone: M3; E18.4 offline diagnosis of the consumed E18.3 return
Base revision: `a1a55d3066b477bffa9d1832bc1f37e457942664`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-seek-joint-terminal-progress-without-a-positionvelocity-trade-off), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#saved-final-prediction-diagnosis-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; preserves ADR0340 and its unobserved-at-that-stage limitation

## Context and constraints

The user now instructs “проверяй” after the proposed offline diagnosis in
[ADR0340](0340-record-joint-progress-refusal.md). The single optimizer run is
consumed and will not be repeated. Authenticate its archived refusal and fixed
39 sources/metadata/inputs. Reconstruct only its raw six-word return, existing
feasibility construction, rounded chart parameters, coupled controls and actual
binary64 displacement. Do not select or repair a different command.

## Options considered, decision and rationale

Inspecting the saved normalized optimizer fun cannot classify the final gate.
Replaying optimization or dynamics is unnecessary. Reuse unchanged final-gate
functions and independently check this one saved point with exact rational
arithmetic on binary64 operands. Keep the Decimal60 rule authoritative for
explaining the original code path; report exact rational signs and any disagreement
separately. No new epsilon, relaxed inequality, retuned objective or admission is
introduced. Both analyses are limited to60s each including guard/caller readback;
source-only preparation and manufactured method checks precede either real step.

## Fixed method and completion criterion

Decode captured raw words and verify their numeric fields. Reproduce sequential
binary64 multiplication/addition and subtraction at x=x0+s*z and delta=x-x0;
never substitute A*z for B*actual_delta. Check source/model/word identities before
using the original Decimal60 prediction and three strict predicates: reduction
>0.001, position squared block nonincrease, velocity squared block nonincrease.
An independent stdlib Fraction oracle reconstructs binary64 operations and the
affine residual without importing the primary implementation or any scientific
package, and independently reproduces Decimal60 operation order for parity.
Manufactured controls cover each predicate, equalities, one-word worsening,
rounding-displacement and adjacent-boundary identity/projection/refusal cases.
The real diagnosis and independent audit run at most once each. Retain full inputs,
outputs, sources, synthetic checks, guard/readback receipts and signed margins.
Agreement identifies the refusal; disagreement is retained as unresolved, not
repaired by replay. SI norm displays are descriptive, not new physical results.

## Consequences and revisit conditions

This can explain this point's refusal only. It cannot establish infeasibility of
the box, local-model validity, new command admission, physical accuracy, target
closure, M3 completion or safety. No optimization, SPICE, resource reads or
propagation; automation remains PAUSED. Any further method or experiment is a
separate decision after the result, not a continuation of consumed E18.3.

## Observations

The sole primary reconstruction and independent audit agree on all three predicates:

| Final admission condition | Observed classification |
| --- | --- |
| Unnormalized weighted half-squared-residual decrease >0.001 | PASS: 8493681.248846414326441970606657641907468174587695243962 |
| Predicted position block must not increase | FAIL |
| Predicted velocity block must not increase | PASS |

The exact Fraction oracle and independently ordered Decimal60 computation agree
on the positive position-block square change and negative velocity-block square
change. Predicted position norm grows from115634569.638731152247...m to
115634569.638745599643...m: +0.0000144473964057432447146...m, about14.45micrometres.
Predicted velocity norm decreases from5013.442148329755...m/s to
5013.272727310889...m/s: -0.169421018865350741...m/s. These are local affine-model
predictions reconstructed from scaled residuals, not newly propagated physical
states. Position SI displays use1000m; velocity uses the frozen binary64 .01m/s
scale. The gate signs use scaled exact block squares, not displayed rounded norms.

This confirms the original combined refusal specifically at the position gate.
It is not a spurious sign produced solely by Decimal60 final-gate arithmetic:
exact rational arithmetic on the same binary64 operands gives the same sign.
It does not establish whether the violation already existed in the optimizer's
A*z residual or arose in the final rounded-command mapping; no separate A*z
comparison was included. Solver success/ftol1e-10 is a stopping condition, not
an exact post-mapping nonincrease certificate. The strict gate is unchanged and
the reconstructed point remains unadmitted, despite the very small position
regression. No scientific infeasibility or target-success inference follows.

Both steps exited0 without timeout/first_error. Diagnosis guard/caller readback:
0.07312616700073704s /0.09650220797630027s; independent audit:
0.03825058302027173s /0.06069320801179856s. Returned/stored receipts, payload/log
identities, source/input/word pins and process-group absence pass. There are no
late/error sentinels. Both raw child/outer stderr streams are retained. The31
manufactured checks (10 primary/21 independent final-source checks) cover the
specified gates, equalities, rounding and word mismatches. No source was changed
after real-phase freezing and neither real step was repeated.
The quoted caller values are stored completion-clock checkpoints before the last
completion-file I/O; final readback is separately checked below60s by the caller,
but its precise final timestamp is not retained. These are not timing benchmarks.

## Evidence and verification

[Result summary](experiments/0341-saved-gate-diagnosis-result.json),
[immutable sources, inputs, logs and receipts](experiments/0341-saved-gate-diagnosis-evidence.zip)
and [document verification](experiments/0341-document-verification.json) retain
the fixed contract/source cohort, exact commands/one-use claims, manufactured
checks, raw return, rounded reconstruction, independent rational fractions and
Decimal60 parity, SI displays, guard/caller/tool observations and saved-evidence
review. Tool observations are literal root transcriptions, not independent OS
command-line receipts; their separately reported wall metric is not substituted
for guard/caller monotonic readings. Independent source-only review preceded
both real phases; final saved-evidence review performs no scientific recompute.

Applicable Ruff, strict OpenSpec, local links/anchors, artifacts/member/source
pins, historical evidence, legacy isolation and diff are verified in the document
receipt. Existing qualified E18 sources remain byte-identical. No public runtime,
application tests, CI or dependencies change, so the full portable/live suite is
not repeated. Automation remains PAUSED. No native engine/resource content/SPICE,
new optimizer or trajectory execution occurred; the original E18.3 is not reopened.

## Next decision

The immediate refusal is now explained. A useful next design question is how to
generate a point with an explicit interior position/velocity reserve before
rounding while retaining the current final gates. A reserve and its scientific
meaning require a separately defined method, not a softened final check. Neither
such a method nor a new experiment is implemented or scheduled here. Attribution
between solver-model tolerance and mapping can be studied separately if needed;
this diagnosis alone does not choose that cause.
