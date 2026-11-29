# 0298 — Preserve the consumed full-owner native failure

Date: 2026-11-29 (Europe/Samara)
Decision status: accepted (failure accounting and required stop only)
Implementation / verification: F18.27 FAILED; native qualification remains incomplete; F18.27a evidence preservation complete
Scope / milestone: M3, one conditionally authorized synthetic owner episode
Measured base revision: 0464da7fb88c5cdb8f035c9579a03f81164c31e1
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-actual-owner-readback-on-a-fixed-analytic-fixture)
Supersedes / Superseded by: none; preserves [0295](0295-native-owner-enablement-design.md) choice and [0297](0297-qualify-corrected-binding-startup.md) artificial qualification

## Context and constraints

After committed artificial qualification, exactly one actual prepare and one
independent qualified reviewer CLI completed. The read-only admission checked the
fixed53source/10native/11resource/25ledger/86history/8control cohorts. An observed
successful reviewer return was separately saved after its pending receipt; no
pending receipt was rewritten. Both the original preflight clock and an earlier
forensic preparation clock were below600s before the one invoke. No controls,
scientific inputs, kernel identities, oracle or tolerances changed.

The conditional0295 choice is now CONSUMED: the explicit marker says
consumed-before-native-entry. The launch did not produce a completed packet.
Its earliest retained failure is RunError: streamed log byte cap. Producer stdout
and retained stderr are both empty. The enclosing operator then tried to parse
empty producer JSON and reported JSONDecodeError. That is a secondary reporting
failure; the records do not establish the rejected raw stream's contents/size
or the number of inner native calls, callbacks, outcomes or analytic arcs.
Those counts remain UNKNOWN, not zero. No independent numerical audit exists.

## Options considered

- Retry the consumed native root, raise a cap or infer success from admission:
  rejected; the accepted once-only contract forbids these steps.
- Label this a numerical/oracle failure or assert zero inner calls: rejected;
  the required producer/audit evidence is absent.
- Preserve the failed episode, independently check saved evidence, pause the
  scheduler and request the next bounded investigation decision: selected.

## Decision and rationale

Keep the actual root, postpacket records, pending receipts and all earlier
qualification/failure evidence immutable. Record this episode separately; it
cannot complete F18.27 or physical validation. Automation ariadna-m3 was set to
PAUSED immediately after the consumed failure was confirmed, as required by
ADR0295: “A consumed native failure does not authorize retry.” No second invoke,
additional native auditor, SPICE request or trajectory integration was started.

The safe proposed next scope is only inspection of saved records and frozen
launcher source, to distinguish the log-cap refusal from its empty-JSON reporting
consequence. This ADR does not authorize that next experiment or a native retry.
A new scoped decision is needed before resuming the standing automation.

## Evidence and verification

- [Failed result](experiments/0298-full-owner-native-failure.json) and
  [immutable evidence](experiments/0298-full-owner-native-failure-evidence.zip)
  retain actual native, postpacket and external scope/tool/review records.
- Original preflight at packet start106.878801791929s<600;
  earlier forensic clock142.666807957925s<600.
  Failed launch receipt after fsync1.251197417267s<60.
  These observations account for a failed episode, not successful time/oracle gates.
- Known-group cleanup PASS with no remaining recorded groups/errors; postpins
 53/10/25/8 and11resources PASS, read-only observation retained, image detached.
  Operational preservation compared71459paths/1646916124B, manifest equal,
  differences empty. Unknown unrecorded internal state is not upgraded to proof.
- Independent saved-only failure review concerns accuracy/preservation and does
  not issue a successful native-qualification proof role.
- [Documentary verification](experiments/0298-doc-verification.json) checks prior
  history, artifact pins, local links, diff and strict OpenSpec. Repository runtime,
  tests, CI and dependencies were unchanged; fullsuite/live/Ruff were not repeated.

## Consequences and revisit conditions

F18.27 remains incomplete and the0295 choice cannot be reused. Original independent
0/1000s/eight-outcome/two-arc qualification, lifecycle/carry/concurrency/generalABI-FP,
physical clocks/forces/endpoint bounds/F0/strictM3, an admissible command pair,
99-percent probability and mission safety remain open. No mission search, optimizer,
ML, UI, later milestone, altered cap or new native authority follows from this
failed episode. Await the user's next bounded investigation decision.
