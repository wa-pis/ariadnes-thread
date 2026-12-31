# 0458 — Isolate synthetic CI cost from retained archives

Date: 2026-12-27
Decision status: accepted within the user's isolated CI-performance authorization
Implementation: current9e74 integration and reproducible389-package provisioning measured at1a21a50; historical be8 qualified twice on Linux; terminal readiness requires two exact final-HEAD normal CI successes and external receipts
Scope / milestone: test infrastructure only; no M3 scientific gate is completed
Base revision: `7ab4ec64bf8cd1c2abcbbb391792894710b15055` (original historical measurement)
Current integrated dev target: `9e74fa07831fad3b283495308df186c7b9173f86`
Current measured diagnostic candidate: `1a21a50587699667fc27c4cd90d242dfb11d8ae7`
Related OpenSpec: [operational tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#ci-performance-isolation), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-isolate-synthetic-ci-cost-without-weakening-integrity)
Supersedes / Superseded by: none; ADR0454–0457 and all historical evidence remain unchanged

## Current verification snapshot

Subsequent exact141a29 normal runs [52477183163](https://github.com/wa-pis/ariadnes-thread/actions/runs/52477183163) and [52477303733](https://github.com/wa-pis/ariadnes-thread/actions/runs/52477303733) passed all mandatory jobs with authenticated external terminal receipts. Portable149.673/233.799min remains variable. The [follow-up measurement plan](experiments/0458-ci-performance/portable-variance-plan.md) preserves all19 remaining real freezes and measures their actual wall/CPU/bytes separately from global runner throughput. New observer code is pending fresh Linux/full-suite verification; historical receipts do not qualify it.

The [reproducible Linux report](experiments/0458-ci-performance/reproducible-linux-report.md)
and [authenticated package](experiments/0458-ci-performance/reproducible-linux-diagnostic-01.json)
record the current measured implementation. Diagnostic52471563542 successfully
reproduces all five389-package exports, uses the verified relative environment.yml,
and retains every original ordered test node/lane plus127 CI-only cases.
All candidate ordinary/instrumented passes,115 focused tests/all345 phases and
20 scaling rows pass. Its red status preserves original baseline timeouts.
The independent collection/provisioning audit passes27 original plus8 new gates.
Current pin input36.988GB→67.950MB is a censored logical-byte observation;
Git/import costs increase in this run and receive no reduction attribution.

The following documentation/evidence publication preserves measured executable,
test and workflow bytes. Two full normal CI successes on that exact final
immutable published HEAD, with authenticated inventories/skips/environment,
whole-checkout equality and independent runtime gates, remain the terminal
condition. Those receipts stay external; this is a publication-time snapshot.
No historical or diagnostic success is relabelled as that final qualification.
Original failure evidence and earlier source/environment generations below
remain scoped to their recorded revisions.

## Context and constraints

E46.5 continues in the original researcher checkout and pinned environment.
That checkout, index, history, environment, shared native resources, claims and
outputs must not be changed by this repair. Work uses a full self-contained
APFS copy-on-write clone, separate file inodes and Git metadata, no alternates,
and branch `fix/ci-performance` based on the actual remote dev SHA above.
Publication is restricted to that new branch; no merge or push to dev.

Initial source inspection finds two whole-checkout freezes in a cold precision
campaign and another inventory rehash in its independent audit. Synthetic
step fixtures also reconstruct identical genuine cold parent campaigns.
These are static amplification mechanisms, not measured attribution of every
CI delay. Runner and resolved environment variation must be measured separately.
Original runs 730, 732, 734 and 735 are retained and independently compared;
failures, fixture errors, cancellation and unexecuted tests remain distinct.

## Options considered

- Raise timeouts again: does not remove archive-size coupling; not selected.
- Cache digests by size/mtime or omit historical files from production freeze:
  rejected because neither preserves the original integrity contract.
- Move historical archives out of Git now: significant availability, custody
  and migration scope; deferred, with no history rewrite or data movement.
- Give synthetic cold tests genuine compact Git checkouts with byte-identical
  executable sources and their explicit artificial inputs, while retaining the
  whole-lane full-checkout verification: selected test-only boundary.
- Reuse authenticated immutable artificial parent capsules where each consumer
  has independent mutable inputs: selected only when negative independence
  tests establish that sharing cannot contaminate another case.

## Decision and rationale

Keep production source, scientific models, tolerances, optimizers and acceptance
unchanged. A compact fixture executes the actual unchanged cold module from
its own real package location. Its request repository must match that location;
do not mock source identity, freeze, hashes or the independent auditor. Keep
the default original repository for direct parent admission tests where needed
to preserve their original first-refusal path. An isolated bootstrap may select
the compact package before its first import; it must not preload a scientific
module or falsify `__file__`.

Copy and authenticate actual required source bytes, use real Git inventory and
content hashes inside that fixture, and retain every existing assertion and
test identity. Changes, additions, deletions, wrong-root requests, linked or
escaping inputs, and same-size/same-mtime content substitution must still fail.
Explicit historical-data tests continue to authenticate their actual artifacts.
The external CI full checkout/history and collection/start/completion/JUnit
gates remain mandatory; compact synthetic success is no scientific authority.

Profile before and after on an independent Ubuntu runner with one resolved
Conda environment and separate editable imports. Preserve raw timing, CPU,
RSS, I/O, hash/read counts, subprocess timings and pytest phases. Compare first
and repeated reads without clearing the research host's cache; report measured
cache evidence rather than calling an unobserved cache state cold. Scaling
experiments use isolated manufactured data. An instrumented run diagnoses cost
and cannot replace the ordinary complete required lanes.

On the busy Mac use only a separate pinned development-tool Conda prefix and
light checks. Do not install Tudat there: its resource post-link can write to
the researcher's shared resource directory. Full environment provisioning and
portable/live qualification run on independent runners.

## Consequences and revisit conditions

This changes synthetic fixture ownership and cold launch plumbing, not mission
behavior or E46.5 qualification. Additional compact-root and parent-capsule
tests are required. If a necessary production change emerges, preserve it as
a separately reviewed branch change and explicitly assess new qualification;
never insert it into the running research checkout. A dev advance requires a
compatibility assessment, not an automatic merge/rebase. Test-count reduction,
new skips, relaxed checks, hidden retries and unverified green claims are excluded.

## Evidence and verification

The [independent forensic report](experiments/0458-ci-performance/forensics-report.md)
and [machine summary](experiments/0458-ci-performance/forensics-summary.json)
authenticate the original API, Git tree metadata, small validation artifacts,
events, logs, JUnit where available and resolved Conda pins. A
[lossless archive](experiments/0458-ci-performance/before-archive.json) retains
all 93 original/derived files (97,335,459 bytes uncompressed, 26,122,918 bytes
compressed); every member is checked against its size and SHA256 inventory.
No scientific archive-pack payload was downloaded for this comparison.

Run735 has 26 call timeouts, one shared baseline setup timeout propagated to
13 fixture errors, one interrupted node and 3,673 unstarted nodes before its
explicit 300-minute step timeout. All 209 executed portable E46 nodes passed;
its absent final JUnit/result/after-snapshot are not synthesized. Runs732/734
have identical source/test/script/workflow trees but different outcomes and
different actual resolved dependencies. The same 25 matched precision nodes
have call medians 14.9101 / 30.0385 / 17.0791 / 30.0699 seconds across
730/732/734/735; timeouts censor completion times. Ten matching slow step
nodes measure 29.4669 / 80.5624 / 33.6581 / 98.6991 seconds. Added archive
parts between734/735 total 891,978,578 bytes. These observations establish
degradation and confounding, not the measured contribution of each cause.

Required before completion: independently retained original CI evidence,
controlled Linux before/after profile and scaling, focused original failing
groups, integrity/independence regressions, complete infrastructure module,
full portable and live on the same executable revision, Ruff, strict OpenSpec,
complete node inventories, and normal branch push verification. Repeat success
on the unchanged revision before claiming stability. No retained mission or
optimizer is rerun for this infrastructure task. All checks remain pending
unless their exact result is linked in the subsequent implementation record.

## Prepublication implementation check

The [local development record](experiments/0458-ci-performance/development-checks-01.json)
retains a single integrated run of the complete small CI-observability module,
profiling/scaling infrastructure and compact-fixture regressions: 59 passed,
zero failed/skipped, 10.64 s pytest wall time. This uses the isolated minimal
development-tool environment, not the full scientific environment. The
[lossless development archive](experiments/0458-ci-performance/development-checks-01-manifest.json)
also preserves the initial incorrect test-exception expectation and the earlier
priority warning; they are not erased by the subsequent passing checks.

The compact fixture copies the complete actual package and runs the unchanged
cold producer and independent auditor. Negative cases cover source identity,
file addition/deletion, same-size/restored-mtime substitution, a real 4 MiB
archive inside the checked domain, fixture independence, evaluator error and
interruption. Existing modified test-function names and decorators are identical
to base; full collected-node comparison remains required on Linux. No parent
cache is introduced. Production, environment/build metadata and the educational
model are byte-identical to base in the Git diff.

The separate Linux diagnostic uses one resolved Conda environment for both
revisions, ordinary first/repeat entries, separate counters/cProfile/strace,
exact node/phase/JUnit assessment, and an ordinary complete five-module focus.
Its manufactured matrix varies archive payload and file count while keeping
actual package source fixed. It measures the original two-freeze/one-independent-
hash pattern; it does not claim a full scientific audit or a cold OS cache.
Per-process I/O sums can overlap and samples can miss short-lived children;
logical pin-stream bytes exclude additional archive/member hash constructors.
Full required lanes, before/after Linux performance and unchanged repeat success
remain pending. Publication to the isolated branch enables those remote checks
and is not an implementation-completion or scientific-qualification claim.

## Diagnostic startup correction and recovery

[Workflow startup evidence](experiments/0458-ci-performance/workflow-startup-repair-01.json)
preserves the original run52160615219 at3928a19: failure before any job or
test started. Independent actionlint1.7.12, verified against official binary
digests/checksums, reproduces three unavailable `runner` context errors in
job-level environment definitions. The correction initializes paths from
`RUNNER_TEMP` through `GITHUB_ENV` in the first step; a new regression checks
context placement and initialization order. Corrected and existing workflows
pass semantic validation. The integrated infrastructure run passes all60 tests
in10.33s after an isolated editable import check. Full Linux measurements and
required lanes remain pending; no earlier failed run is retried or rewritten.

The Mac rebooted after the earlier session; the previous temporary CI clone
and tracked E46 PID are absent. A self-contained clone recovered the published
branch into a durable directory with verified source hashes and separate
inodes. Initial development-environment registration/cache failures and their
partial records remain in the new evidence; a distinct minimal prefix and
private uv cache resolve preparation. The original researcher checkout,
scientific environment, Q and automation are untouched; this task neither
restarts E46 nor claims a newly audited outcome for its interrupted run.

## Environment-path and inventory checks

[Second startup evidence](experiments/0458-ci-performance/environment-path-repair-01.json)
retains run52371775910 at ac81ce5. Checkout and disk preflight passed:
79,863,365,632 available bytes against26,653,381,023 required. The pinned
setup-miniconda implementation joins `environment-file` to the workspace;
its absolute input therefore caused ENOENT before resolving an environment.
Use workspace-relative `environment.yml` and require byte equality with both
measured revisions. Focus/scaling now require successful environment setup;
the original20 fallback system-Python scaling rows are retained but excluded
from the planned controlled comparison. No scientific calculation occurred.

CI now additionally collects the plain all inventory, preserving the existing
portable/live/archive collections and selection flags. It rejects missing,
empty, duplicate, overlapping, omitted or extra mandatory nodes and requires
archive nodes to belong to all. Enforcement precedes lane execution in the
workflow; standalone lane calls are not claimed to invoke this guard.
The full small infrastructure suite passes80 tests in13.69s; global Ruff,
strict validation and workflow semantics pass. Existing test identities are
preserved. Documentation-only branch pushes no longer repeat the benchmark.

Read-only inspection also finds a remaining whole-checkout hash path in
`research_continuous_cli._frozen`; actual complete-lane measurements must
determine whether further repair is needed. It is not silently optimized or
excluded. The repeated hash cost is test count times checkout bytes, not a
proven intrinsically quadratic algorithm. Full qualification remains pending.

## Standalone coverage and hosted strict validation

[Standalone guard qualification](experiments/0458-ci-performance/standalone-coverage-repair-01.json)
adds the same collection precondition to direct lane execution and rechecks it
in final report validation. Missing/omitted/overlapping inventories refuse
before pytest; a genuine artificial collection and portable run retain the
existing archive skip. All83 infrastructure tests pass in13.76s in a separate
development-only Python3.12.14 prefix. Global Ruff, strict OpenSpec1.12.0
(all six changes/specifications) and both workflow semantics pass locally.
The regular hosted CI also runs that pinned strict OpenSpec command.
No production sources, environment pins, original test identities, timeouts,
scientific gates or historical evidence changed. Hosted measurements and full
unchanged-revision qualification remain required.

## Independent artificial parent reuse

[Shared-template qualification](experiments/0458-ci-performance/shared-template-repair-01.json)
removes the duplicate ignition parent construction across native-ignition and
E46 test modules. One lazy session fixture retains the exact original builder
and independent qualification audit. Every consumer still copies the tree;
all preflight, run and audit operations replay the complete controlled pack.
A whole-content initial/final inventory guards the shared parent, including
stat-preserving changes, additions, deletions, directories and links. Tiny
cross-module subprocess regressions demonstrate one construction, independent
consumer inodes and fatal teardown after template corruption. The integrated
development-only suite passes92 tests in13.07s; global Ruff passes.

Regular CI's separate reporting-tool checkout now uses the pinned checkout
action's scripts-only sparse cone:223762 logical bytes rather than7971495368
at63eb71c. The measured source, full history, environments and all tests remain
complete. Network/runner timing and the parent construction saving are not yet
isolated measurements; they will be reported separately from archive-hash
attribution. Existing63eb71c runs cannot qualify these additional changes.

## Diagnostic observer race

The first corrected pinned diagnostics completed all candidate passes,
115/115 focused nodes and manufactured scaling. Baseline precision retains
its original30-second timeout and failed process status. Their cProfile
observer also exposed a periodic publication warning: pytest can delete
`PYTEST_CURRENT_TEST` during `os.environ.items()` redaction. Ordinary timing
is unaffected; incomplete periodic observation is disclosed rather than
represented as warning-free evidence.

[Observer qualification](experiments/0458-ci-performance/observer-redaction-repair-01.json)
uses a public snapshot of key names and tolerant value lookup, preserving
secret/JSON/URL removal. A deterministic disappearing-key regression proves
the failure and correction. All93 infrastructure tests pass in12.72s; Ruff,
strict all6 and workflow semantic checks pass. Corrected-revision Linux
profiling, complete lanes and unchanged repeated success remain required.

## Historical completed Linux qualification at be8


The [Linux qualification report](experiments/0458-ci-performance/linux-qualification-report.md)
and [final implementation receipt](experiments/0458-ci-performance/final-linux-qualification-01.json)
record the historical completed checks of exact implementation
`be8c0dd3413fc2f2eb96b91be83393f44749bd13`. The historical pending statements
and failed attempts above remain their original stage records. Both
[first complete CI](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425)
and [unchanged repeat](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911)
finish successfully with all four quality/portable/live/aggregate jobs.

| Check | Historical evidence | First be8 run | Unchanged be8 repeat |
| --- | --- | --- | --- |
| Full portable |735 incomplete at its unchanged300-minute limit; earlier734 completed in16,117.708582s |9,367.964586s;12,394 passed +54 existing skips |10,552.528063s;12,394 passed +54 same skips |
| Full live |735:1,022.499226s;484 passed +48 existing skips |628.166154s;484 passed +48 same skips |789.809862s;484 passed +48 same skips |
| Ruff `src tests scripts` |Earlier evidence preserved |Pass |Pass |
| OpenSpec1.12.0 `validate --all --strict --no-interactive` |Earlier evidence preserved |All six pass |All six pass |

All four final lane artifacts have identical complete checkout snapshots,
four-inventory collections and explicit Conda records. Every original node
retains its lane and order:12,382 original portable nodes plus66 new
infrastructure cases,532 unchanged live nodes and53 unchanged archive nodes;
the actual all collection contains12,980 nodes. No node is omitted and no new
skip or changed skip reason appears. The54 portable skips match complete734:
53 archive setup skips and one existing platform-observation call skip, whose
test module and observation input are byte-identical across734/735/be8.
Incomplete735 portable does not acquire a synthetic final result. Live retains
the same48 inspected platform/ABI exclusions. All51 original functions and290
assertion ASTs in the five modified baseline test modules, every original
decorator/parameter expression, production/environment/build/model bytes and
the full-checkout history/integrity gates remain preserved.

The [final paired diagnostic](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378465183)
retains a failed job conclusion because original baseline timeouts remain
failures. Every candidate ordinary/counters/cProfile/strace pass, all115 focused
nodes with every phase passed, and all20 manufactured scaling rows succeed;
the final observer is warning-free. Both revisions use one resolved399-package
Conda environment, byte-compared before/after editable installs. The relative
`environment.yml` correction and setup-success gating are exercised; failure
sanitation and upload remain unconditional.

Ordinary precision nodes exceed83.12x/85.75x improvement against censored30s
baseline timeouts. The step node exceeds96.51x on the first censored baseline
observation and measures173.45x on the completed repeat pair. Separate counters
observe59,581,073,347 logical pin-input bytes before versus67,794,876 after,
with one baseline profile partial. Metadata attributes94.252% of baseline
tracked bytes to the declared archive filename predicate, not94.252% of runtime.
The unchanged two-freeze/independent-auditor pattern hashes the complete owned
synthetic domain. Compact scaling stays at172 files/3,201,663 bytes per phase
and approximately0.035s for all three phases across manufactured payload/file
counts; the full128MiB-payload domain takes approximately0.234s. The report
keeps ordinary timing, instrumented overhead, nested spans, logical I/O and
selected syscall counts separate.

Parent reuse retains all34 E46-entry and30 native-ignition-entry nodes with
passed setup/call/teardown in both final portable runs. Their complete genuine
execution/audit work remains: native-ignition aggregate call time is
2,854.968031/3,025.411264s. Observed reporting-tool checkout falls from400–566s
in an earlier stage to1–4s in be8; scientific source/history checkout remains
full. A retained partial console line spans20.297734s for870 of993 parts;
its complete line duration and isolated transport contribution are unknown.
Neither observation establishes an exact whole-suite causal percentage.

Historical full-suite timings have source/environment/runner/storage/cache
confounders;735 portable is censored and734 is an earlier reference. Historical be8
portable elapsed is41.878%/34.528% lower than734 and live is38.566%/22.757%
lower than735 as observations, not controlled full-suite speedup estimates.
Fresh processes do not establish cold OS caches. Sampled process I/O/RSS can
overlap or miss children; full normal lanes do not record isolated snapshot
timers, CPU models or storage throughput. Existing action Node20/Node24,
auto-activation and `nodefaults` warnings are deferred maintenance. No timeout,
scientific threshold or integrity check is increased, relaxed or disabled.

At be8 qualification, publication remained confined to `fix/ci-performance`. Docs-only dev
`16c64a24b06ae73c5a7ef3f35bb7db0a8d0aee6c` was integrated into this branch with
the executable/environment tree unchanged. The independent recovery record
[0458 — Preserve interrupted balanced continuation and qualify durable recovery](0458-preserve-interrupted-balanced-continuation.md)
retains its distinct historical slug and evidence. The researcher's checkout,
Git metadata, Conda environment, processes, claims, results and resources remain
outside this work; no merge or push into dev and no E46/M3 scientific status
change occurs.

## Current dev integration measurement and terminal verification

Remote dev subsequently published recovery implementation
`9e74fa07831fad3b283495308df186c7b9173f86`, including three changed and one new
production module plus new recovery test cases. Its history and recovery
records are integrated only into the isolated CI branch. Historical be8
source/coverage/performance results remain valid for be8; they do not qualify
this changed executable combination or the independent recovery episode.

Candidate `4d3f160ae5b8786f7326a174d3d975099cf57517` retains all171 production
Git entries, environment/build pins and `moon_to_mars.py` byte/mode-identical
to current target9e74. These identity claims compare4d3 to9e74, not to7ab:
be8's earlier170-production-entry identity against7ab remains historical.
Both historical0458 filenames and every immutable recovery record remain
preserved. This CI task does not execute recovery Next actions or modify its
checkout, Git metadata, environment, processes, claims, results or resources.

The [new diagnostic52413056536](https://github.com/wa-pis/ariadnes-thread/actions/runs/52413056536)
compares baseline9e74 against candidate4d3 in the same byte-verified pinned
environment and genuine complete checkout roots. Before paired timings, it
editable-installs baseline then candidate with the original no-deps/
no-build-isolation options, records/prepares each actual environment, performs
real all/portable/live/archive collections and compares explicit Conda records.
The comparison authenticates all eight inventory-file hashes, validates both
partitions, requires every baseline node/order/lane and exact live/archive
inventories, and allows added nodes only in the five named CI-infrastructure
modules. Missing/invalid/duplicate/omitted/moved/reordered/unexpected nodes
produce retained JSON failure evidence and prevent ordinary paired profiling.
Focus/scaling still require successful environment setup; failure sanitation
and upload remain unconditional. Its actual hosted collection/profile result
is now verified by the independent27-gate audit; all checks pass with no
errors. Genuine all inventories are12,946→13,047 and portable12,414→12,515;
all101 additions are in the five permitted CI modules. Live532/archive53
ordered inventories and all32 new recovery cases are retained. The corrected
collection-only verifier preserves its initial failed receipt/code; it does
not change full-CI runtime-completion requirements.

The [integrated diagnostic inventory](experiments/0458-ci-performance/integrated-target-linux-diagnostic-01.json)
links the actual collection/static/profile/environment records. Both paired
revisions share five byte-identical389-package manifests, SHA256
`dd5fa8f047192ee8dca8c8ed2c7cf12a5ec602d675a850eb1eb06fbd82ec2843`.
Historical be8 used399 packages. All12 direct versions/builds/URLs remain
identical, but the transitive environment differs; comparisons across those
generations are confounded. Current precision lower bounds are85.90x/88.63x,
step196.70x/195.87x, with baseline timeouts preserved. All candidate modes,
115 focused nodes/all345 phases in44.236395s and20 scaling rows pass without
observer errors. Separate pin counts are62,550,456,653→67,949,625 logical bytes;
all six producer freezes remain, with censored/partial baseline observation.
Current archive filename shares94.263664%/94.278552% describe tree bytes, not
runtime. Full source and current archive attribution remain in the report.
No cold OS cache or exact whole-runtime causal share is inferred.

The new lightweight comparison suite passes48 tests in1.10s; integrated
development-only verification passes128 infrastructure tests in13.32s, global
Ruff, strict OpenSpec all six and actionlint. These supplement actual hosted
collections/profile; full final-head portable/live and unchanged-repeat
qualification remain separate terminal gates.
No timeout or scientific/integrity criterion is relaxed.

After this measured diagnostic and the final actual remote-dev recheck,
publish the final documentation/evidence commit without changing its reviewed
executable tree. Then verify two complete normal CI runs on that one immutable
published HEAD: full portable/live, Ruff, strict OpenSpec and aggregate gates,
with exact inventories/skips/environment and full checkout equality. These
terminal results remain separate external receipts outside Git so no result
is included in the checkout it measures. This document records the pre-freeze
snapshot; subsequent exact-HEAD Actions and external receipts determine
terminal readiness without another evidence commit. Neither be8 receipts nor
the4d3 diagnostic supply those terminal results. A changed executable tree
requires fresh applicable measurements and full qualification.

## Transitive-environment drift and reproducible provisioning

The two subsequent normal CI controls at `9c652a4386ad6f2ce5a8184a135b87f8a66e9530`
expose a separate preparation defect. Both live lanes pass484 tests with the
same48 historical skips, complete ordered532-node inventories and unchanged
5,101-entry checkouts. Their actual399-package manifest is byte-identical
between runners, SHA256 `9abbc68fe5803978b536fceb244c23f65932dce7c664b8648a54f87cb3a9dadc`,
but differs from the measured389-package `dd5fa8...2843` reference. All12 direct
versions, builds and URLs remain identical. This is transitive resolution
drift, not a failed scientific test or evidence of an isolated timing effect.
Those controls cannot satisfy the publication's exact-environment gate;
their results and the failed comparison remain retained, not relabelled.

Keep the original `environment.yml` byte-identical to both measured sources
and the current scientific target. Stage the authenticated389-package explicit
listing as `environment.yml` outside every source checkout, under RUNNER_TEMP.
Use the checked relative path from GITHUB_WORKSPACE, with exact recomposition,
instead of supplying an absolute path to the pinned action. The action's
`getEnvSpec` detects `@EXPLICIT` before YAML parsing regardless of filename;
its explicit provider uses `create --file`, avoiding a fresh dependency solve.
This is the supported explicit-file mechanism, not a replacement of the
scientific source specification. Pin Conda26.11.0 for the recorded export
format and verify the actual complete explicit listing before imports, native
smoke, measurements or tests. A mismatch fails preparation. No package safety
option or scientific/integrity criterion is disabled.

The stage verifies original-spec bytes, all12 direct pins, platform, approved
package URLs, unique identities and the whole recorded-lock SHA256. That SHA
authenticates the recorded URL listing; it is not a claim that the listing
contains per-package payload hash fragments. Stage/verification failure
receipts survive unconditional sanitation/upload, including the quality job.
Focus/scaling require both successful creation and successful environment
verification. New Linux measurements and two complete full CI successes on
one subsequent immutable HEAD are required before final readiness; neither
the historical be8 checks nor the environment-drift controls supply them.

Prepublication verification of this provisioning change passes all154 small
infrastructure cases in13.99s in the separate Python3.12 development prefix,
including26 new guards. Global Ruff, strict OpenSpec all six and semantic
validation of both workflows pass. An initial integrated run's152 passes and
two obsolete workflow-text expectation failures remain retained; the updated
tests require staging/creation/verification order and both dependency guards.
Independent review also required rejected report/output paths to leave every
source file unchanged and authenticated lock bytes to be reused without a
second unauthenticated read. No full scientific lane runs on the research host.


### Explicit-file installer and failure-handler correction

[Attempt52469411247](https://github.com/wa-pis/ariadnes-thread/actions/runs/52469411247)
at9447eaf preserves a genuine setup failure. Staging and relative-path handling
succeed, but the pinned action invokes `mamba create --file environment.yml`.
Mamba selects its YAML parser from the filename and rejects `@EXPLICIT`.
The action's Miniforge base-tool provider resets `useMamba=true` even when the
input requests false; that input alone would not correct this pinned version.
Use its supported fresh Miniconda installer path, `use-mamba: false`, no
Mamba-version input, and Conda26.11.0. Configure conda-forge and remove defaults
for the base-tool update. Conda26.11 also prioritizes filename detection; set
its documented configuration parameter through step-scoped
`CONDA_ENVIRONMENT_SPECIFIER: explicit` to select the explicit plugin before
filename detection. Its omitted `--format` uses a NULL default that preserves
the environment setting. This experimental parameter is coupled to the
reviewed, pinned Conda version; a version update requires revalidation. The scientific environment still comes exclusively
from the same authenticated389-package explicit listing; verify its complete
raw export before running dependent work. The original source YAML and all
12 direct builds/URLs remain unchanged.

The failed setup also leaves a Conda activation in the login profile. The
ordinary always-run sanitizer consequently fails before reaching Python;
its raw artifact and full failure log are retained. Run all four always-run
sanitizers with non-login Bash and host `python3`, retaining unconditional
upload. The actual failed control proves all five dependent measurement,
collection, focus and scaling steps skip. No measurement is inferred from
this attempt. Fresh hosted provisioning, controlled comparisons and both
full exact-HEAD qualification runs remain mandatory.
