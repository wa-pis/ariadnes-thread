# 0297 — Qualify unchanged bindings after startup correction

Date: 2026-11-29 (Europe/Samara)
Decision status: accepted
Implementation / verification: F18.28 PASS; F18.26 artificial qualification complete through this separate correction; F18.27 not started
Scope / milestone: M3, temporary artificial binding qualification only
Actual launch checkout: 91b66cfafe9bb589bc7778aed40909cef4ce15c0
Historical source/harness BASE: 3570335f6613ad3ee389b2e8954157a16fc82fdd (unchanged fixture contract, not the corrected launch checkout)
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-actual-owner-readback-on-a-fixed-analytic-fixture)
Supersedes / Superseded by: none; completes the bounded correction in [0296](0296-preserve-binding-startup-failure.md); preserves that failed episode unchanged

## Context and constraints

The single original0296 attempt failed before any unittest method because its
parent freeze omitted two required metadata fields. Source review did not qualify
execution. The accepted F18.28 contract permits a fresh artificial episode with
all18 old candidate bytes unchanged, a test-only path shim and corrected freeze.
The distinct0295 native choice remains conditional and unconsumed.

## Options considered

- Mutate or replay the consumed0296 episode: rejected; preserve its failure.
- Rebuild native code or alter physical gates: rejected; neither fixes metadata.
- Reuse the exact18 reviewed sources through a pinned test-only shim and validate
  the complete envelope before one fresh artificial launch: selected.

## Decision and rationale

A985-byte shim imports the guarded pinned old harness and changes only ROOT and
ARTIFICIAL to fresh0297 before main. CANDIDATES, native paths, source bytes,
commands and physical tolerances remain unchanged. The fresh freeze carries
recipes_only_before_first_invocation=true and the exact path/bytes/SHA review pin.
A reused external observer checks all18 pins, shim/recipe/wrapper identities,
independent source/envelope review and actual clean checkout before child launch.
The unchanged harness's F18.26/3570335 fields remain historical source/fixture
provenance; actual launch is explicitly recorded as91b66cf.

The independent source and final-envelope reviews passed. The one corrected cold
invocation ran all12 previously unstarted changed-seam methods:12 passed,0failures,
0errors. Coverage includes proof roles/pins/choice/stage/committed metadata, native
branch refusal predicates, original clock origin/reset/expiry, known interpreter
identity streaming and pending-versus-observed review return. Fabricated native
metadata tests do not constitute native outcomes. Old successful campaigns were
not repeated. No native worker, scientific runtime import, SPICE query, numerical
integration, scientific resource payload read or mount occurred. The explicitly
admitted6829984-byte outer-interpreter identity input was streamed without retaining
its binary payload; generic evidence limits were not raised.

Publish the fixed0296 qualification result/archive endpoints only now, for exactly
the same18 sources. This is a new proof after corrected0297, not a rewrite of the
failed0296 experiment. The ZIP keeps the original harness under candidates/ and
the new shim/observer under correction/. The final consumer result is outside the
archive, avoiding a self-hash cycle. The exact source/saved proof roles name
independent PASS receipts; raw pending harness/external receipts stay pending.

## Evidence and verification

- [Qualification result](experiments/0296-native-owner-binding-qualification.json)
  and [corrected evidence](experiments/0296-native-owner-binding-qualification-evidence.zip).
- [Original failed result](experiments/0296-native-binding-startup-failure.json)
  and [immutable failed evidence](experiments/0296-native-binding-startup-failure-evidence.zip).
- Preparation actual post-receipt-fsync229.973332207650s<600, including independent
  source/envelope review. One actual post-external-receipt-fsync invocation
  0.210328374989331s<120, outer/child exit0.
- Terminal measured snapshot85files/273162B including2243B logs.
  Later tool-return/saved-review metadata are separately retained. Entire proof
  archive105members/580275expandedB; every member<=64KiB and total<2MiB.
- Independent saved-only audit PASS checks frozen18source/envelope/provenance,
  actual returns,12-method log, byte/clock caps and cleanup. Its scope is
  artificial qualification, not a native or physical trajectory result.
- [Documentary checks](experiments/0297-doc-verification.json): protected history,
  evidence/consumer pins, links, diff and strict OpenSpec. Repository runtime,
  tests, CI and dependencies are unchanged; fullsuite/live/Ruff were not repeated.

## Consequences and revisit conditions

F18.26 qualification and F18.28 correction are complete. F18.27 remains NOT_STARTED:
only committed qualified proof plus fresh actual independent admission strict<600s
from before all preparation can consume the distinct0295 choice for one original
0267 full-owner synthetic native episode. All60/45/10/by55/5/65failure, byte/counter/
source/resource/oracle gates remain fixed; no consumed retry is permitted.

Native lifecycle/carry/concurrency/general ABI-FP, physical clocks/forces/endpoint
bounds/F0/strictM3, an admissible command pair,99-percent probability and mission
safety remain unqualified. Continue existing automation within the authorized
chain; pause only for genuine user need or a consumed native failure. No new
mission search, optimizer, ML, UI or later milestone follows from these12 tests.
