# 0340 — Retain the joint-progress proposal refusal

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted as negative experimental evidence
Execution: E18.3 consumed once; stopped before proposal audit or physical propagation
Verification: independent saved-evidence/source/receipt review PASS; no scientific admission
Scope / milestone: M3; fixed E18 local command proposal
Base revision: `942afab8e2a2a86b81320e4088261e5d5af6d4fd`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-seek-joint-terminal-progress-without-a-positionvelocity-trade-off), [recipe and outcome](../../openspec/changes/refine-physical-trajectory/design.md#joint-terminal-progress-real-attempt-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; preserves ADR0338/0339 and all earlier outcomes

## Context and constraints

The user instructed “включай автоматизацию и делай исследования”. The disclosed
scope was one conditional E18.3 under [ADR0338](0338-design-joint-terminal-progress.md)
and the qualified [ADR0339](0339-qualify-joint-terminal-progress.md) cohort. Automation
ariadna-m3 was enabled every five minutes with foreground ownership and stop after
any terminal outcome or required user decision. No scheduler duplicate occurred.
The original model, four input roles, six-variable chart, box, physics, scales,
tolerances and one-use budgets were retained; zero source changes to the qualified
scientific cohort were made. Successful generation would have permitted one
independent proposal audit, then conditional fresh physical admission, a three-row
trial and result audit, without another permission step within that grant.

## Options considered, decision and rationale

Execute the qualified method once, retain either result, and stop on refusal.
Do not substitute optimizer success for final admission, relax a constraint,
retry from its returned point or propagate an unadmitted command. This outcome
consumes E18.3; its conditional later phases were not reached. Automation is PAUSED.

## Observations

The one installed SLSQP call returned status0/success=true, “Optimization terminated
successfully”, nit/nfev/njev=10/10/10. Saved normalized fun is
0.49996791415284053. Model, exact solve input and optimizer diagnostics are complete;
dispatch_attempts=returns=1, stage=returned. Box construction reports identity,
with no adjacent-boundary projection. The producer then returned status=no-proposal,
first_error=`ValueError: no predicted-improving proposal`.

Source inspection locates this refusal after candidate/domain/novelty checks, at
the combined final prediction gate: unnormalized half-squared-residual decrease
must exceed0.001 AND the position block must not increase AND the velocity block
must not increase, evaluated at the actual rounded command displacement. **The
packet does not retain the candidate or prediction subrecord on this path. Which
subcondition failed remains unknown.** The normalized solver fun is not that final
acceptance calculation. No new reconstruction, norm calculation, numerical auditor
or solver call was performed to infer the missing subcondition. In particular,
neither insufficient total gain nor a specific worsening block is established.

The 60s guard returned exit1/no timeout in0.4334275840083137s; caller completion
readback was0.4562810420175083s. The guard records the child's nonzero exit as
CalledProcessError; this is retained, not relabeled a clean exit. Parent first_error
is null, the returned/stored receipt agrees, the child group is absent, raw packet
matches child stdout, source/input pins remain fixed, and eligible_to_advance=false.
Both child and outer stderr are empty. No proposal-audit, native or result-audit
claim/output exists. Zero physical preflights, SPICE queries, objectives or arcs.

## Evidence and verification

[Result summary](experiments/0340-joint-progress-attempt-result.json),
[immutable evidence capsule](experiments/0340-joint-progress-attempt-evidence.zip)
and [document verification](experiments/0340-document-verification.json) retain the
39 staged identities, authority/preparation, exact launch argv/one-use claim,
raw proposal, full stdout/stderr, guard/parent/completion, literal root-tool
observation, administrative sources and independent reviews. The independent
saved review checks bytes, counts, source failure semantics and noncontinuation;
it is not a scientific proposal-mode audit or independent prediction calculation.

An initial administrative preparation falsely matched another project's pytest
because its process-name filter was global. Before any scientific dispatch, a
scoped working-directory check and16 manufactured administrative predicate checks
passed. A metadata-only resume verified the same39 existing bytes; no restaging,
scientific retry or budget reset occurred. The original source, safe failure
record and revised admission remain in the capsule; the original full traceback
is retained in chat tool history, with other-project shell content omitted from
this repository export. A fresh scoped process check found no competing work.
Independent final source admission preceded the sole producer launch. A source-only
physical-preflight recipe was reviewed but never executed and grants no readiness.

The root-tool observation is a transcription, not an independently captured OS
command-line receipt; its separately reported wall time is not substituted for
guard/caller monotonic readings. Group absence and receipts are observed process
facts, not proof about every possible OS cleanup failure. Existing qualified
170-method manufactured checks are reused by unchanged source identity; no repeat
full application or live suite is needed for evidence-only repository changes.
Applicable Ruff, strict OpenSpec, artifact/pin/manifest, links/anchors, diff,
protected historical/source/legacy checks and current automation status are verified
in the document receipt. No public runtime, tests, CI or dependencies change.

## Consequences and next boundary

This establishes that this single local constrained solve did not emit an admitted
proposal. It proves neither infeasibility of the box nor physical trajectory
accuracy, mission success, target closure or M3 completion. The previous measured
trade-off remains unchanged. A useful next decision is whether to authorize a
minimal offline reconstruction of the final rounded candidate and the three
prediction predicates from these saved operands, with an independent check and no
new optimizer, SPICE or propagation. That reconstruction and any new scientific
method/experiment are not performed or automatically scheduled here.
