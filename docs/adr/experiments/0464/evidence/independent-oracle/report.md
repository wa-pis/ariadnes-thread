# Independent assessment of the CI755 diagonal scaling oracle

This is a read-only mathematical assessment. No canonical files were edited,
no repository tests or optimizers were run by this reviewer, and no native
imports, ODE calls, claims, or Git mutations were performed. The companion
`oracle.py` imports only the Python standard library. It reads the other
reviewer's saved proposal JSON as data. The currently read source byte hashes
are in `analytic-calculation.json` and `mac-proposals-independent-calculation.json`.

## Finding

The analytic optimum used by the test is correct: both predicted block norms
are exactly **10 gate units**, i.e. **100 m** and **0.001 m/s**. These are not
physical closure claims: the unchanged physical gates are 10 m and 0.0001 m/s.
Only six controls affect this fixture. Their optimum is unique; the seventh
control is a null direction and is not uniquely determined by the objective.

The test's `2e-12` norm endpoint tolerance is not implied by either the
production exact convex certificate (`1e-7` objective accuracy) or the stronger
existing test requirement (`1e-10` objective gap). `SOLVER_FTOL=1e-16` is an
SLSQP stopping parameter, not a proved bound on an unscaled physical norm or
an active bound's coordinate error. Objective scaling changes finite arithmetic
and absolute stopping checks even though the exact minimizer stays fixed.

Recommended contract: preserve the existing **exact objective gap < 1e-10**,
independently compute its true value from exact offset words and the analytic
optimum, independently require exact primal feasibility, check that the
production weak-duality gap bounds the independent true gap, and reconcile
reported norms with the independently calculated affine residual at a
documented rounding bound. Do not require a selected command to reproduce
the optimum's decimal norm within an unrelated point tolerance.

## Exact problem, optimum, and dual witness

Let `z` be the seven normalized control offsets. This test has the nominal
gate-unit residual

```
r = (20+10*z0, 10*z1, 10*z2, 20+10*z3, 10*z4, 10*z5).
f = sum(r_i**2)/800.
```

The objective operands `1`, `0.5`, and the offsets' binary64 words are exactly
representable. Inside `|z_j| <= 1`, the first and fourth residual components
are at least 10. Their minima require `z0=z3=-1`; all remaining relevant
residuals require `z1=z2=z4=z5=0`. Thus `f*=1/4` and both block squared norms
are 100. Any `z6` in the feasible trust interval has the same objective.

At that point the gradient is `(1/4,0,0,1/4,0,0,0)`. For the two inequalities
`-z0-1 <= 0` and `-z3-1 <= 0`, choose multipliers `1/4`; choose zero for every
other inequality. Stationarity and complementarity are exactly zero. More
directly, this Lagrangian is

```
L(z) = 1/4 + ((z0+1)**2 + z1**2 + z2**2
             + (z3+1)**2 + z4**2 + z5**2)/8 >= 1/4.
```

This is a globally valid dual lower bound. The feasible point attains it, so
weak duality proves optimality independently of the production certificate.
For any positive objective scale `c`, multiply both the objective and these
multipliers by `c`; the optimum is unchanged. This covers all four requested
scales: 1/256, 1, 256, and 4096.

## Exact gap and quantitative implications

Set `d0=z0+1` and `d3=z3+1`. The true objective gap is the exact rational

```
D = (d0+d3)/4 + (d0*d0 + z1*z1 + z2*z2
                + d3*d3 + z4*z4 + z5*z5)/8.
```

For a feasible trust-box point every term is nonnegative. Therefore

```
0 <= d0,d3 <= 4*D
|z1|,|z2|,|z4|,|z5| <= sqrt(8*D)
0 <= N_b - 10 <= 40*D
```

where `N_b` is the exact nominal block norm. The last bound follows from
`N_b**2 - 100 <= 800*D` and division by `N_b+10 >= 20`.
The unchanged test gap requirement `D < 1e-10` therefore bounds each norm
excess by `4e-9` gate units: **4e-8 m** in position and **4e-13 m/s** in speed.
These are consequences of the explicit objective accuracy criterion. They
are not substituted mission acceptance gates.

For the production gap `G`, require exact `0 <= D <= G < 1/10**10`, decoding
`certificate.gap_fraction` rather than comparing only its rounded float.
Because the exact optimum is known, `D <= G` independently verifies that the
certificate's implied lower bound does not exceed `1/4`. This rejects an
overstated lower bound even if the production `passed` field is true.

## Independent feasibility

Require the exact Fraction values of all seven words to lie in `[-1,1]`.
For this fixture that implies strict physical-domain feasibility: both burn
durations lie in `[10,30]` s; their represented epochs remain strictly ordered
around the 100 s interior epoch; the maximum elevation magnitude is one
degree; and reserve is at least 1440 kg. All these margins are large compared
with binary64 spacing. The production domain feasibility result can remain
an additional check.

Independently calculate both rational residual squared norms and compare to
the squared actual response cap `20 - 4096*ulp(20)`. Fine and coarse matrices
are equal in this fixture, so this checks all four response constraints.
No rounding tolerance is needed for these exact rational comparisons.

The companion calculation also independently reconstructs all nine normalized
domain rows, fourteen box rows, four response constraints, multiplier signs,
stationarity, complementarity, and the exact box-supported weak dual bound.
It checks those values against the saved production receipt.

## Rounding and the original failure

The CI scalar `10.000000000002611` is the exact binary64 word
`0x1.40000000005bep+3`; its excess over 10 is 2.611244553918368e-12, exactly
**1470 ulps at 10**. Its physical size is 2.6112445539183682e-11 m or
2.6112445539183685e-16 m/s, depending on the block. Small size alone is not
an optimality or feasibility proof.

For this diagonal fixture each dot product has one nonzero term. Independently
reconstruct the two elementary rounded operations per residual component;
then calculate their squared norm with Fraction. For a reported positive
`h`, require the exact squared norm to lie between the squared predecessor
and successor binary64 values of `h`. Python's documented `math.hypot`
accuracy since 3.10 is below one ulp, making this a numerical implementation
check with a stated bound. The affine rounding difference from the nominal
exact residual can also be calculated directly as Fraction and added to the
hypot ulp bound. [Python 3.12 math documentation](https://docs.python.org/3.12/library/math.html#math.hypot).

The known excess is much larger than final norm-rounding error. The actual
Linux offset words are needed to attribute it quantitatively between a
slightly inward active bound and any off-axis residual. The CI traceback
alone does not preserve those words, multipliers, or KKT residuals.

## Saved Mac proposals independently assessed

Inputs are the other reviewer's complete `ci755-scaling-rca-01/mac-181.json`
and `mac-183.json`, each containing three repetitions of all four scales.
Their SHA256 values are retained in the independent calculation JSON.

| Scale | True exact objective gap | Stationarity infinity norm | Complementarity infinity norm |
| --- | ---: | ---: | ---: |
| 1/256 | 2.7755575615628914e-17 | 2.7755575615628914e-17 | 2.7755575615628914e-17 |
| 1 | 0 | 0 | 0 |
| 256 | 0 | 0 | 0 |
| 4096 | 0 | 0 | 0 |

The results agree across all three repetitions and both source generations.
All 24 selected commands pass exact independent feasibility, exact gap,
certificate lower-bound consistency, exact KKT reconstruction, and norm
rounding reconciliation. The combined affine-plus-hypot rounding bound is
2.4424906541753444e-15 for the first block at scale 1/256 and
1.7763568394002505e-15 otherwise. Scale 1/256 has a first coordinate one
representable value inward from -1. Scales 256 and 4096 returned SLSQP
status 8 and `success=False`, while the independently certified selected
command is the exact optimum. These observations support preserving
certificate admission independently of the solver success flag.

The pure calculation includes two falsifying specimens: one ulp outside the
active trust bound is rejected for infeasibility even if objective improvement
looks attractive; a feasible inward coordinate -0.999 is rejected for excessive
true objective gap. They do not run a solver or a repository test.

## Limits and separation from E47 scoped work

This oracle establishes correctness only for this analytic diagonal affine
fixture. It does not prove Linux output correctness without its saved point,
general seven-control trajectory optimality, model reliability, or physical
closure. It does not authorize or perform a physical run.

The scoped production interior margin issue identified by the parent is a
different question. Its proposed production change needs new source-bound
qualification under unchanged scientific acceptance criteria. It should not
be justified by this test-only oracle assessment. Combining the two changes
before one frozen full qualification can avoid repeated expensive suites
without carrying a receipt across changed source.
