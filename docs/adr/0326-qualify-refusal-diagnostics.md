# 0326 — Qualify diagnostics through a handled refusal

Date: 2026-12-06 (Europe/Samara)
Decision status: accepted for manufactured qualification only
Implementation: E17.5 archived v2 producer, independent auditor and consumers complete
Verification: 85 manufactured methods PASS; no real saved-data run
Scope / milestone: M3 archived research workflow, no public API or physical change
Base revision: `0aae8ea5a1d866438d8383a439e858e38ca4edc4`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-retain-available-optimizer-evidence-on-a-handled-refusal), [design](../../openspec/changes/refine-physical-trajectory/design.md#retain-optimizer-diagnostics-through-a-handled-refusal-2026-12-06), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier sources/results and consumed E17.3 remain immutable

## Context and constraints

The user authorizes E17.5 implementation and artificial diagnostic/audit checks,
ADR/OpenSpec, commit and push. Real saved-data calculation, SPICE and integration
are excluded. [ADR0325](0325-design-refusal-diagnostics.md) fixes the retention
contract after [ADR0324](0324-retain-bounded-proposal-refusal.md)'s consumed refusal.
That historical missing optimizer return is not recovered or recomputed here.

## Options considered and decision

Implement the selected one-envelope/final-output design in the versioned archived
workbook. Reuse its mathematical helpers and unchanged process guards. No runtime
package, public CLI, dependency, checkpoint, journal or optimizer framework changes
are needed. Error-only packets still lose the needed evidence; rerunning a real
solve to reconstruct missing data is outside this implementation.

The v2 producer captures independent model/actual A,b,lower,upper/settings copies
before one dispatch and the complete supported typed return before post-return
checks. Raw binary64 words preserve signed zero and nonfinite payloads as strict
JSON evidence. Fixed shapes and bounded text/key traversal record explicit
incompleteness without arbitrary repr, clipping or silent coercion. Core errors
remain primary; capture/encoding/write errors are separate. Core success cannot
become ready when mandatory diagnostics are incomplete or return values nonfinite.
Unsupported message objects are refused before any string conversion.

The independent stdlib diagnostic mode verifies provenance, captured model and
actual-argument agreement, typed words and exact inclusive per-coordinate bounds
from saved operands. Complete, partial and corrupt evidence stay distinct.
Ready packets must agree with their diagnostic snapshots; a diagnostics-only
receipt always denies proposal/native authority. Raw hashes are retained before
parsing and unavailable identities are explicit. The existing ready/result
checks and trial adapter bind v2 schemas, exact proposal audit mode and current
producer/auditor/trial source identities; historical v1 receipts cannot admit v2.

Mathematical functions and native evaluation remain unchanged; retained helpers
and guards preserve their byte identities. Original60s proposal/audit guards,
3objective/9arc/120s/180s limits, .001/.25 policy, replay and1000m/.01m/s physical
gates remain. Timing includes capture and serialization; a late saved packet is
not usable when its enclosing process/guard fails. No new real runner is delivered:
any future caller must check original guard completion and fresh admission before
using artifacts. Library or serialized ready status alone proves no process success.
Hard kill/OOM, unwritable storage or power loss can still prevent a saved packet;
logs/receipts report absence without a checkpoint durability claim.

## Evidence and verification

[Qualification result](experiments/0326-refusal-diagnostics-result.json) and
[immutable sources, fixtures, logs and reviews](experiments/0326-refusal-diagnostics-evidence.zip)
retain 85 methods in six groups (16+9+7+20+11+22), all original guard receipts,
full stdout/stderr/argv/cwd and24frozen Python sources plus unchanged provenance.
Pinned Conda Python3.12.14 runs the artificial entry under a blocker for actual
space_nav/TudatPy/SPICE imports; native entry tests inject fake objects only.
Installed SciPy is used only on fabricated affine/rank-deficient inputs.
No real input members are extracted and no physical-resource/kernel files read.

Checks cover capture before deadline/success/finite/bounds and later refusal,
exact and adjacent bound words, NaN/infinity/payload/signed zero, metadata/shape/
dtype/key/text limits, aliases/mutation, missing stages, core-versus-capture error
precedence, serialization/write/output exclusivity and shared timing. Independent
checks cover exact rational bounds, raw pins on failed/partial CLI paths, strict
JSON, corrupt/coordinated downgrades, ready/snapshot agreement, explicit unavailable
identities, diagnostics-only non-admission and v1/v2/mode/source rejection before
native imports. Previous valid-ready, coupled-duration/mass/replay and Decimal60
prediction/progress/physical-threshold checks pass on the v2 path.

Initial qualification-01 passed81methods. Independent source review then found
consistency cases those tests missed: coordinated completeness downgrades,
ready/snapshot disagreement and unavailable-stage dispositions, raw-identity
availability and exact proposal-receipt mode. These were fixed and covered before
qualification-02 passed85 methods. Final source review then found that unavailable
model evidence skipped structural validation of complete captured arguments.
Independent argument validation and its regression passed final qualification-03;
all three source freezes and earlier logs remain intact.
Prequalification review also tightened boolean/availability/stage checks and
unsupported message handling. No failed real experiment or scientific retry
occurred. Expected error text inside negative tests is not a guard failure.

[Documentation verification](experiments/0326-doc-verification.json) records links,
archive CRC/pins/reviews, protected history, legacy file, diff, applicable Ruff and
strict OpenSpec. Production/test/CI/dependency files and earlier ADR/evidence are
unchanged. The full affected manufactured suite ran; portable/live runtime pytest
was not rerun for this archived repair and the requested no-SPICE boundary remains.

## Consequences and next boundary

E17.5 now retains and independently checks the supported artificial refusal cases;
it proves no real bound-violation cause, solver optimum, physical accuracy, target
closure, admissible command pair, strict M3 or safety. No real saved-data proposal,
SPICE, propagation, candidate retry or new execution authorization follows.
E17.3 stays consumed. A later real attempt needs its own explicit instruction,
fresh input/source/context/resource/process admission, fixed limits and new output;
automation remains PAUSED. Revisit interrupted-process durability only for a named
requirement, separately from this handled-refusal contract.
