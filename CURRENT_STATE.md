# Current State

Updated: 2026-12-27. Scope: isolated `fix/ci-performance` branch.

## Active operational repair

[ADR0458](docs/adr/0458-isolate-synthetic-ci-cost-from-retained-archives.md) isolates CI performance work from the active E46.5 researcher checkout. Base and independently queried remote dev: `7ab4ec64bf8cd1c2abcbbb391792894710b15055`. This is a full self-contained APFS clone with separate Git metadata/inodes, no alternates, and a separate pinned development-tool Conda prefix/editable import. Full native provisioning and heavy tests belong on independent Ubuntu runners.

[Original hosted evidence](docs/adr/experiments/0458-ci-performance/forensics-report.md) independently compares runs 730/732/734/735. Run735 has 26 call timeouts, one shared fixture timeout propagated to 13 setup errors, one interrupted node and 3,673 unstarted nodes before its 300-minute step timeout. All 209 executed portable E46 tests passed; the incomplete suite is not qualification. Identical source/test trees in runs732/734 have different outcomes; actual solved environments differ. No single-factor attribution is yet measured.

Static inspection finds repeated whole-checkout freezes/audit hashes and redundant synthetic cold parent construction. Compact genuine synthetic checkouts and remote before/after profiling are implemented. Integrated local infrastructure verification passed 59 tests in 10.64 s; runtime improvement and preserved required full-suite coverage remain unverified. No timeout or scientific gate is relaxed.

Next: qualify profiling/fixture infrastructure, publish only the isolated repair branch, measure on independent Linux, then complete focused and full portable/live verification plus unchanged repeat success. No merge or push to dev, remote cancellation or history rewrite is authorized.

## Concurrent research is protected

Original research location `/Users/agrudin/dev/my/ariadna`, dev at `7ab4ec6`, pinned `space-nav` environment, resources, claims and outputs remain untouched. E46.5 is still running; its final audit and scientific outcome are separate. [ADR0457](docs/adr/0457-balance-proposal-blocks-with-strict-physical-gates.md) and its qualification remain valid only for their own unchanged source/runtime. No CI repair may inherit new scientific authority.

Candidate d0004-t0001, 2000/500 kg vehicle, forces/kernels/dates/profiles and original seam/profile 10 m / 1e-4 m/s / 1e-6 kg gates remain fixed. Actual unreset orbit 1000 m / .01 m/s, physical validation and M3/task3.9 remain open. Periodic automation remains PAUSED.
