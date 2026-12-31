"""Replay saved TNW operands using the pinned binary64 operation order.

This diagnostic neither reads live body states nor creates commands. Exact
results refer to the represented words; no physical error bounds are implied.
"""

import math
from fractions import Fraction
from typing import TypedDict


_TOLERANCE = 1e-12
_EXACT_TOLERANCE = Fraction(_TOLERANCE)
type _Vec3[Scalar] = tuple[Scalar, Scalar, Scalar]


class _Geometry(TypedDict):
    verdict: str
    d: str | None
    sine_squared: str | None
    dot_sign: int


class _ReplayStage(TypedDict):
    stage: str
    value: str | list[str]


class _AxisReference(TypedDict):
    ideal_rays: dict[str, list[str]] | None
    ideal_axis_dot_signs: dict[str, int] | None
    scaled_cross_exact: list[str] | None
    axis_norms_squared: dict[str, str] | None
    axis_dots: dict[str, str] | None
    handedness_residual_squared: str | None


class _Result(TypedDict):
    relative_si_hex: list[str]
    getter_geometry: _Geometry
    rounded_geometry: _Geometry
    findings: list[str]
    replay: list[_ReplayStage]
    axis_reference: _AxisReference


def _cross[Scalar: (float, Fraction)](
    left: _Vec3[Scalar],
    right: _Vec3[Scalar],
) -> _Vec3[Scalar]:
    x, y, z = left
    a, b, c = right
    return y * c - z * b, z * a - x * c, x * b - y * a


def _exact_dot(left: _Vec3[Fraction], right: _Vec3[Fraction]) -> Fraction:
    return sum((a * b for a, b in zip(left, right, strict=True)), Fraction())


def _words(vector: _Vec3[float]) -> list[str]:
    return [component.hex() for component in vector]


def _exact(vector: _Vec3[float]) -> _Vec3[Fraction]:
    x, y, z = vector
    return Fraction(x), Fraction(y), Fraction(z)


def _normed(vector: _Vec3[float], norm: float) -> _Vec3[float]:
    x, y, z = vector
    return x / norm, y / norm, z / norm


def _sign(value: Fraction) -> int:
    return (value > 0) - (value < 0)


def separation_verdict(d: Fraction) -> str:
    """Apply the strict TNW gate to exact D after checking both vector norms."""
    return "above" if d > 0 else "at-or-below"


def _separation(
    position: _Vec3[Fraction],
    velocity: _Vec3[Fraction],
) -> _Geometry:
    norm_product = _exact_dot(position, position) * _exact_dot(velocity, velocity)
    alignment = _exact_dot(position, velocity)
    sign = _sign(alignment)
    if norm_product == 0:
        return {
            "verdict": "invalid-zero-norm",
            "d": None,
            "sine_squared": None,
            "dot_sign": sign,
        }
    cross = _cross(position, velocity)
    cross_sq = _exact_dot(cross, cross)
    delta = cross_sq - _EXACT_TOLERANCE**2 * norm_product
    return {
        "verdict": separation_verdict(delta),
        "d": str(delta),
        "sine_squared": str(cross_sq / norm_product),
        "dot_sign": sign,
    }


def _validate_axes(
    axes: dict[str, _Vec3[float]],
    trace: list[_ReplayStage],
) -> str:
    # The pinned production guards are short-circuiting. Only emit values
    # actually evaluated, even though exact diagnostic metrics use all axes.
    for name in ("T", "N", "W"):
        axis_norm = math.hypot(*axes[name])
        stage = f"unit_{name}"
        trace.append({"stage": stage, "value": axis_norm.hex()})
        if not math.isclose(axis_norm, 1.0, rel_tol=0.0, abs_tol=_TOLERANCE):
            return stage
    for pair in ("TN", "TW", "NW"):
        left, right = pair
        dot = sum(a * b for a, b in zip(axes[left], axes[right], strict=True))
        stage = f"dot_{pair}"
        trace.append({"stage": stage, "value": dot.hex()})
        if abs(dot) > _TOLERANCE:
            return stage
    residual = math.dist(_cross(axes["T"], axes["N"]), axes["W"])
    trace.append({"stage": "handedness", "value": residual.hex()})
    return "handedness" if residual > _TOLERANCE else "pass"


def _replay(
    position_m: _Vec3[float],
    velocity_m_s: _Vec3[float],
    trace: list[_ReplayStage],
    reference: _AxisReference,
    ideal_rays: dict[str, _Vec3[Fraction]] | None,
) -> str:
    position_norm = math.hypot(*position_m)
    velocity_norm = math.hypot(*velocity_m_s)
    trace.extend(
        (
            {"stage": "position_norm", "value": position_norm.hex()},
            {"stage": "velocity_norm", "value": velocity_norm.hex()},
        )
    )
    if not math.isfinite(position_norm) or position_norm == 0.0:
        return "invalid-position-norm"
    if not math.isfinite(velocity_norm) or velocity_norm == 0.0:
        return "invalid-velocity-norm"

    position_hat = _normed(position_m, position_norm)
    t = _normed(velocity_m_s, velocity_norm)
    cross = _cross(position_hat, t)
    separator = math.hypot(*cross)
    trace.extend(
        (
            {"stage": "position_hat", "value": _words(position_hat)},
            {"stage": "T", "value": _words(t)},
            {"stage": "scaled_cross", "value": _words(cross)},
            {"stage": "separation", "value": separator.hex()},
        )
    )
    reference["scaled_cross_exact"] = [
        str(x) for x in _cross(_exact(position_hat), _exact(t))
    ]
    if separator <= _TOLERANCE:
        return "separation"

    w = _normed(cross, separator)
    n_cross = _cross(w, t)
    n = _normed(n_cross, math.hypot(*n_cross))
    trace.extend(
        ({"stage": "W", "value": _words(w)}, {"stage": "N", "value": _words(n)})
    )
    axes = {"T": t, "N": n, "W": w}
    exact_axes = {name: _exact(axis) for name, axis in axes.items()}
    if ideal_rays is not None:
        reference["ideal_axis_dot_signs"] = {
            name: _sign(_exact_dot(exact_axes[name], ray))
            for name, ray in ideal_rays.items()
        }
    reference["axis_norms_squared"] = {
        name: str(_exact_dot(axis, axis)) for name, axis in exact_axes.items()
    }
    reference["axis_dots"] = {
        pair: str(_exact_dot(exact_axes[pair[0]], exact_axes[pair[1]]))
        for pair in ("TN", "TW", "NW")
    }
    residual_sq = sum(
        (component - target) ** 2
        for component, target in zip(
            _cross(exact_axes["T"], exact_axes["N"]),
            exact_axes["W"],
            strict=True,
        )
    )
    reference["handedness_residual_squared"] = str(residual_sq)
    return _validate_axes(axes, trace)


def compute(spacecraft: tuple[float, ...], central: tuple[float, ...]) -> _Result:
    """Compare saved SI/J2000 spacecraft and body states, rounding once per difference.

    The replay and math alone are not evidence of an observed callback guard.
    Use the provenanced capture path to verify the observed values and verdict.
    """
    if (
        len(spacecraft) != 6
        or len(central) != 6
        or any(
            type(word) is not float or not math.isfinite(word)
            for word in (*spacecraft, *central)
        )
    ):
        raise ValueError(
            "spacecraft and central states require six finite binary64 values each"
        )
    relative = tuple(a - b for a, b in zip(spacecraft, central, strict=True))
    if not all(map(math.isfinite, relative)):
        raise ValueError("relative state subtraction overflowed binary64")
    x, y, z, vx, vy, vz = relative
    position, velocity = (x, y, z), (vx, vy, vz)
    gx, gy, gz, gvx, gvy, gvz = (
        Fraction(a) - Fraction(b) for a, b in zip(spacecraft, central, strict=True)
    )
    getter = _separation((gx, gy, gz), (gvx, gvy, gvz))
    r_exact, v_exact = _exact(position), _exact(velocity)
    rounded = _separation(r_exact, v_exact)
    reference: _AxisReference = {
        "ideal_rays": None,
        "ideal_axis_dot_signs": None,
        "scaled_cross_exact": None,
        "axis_norms_squared": None,
        "axis_dots": None,
        "handedness_residual_squared": None,
    }
    ideal_rays = None
    if rounded["verdict"] == "above":
        c = _cross(r_exact, v_exact)
        # Positive normalization preserves the signs of these exact rays.
        ideal_rays = {"T": v_exact, "N": _cross(c, v_exact), "W": c}
        reference["ideal_rays"] = {
            name: [str(value) for value in ray] for name, ray in ideal_rays.items()
        }
    trace: list[_ReplayStage] = []
    verdict = _replay(position, velocity, trace, reference, ideal_rays)
    findings: list[str] = []
    if getter["verdict"] == rounded["verdict"] == "at-or-below":
        findings.append("represented-geometry-inadmissible")
    if {getter["verdict"], rounded["verdict"]} == {"above", "at-or-below"}:
        findings.append("subtraction-sensitive")
    if (
        rounded["verdict"] != "invalid-zero-norm"
        and not verdict.startswith("invalid-")
        and ((rounded["verdict"] == "above") == (verdict == "separation"))
    ):
        findings.append("separator-rounding-mismatch")
    dots = reference["axis_dots"]
    if (
        rounded["verdict"] == "above"
        and verdict.startswith("dot_")
        and dots is not None
    ):
        exact_dot = abs(Fraction(dots[verdict[4:]]))
        findings.append(
            "axis-construction-defect"
            if exact_dot > _EXACT_TOLERANCE
            else "guard-evaluation-rounding"
        )
    trace.append({"stage": "verdict", "value": verdict})
    return {
        "relative_si_hex": _words(position) + _words(velocity),
        "getter_geometry": getter,
        "rounded_geometry": rounded,
        "findings": findings,
        "replay": trace,
        "axis_reference": reference,
    }
