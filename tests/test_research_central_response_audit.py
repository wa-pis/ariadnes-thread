"""Manufactured independent-oracle checks; no retained scientific data is read."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_central_response import predict
from space_nav.research_central_response_audit import audit

_SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)


def _bundle(*, nonlinear: bool = False, zero: bool = False,
            tiny: bool = False, cancellation: bool = False,
            rounded: bool = False) -> dict[str, Any]:
    x0 = [0.125, 0.25, 0.5, -0.5, -0.25, 0.25]
    h = [0.0625, 0.03125, 0.015625, 0.0625, 0.03125, 0.015625]
    matrix = [[2., 1., 0., 0., 0., 0.], [0., -1., .5, 0., 0., 0.],
              [1., 0., 3., 0., 0., 0.], [0., 0., 0., 2., 1., 0.],
              [0., 0., 0., 0., 3., 1.], [.5, 0., 0., 0., 0., -2.]]
    base = [8., -4., 2., 6., -3., 1.]
    if zero:
        matrix = [[0.] * 6 for _ in range(6)]
    if tiny:
        matrix = [[0.] * 6 for _ in range(6)]
        matrix[0][0] = 1e-200
        base = [0.] * 6
    if rounded:
        x0[0], h[0] = .1, .03
    if cancellation:
        x0 = [-1e16, 0., 0., 0., 0., 0.]
        h = [2e16, 2e16, 2., 2., 2., 2.]
        matrix = [[0.] * 6 for _ in range(6)]
        matrix[0][0] = matrix[0][1] = 1.
        base = [0.] * 6

    def row(identifier: str, parameters: list[float]) -> dict[str, Any]:
        delta = [Fraction(a) - Fraction(b) for a, b in zip(parameters, x0)]
        scaled = [Fraction(b) + sum((Fraction(a) * d for a, d in zip(coefficients, delta)),
                                  Fraction()) for b, coefficients in zip(base, matrix)]
        if nonlinear:
            scaled[0] += 64 * delta[0] ** 2 + 32 * delta[0] * delta[1]
        residual = [float(value * Fraction(scale)) for value, scale in zip(scaled, _SCALES)]
        scaled_words = [float(Fraction(value) / Fraction(scale))
                        for value, scale in zip(residual, _SCALES)]
        return {"id": identifier, "parameters_hex": [v.hex() for v in parameters],
                "controls_hex": [v.hex() for v in parameters],
                "scaled_residual": scaled_words, "residual_si": residual,
                "final_state_si": list(residual), "final_mass_kg": 600.}

    training: dict[str, list[dict[str, Any]]] = {"plus": [], "minus": []}
    challenges = []
    for axis in range(6):
        for sign, label in ((1, "plus"), (-1, "minus")):
            parameters = list(x0)
            parameters[axis] = float(Fraction(x0[axis]) + sign * Fraction(h[axis]))
            training[label].append(row(f"training-{axis}-{label}", parameters))
            parameters[axis] = float(Fraction(x0[axis]) + sign * Fraction(h[axis]) / 2)
            challenges.append(row(f"half-{axis}-{label}", parameters))
    mixed = [float(Fraction(v) + sign * Fraction(step) / 4)
             for v, sign, step in zip(x0, (-1, -1, -1, -1, 1, 1), h)]
    if cancellation:
        mixed = [1., -1e16, .25, .25, .25, .25]
    challenges.append(row("e21-mixed", mixed))
    baseline = row("baseline", x0)
    return {"schema": "ariadna-e23-input-v1",
            "context": {"origin": "SSB", "orientation": "J2000",
                        "time_scale": "TDB seconds since J2000"},
            "x0_hex": [v.hex() for v in x0],
            "old_B_hex": [[v.hex() for v in coefficients] for coefficients in matrix],
            "baseline": baseline, "training": training, "challenges": challenges,
            "mixed_baselines": {"first": deepcopy(baseline), "last": deepcopy(baseline)},
            "provenance": {"artificial": True, "capsule_sha256": "a" * 64}}


@pytest.mark.parametrize("options", [{}, {"nonlinear": True}, {"zero": True},
                                     {"tiny": True}, {"rounded": True},
                                     {"cancellation": True}])
def test_independent_decimal90_accepts_complete_artificial_shape(options: dict[str, bool]) -> None:
    bundle = _bundle(**options)
    before = deepcopy(bundle)
    result = audit(bundle, predict(bundle))
    assert result == {"schema": "ariadna-e23-response-audit-v1",
                      "status": "passed-retrospective-evidence-only",
                      "rows_checked": 13, "columns_checked": 6,
                      "scientific_acceptance": False, "model_adopted": False}
    assert bundle == before


def test_affine_oracle_and_coupled_nonlinear_holdout_defect() -> None:
    affine = predict(_bundle())
    assert affine["central_chart"][0] == pytest.approx([2., 1., 0., 0., 0., 0.])
    assert affine["rows"][-1]["models"]["central"]["response_scaled"] == pytest.approx(
        [-.0390625, .005859375, -.02734375, -.0234375, .02734375, -.015625])
    nonlinear = predict(_bundle(nonlinear=True))
    assert nonlinear["rows"][-1]["models"]["central"]["defect_scaled"][0] == pytest.approx(.01953125)
    assert nonlinear["rows"][-1]["models"]["central"]["relative_response_defect"]["value"] > 0
    assert audit(_bundle(nonlinear=True), nonlinear)["rows_checked"] == 13


def test_actual_parameter_differences_are_not_rounded_before_prediction() -> None:
    bundle = _bundle(cancellation=True)
    report = predict(bundle)
    mixed = report["rows"][-1]
    assert mixed["delta_hex"][0] == (1e16).hex()
    assert mixed["models"]["central"]["response_scaled"][0] == 1.
    assert mixed["models"]["central"]["defect_scaled"][0] == 0.
    audit(bundle, report)
    mixed["models"]["central"]["response_scaled"][0] = 0.
    with pytest.raises(ValueError, match="response_scaled"):
        audit(bundle, report)


def test_zero_and_nonpositive_classifications_keep_explicit_nulls() -> None:
    bundle = _bundle(zero=True)
    report = predict(bundle)
    for row in report["rows"]:
        for model in row["models"].values():
            assert model["relative_response_defect"] == {
                "value": None, "denominator": 0., "reason": "zero observed response"}
            assert model["quality_ratios"] == [None, None]
            assert model["prediction_reason"] == "nonpositive predicted reduction"
            assert model["progress_screen"] is False
    audit(bundle, report)
    report["rows"][0]["models"]["central"]["relative_response_defect"]["value"] = 0.
    with pytest.raises(ValueError, match="identity"):
        audit(bundle, report)


def test_nonzero_tiny_response_does_not_become_a_zero_classification() -> None:
    bundle = _bundle(tiny=True)
    report = predict(bundle)
    entry = report["rows"][0]["models"]["central"]["relative_response_defect"]
    assert 0 < entry["denominator"] < 1e-200
    assert entry["reason"] is None
    assert entry["value"] is not None
    audit(bundle, report)


def _set(value: dict[str, Any], path: tuple[str | int, ...], replacement: Any) -> None:
    location: Any = value
    for part in path[:-1]:
        location = location[part]
    location[path[-1]] = replacement


@pytest.mark.parametrize(("path", "replacement"), [
    (("schema",), "other"),
    (("context", "orientation"), "ECLIPJ2000"),
    (("provenance", "capsule_sha256"), "b" * 64),
    (("units", "parameters", 2), "s"),
    (("units", "residual_scales_si", 3), 1.),
    (("model_choice", "factor"), "1/2"),
    (("central_chart", 0, 0), 2.001),
    (("rows", 0, "id"), "selected-row"),
    (("rows", 0, "delta_hex", 0), (0.).hex()),
    (("rows", 0, "parameters_hex", 0), (0.).hex()),
    (("rows", 0, "observed_response_scaled", 0), 1.),
    (("rows", 0, "actual", "reductions", 1), 1.),
    (("rows", 0, "actual", "closure"), True),
    (("rows", 0, "models", "old_B", "response_scaled", 0), 1.),
    (("rows", 0, "models", "central", "predicted_residual_scaled", 0), 1.),
    (("rows", 0, "models", "central", "defect_scaled", 0), 1.),
    (("rows", 0, "models", "central", "relative_response_defect", "value"), 1.),
    (("rows", 0, "models", "central", "relative_response_defect", "reason"), "epsilon"),
    (("rows", 0, "models", "central", "position_defect_m"), 1.),
    (("rows", 0, "models", "central", "velocity_defect_m_s"), 1.),
    (("rows", 0, "models", "central", "predicted_position_m"), 1.),
    (("rows", 0, "models", "central", "predicted_velocity_m_s"), 1.),
    (("rows", 0, "models", "central", "predicted_reduction"), 1.),
    (("rows", 0, "models", "central", "quality_ratios", 0), 1.),
    (("rows", 0, "models", "central", "progress_screen"), 0),
    (("primary", "central_progress_screen"), "true"),
    (("model_adopted",), True),
    (("scientific_acceptance",), True),
    (("central_chart", 0, 0), float("nan")),
    (("central_chart", 0, 0), float("inf")),
    (("central_chart", 0, 0), True),
])
def test_rejects_corrupted_report_fields(path: tuple[str | int, ...], replacement: Any) -> None:
    bundle = _bundle()
    report = deepcopy(predict(bundle))
    _set(report, path, replacement)
    with pytest.raises(ValueError, match="E23 audit"):
        audit(bundle, report)


@pytest.mark.parametrize(("path", "replacement"), [
    (("schema",), "other"),
    (("context", "origin"), "Earth"),
    (("x0_hex", 0), "nan"),
    (("old_B_hex", 0, 0), "inf"),
    (("training", "plus", 0, "parameters_hex", 0), (.125).hex()),
    (("training", "plus", 0, "parameters_hex", 1), (.5).hex()),
    (("challenges", 0, "scaled_residual", 0), float("nan")),
    (("challenges", 0, "residual_si", 0), 1.),
    (("challenges", 0, "final_mass_kg"), True),
    (("challenges", 0, "controls_hex", 0), "0x0p+0"),
    (("challenges", 0, "id"), "e21-mixed"),
    (("mixed_baselines", "last", "parameters_hex", 0), (0.).hex()),
])
def test_rejects_corrupted_input_operands(path: tuple[str | int, ...], replacement: Any) -> None:
    bundle = _bundle()
    report = predict(bundle)
    _set(bundle, path, replacement)
    with pytest.raises(ValueError, match="E23 audit"):
        audit(bundle, report)


def test_rejects_aliasing_missing_and_extra_report_fields() -> None:
    bundle = _bundle()
    report = predict(bundle)
    bundle["challenges"][0]["controls_hex"] = bundle["training"]["plus"][0]["controls_hex"]
    with pytest.raises(ValueError, match="aliases"):
        audit(bundle, report)
    bundle = _bundle()
    del report["rows"][0]["actual"]["reductions"]
    with pytest.raises(ValueError, match="fields"):
        audit(bundle, report)
    report = predict(bundle)
    report["extra"] = "hidden selection"
    with pytest.raises(ValueError, match="fields"):
        audit(bundle, report)


def test_numeric_readback_tolerance_never_relaxes_identity_or_classification() -> None:
    bundle = _bundle()
    report = predict(bundle)
    report["central_chart"][0][0] += 5e-8
    audit(bundle, report)
    report["model_choice"]["columns"] = 6.
    with pytest.raises(ValueError, match="identity"):
        audit(bundle, report)
    report = predict(bundle)
    report["rows"][0]["models"]["central"]["progress_screen"] = True
    with pytest.raises(ValueError, match="identity"):
        audit(bundle, report)


def test_audit_cold_import_has_no_producer_or_native_dependencies() -> None:
    code = """
import sys
import space_nav.research_central_response_audit
for name in sys.modules:
    assert name != 'space_nav.research_central_response'
    assert not name.startswith(('tudatpy', 'spiceypy', 'numpy', 'scipy'))
"""
    completed = subprocess.run([sys.executable, "-I", "-B", "-c", code],
                               capture_output=True, text=True, check=False)
    assert completed.returncode == 0, completed.stderr


def _response(row: dict[str, Any], scaled: list[float]) -> None:
    row["residual_si"] = [float(Fraction(value) * Fraction(scale))
                          for value, scale in zip(scaled, _SCALES)]
    row["scaled_residual"] = [float(Fraction(value) / Fraction(scale))
                              for value, scale in zip(row["residual_si"], _SCALES)]
    row["final_state_si"] = list(row["residual_si"])


def test_quality_ratio_boundary_and_both_baselines_remain_exact_gates() -> None:
    bundle = _bundle()
    x0 = [float.fromhex(word) for word in bundle["x0_hex"]]
    base = [3., 0., 0., 1., 1., 1.]
    for row in [bundle["baseline"], *bundle["mixed_baselines"].values(),
                *bundle["training"]["plus"], *bundle["training"]["minus"],
                *bundle["challenges"]]:
        delta = Fraction(float.fromhex(row["parameters_hex"][0])) - Fraction(x0[0])
        _response(row, [float(Fraction(base[0]) + 128 * delta), *base[1:]])
    _response(bundle["challenges"][-1], [1., 2., 2., 1., 0., 0.])
    report = predict(bundle)
    mixed = report["rows"][-1]
    assert mixed["actual"]["reductions"] == [1., 1.]
    assert mixed["models"]["central"]["predicted_reduction"] == 4.
    assert mixed["models"]["central"]["quality_ratios"] == [.25, .25]
    assert mixed["models"]["central"]["progress_screen"] is True
    audit(bundle, report)
    _response(bundle["mixed_baselines"]["last"], [0.] * 6)
    report = predict(bundle)
    assert report["rows"][-1]["actual"]["reductions"][1] < 0
    assert report["rows"][-1]["actual"]["nonregression_both"] is False
    assert report["primary"]["central_progress_screen"] is False
    audit(bundle, report)


@pytest.mark.parametrize("above", [False, True])
def test_original_decimal_sign_margin_is_not_binary64_or_readback_tolerance(above: bool) -> None:
    bundle = _bundle(zero=True)
    x0 = float.fromhex(bundle["x0_hex"][0])
    root = math.sqrt(.002)
    # Adjacent binary64 amplitudes bracket the exact 1/1000 cost margin.
    amplitude = math.nextafter(root, math.inf if above else 0.)
    _response(bundle["baseline"], [amplitude, 0., 0., 0., 0., 0.])
    amplitude = bundle["baseline"]["scaled_residual"][0]
    margin = Fraction(amplitude) ** 2 / 2
    assert (margin > Fraction(1, 1000)) is above
    for row in [*bundle["mixed_baselines"].values(), *bundle["training"]["plus"],
                *bundle["training"]["minus"], *bundle["challenges"]]:
        delta = Fraction(float.fromhex(row["parameters_hex"][0])) - Fraction(x0)
        value = Fraction(amplitude) * (1 + 64 * delta)
        _response(row, [float(value), 0., 0., 0., 0., 0.])
    _response(bundle["challenges"][-1], [0.] * 6)
    report = predict(bundle)
    assert report["primary"]["central_progress_screen"] is above
    audit(bundle, report)


def test_baseline_and_training_rows_need_no_challenge_id() -> None:
    bundle = _bundle()
    for row in [bundle["baseline"], *bundle["mixed_baselines"].values(),
                *bundle["training"]["plus"], *bundle["training"]["minus"]]:
        del row["id"]
    audit(bundle, predict(bundle))
