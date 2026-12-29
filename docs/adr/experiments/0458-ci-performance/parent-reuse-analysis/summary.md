> Historical control qualification: these runs qualify their stated be8 implementation, not the later recovery integration or terminal publication HEAD.

# Full-lane parent reuse audit

| Run / revision | Portable state | Pytest s | Actions lane step s | Job s | Selected / started | Call outcomes |
| --- | --- | ---: | ---: | ---: | --- | --- |
| [52374394365](https://github.com/wa-pis/ariadnes-thread/actions/runs/52374394365) / 63eb71c | success; artifact retained | 14283.412611650001 | 14326.0 | 15275.0 | 12438 / 12438 | {'call:passed': 12384, 'call:skipped': 1} |
| [52376340236](https://github.com/wa-pis/ariadnes-thread/actions/runs/52376340236) / d00ed18 | success; artifact retained | 13460.820923426001 | 13499.0 | 13866.0 | 12447 / 12447 | {'call:passed': 12393, 'call:skipped': 1} |
| [52377245184](https://github.com/wa-pis/ariadnes-thread/actions/runs/52377245184) / d00ed18 | success; artifact retained | 10809.200341669999 | 10849.0 | 11203.0 | 12447 / 12447 | {'call:passed': 12393, 'call:skipped': 1} |
| [52378517425](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425) / be8c0dd | success; artifact retained | 9367.9645864 | 9394.0 | 9730.0 | 12448 / 12448 | {'call:passed': 12394, 'call:skipped': 1} |
| [52378599911](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911) / be8c0dd | success; artifact retained | 10552.528063045 | 10593.0 | 10918.0 | 12448 / 12448 | {'call:passed': 12394, 'call:skipped': 1} |

## Target module phases

| Run / revision | Module | Selected / started | Setup s | Call s | Teardown s | All phase outcomes |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 52374394365 / 63eb71c | tests/test_e46_entry.py | 34 / 34 | 1243.262632 | 29.723617 | 0.005243 | {'call:passed': 34, 'setup:passed': 34, 'teardown:passed': 34} |
| 52374394365 / 63eb71c | tests/test_native_ignition_entry.py | 30 / 30 | 893.282647 | 4077.075840 | 0.005038 | {'call:passed': 30, 'setup:passed': 30, 'teardown:passed': 30} |

Largest setup reports in 52374394365:
- `tests/test_e46_entry.py::test_actual_cold_entry_all_modes_use_complete_raw_qualification_and_independent_audit`: 1243.031510s, passed
- `tests/test_native_ignition_entry.py::test_full4398_per_profile_actual_cold_entry_and_independent_audit`: 888.508080s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[consumed]`: 0.229693s, passed
- `tests/test_native_ignition_entry.py::test_original_cancellation_is_persisted_without_later_profile[cancel-before-first-0]`: 0.226883s, passed

| 52376340236 / d00ed18 | tests/test_e46_entry.py | 34 / 34 | 1224.959333 | 30.207532 | 0.005158 | {'call:passed': 34, 'setup:passed': 34, 'teardown:passed': 34} |
| 52376340236 / d00ed18 | tests/test_native_ignition_entry.py | 30 / 30 | 410.469957 | 4030.194899 | 0.005067 | {'call:passed': 30, 'setup:passed': 30, 'teardown:passed': 30} |

Largest setup reports in 52376340236:
- `tests/test_e46_entry.py::test_actual_cold_entry_all_modes_use_complete_raw_qualification_and_independent_audit`: 1224.736169s, passed
- `tests/test_native_ignition_entry.py::test_full4398_per_profile_actual_cold_entry_and_independent_audit`: 405.757950s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[bridge]`: 0.211486s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[source]`: 0.210679s, passed

| 52377245184 / d00ed18 | tests/test_e46_entry.py | 34 / 34 | 943.664344 | 36.188520 | 0.004332 | {'call:passed': 34, 'setup:passed': 34, 'teardown:passed': 34} |
| 52377245184 / d00ed18 | tests/test_native_ignition_entry.py | 30 / 30 | 386.675753 | 3035.117543 | 0.003915 | {'call:passed': 30, 'setup:passed': 30, 'teardown:passed': 30} |

Largest setup reports in 52377245184:
- `tests/test_e46_entry.py::test_actual_cold_entry_all_modes_use_complete_raw_qualification_and_independent_audit`: 943.481622s, passed
- `tests/test_native_ignition_entry.py::test_full4398_per_profile_actual_cold_entry_and_independent_audit`: 373.934576s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[bridge]`: 1.814964s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[collector-source]`: 1.578705s, passed

| 52378517425 / be8c0dd | tests/test_e46_entry.py | 34 / 34 | 877.370512 | 31.620091 | 0.003737 | {'call:passed': 34, 'setup:passed': 34, 'teardown:passed': 34} |
| 52378517425 / be8c0dd | tests/test_native_ignition_entry.py | 30 / 30 | 294.202646 | 2854.968031 | 0.003931 | {'call:passed': 30, 'setup:passed': 30, 'teardown:passed': 30} |

Largest setup reports in 52378517425:
- `tests/test_e46_entry.py::test_actual_cold_entry_all_modes_use_complete_raw_qualification_and_independent_audit`: 877.220378s, passed
- `tests/test_native_ignition_entry.py::test_full4398_per_profile_actual_cold_entry_and_independent_audit`: 282.676747s, passed
- `tests/test_native_ignition_entry.py::test_preflight_applies_dispatch_resource_admission_before_any_arc[False]`: 1.549245s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[collector-source]`: 1.333070s, passed

| 52378599911 / be8c0dd | tests/test_e46_entry.py | 34 / 34 | 934.283720 | 36.581196 | 0.004271 | {'call:passed': 34, 'setup:passed': 34, 'teardown:passed': 34} |
| 52378599911 / be8c0dd | tests/test_native_ignition_entry.py | 30 / 30 | 333.562158 | 3025.411264 | 0.004102 | {'call:passed': 30, 'setup:passed': 30, 'teardown:passed': 30} |

Largest setup reports in 52378599911:
- `tests/test_e46_entry.py::test_actual_cold_entry_all_modes_use_complete_raw_qualification_and_independent_audit`: 934.109121s, passed
- `tests/test_native_ignition_entry.py::test_full4398_per_profile_actual_cold_entry_and_independent_audit`: 321.416906s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[review]`: 1.765848s, passed
- `tests/test_native_ignition_entry.py::test_authority_refusal_precedes_preparation_and_native[bridge]`: 1.692481s, passed


## Recorded portable environment and runner

| Run | Exact platform string | Runner name | Labels | Explicit Conda SHA-256 |
| --- | --- | --- | --- | --- |
| 52374394365 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` | GitHub Actions 1000066294 | ['ubuntu-24.04'] | `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b` |
| 52376340236 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` | GitHub Actions 1000066306 | ['ubuntu-24.04'] | `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b` |
| 52377245184 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` | GitHub Actions 1000066340 | ['ubuntu-24.04'] | `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b` |
| 52378517425 | `Linux-7.0.0-1018-aws-x86_64-with-glibc2.39` | GitHub Actions 1000066415 | ['ubuntu-24.04'] | `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b` |
| 52378599911 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` | GitHub Actions 1000066419 | ['ubuntu-24.04'] | `8900686a66efa163cfc1a2d319516aeab75c26de091e2b8079833e6dc351e22b` |

## Cross-run checks

- 52374394365 -> 52376340236: exact target node set equal `True`; Conda bytes equal `True`, resolved builds equal `True`.
- 52374394365 -> 52377245184: exact target node set equal `True`; Conda bytes equal `True`, resolved builds equal `True`.
- 52374394365 -> 52378517425: exact target node set equal `True`; Conda bytes equal `True`, resolved builds equal `True`.
- 52374394365 -> 52378599911: exact target node set equal `True`; Conda bytes equal `True`, resolved builds equal `True`.

## Limits

- Only retained complete artifact data gives phase durations; pending nodes/runs are never treated as passed.
- Timed pytest subprocess elapsed excludes full checkout snapshots but includes process startup and console drain; Actions lane-step/job elapsed includes additional work.
- Different hosted runners, hardware/load, resolved dependencies, filesystem and cache states confound cross-run wall comparisons.
- No OS cache clearing is performed or inferred. Regular lane artifacts do not record actual CPU model or storage throughput.
- Platform strings record kernel flavors; -aws/-azure suffixes suggest a provider but do not independently authenticate the physical provider or CPU model.
- Module setup totals attribute shared fixture construction to the first consumer, not necessarily to the fixture definition module.
- Template reuse removes one original construction; each consumer still copies and all original run/preflight/audit calls remain.
- A reduced second large setup must be interpreted together with preserved first-consumer and replay work; cross-run setup/time differences are not an isolated causal wall saving.
- Reporting-tool sparse checkout changes job preparation separately from pytest and target-module timings.
- Only exactbe8c0dd runs can qualify the final implementation; d00 metrics precede the observer-race fix.
