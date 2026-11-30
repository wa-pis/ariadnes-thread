# 0301 — Bind diagnostic wrappers to a fresh native cohort

Date: 2026-11-30 (Europe/Samara)
Decision status: accepted (design only, requested by the user)
Implementation: not started; source/design review only, no binding qualification or native authority
Scope / milestone: M3, F18.31; proposed F18.32 artificial implementation
Base revision: 28b1222391fe638cf973d21bee10a561e9a71f24
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-actual-owner-readback-on-a-fixed-analytic-fixture)
Supersedes / Superseded by: none; extends [0300](0300-retain-bounded-launch-diagnostics.md), preserving [0298](0298-preserve-full-owner-native-failure.md) and its consumed authority

## Context and constraints

ADR0300 qualified three diagnostic replacements on artificial inputs, not their
connection to the complete native cohort. The frozen0296 cohort contains18files:
eight controls, a separate dispatch gate, four operators, their pin manifest,
a fixture builder, a runtime mapping and two unadmitted templates. Root literals,
source pins and proof/choice identities occur in several of these files. Replacing
only three files would leave inconsistent or stale admission checks.

The original0295 choice is consumed. Its historical NOT_STARTED field is not
current authorization. F18.27 failed with inner progress/counters UNKNOWN; it has
not been completed by the artificial checks. No physical trajectory conclusion
follows from this synthetic owner fixture.

Source inspection also confirms an open storage issue: launch accounting reserves
initial usage and its own output, while a descendant can independently grow the
inner tree. A final total-size refusal detects excess after writing; it does not
establish a prospective global2MiB bound. This design does not call that gap fixed.

## Options considered

- Replace three files in the old root: reject; stale hashes/proof and consumed
  authority would remain, and the original evidence would be changed.
- Build another controller or loosen budgets: reject; existing wrappers and
  accounting are the relevant seams, with no evidence supporting larger limits.
- Create one fresh versioned cohort, explicitly separate software qualification
  from future user authorization, and qualify only changed connections: selected.

## Decision and rationale

The [design contract](experiments/0301-native-binding-design.json) is the exact
inventory/field map, reserved endpoints, dependency order and acceptance list.
No candidate is changed or created by this decision. Future source preparation
uses `/private/tmp/ariadna-f18-0302/candidates`; artificial work uses its distinct
`artificial` sibling. Reserve `/private/tmp/ariadna-f18-full-owner-v2` and its
`-postpacket` sibling for a separately authorized actual episode. These roots
must be absent and non-aliased before creation; never fall back to old roots.

| Files within the existing18roles | Necessary future change |
| --- | --- |
| `launch-once.py`, `run-once.py`, `invoke-once.py` | Start from the exact0300 versions; preserve stderr/first-error/UNKNOWN logic and strict native success predicate; rebind paths/pins only where necessary. |
| `admission.py`, `prepare-actual.py`, `review-actual.py`, `dispatch-once.py` | Rebind actual/artificial roots, stage, operator directory, proof reader/pins and every duplicated equality guard; separate software proof and native choice checks. |
| `native-entry.py`, `check-preservation.py`, `supervisor-adapter.py`, `native.sandbox` | Rebind root/stage/dependent source pins where present. Change only the sandbox's exact execution writepath; preserve network denial and existing environment read denial. |
| `profile-template.json`, `decision-template.json`, `operator-pins.json` | Derive current active hashes/paths after source freeze. Templates remain NOT_ADMITTED; unresolved base/choice/clock values are never accepted runtime proof. |
| `harness-fixtures.py`, `test-operator-wiring.py` | Rebind artificial namespace and changed proof fixtures; exercise connected positive/refusal cases with explicit fake full cohorts. |
| `call-once.py`, `runtime-contract.json` | Reuse unchanged. The mapping retains exact53source/10native/11resources/25ledger/86history identities; unexpected source dependencies require a recorded scope correction. |

The eighteen names remain unchanged; eight active controls plus the separate gate
and four operators retain their roles. Repository fixture/runner/auditor, original
private interpreter/environment/native argv, resources, oracle and scientific
thresholds stay fixed. Historical mappings/pins remain provenance; regenerate
active profile/control/operator references, never rewrite the historical records.

### Cycle-free proof and separate authority

The current v1 proof validator couples software qualification to the consumed
choice. Use a minimal v2 of that existing result contract, not a new controller:
exact18candidate pins, archive identity and separate source/saved-review roles,
`native_authority=false`, plus pinned0296/0300 ancestry. Remove the software proof's
dependency on future native choice bytes; old v1 proof cannot admit new sources.

Freeze the unchanged runtime mapping first, then the preparation proof reader
without its own hash or its qualification-result/archive hash embedded in source.
Pin that reader in admission; pin admission in dependent entry/gate/reviewer.
Freeze remaining sources, derive operator pins and templates, then qualify and
publish the external result/archive. A discovered source-hash dependency cycle
blocks completion; it is not solved by bypassing a pin check.

Reserve `0302-native-diagnostic-binding-qualification.json` and
`0302-native-diagnostic-binding-evidence.zip` under `docs/adr/experiments/` for the
software proof. The distinct `0302-native-diagnostic-user-choice.json` endpoint
remains absent until a later explicit user decision. That committed choice must
identify the exact qualified result/archive, fresh root and execution stage;
actual independent readback freezes its bytes into the preflight/decision. Do not
embed a future choice hash into already-qualified code, copy0295's literal reply,
or accept its stale NOT_STARTED value. Missing, fixture, stale, consumed or
wrong-root/proof authorization fails before actual root creation, mount, payload
reads or dispatch. Software qualification never supplies native authority.

### Budgets and qualification boundary

Retain original strict preflight<600s from before all actual preparation; packet60s,
producer45s, audit10s complete by55s, final reserve5s, failure-only65s. Keep outer
logs2048bytes plus inner63488bytes, combined65536bytes, all evidence2097152bytes;
all four outer log paths share one allowance. Structured data, inner files,
stdout/stderr, receipts and pending/finalization records count toward the total.
Keep8outcomes/2arcs,3factory attempts/2integration attempts/8visitor calls,
100000precharged acceleration callbacks and1mm/1micrometre-per-second/1e-9kg gates.

For F18.32, use the existing writer/controller counters to derive disjoint worst
case inner/outer structured allotments plus terminal/cleanup reserve within2MiB.
Test enforcement with full-volume artificial concurrent inner growth, exact-bound
and one-byte-over cases. Peak/storage enforcement and retained-size checks have
different meanings. A terminal scan alone is insufficient. If existing mechanisms
cannot guarantee the prospective bound, retain NOT_QUALIFIED and stop for a scoped
repair; no native admission or silent budget increase follows.

Proposed implementation/source review remains bounded by1800s; one focused cold
artificial invocation, including external post-fsync observation, by120s. Include
changed-source pin refusals, old proof/root/choice rejection, fresh-root/once and
original-clock tests, first-error precedence through cleanup, malformed-result
UNKNOWN, exact8/2 predicate and storage boundary tests. Retain independent frozen
source and saved-evidence reviews. Do not repeat the successful26diagnostic cases,
12old binding methods or earlier full campaigns merely because paths changed.
Changed behavior still needs its own focused coverage. If repository executable,
test or dependency files change, focused tests, frozen portable/live `make test`
and Ruff apply; temporary-only qualification needs its focused checks and docs.

## Consequences and revisit conditions

This provides a bounded implementation target and exposes the remaining storage
guarantee. It is not a native retry authorization. A future actual episode needs
committed full-cohort qualification, a separate fresh explicit choice, independent
actual admission with all original gates, and a single consumed attempt. Any new
source edit invalidates its qualification; any failed run is retained separately.

Automation remains PAUSED. F18.27/native qualification, physicalF0/strictM3, an
admissible command pair,99percent and mission safety remain open. No new search,
M4–M6, ML or UI qualification is included. Revisit only on focused qualification
evidence or an explicitly recorded change to this contract.

## Evidence and verification

[Source evidence](experiments/0301-native-binding-design-evidence.zip) retains
21selected source files, exact archive/member pins, this draft, the bounded source
scope, design contract and independent read-only review. All18old files and the
three0300 replacements are byte-identical to their committed archives. The source
phase uses the original600s clock including review and durable closure; publication
checks follow separately. The [documentary check](experiments/0301-doc-verification.json)
records pins, protected history, local links/anchors, diff and strict OpenSpec.

No tests, native imports/executions, SPICE queries, integration, mounts or resource
payload reads were performed. Runtime/tests/CI/dependencies remain unchanged; the
portable/live suites and Ruff were not rerun for this design-only change.
