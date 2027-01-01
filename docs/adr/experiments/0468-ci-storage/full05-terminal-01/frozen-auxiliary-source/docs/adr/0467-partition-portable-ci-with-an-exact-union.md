# 0467 — Partition portable CI with an exact union

Date: 2026-12-31
Decision status: accepted
Implementation: partial; focused, full and hosted qualification pending
Scope / milestone: E47.7 CI repair and subsequent authorized campaign continuation
Base revision: `0b47656641fd924956f07073c8f34a38424b8657`; subsequent reviewed auxiliary changes are not qualified by that revision alone
Related OpenSpec: [active requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-preserve-exact-e47-regression-coverage-across-portable-shards)
Supersedes / Superseded by: none; earlier scientific and CI evidence retains its original scope

## Context and constraints

[CI759](https://github.com/wa-pis/ariadnes-thread/actions/runs/52989392437)
failed on the exact base revision. Quality and live regression succeeded. The
portable required-lane step ran from 15:27:52 to 21:13:05 UTC on 2026-12-31,
345 min 13 s, then failed; mandatory completion verification was skipped.
Its uploaded artifact lacks the final pytest result, JUnit and after snapshot.
The final official job log explicitly records at21:13:05.1986138Z:
`The action 'Run complete required lane' has timed out after 345 minutes.`
This establishes the hosted step timeout; it does not establish an intrinsic
software deadlock or an exclusive cause of accumulated runtime.

The prior successful CI758 portable step took 292 min 06 s. These observations
show inadequate serial headroom; different runners and revisions do not establish
an exclusive cause or a measured speedup. A separate retained console snapshot
contains a two-million-character generated parameter ID. Seven explicit short
IDs preserve that test's exact inputs and assertions while bounding its labels.

The user authorizes integrated CI repair and the complete E47.7 campaign. Retain
all failures, genuine qualifications, accepted scientific states and consumed
claims. Keep original physics, source184 scientific implementation, solver and
physical gates unchanged. Required portable/live coverage remains complete.

## Options considered

- Keep one serial portable job: simplest execution, but its latest required
  step failed after 345 minutes. Raising limits does not establish reliable
  completion and is not the selected repair.
- Execute three deterministic whole-file portable partitions with an independent
  exact-union job: duplicates environment, collection and fixture overhead, but
  distributes independent work while retaining explicit complete coverage.

## Decision and rationale

Use three real portable jobs and one required union job. Retained CI758 phase
durations serve only as scheduling weights. Every shard recollects all four
inventories, executes genuine pytest through the existing recorder, verifies its
raw exit and exact completion, JUnit identities, checkout and actual Conda lock
replay, and uploads its own evidence. The union downloads three exact same-run
artifacts into separate directories, replays their evidence and proves disjoint
coverage of the reviewed complete portable inventory. Inventory updates require
explicit collection and review. A shorter parameter label requires an exact
old/new identity mapping, not removal of a case.

Quality, live regression, three portable jobs, union and aggregate are seven real
required jobs. Their final exact-revision admission must use the changed workflow
and actual job metadata. Old four-job gates and CI758 remain historical evidence.
Pin the download action to its verified immutable revision, retain its primary
source review, and keep the existing raw-exit/completion runner unchanged.

## Consequences and revisit conditions

Whole-file scheduling cannot split serial work inside one file. Three runner
environments and repeated session setup may increase total CPU. No reduction in
runtime or stable recovery is claimed before measured complete results. Revisit
assignment when an explicitly reviewed inventory changes or real phase timings
show an imbalanced shard. Missing, cancelled, substituted or incomplete artifacts
must fail the union; job success alone cannot establish scientific closure.

## Evidence and verification

The [lossless CI759 retention map](experiments/0467-ci-repair/ci759-terminal-01/retention-map.json)
and [supplement](experiments/0467-ci-repair/ci759-terminal-01/retention-supplement-01.json)
retain official ZIPs, final metadata, raw GET failures/successes, parsers and
[failed portable analysis](experiments/0467-ci-repair/ci759-terminal-01/portable/report.json).
The unsealed events contain8540 whole passes/25 skips and three partial tuples;
stdout contains8600 passes/25 skips and reaches66%. The streams differ and do
not establish a completed portable lane. No failed test phase is present in
the available prefix; absence of final seals prevents a global PASS claim.

The external preparation retains the first nonpassing independent review and its
manufactured raw-Conda/JUnit substitution witnesses. The repaired implementation
must reject these controls and pass the retained actual CI758 identity/lock replay.
The [preparation/failure review map](experiments/0467-ci-repair/sharding-preparation-01/retention-map.json)
and [actual baseline review](experiments/0467-ci-repair/baseline-review-01/retention-map.json)
retain the source review and exact collected extension. Integrated182 checks,
OEM88 checks, Ruff and strict OpenSpec pass. The actual four inventories contain
13466 all/12934 portable/532 live/53 archive nodes. Exactly36 new infrastructure
nodes and the seven IDs-only bijection preserve old coverage. Independently
reviewed portable partitions are3907/4473/4554; scheduling weights remain unchanged.
The first isolated-mode collection failed on a sibling-module import and is
preserved; the maintained ordinary script invocation then collected successfully.

A fresh frozen full Make, same-generation native
fixtures, qualified receipt, publication, actual remote, seven-job hosted CI and
fresh scientific preflight remain required. Full04/Q0465, Q0466 and its successful
zero-arc preflight retain their original identities. They are not Full05 or
admission of the repaired workflow. E47.7 and actual unreset closure remain open;
continue the selected all-seven validation automatically after the new gates.
