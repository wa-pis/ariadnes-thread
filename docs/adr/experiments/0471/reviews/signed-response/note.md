# E47.7: independent signed response from the completed all7 stencil

Created 2027-01-02T03:19:38.460103+00:00. This is arithmetic analysis of saved measurements, not another gate, qualification, run, correction or certification. Only this new external directory was written.

## Inputs and identity

All 28 published T2 `case.json` / `observation.json` pairs match the 28 nonbaseline probes by exact seven-word `raw_hex`, with no decimal or phase equivalence. All are `complete`, native-complete/artifact-valid, eligible and mass-pass; none is seam-pass. Total attempted/new arcs: 74,794; reused native arcs: 48,378. The shared context is `1e6bbc20c582100654b6e5df0f3dcd10c3669508708709e5c5ffb3715ea904c4`. Per-case plan digests are retained separately; they are not the refresh-plan digest. Baseline payload, `initial.json`, native archives, trajectories, source/project imports and later candidate/result were not read.

`input-digests.json` contains 59 input pins (47,901,671 bytes): field guide, refresh plan, 56 case/observation files, and the compact committed-event extraction. No input payload was copied. Plan SHA-256: `ae5ae294558a3655189b5ae1773ed52e40b376c67f87624ea46cbe95412605bf`.

## Signed matrices and coordinate widths

Rows are `(rL−rR)x,y,z /10m`, then `(vL−vR)x,y,z /0.0001m/s`; columns0…6 are departure azimuth/elevation, first duration, arrival azimuth/elevation, last duration, target phase. One normalized unit is 1 degree for angular controls and 10 seconds for durations. Signed residual words equal decoded left minus right endpoint states exactly, including the mass word, for every observation.

Primary matrices use nominal central denominators `2×0.25` (coarse) and `2×0.125` (fine), exactly reproducing the committed M arithmetic. The exact represented offsets are tabulated in `analysis.json`; the maximum relative span departure from nominal is 6.217248937900877e−14. Replacing nominal spans by represented spans changes a matrix coefficient by at most 1.0593794286251068e−7 gate units per normalized control. Nominal fine offsets mean 0.125 degree or 1.25s; coarse means 0.25 degree or 2.5s.

Fine, gate units per normalized control (full binary64 values retained in JSON):

```text
 5.415072641e+06  2.748433280e+07 -3.427161596e+07  1.542805130e+04 -5.849723861e+02 -3.831195351e+02  4.276054023e+04
-6.278554707e+06 -8.568558694e+06 -2.149768833e+07 -5.200560766e+03  4.087890405e+03 -1.451035120e+03  9.727499414e+03
-1.952513354e+07 -2.309460246e+06 -8.632640996e+06 -2.185118512e+03 -1.520734108e+04 -3.227276425e+02  4.833618640e+03
-8.102676362e+04 -3.540518335e+04 -1.561684143e+05 -9.773875491e+05  4.150065586e+04  6.539419622e+04 -1.704499727e+06
-2.062987159e+05  6.054931128e+04 -4.052343781e+05  3.851219983e+05 -2.333479506e+05  1.218248366e+05  6.643673140e+05
 1.166281670e+05  8.034841931e+03 -1.973787646e+05  1.570445337e+05  9.425577640e+05  1.941525484e+04  2.831391969e+05
```

Coarse:

```text
 5.416092057e+06  2.748448566e+07 -3.427162519e+07  1.542794683e+04 -5.849689358e+02 -3.831195305e+02  4.275999543e+04
-6.277923174e+06 -8.568100802e+06 -2.149769576e+07 -5.200521149e+03  4.087863037e+03 -1.451036816e+03  9.727525702e+03
-1.952449253e+07 -2.309282907e+06 -8.632644205e+06 -2.185101016e+03 -1.520723184e+04 -3.227279053e+02  4.833622137e+03
-8.102102900e+04 -3.540375282e+04 -1.561683863e+05 -9.773799093e+05  4.150036251e+04  6.539417850e+04 -1.704475776e+06
-2.062841300e+05  6.055521079e+04 -4.052344878e+05  3.851186751e+05 -2.333459727e+05  1.218248843e+05  6.643535067e+05
 1.166345964e+05  8.037478400e+03 -1.973788259e+05  1.570430752e+05  9.425495599e+05  1.941526500e+04  2.831332833e+05
```

## Variable influence and position–speed tradeoffs

Euclidean block sensitivities are in SI per normalized control. Disagreement is `‖fine−coarse‖/‖fine‖` within each block. Arrows below are the signs of the central differences of the saved scalar norms under a positive axis change; both widths agree on these signs. These are finite-width slopes, not a certified baseline gradient.

| Axis / control | Fine position, m | Fine speed, m/s | Position disagreement | Speed disagreement | Scalar-norm slopes |
|---|---:|---:|---:|---:|---|
| 0 departure azimuth | 2.12126e+08 | 25.0453 | 0.00641015% | 0.00676382% | position ↓, speed ↓ |
| 1 departure elevation | 2.88815e+08 | 7.05996 | 0.00178063% | 0.00937439% | position ↓, speed ↑ |
| 2 first duration | 4.13669e+08 | 47.7034 | 2.96641e-05% | 2.69801e-05% | position ↓, speed ↓ |
| 3 arrival azimuth | 164270 | 106.22 | 0.000688475% | 0.000796266% | position ↓, speed ↓ |
| 4 arrival elevation | 157581 | 97.19 | 0.000715018% | 0.00086884% | position ↓, speed ↑ |
| 5 last duration | 15350.7 | 13.9623 | 0.000111855% | 3.71754e-05% | position ↓, speed ↑ |
| 6 target phase | 441186 | 185.118 | 0.00123631% | 0.00152717% | position ↑, speed ↓ |

Position sensitivity is dominated by first duration, departure elevation and departure azimuth (4.14e8, 2.89e8 and 2.12e8m per normalized control). Their newly measured effects exceed those of arrival angles by roughly three orders of magnitude. Speed-vector sensitivity is greatest for target phase (185.1m/s), arrival azimuth (106.2m/s), and arrival elevation (97.19m/s). Last-duration endpoint position motions (~229km left and ~226km right) largely cancel, leaving ~15.35km net response.

Positive departure azimuth and first duration move both scalar norms downward on this stencil; positive arrival azimuth also has both slopes downward. Departure elevation, arrival elevation and last duration lower the position norm while raising the speed norm. Target phase raises the position norm while lowering the speed norm. Thus complementary controls add measured position influence, while the position–speed compromise remains. This does not select or certify a seven-control correction.

The signed velocity Jacobian is stable across widths, but scalar speed-norm slope magnitudes for arrival azimuth/elevation and target phase differ by roughly 34–44% relative to the fine slope. Norm geometry can vary materially across these finite steps even when vector derivatives agree; fine/coarse matrix agreement does not guarantee a precise nonlinear scalar improvement prediction.

## Spectrum, model comparison and limits

| Matrix | Singular values, gate units per normalized control |
|---|---|
| fine | 46167070.9, 26576944.4, 12565801.1, 2134366.46, 971401.753, 138801.67 |
| coarse | 46167249.5, 26576334.5, 12565592.1, 2134338.04, 971393.316, 138801.717 |
| difference | 1423.58277, 295.480568, 29.4990925, 8.43021525, 2.62009502, 0.936250746 |

Fine full-spectrum condition `σ0/σ5 = 332.61178197943036` (coarse 332.6129570197141). The fine–coarse spectral spread is 1423.5827661412416, or 3.083545781565182e−5 of the largest fine singular value; Frobenius-relative spread is 2.6545779092875304e−5. The smallest fine singular value is 97.50165111333664 times the spread. These quantify a sampled local numerical response. A 6×7 matrix has at most six residual directions; neither this spectrum nor surrogate rank is physical rank.

The sole event-directory snapshot at 2027-01-02T03:15:40.227815Z was empty. Subsequently root supplied a committed refresh extraction, read once here and verified as SHA-256 `df7a6d17d4002f2e301fa3d752195ef58094612cc6368612954934cf88a0c42b`. Its raw event pin is 218,739,927 bytes / SHA-256 `4406bee9a4728df00e60c35aacb1d0fe601c5f15e39cdd4f0ade34c7839be779`; this analysis did not reread that raw event. The extraction pins the correct validation plan and ordered baseline+28 refs.

Both independently reconstructed nominal 6×7 matrices equal committed M coefficient-for-coefficient as binary64 arrays (maximum difference 0). Expression per cell: `(plus_signed/gate - minus_signed/gate)/(2.0*nominal_width)`, keeping both divisions before subtraction. Independent NumPy SVD and saved SVD differ only by floating rounding; per-spectrum max absolute differences are: fine=1.86264515e-09, coarse=7.4505806e-09, difference=4.54747351e-13.

The committed model is `kind=observed`, `admitted=true`, `observed_current_response=true`, `validation_required=false`, with empty diagnostics/structural failures and both legacy screens passing. Its retained **surrogate** rank is 6; saved empirical resolution floor is 1434.1379911819104. `σdiff,max + sqrt(14)×max(saved endpoint noise)/0.125` reproduces this floor to 4.54747351e-13 absolute difference. Six fine singular values are strictly above that saved floor; the smallest is 96.784041 times the floor. The saved condition matches exactly. Formal `physical_rank` remains `null`.

Independent raw endpoint differences retain tiny right-endpoint variation on departure axes 0/1 (at most 0.00135m and 8.57e−7m/s per normalized control); saved `reference.endpoints` has exact zero columns there. Endpoint-reference arithmetic/support differences are recorded separately in JSON and do not alter the exactly matching signed residual matrices. No unobserved noise mechanism is assigned.

The measured probe norms span 8.790494168e9…8.904626908e9m and 3.736640990…49.135550338m/s. They are open relative to 10m / 1e−4m/s closure gates; probe completeness and model admission do not certify a corrected orbit. No newly selected physical T2/T3 pair, progress result or closure certification is inferred. Fine–coarse spread and the saved empirical floor are not rigorous physical error bounds.
