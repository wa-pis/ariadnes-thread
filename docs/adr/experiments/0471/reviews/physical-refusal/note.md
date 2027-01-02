# E47.7 physical refusal: independent saved-number analysis

Created 2027-01-02T03:30:14.544131+00:00. Finite arithmetic only; no scientific plan/code/state changed and no new measurement dispatched. Raw event1/case28 observation were not reread; the compact root extractions were SHA-verified.

## Observed outcome

Case28 T2 completed with mass/eligibility passing, reserve 155.77731671209085kg, but position/speed closure both open. Position improved; speed worsened. `confirmed=false`, `T3=null`, `next_model=null`; the saved transition contracts radius 1.5→0.7250250874058349 and stops with `directional-validation-required`. The previous accepted baseline remains the anchor.

| SI quantity | Accepted baseline | Fine affine prediction | Coarse affine prediction | Measured T2 |
|---|---:|---:|---:|---:|
| Position norm, m | 8847124243.41 | 8470044068.23 | 8470065701.45 | 8553122922.09 |
| Speed norm, m/s | 14.7576337464 | 2.17121386211 | 2.16740883364 | 15.9965558225 |

| Gain (positive means improvement) | Fine predicted | Coarse predicted | Actual | Actual/fine |
|---|---:|---:|---:|---:|
| Position, m | 377080175.172 | 377058541.951 | 294001321.314 | 0.779678542316 |
| Speed, m/s | 12.5864198843 | 12.5902249128 | -1.2389220761 | -0.0984332389581 |

## Signed prediction defects and empirical screens

Defect means actual minus the affine residual, retaining signs. The baseline signed vector was algebraically reconstructed from actual minus saved fine defect minus Jfine·d; it was not independently reread. Full precision and reconstruction roundoff are retained in JSON.

```text
fine position (m): [116473114.4197312, 75193281.23985887, 28044512.625819445]
fine velocity (m/s): [5.093974508007386, 15.821578612715093, 7.187116634189917]
coarse position (m): [116455557.9343453, 75176964.28936541, 28032248.005803823]
coarse velocity (m/s): [5.093901018541983, 15.817797390060866, 7.185293046877193]
```

| Block | Fine defect norm | Coarse defect norm | Fine/coarse directional spread | Saved box envelope | Fine defect/envelope |
|---|---:|---:|---:|---:|---:|
| Position, m | 141444372.863 | 141418810.141 | 26923.8547881 | 28844.7411476 | 4903.64507483 |
| Speed, m/s | 18.1087153492 | 18.1046672996 | 0.00419863265237 | 0.0105116978411 | 1722.72030865 |

The fine defect is 5252.12× / 4310.77× the saved directional uncertainty. The scalar norm misses (actual minus fine prediction) are 83,078,853.8578m and 13.8253419604m/s; they also exceed the box envelope by 2880.21× / 1315.23×. These comparisons show that the empirical screens underestimated this step’s defect. The saved envelopes explicitly are not rigorous physical bounds. Choosing coarse in place of fine does not repair the failed speed prediction.

## Step size, conditioning and what can be inferred

Normalized offset: `[1.5, 1.5, 0.3342146502724219, 1.5, −0.1851833668220733, 1.5, −0.8980893208486975]`. Its infinity norm is 1.5 and Euclidean norm 3.1547673036258557; axes 0/1/3/5 hit the box cap. All seven controls move. Native changes are +1.5°,+1.5°,+3.34214650s,+1.5°,−0.185183367°,+15s,−0.898089321°. This is 6× the retained coarse and 12× fine axial half-width in the infinity chart.

The measured Jacobian condition is 332.612, and relative fine/coarse spectral spread 3.08355e−5. Their agreement supports the small axial derivative measurements; it does not certify this larger mixed step. In velocity, the sum of individual column movement norms is 25.3283 times the norm of their vector sum: large affine contributions cancel to predict a speed norm of 2.17121m/s. The observed velocity movement has norm 3.71866m/s and cosine −0.220224 with the predicted movement. The vector defect is 1.07008 times the predicted velocity movement.

The saved conditional classification `observed-model-nonlinearity-evidence` is supported at this measured direction. The data do not isolate mixed cross terms from diagonal/even curvature or external numerical error. In particular, even quadratic curvature cancels from centered derivatives at both widths; small fine/coarse derivative spread cannot bound it. These saved data do not establish conditioning as the cause of the physical defect; its finite value does not exclude amplification of unmodeled effects by cancellation. Physical rank remains null; no global bound or unique cause is established.

## Affine certificate scope

All five stages (endpoint-0, endpoint-1, regret, position-polish, velocity-polish) retain passed/feasible certificates and `physical_accuracy_claim=false`. Exact rational `objective−lower_bound=gap` and nonnegative gap were independently verified for every stage. The final stage’s seven coordinates match the dispatched normalized offset as binary64 values. The saved cone-check flags are all true; full cone proof witnesses were not independently rebuilt from the compact extraction. Certified epsilon-affine Pareto/box optimality does not certify nonlinear physical progress or a T2/T3 pair.

## Concrete next directional-validation subject — unexecuted

Keep the still-accepted baseline center and T2 context. The direction implicated by the refusal is the normalized ray

```text
u = d / ||d||∞ = [1.0, 1.0, 0.22280976684828127, 1.0, -0.12345557788138219, 1.0, -0.5987262138991317]
```

The existing nominal widths h=0.25 and 0.125 both fit the saved contracted radius 0.7250250874058349. A concrete bounded measurement subject is the four signed T2 residuals at `center±h·D·u` (both signs, both widths), using the accepted baseline residual for comparison and retaining actual represented offsets. No batch or canonical validation plan has been created; existing domain and dispatch admission still apply. The linear fine model predicts movement norms 99,638,126.2261m / 2.82045992677m/s at h 0.25 and 49,819,063.1131m / 1.41022996338m/s at h 0.125; these are predictions for selecting a measurement, not promised improvements.

For each width, retain both the signed central response `(R+−R−)/(2h)` and the even part `(R++R−)/2−R0`. Compare the first with Jfine·u/Jcoarse·u and inspect positive/negative one-sided defects. The even part specifically tests curvature hidden by central derivatives. Two widths resolve finite directional behavior near the accepted center; they do not prove accuracy throughout the box. A repeat of all seven axial probes is not implied by this directional evidence. Future acceptance remains dependent on actual eligible T2 and the existing subsequent pair procedure.

Inputs and indirect raw-source SHA pins are in `input-digests.json`; all derived full-precision values are in `analysis.json`.
