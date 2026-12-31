# Linux receipts and open-block solver-margin review

This extends `report.md`; originals are preserved. This reviewer previously
derived the diagonal CI755 oracle and inspected the optimizer source in this
thread. This reviewer did not author the production margin candidate or its
new regression tests. The present calculations use only the Python standard
library; no source modules, optimizer, SciPy, native engine, ODE, claims, or Git
operations were invoked, and no canonical files were edited.

## Linux diagonal receipts

The actual existing files `ci755-scaling-rca-01/linux-root/linux-181.json` and
`linux-183.json` were read. Their SHA256 values are respectively
`1122e8c17ebfca1e72b67b6386cca1feb1e1546a97f2385756bb8027f1c962a7` and
`ca1523bc08e986a6ed469aa0fc98f67e9a126a9b61a3a462e660dcb1d0cd8a97`.
The other reviewer's runtime is x86_64 Linux under QEMU with the CI numerical
builds; its glibc 2.41 differs from original CI 2.39. It is a platform probe,
not an exact replay of the original GitHub runner.

All 24 selected commands (four scales, three repetitions, two generations)
pass exact independent box and response-cap feasibility, all normalized
constraint checks, nonnegative multipliers, independent true gap D <= exact
certificate gap G, lower bound <= 1/4, exact reconstruction of the certificate
gap/KKT diagnostics, and the adjacent-float norm rounding bracket.

| Scale | Independent true gap D | Certificate gap G | Stationarity infinity norm | Complementarity infinity norm |
| --- | ---: | ---: | ---: | ---: |
| 1/256 | 2.7755575615628914e-17 | 2.7755575615628914e-17 | 2.7755575615628914e-17 | 2.7755575615628914e-17 |
| 1 | 0 | 0 | 0 | 0 |
| 256 | 3.858025010572449e-15 | 3.913536161803736e-15 | 2.7755575615628914e-17 | 3.858025010572479e-15 |
| 4096 | 0 | 0 | 0 | 0 |

Each row agrees across all repetitions and both source generations. The largest
affine-plus-hypot rounding bound is 2.4424906541753444e-15 gate units. The
speed block at scale 256 has bound 1.9984014443252818e-15. Full exact fractions,
input hashes, offset words and checks are in
`linux-proposals-independent-calculation-01.json`.

The original CI755 traceback identified the second block: fine norms were
`[10.0, 10.000000000002611]`. Thus its excess was in speed units,
2.6112445539183685e-16 m/s. The original CI passed proposal admission, which
shows the production 1e-7 certificate passed; the stricter test gap assertion
followed the failing norm assertion and was not executed. Original CI offset
words, exact gap and KKT cannot be inferred from that traceback. This Linux
probe did not reproduce its exact scale-4096 discrepancy.

## One-line margin candidate

A byte-level comparison of the saved source snapshot and candidate confirms
the only production change is open-block `SOLVER_INTERIOR=1e-10` to `1e-12`.
`CLOSED_SOLVER_INTERIOR=1e-8`, exact gap tolerance 1e-7, objective, physical
caps, domain, measured scope/radius, noise/progress gates, and auditor formulas
are unchanged. This is a changed production numerical source and needs a new
source-bound qualification before use; an old qualification cannot be carried
across it.

The compact fixture is an exact recursive projection of the full saved model,
baseline and domain operands. Its reference retains only column uncertainty;
omitted reference metadata is not a differing numerical operand. The first
calculation artifact `margin-independent-calculation-02.json` used an overly
strict whole-dictionary comparison and reports false for that projection
field; version 03 corrects the comparison to recursive projection and reports
true. Both artifacts are preserved; the numerical certificate calculations
are identical.

The independent Fraction reconstruction in
`margin-independent-calculation-03.json` matches both saved exact gap fractions
and rounded objectives. Both points are exactly feasible in the original
constraint set, have nonnegative multipliers, exact zero inactive controls,
strict represented physical-domain feasibility and positive represented
reserve 159.9337131971999 kg.

| Quantity | Saved old point | Saved candidate point |
| --- | ---: | ---: |
| Fine-position multiplier | 1815.2316809251295 | 1815.8043010975132 |
| Exact fine-position slack | 9.999995388133178e-11 | 9.999109758196914e-13 |
| Fine-position complementarity | 1.815230843764453e-7 | 1.8156426506080073e-9 |
| Total complementarity | 1.816131839294761e-7 | 1.816245882188019e-9 |
| Restricted-box supporting correction | 1.0472659277091628e-11 | 1.0657704507087454e-12 |
| Exact convex weak-duality gap | 1.816236565887532e-7 | 1.8173116526387276e-9 |
| Unchanged tolerance | 1e-7 | 1e-7 |

For nonnegative multipliers and a feasible point, every complementarity term
and every box-support term is nonnegative. The old fine-position product
alone exceeds the full acceptance tolerance. This quantitatively explains why
an interior solver point can be feasible and nearly stationary yet fail the
certificate. Reducing the artificial open-cap cushion moves its slack by about
100 times and reduces that obstruction by about 100 times. The candidate is
accepted by the unchanged original convex certificate, not by relaxing its
tolerance or the physical cap.

The normalized margin corresponds to approximately 0.8847136868446995 m of
position cushion at 1e-10 and 0.008847136868446995 m at 1e-12 for this case.
The candidate position gain is only 0.008846682008645246 m above the unchanged
five-noise progress floor. This is an admissible affine forecast, not measured
physical progress or a rigorous curvature bound. Actual T2/T3 evaluation and
the empirical uncertainty screen retain their roles.

## Regression review and residual risks

The saved fixture and scalar analytic family provide complementary evidence:
the saved case represents actual numerical operands, while the scalar family
has an independently solvable constrained optimum. The closed coarse-cap case
checks that the separate closed-block margin and original cap still bind.

The first candidate test reran the historical solver and asserted exact
`offset_hex` and certificate equality with the saved Mac output. That is a
portability hazard of the same kind being removed from the CI scaling test.
The root's revised contract is sound: preserve and hash the saved historical
receipt, independently verify its failed exact gap and large complementarity,
compare original mathematical operands under the two margin settings, then
run only the new generator and assert feasibility, unchanged certificate,
scope/domain, raw return and progress requirements. Exact replay of optimizer
output words belongs in an explicitly pinned-runtime historical replay.

The scalar fixture has normalized position residual `(1-e*x, b*x)` and speed
residual `1-5*x`, with e=0.001. Its upper original-cap root u is approximately
0.0199997992743597825952. The derivative of its convex objective at u is
approximately -4.4990050182137701824, so it is decreasing throughout the
feasible interval and u is the unique relevant constrained minimizer. For any
feasible x <= u,

```
u-x <= (f(x)-f(u))/(-f'(u)) <= certificate_gap/(-f'(u)).
```

Thus `gap < 1e-8` implies a distance below 2.222713679917227e-9; it does not
imply the initial test's unrelated `abs=2e-9`. Replace that point tolerance
with the derived gap/distance condition. An 80-digit Decimal root can be
turned into a rigorous rational bracket: choose adjacent decimal rationals
around it and independently verify the exact quadratic's signs on the upper
branch. Then bound the objective or distance using that bracket. This keeps
the scalar oracle independent of the production solver/certificate.

A fixed 1e-12 cushion cannot ensure success for arbitrary large multipliers.
The preserved stress case at e=1e-5 still fails honestly, with gap about
4.4998e-7. Exact fail-closed certification prevents that numerical limitation
from dispatching an uncertified command. This candidate is a measured remedy
for the actual saved obstruction, not a global convergence guarantee.

No obstacle was found in the mathematics of the one-line change or its saved
candidate certificate. The regression portability and derived scalar oracle
changes above should precede one fresh combined full qualification.
