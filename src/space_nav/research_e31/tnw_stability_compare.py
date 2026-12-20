"""One artificial W-construction comparison and the guard-only counterfactual."""

from __future__ import annotations

import math
from fractions import Fraction
from typing import Any, TypedDict

from . import tnw_diagnostic as _baseline
from .tnw_stability_cases import AXIS_ATOL, SEP_LIMIT, VECTOR_LIMIT, Case

_COMPONENT_ATOL = Fraction(AXIS_ATOL)
_VECTOR_TOL = Fraction(VECTOR_LIMIT)
_PAIR_NAMES = ("TN", "TW", "NW")


def _compare_to_normalized(
    component: Fraction,
    norm_squared: Fraction,
    bound: Fraction,
) -> int:
    """Compare component / sqrt(norm_squared) to bound using exact arithmetic."""
    ray_sign, bound_sign = _baseline._sign(component), _baseline._sign(bound)
    if ray_sign != bound_sign:
        return (ray_sign > bound_sign) - (ray_sign < bound_sign)
    if not ray_sign:
        return 0
    return ray_sign * _baseline._sign(component**2 - norm_squared * bound**2)


def _direction_matches(
    rounded: _baseline._Vec3[Fraction],
    ray: _baseline._Vec3[Fraction],
) -> list[bool]:
    norm_squared = _baseline._exact_dot(ray, ray)
    return [
        _compare_to_normalized(r, norm_squared, a - _COMPONENT_ATOL) >= 0
        and _compare_to_normalized(r, norm_squared, a + _COMPONENT_ATOL) <= 0
        for a, r in zip(rounded, ray, strict=True)
    ]


def _dot_rejects(value: Fraction) -> bool:
    return abs(value) > _VECTOR_TOL


def _exact_checks(
    axes: dict[str, _baseline._Vec3[float]],
    rays: dict[str, _baseline._Vec3[Fraction]],
) -> dict[str, bool]:
    exact = {name: _baseline._exact(axis) for name, axis in axes.items()}
    norm_low, norm_high = (1 - _VECTOR_TOL) ** 2, (1 + _VECTOR_TOL) ** 2
    cross_tn = _baseline._cross(exact["T"], exact["N"])
    right_residual = sum(
        (a - b) ** 2 for a, b in zip(cross_tn, exact["W"], strict=True)
    )
    return {
        "signed_reference": all(
            all(_direction_matches(exact[name], rays[name])) for name in ("T", "N", "W")
        ),
        "unit": all(
            norm_low <= _baseline._exact_dot(axis, axis) <= norm_high
            for axis in exact.values()
        ),
        "orthogonal": all(
            not _dot_rejects(_baseline._exact_dot(exact[pair[0]], exact[pair[1]]))
            for pair in _PAIR_NAMES
        ),
        "right_handed": right_residual <= _VECTOR_TOL**2,
    }


class _Shadow(TypedDict):
    scaled_cross_hex: list[str]
    axes_hex: dict[str, list[str]]
    replay: list[_baseline._ReplayStage]
    exact_checks: dict[str, bool]
    passed: bool


class _GuardObservation(TypedDict):
    exact_dot: str
    rounded_dot_hex: str
    rounded_rejects: bool
    exact_rejects: bool


def _events(replay: list[_baseline._ReplayStage]) -> dict[str, str | list[str]]:
    return {entry["stage"]: entry["value"] for entry in replay}


def _admitted(
    baseline: _baseline._Result,
    events: dict[str, str | list[str]],
) -> bool:
    if (
        baseline["getter_geometry"]["verdict"] != "above"
        or baseline["rounded_geometry"]["verdict"] != "above"
    ):
        return False
    position, velocity, separator = (
        events.get(stage) for stage in ("position_norm", "velocity_norm", "separation")
    )
    if (
        not isinstance(position, str)
        or not isinstance(velocity, str)
        or not isinstance(separator, str)
    ):
        return False
    return (
        0.0 < float.fromhex(position) < math.inf
        and 0.0 < float.fromhex(velocity) < math.inf
        and SEP_LIMIT < float.fromhex(separator) < math.inf
    )


def _shadow(baseline: _baseline._Result, t_words: str | list[str]) -> _Shadow:
    if not isinstance(t_words, list):
        raise ValueError("the baseline tangent did not supply three binary64 words")
    tx, ty, tz = map(float.fromhex, t_words)
    t = tx, ty, tz
    x, y, z, vx, vy, vz = map(float.fromhex, baseline["relative_si_hex"])
    exact_r = _baseline._exact((x, y, z))
    exact_v = _baseline._exact((vx, vy, vz))
    exact_cross = _baseline._cross(exact_r, exact_v)
    maximum = max(map(abs, exact_cross))
    # Positive exact scaling keeps a magnitude-one coordinate. Fraction
    # conversion rounds the ratio once; exact zero becomes positive zero.
    cx, cy, cz = (float(component / maximum) for component in exact_cross)
    scaled = cx, cy, cz
    w = _baseline._normed(scaled, math.hypot(*scaled))
    raw_n = _baseline._cross(w, t)
    n = _baseline._normed(raw_n, math.hypot(*raw_n))
    axes = {"T": t, "N": n, "W": w}
    replay: list[_baseline._ReplayStage] = []
    verdict = _baseline._validate_axes(axes, replay)
    replay.append({"stage": "verdict", "value": verdict})
    rays = {"T": exact_v, "N": _baseline._cross(exact_cross, exact_v), "W": exact_cross}
    checks = _exact_checks(axes, rays)
    return {
        "scaled_cross_hex": _baseline._words(scaled),
        "axes_hex": {name: _baseline._words(axis) for name, axis in axes.items()},
        "replay": replay,
        "exact_checks": checks,
        "passed": verdict == "pass" and all(checks.values()),
    }


def _guard(
    baseline: _baseline._Result,
    events: dict[str, str | list[str]],
) -> _GuardObservation | None:
    dot_hex = events.get("dot_TW")
    dots = baseline["axis_reference"]["axis_dots"]
    if events["verdict"] != "dot_TW" or not isinstance(dot_hex, str) or dots is None:
        return None
    exact_dot = Fraction(dots["TW"])
    return {
        "exact_dot": str(exact_dot),
        "rounded_dot_hex": dot_hex,
        "rounded_rejects": abs(float.fromhex(dot_hex)) > VECTOR_LIMIT,
        "exact_rejects": _dot_rejects(exact_dot),
    }


def evaluate(case: Case) -> dict[str, Any]:
    """Record the baseline and the permitted comparison for one artificial case."""
    baseline = _baseline.compute(case.spacecraft, case.central)
    events = _events(baseline["replay"])
    baseline_matches = (
        events["verdict"] == case.expected_verdict
        and tuple(baseline["findings"]) == case.expected_findings
    )
    shadow: _Shadow | None = None
    guard: _GuardObservation | None = None
    passed = False
    if baseline_matches:
        match case.role:
            case "construction" | "signed-control":
                if _admitted(baseline, events):
                    shadow = _shadow(baseline, events["T"])
                    passed = shadow["passed"]
            case "guard":
                guard = _guard(baseline, events)
                passed = (
                    guard is not None
                    and guard["rounded_rejects"]
                    and not guard["exact_rejects"]
                )
            case "excluded":
                passed = True

    return {
        "id": case.id,
        "baseline": baseline,
        "baseline_matches": baseline_matches,
        "shadow": shadow,
        "guard_observation": guard,
        "passed": passed,
    }


def ties() -> dict[str, str | bool]:
    """Check exact scalar ties separately from the vector fixtures."""
    return {
        "exact_separation_verdict": _baseline.separation_verdict(Fraction(0)),
        "positive_dot_rejects": _dot_rejects(_VECTOR_TOL),
        "negative_dot_rejects": _dot_rejects(-_VECTOR_TOL),
    }
