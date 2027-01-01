# 0469 — Stabilize portable errno test identities

Date: 2027-01-01
Decision status: accepted
Implementation: historical symbolic-ID repair and initial 12949-node baseline retained; later regression/lifecycle qualification and results tracked in ADR0470
Scope / milestone: routine CI test-identity fix for E47.7h; scientific scope and acceptance unchanged
Base revision: published/actual-remote `1b5dfd0166abb38ab37a3045c886111d21beb6d3`; repaired test source is uncommitted at this checkpoint
Related OpenSpec: [exact portable coverage](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-preserve-exact-e47-regression-coverage-across-portable-shards)
Supersedes / Superseded by: none; complements [ADR0467](0467-partition-portable-ci-with-an-exact-union.md) and [ADR0468](0468-preserve-independent-test-archives-with-cow.md)

## Context and constraints

Exact-head [CI760](https://github.com/wa-pis/ariadnes-thread/actions/runs/53110471414),
attempt 1, collected all four inventories successfully:13481 all/12949 portable/
532 live/53 archive. Portable shard3 job 164463036996 then failed in
`Run complete assigned portable shard`, 08:08:12–08:08:13 UTC on2027-01-01,
immediately before pytest. `ci_shards.plan_for` refused:
`portable inventory differs from reviewed full-node baseline`.
[Terminal observation0008](experiments/0469/ci760/terminal-01/retention-map.json)
records all seven real jobs and terminal FAILURE: quality and live succeeded;
all three shards, union and aggregate failed. Live completed at
2027-01-01T08:30:39Z and the run completed at08:30:57Z. No CI admission
or scientific launch followed.

The four new immutable-copy fallback cases used actual `errno` values as
automatic parameter IDs. Darwin ENOTSUP45/ENOSYS78 become Linux95/38; the
other 12947 portable identities match. This is a platform-dependent label
defect, not omitted tests or count, order or serialization drift. CI758 predates
these four cases; earlier Darwin baseline checks could not prove their Linux
identities. The inventory gate correctly refused.

## Options considered

- Retain automatic numeric labels: minimal source, but these actual platform
  constants cannot provide one portable identity inventory.
- Give the same four cases explicit symbolic labels: preserves their ordered
  actual errno inputs and assertions while making identity platform-independent.

## Decision and rationale

Add only `ids=["exdev", "enotsup", "enosys", "einval"]` to the existing
parameterization in [the immutable-template tests](../../tests/test_immutable_test_template.py).
The actual errno list, case order, assertions and function AST, apart from this
keyword, are unchanged. Adopt the genuinely recollected and independently
initial reviewed baseline, preserving all 359 scheduling weights, reference/policy/
assignments and3907/4488/4554 whole-file partitions. That initial repair
added no test, skip, failure relaxation, workflow or scientific change.

Full06 and base/derived Q0467 remain immutable evidence for their original
active test bytes. Full07 was frozen/cold-reviewed but never launched; the
latest user-authorized actual-target regression and lifecycle repair supersede
that unexecuted plan. [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md)
tracks current qualification and results for that distinct successor. No
Q0469/full-workload result was produced; old qualification does not transfer
across changed tests.
This record's `experiments/0469/ci760/` evidence stays immutable.

## Consequences and revisit conditions

Symbolic labels make these cases portable without changing execution. Revisit
if authentic collection reveals another platform-dependent ID. Missing or
changed coverage must still refuse; count agreement alone is insufficient.
Publication/actual remote, all seven successful real exact-head hosted jobs
and a fresh scientific preflight must follow qualification before measurement.
E47.7/f/g/h, all-seven model validation, actual unreset closure, physical
validation and M3/task3.9 stay open. Continue the full campaign automatically
after actual gates; periodic automation remains PAUSED.

## Evidence and verification

The [CI760 failure and repair retention map](experiments/0469/ci760/retention-map.json)
retains official artifact 18389199742,2344341 bytes, SHA256
`8353555e64d75efa83f5957f9338e22925a91c2eedce669c4b9b2b0ab3c9c7cd`,
raw observations, the minimal source edit and independent saved-data checks.
Repaired test-source SHA256 is
`fa4d578544dd7ac13261127089d43c1cc929d79883587536e7a2412447aeda7e`.
Focused 26 passed in 0.61 s (wrapper0.858569 s); Ruff passed. Four genuine
collections passed raw0 in 17.423823 s with the same 13481/12949/532/53 counts.
Independent133 saved-data checks and five refusal controls establish the
bijective four-label rename for Darwin and Linux and preserved weights/partitions;
the actual collected baseline is now independently reviewed and adopted.
Its sorted portable-node SHA256 is
`374b00f793faebf739fe9fce802a7717df6be96f060809f7c0c5a57a7920fb6b`;
the new baseline-file SHA256 is
`78f4f0e10c7d1a076ecea1ce4ce091735211c4f483b0c2fde867f65779f51acc`.
The additional 131-check actual-baseline review passes, report SHA256
`99a556c0403c6e42e59af53f6b10f7827cba8fb9dc2292b854cd25498b5892f1`.
Guarded `ci760-errno-fix-application-01/baseline-apply-01.*` adoption
returned raw0 in0.138408708 s. At that initial adoption, reference/policy/
assignments and all359 weights were unchanged; partitions were3907/4488/4554.

The genuine Q0467 preflight returned raw0/empty stderr in 596.84185375 s wall/
576.635651 s CPU: zero attempted arcs, initial model-validation admission and
lifecycle admission true, proposal admission null, retained execution false.
`caffeinate -s` utility assertions were present from launch. Separate earlier
producer sleep evidence remains retained; a later extra assertion cannot erase
the observed 17m11.797128 s Maintenance Sleep. A preflight pass cannot repair
CI admission. At this repair checkpoint, Q0467 had not been consumed for science,
and the accepted Pareto pair was the two-correction point in ADR0466. No new
all-seven measurement, physical correction or scientific closure occurred.

Independent official-ZIP review now corroborates all three portable shards:
their four ordered inventories and counts are identical. Exactly the two
diagnostic `[95]`→`[45]` and `[38]`→`[78]` renames recover the original reviewed
portable digest. One new regression collects the actual fallback function
under simulated Darwin/Linux constants in two fresh subprocesses; it requires
four unique ordered IDs to agree. Removing only the existing `ids` keyword
causes the actual regression to fail on two IDs; the symbolic source passes.
The original 26 cases/assertions and lowercase symbolic labels stay unchanged.
This additional test requires genuine recollection/review; the initial baseline
file/digests above retain their earlier scope. Current qualification, hosted
admission and any subsequent results are tracked in ADR0470; this historical
identity repair makes no scientific measurement or qualification claim.
