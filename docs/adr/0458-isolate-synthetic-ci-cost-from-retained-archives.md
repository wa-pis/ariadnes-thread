# 0458 — Isolate synthetic CI cost from retained archives

Date: 2026-12-27
Decision status: accepted within the user's isolated CI-performance authorization
Implementation: test-only repair implemented; local infrastructure verified; Linux performance and full qualification pending
Scope / milestone: test infrastructure only; no M3 scientific gate is completed
Base revision: `7ab4ec64bf8cd1c2abcbbb391792894710b15055`
Related OpenSpec: [operational tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#ci-performance-isolation), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-isolate-synthetic-ci-cost-without-weakening-integrity)
Supersedes / Superseded by: none; ADR0454–0457 and all historical evidence remain unchanged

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
