# Linux CI performance qualification — current integration and historical evidence

Publication-time snapshot: candidate `4d3f160ae5b8786f7326a174d3d975099cf57517` is published on isolated `fix/ci-performance`. Actual9e74 collection/profile evidence is now verified; the two final exact-HEAD normal CI results follow the final documentation/evidence publication. Subsequent exact-HEAD normal Actions results and external receipts determine terminal readiness without another self-including evidence commit. All completed be8 measurements below remain actual historical evidence; they do not supply terminal results.

## Current target and identity boundary

Actual dev target: `9e74fa07831fad3b283495308df186c7b9173f86`. This recovery publication changes three production modules and adds one, together with new recovery tests. Root integrated it only into the isolated CI branch. The current candidate's complete171-entry production Git tree, `environment.yml`, `pyproject.toml`, `Makefile` and `moon_to_mars.py` match9e74 byte/mode-identically. This is a9e74→candidate identity statement. It does not claim that recovery production is identical to historical7ab, whose170-entry tree was the original be8 comparison boundary.

The independent recovery's published documentation, source history, scientific criteria and both distinct0458 filenames are preserved. This CI work does not execute recovery Next actions or modify the research checkout, its Git metadata, Conda environment, processes, claims, results or resources. No merge or push INTO dev is performed. Incoming recovery scientific qualification belongs to that independent publication; CI source identity is not additional recovery authority. The [current integration static review](final-static-review-4d3f160-integration.json) confirms all171 production objects and preserved149 assertion ASTs in the three recovery test modules against9e74; its earlier pending artifact caveat is now supplemented by the actual collection audit below.

## Actual current-target collections and paired diagnostic

[Diagnostic52413056536](https://github.com/wa-pis/ariadnes-thread/actions/runs/52413056536) uses baseline9e74 and candidate4d3, genuine complete checkout roots and one byte-verified pinned environment. The workflow editable-installs baseline then candidate with `uv pip install --no-deps --no-build-isolation --editable .`, prepares their real import/environment records, performs genuine `ci_runner.py collect` for all/portable/live/archive on each and compares all explicit Conda manifests before paired timing.

`compare-collections` records the SHA256/size of all eight inventory inputs, requires valid partitions with archives in portable, retains every baseline node/order/lane, demands identical live/archive inventories and accepts additions only in `test_ci_observability`, `test_ci_performance`, `test_ci_performance_scaling`, `test_immutable_test_template` and `test_precision_test_checkout`. Missing/invalid/duplicate/omitted/moved/reordered/unexpected nodes produce nonzero status plus JSON evidence and prevent ordinary profiling. Focus/scaling retain the successful-environment guard and failure sanitation/upload remain unconditional.

| Current-target qualification item | Actual status in this draft |
| --- | --- |
|9e74 real all/portable/live/archive counts/digests |VERIFIED:12,946 /12,414 /532 /53; all eight genuine collection processes exit0 with zero collection errors |
|4d3 real all/portable/live/archive counts/digests |VERIFIED:13,047 /12,515 /532 /53; live/archive ordered inventories identical |
|Exact original node/order/lane and permitted-addition comparison |VERIFIED: zero omissions/moves/reorder, +101 CI-only cases; all32 new recovery cases retained in both portable collections |
|Paired ordinary/counters/cProfile/strace and focused/scaling outcomes |VERIFIED: every candidate pass succeeds;115 focus nodes/all345 phases pass in44.236395s;20 scaling rows pass; original baseline timeouts remain failures |
|Integrated small infrastructure development checks |128 passed in13.32s; global Ruff, strict all six and actionlint pass in the isolated development-only runtime |
|Global Ruff and scoped delta check |PASS; source tests run only in private runtime-continued |
|Final documentation/evidence published HEAD |Follows this pre-freeze evidence snapshot and actual-dev recheck; preserve the reviewed4d3 executable tree |
|Normal complete CI run1/run2 on that immutable HEAD |Subsequent exact-HEAD Actions plus external receipts determine terminal readiness; be8 results do not fill these gates |

## Verified current diagnostic and resolved environment

The [integrated diagnostic inventory](integrated-target-linux-diagnostic-01.json) authenticates the new lossless bundle (7,972,134 bytes, SHA256 `e3a4e678b8cd4a484dddb5d8ce1ad6dcd24c9ee69ebe325ea379d99976d9d049`). Its official raw Actions artifact is7,678,051 bytes, SHA256 `897583bcf528361a1cace9f23b990582850fb91bc60e4106800116aef9d20e26`. The [final actual collection audit](actual-collection-comparison-4d3f160.json) passes all27 gates with `complete: true`, `success: true`, no errors; its SHA256 is `dea429c89704608372ebf6efc20e94c4d4224386555f82eb8f8ec5e2a5936307`. Added portable cases are24 observability,48 performance,6 scaling,9 guarded-template and14 compact-checkout cases. All32 new recovery identities remain selected:19 progress,12 recovery,1 entry inspect/check. Collection-only evidence has no execution phase reports and does not claim full-runtime completion.

The initial external verifier mistakenly required full-runtime `complete: true` for collect-only summaries. Its failed receipt/code remain separately preserved; the corrected audit checks genuine zero-exit/error-free collection, exact selected/raw node inventories and absence of execution reports. No raw evidence or full-CI runtime-completion gate changed.

Five explicit Conda manifests within this paired run are byte-identical:389 packages /32,668 bytes, SHA256 `dd5fa8f047192ee8dca8c8ed2c7cf12a5ec602d675a850eb1eb06fbd82ec2843`. The [environment delta](resolved-environment-delta-be8-to-4d3.md) and [machine comparison](resolved-environment-delta-be8-to-4d3.json) distinguish this from historical be8's399 packages /33,405 bytes /SHA256 `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b`:22 added,32 removed,49 version changes,12 build-only changes,306 identical identities. All12 direct pinned versions, builds and URLs remain identical, as does `environment.yml`; transitive Matplotlib/Arrow/Qt/Boost families change. Metadata does not establish solver/cache cause or a timing effect. The applicable causal pair is9e74→4d3 in its shared389-package environment; historical full-suite generations remain confounded. Every final portable/live lane must match the new389-package identity.

The [full current profile](profile-analysis-52413056536/summary.md), [structured data](profile-analysis-52413056536/summary.json) and [interpretation](profile-analysis-52413056536/interpretation.md) retain these ordinary observations:

| Node /pass | Baseline call seconds | Candidate call seconds | Strict speedup lower bound |
| --- | ---: | ---: | ---: |
|Precision first |30.037646, timeout |0.349668, pass |>85.90× |
|Precision repeat |30.037681, timeout |0.338911, pass |>88.63× |
|Step first |119.386246, timeout |0.606957, pass |>196.70× |
|Step repeat |118.360951, timeout |0.604275, pass |>195.87× |

Step call spans include fixture work before the original subprocess timeout; their118–119s observations remain censored. Candidate ordinary/counters/cProfile/strace all succeed with no periodic observer warnings or environment-iteration errors. The diagnostic job remains failed because original baseline timeouts remain failed.

| Ordinary resource |Baseline first /repeat |Candidate first /repeat |
| --- | ---: | ---: |
|Process wall seconds |149.955323 /148.957969 |1.408411 /1.408509 |
|User+system CPU seconds |45.086209 /44.577468 |1.215205 /1.242296 |
|wait4 maxRSS MiB |108.39 /108.24 |51.61 /51.69 |
|Sampled tree peakRSS MiB |195.47 /190.80 |85.48 /82.09 |
|Sampled logical rchar GiB |117.481354 /118.389910 |0.162175 /0.121494 |
|Sampled kernel read_bytes GiB |108.674351 /107.988403 |0.003078 /0.000000 |

Separate counters observe62,550,456,653→67,949,625 logical pin-input bytes and93,277→3,281 hash updates. All six producer freeze calls remain; baseline has five completed/one partial and two partial process profiles, candidate all six complete. Producer freeze inclusive wall is103.121408→0.388775s, independent auditor pin wall35.005005→0.052622s; these spans overlap and are not additive runtime shares. Observed Git subprocess lifetime is5.982370→0.579611s. cProfile hash-update exclusive wall is11.823272→0.031418s and buffered-read exclusive wall34.404769→0.012941s; default wall timers include waits. Outer import inclusive0.278871→0.345101s does not demonstrate import reduction. Observer work occurs only under instrumentation. Selected strace calls369,503→75,145 compare censored baseline with completed candidate work under a limited file/read/write/directory filter.

The [current tree-byte attribution](archive-byte-attribution-9e74-to-4d3.md) and [metadata](archive-byte-attribution-9e74-to-4d3.json) record9e74 total8,898,754,001 logical bytes, of which8,388,291,532 are selected by the declared archive filename predicate (94.263664%);4d3 total8,925,489,283 /archive8,414,822,024 bytes (94.278552%). Both include111 split parts totaling6,858,661,143 bytes. These are Git-tree byte volumes, not runtime percentages or unique physical reads; no scientific archive payload is opened for this attribution. Historical7ab's94.252% remains a separate older-tree observation.

All20 current scaling rows preserve the unchanged three-phase checks. Compact scope remains173 files /3,218,714 bytes per phase across all manufactured cases, with three-phase wall0.034005–0.037491s. At128MiB archive payload, the full manufactured domain is206 files /137,437,560 bytes per phase and0.237899/0.231513s, versus compact0.037491/0.035699s. At fixed16MiB,32→512 extra files grows206→686 total files; full wall0.111225–0.111710→0.150000–0.155022s. Generation is outside timing and files are cached; Git timing varies independently.

The ordinary two-node sample does not establish full portable/live runtime. Before always precedes after; fresh processes do not establish cold OS caches. Sampled process I/O/RSS may overlap/miss children; partial active frames and missing top200 rows are unknown/lower bounds. Guest lscpu exposes4 CPUs and AMD EPYC9V45; this is reported virtual hardware, not authenticated physical CPU/provider. Diagnostic checkout metadata equality is separate from mandatory full-lane bytewise snapshots. Integrated [development checks](development-checks-integration-4d3f160.json) pass128 infrastructure tests in13.32s plus Ruff/strict all six/actionlint; complete final-head lanes and unchanged repeat are the external terminal gates below.

## Later-completed historical parent comparison

The earlier [63eb71c full CI52374394365](https://github.com/wa-pis/ariadnes-thread/actions/runs/52374394365) now has all four jobs successful: portable14,283.412612s (238.057min),12,384 passes +54 existing skips /12,438 selected. The [first d00 CI52376340236](https://github.com/wa-pis/ariadnes-thread/actions/runs/52376340236) records13,460.820923s (224.347min),12,393 passes +54 existing skips /12,447 selected. These completions arrived after earlier publication snapshots; the original pending snapshots remain truthful and the frozen be8 archive is unchanged. The [parent-controls completion manifest](parent-reuse-controls-completion-01.json) identifies the separately retained completion package; the earlier preliminary publication snapshot remains unchanged.

The [updated parent comparison](parent-reuse-analysis/summary.md) and [phase evidence](parent-reuse-analysis/summary.json) retain the same64 target nodes, with all setup/call/teardown phases passed, identical explicit Conda builds and the same recorded Linux kernel string, but different hosted runner identities:

| Preserved target work |63eb71c seconds |First d00 seconds |Observed change |
| --- | ---: | ---: | ---: |
|E46-entry aggregate setup |1,243.262632 |1,224.959333 |−1.47% |
|First native-ignition large setup |888.508080 |405.757950 |−482.750130s /−54.33% |
|Native-ignition aggregate calls |4,077.075840 |4,030.194899 |−1.15% |

The [complete ordered inventory comparison](parent-reuse-analysis/full-inventory-comparison.md) covers all five completed63/d00/be8 controls. All retain the same54 portable and48 live skip identities/phases, and every original63 node/order. D00 adds only nine guarded-template cases; be8 adds those nine plus the disappearing-environment-key regression. Exact be8 assertions/reasons/source qualification remain scoped to its historical receipts; these controls do not establish current9e74 coverage.

The selective setup reduction, together with the retained first-consumer construction and all actual replay/audit calls, supports removal of duplicate parent construction. Module setup ownership follows the first consumer, and different runner load/hardware/storage/cache still confound the wall comparison. It does not isolate a whole-suite causal share or qualify the new9e74/4d3 integration. No current recovery execution is performed by this comparison.

## Terminal publication without self-inclusion

After analyzing the actual new diagnostic, prepare one final documentation/evidence commit with its reviewed executable tree frozen, recheck actual remote-dev compatibility and publish only `fix/ci-performance`. Then run two complete normal CI validations on that one exact published HEAD: full portable/live, Ruff, strict OpenSpec and aggregate, with exact collections/skips, environment and complete before/after checkout equality. Keep all terminal receipts outside Git; committing a result into the checkout it measures would require another distinct HEAD. This is the publication-time snapshot; final branch readiness is determined by those subsequent two exact-HEAD Actions results and external receipts. The frozen report is not a perpetual statement that the branch remains unqualified after terminal checks complete. Any executable-source change invalidates carrying earlier receipts forward and requires applicable renewed qualification.

The report below preserves completed be8 observations and explicit limits. Its static/coverage receipts, before/after archive attribution and historical full-CI timings remain scoped to7ab→be8. Their historical readiness statements do not refer to4d3 or the future terminal HEAD.

---

# Historical completed be8 evidence (original measured source)

Historical status: both complete be8 CI runs pass on their unchanged original-source implementation. These actual measurements/receipts qualify be8 only; the new9e74 combination and final terminal HEAD are not qualified by them.

Measured implementation: `be8c0dd3413fc2f2eb96b91be83393f44749bd13` on isolated `fix/ci-performance`.
Exact performance/inventory baseline: `7ab4ec64bf8cd1c2abcbbb391792894710b15055`.

## Root cause and environment preparation

The pinned `conda-incubator/setup-miniconda` revision `fc2d68f6413eb2d87b895e92f8584b5b94a10167` reads its environment specification with:

```typescript
const sourceEnvironmentPath = path.join(
  process.env["GITHUB_WORKSPACE"] || "",
  inputs.environmentFile,
);
```

Its `src/env/index.ts:getEnvSpec` therefore joins an absolute input beneath the workspace. The second failed diagnostic tried to open `/home/runner/work/ariadnes-thread/ariadnes-thread/home/runner/work/_temp/ariadna-ci-performance-after/environment.yml`; `uv: command not found` followed environment creation failure.

The corrected diagnostic uses the workspace-relative `environment-file: environment.yml`. Before setup, byte comparisons require baseline/candidate environment files to match and require the tooling checkout's environment to match the candidate. Their Git blob is `fa352cb29ac68afaf1fc5aa1674d83f050195c1f`; environment SHA256 is `c2948772bfbe09677354f803d9ba79e4c78eb44c5916c98b8d58126832c0e4b7`.

One resolved environment serves both measured revisions. Each editable installation uses `uv pip install --no-deps --no-build-isolation --editable .`; the explicit Conda package listing is compared after each installation. Ordinary dependent steps retain normal success prerequisites. The two diagnostic steps that must continue after a failed test now require `steps.scientific_environment.outcome == 'success'`. Sanitization and evidence upload remain unconditional.

The later observer race was separate: pytest could remove `PYTEST_CURRENT_TEST` while a periodic profile snapshot iterated `os.environ.items()`. Redaction now snapshots key names and obtains values through `get(name, "")`. Every original secret spelling and URL rule remains unchanged; a deterministic disappearing-key regression preserves actual secret and URL redaction. Its light module check passed 51 tests in 3.87 s; global Ruff passed. Failed startup/instrumentation attempts remain evidence.

## Changes and integrity boundaries

- Compact genuine Git checkouts contain the complete byte-identical actual package and explicit artificial inputs. The maintained producer and independent auditor execute unchanged and hash the complete owned fixture domain.
- A single guarded session artificial ignition parent replaces repeated module construction. Every mutable consumer gets an independent copy. Source/member changes, additions, deletions, links, same-size/restored-mtime changes and cross-consumer contamination have dedicated negative tests.
- Sparse checkout applies only to reporting tools. The measured source checkout remains complete with `fetch-depth: 0`; required historical objects and full checkout hashes remain mandatory.
- The standalone lane refuses to start without a valid collection partition. Final completion checks validate the partition again. Real collection, starts, phase reports, JUnit, exit status, complete results and unchanged checkout snapshots remain mandatory.
- No existing CI timeout increased. No original test identity, assertion, selection rule, integrity check or scientific threshold was removed or relaxed.

Historical be8-versus7ab static review confirms byte/mode identity for all 170 production files, `environment.yml`, build/Make files and `moon_to_mars.py`. All 51 original test functions across the five modified baseline test modules preserve their arguments, full decorators/parameter expressions and 290 original assertion ASTs. Original `conftest` functions and live/archive/offline classifications are unchanged. See [final static review](final-static-review-be8c0dd.json).

## Coverage and existing platform skips

Authenticated baseline735 inventories contain 12,382 portable nodes, 532 live nodes and 53 archive nodes. Portable/live inventories are disjoint; all 53 archive nodes are retained in portable selection with their existing opt-in execution policy. The baseline has three real inventories; its 12,914-node union is constructed, not an invented fourth real collection.

All four final live/portable artifacts contain identical complete four-inventory collections: 12,980 total =12,448 portable +532 live, with 53 archive nodes. Every original node is retained in its original lane and order. The 66 added portable nodes are 24 observability, 13 performance, 6 scaling, 9 guarded-template and 14 compact-checkout cases. Live/archive inventories are byte-identical to baseline735. See [authenticated baseline](coverage-baseline/summary.json) and [completed exact comparison](coverage-comparison-be8c0dd-completion.json).

Linux live has 48 pre-existing platform-specific skips, not532 passes. Both final runs complete with 484 passes and the same 48 skipped identities, phases and reasons as baseline735: pinned native Time, constructed Time retained osx-arm64 qualification, and inspected Darwin/arm64 fenv/CSPICE ABI limitations. No new live skips appear.

Baseline735 portable timed out and has no final runtime summary; only 25 archive skips were observed before interruption. Complete run734 provides a separate compatible skip reference: 53 archive setup skips plus one call skip, `tests/test_trajectory_spk.py::test_spk_record_selector_matches_inspected_binary`, because no static SPK reader observation exists for Linux. That node exists in baseline735, and its entire test module plus Darwin/arm64 observation input are byte-identical across734/735/final. Both final portable runs have exactly these 54 skip identities, phases and reasons with zero additions/removals/changes. Do not assume 53-only portable skips or synthesize a complete735 summary. See [portable reference](coverage-baseline/runtime-portable-734-skips.json).

## Timing and causal attribution

| Check | Historical evidence | Final run1 | Final run2 |
| --- | --- | --- | --- |
| Full portable |735 hit its 300-minute test-step limit, incomplete;734 completed in 16,117.708582s on an earlier revision |9,367.964586s, 12,394 passes /54 same skips |10,552.528063s, 12,394 passes /54 same skips |
| Full live |735: 1,022.499226s, 484 passes / 48 existing skips |628.166154s, 484 passes / 48 same skips |789.809862s, 484 passes / 48 same skips |
| Ruff `src tests scripts` |Historical source evidence retained separately |SUCCESS in hosted quality job |SUCCESS in hosted quality job |
| OpenSpec1.12.0 `validate --all --strict --no-interactive` |Earlier evidence retained separately |SUCCESS in hosted quality job |SUCCESS in hosted quality job |
| Complete required CI aggregator |735 failed/incomplete |SUCCESS, all four required jobs |SUCCESS, all four required jobs |

All four final live/portable artifacts have identical complete checkout snapshot, full inventory and resolved Conda-list digests. Live explicit Conda SHA256: `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b`.

### Final controlled paired diagnostic

[Diagnostic52378465183](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378465183) completed with a failed job because the original baseline still times out. That failure is preserved. Candidate ordinary/counters/cProfile/strace passes all succeed; the full 115-node focus and all 20 manufactured scaling rows pass. No periodic observer warnings or environment-iteration `KeyError` occur in any final mode. Artifact SHA256 `560fe4c5af814a06774f9be28a5c8772af0dc0c54e92d25286c23601bf0edc38` matches the official GitHub digest. Baseline, candidate and tooling explicit Conda inventories are byte-identical; their digest also matches both final live runs.

| Ordinary fresh-process node | Baseline first | Candidate first | Baseline repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Precision success/point-consistency/6 |30.038457s, timeout |0.361374s, pass |30.038149s, timeout |0.350279s, pass |
| Step-only success/point-consistency |60.038486s, timeout |0.622069s, pass |106.272170s, pass |0.612682s, pass |

Precision improvement exceeds 83.12× /85.75× for the two censored baseline observations. Step improvement exceeds 96.51× on the censored first observation; the completed repeat pair measures 173.45×. These are two representative synthetic nodes, not a full-suite speedup estimate. Before always precedes after on one runner; fresh processes do not establish cold OS page caches.

| Ordinary workload resource | Baseline first /repeat | Candidate first /repeat |
| --- | ---: | ---: |
| Pytest wall seconds |90.585933 /136.872274 |1.510123 /1.510196 |
| User+system CPU seconds |24.304875 /40.052564 |1.297976 /1.287785 |
| wait4 max RSS MiB |107.91 /108.17 |51.77 /51.70 |
| Sampled tree peak RSS MiB |173.07 /191.75 |111.59 /85.60 |
| Sampled logical rchar GiB |66.130262 /112.018708 |0.166618 /0.168963 |
| Sampled kernel read_bytes GiB |65.379963 /100.995010 |0.006866 /0.000000 |

The baseline workloads remain failed/censored; candidate workloads finish successfully. `/proc` sums can overlap through parent/child accounting, miss final I/O and double-count shared pages. They are sampled observations, not unique disk traffic or physical allocation.

### Archive-byte contribution and separate costs

The authenticated baseline Git-tree metadata has 4,830 tracked blobs and 7,944,802,287 logical bytes. An explicit archive filename predicate (`.part` anywhere in the path, or suffix `.zip`, `.gz`, `.xz`, `.tar`, `.bz2`) selects 634 blobs totaling 7,488,132,656 bytes, 94.252% of tracked bytes. Split parts alone account for 96 blobs /5,958,502,267 bytes /74.999%. Three completed tracked-inventory rounds therefore stream at least 22,464,397,968 logical archive bytes per full artificial pattern, plus other files and explicit inputs. This attributes byte volume, not 94.252% of runtime. No scientific archive payload was opened or rehashed for this metadata analysis. See [archive-byte attribution](archive-byte-attribution.md).

The final separate counter pass observes 59,581,073,347 logical `_pin` input bytes before versus 67,794,876 after. All six producer freeze calls remain present; five baseline calls complete and one profile is partial, while all six candidate calls complete. Producer freeze inclusive wall spans total 87.342078s before versus 0.410832s after. Auditor `_pin` spans total 36.797713s before versus 0.055729s after. These nested/inclusive spans overlap with `_pin` and must not be added as independent runtime shares. Counter bytes omit other SHA constructors/member hashing and are not unique physical reads.

Separate cProfile retained SHA update exclusive wall time is 12.553015s before versus 0.032220s after; buffered-reader read exclusive wall rows total 33.300855s before versus 0.015044s after, with baseline rows missing from one retained process's top200. Outer import inclusive rows are 0.313564s /0.403064s; import reduction is not established. Observed Git subprocess lifetime totals are 2.306964s before /0.624729s after, with 18 /24 subprocesses. Compact fixture construction adds genuine Git work while eliminating unrelated archive reads. cProfile self time uses its default wall-clock timer, including waits; it is not CPU time. Missing top200 rows are unknown, not zero.

Observer overhead is separate: baseline cProfile retains 183,801 redaction calls with 10.679389s exclusive /80.890765s inclusive wall time and 95 snapshot calls; these occur only in instrumented runs. Ordinary speedup does not include that instrumentation. Selected strace calls fall from 367,112 censored baseline observations to 74,930 completed candidate observations; the filter covers `%file,read,write,getdents64`, not every syscall. These passes cannot replace ordinary timing or full qualification. See [full profile summary](profile-analysis-52378465183/summary.md) and its [structured evidence](profile-analysis-52378465183/summary.json).

### Focus and scaling

The final ordinary focus completes 115 tests with all 115 setup/call/teardown phases passed, no skips/failures, unchanged checkout metadata and 46.129473s workload wall time:

| Previously affected module | Completed nodes | Aggregate call seconds |
| --- | ---: | ---: |
| research_precision_campaign |44 |9.756486 |
| research_step_refinement_campaign |27 |16.618079 |
| research_common_entry_coast_campaign |20 |5.468445 |
| research_cutoff_state_coast |11 |4.631622 |
| research_departure_campaign |13 |5.227943 |

All20 final manufactured samples pass the unchanged three-phase pattern: producer-before, producer-after, independent auditor. Compact scope remains 172 files /3,201,663 hashed logical bytes per phase across all size/file-count cases, with three-phase wall 0.034664–0.036734s. The full manufactured domain grows from 205 files /3,202,781 bytes per phase at zero archive payload to 205 files /137,420,509 bytes per phase at 128 MiB payload; the latter takes 0.233983–0.234662s. At fixed 16 MiB payload, the file-count experiment grows 205→685 total files (32→512 extra files), with wall 0.053440–0.055007s versus 0.147206–0.148720s. The compact measurements stay near 0.035s.

These isolate byte and file-count sensitivity without weakening full-domain hashing. Generation occurs outside timing and generated files are cached; Git timing varies independently between cases. No exact percentage split of the entire CI delay is inferred. Reused artificial-parent construction and sparse reporting checkout are additional mechanisms. Full-lane parent/setup/preparation observations are now available below, but an isolated causal percentage for these components is not established. Each consumer still copies and performs its actual full run/audit.

The final portable observations are156.133/175.875 minutes versus268.628 minutes in the earlier complete734 reference:41.878%/34.528% lower observed elapsed. Live is38.566%/22.757% lower than735. These historical comparisons are not exact controlled full-suite speedup estimates. The exact735 portable run remained incomplete at its original300-minute limit; both final runs finish with that limit unchanged.

Historical full-suite durations and shorter final live durations are observations with source/environment/hardware/cache confounders. Baseline735's timeout censors its completion time. Run734 is an earlier complete reference, not the exact controlled baseline. No cache clearing occurred. The controlled paired diagnostic, rather than historical timing alone, supports causal attribution.

### Full-lane reused-parent observations

The [completed parent reuse audit](parent-reuse-analysis/summary.md) and its [structured phase evidence](parent-reuse-analysis/summary.json) verify all34 E46-entry and all30 native-ignition-entry nodes, each with passed setup/call/teardown, in both final portable runs. E46-entry aggregate setup is877.370512/934.283720s with call31.620091/36.581196s; native-ignition-entry setup is294.202646/333.562158s with call2,854.968031/3,025.411264s. The retained expensive genuine execution/audit work remains a substantial part of portable elapsed. The guarded shared parent removes one original construction; each mutable consumer still receives its independent copy and performs its original run/preflight/audit calls.

A module's first consumer owns the shared fixture's reported setup duration, so setup totals cannot be assigned solely to the fixture-definition module or added as independent savings. Final portable kernel strings differ (`Linux-7.0.0-1018-aws` versus `Linux-7.0.0-1020-azure`, both x86_64/glibc2.39), while399 resolved Conda package records are identical. These suffixes do not authenticate physical providers/CPU models. Hardware/load/filesystem/cache confound cross-run wall comparisons; no OS cache clearing or CPU/storage throughput measurement occurred. Only the two exactbe8 runs qualify the final implementation, not earlierd00 timings.

### Preparation, mandatory snapshots and console transport

The [retained CI step interval analysis](ci-step-timing-analysis/summary.md) and its [structured timestamp evidence](ci-step-timing-analysis/summary.json) separate reporting-tool checkout from the complete scientific checkout/history. Earlier63eb71c reporting checkout observations are 400–566s; finalbe8 observations are 1–4s. Final full source/history checkout still takes 101–159s, Conda setup75–87s and four complete collections33–45s; preparation to lane start remains235–285s. These are completed API step intervals on different hosted runners/revisions at one-second granularity, including network/storage/cache/scheduling variation. They support an observed preparation reduction after sparse tooling, not an isolated causal estimate for pytest or fixture reuse.

For the two completed final live lanes, API lane intervals656/816s exceed their recorded pytest processes628.166154/789.809862s by27.833846/26.190138s. This envelope includes both mandatory full checkout snapshots (4,860 members each), report validation and wrapper/scheduling work; there are no separate per-snapshot monotonic timers or full-lane CPU/RSS/hardware/storage measurements. Do not label the envelope as isolated hashing time. The linked interval analysis may retain an earlier snapshot state for portable rows; the completed portable result/phase evidence and completion receipts above take precedence. Portable lane-step envelopes are26.035414/40.471937s (API9,394/10,593s minus recorded pytest elapsed), likewise including both full snapshots and wrapper/report work rather than isolated hashing.

The [console transport analysis](console-transport-analysis/summary.md) and [structured retained-log measurement](console-transport-analysis/summary.json) establish another observed cost without changing output checks. An old partial finalbe8 log from run52378517425 retains consecutive parts1–870 of a declared993-part OEM-reader test line, spanning20.297734s between recorded timestamps and3,507,840 encoded payload characters. The mean interval across869 observed gaps is23.358ms. The unchanged console writer splits at4,032 payload characters and flushes each part. This is measured emission/ingestion time; runner scheduling, buffering, redaction and test activity are not isolated. The complete line ends outside the partial segment, so an extrapolated~23s is not an observed full-line duration. The stale segment is not live progress and supplies no remaining-suite-time estimate or whole-suite attribution.

## Completed implementation qualification and separate terminal-document step

- Run52378517425 portable: VERIFIED success, 9,367.964586s elapsed, 12,448 selected/JUnit cases =12,394 passes +54 identical existing skips; no omissions or lane changes, +66 infrastructure cases, unchanged complete checkout snapshot and resolved environment. Official artifact18094489885 SHA256 `914db309d78a985dcd14378908c9922e3daccb6256dbc0563e320c1c2d4a915e` verified. Full-lane CPU/RSS were not recorded by the uninstrumented normal workflow; separate diagnostic resource results above remain distinct.
- Run52378599911 portable: VERIFIED success on the same unchanged `be8c0dd`, 10,552.528063s elapsed, 12,448 selected/JUnit cases =12,394 passes +54 identical existing skips; no omissions/moves/new skips or changed reasons, +66 infrastructure cases, unchanged complete checkout snapshot and resolved environment. Official artifact SHA256 `93249efa1d7eeb4c3f1f23fbd34486f540c00effcf6adf9e11994c52110553e1` verified.
- Exact coverage comparison: VERIFIED for all four final artifacts. Every original node/order remains in its original lane; all 54 portable and48 live skip identities/phases/reasons are unchanged. See [completed coverage receipt](coverage-comparison-be8c0dd-completion.json), which records official artifact digests, exact counts, checkout/environment digests, run/job metadata hashes and baseline/static/independent receipt hashes.
- Both complete required CI aggregators: VERIFIED explicit success with quality/portable/live/aggregate all completed successfully on both runs of unchanged `be8c0dd`. Ruff and strict OpenSpec1.12.0 succeed twice.
- Final diagnostic52378465183: VERIFIED above. Job failure retains original baseline timeouts; candidate all modes/focus/scaling pass and observer warnings are absent.
- Historical be8 dev compatibility: its recorded21:42 UTC check found integrated docs-only16c64a2. Actual dev later advanced to production-changing9e74; current integration qualification and final publication checks are separate above.
- Historical be8 implementation readiness: the [completed independent audit receipt](independent-qualification-audit-be8c0dd-completion.json) has `complete: true`, all available checks passed, and no errors. Both unchanged full-CI successes and the completed exact coverage audit support implementation readiness. Existing Linux ABI exclusions and measured variability remain explicit. Do not use an older pending qualification draft as a final receipt.
- Terminal documentation-HEAD qualification: SEPARATE/FUTURE for the current9e74 integration. The two exact final published-HEAD runs and external receipts described above are not inferred from historical be8 success.

## Scope and compatibility

At historical be8 measurement, work remained in the isolated repair branch/copy. Heavy environment provisioning and all full scientific test lanes use independent hosted Linux runners. No researcher checkout, Git metadata, Conda environment, claims, outputs, native resources or process is modified by this task. No merge or push into `dev` occurs. Independent documentation commit `16c64a24b06ae73c5a7ef3f35bb7db0a8d0aee6c` was integrated into the repair branch; its E46 recovery decision/evidence remains preserved. Both previously published 0458 records remain unchanged under distinct full filenames. Final documentation explicitly distinguishes the CI-performance decision from the independent E46-recovery decision by title and full path; neither historical record is renumbered and immutable evidence is preserved.

This is infrastructure qualification. It does not create recovery authority, rerun retained mission observations, qualify changed E46 recovery production code, advance M3/task3.9, establish target closure or physical validation, or qualify Linux equivalents of Darwin-specific inspected ABIs.

## Deferred action/setup maintenance

Retained successful quality/live logs and the final diagnostic log report three existing maintenance warnings: pinned actions target deprecated Node.js 20 and the runner forces Node.js 24; `auto-activate-base` is deprecated in favor of `auto-activate`; and future setup-miniconda will stop treating `nodefaults` as the defaults-removal mechanism, suggesting `conda-remove-defaults: true`. They are observed compatibility/deprecation notices, not the current path failure or original baseline timeout cause. Both final quality and live jobs succeed with these warnings.

The [final qualification inventory](final-linux-qualification-01.json) records the archived raw logs in `final-linux-qualification-01.zip`. Their raw-log line numbers are cited below; the job links use the actual retained GitHub API URLs. The first final [quality job log](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425/job/162012705559) records the notices at lines 239/762/2489; the first final [live log](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425/job/162012706045) repeats them at 351/874/4907. The [final diagnostic log](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378465183/job/162012515553) also retains them at 522/1045/3716. Leave pins/settings unchanged through frozen qualification. A separate maintenance change can select supported action runtimes/inputs while preserving the explicit Conda environment and requalifying behavior; no such maintenance is claimed complete here.

## Actions links

- [Second failed startup diagnostic52371775910](https://github.com/wa-pis/ariadnes-thread/actions/runs/52371775910)
- [Exact baseline735 /51942750368](https://github.com/wa-pis/ariadnes-thread/actions/runs/51942750368)
- [Earlier complete portable reference734 /51917973634](https://github.com/wa-pis/ariadnes-thread/actions/runs/51917973634)
- [Final paired diagnostic52378465183](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378465183)
- [Final full CI run1 /52378517425](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425)
- [Final unchanged full CI run2 /52378599911](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911)
