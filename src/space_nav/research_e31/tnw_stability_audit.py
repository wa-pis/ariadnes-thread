"""Independently replay the artificial TNW construction sensitivity screen."""

import math
from fractions import Fraction
from typing import cast

from . import tnw_audit_math as _math
from .tnw_stability_cases import AXIS_ATOL, SEP_LIMIT, VECTOR_LIMIT, Case


_AXIS_TOLERANCE = Fraction(*AXIS_ATOL.as_integer_ratio())
_VECTOR_TOLERANCE = Fraction(*VECTOR_LIMIT.as_integer_ratio())


def _signed_square(value: Fraction, scale: Fraction) -> tuple[int, Fraction]:
    sign = (value > 0) - (value < 0)
    return sign, sign * value**2 * scale


def _signed_reference(
    axes: tuple[_math._DyadicVector, ...], rays: tuple[_math._DyadicVector, ...]
) -> bool:
    for axis, ray in zip(axes, rays, strict=True):
        norm_squared = _math._inner(ray, ray)
        for actual, component in zip(axis, ray, strict=True):
            target = _signed_square(component, Fraction(1))
            # With a positive normalization, sign plus signed square preserves
            # order, including for comparison endpoints crossing zero.
            if not (
                _signed_square(actual - _AXIS_TOLERANCE, norm_squared)
                <= target
                <= _signed_square(actual + _AXIS_TOLERANCE, norm_squared)
            ):
                return False
    return True


def _exact_checks(
    axes: tuple[_math._FloatVector, ...], rays: tuple[_math._DyadicVector, ...]
) -> dict[str, bool]:
    t, n, w = exact_axes = tuple(map(_math._dyadics, axes))
    lower_unit = (1 - _VECTOR_TOLERANCE) ** 2
    upper_unit = (1 + _VECTOR_TOLERANCE) ** 2
    handedness_error = tuple(
        component - expected
        for component, expected in zip(_math._determinants(t, n), w, strict=True)
    )
    return {
        "signed_reference": _signed_reference(exact_axes, rays),
        "unit": all(
            lower_unit <= _math._inner(axis, axis) <= upper_unit for axis in exact_axes
        ),
        "orthogonal": all(
            abs(_math._inner(exact_axes[i], exact_axes[j])) <= _VECTOR_TOLERANCE
            for i, j, _ in _math._ORTHOGONAL_PAIRS
        ),
        "right_handed": _math._inner(handedness_error, handedness_error)
        <= _VECTOR_TOLERANCE**2,
    }


def _unit(vector: _math._FloatVector) -> _math._FloatVector:
    norm = math.hypot(*vector)
    return tuple(value / norm for value in vector)


def _audit_shadow(
    relative_words: list[str], t: _math._FloatVector
) -> dict[str, object]:
    relative = _math._dyadics(tuple(map(float.fromhex, relative_words)))
    position, velocity = relative[:3], relative[3:]
    cross = _math._determinants(position, velocity)
    peak = max(map(abs, cross))
    ratios = (value / peak for value in cross)
    # Integer true division rounds to binary64 once; the exact ratio 0/1
    # also yields the required positive zero.
    scaled = tuple(ratio.numerator / ratio.denominator for ratio in ratios)
    w = _unit(scaled)
    n = _unit(_math._rounded_cross(w, t))
    axes = (t, n, w)
    replay: list[_math._Event] = []
    verdict, _ = _math._run_guards(axes, replay)
    replay.append({"stage": "verdict", "value": verdict})
    exact = _exact_checks(axes, (velocity, _math._determinants(cross, velocity), cross))
    return {
        "scaled_cross_hex": list(map(float.hex, scaled)),
        "axes_hex": {
            name: list(map(float.hex, axis))
            for name, axis in zip(_math._AXES, axes, strict=True)
        },
        "replay": replay,
        "exact_checks": exact,
        "passed": verdict == "pass" and all(exact.values()),
    }


def _above(geometry: object) -> bool:
    return cast(dict[str, object], geometry)["verdict"] == "above"


def _guard_observation(
    reached: dict[str, str | list[str]],
) -> tuple[dict[str, object], bool]:
    rounded_word = cast(str, reached["dot_TW"])
    t = _math._dyadics(tuple(map(float.fromhex, cast(list[str], reached["T"]))))
    w = _math._dyadics(tuple(map(float.fromhex, cast(list[str], reached["W"]))))
    exact = _math._inner(t, w)
    rounded_rejects = abs(float.fromhex(rounded_word)) > VECTOR_LIMIT
    exact_rejects = abs(exact) > _VECTOR_TOLERANCE
    return {
        "exact_dot": str(exact),
        "rounded_dot_hex": rounded_word,
        "rounded_rejects": rounded_rejects,
        "exact_rejects": exact_rejects,
    }, rounded_rejects and not exact_rejects


def evaluate(case: Case) -> dict[str, object]:
    """Reconstruct all reached binary64 operations and exact test outcomes."""
    baseline = _math.compute(case.spacecraft, case.central)
    reached = {
        cast(str, event["stage"]): event["value"]
        for event in cast(list[_math._Event], baseline["replay"])
    }
    baseline_matches = reached["verdict"] == case.expected_verdict and baseline[
        "findings"
    ] == list(case.expected_findings)
    shadow = observation = None
    passed = False
    if baseline_matches:
        if case.role in {"construction", "signed-control"}:
            if (
                _above(baseline["getter_geometry"])
                and _above(baseline["rounded_geometry"])
                and "separation" in reached
                and float.fromhex(cast(str, reached["separation"])) > SEP_LIMIT
            ):
                # Reaching separation in the replay also proves both original
                # binary64 norms passed the finite, strictly positive gates.
                shadow = _audit_shadow(
                    cast(list[str], baseline["relative_si_hex"]),
                    tuple(map(float.fromhex, cast(list[str], reached["T"]))),
                )
                passed = shadow["passed"] is True
        elif case.role == "guard":
            observation, passed = _guard_observation(reached)
        elif case.role == "excluded":
            passed = True
    return {
        "id": case.id,
        "baseline": baseline,
        "baseline_matches": baseline_matches,
        "shadow": shadow,
        "guard_observation": observation,
        "passed": passed,
    }


def ties() -> dict[str, str | bool]:
    """Evaluate exact scalar equality policies without vector witnesses."""
    return {
        "exact_separation_verdict": _math.separation_verdict(Fraction(0)),
        "positive_dot_rejects": abs(_VECTOR_TOLERANCE) > _VECTOR_TOLERANCE,
        "negative_dot_rejects": abs(-_VECTOR_TOLERANCE) > _VECTOR_TOLERANCE,
    }
