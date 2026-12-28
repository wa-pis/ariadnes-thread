# Current State

Updated: 2026-12-28. Scope: isolated `fix/ci-performance` branch.

## Active operational repair

[ADR0458](docs/adr/0458-isolate-synthetic-ci-cost-from-retained-archives.md) isolates CI performance work from E46.5. Base and independently queried remote dev: `7ab4ec64bf8cd1c2abcbbb391792894710b15055`. This continuation uses `/Users/agrudin/ariadna/ci-performance-20261228/continued-source`, a self-contained APFS copy with separate Git metadata/inodes, no alternates, and its own `runtime-continued` development-only Conda prefix/editable import. Full native provisioning and heavy tests belong on independent Ubuntu runners.

[Original hosted evidence](docs/adr/experiments/0458-ci-performance/forensics-report.md) compares runs730/732/734/735. Run735 has26 call timeouts, one shared fixture timeout propagated to13 setup errors, one interrupted node and3673 unstarted nodes before its300-minute timeout. All209 executed portable E46 tests passed; the incomplete suite is not qualification. Identical source/test trees in runs732/734 had different outcomes and solved environments. Historical timings alone do not quantify each factor.

Compact genuine synthetic checkouts and paired profiling are implemented.3928a19 failed workflow parsing; ac81ce5 reached setup but its absolute environment path failed. c6261b0 uses a byte-verified relative file, gates dependent diagnostics on setup success and verifies the all/portable/live/archive collection partition. Its [new diagnostic](https://github.com/wa-pis/ariadnes-thread/actions/runs/52373683370) is in progress. The old20 system-Python scaling rows are retained and explicitly unqualified.

This continuation adds the collection precondition to standalone lane calls, rechecks it in final reports, and runs pinned strict OpenSpec in normal hosted CI. Local checks:83 infrastructure tests passed in13.76s; global Ruff, strict all6 and actionlint pass. Runtime improvement, full focused/portable/live success and unchanged repeat are pending. A remaining continuous-CLI whole-tree hash path is under inspection. No timeout or scientific gate is relaxed.

Next: publish only this branch, complete controlled Linux profiling and full hosted qualification, analyze every failure, retain evidence, then repeat successful checks on unchanged sources. No merge/push to dev, cancellation or history rewrite is authorized.

## Concurrent research is protected

The main E46.5 recovery proceeds separately. This CI task does not inspect or change its checkout, Git metadata, Conda environment, processes, claims, results or native resources. It does not restart research or infer a new scientific outcome from earlier session state.

ADR0454–0457, vehicle/force/kernel/date/profile identities and scientific acceptance gates remain unchanged. This infrastructure repair creates no new scientific authority and completes no M3 gate. Periodic automation remains PAUSED.
