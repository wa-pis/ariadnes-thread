Independent hosted qualification audit completed successfully for `be8c0dd3413fc2f2eb96b91be83393f44749bd13`.

The immutable machine receipt is `independent-qualification-audit-be8c0dd-completion.json`, SHA-256 `d2c3e24571fd16027fac20ba0d23c30d1b6fa4d7c2d5a333e3312f638ab9a294`. Its auditor is `audit_hosted_qualification.py`, SHA-256 `e294c3201a2a69993d1493564bb033d8411ee969c7de5ec2e972a99ae73afe51`.

| GitHub Actions run | Lane | Pytest elapsed, seconds | Minutes | Call passes | Skipped |
|---|---|---:|---:|---:|---:|
| [52378517425](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425) | portable | 9367.964586400 | 156.133 | 12394 | 54 |
| [52378517425](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425) | live | 628.166154199 | 10.469 | 484 | 48 |
| [52378599911](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911) | portable | 10552.528063045 | 175.875 | 12394 | 54 |
| [52378599911](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911) | live | 789.809862084 | 13.163 | 484 | 48 |

Both runs concluded SUCCESS at the exact same be8 revision, each with all four mandatory jobs successful: Python quality, portable regression, live regression, and Python quality and scientific tests. Ruff and strict OpenSpec log proof was checked independently; OpenSpec reported six passed and zero failed in both runs. Scientific jobs used separate GitHub-hosted Ubuntu 24.04 runners.

Each portable lane selected 12,448 nodes and each live lane selected 532 nodes. Their disjoint union is the full 12,980-node collection; all 53 archive nodes remain included. All four lanes passed the nine mandatory report gates, independent complete JUnit checks, runtime selection/order checks, real installed CLI and isolated import, actual TudatPy standard-kernel smoke, four history-admission maps, exact direct dependency pins, and pre/post collection partition gates. Original node/skip identities are covered by the separate node audit.

All eight full before/after checkout snapshots are semantically identical across both runs and both lanes, with exactly 4,860 tracked entries and clean initial Git status. A separate immutable comparison is `cross-run-full-snapshots-be8c0dd-complete.json`; canonical snapshot SHA-256 is `bb583064a7463681828db248ef5ced2cc247c7735b0b7431c7243e733c89a03f`. In every snapshot, all 189 selected source/reviewed configuration/executable file hashes independently match immutable be8 Git object bytes.

All seven retained explicit Conda records are byte-identical: four full-CI lanes plus the diagnostic resolved, before, and after manifests. Each is 33,405 bytes and records 399 package identities/builds. Raw manifest SHA-256 is `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b`; sorted package-URL SHA-256 is `5e4d5ebf8b07d07bba871131bb4974b338969f12c5214ae88bbbcc41a5730673`. All twelve direct environment.yml version pins match exactly.

| Official GitHub artifact | Bytes | SHA-256 |
|---|---:|---|
| validation-portable-52378517425-1 / 18094489885 | 4950820 | `914db309d78a985dcd14378908c9922e3daccb6256dbc0563e320c1c2d4a915e` |
| validation-live-52378517425-1 / 18086352555 | 2776400 | `8c963ca17c46b254cc73d346f04a655d3be15cb821e45c3c95179f3289a38f79` |
| validation-portable-52378599911-1 / 18097403688 | 4949909 | `93249efa1d7eeb4c3f1f23fbd34486f540c00effcf6adf9e11994c52110553e1` |
| validation-live-52378599911-1 / 18087146680 | 2776289 | `922f0fdfba2310f73b831c3a478df17b45377ab03194ac4be3a43b45306e45fe` |
| performance-diagnostic-52378465183-1 / 18086595941 | 3078260 | `560fe4c5af814a06774f9be28a5c8772af0dc0c54e92d25286c23601bf0edc38` |

For every artifact, official SHA-256, byte size, exact run/head provenance, ZIP CRC, extraction marker, and every extracted member were verified. The diagnostic run itself retains FAILURE because unrepaired baseline failures remain failures; its run conclusion is not used as full-lane qualification.

This receipt qualifies the exact be8 whole tree. A later evidence/documentation commit changes its whole-tree bytes and retains archive-growth coupling in full-checkout hash paths. That later published HEAD requires its own independent full-CI receipts. The reusable external auditor accepts that SHA and its two run IDs, streams all changed/added Git blobs including ZIP bytes, and protects completed receipts from replacement. Terminal receipts should remain external to avoid another tracked change.

Audit scope was read-only stdlib/Git-object inspection of retained evidence. No GitHub polls, CI dispatches, local tests/native checks, source edits, Git metadata mutations, or E46 resources were used by this auditor.
