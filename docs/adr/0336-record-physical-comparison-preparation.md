# 0336 — Record preparation for the physical comparison

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted
Implementation: metadata-only preparation complete; E17.15 native trial not started
Verification: source/file identities and resource path metadata; no physical admission
Scope / milestone: M3; preparation under the existing E17.15 contract
Base revision: `8aa2e3f1d22a5296af6d41a5b59dc43870c7e260`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-the-admitted-saved-candidate-in-the-fixed-physical-model), [design](../../openspec/changes/refine-physical-trajectory/design.md#physical-comparison-preparation-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; ADR0335 and retained scientific evidence unchanged

## Context and constraints

The user resumed automation and asked to continue. [ADR0335](0335-design-admitted-candidate-comparison.md)
already defines the physical question: does the admitted fixed candidate improve
the propagated final state against two reproduced baselines? Its separate explicit
E17.15 execution boundary remains. Complete the concrete permitted preparation
without repeating design, qualification, prediction or proposal admission.

## Options considered

- Execute the physical comparison immediately: requires the separate instruction
  and fresh native/resource admission reserved by ADR0335.
- Prepare the existing launch paths and retained identities: select. This removes
  file-location uncertainty without a new adapter, solver or qualification stage.

## Decision and rationale

The [preparation ledger](experiments/0336-preparation.json) records exact future
staging paths and argv, authenticated archive/member identities and current path
observations. The [collector](experiments/0336-prepare-metadata.py.txt) uses standard
library metadata APIs only; no application or scientific imports occur.

| Observation at the base revision | Result and limit |
| --- | --- |
| Future staging cohort | All 36 retained identities match: 29 Python sources, two metadata files, three raw inputs, exact proposal and E17.13 audit. No native workbook is created. |
| Repository physical implementation | All 44 top-level package source identities match the retained prior context. |
| Scenario and reference | Both current file hashes match the frozen prior context. |
| Conda records | All four NumPy/SciPy/SpiceyPy/TudatPy record files match retained bytes. Distribution/interpreter metadata and independently cross-linked retained versions agree. |
| Physical resource candidate paths | All 13 kernel and two gravity-coefficient paths are regular, readable by the access check and have expected byte sizes. No content is read or hashed. |
| Future output root | `/private/tmp/ariadna-e1715-native` is absent at observation; not reserved or created. |

TudatPy has no discoverable Python distribution metadata here. An initial
administrative collection stopped on that lookup before producing a ledger;
the completed collector reports the absence and uses the byte-identical
authoritative Conda record for its version metadata only. No package is installed,
changed or imported. This is not a native interoperability check.

The 15 resource paths come from authenticated ADR0321 admission metadata; their
names, sizes and retained hashes are cross-linked with the fixed prior context.
They are historical candidate locations, not newly resolved native paths.
`pck00010.tpc` also supplies collision metadata and is counted once among the 13.
Expected hashes are recorded; current physical-resource hashes, kernel coverage,
resolver behavior and runtime/environment admission remain unverified. Size or
mtime agreement cannot replace those checks.

Keep the unchanged `watch.py -> probe.py -> trial.run` path, at most three
objectives/nine attempted arcs, shared physical 120 s/external native 180 s and
conditional offline result audit 60 s. The ledger contains native and audit argv;
none is dispatched. Exact proposal/E17.13 receipt bindings and all replay, mass,
word, progress, trade-off and closure gates remain as defined in ADR0335.

## Consequences and revisit conditions

This completes the useful metadata preparation, not E17.15. No further design or
blanket qualification is needed for an unchanged qualified path. After a separate
explicit E17.15 execution instruction, refresh Git/process/exclusive-output checks,
verify current resource contents and resolver/runtime/environment identities, and
admit fresh one-use native authority before the single trial. Any mismatch stops;
no resource replacement, scientific tolerance change or automatic retry follows.

Automation `ariadna-m3` is PAUSED at the required execution decision. The next
question is whether to run that one frozen physical comparison and its conditional
result audit under ADR0335. Source/runtime availability may change after this
observation, so the ledger is not a reusable launch permit.

## Evidence and verification

The [independent metadata review](experiments/0336-metadata-review.json) checks the
ledger, exact saved source/argv, resource identity joins, version cross-links and
limits without scientific execution. [Document verification](experiments/0336-document-verification.json)
records links/anchors, scoped diff/protected history, legacy file, administrative
Ruff and strict OpenSpec checks. Application tests and the unchanged 147-method
qualification are not rerun for this documentary stage.

Zero scientific/model/candidate/prediction/audit calculations, resource-content
reads, SPICE queries, native dispatches or integrations occurred. No actual
trajectory improvement, target closure, physical accuracy, M3 completion or mission
safety is established.
