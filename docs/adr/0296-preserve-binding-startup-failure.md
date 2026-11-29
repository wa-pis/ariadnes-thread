# 0296 — Preserve the binding qualification startup failure

Date: 2026-11-29 (Europe/Samara)
Decision status: accepted (failure evidence and bounded software metadata correction)
Implementation / verification: six temporary native bindings source-reviewed; F18.26 qualification FAILED before tests; no native admission
Scope / milestone: M3, temporary artificial binding qualification
Measured base revision: 3570335f6613ad3ee389b2e8954157a16fc82fdd
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-actual-owner-readback-on-a-fixed-analytic-fixture)
Supersedes / Superseded by: none; continues [0295](0295-native-owner-enablement-design.md), preserving its unconsumed conditional native choice

## Context and constraints

The six temporary native bindings were implemented and reviewed. Seven reused
files and the original fixture/run/auditor remain unchanged. Source review fixed
known-ancestor selective access, exact ADR identity, direct proof guards, readonly
Git, descriptor/path streaming checks, nonbool review times and clear missing-proof
exceptions. No production source/tests/CI/dependencies changed.

The parent assembled the frozen invocation envelope incorrectly: it omitted
recipes_only_before_first_invocation=True and the path in source_review_pin.
The single authorized invocation raised KeyError on the first missing field in
setup(), before creating the artificial root, loading candidate modules, starting
unittest or reading the known-interpreter identity. The second missing field is
a source-confirmed next blocker, not an observed second runtime failure.

## Options considered

- Patch the consumed freeze and rerun0296: rejected; this rewrites the failed
  episode and hides a second invocation.
- Rebuild all18 sources or start the native packet anyway: rejected; source
  changes are unnecessary and successful qualification is absent.
- Preserve the failure, then use a fresh bounded metadata-only correction with
  exactly the same18 source bytes and12 not-yet-executed methods: selected.

## Decision and rationale

F18.26 remains incomplete. Preserve the original candidate freeze, stdout/stderr,
cleanup and external observation unchanged in [failure result](experiments/0296-native-binding-startup-failure.json)
and [evidence](experiments/0296-native-binding-startup-failure-evidence.zip).
The successful-qualification endpoints expected by the native reader remain
unwritten; failure review does not use a successful qualification proof role.
No actual native profile, namespace, admission or consumption exists.

The [F18.28 correction contract](experiments/0296-correct-startup-freeze-contract.json)
permits only fresh0297 metadata, a small guarded test-only shim and a reused
observer. The shim imports the exact old harness and changes only test ROOT and
ARTIFICIAL before main(); CANDIDATES and every native path/command remain fixed.
The new freeze must carry the missing flag and exact path/size/hash review pin;
validate the whole envelope before starting the child. Independently freeze and
review shim/wrapper/argv alongside the unchanged18 candidate pins. Preparation
including narrow independent review is <=600s, followed by at most one fresh
<=120s cold/durable artificial invocation,2MiB/64KiB, no native/SPICE/resources/
mount/integration. Do not replay the consumed0296 attempt or old successful
campaigns. Record actual new checkout revision separately from historical BASE
inside the unchanged artificial harness.

This is an ordinary reversible software metadata repair within the user's0295
permission, not a new scientific decision. A future successful correction may
publish the reserved qualification endpoint for this unchanged cohort, explicitly
linking both failed0296 and corrected0297 evidence. It must not overwrite this
failure or claim the original attempt passed. Only afterward may committed proof
and fresh actual independent admission consume the separately authorized F18.27.

## Evidence and verification

Source closure1179.630453s; actual post-closure-receipt fsync observation
1179.630589667242s<1800. The one artificial invocation failed: outer exit2,
child exit1, actual external post-fsync0.16317587532103062s<120. Terminal snapshot
37files/356370B includes619B stderr; later failure-audit/publication metadata is
separate. Zero unittest methods began; zero native outcomes/arcs/worker calls,
scientific resource reads, explicit executable-identity test reads or mounts.
All18 frozen sources remain byte-identical; independent saved-failure audit checks
these facts. Its PASS concerns evidence accuracy, not qualification.

[Documentary verification](experiments/0296-doc-verification.json) checks protected
history, artifact pins, local links, diff and strict OpenSpec. Runtime/full-suite/
live/Ruff were not repeated because repository executable/test/dependency bytes
are unchanged. Scratch candidate code is retained as unqualified failed-episode
evidence, not installed or exposed as a working API.

## Consequences and revisit conditions

Continue standing automation only with the bounded F18.28 correction; no user
participation is needed for these two metadata fields. Pause if a genuinely new
decision/access or consumed native failure arises. Native CLI/OS sandbox/resources,
lifecycle/carry/concurrency/general ABI-FP, physicalF0/strictM3, an admissible command
pair,99-percent probability and mission safety remain unqualified. No new mission
search, optimizer, ML, UI or later milestone follows from this failed check.
