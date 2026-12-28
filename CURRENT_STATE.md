# Current State

Updated: 2026-12-29 (Europe/Samara). Scope: isolated `fix/ci-performance`.

## Active operational repair

[CI ADR0458](docs/adr/0458-isolate-synthetic-ci-cost-from-retained-archives.md) isolates performance work from E46.5. Original measured base: `7ab4ec64bf8cd1c2abcbbb391792894710b15055`. Actual remote dev advanced to docs-only `16c64a24b06ae73c5a7ef3f35bb7db0a8d0aee6c`; that history/documentation is integrated into this CI branch. Production, environment/build pins and moon_to_mars.py remain byte-identical to the original base.

Work uses `/Users/agrudin/ariadna/ci-performance-20261228/continued-source`, with separate APFS inodes/Git metadata, no alternates, and its own development-only `runtime-continued` Conda prefix/editable import. Full provisioning/heavy tests run on independent Ubuntu runners.

[Original hosted evidence](docs/adr/experiments/0458-ci-performance/forensics-report.md) preserves runs730/732/734/735. Run735:26 call timeouts,13 shared-fixture setup errors, one interrupted node and3673 unstarted tests before300-minute timeout. Its209 executed portable E46 tests passed; the incomplete suite is not qualification. Historical identical source trees had different outcomes/solved environments, so timings alone do not quantify causes.

Relative environment.yml is byte-verified against baseline/candidate before setup. Dependent diagnostics require successful setup; failure sanitation/upload remain unconditional. All/portable/live/archive collections form a checked mandatory partition, enforced before standalone lane execution and in final verification. The old20 fallback system-Python scaling rows are retained and explicitly unqualified.

Compact genuine synthetic checkouts preserve original producer/auditor and all integrity assertions. The new lazy session ignition template retains full construction/audit once, guarded whole-content before/after; every consumer still gets an independent mutable copy and performs its actual full run/audit. Reporting tools use a scripts-only sparse checkout; measured source/history/tests remain full.

Local development verification:93 infrastructure tests passed in12.72s; global Ruff, strict OpenSpec all6 and actionlint pass. Hosted63eb71c Ruff/strict passed; [full lanes](https://github.com/wa-pis/ariadnes-thread/actions/runs/52374394365) and [paired profile](https://github.com/wa-pis/ariadnes-thread/actions/runs/52374394374) are in progress. These cannot qualify subsequent changes. Both corrected diagnostics completed115/115 focused tests and all candidate passes; baseline precision remains a preserved30s failure. A periodic profiler redaction race from disappearing pytest environment keys is now fixed with deterministic secret-preserving coverage; final corrected-revision hosted checks remain required. Controlled Linux before/after, full focus/portable/live, exact inventories and successful unchanged repeat remain pending. No timeout or scientific gate is relaxed.

Next: publish only this branch and qualify the integrated revision; analyze every failure, retain evidence, then repeat successful checks unchanged. No merge/push INTO dev, cancellation or history rewrite is authorized.

## Independent E46.5 recovery

[Recovery ADR0458](docs/adr/0458-preserve-interrupted-balanced-continuation.md) and its original inventory are integrated unchanged from16c64a2. It records interrupted-run custody and a separate durable-recovery design; this CI task does not perform that recovery or inherit scientific authority. Concurrent published0458 records are identified by their complete distinct slugs; neither history nor immutable evidence is renumbered.

The main recovery checkout, Git metadata, environment, processes, claims, results and resources remain outside this task. All scientific criteria and M3/task3.9/physical_validation/target_closure status remain as recorded by the independent recovery. Periodic automation remains PAUSED.
