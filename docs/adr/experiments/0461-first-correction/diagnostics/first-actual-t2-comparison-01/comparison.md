# E47: sealed first T2 versus frozen final03 rho1.5

T2 only. Conditional T3 is outside this snapshot; no pair acceptance, center promotion, learning or closure is claimed.

| Quantity | Position, m | Speed, m/s |
| --- | ---: | ---: |
| Actual final norm | 8847136868.446993 | 15.090393837281411 |
| Actual scalar gain | 71606513.91213799 | 32.393113882155255 |
| Fine forecast gain | 146711015.86750984 | 45.59121220284102 |
| Fraction of fine forecast, controller arithmetic | 0.4880786455517572 | 0.7105122306911742 |
| Quarter fine forecast | 36677753.96687746 | 11.397803050710255 |
| Strict five-noise threshold | 17.631265956464865 | 4.1380537510327885e-06 |
| Fine affine vector error norm | 130122629.12646256 | 16.937457634505503 |
| Coarse affine vector error norm | 130097773.9930322 | 16.933724288984187 |
| Empirical column + five-noise screening | 27229.582141440893 | 0.007640159576509136 |
| Fine vector error / screening | 4778.722951037432 | 2216.8984122507545 |
| Fine/coarse predicted vector spread | 25518.363604496502 | 0.003979753276860515 |

T2 status complete/eligible, reserve 159.93371319719733 kg, mass residual 1.6507328837178648e-10 kg. Its progress/mass/eligibility gate passes; both scalar closure gates remain open.

Observation cost: 4398 new forward + 1 reverse arcs, reused0; wall 462.80088416699436 s, process CPU 460.29066099999994 s; process-lifetime RSS 1779417088 bytes. No whole invocation or independent T2 RSS peak is inferred.

| Diagonal width | Diagnostic position gain, m | Diagnostic final speed, m/s | Actual minus diagnostic gain, m | Actual minus diagnostic speed, m/s |
| --- | ---: | ---: | ---: | ---: |
| 0.25 | 91810674.50061226 | 5.677235121499754 | -20204160.588474274 | 9.413158715781657 |
| 0.125 | 91809215.92508888 | 5.677565391566411 | -20202702.012950897 | 9.412828445715 |

Both original blocks remain open. The represented T2 progress/mass/eligibility gate passes and can permit conditional independent T3; this is not pair acceptance or closure.

Fine/coarse here are the two observed finite-difference response widths, not an actual new T2/T3 profile comparison. No T3 result is read by this diagnostic.

The observed affine vector forecast errors exceed both empirical screening and fine/coarse directional spread by large factors. These quantities were screening diagnostics, not rigorous nonlinear error bounds; no bound violation or unique curvature cause is claimed.

The retained diagonal-only hypotheses are closer in scalar position forecast but still miss actual residual. Their two widths extrapolate six/twelve measured half-widths and omit mixed/higher terms; this one T2 neither validates them nor identifies a seven-column Jacobian.

Stored scalar norms and controller gate-normalized arithmetic differ by about 1.4 micrometers in position gain through rounding. Both are retained; physical ratio/quarter/noise checks use the exact controller arithmetic recipe.

[Pinned operands, words, exact represented ratios and scope](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-actual-t2-comparison-01/comparison.json)
