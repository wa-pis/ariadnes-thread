# Completed full-suite coverage and timing comparison

| Run / revision | Portable pytest min | Live pytest min | Portable reported phase s | Portable process minus phases s | Platform / runner |
| --- | ---: | ---: | ---: | ---: | --- |
| [52374394365](https://github.com/wa-pis/ariadnes-thread/actions/runs/52374394365) / 63eb71c | 238.056877 | 16.945221 | 14096.467097 | 186.945514 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` / GitHub Actions 1000066294 |
| [52376340236](https://github.com/wa-pis/ariadnes-thread/actions/runs/52376340236) / d00ed18 | 224.347015 | 13.179144 | 13289.261511 | 171.559413 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` / GitHub Actions 1000066306 |
| [52377245184](https://github.com/wa-pis/ariadnes-thread/actions/runs/52377245184) / d00ed18 | 180.153339 | 10.469528 | 10679.830761 | 129.369580 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` / GitHub Actions 1000066340 |
| [52378517425](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378517425) / be8c0dd | 156.132743 | 10.469436 | 9252.053496 | 115.911090 | `Linux-7.0.0-1018-aws-x86_64-with-glibc2.39` / GitHub Actions 1000066415 |
| [52378599911](https://github.com/wa-pis/ariadnes-thread/actions/runs/52378599911) / be8c0dd | 175.875468 | 13.163498 | 10427.103478 | 125.424585 | `Linux-7.0.0-1020-azure-x86_64-with-glibc2.39` / GitHub Actions 1000066419 |

## Full node and skip identity

| Compared with 63eb71c | Lane | Original nodes removed | New nodes | Original order retained | Skip node/phase changes |
| --- | --- | ---: | ---: | --- | --- |
| 52376340236 | portable | 0 | 9 | True | 0 |
| 52376340236 | live | 0 | 0 | True | 0 |
| 52377245184 | portable | 0 | 9 | True | 0 |
| 52377245184 | live | 0 | 0 | True | 0 |
| 52378517425 | portable | 0 | 10 | True | 0 |
| 52378517425 | live | 0 | 0 | True | 0 |
| 52378599911 | portable | 0 | 10 | True | 0 |
| 52378599911 | live | 0 | 0 | True | 0 |

Added portable nodes (d00 first):

- `tests/test_immutable_test_template.py::test_actual_session_fixture_is_lazy_shared_across_modules_and_guards_teardown[False]`
- `tests/test_immutable_test_template.py::test_actual_session_fixture_is_lazy_shared_across_modules_and_guards_teardown[True]`
- `tests/test_immutable_test_template.py::test_copy_refuses_overlap_and_linked_parent`
- `tests/test_immutable_test_template.py::test_mutable_consumer_copies_cannot_contaminate_the_parent_or_each_other`
- `tests/test_immutable_test_template.py::test_shared_parent_guard_rejects_all_member_changes[addition]`
- `tests/test_immutable_test_template.py::test_shared_parent_guard_rejects_all_member_changes[deletion]`
- `tests/test_immutable_test_template.py::test_shared_parent_guard_rejects_all_member_changes[directory]`
- `tests/test_immutable_test_template.py::test_shared_parent_guard_rejects_all_member_changes[link]`
- `tests/test_immutable_test_template.py::test_shared_parent_guard_rejects_all_member_changes[stat-preserving-bytes]`

Additional portable nodes in be8:

- `tests/test_ci_observability.py::test_redaction_tolerates_environment_keys_disappearing_during_value_lookup`

All completed runs have all retained completion/partition/JUnit/checkout gates true; the JSON retains the exact outcomes and per-run authenticated inventory digests. Both exact be8 runs have the same complete ordered portable and live inventories and unchanged skip identities.

The difference between timed pytest process and summed reported phases includes collection/startup, report hooks and console handling; it is not an isolated console or I/O measurement.

## Limits

- This final comparison reads retained ordered pytest selections once after all five official artifact payloads were independently authenticated.
- Node inventories and unchanged skip node/phase sets confirm coverage identity; they do not alone prove assertion semantics.
- All full checkout before/after equality results and gate results are reused from the independent artifact audit; snapshots and ZIPs are not reopened.
- Timed pytest process elapsed includes startup, collection, report hooks and console drain in addition to reported test phases.
- Setup reports combine their requested fixtures; the removed duplicate builder has no isolated monotonic timer.
- Kernel flavor and runner IDs are recorded; actual CPU model, physical provider, storage throughput and OS cache state were not measured.
- Cross-run elapsed/setup differences remain observational despite equal Conda inventory and unchanged required target node IDs.
