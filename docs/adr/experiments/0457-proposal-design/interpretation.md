# Saved-model proposal prototype: relative objective is the smallest successful option

The relative-block objective **alone** produced a genuine SLSQP return with robust jointly improving fine and coarse predictions on the unchanged saved initial physical model. No nonlinear constraints, component bounds, new optimizer/backend, or new trajectory samples were needed. This is evidence for this saved instance, not a theorem that weighting always improves both blocks.

| Variant | Status | Function evaluations | Solver-call wall, s | Fine position reduction, m | Fine speed reduction, m/s | Original strict prediction predicates |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| A | 0 | 18 | 0.860759875 | 39.530 | 0.000000000 | False |
| B | 0 | 28 | 0.002060667 | 2,438,324,162.714 | 428.543099097 | True |
| C | 0 | 28 | 0.003193208 | 2,525,894,883.635 | -0.000000000 | False |
| D | 0 | 28 | 0.002961750 | 2,438,324,162.714 | 428.543099097 | True |

A: unchanged maintained `n.solve` with four directional halfspaces and exact final norm feasibility. It contracted the returned ray by 2^-26; predicted speed reduction became zero. B: relative-block objective alone, original physical/trust constraints. C: original objective plus four exact fine/coarse block-norm constraints; fine speed remains on its boundary (approximately −2.05e-12 m/s reduction), so the strict original gate correctly fails despite SLSQP status zero. D: relative objective plus those four constraints; predictions match B at displayed precision, with all four constraint values comfortably positive (about .3101/.6839). No measured benefit from D's extra constraints here.

B has status0/success, 28 iterations/evaluations in one batch, no ray contraction, exact represented `n.Domain` feasibility, and offsets

```text
[-2.0, -1.9999999999999998, 1.9999999999999996, -2.0, 2.0, -1.999999999999998, -1.3987924936910388]
```

Coarse reductions are 2,438,338,422.970130 m / 428.544703757646 m/s. Both fine reductions exceed the unchanged five-noise threshold; both coarse reductions are strictly positive. Original physical matrices, signed residuals, empirical noise and gates were never rescaled or rewritten. B/C/D retain actual raw optimizer returns, not fabricated `n.solve`/prediction-admission receipts. The strict physical prediction predicates were computed separately on their original data.

## Exact objective and minimum implementation

For the signed gate-normalized anchor `r` and fine matrix `B`, set each block scale to `s_b=max(1, ||r_b||)`. Evaluate the same quadratic objective/gradient on a temporary **objective workview** `r_i/s_b`, `B_ij/s_b`. The scales for this input are [1439328853.923319, 9788658.704565201]. Feed that workview through the existing `_common` and `_objective`; leave physical constraints, fine/coarse forecasting and actual acceptance on their original operands.

The smallest maintained change appears to be keyword-only `balance_blocks=False` in `n.solve`, an explicit balanced-objective recipe tag on new raw returns, and corresponding workview reconstruction inside `_audit_ledger`. The absent tag/default must retain the legacy behavior and receipt arithmetic. `_capture` already accepts the actual objective/gradient callables. Cold reconstruction must verify objective kind, derived block scales, common normalization, objective, gradient and progress against the frozen physical model/baseline. No generic user-supplied weights, weighted fake observation, Domain wrapper or nonlinear-constraint framework is needed for B. E46 calls the balanced option prospectively; historical E41/default callers stay unchanged.

An actual correction would still need both blocks to close or satisfy the existing >5-noise and >=25%-of-positive-forecast rule, eligibility, positive reserve and mass gates, full T2 followed by conditional T3 with actual coupled cutoff, profile agreement and unreset confirmation. For these forecasts, the quarter-prediction thresholds alone would be 609,581,040.678 m / 107.135774774 m/s of actual improvement unless closure occurs. None of that has been physically tested for this candidate. The existing native constructor/dynamic clock domain was not evaluated by this math-only prototype.

## Reproducibility and limits

Pinned Python3.12.14, NumPy1.26.4, SciPy1.17.1; SLSQP analytic gradients, ftol1e-14, initial batch64 with unchanged status9/32-ULP continuation/doubling. One BLAS thread. Every variant finished in one batch. A's timing includes first NumPy/SciPy import; B/C/D are warm timings, so this is not a timing benchmark between methods. No global iteration/time quota was added.

Only `numerics.py` was loaded directly under a temporary module name. A guard refused Tudat/SPICE and all normal `space_nav` package imports: no forbidden import was attempted or loaded. Variant A necessarily uses `n.solve`'s intrinsic pure prediction-ledger path; no physical/cold campaign auditor, qualification, test, native/SPICE operation or claim was executed. Zero new trajectory arcs. No repository/input/raw evidence writes.

Source/input hashes:

- `/Users/agrudin/dev/my/ariadna/src/space_nav/research_e41/numerics.py`: `45ec8e61b4e7a3cab972be2c4d1fcd0ac3834a84baa9e51bae6e319917371e93`
- `/private/tmp/ariadna-e46-recovery-retained-20261226/run/initial.json`: `d4d13f28f04b56982d4598320d3b25ec1f121ae3533f44fc6949fcf9d499339b`
- `/private/tmp/ariadna-e46-recovery-retained-20261226/run/observations/case-00000000/case.json`: `2079c52e194df2ca69a04b936488ea35d5995317e8409c994666be0a47530b3b`
- `/private/tmp/ariadna-e46-recovery-retained-20261226/run/observations/case-00000000/left/base.json`: `85aa0a2e4ad1a9950a9e84402e844c10f2da8987e752c8a8fda96eee5abe2818`
- `/private/tmp/e46-two-block-math-prototype-01.py`: `f1dc35b47917d7d4a46123ec04d6efd9ae4e3808ada3407887440d14d21193a2`

Full genuine raw returns, deterministic options, gradients, domain margins, strict predicate calculations and measured call resources: `/private/tmp/e46-two-block-math-prototype-01/report.json`, with per-return files in the four variant directories. Script: `/private/tmp/e46-two-block-math-prototype-01.py`; stdout/stderr are preserved beside it. These are temporary method-comparison artifacts, not qualification or scientific-result authority.

A production objective change requires its prospective method decision, exact new source inventory/review and applicable qualification before native execution. It changes neither current physical rank (still unknown) nor the meaning of the preserved cancelled/failed campaigns.
