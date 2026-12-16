# 0405 — Retain partial precision and complete the observations

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted within unchanged-problem recovery authority
Implementation / verification: original failed invocation preserved; remaining observations independently verified; scientific noncontraction
Scope / milestone: M3; continuation of the single ADR0404 fixed-return precision question
Measured source revision: `d77acc637575b443b10c2354e1c92467f0ea7f3f`, clean frozen dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Follows: [ADR0404](0404-qualify-fixed-point-integration-precision.md); no historical result or scientific gate is superseded

## Retained negative result

[Outcome](experiments/0405-partial-precision-outcome.json) and
[exact evidence](experiments/0405-partial-precision-evidence.zip) retain the first
actual explicit-profile invocation. The child exits2; owner elapsed18.461293042s,
producer elapsed16.819626792s. One P0 native evaluation completes all three arcs,
then the consumer fails with:

`ValueError: precision campaign actual completed arc/coverage/environment inventory`

The native row says completed, with one control attempt and three attempted/
completed arcs. P1/P2 never execute. The maintained partial audit passes integrity
with `passed=true, complete=false`; this is not a successful campaign. Checkout,
request and final protected resources remain verified; no runtime source changed.
Owner `first_error=null` describes its successful supervision, while producer and
completion retain the consumer exception and overall `passed=false`.

The consumer compared tuple-valued native environment inventory with the saved
JSON list representation using raw Python equality. Its failure snapshot then
replaced the `collision_resource.surfaces` and SRP `occulting_bodies` tuples with
`unsupported_type: tuple` markers. This loses those metadata values; it does not
show a native propagation, force, boundary-state or mass failure. The original
result remains failed, `p0_parity=false`, with no convergence decision. Saved-only
review must authenticate P0's retained numerical operands before their reuse;
no live P0 reconstruction or replay is permitted.

Independent saved-only reproduction passes four checks: native-shaped tuples
reproduce the same consumer error, canonical JSON passes the unchanged validator,
a changed scientific environment still fails, and lossy tuple snapshots are
confirmed. These checks use zero science imports/native/SPICE calls and do not
qualify the external observer or the remaining observations. Exact reproduction
source and receipt are retained with the evidence.

The separately retained saved-only import review passes16,621 recorded checks,
including exact four-state/mass/settings equality with archived tighter data,
q/controls/delivered-phase/epoch/mass-ledger identities and source/resource/frozen
provenance. Many checks are stable-file hash leaves, not independent physics
experiments. It declares numerical P0 importable with zero new native calls,
original process failed and inventory snapshot incomplete. This is not a
completed P0 producer parity or convergence flag; those remain false.

## Options and decision

Do not replay the five-observation entry or overwrite the failed attempt. A new
maintained resume protocol plus production formatter changes would enlarge the
repair and require its own production qualification. Instead use the unchanged,
already-qualified `prepare_precision_trial` API through a thin external observer,
as for the earlier API-level existing-profile comparison. Keep the published72
runtime hashes and qualification receipt exact; no duplicate dynamics, function
cloning, global monkeypatch or production source modification is needed.

The observer uses existing campaign admission, profile registry and native
factory. Before the unchanged maintained row validator, convert each new native
row by finite canonical JSON roundtrip so tuple/list representation is normalized
without dropping values. Save that lossless canonical row and its exact words,
settings, epochs, environment/coverage, counters, state/mass and first failure.
This changes observation/serialization at the outer boundary, not the physical
model, integration recipes or native API.

## Saved P0 import and four remaining observations

Authenticate the original request, source/qualification pins, owner/child
completion, partial audit, three-record chain, input/plan and completed P0 row.
Independently verify exact returned q/controls/delivered phase, P0 settings,
four boundary states/masses/epochs and equality with the archived existing-
tighter numerical baseline. Bind this saved-only proof and the imported operand
to the original row hash. If any numerical or provenance prerequisite fails,
stop; do not generate a replacement P0.

Import P0 as a clearly labelled saved numerical comparison operand with zero
new native calls. Preserve the old row and its two lossy inventory markers;
never fabricate those missing values or label them newly observed. Available
metadata and source/resource receipts remain checkable. Keep imported work
(one evaluation/three arcs) distinct from fresh work; importing is not a new
native completion or a repair of the original failure/parity flag.

After observer qualification, run only P1 and its fresh-environment repeat,
then P2 and its repeat: four new evaluations/twelve arcs if all complete. Use
the identical returned q/controls/phase and unchanged shared three-arc engine.
P3 remains unqualified and must not run. No optimizer, initializer, P0 replay,
physical change, gate relaxation, automatic failed retry or research quota.
Stop and preserve every partial, native, integrity or repeat failure.

Compute d0(P0,P1) from imported P0 and fresh P1, and d1(P1,P2) from the fresh
observations. The unchanged all-four10m/0.0001m/s/1e-6kg gates apply to d1;
previously above-gate d0 groups must strictly decrease and within-gate groups
stay within gate. Require exact P1/P2 state/mass/epoch repeats. A saved-only
independent reviewer must verify inputs/settings/source/resources/frozen state,
all four boundaries, attempts/arc/mass/event ledgers, import accounting and the
original contraction/refusal rules before any consistency claim.

## Qualification and completion criterion

Before fresh native work, qualify the actual cold external observer with
independent artificial data using the same evaluator boundary. Exercise native-
shaped nested tuples, lossless snapshots, exact P0 import and zero imported
native calls, exactly the remaining P1/P2 roles, success/noncontraction/qualified-
floor outcomes, source/phase/settings/row tampering, partial counters and first
failures. Bind the independent saved-only checker and exact observer source.
Authenticate the actual saved P0 domain without SPICE/integration/optimizer.

The production source remains byte-for-byte identical to its published full
qualification (10349 portable/42 existing skips/434 live, Ruff/strict). Artificial
observer checks qualify orchestration only; they do not establish production
implementation, P3 eligibility or scientific success. A changed production
source would require a separately qualified identity before dispatch.

Commit/push this negative result and prospective decision before actual remaining
observations. Publish observer qualification before its use, then retain the
first complete/partial continuation outcome in this same ADR with new immutable
artifacts. Do not start a new ADR per wrapper or observation. The completion
criterion is the original fixed-point consistency question or an honest partial/
scientific stop, not successful process exit alone.

## Verified external observation qualification

[Qualification](experiments/0405-observer-qualification.json) and
[exact evidence](experiments/0405-observer-qualification-evidence.zip) retain
19 actual cold/static cases PASS14.79s and Ruff PASS. This covers nested tuple
canonicalization, numerical import with zero new native calls, four remaining
roles, independent Fraction decisions, scientific stops, failed/refused/tampered
and partial outcomes. Saved retained P0 admission/import uses no scientific
imports or native propagation. Observer/reviewer/tests are pinned individually;
the earlier38 Ruff formatting diagnostics and preformat reviewer are preserved.

All72 production runtime sources remain identical to ADR0404 qualification.
The successful10349portable/434live full suite is not rerun for this external
orchestration/evidence stage. There is no new production qualification, P3
eligibility or scientific convergence claim. E29.31 is complete; E29.32's four
remaining observations follow qualified commit/push and fresh pinned admission.

## Completed remaining observations: noncontraction

[New outcome](experiments/0405-remaining-precision-outcome.json) and
[exact evidence](experiments/0405-remaining-precision-evidence.zip) retain the
once-only API observation on clean frozenc14833641e73e5ca1c30e398ec9510226121066b.
Owner exits0 in303.840507666s; producer302.512377959s; first_error null. Four fresh
evaluations/twelve arcs complete; saved P0 import consumes zero native work.
Original1evaluation/3arcs and its failed process remain separately accounted.
P1 and P2 repeat exactly. The qualified independent saved audit passes complete;
a separate8996-check review verifies exact Fraction comparisons, metadata,
117protected paths/2285checkout members and frozen source/resource identities.
Many checks are hash leaves, not8996 independent physics experiments.

| Boundary | d0 P0-P1 position (m) | d0 velocity (m/s) | d1 P1-P2 position (m) | d1 velocity (m/s) |
| --- | ---: | ---: | ---: | ---: |
| Departure ignition | 0 | 0 | 0 | 0 |
| Departure cutoff | 0.002119434 | 0.000001058378 | 0.012576198 | 0.000005232422 |
| Arrival ignition | 75.990121021 | 0.003548831827 | 178.480095774 | 0.008374748452 |
| Arrival cutoff | 81.520270390 | 0.001969708711 | 191.922975184 | 0.004949547217 |

All mass differences pass the unchanged1e-6kg gate, but coast/arrival position
and velocity fail10m/0.0001m/s and increase. Terminal `noncontraction` and
`point_consistency_established=false` are the scientific result; process success
and exact repeatability do not establish numerical agreement. P2 actual delivered-
phase target miss is7353487.59848059m/20.463657263821823m/s; dry-mass margin is
0.0020467714550136407kg. Each P1 checks20717 samples and each P2 checks58139;
these include repeats and do not establish continuous safety.

The larger departure-cutoff discrepancy precedes amplified later differences,
but these observations do not uniquely identify a causal arc or prove roundoff
as the sole cause. Further unchanged tolerance tightening is unjustified; P3
stays unqualified. A source-backed constant inertial translation per arc is the
next numerical hypothesis, requiring its own prospective design and native
coordinate/force/output qualification before use. Physical forces, commands,
vehicle, epochs, target and scientific gates must remain fixed; no fitting until
a reliable forward response exists. No physical/global infeasibility is proved.

Both failed original P0 receipts and its missing tuple arrays remain unchanged.
E29.32 completes the fixed-point question without relabelling that process.
The earlier separate reviewer wire-field lookup failure and corrected script/log
are preserved in the new evidence; no scientific replay followed that read error.
This is an evidence-only update:72 runtime/sevenSciPy/15resources/fourConda
identities remain exact. Full tests are not repeated for unchanged production
code; artifact integrity, independent facts, local links/diff/strict are checked.

## Consequences and limitations

The earlier nominal/tighter disagreement remains failed. The complete native P0
work is retained without replay, while its consumer failure and incomplete
inventory snapshot stay visible. Numerical agreement would establish consistency
only at this fixed point, not true physical accuracy, derivatives, target closure,
nonlinear feasibility or continuous safety. Original1000m/0.01m/s closure gates,
all physical inputs and all science/model/safety flags remain unchanged/false.
M3/task3.9 remain open; automation remains PAUSED. No native work is performed by
this negative-result/prospective recovery documentation stage.
