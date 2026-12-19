"""Recompute the saved TNW arithmetic without importing its report producer."""

import math
import operator
from fractions import Fraction


_LIMIT = 1e-12
_EXACT_LIMIT = Fraction(*_LIMIT.as_integer_ratio())
_AXES = ("T", "N", "W")
_ORTHOGONAL_PAIRS = ((0, 1, "TN"), (0, 2, "TW"), (1, 2, "NW"))
_CYCLE = ((1, 2), (2, 0), (0, 1))
type _FloatVector = tuple[float, ...]
type _DyadicVector = tuple[Fraction, ...]
type _Event = dict[str, str | list[str]]


def _dyadic(word: float) -> Fraction:
    numerator, denominator = word.as_integer_ratio()
    return Fraction(numerator, denominator)


def _dyadics(vector: _FloatVector) -> _DyadicVector:
    return tuple(map(_dyadic, vector))


def _determinants(left: _DyadicVector, right: _DyadicVector) -> _DyadicVector:
    return tuple(left[i] * right[j] - left[j] * right[i] for i, j in _CYCLE)


def _inner(left: _DyadicVector, right: _DyadicVector) -> Fraction:
    return sum(map(operator.mul, left, right), start=Fraction(0))


def _sign(number: Fraction) -> int:
    return (number > 0) - (number < 0)


def separation_verdict(d: Fraction) -> str:
    """Apply the independent strict gate to exact D after norm validation."""
    return "at-or-below" if d <= 0 else "above"


def _binary64_difference(left: float, right: float, exact: Fraction) -> float:
    # Dividing the exact integer ratio rounds once. A rational zero loses the
    # sign of the IEEE subtraction (-0) - (+0).
    if not exact:
        if left == right == 0.0:
            return -0.0 if left.hex().startswith("-") and right.hex()[0] != "-" else 0.0
        return 0.0
    try:
        return exact.numerator / exact.denominator
    except OverflowError as exc:
        raise ValueError("relative state subtraction overflowed binary64") from exc


def _geometry(
    position_m: _DyadicVector, velocity_m_s: _DyadicVector
) -> tuple[dict[str, object], tuple[_DyadicVector, ...] | None]:
    r_squared = _inner(position_m, position_m)
    v_squared = _inner(velocity_m_s, velocity_m_s)
    rv = _inner(position_m, velocity_m_s)
    dot_sign = _sign(rv)
    if not r_squared or not v_squared:
        return {
            "verdict": "invalid-zero-norm",
            "d": None,
            "sine_squared": None,
            "dot_sign": dot_sign,
        }, None
    normal = _determinants(position_m, velocity_m_s)
    normal_squared = _inner(normal, normal)
    scale = r_squared * v_squared
    difference = normal_squared - scale * _EXACT_LIMIT**2
    ideal = None
    if difference > 0:
        ideal = (velocity_m_s, _determinants(normal, velocity_m_s), normal)
    return {
        "verdict": separation_verdict(difference),
        "d": str(difference),
        "sine_squared": str(normal_squared / scale),
        "dot_sign": dot_sign,
    }, ideal


def _rounded_cross(left: _FloatVector, right: _FloatVector) -> _FloatVector:
    # Preserve the three pairs of rounded products of the pinned arithmetic.
    return tuple(
        operator.sub(left[i] * right[j], left[j] * right[i]) for i, j in _CYCLE
    )


def orthogonality_finding(exact_dot: Fraction, replay_dot: float) -> str | None:
    """Compare the exact dot of stored axes with the pinned rounded predicate."""
    if abs(replay_dot) <= _LIMIT:
        return None
    if abs(exact_dot) > _EXACT_LIMIT:
        return "axis-construction-defect"
    return "guard-evaluation-rounding"


def _run_guards(
    axes: tuple[_FloatVector, ...], record: list[_Event]
) -> tuple[str, str | None]:
    for tag, axis in zip(_AXES, axes, strict=True):
        norm = math.hypot(*axis)
        stage = f"unit_{tag}"
        record.append({"stage": stage, "value": norm.hex()})
        if not math.isclose(1.0, norm, abs_tol=_LIMIT, rel_tol=0.0):
            return stage, None

    for i, j, name in _ORTHOGONAL_PAIRS:
        value = sum(map(operator.mul, axes[i], axes[j]))
        stage = f"dot_{name}"
        record.append({"stage": stage, "value": value.hex()})
        finding = orthogonality_finding(
            _inner(_dyadics(axes[i]), _dyadics(axes[j])), value
        )
        if finding is not None:
            return stage, finding
    distance = math.dist(_rounded_cross(axes[0], axes[1]), axes[2])
    record.append({"stage": "handedness", "value": distance.hex()})
    return ("handedness" if distance > _LIMIT else "pass"), None


def _axis_checks(
    axes: tuple[_FloatVector, ...],
    ideal: tuple[_DyadicVector, ...] | None,
    reference: dict[str, object],
) -> None:
    t, n, w = exact_axes = tuple(map(_dyadics, axes))
    errors = tuple(
        built - wanted for built, wanted in zip(_determinants(t, n), w, strict=True)
    )
    reference.update(
        ideal_axis_dot_signs=None
        if ideal is None
        else {
            label: _sign(_inner(ray, axis))
            for label, ray, axis in zip(_AXES, ideal, exact_axes, strict=True)
        },
        axis_norms_squared={
            label: str(_inner(axis, axis))
            for label, axis in zip(_AXES, exact_axes, strict=True)
        },
        axis_dots={
            name: str(_inner(exact_axes[i], exact_axes[j]))
            for i, j, name in _ORTHOGONAL_PAIRS
        },
        handedness_residual_squared=str(_inner(errors, errors)),
    )


def _replay(
    state_si: _FloatVector,
    ideal: tuple[_DyadicVector, ...] | None,
    reference: dict[str, object],
) -> tuple[list[_Event], str, str | None]:
    position_m = state_si[:3]
    velocity_m_s = state_si[3:]
    position_norm = math.hypot(*position_m)
    velocity_norm = math.hypot(*velocity_m_s)
    record: list[_Event] = [
        {"stage": "position_norm", "value": position_norm.hex()},
        {"stage": "velocity_norm", "value": velocity_norm.hex()},
    ]
    if not 0.0 < position_norm < math.inf:
        return record, "invalid-position-norm", None
    if not 0.0 < velocity_norm < math.inf:
        return record, "invalid-velocity-norm", None
    position_unit = tuple(component / position_norm for component in position_m)
    t = tuple(component / velocity_norm for component in velocity_m_s)
    cross = _rounded_cross(position_unit, t)
    separation = math.hypot(*cross)
    record.extend(
        [
            {"stage": "position_hat", "value": [x.hex() for x in position_unit]},
            {"stage": "T", "value": [x.hex() for x in t]},
            {"stage": "scaled_cross", "value": [x.hex() for x in cross]},
            {"stage": "separation", "value": separation.hex()},
        ]
    )
    reference["scaled_cross_exact"] = list(
        map(str, _determinants(_dyadics(position_unit), _dyadics(t)))
    )
    if separation <= _LIMIT:
        return record, "separation", None
    w = tuple(component / separation for component in cross)
    raw_n = _rounded_cross(w, t)
    n_norm = math.hypot(*raw_n)
    n = tuple(component / n_norm for component in raw_n)
    record.extend(
        [
            {"stage": "W", "value": [x.hex() for x in w]},
            {"stage": "N", "value": [x.hex() for x in n]},
        ]
    )
    axes = (t, n, w)
    _axis_checks(axes, ideal, reference)
    verdict, finding = _run_guards(axes, record)
    return record, verdict, finding


def compute(spacecraft: _FloatVector, central: _FloatVector) -> dict[str, object]:
    """Independently verify one admitted pair of finite SI getter states."""
    getter_differences = tuple(
        _dyadic(vehicle) - _dyadic(body)
        for vehicle, body in zip(spacecraft, central, strict=True)
    )
    rounded = tuple(
        _binary64_difference(vehicle, body, difference)
        for vehicle, body, difference in zip(
            spacecraft, central, getter_differences, strict=True
        )
    )
    if not all(map(math.isfinite, rounded)):
        raise ValueError("relative state subtraction overflowed binary64")
    getter_geometry, _ = _geometry(getter_differences[:3], getter_differences[3:])
    rounded_geometry, ideal = _geometry(_dyadics(rounded[:3]), _dyadics(rounded[3:]))
    reference: dict[str, object] = {
        "ideal_rays": None
        if ideal is None
        else {
            label: list(map(str, ray)) for label, ray in zip(_AXES, ideal, strict=True)
        },
        "ideal_axis_dot_signs": None,
        "scaled_cross_exact": None,
        "axis_norms_squared": None,
        "axis_dots": None,
        "handedness_residual_squared": None,
    }
    events, verdict, orthogonality = _replay(rounded, ideal, reference)
    events.append({"stage": "verdict", "value": verdict})

    getter_status = getter_geometry["verdict"]
    rounded_status = rounded_geometry["verdict"]
    findings: list[str] = []
    if getter_status == rounded_status == "at-or-below":
        findings.append("represented-geometry-inadmissible")
    if (getter_status, rounded_status) in {
        ("above", "at-or-below"),
        ("at-or-below", "above"),
    }:
        findings.append("subtraction-sensitive")
    if any(entry["stage"] == "separation" for entry in events):
        if (verdict != "separation") != (rounded_status == "above"):
            findings.append("separator-rounding-mismatch")
    if orthogonality is not None and rounded_status == "above":
        findings.append(orthogonality)
    return {
        "relative_si_hex": [x.hex() for x in rounded],
        "getter_geometry": getter_geometry,
        "rounded_geometry": rounded_geometry,
        "findings": findings,
        "replay": events,
        "axis_reference": reference,
    }
