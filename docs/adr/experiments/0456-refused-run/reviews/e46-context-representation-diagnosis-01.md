# E46 context representation diagnosis

The first E46 process failed at the hot profile context gate. This is a context representation defect; the saved evidence does not establish physical acceptance or target closure. The original run is unchanged.

## Erratum

Earlier prose counted 14 top-level identity fields incorrectly. The actual count is **13**, and all 13 match. The equality result and root cause are unchanged. The earlier refusal evidence must remain intact; this diagnosis supplies the correction.

## Saved evidence

- Root and profile `base.json` are byte-identical: SHA-256 `373fe9e3ea1410c56bc0eea2b8630685cd9803b1a1e7d3553124482c10b3f7b7`.
- All **13 capture identity fields** match an independently reconstructed expected identity. No fields differ; stage is `E46.3`, method is `verified-control-hour-checkpoint-continuation-v1`, and the T2 profile matches. The collector did not overwrite the stage.
- The case context and plan pins match. The forward profile reports 4,398 attempted arcs and complete collection; a saved reverse file exists. No observation was published. These are collection facts, not an accepted scientific audit.

## Cause

`ignition_audit.py:540-541` compares `read(root / "base.json") == base` literally. Native preparation constructs force metadata with `dataclasses.asdict`, preserving tuple containers. `evidence.freeze` retains that live manifest. The entry writes canonical JSON but passes the original live base into the store; the new immediate `_audit_fresh` passes it into the shared auditor. JSON reload uses lists.

Exactly 18 source-declared container paths differ in type:

- `base.manifest.forces.collision.surfaces` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[0].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[0].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[1].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[1].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[2].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[2].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[3].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[3].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[4].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[4].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[5].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[5].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[6].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[6].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[7].actual_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.collision.surfaces[7].expected_radius_vector_m` — saved `list`, source-declared runtime `tuple`.
- `base.manifest.forces.srp.occulting_bodies` — saved `list`, source-declared runtime `tuple`.

Surface indices denote Sun, Mercury, Venus, Earth, Moon, Mars, Jupiter and Saturn, in that order. Reconstructing only these source-declared tuple containers from saved operands makes literal Python equality false while canonical JSON bytes and the context SHA remain exactly equal. This uses only the standard library and published source; it is not native preparation or a retained dump of the original live Python object.

The existing admission policy already accounts for this representation at `ignition_audit.py:106-111`, comparing canonical resource bytes because `asdict` retains tuples.

## Qualification gap

Fixed E45 profile collection publishes results and later cold audit uses JSON-loaded base. E46 adds immediate audit against the live prepared base. StoreBoundary tests replace both collector and auditor and supply a JSON-shaped base, missing this particular join. A narrow regression must cover the real shared context gate with native-shaped tuple resources, cold replay, unchanged live containers and genuine scalar tampering.

## Provenance and limits

Published revision: `33ad44afcfd8c377d725c9dcc8a4fb8aaef71221`. The companion JSON records exact input hashes and nine published source pins, checked against the run manifest, and lists all 13 matched identity fields. No repository files, original evidence, native runs, tests, audit claims or scientific imports were touched. No full raw index or raw arc audit was performed.
