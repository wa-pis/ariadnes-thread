# Interrupted E46.5 saved-prefix contract review

Review type: read-only source/contract review; no check, integration, optimizer,
SPICE query, production change or canonical artifact write was executed here.
Measured source: canonical clean `dev`, HEAD
`9e74fa07831fad3b283495308df186c7b9173f86`.

## Maintained executable route and exact scope

Use the existing cold `continuation_entry` route through its previously reviewed
import guard, with new external output names:

```sh
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB \
  /Users/agrudin/ariadna/e46-recovery-20261228/qualification-preparation/audit-guard-final.py \
  inspect \
  /Users/agrudin/ariadna/e46-recovery-20261228/science-01/run \
  /Users/agrudin/dev/my/ariadna

/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB \
  /Users/agrudin/ariadna/e46-recovery-20261228/qualification-preparation/audit-guard-final.py \
  check \
  /Users/agrudin/ariadna/e46-recovery-20261228/science-01/run \
  /Users/agrudin/dev/my/ariadna
```

The existing guard SHA256 is
`9e3ad0e1d441523e158e3c7d65cc5822ebd096f0d2155bd4d02640fb1a3ec5ad`.
It rejects imports of `numpy`, `scipy`, `tudatpy` and `spiceypy`, before entry
import and again at exit; stdout ends with `scientific-imports:0`. That footer
alone is not a passing verdict: require exit zero, no stderr, valid verdict JSON
and the expected semantic fields.

`inspect` reads metadata and labels it scientifically unverified. It is not an
independent raw audit. With the current absent process seal, `check` invokes
`audit(..., prefix=True)` without calling `claim`. It authenticates pinned
qualification, source/runtime inputs, baseline and initial model; reconstructs
each consumed observation from raw evidence; and replays all committed
decisions/model transitions. It does not dispatch `prepare`, `observe`,
`confirm`, `drive` or an optimizer. Never substitute the CLI `audit` mode.

Static inspection of saved event 5 confirms a `refresh` with refs case 6 plus
cases 9–36, 29 total, admitted observed model, and outcome `not-started`.
Its evidence mapping has 448,809 entries; file size is approximately 189 MiB.
Events 0–4 consumed cases 0–8. Thus one successful current prefix replay covers
all 37 complete observations, including the previously unaudited 18–36.
The earlier check02 and incremental probes remain separate historical evidence.

Case 37 contains `case.json` and a partial `left` subtree, without its completed
observation marker. The read-only `FullObservations` inventory accepts that
trailing case identity; the committed replay does not call its row auditor.
Expected unconsumed observations are exactly `["case-00000037"]`. Its partial
raw arcs are retained, not promoted into a complete observation or correction.

Expected successful verdict: `schema=ariadna-e46-progress-v1`,
`prefix_valid=true`, `committed_events=6`, `complete=false`,
`summary.accepted_steps=4`, accepted T2/T3 refs case 6/case 7,
`last_state.model.kind=observed`, `last_state.model.admitted=true`,
`physical_validation=false`, and `resume_authorized=false`.
Inspect actual unconsumed solver directories; a trailing attempt after event 5
is inventory evidence and must not advance accepted state. Do not require an
empty solver-orphan inventory or fabricate a process seal/result.

## Runtime, custody and byte guards

Existing check02 measured 649.147 s wall / 597.344 s CPU / 1,224,015,872-byte
Darwin peak RSS. Incremental raw checks of cases 9–17 cost roughly 49–56 s per
case on the same host. Approximately 30–45 minutes for the entire current
prefix is an estimate, not a cap or observed result; larger event/model
provenance may increase both wall time and memory beyond that estimate.
Time the directly awaited cold child, not the controller's saved timer.
Keep durable logs and observer receipts outside both checkout and run tree.

An exact copy of `prefix-check-observer-02.py` with only its output `PREFIX`
changed to a new exclusive permanent path is suitable supervision. Its child
uses the maintained command above, records wall/CPU/RSS, checks the two pinned
run claims before/after, and requires the current Q's audit claim to stay absent.
The observer itself does not provide a full run-tree immutability proof.

For stronger independent byte custody, capture sorted relative-path, byte-size
and SHA256 manifests of every regular file in the stopped run before and after
the check, including case 37 and unconsumed solver evidence. Reject symlinks and
unexpected nonregular entries; compare exact path sets as well as bytes. Snapshot
the full claims namespace and exact claim bytes before/after, not only two
selected claims. Require the Q audit claim and `run-audit.json` to remain absent.
Freeze canonical checkout and environment; retain HEAD/status/raw index and
source/runtime pins before/after. Outputs, new manifests and timing receipts
must use exclusive creation at new paths. Do not overwrite historical outputs.

## Lossless preservation and publication boundary

A manifest plus selected evidence in Git is useful publication metadata; by
itself it is not a lossless raw archive. At minimum retain the complete stopped
run, including every raw compressed arc, native epoch/terminal capture, segment
index, complete and partial case, case/observation/resource marker, solver
attempt, event, baseline/request/qualification/initial file and any temporary
publication/failure evidence. Include all science-01 supervision/check/log/status
files in the same custody package or a separately pinned evidence package.
Do not omit case 37 or earlier failed/refused records.

The raw tree already has permanent external custody. To protect against later
directory loss without many GiB of Git duplication, create a new permanent
lossless archive beside that custody area, split into parts no larger than
67,108,864 bytes, with per-part sizes/SHA256, ordered joined-stream SHA256,
uncompressed member manifest and source-tree manifest. Independently stream
read the joined archive and verify exact member paths, sizes and SHA256 against
the stopped source tree; reject duplicate/absolute/traversing/linked members.
Record archive file count/raw bytes and source before/after equality. Keep the
full raw original and new archive; the canonical result should link permanent
custody paths, manifest hashes, selected human-readable evidence and all limits.
Existing pinned canonical dependencies need not be duplicated if referenced
unambiguously by committed path and hash.

At this review HEAD, ADR sequence ends at 0458, no numbered Markdown record
collisions were found, and no `0459*` path exists under `docs/adr`. Recheck before
creating ADR0459 and update the sole ADR index. A partial result record can
state independent prefix validity after the check actually passes; it cannot
state completed process success, a new accepted correction after case 6/case 7,
full physical accuracy, final audit consumption, target closure, resumability,
or completion of M3/task 3.9. Documentation/evidence checks suffice for an
evidence-only publication; report that runtime suites were not rerun.
