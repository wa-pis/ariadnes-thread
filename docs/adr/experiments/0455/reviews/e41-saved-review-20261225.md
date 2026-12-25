# Saved E41 trajectory and optimization review

Scope: independent read-only review of original saved artifacts. No project imports, tests, native calls, SPICE, optimization, propagation, receipt admission or consumed campaign/audit invocation. No repository changes. Detailed numerical result and all source hashes: `e41-saved-review-20261225-c.json` (SHA256 `4b01ec2c800f84b06f3feef6457f14224847bb2d716aa817069802b3f5b44821`).

## Independently verified observations

All 399 retention pins match (288,790,046 bytes); all 386 original process pins match. Retention descriptor SHA256: `1258c686886de592781d6fc4621d06cf9dd255b07bc9616983b7521b62736c86`. Raw burn/coast joins, sampled no-refusal fields, endpoint words, same-command T2/T3 cutoff and epochs were checked directly for cases0/30/31. Candidate is `d0004-t0001`; public states are SI, SSB/J2000, TDB seconds since J2000.

| Accepted physical point | Profile | Position seam m | Speed seam m/s | Mass seam kg | Cutoff reserve kg |
| --- | --- | ---: | ---: | ---: | ---: |
| E40 baseline | T2 | 17106240981.91845 | 1514.2306006934073 | 1.6302692529279739e-10 | 198.21969738475934 |
| E40 accepted / E41 anchor | T2 | 15663230377.587221 | 1239.5425136584613 | 1.6416379367001355e-10 | 193.78361041683388 |
| E41 accepted case30 | T2 | 14393288539.423601 | 978.8658704760733 | 1.6484591469634324e-10 | 189.25153835915376 |
| Same accepted point, case31 | T3 | 14393288536.86498 | 978.8658700196405 | 1.9258550310041755e-10 | 189.25153835915376 |

Case31 is a numerical-profile confirmation of case30, not another accepted correction. Exact Fraction differences of the raw endpoint operands, followed by Decimal norms, reproduce the requested control values. Computing the norm after rounding individual signed differences changes the accepted speed norms by one ULP; the original scientific norm correctly avoids that intermediate rounding.

E41's one accepted correction improves position 8.107790076% and speed 21.030068780%. Fine predicted remaining norms were 14,325,377,063.759356 m and 980.7336048756151 m/s; actual reductions were 94.923847408% and 100.721665420% of prediction. Both blocks remain far above 10m / 0.0001m/s gates. There was no forward orbit confirmation.

Cutoff mass is 689.2515383591538kg, dry mass500kg. The accepted correction consumes an additional4.532072057680125kg. Reserve is12.616769224% of the original1500kg usable propellant, equivalent to835.165619392s at the unchanged0.226603602884kg/s mass flow. Positive reserve does not prove sufficient energy to close the remaining seam.

## Available response and constraints

The complete stored6x7 response belongs to the **E41 anchor before case30**, not the current accepted point. Central-difference reconstruction of both matrices matches their saved binary64 entries exactly. Independent stdlib Jacobi diagonalization confirms singular values approximately `[90300808.5493,12400444.8740,9761365.1528,1995911.0476,931980.1512,132369.4976]`, resolved rank6, condition682.187438634 and empirical singular floor1701.314046389. Conditioning depends on row gates and variable scales and is not a physical invariant.

Physical column norms per E41 normalized control unit:

| Control unit | Position m | Speed m/s |
| --- | ---: | ---: |
| Lunar azimuth1deg | 623053368.7 | 71.68220 |
| Lunar elevation1deg | 517075537.6 | 50.49823 |
| Lunar duration10s | 429722279.6 | 53.03480 |
| Mars azimuth1deg | 151056.8 | 98.28215 |
| Mars elevation1deg | 149291.3 | 93.29508 |
| Mars duration10s | 25456.8 | 13.43492 |
| Mars cutoff phase1deg | 405862.3 | 173.66585 |

The accepted affine subproblem uses all seven trust-box bounds (offsets approximately `[-1,-1,+1,-1,+1,+1,-1]`), while coupled fuel, elevations and epoch ordering have positive slack. SLSQP returns success/status0 after39 iterations and39 objective evaluations. This supports radius growth1→2 under the existing rule; it does not demonstrate global convergence.

At case30, only8 stencil observations are complete before fine negative lunar-elevation case39 refuses the original native epoch boundary. Lunar azimuth coarse/fine and lunar elevation coarse are available; a full current Jacobian, rank and condition are unavailable. No second solve or correction occurred. E42/E43 subsequently diagnose a new reproduced mismatch without retroactively attributing every historical operand; E44 supplies a separate accepted endpoint construction. Consumed E41–E44 phases must remain preserved.

## Measured historical cost and useful reuse

E41 aggregate:4362.544916s wall /4360.694052s CPU,154 new arcs plus4 archived arcs reused,40 observations including1 partial. Process payload is288,736,209bytes before its receipts. The wrapper's native call is4367.491928s and separate cold audit47.082474s. Peak RSS and cost isolated to one accepted correction were not measured in that ledger; aggregate includes a partial next response.

Current E41 whole-observation cache does not cache independent derivative branches: every new trial recomputes both halves. Final forward confirmation can reuse an authenticated forward prefix. Raw stored evidence contains158 compressed arc occurrences with114 distinct hashes. In the initial28-point stencil, **44 of112 attempted arcs are identical forward-prefix computations to the already available anchor**:12 arrival-angle/phase probes each repeat3 left arcs, plus4 Mars-duration probes repeat2 left arcs. Prospective correct reuse would leave68 of112 arcs, a39.2857% arc-count saving for the historical topology; this is not a measured wall-time saving or an E45 cost projection.

Reuse E41's mathematical method and existing shared engines rather than build a new optimizer: `research_e41/numerics.py:121,274,422,567,620,651` (exact domain, response diagnostics, affine solve, independent predictions, step acceptance, radius); `campaign.py:224` (controller); `storage.py:54` (whole-observation cache); `branch.py:74,109,263` (cutoff mass coupling, paired execution, continuous forward confirmation). E45's `research_native_epoch/ignition_flight.py:19` and its existing contract/auditor supply exact native/local7 endpoint custody, but are not an optimizer evaluator already accepting arbitrary new controls.

Hypothesis for the next authorized campaign: adapt that existing controller from the exact accepted point with explicit independent branch/prefix cache keys, measure actual E45 cost before a full stencil, and keep strict T2/T3 verification of every accepted point. A cheaper qualified sensitivity calculation followed by full strict verification may be justified; it needs prospective numerical evidence. Variational equations could later reduce repeated propagation, but no current E41 implementation exists and moving epochs/TNW/thrust/mass derivatives make this a larger change than prefix reuse. No evidence currently warrants changing the physical mission, vehicle, endpoint epochs or target, and no global infeasibility has been established.
