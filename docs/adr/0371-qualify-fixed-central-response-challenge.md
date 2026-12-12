# 0371 — Qualify the fixed central response challenge

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within ADR0370
Implementation: E23.2 complete; artificial qualification only
Verification:119 targeted,8602 portable/42 existing archive skips,413 live; Ruff PASS
Scope / milestone: M3; no retained E23 execution or model adoption
Base revision: `0714cb82d583e29902215bd8470511ee563cb373` plus exact qualified new source/test hashes
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e23-fixed-central-model-challenge), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; ADR0370 governs the complete campaign

## Context and constraints

The user's six-hour grant authorizes [ADR0370](0370-validate-a-fixed-central-response-model.md)'s
bounded response-model challenge. This stage implements and qualifies the saved-only
path before using retained real operands. Physics, kernels, target, original B,
thresholds, old evidence and existing scientific source files remain unchanged.

## Options considered

- Another executable archived adapter chain: reject.
- Small maintained pure predictor, independent checker and closed-data entry:
  select, reusing existing JSON/ZIP/watchdog and chart facilities.

## Decision and implementation

[Predictor](../../src/space_nav/research_central_response.py) reconstructs all six
nominal/full-span chart columns using exact rational binary64 intermediates.
It evaluates every excluded response with actual parameter deltas, signed vector
and SI-block defects, both baseline cost reductions, zero/nonpositive reasons and
the unchanged exactdecimal0.001/0.25/nonregression/closure rules. No600-second
scaling, optimizer, column selection, extrapolation or model adoption occurs.

[Independent Decimal90 checker](../../src/space_nav/research_central_response_audit.py)
reconstructs from original operands, imports no E23 producer arithmetic, and checks
all fields/classifications under the original display tolerance. Exact squared
SI norms decide block gates; tiny nonzero responses are not classified as zero.

[Private maintained entry](../../src/space_nav/research_central_response_cli.py)
authenticates three closed capsule inventories, original/derived/mixed audit and
source/context/word/mass/command joins. It freezes six fitting columns and13
excluded rows, retaining the two mixed baselines. `run REQUEST OUTPUT` supervises
isolated `produce` and conditional `audit` commands with exclusive claims, source/
request/output identities, actual process exits and stdout/receipt/hash joins.
Failure evidence is retained; no recovery or retry route is added.

The qualified existing POSIX main-thread watchdog is active before request/source
reads, clipped to each phase through cleanup/readback/receipt finalization and
restored to the original remaining episode deadline. Parent receipts are read
back; lateness leaves veto evidence. Caps stay60/60/150s. Direct private phases
are subordinate to the authoritative run entry for the retained episode.

## Evidence and verification

[Qualification record](experiments/0371-qualification.json),
[closed source/test/check evidence](experiments/0371-qualification-evidence.zip),
[targeted log](experiments/0371-targeted-tests.log),
[full log](experiments/0371-required-tests.log) and
[independent source review](experiments/0371-independent-review.json) identify the
exact qualified files. The full command exits0 in880.013s; before/after
checkout, HEAD, diff and source/test hashes are identical. No checkout mutation or
staging occurs during the full suite.

119 final targeted tests cover affine/nonlinear/coupled/rounding/cancellation/zero/
tiny maps, exact policy boundaries, complete artificial capsule shapes, actual cold
producer/auditor/run paths, rehashed corruption, alias/mapping/source/receipt joins,
blocking reads, timeout/late veto and consumed output. The earlier111-test nominal
cohort is retained separately; source review then found the active before-read
watchdog and final receipt-readback gaps, repaired within this implementation.
No scientific experiment was consumed during that development.

8602 portable tests and413 existing live regressions pass;42 opt-in historical
archive checks remain skipped under the established policy. The live lane exercises
existing SPICE regressions, not a new E23 scientific campaign.
[Document verification](experiments/0371-document-verification.json) covers links,
protected historical obligations/evidence/code, diff and strict OpenSpec.

## Consequences and revisit conditions

This qualifies a retrospective comparison tool, not a model or trajectory.
E23.3 may now execute once after this qualified push and fresh canonical request,
source/input/resource admission, under the already granted six-hour budget ending
2026-12-12 18:05:31 Europe/Samara. No separate routine permission is required.
No retained E23 prediction, optimizer, new SPICE/integration experiment or candidate
ran in this stage. All previous failed outcomes stay failed; M3/task3.9, model
adoption, target closure, physical accuracy and mission safety remain open.
Old automation stays PAUSED; the current-chat campaign continues.
