# E45 pre-arc context refusal: minimal qualification recovery

Scope: read-only source/evidence inspection. No project/scientific/native imports,
tests, production admission/audit claims, propagation or repository mutation.
Root reports one consumed E45 invocation refused before any arc; this review
addresses fresh qualification authority, not classification of its raw failure.

## Conclusion

With production changes limited to canonical scientific-context comparison in
`ignition_audit.admit` and calling that same admission from preflight in
`ignition_entry`, the smallest correct route is:

1. Preserve the failed invocation, old qualification and claims unchanged.
2. Verify the narrow fix on authenticated saved physical fields plus real-shaped
   in-memory tuple/list inputs and negative changes. Preflight must invoke the
   exact same `admit(base,bundle,reviewed)` as the run path before writing success.
3. Perform the required frozen full Make once on the final repaired bytes.
4. Retain the new manufactured native package already produced by that live
   suite; do not run a separate additional controlled collection.
5. Assemble a fresh Q from the current inventory, independent narrow source/API
   review, new full-suite evidence and that package. Guarded saved-only receipt
   replay authenticates it without native work. Commit/publish/verify the exact
   qualified tree before any prospectively authorized new invocation.

The current validator cannot admit the old native package with new production
hashes. If avoiding even the one full-Make native fixture is a hard objective,
the recovery requires a changed qualification/reuse contract and corresponding
tests. That is broader than the two simple fixes and does not seem economical
when the required full live suite already produces a fresh package once.

## Exact source bindings

`ignition_entry.inventory` binds current inputs/runtime/all production sources,
retained design/plan/inputs, installed binary/source pins, both collector hashes
and reviewed source compatibility.

`ignition_entry.receipt` requires the entire newly computed inventory to match
Q, all eight required qualification flags true, `retained_executed=false`, a
canonical pinned source review with exact matching compatibility, and a passing
independent controlled audit whose canonical bytes equal the receipt's audit.

`ignition_controls_audit.audit_controls` lines 262–269 requires:

    manifest.source_sha256 == expected.inputs.sources
    manifest.collector_source_sha256 == expected.collector_source_sha256
    manifest.installed_sha256 == bundle.native_control_installed_sha256

`manifest.source_sha256` is the complete 164-file inventory, not merely force or
flight producers. Therefore it includes both `ignition_audit.py` and
`ignition_entry.py`. Primitive control identities and each controller profile/
observation identity also contain that complete inventory. Ignoring the manifest
comparison would not lawfully convert historical evidence into fresh authority.
An old package remains valid for its old source identity; it is not corrupted.

The source compatibility function compares current sources with E44's inventory.
The eight ignition modules are new paths relative to that inventory, so the two
fixed modules acquire new hashes inside the existing `new` map. No extra
legacy hash whitelist or widening of `_ALLOWED` is needed for these two paths.
A fresh independent source/API review must bind this actual new compatibility
record. Old Q and source review cannot be edited or relabeled.

## What required full Make already supplies

The existing Darwin/arm64 live test
`test_frozen_ignition_clock_origin_and_actual_controller_qualification` computes
the current inventory, calls the frozen collector once, audits its result and
writes:

- `native-controls/manifest.json` and all lossless raw files;
- `native-controls/process.json`;
- `native-controls-audit.json`;
- `native-controls.tar.gz` and `native-controls-pack.json`.

The manifest pins all current production/collector/installed sources. Required
counts are 8,796 controller arcs, 17,590 primitive controls and nine origin
challenges. This is manufactured qualification, not a retained mission repeat.
The test already invokes the separate saved controlled auditor and checks its
`qualified` result. The ordinary full live suite runs it once on the pinned Mac.
Ubuntu's platform skip does not replace that local native qualification.

The ADR0453 observer/retainer establishes a useful existing recipe: freeze
files/index/HEAD, execute complete portable/live Make, locate one actual fresh
native fixture directory, authenticate its archive and manifest, verify source
pins against the frozen inventory, and losslessly retain the original compressed
package in bounded parts. Its previous one-fixture inode/alias issue was a
historical observer problem; do not copy hard-coded paths/counts or require a
new recovery adapter where a direct observed directory suffices.

The archived ADR0453 assembly script demonstrates that Q assembly itself is
saved-only: read completed suite evidence/current inventory, bind a fresh source
review, unchanged prior terminal bridge, current controlled package descriptor
and audit, record true backed flags, and write a new immutable Q. A guarded cold
receipt replay can then independently authenticate the whole package and verify
the emitted Q; this incurs disk/CPU work, zero new native arcs.

## Minimal tests and review questions for this fix

The representation bug is missed when tests supply already JSON-decoded lists
while real preparation returns tuples inside dataclass/asdict physical resources.
Canonical finite JSON comparison preserves value/order/number-word content while
matching the project's serialization boundary. It must not discard extra physical
fields or broaden the existing excluded source/qualification metadata.

Use the authenticated accepted context, recreate only the actual in-memory
container shapes, and verify canonical positive equivalence. Mutate force
inventory/order, collision guards, constants/kernel identity, model/profile,
vehicle mass or other physical fields individually and require refusal. JSON
canonical comparison distinguishes boolean/number and integer/float encodings
more strictly than Python's ordinary equality in relevant alias cases; preserve
the public schema's intended distinctions.

Through the actual injected cold preflight boundary, prove admission occurs
before successful output and before any evaluator call. The same negative
resource drift must fail both preflight and run. The old preflight called only
`verify_context`; `workflow.collect` subsequently called `admit`, leaving this
specific physical-context predicate untested before consumption of the run claim.
Keep the full original predicate, moving its first execution earlier as well.

The manufactured native collector exercises the flight/controller and independent
arc audit directly; it does not establish that the real in-memory retained
resource context passes `admit`. Fresh native output alone therefore cannot
replace these cheap actual-shape regression tests.

## If historical controlled evidence reuse is pursued

It is mathematically plausible for these exact changes: native kernels, flight,
capture, plan, profiles, guards, manufactured fixtures, installed pins and both
collectors are unchanged. However source compatibility alone presently describes
E44-to-current physical equivalence; it is not old-package-to-new-consumer
qualification authority.

A proper reuse path would need to authenticate the old Q/package under its old
complete inventory, independently pin an exhaustive old/new delta limited to
the stated admission/preflight changes, assert equality of every native producer,
installed input and collector, replay the unchanged raw package under its original
source identity with the repaired saved auditor, and bind that replay and the
fresh focused/full tests into the new Q. Fresh consumer identity and historical
producer identity must remain separately visible in every receipt. Original
archive bytes/identities must not be rewritten. A generic ignored-source field,
hash whitelist, regenerated metadata or a claimed fresh package would be invalid.

The receipt route and full live fixture currently have no such compatibility
mode. Adding one, including meaningful tamper/refusal tests and a prospective
scope decision, is additional infrastructure. Using the one already-required
fresh full-Make package avoids that expansion and needs no extra controlled run.

## Recovery semantics

A new Q digest naturally has a distinct claim pathname, but this mechanism is
not itself permission to erase or resume the consumed invocation. Explicitly
retain the first zero-arc process refusal and adopt the prospective recovery
scope before another invocation. Keep original mission commands, 4,398-arc
profiles, physical settings, comparison gates and stopping rules. Do not treat
the zero-arc failure as a numerical trajectory result or a successful E45.3.
No arbitrary research quota is indicated.
