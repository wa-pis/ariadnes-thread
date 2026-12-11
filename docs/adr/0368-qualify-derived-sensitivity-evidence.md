# 0368 — Qualify distinct derived sensitivity evidence

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted; implements ADR0367 without changing scientific gates
Implementation: complete; artificial qualification only, E22.8 remains reserved
Scope / milestone: M3; E22.7, no real-data numerical admission or experiment
Base revision: `39806ae700f76fe68fdc6f007a1b8e582362ccfa` plus exact qualified source/test hashes in the qualification record
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-derived-report-contract), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-derive-a-distinct-report-without-rewriting-retained-observations)
Supersedes / Superseded by: none; ADR0367 governs the method, original failures remain immutable

## Context and constraints

[ADR0367](0367-design-derived-sensitivity-report.md) specifies a separate corrected
report from retained observations and both failed audits. The user authorized its
implementation and artificial qualification, explicitly excluding E22.8 and real-data
numerical work. The native collector, diagnostic mathematics, independent numerical
checker, tolerance constants and historical evidence are unchanged.

## Options considered

- Reuse the qualified diagnostics/checker and maintained archive/watchdog helpers:
  selected, retaining separate report identity and a strict dual-capsule adapter.
- Edit old raw diagnostics or execute archived sources: rejected under ADR0367;
  neither is needed for the distinct report.

## Decision and rationale

The maintained private `derive-archive` and `audit-derived` modes run as two fresh
Python `-I -B` processes under `research_sensitivity_derived.run_episode(grant_path,
grant_sha256, output)`. A canonical JSON grant pins both capsule paths/hashes,
current source inventory and a single absolute output. The caller verifies its
hash/output, creates exclusive request/consumed claim, then admits sources and
runs derivation followed only conditionally by audit. Relocation, existing output,
completed/late phases and replay are refused; no recovery route is added.

The caller starts its monotonic clock and POSIX real timer before grant/source
reads or cold dispatch. The timer is clipped to each original phase deadline
through report/source/receipt readback and restored to the remaining original
episode deadline. Caps stay 60/60/150 s. This private caller requires the main
thread with no pre-existing real timer; it refuses unsupported use and restores
the previous handler. Process-group cleanup, post-return checks and late markers
remain authoritative; OS cleanup is not represented as preemptible.

`research_sensitivity_lineage` authenticates both closed inventories, source pins,
failed claims/receipts/stderr and the second request/dispatch/stdout/return joins.
The report contains only diagnostics, context/units/row identities, provenance and
all changed leaves; it serializes no repaired observations. Original source maps
stay distinct from the current producer/checker inventory.

The independent cold audit reconstructs original rows from the first capsule,
reauthenticates both failures and new receipts, verifies descriptors and the
changed-leaf entries, and calls the unchanged numerical analyzer with only an
in-memory diagnostics substitution. Shared generic traversal/unit labeling does
not import producer arithmetic; literal path/unit tests supplement it. Cold import
traces verify that producer mathematics is imported only by derivation, and that
neither new phase imports native/SPICE libraries.

## Evidence and verification

[Qualification](experiments/0368-qualification.json), [artificial evidence](experiments/0368-artificial-derived-evidence.zip),
[independent review](experiments/0368-independent-review.json) and
[required test log](experiments/0368-required-tests.log) identify the final source
and frozen checkout; [document checks](experiments/0368-document-verification.json)
verify links and protected history. Maintained [caller/report/audit](../../src/space_nav/research_sensitivity_derived.py)
and [lineage admission](../../src/space_nav/research_sensitivity_lineage.py) have
[cold-path tests](../../tests/test_research_sensitivity_derived.py) and
[lineage tests](../../tests/test_research_sensitivity_lineage.py). Full artificial52 data include populated history, cancellation,
two manufactured refusals, one corrected SI leaf and explicit null/reason changes.
An exact rational test oracle verifies the corrected span value. Both capsules and
the fake evaluator trace remain byte-identical; each new phase uses zero evaluations.

Verified checks: 208 targeted; 8483 portable /42 existing opt-in archive
skips; 413 live; Ruff and strict OpenSpec pass. Recorded cold artificial completion
intervals: 0.067135 s derivation, 0.067468 s independent audit, 0.140690 s at episode
receipt construction; guards additionally cover its fsync/readback.
These are artificial measurements, not real-report performance guarantees.

Independent review found and tests closed missing before-read/phase-readback
watchdogs, pre-start retry admission, boolean exit-code acceptance and inconsistent
receipt-clock joins. The first full run was deliberately interrupted before edits:
4757 portable passes/14 skips, no failures or live lane, frozen checkout unchanged.
Its log is retained separately; the final complete run qualifies the final sources.

Protected original capsules, history snapshots, 37 unresolved obligations, numerical
producer/checker/native sources and `moon_to_mars.py` remain unchanged. The required
live lane exercises existing SPICE regressions only. No real E22 archive numerical
admission/derivation/audit, new SPICE experiment, integration campaign or optimizer ran.

## Consequences and revisit conditions

E22.7 is qualified only for the maintained artificial path. E22.8 still needs a
separate explicit instruction with pinned real grant and fresh resource admission.
Neither historical audit is promoted; E22.3/E22.4 and M3/task3.9 remain incomplete.
Model adoption, target closure, physical accuracy and mission safety are not claimed.
Automation stays PAUSED. Revisit only for a demonstrated admission, arithmetic or
capacity failure, preserving old evidence and unchanged tolerances.
