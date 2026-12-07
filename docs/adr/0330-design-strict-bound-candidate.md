# 0330 — Design an exactly bounded candidate

Date: 2026-12-07 (Europe/Samara)
Decision status: accepted as prospective design only
Implementation: not started; E17.10 deferred
Verification: source/retained-report review only; numerical qualification not run
Scope / milestone: E17.9 / M3 research candidate policy; public API/physics unchanged
Base revision: `20a81d6273bb83b410ec47d4bb365a604c98afff`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-construct-an-exactly-bounded-candidate-without-relaxed-acceptance), [complete design](../../openspec/changes/refine-physical-trajectory/design.md#exactly-bounded-candidate-construction-2026-12-07), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed episodes remain intact

## Context and constraints

The user requests a design to obtain a result strictly within the specified bounds,
without relaxed tolerances and without new calculations. [ADR0329](0329-retain-offline-refusal-diagnosis.md)
already records a new raw BVLS return just below its lower bound and an independent
diagnostic classification. We use that saved report as motivation; we do not
project its vector, recalculate its distance, reconstruct a model, evaluate a
candidate/prediction or repeat any solve/audit/physical work here.

“Strict” preserves the original closed bounds with exact inclusive comparisons;
the accepted region includes endpoints and gets no epsilon margin. Model/inputs,
BVLS/exact/tol1e-10/max_iter100 and .001/.25/1000 m/.01 m/s policies stay fixed.
The proposed raw-return handling is a real prospective change to candidate
generation; it must not be presented as unchanged scientific implementation.

## Options considered

| Option | Assessment |
| --- | --- |
| Continue refusing every outside raw word | Retains strictness but leaves the observed boundary obstacle unresolved |
| Widen bounds or accept an isclose margin | Rejected: weakens the requested final acceptance region |
| Change BVLS to TRF or add another solve | Deferred: changes numerical method and qualification; no solver choice alone substitutes for exact final checks |
| Project every finite outside coordinate | Bounded by construction, but can conceal a large solver discrepancy and expands candidate policy unnecessarily |
| Explicit projection of only immediate outward neighbors | Selected: narrow, auditable construction with exact endpoints, immutable raw evidence and full downstream validation |

## Decision and rationale

Adopt the prospective `adjacent-boundary-projection-v1` design. For each of six
finite raw binary64 coordinates, preserve in-box words; outside words may change
only when they exactly match the one-step outward nextafter word of the finite
stored bound. Copy that exact bound word. Any other outside coordinate refuses
the entire vector. No epsilon, ULP-distance subtraction, partial vector, iterative
nudge, fallback or second solve is allowed. The complete rule and zero-sign/
finite-extreme behavior are specified in the linked OpenSpec design.

This yields either an exactly bounded emitted vector or refusal. It does not
guarantee a ready/useful command and is not a theorem about BVLS rounding error.
Raw output remains raw, including any independently reported outside coordinate.
Capture raw fun/cost/optimality/active-mask fields as raw metadata; never attribute
them to the emitted vector. After construction, rederive actual rounded commands
and displacement, enforce all existing domain/word/envelope/mass/coast checks and
independently recompute the existing strict prediction. Any later failure stops.

Use new proposal-v3/audit-v3/trial-v3 envelopes, preserve raw diagnostics-v1 and
solver.z identity, and record a separate feasibility vector/actions/policy. Update
all connected ready/diagnostic/proposal/result/trial/caller consumers and fresh
source-contract pins in a later implementation, not just the first producer check.
The independent auditor derives bit-neighbor eligibility separately and uses exact
rational comparisons; it must not call the producer's policy helper. Existing
85+25 manufactured proofs cannot certify changed v3 semantics by identity alone.

### Primary references and limits of attribution

[Python's nextafter reference](https://docs.python.org/3.12/library/math.html#math.nextafter)
defines movement to neighboring representable values; we evaluate none here.
[SciPy1.17.1 source](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/lsq_linear.py)
and the pinned installed sources provide API/settings background. Their tolerance
and success fields are not our independent proof of stored-word feasibility.
The narrow projection rule and its conditional membership argument are this
project's prospective design, not a SciPy guarantee or an observed repair.

## Consequences and revisit conditions

The minimum implementation is one small policy operation plus connected versioned
consumers/manufactured checks, reusing guards, retained diagnostics, mapping,
prediction and installed dependencies. No new optimizer, workflow or physical
model is needed. The limited rule may still refuse, including at a later rounded
mapping or progress gate; revisit only with separately observed evidence and an
explicit policy change, never silent bound/tolerance relaxation.

E17.9 is documentation only. E17.10 implementation/manufactured qualification and
E17.11 actual fixed-input offline attempt remain separately instructed/approved
work. Original60 s guards and all future native/physical limits are retained;
no old grant is reused. Automation remains PAUSED. No command-pair, optimality,
convergence, physical accuracy, M3/mission closure or safety claim follows.

## Evidence and verification

[Source facts](experiments/0330-source-facts.json),
[independent exact-draft design review](experiments/0330-design-review.json) and
[documentation verification](experiments/0330-design-verification.json) retain
source/draft identities, alternatives, consumer seams, measurable scenarios,
local links/anchors, protected history, legacy, diff and strict OpenSpec.
No executable implementation, numerical test, raw-real projection, new candidate,
model/solver/prediction/audit arithmetic, scientific import, physical resource,
SPICE or integration is performed. Runtime tests are not rerun for this design.
