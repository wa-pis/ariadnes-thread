# Negative azimuth probe: a robust direction already existed in the initial surrogate

This is arithmetic on saved JSON only: original `run/initial.json`, original event 0, and corrected campaign `observations/case-00000001/{case,observation}.json`. No solver, project import, native/SPICE call, test, gate auditor or claim consumption was performed. No proposal or solver return was synthesized.

The stored chart changes only departure azimuth. Its exact represented offset is -0.25000000000000033 normalized units (D = one degree); all other six chart words are identical to the accepted center. This leaves the original analytic elevation, duration/order and coupled-fuel domain unchanged, and lies inside radius two.

The affine forecasts below use the original initial surrogate, re-anchored at the confirmed H baseline, not a newly measured derivative. Values are scalar norm reductions (positive means improvement):

| Model | Position reduction, m | Speed reduction, m/s | Original block predicate |
| --- | ---: | ---: | --- |
| Fine | 120,321,567.499974 | 11.060893801660 | both pass |
| Coarse | 120,324,720.209560 | 11.061350042803 | both pass |
| Actual completed H/T2 probe | 100,364,384.015172 | 8.568515958943 | sensitivity row, not a proposed/accepted step |

Both baseline blocks are open. Directly from `numerics.audit_prediction`, each fine block must predict closure (norm <= 1) OR reduction > 5*noise; each coarse block must predict closure OR reduction > 0. No predicted block closes here. The exact retained fine thresholds are 12.927885896207 m / 3.25485732076202e-06 m/s. Fine forecast reductions exceed them by 9,307,134.1 / 3,398,273.0 times. Both coarse reductions are strictly positive. These are the prediction predicates only; without an authentic optimizer ledger this is not an `audit_prediction` admission.

Initial fine/coarse forecasts differ by 3,165.937987 m / 0.000503929999 m/s in signed-vector block norm. Retained noise is [0.2585577179241454, 0.006509714641524032] in the original gate units. These are preserved predictor diagnostics, not a measured T3/profile uncertainty for the new probe.

The new campaign is still active and its independent full cold audit has not completed; the actual values here are saved hot-validated T2 evidence, not a final campaign admission. The actual T2 row improves both norms, is eligible/mass-pass and retains 189.25153835911397 kg. Its actual reductions are 83.413461% / 77.466759% of the fine forecast. This supports a useful local direction physically at T2, but the row was collected as a sensitivity probe, has no formal proposal ledger or corresponding T3 pair here, and is not an accepted correction.

Event 0 instead returned a successful scalar SLSQP selection predicting position reduction 2,542,514,109.371 m but speed reduction -239.197134828 m/s (negative means worsening), so it was declined and `candidate` stayed null. The scalar squared-residual objective would improve by 32.204762% for that returned selection, versus 1.664951% for this joint-improvement direction. The initial position norm is 147.040457 times the speed norm in gate units. This quantitatively explains why minimizing their sum of squares can prefer the rejected trade-off. It does not certify a global numerical optimum.

Conclusion: yes, the stale initial predictor already contained a direction satisfying its existing robust two-block prediction predicates. Therefore event 0 did not establish absence of such a direction or insufficiency of all local data; it exposed a mismatch between scalar direction selection and the later two-block gate. The large directional prediction defect measured separately still supports updating the stale model, but that is a distinct issue. The current qualified campaign continues unchanged. Any new proposal-domain policy requires prospective authority and fresh source-bound qualification; scientific gates, physics and original failed-run status stay unchanged.

No inference is made about a central derivative, current physical rank, T3 agreement, global convergence or mission infeasibility.

Exact selected arithmetic values:

```json
{
  "case": "/private/tmp/ariadna-e46-recovery-retained-20261226/run/observations/case-00000001",
  "raw_hex": [
    "0x1.3d3b25c13a66bp-2",
    "0x1.d0ad2c80276eap-3",
    "0x1.4950850577bb1p+11",
    "-0x1.9697583f3dd51p+1",
    "-0x1.d0ad62325447ep-3",
    "0x1.89b9d2107f326p+11",
    "0x1.8da7ff24b2942p+1"
  ],
  "offset_D": [
    -0.25000000000000033,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0,
    0.0
  ],
  "other_six_chart_words_unchanged": true,
  "initial_norms_gate_units": [
    1439328853.923319,
    9788658.704565201
  ],
  "initial_norms_physical": [
    14393288539.23319,
    978.8658704565202
  ],
  "predicted_norms_gate_units": {
    "fine": [
      1427296697.1733217,
      9678049.766548606
    ],
    "coarse": [
      1427296381.902363,
      9678045.204137167
    ]
  },
  "predicted_norms_physical": {
    "fine": [
      14272966971.733217,
      967.8049766548606
    ],
    "coarse": [
      14272963819.02363,
      967.8045204137168
    ]
  },
  "predicted_reductions_gate_units": {
    "fine": [
      12032156.749997377,
      110608.93801659532
    ],
    "coarse": [
      12032472.02095604,
      110613.50042803399
    ]
  },
  "predicted_reductions_physical": {
    "fine": [
      120321567.49997377,
      11.060893801659532
    ],
    "coarse": [
      120324720.2095604,
      11.061350042803399
    ]
  },
  "retained_noise_gate_units": [
    0.2585577179241454,
    0.006509714641524032
  ],
  "fine_reduction_threshold_5noise_gate_units": [
    1.292788589620727,
    0.032548573207620154
  ],
  "fine_reduction_threshold_5noise_physical": [
    12.92788589620727,
    3.2548573207620155e-06
  ],
  "coarse_reduction_threshold_gate_units": [
    0.0,
    0.0
  ],
  "fine_block_predicate": [
    true,
    true
  ],
  "coarse_block_predicate": [
    true,
    true
  ],
  "fine_reduction_over_5noise": [
    9307134.087196209,
    3398273.0152576994
  ],
  "fine_coarse_norm_difference_physical": [
    3152.709586620331,
    0.0004562411438673735
  ],
  "fine_coarse_signed_vector_spread_gate_units": [
    316.5937987402218,
    5.039299990448564
  ],
  "fine_coarse_signed_vector_spread_physical": [
    3165.937987402218,
    0.0005039299990448564
  ],
  "actual_saved_residual": {
    "mass_kg": 1.646185410209e-10,
    "position_m": 14292924155.21802,
    "signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": [
      "0x1.1054b99d7a49fp+33",
      "0x1.bc0a16f837f60p+32",
      "0x1.e19c1e67555c0p+32",
      "-0x1.d339d47dcc180p+7",
      "0x1.d345e56f84962p+9",
      "-0x1.d132cd75e6ce4p+6",
      "-0x1.6a00000000000p-33"
    ],
    "speed_m_s": 970.2973544975766
  },
  "actual_norms_from_signed_gate_units": [
    1429292415.521802,
    9702973.544975767
  ],
  "actual_reductions_physical": [
    100364384.01517153,
    8.568515958943404
  ],
  "actual_reduction_over_fine_forecast": [
    0.8341346119447239,
    0.7746675912987989
  ],
  "actual_eligible": true,
  "actual_mass_pass": true,
  "actual_reserve_kg": 189.25153835911397,
  "trial": {
    "analytic_reserve_kg": 189.25153836297994,
    "controls_hex": [
      "0x1.3d3b25c13a66bp-2",
      "0x1.d0ad2c80276eap-3",
      "0x1.4950850577bb1p+11",
      "0x1.8da8124947cdfp+1",
      "-0x1.d0ad62325447ep-3",
      "0x1.89b9d2107f326p+11"
    ],
    "elevation_margins_rad": [
      1.3439035239261006,
      1.3439031238597483
    ],
    "epochs": [
      "0x1.d3de1f6af5aacp+29",
      "0x1.d3de71bf16ec2p+29",
      "0x1.d3e8ab6af5aacp+29",
      "0x1.db69bbe53b553p+29",
      "0x1.db6a1e53afd95p+29"
    ],
    "phase_hex": "0x1.8da7ff24b2942p+1",
    "time_margins_s": [
      2634.516237974167,
      83765.48376202583,
      15737359.28401649,
      3149.806892633438
    ]
  },
  "event0_selected_fine_reductions_physical": [
    2542514109.3714976,
    -239.19713482811434
  ],
  "event0_selected_coarse_reductions_physical": [
    2542563682.980764,
    -239.18787529148648
  ],
  "event0_candidate": null,
  "event0_reason": "no-robust-two-block-prediction",
  "event0_solver_status": 0,
  "event0_last_solver_success": true,
  "initial_position_over_speed_gate_norm": 147.04045746860598,
  "predicted_scalar_squared_norm_reduction_fraction_negative_probe": 0.016649508194876872,
  "predicted_scalar_squared_norm_reduction_fraction_event0_selected": 0.3220476162454541
}
```
