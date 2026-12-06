# 0325 — Design diagnostics that survive a handled refusal

Date: 2026-12-06 (Europe/Samara)
Decision status: accepted as a diagnostic-retention design only
Implementation: not started; E17.5 and real execution deferred
Verification: static source/contract review and documentation checks only; no numerical test
Scope / milestone: E17.4, M3 archived research workflow; no public API or physical change
Base revision: `1ab3bd89025ac89ebb5cbf411a88fca462534fd0`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-retain-available-optimizer-evidence-on-a-handled-refusal), [complete design](../../openspec/changes/refine-physical-trajectory/design.md#retain-optimizer-diagnostics-through-a-handled-refusal-2026-12-06), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; extends future evidence behavior, preserves earlier sources/results

## Context and constraints

The user requests a design for retaining optimizer results, model and bounds even
on refusal, with no new calculations, SPICE or integration, followed by ADR,
OpenSpec, commit and push. [ADR0324](0324-retain-bounded-proposal-refusal.md)
consumed the only E17.3 attempt with `solver output outside declared box`.
The independent non-ready audit confirmed non-admission, not its numeric cause.
No returned z/model/bounds/solver metadata were saved, so neither the offending
coordinate/magnitude nor rounding versus another cause is established.

Static reading of the pinned proposal source shows prepare_model and the solver
return are local to propose; main catches an exception and creates a short new
no-proposal dictionary. This loses the already available evidence. The auditor
also attaches its raw proposal SHA only after successful arithmetic, losing that
binding on failure. These are observability gaps; they are not evidence that a
scientific bound should change or that another solve would succeed.

The [ADR0322](0322-design-one-bounded-command-trial.md) method, inputs, model
recipe, actual bounds, chart, solver configuration, physical profile and gates
remain fixed. Historical packets/source ZIPs are immutable. Current authority is
text/source/hash/documentation work only: no numerical reconstruction or even a
manufactured solve, scientific imports, physical-resource reads or native work.

## Options considered

- Keep error-only packets or rely on stdout: smallest code, but cannot explain
  a handled bound refusal or independently bind and inspect its actual operands.
- Reconstruct missing values after failure or rerun: would produce different
  evidence and require another scientific attempt; rejected as a retention fix.
- Checkpoints, sidecars, event journal or generic serializer framework: could
  address interrupted-process durability, but adds storage/guard complexity
  beyond the observed handled-exception gap; deferred.
- One in-memory diagnostic envelope, small known-return encoding and one final
  exclusive strict-JSON packet: selected. Reuse archived producer/auditor/adapter
  and existing guards without changing stack, public APIs or numerical policy.

## Decision and rationale

The linked OpenSpec design is the complete future contract. A new v2 research
packet retains independent copies of the model once prepared and exact A/b/lower/
upper/settings before the single dispatch. Capture the returned optimizer object
before all post-return checks, including deadline and finite/bounds validation.
Retain its actual supported keys, scalar types, shapes and exact floating words,
including x/fun/cost/optimality/active_mask/unbounded_sol/nit/status/message/success.
The outer pinned SciPy lsq_linear deletes internal BVLS initial_cost; do not
invent/recompute it. Missing preparation, exception without return, unsupported
values and incomplete capture retain stage/availability/reason, never fake data.
No candidate or other arithmetic is continued after the original core refusal
merely to complete diagnostics. Attempt and return counts remain separate.

Capture errors must not overwrite an existing core first_error. Keep secondary
capture/encoding/write errors separately; if the core would pass but mandatory
evidence is incomplete, refuse observability rather than admit a command.
Tagged nonfinite/signed-zero/malformed observations do not make those values
scientifically valid. Failed serialization/write retains the primary error and
separate I/O error in logs/receipts without claiming that a complete file exists.
Hard kill, OOM, unwritable storage and power loss can still prevent a packet;
this design explicitly offers no checkpoint/durability guarantee for those cases.

Add a diagnostic-only mode to the existing versioned independent stdlib auditor.
It binds raw bytes before parsing, preserves pins on failed audits, and reports
which saved-data model/argument/word/exact-bound checks are verified or unavailable.
It never runs a solver or grants ready/native admission. Diagnostic completeness,
a bound classification, solver success and mission admissibility remain distinct.
All ready/result/native consumers must bind the new schema/source identities;
historical v1 evidence is not rewritten or reused as a v2 admission receipt.

The unchanged60s proposal budget includes capture and final serialization; the
independent audit keeps60s. Original3objective/9arc/120s/180s/result-audit60s,
replay, .001/.25 and1000m/.01m/s physical gates remain. No automatic retry,
clipping, numerical margin, changed solver, candidate, force or profile follows.

## Consequences and revisit conditions

This should make a later handled refusal inspectable from the actual returned
values, without running science just to reproduce missing logs. It adds a small
versioned schema/consumer change and measurable capture overhead. Full captured
metadata is evidence, not proof of solver internals, convergence or physics.
Qualification must demonstrate bounded traversal, no mutable aliases, exact words,
first-error precedence, failure logging and unchanged valid-ready behavior.
If interrupted-process evidence later becomes a named requirement, revisit
checkpoint durability separately; do not silently add it or promise impossible
storage guarantees. Unsupported return structure must fail observability before
native admission rather than silently discard fields.

E17.4 ends with this design. Future E17.5 needs explicit implementation instruction
and complete manufactured-only qualification; no real solve is authorized here.
E17.3 remains consumed and cannot be retried under this record. Automation stays
PAUSED; no admissible command pair, physical accuracy, target closure or M3 pass
is claimed.

## Evidence and verification

Reviewed exact proposal.py/audit_trial.py source members in the immutable
[ADR0324 evidence](experiments/0324-bounded-command-trial-evidence.zip), the
[ADR0323 qualification](0323-qualify-bounded-command-trial.md), ADR0322/0324 and
local pinned SciPy1.17.1 lsq_linear.py/bvls.py text. No scientific modules were
imported and no saved numeric operands were reconstructed or evaluated.
[Independent design review](experiments/0325-design-review.json) and
[design verification](experiments/0325-design-verification.json) bind exact
source/draft hashes, WHEN/THEN scenarios, local links/anchors, protected history,
sole active change, legacy file, diff and strict OpenSpec checks. Implementation,
manufactured tests, optimizer/diagnostic audits and runtime tests are not run in
this documentation-only stage. All earlier evidence and production/test/CI/
dependency files remain unchanged.
