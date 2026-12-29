# Reproducible Linux diagnostic and frozen-head qualification

Publication-time record, 2026-12-29. Scientific target:
`9e74fa07831fad3b283495308df186c7b9173f86`; measured implementation:
`1a21a50587699667fc27c4cd90d242dfb11d8ae7`.
This publication changes documentation/evidence only. Its executable,
test and workflow tree must remain byte-identical to that measured revision.
Two subsequent complete normal CI runs on the one final published HEAD,
with independent source/artifact/runtime authentication, determine terminal
readiness. Those terminal receipts stay outside Git to avoid another
self-including, unqualified evidence commit. They are not claimed here.

## Environment preparation

The original [failed diagnostic52371775910](https://github.com/wa-pis/ariadnes-thread/actions/runs/52371775910)
passed an absolute environment-file to pinned setup-miniconda
`fc2d68f6413eb2d87b895e92f8584b5b94a10167`. Its `path.join` prepended
GITHUB_WORKSPACE, producing the reported nested-path ENOENT. Later dependent
commands then attempted to use missing `uv`. The repair authenticates the
original scientific YAML in both measured checkouts and tooling before
staging, computes a relative action input, and verifies its exact recomposition.
Ordinary dependent steps retain success conditions; focus/scaling require
both successful creation and successful actual-environment verification.

Original YAML bytes remain SHA256
`c2948772bfbe09677354f803d9ba79e4c78eb44c5916c98b8d58126832c0e4b7`.
The earlier controlled 9e74/4d3 diagnostic used 389 packages, while later 9c652a4
normal controls resolved 399 despite identical 12 direct versions/builds/URLs.
Their resolved SHA `9abbc68fe5803978b536fceb244c23f65932dce7c664b8648a54f87cb3a9dadc`
fails the measured-reference gate. Preserve that drift and its successful live
tests separately; it establishes neither a scientific failure nor an isolated
timing effect. The [earlier report](linux-qualification-report.md) retains the
historical399-package qualifications and first389-package comparison.

The new Linux-only explicit listing is the original measured 389-package
export, 32668 bytes, SHA256
`dd5fa8f047192ee8dca8c8ed2c7cf12a5ec602d675a850eb1eb06fbd82ec2843`.
The helper authenticates that entire listing, original YAML, all 12 direct
pins, platform, approved URLs and unique identities before any staging.
It stages outside every source checkout under RUNNER_TEMP as
`environment.yml`; the actual verified relative input is
`../../_temp/ariadna-ci-environment/environment.yml`.

[Attempt52469411247](https://github.com/wa-pis/ariadnes-thread/actions/runs/52469411247)
retains a second preparation failure. The action recognizes explicit content,
but its Miniforge base-tool provider enables Mamba, whose filename-based YAML
parser rejects it. A false use-mamba input alone does not prevent that override
at this action pin. The supported recipe uses a fresh Miniconda base,
Conda 26.11.0, use-mamba false, conda-forge without defaults, and step-scoped
`CONDA_ENVIRONMENT_SPECIFIER: explicit`. This pinned Conda parameter selects
the explicit plugin before filename detection. Official installer/Conda source
reviews and the real Linux command are retained in the evidence package.

The failed setup also inserted activation of a nonexistent environment into
the login profile, preventing the old always-run sanitizer from reaching Python.
All four failure sanitizers now use non-login Bash and host Python3; uploads
remain unconditional. The failed control proves all five dependent measurement,
collection, focus and scaling steps skipped. Its full log and raw artifact
remain retained. No measurement is inferred from that failure.

Actual complete Conda export must match the canonical listing before imports,
native smoke, tests or measurements in every job. The listing fixes package
URLs/versions/builds; it contains no package-payload hash fragments. Installer
package safety options are unchanged. Latest base-installer behavior and the
experimental format setting require review when upgrading; exact target
verification fails preparation on drift.

## Current controlled measurements

[Diagnostic52471563542](https://github.com/wa-pis/ariadnes-thread/actions/runs/52471563542)
successfully stages, installs and verifies the recorded environment. All five
actual exports are byte-identical to the 389-package reference. Both source
imports and historical-object inventories are independently verified.
The guest reports four CPUs, AMD EPYC 9V74, Linux 7.0.0-1020-azure/x86_64,
glibc 2.39; this is guest-reported hardware, not physical-provider attestation.

| Ordinary call | Baseline first / repeat, seconds | Candidate first / repeat, seconds |
| --- | ---: | ---: |
| precision success path | 30.050621 /30.051249, timeout failures | 0.792873 /0.394082, passed |
| step-refinement success path | 119.465498 /119.349142, timeout failures | 0.891615 /0.737780, passed |
| two-node process elapsed | 150.208643 /150.115737, failed | 2.318628 /1.713019, passed |
| process CPU user+system | 47.278239 /48.072996 | 1.621425 /1.573851 |

Observed timeout-phase / successful-call ratios are 37.90/76.25 for precision
and 133.98/161.76 for step, rounded downward. These are empirical censored-duration
ratios. Timeout cleanup/reporting overhead is not separately bounded, so no
counterfactual completed-baseline speedup bound is proved. Baseline durations
include fixture work where present and remain failures rather than completed
runtimes. The [display/scope correction](reproducible-bound-rounding-correction-01.md)
binds the original preserved derived text and raw ratios without changing them.
The process sample is two representative nodes, not a complete lane.
Candidate ordinary first/repeat, counters, cProfile and syscall passes all pass.
Baseline failures remain failures and consequently keep this paired workflow
red. The diagnostic is operational; full normal CI supplies the green gates.

## Attribution and scaling

The main observed mechanism is repeated hashing/reading of unrelated retained
archives in artificial test checkouts. Actual production code and independent
auditors remain unchanged; artificial inputs now belong to genuine compact
Git checkouts containing the complete required executable sources. Hashes
still read content, with added/deleted data, same-size/restored-mtime edits,
wrong roots, escaped inputs and mutable-fixture contamination tested.

Counter-mode `_pin` input is 36,987,742,497→67,949,569 logical bytes, a 544.34-fold
observed reduction; SHA updates 55,494→3,281. The baseline observes 4 producer
freeze calls/3 completed with 2 partial process profiles; the candidate completes
all 6 freeze calls with no partial profile. These are unequal censored work
records. The reduction is not a claim about unique physical I/O or an exact
ordinary-runtime percentage.

Retained exclusive cProfile wall time for hash updates is 10.655607→0.038486s;
buffered reads 32.539805→0.019812s. These are wall-clock rows, including waits,
and cannot be added to nested freeze/audit spans or called CPU fractions.
Instrumentation snapshot/redaction overhead is reported separately.
Current Git counter lifetimes increase 0.435835→0.836858s (12→24 subprocesses),
and outer import inclusive time increases 0.324397→0.465559s. Thus this run
does not support a Git/import reduction claim. Selected strace calls decline
332,278→75,149; that is the retained file/read/write filter, with baseline
timeouts, rather than all system calls or equal completed work.

Exact Git size metadata assigns 8,388,291,532/8,898,754,001 baseline bytes and
8,480,967,786/8,996,063,484 candidate bytes to the declared archive predicate:
94.263664% and 94.274210%. These are byte shares, not time shares.
All 111 split parts /6,858,661,143 bytes remain unchanged. No scientific archive
payload was read on the research host to obtain this metadata.

All 20 manufactured scaling rows pass with no scientific imports. At 128MiB
unrelated archive payload, the original three real hash phases take
0.289275/0.289198s versus 0.039445/0.038781s compact: 7.33/7.46 times.
Adding 128MiB costs 0.254694/0.254561 extra CPU seconds in the full fixture;
adding 480 files at fixed 16MiB costs 0.039147/0.039124 CPU seconds and
0.002549/0.002739 Git wall seconds. Data generation is outside timing.
Cache is not cleared; first/repeat is execution order, not a cold-OS-cache claim.

Separate historical controls demonstrate guarded reuse of a genuine artificial
parent: native fixture setup 888.508→405.758s while its call work remains
4077.076→4030.195s. Different runners limit attribution of whole-lane changes.
Sparse reporting-tool checkout removes an unrelated second full-tree checkout;
measured source/full history remain complete. These earlier controls retain
their own environment/source scope in the earlier report and packages.

## Coverage and integrity

All 115 tests from the five formerly affected modules pass, with all 345
setup/call/teardown phases passed in 58.897186s. No observer-thread warnings or
environment-iteration KeyErrors occur in any diagnostic pass.

| Actual ordered collection | Baseline | Candidate | Added | Removed |
| --- | ---: | ---: | ---: | ---: |
| all | 12946 | 13073 | 127 | 0 |
| portable | 12414 | 12541 | 127 | 0 |
| live | 532 | 532 | 0 | 0 |
| archive | 53 | 53 | 0 | 0 |

All original node order and lane assignments are preserved. Live/archive lists
are byte-identical; all 127 additions belong to the five permitted CI modules.
All 32 current-dev recovery cases are retained. The independent audit passes
all 27 original gates plus 8 provisioning/recipe guards; its seven preparation
checks pass. This verifies test inventory preservation, not a code-coverage
percentage measurement.

All 171 production Git objects, original environment/build/model inputs and
scientific gates equal current dev 9e74. The independent recovery status body,
recovery ADR/evidence, claims/runtime/resources and scientific execution remain
outside this task. Both historical0458 filenames retain their distinct scope.
Normal-CI timeouts equal the user's last-known ac81ce5 values.

The separate development prefix passed 154 small infrastructure tests;
the final workflow module passed 48 tests after the backend/format correction.
Global Ruff, both workflows' actionlint and strict OpenSpec all six pass.
Earlier failed local text expectations, the first provisioning failure and
the first derived-text correction remain preserved with their original bytes.
No native/scientific suite was executed on the research host.

## Final immutable-head gate

After this evidence-only publication, require two complete normal CI runs
on its exact unchanged HEAD: full portable/live, Ruff, strict OpenSpec all six
and aggregate job success. Authenticate all six job provisioning proofs and
all ten actual Conda exports against the 389-package reference. Check all 16
ordered inventory vectors against this actual candidate collection, all 32
recovery call passes in both portable runs, every started/report/JUnit/exit
gate, and eight complete before/after checkout snapshots with exact full-tree
and Git/status/index equality. Require the exact historical 54 portable and 48
Linux live skips, including their reasons and unchanged skip-bearing modules.
The old skip reference's extracted events/snapshots must match its four
authenticated official artifact ZIPs before comparison.

Generic source/ZIP authentication, preserved runtime gates, new provisioning
guards, timing analysis, actual remote-dev/fix identity, and a final human
report are separate terminal receipts. Fresh auditor cores are rerun for
every invocation; completed sibling success files are not a cache. Poisoned
cache and physically altered historical-member controls are retained.
Existing published evidence manifests remain immutable; this publication uses
a new manifest. No final readiness is inferred from a historical be8 success,
an environment-drift control, or this diagnostic alone.

Remaining limits include runner/network/cache variability, historical Linux
ABI/platform skips, latest bootstrap-installer drift, and 19 retained full-tree
freeze passes in other authentic tests. Full-lane CPU/RSS and individual
snapshot timings are not recorded; whole-lane observations cannot isolate
their causal shares. No timeout, integrity check or scientific criterion is
relaxed to address those limits.

The base update also emits a nonfatal failed-export warning about a certifi
CA-bundle path. The retained configuration shows `ssl_verify: True` before
and after; subsequent package creation and all five exact exports succeed.
That sequence establishes no persistent TLS failure in this run; the precise
warning emitter is not established here. Preserve it for bootstrap maintenance,
alongside the action's deprecated auto-activate-base input and forced Node24
execution of Node20 action pins. No certificate verification option is disabled.

## Evidence

- [Authenticated raw diagnostic package](reproducible-linux-diagnostic-01.json)
  and [ZIP](reproducible-linux-diagnostic-01.zip), including official API/ZIP/logs,
  raw profiles/scaling, primary-source reviews, failures and reproducible auditors.
- [Actual collection/provisioning audit](reproducible-collection-audit-1a21a50.json).
- [Current attribution](reproducible-profile-interpretation-52471563542.md)
  and [machine record](reproducible-profile-interpretation-52471563542.json).
- [Measured source review](reproducible-static-review-1a21a50.json).
- [Independent current-profile review](reproducible-profile-review-1a21a50.json).
- [Censored-ratio correction](reproducible-bound-rounding-correction-01.json).
- [Publication member manifest](reproducible-publication-manifest-01.json).
