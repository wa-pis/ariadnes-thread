# 0435 — Retain the single lunar departure seed campaign

- Date: 2026-12-22 (Europe/Samara)
- Decision status: accepted, preserve one consumed campaign.
- Verification: independently audited; confirmed lunar departure initializer.
- Scope: E36.3, `d0004-t0001`, M3/task 3.9 remains open.
- Measured revision: `7d44be79d66f0d5371fd8afe5435c75e650eb6a9`.
- Related: [ADR0434](0434-design-lunar-departure-seed-search.md), [E36 OpenSpec tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e36--screen-finite-burn-lunar-departure-seeds).

## Observations

The preserved [process receipt](experiments/0435/process.json) hashes the
original worker outputs, logs and attempted-row evidence. The
[pre-dispatch inputs](experiments/0435/inputs.json) freeze the scenario,
full model resources, exact original reference and command roster.
Original final audit:
[cold verifier](experiments/0435/audit.json); selection:
[T2 audit and shortlist](experiments/0435/shortlist.json).

| Measure | Retained result |
| --- | --- |
| T2 / T3 row records | 18 / 1 |
| Native arc attempts in returned rows | 38 |
| Entered without a returned row | none |
| Worker elapsed wall time | 1316.025 s |
| Completed T2 rows | 18 |
| Guard / TNW / technical row refusals | 0 / 0 / 0 |
| Ranked finalist | A-9 |
| Outcome | confirmed lunar departure initializer |

The [command comparison](experiments/0435/comparison.csv) adds azimuth,
elevation, burn duration and both profile endpoints to the original
[command table](experiments/0435/commands.csv). The sampled
[lunar height](experiments/0435/height.svg) and [point-mass energy](experiments/0435/energy.svg)
plots report measured samples. No claim follows for the intervals
between guard checks, the remainder of the transfer, or the Mars target.

The finalist used 20° TNW azimuth, 15° elevation and 2614.516239 s of thrust. Lowest sampled altitude during the T2 burn: 95.375201 km.

T2 finalist at one day: **9.22373e+07 m** M2 position miss, **993.151 m/s** speed miss; Moon-relative radial speed 1806.27 m/s, lunar energy 1.6012e+06 J/kg, arrival dry-mass reserve 198.22 kg, and a one-day ranking score of 1.25979e+08 m.

T2 ranking leaders by velocity weight: 0.5×: `A-9`, 1×: `A-9`, 2×: `A-9`. Eligible T2 rows: 18.

The shorter burn scored better in 9 of 9 matched directions. This is a fixed-grid comparison only.

| T2 command | M2 position difference (km) | M2 velocity difference (m/s) | One-day score (km) |
| --- | ---: | ---: | ---: |
| A-5 | 169895.279 | 1882.684 | 235210.446 |
| A-9 | 92237.350 | 993.151 | 125979.329 |
| B-9 | 92273.073 | 1001.775 | 126514.029 |

T2/T3 differences at exact native coepochs (gates 10 m, 0.0001 m/s and 0.000001 kg):

- ignition: 0 m, 0 m/s, 0 kg; passes unchanged comparison.
- cutoff: 4.82525e-05 m, 5.69438e-08 m/s, 6.36646e-12 kg; passes unchanged comparison.
- horizon: 0.00570314 m, 6.80553e-08 m/s, 6.36646e-12 kg; passes unchanged comparison.

## Decision and rationale

Retain the measured first-burn and coast outcome alongside the analytical
refusal in ADR0434. The archived retrograde seed and ideal fixed-point
branches are controls; none of them was rerun. A full transfer solve or a
change to ignition phase would test a different question and was deferred.

## Consequence and revisit conditions

Stop after this campaign. No repeated run, alternate candidate, optimized
transfer or Mars burn was admitted. The measured one-day comparison tests
numerical agreement across two step profiles with the same model. It only
qualifies the command as a lunar departure initializer; physical accuracy,
full-transfer closure and flight safety still need separate evidence. A subsequent proposal would need
an explicit selection and its own endpoint contract.

## Evidence and verification

Disposition is based on the original receipts and their SHA-256 digests.
The archived raw rows retain native histories, checked and rejected operands
when available, and exact binary64 boundary states. Code and configuration
were frozen during execution. This evidence-only update does not rerun the
qualification suites; those passed at the measured revision (10,843 portable
passes, 42 historical skips, 520 live passes) and are recorded in ADR0434.
