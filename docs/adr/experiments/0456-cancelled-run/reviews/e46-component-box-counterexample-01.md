# Known useful direction is excluded by the component box

Pure saved-data stdlib arithmetic only, using the original E46 `initial.json` and corrected completed negative-azimuth `case-00000001/case.json`. No solver, audit, test, native/SPICE call, project import, claim consumption or repository write. The exact normalized offset is -0.25000000000000033 on departure azimuth and zero on the other six chart controls.

**The direction fails 6 of the 24 proposed affine component inequalities.** There are three failing components in each fidelity; the remaining paired bounds pass. It must not be described as admitted by the component box.

| Model | Component | Increase of absolute magnitude, gate units | Physical component increase | Relative increase |
| --- | --- | ---: | ---: | ---: |
| fine | position Z | 559,933.228508353 | 5,599,332.285083532 m | 0.069400% |
| fine | velocity X | 36,706.397441434 | 3.670639744 m/s | 1.591883% |
| fine | velocity Z | 109,396.618106167 | 10.939661811 m/s | 10.266842% |
| coarse | position Z | 559,758.734775066 | 5,597,587.347750664 m | 0.069378% |
| coarse | velocity X | 36,704.895981892 | 3.670489598 m/s | 1.591818% |
| coarse | velocity Z | 109,398.160448914 | 10.939816045 m/s | 10.266987% |

Position Z crosses its upper magnitude bound; velocity X and Z cross their lower signed bounds (the already negative residuals become more negative). Both block norms still decrease, because improvements in other Cartesian components outweigh these increases. This is a concrete counterexample in the actual initial model, not just a generic possibility. The component-box recipe therefore discards the known robust jointly improving direction.

The narrowest compatible alternative to assess prospectively is an E46 proposal-domain wrapper with **four block directional-descent halfspaces**, `r_b dot (B_b z) <= 0`, for position/velocity in fine/coarse, plus an **exact finite-step block-norm check in `Domain.feasible`/`margins`**. All four directional halfspaces and all four finite-step norm checks pass for this saved negative-azimuth direction. Existing `n.solve` can use its unchanged scalar objective/linear-constraint ledger, then apply its existing dyadic contraction to satisfy the wrapper's exact feasibility check; independent `n.audit_prediction` must receive the identical reconstructed wrapper. Central response probes continue to use the original physical Domain.

The four linear halfspaces alone do not guarantee finite-step norm decrease: squared norm changes by `2*r_b dot (B_b z) + ||B_b z||^2`. If a directional derivative is zero but the modeled displacement is nonzero, no positive contraction along that particular ray repairs it. A wrapper can therefore still select an unusable ray despite other useful directions. Such failure is a local proposal-method limitation, not a physical blocker. Strict linear support buffers require a declared scale derived from existing thresholds; arbitrary numerical buffers would add a new tuning rule. Uniform worst-case quadratic buffers over the full trust box can be highly conservative and cannot simply be presumed to retain this known point.

Explicit relative block weighting is another direct method change using the same SLSQP engine, for example weighting each block by its accepted-center norm with a closure floor. It addresses scalar domination but does not itself guarantee both blocks improve. It also changes the objective and gradient, so the existing objective/gradient ledger replay must explicitly know those frozen weights. Do not silently rescale physical observation rows or model matrices and then claim compatibility with the original `n.audit_prediction` ledger. Compared with the domain wrapper, weighting requires an explicit weighted-objective extension/receipt and corresponding independent replay; it is not a zero-change adapter to the current objective ledger.

Either alternative is prospective policy: changed E46 source inventory, independent artificial counterexamples and exact cold replay, plus the required new source-bound qualification. The current qualified campaign and frozen source stay unchanged. Neither changes scientific units, retained noise, the robust fine/coarse prediction gate, actual 5-noise/25%-forecast rule, eligibility/reserve/mass gates, T2-before-T3 cutoff lineage, profile checks or unreset confirmation. Saved T2 sensitivity evidence is still not an accepted correction or T3 confirmation.

This counterexample establishes neither that a new current response is useless nor that cancellation is scientifically required. A refresh can improve predictor accuracy; it cannot by itself remove the scalar-selection versus two-block-gate mismatch already demonstrated by the known direction.

Exact saved-arithmetic details:

```json
{
  "offset_D": [
    -0.25000000000000033,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0
  ],
  "all_components": [
    {
      "model": "fine",
      "component": "position X",
      "index": 0,
      "initial_signed_gate_units": 925936675.3929899,
      "predicted_signed_gate_units": 912164309.9082911,
      "signed_change_gate_units": -13772365.48469879,
      "absolute_magnitude_increase_gate_units": -13772365.484698772,
      "absolute_magnitude_increase_physical": -137723654.84698772,
      "relative_absolute_magnitude_increase": -0.014873982045104163,
      "satisfied": true,
      "failing_halfspace": null
    },
    {
      "model": "fine",
      "component": "position Y",
      "index": 1,
      "initial_signed_gate_units": 750562620.9357331,
      "predicted_signed_gate_units": 743816987.001141,
      "signed_change_gate_units": -6745633.934592174,
      "absolute_magnitude_increase_gate_units": -6745633.934592128,
      "absolute_magnitude_increase_physical": -67456339.34592128,
      "relative_absolute_magnitude_increase": -0.008987436552838571,
      "satisfied": true,
      "failing_halfspace": null
    },
    {
      "model": "fine",
      "component": "position Z",
      "index": 2,
      "initial_signed_gate_units": 806823757.0575593,
      "predicted_signed_gate_units": 807383690.2860676,
      "signed_change_gate_units": 559933.2285083047,
      "absolute_magnitude_increase_gate_units": 559933.2285083532,
      "absolute_magnitude_increase_physical": 5599332.285083532,
      "relative_absolute_magnitude_increase": 0.0006939969523832542,
      "satisfied": false,
      "failing_halfspace": "upper"
    },
    {
      "model": "fine",
      "component": "velocity X",
      "index": 3,
      "initial_signed_gate_units": -2305848.1288514305,
      "predicted_signed_gate_units": -2342554.5262928647,
      "signed_change_gate_units": -36706.39744143432,
      "absolute_magnitude_increase_gate_units": 36706.39744143421,
      "absolute_magnitude_increase_physical": 3.670639744143421,
      "relative_absolute_magnitude_increase": 0.015918826995652176,
      "satisfied": false,
      "failing_halfspace": "lower"
    },
    {
      "model": "fine",
      "component": "velocity Y",
      "index": 4,
      "initial_signed_gate_units": 9453334.996588677,
      "predicted_signed_gate_units": 9316470.651809486,
      "signed_change_gate_units": -136864.34477919154,
      "absolute_magnitude_increase_gate_units": -136864.34477919154,
      "absolute_magnitude_increase_physical": -13.686434477919155,
      "relative_absolute_magnitude_increase": -0.014477890059812785,
      "satisfied": true,
      "failing_halfspace": null
    },
    {
      "model": "fine",
      "component": "velocity Z",
      "index": 5,
      "initial_signed_gate_units": -1065533.238995476,
      "predicted_signed_gate_units": -1174929.8571016425,
      "signed_change_gate_units": -109396.61810616672,
      "absolute_magnitude_increase_gate_units": 109396.6181061666,
      "absolute_magnitude_increase_physical": 10.939661810616661,
      "relative_absolute_magnitude_increase": 0.10266842375494499,
      "satisfied": false,
      "failing_halfspace": "lower"
    },
    {
      "model": "coarse",
      "component": "position X",
      "index": 0,
      "initial_signed_gate_units": 925936675.3929899,
      "predicted_signed_gate_units": 912164124.4097449,
      "signed_change_gate_units": -13772550.983245056,
      "absolute_magnitude_increase_gate_units": -13772550.983245015,
      "absolute_magnitude_increase_physical": -137725509.83245015,
      "relative_absolute_magnitude_increase": -0.014874182381208318,
      "satisfied": true,
      "failing_halfspace": null
    },
    {
      "model": "coarse",
      "component": "position Y",
      "index": 1,
      "initial_signed_gate_units": 750562620.9357331,
      "predicted_signed_gate_units": 743816798.9217434,
      "signed_change_gate_units": -6745822.013989674,
      "absolute_magnitude_increase_gate_units": -6745822.013989687,
      "absolute_magnitude_increase_physical": -67458220.13989687,
      "relative_absolute_magnitude_increase": -0.00898768713738983,
      "satisfied": true,
      "failing_halfspace": null
    },
    {
      "model": "coarse",
      "component": "position Z",
      "index": 2,
      "initial_signed_gate_units": 806823757.0575593,
      "predicted_signed_gate_units": 807383515.7923343,
      "signed_change_gate_units": 559758.7347750519,
      "absolute_magnitude_increase_gate_units": 559758.7347750664,
      "absolute_magnitude_increase_physical": 5597587.347750664,
      "relative_absolute_magnitude_increase": 0.0006937806799547833,
      "satisfied": false,
      "failing_halfspace": "upper"
    },
    {
      "model": "coarse",
      "component": "velocity X",
      "index": 3,
      "initial_signed_gate_units": -2305848.1288514305,
      "predicted_signed_gate_units": -2342553.0248333225,
      "signed_change_gate_units": -36704.89598189192,
      "absolute_magnitude_increase_gate_units": 36704.89598189201,
      "absolute_magnitude_increase_physical": 3.670489598189201,
      "relative_absolute_magnitude_increase": 0.015918175842818905,
      "satisfied": false,
      "failing_halfspace": "lower"
    },
    {
      "model": "coarse",
      "component": "velocity Y",
      "index": 4,
      "initial_signed_gate_units": 9453334.996588677,
      "predicted_signed_gate_units": 9316466.095347866,
      "signed_change_gate_units": -136868.90124080994,
      "absolute_magnitude_increase_gate_units": -136868.90124081075,
      "absolute_magnitude_increase_physical": -13.686890124081076,
      "relative_absolute_magnitude_increase": -0.014478372054962736,
      "satisfied": true,
      "failing_halfspace": null
    },
    {
      "model": "coarse",
      "component": "velocity Z",
      "index": 5,
      "initial_signed_gate_units": -1065533.238995476,
      "predicted_signed_gate_units": -1174931.3994443896,
      "signed_change_gate_units": -109398.1604489136,
      "absolute_magnitude_increase_gate_units": 109398.1604489137,
      "absolute_magnitude_increase_physical": 10.93981604489137,
      "relative_absolute_magnitude_increase": 0.10266987123935059,
      "satisfied": false,
      "failing_halfspace": "lower"
    }
  ],
  "block_directional_alternative": [
    {
      "model": "fine",
      "block": "position",
      "r_dot_Bz_gate_units_squared": -1.7363591563893244e+16,
      "linear_block_descent_halfspace_satisfied": true,
      "exact_predicted_norm_nonworsening": true
    },
    {
      "model": "fine",
      "block": "velocity",
      "r_dot_Bz_gate_units_squared": -1092619389603.2869,
      "linear_block_descent_halfspace_satisfied": true,
      "exact_predicted_norm_nonworsening": true
    },
    {
      "model": "coarse",
      "block": "position",
      "r_dot_Bz_gate_units_squared": -1.7364045274855444e+16,
      "linear_block_descent_halfspace_satisfied": true,
      "exact_predicted_norm_nonworsening": true
    },
    {
      "model": "coarse",
      "block": "velocity",
      "r_dot_Bz_gate_units_squared": -1092664282081.5784,
      "linear_block_descent_halfspace_satisfied": true,
      "exact_predicted_norm_nonworsening": true
    }
  ]
}
```
