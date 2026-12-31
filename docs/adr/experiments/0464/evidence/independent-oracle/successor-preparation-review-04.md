# Source-only successor preparation review, including genuine assembly failure

This reviewer previously derived the diagonal optimizer oracle and reviewed the
margin/test changes, but did not author the successor scripts, seed projection
or lifecycle implementation. Review used source reads and file hashing only;
no prepared program or project module was executed/imported, and no solver,
native engine, ODE, claim, Git mutation or canonical write was performed.

## Current verdict

**Do not run the retainer or full templates yet.** The genuine saved-only seed
assembly exited 1 after about 204.29 s. Its immutable stderr is under
`scoped-numerical-ci-integration-01/seed-assembly-process-01/stderr`, and its
checked prefix and proposed seed remain in `actual-seed-assembly-01/`.
The observed traceback is `seed.review_inputs -> model.audit`, which refuses
`E47 model differs from saved operands`. This is a real production projection
defect, not grounds to bypass audit or remeasure the twelve successful probes.
My earlier source-only interface review did not establish successful scoped
model roundtrip; the genuine execution exposes the condition synthetic tests
had omitted.

## Independent diagnosis and minimal fix assessment

`model._build_scoped` sets `reference.observed_sha256` to `_digest(inputs)` over
the entire input object, and copies `inputs.provenance` to top-level provenance.
The old `seed._model_projection` deletes `evidence` from both the top-level and
input provenance objects. That changes the hashed scoped inputs while keeping
the old reference digest. `model.audit` rebuilds from the altered inputs and
correctly rejects exact model inequality.

The proposed minimal fix is sound: return a full `deepcopy` unchanged for
`coordinate-observed` and `coordinate-invalidated`; retain the existing legacy
projection logic for `observed` and `surrogate`. No digest, audit comparison,
model admission flag, physical criterion, source compatibility rule or cache
policy should change. Current invalidated models already nest the admitted
scoped prior intact; an explicit unchanged-copy contract also protects that
kind's full reconstruction identity. Invalid/mismatched kind labels remain
subject to the unchanged exact `model.audit` reconstruction.

The retained evidence object is a mapping of observation-file names to hashes
from `FullObservations.evidence`, not a live native context or cache. Preserving
it in the immutable model does not import cache or dispatch authority. The
maintained seed/store path still requires the exact old cold receipt, original
parent Q/context/raw evidence, physical compatibility, a null native manifest
for saved-only opening and an empty new store cache.

Required regressions are meaningful and should include:

- Construct a scoped model with nonempty, genuine-shaped provenance evidence;
  require full projection equality, independent mutable copies and successful
  `model.audit(projected)` for both coordinate kinds.
- Pass that model through the maintained seed review/open/initial path while
  preserving center, radius, scope, admission/validation state, accepted aliases,
  original custody and empty cache; assert no native evaluator calls.
- Tamper with retained input/top-level provenance or a scientific operand and
  retain exact-audit rejection.
- Check the actual saved scoped model projection/audit roundtrip and then run
  a fresh genuine saved-only assembler before the one combined full suite.

Existing `test_e47_coordinate_handoff._coordinate_response` used only an
`oracle` provenance string and no `evidence`, explaining why its prior scoped
roundtrip coverage did not expose the defect. Existing original E46 observed-only
rejection and observed/surrogate roundtrip tests should remain in the focused
selection. Historical failure evidence and qualifications must remain unchanged.

Any `seed.py` change alters the 183-source digest. Every preparation file still
pinned to `db6cf45c...` becomes stale and must be versioned and repinned after
the exact new source inventory is known. A prior db6 receipt cannot qualify the
new source, even though physical helpers and models remain unchanged.

## Successor API and template review

Apart from the production projection defect above, no interface mismatch was
found in the external assembler and frozen-proposal verifier. They call actual
`NativeBoundary.parent_store`, recursive `physical_path`, `seed.review_inputs`,
`NativeBoundary.store` and `prepare_initial_action`. Those paths preserve the
old 183/181 source/Q/raw contexts and T2/T3 aliases, retain the admitted model,
center, global radius 1.5, local axes 3/4/6 and cap 0.125, and construct no new
validation plan or historical cache. The verifier checks the actual maintained
proposal identity and complete raw-return directory, then invokes the current
frozen-proposal/domain/duplicate-control guards. Use the documented pinned
Python `-IB` command and a fresh external output directory; the assembler itself
does not enforce all invocation/output preconditions.

The retainer requires actual static/seed/frozen-proposal outputs, exact cold
program identities, raw solver ledger, current source/runtime/API review,
before==after canonical/index/status/claim snapshots, actual Make exit0,
observer exit0 and cleanup, and fixed/dynamic native packs from the same pytest
generation. `make check` includes Ruff and both required portable/live lanes.
The first canonical write occurs after these preconditions. Final Q creation
binds the exact seed/proposal/cold/static/full/native/source identities and
replays through maintained `entry.receipt`. No scientific dispatch or claim
consumption occurs in this path.

The standing grant `0ec011...` remains the maintained entry's operational
grant; the latest grant `55c44c...` is separately hash-checked and bound as
supplementary Q/suite evidence. Neither grant is rewritten.

One custody omission was identified and fixed in fresh `revision-03`: the
retainer now explicitly authenticates the seed's independent countersign
descriptor and actual report bytes against `5d0196d8...`, requires matching
config data before writes, copies the report into Q evidence and binds both
original/retained descriptors in the suite summary. This closes that review
item without changing parent receipt or source authority. The old files remain
preserved. This fix does not resolve their now-stale db6 source pins.

## Hashes of reviewed external programs

| Program | SHA256 |
| --- | --- |
| Assembler | `83bd1b5af46e825fbb720dca7a687b60b485175e61cba47e6f47c54a2597c90b` |
| Frozen-proposal verifier | `9119b0d8c2eb56b5f847e9d4fe2d9c141957560f4f9b746de973339e9be63c06` |
| Original adapted retainer | `4abcd020559c21c4d3ea6ae71cf9bab4ec07bb7e342cf308834eb407ae1d3456` |
| Revision-03 retainer | `4f5d25aed57b1b86e70841602ecc5a8d10557bf6030e595b1b8e7c0954784651` |
| Revision-03 config producer | `3f42e3f4c60163bf13656a502803edc9f5798814dcd5465d7bbb706096e01487` |
| Cold runner | `299b7a067a8ba3b7ec818de98712b2b6bb1ca2f9d51400abea97598215d71f59` |
| Cold guard | `f19c4db9eb803f13c15e94e2bd129f89aa81838cbe16b6cb8699209206f4c205` |
| Full runner | `0574273d08c251a4c40c83d796d89e0f39ad3b2a9be6323e20387ed25ebbad15` |
| Full owner preparation | `04bc4ffb7bc55606388b096fff27a8cefc077b127ea38ae457ca38d43a938430` |
| Full one-shot launcher | `98815268350c8554e0c09bac09d78e5b14713d68109fea502970fa1936d3a5fe` |
| Temporary idle-sleep helper | `fdf556d0b475c74bec93208f8b07b171727959a3a8653e764166c672dc92d04c` |
| Final full validator | `4bac27a93ac771993343caab05d7638abf60dab73c7b81556feb3debff81dd40` |

This report approves the minimal projection-fix approach, not an unreviewed
implementation or a new qualification. Runtime outcomes, final source/test diff,
new inventory, genuine roundtrip/assembly, full qualification and Q admission
remain to be established by the root workflow.
