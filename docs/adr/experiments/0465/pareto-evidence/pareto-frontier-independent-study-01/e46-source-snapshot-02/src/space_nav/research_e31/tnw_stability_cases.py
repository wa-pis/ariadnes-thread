"""Frozen artificial E31.7 operand and baseline manifest (ADR0424)."""

from dataclasses import dataclass
import json
from typing import Literal

DESIGN_REVISION = "6e29ccd3b64ec434959d4aa726613d6e3c41033b"
SEP_LIMIT = 1e-12
VECTOR_LIMIT = 1e-12
AXIS_ATOL = 1e-12
type _Role = Literal["construction", "signed-control", "guard", "excluded"]


@dataclass(frozen=True, slots=True)
class Case:
    """One artificial, co-frame SSB/J2000 SI pair and expected replay."""

    id: str
    role: _Role
    spacecraft: tuple[float, ...]
    central: tuple[float, ...]
    expected_verdict: str
    expected_findings: tuple[str, ...] = ()


_ZERO = (0.0,) * 6
# Frozen words from the E31.5 targeted suite at the design revision.
_CONSTRUCTION = (
    -0.3539639388996121,
    0.08038912173994439,
    0.5289583320153723,
    -0.3539639380589369,
    0.08038912215623277,
    0.5289583328793,
)
_EVALUATION = (
    0.06882219737769257,
    0.6068982110666061,
    0.8742061796392937,
    0.06882769144627919,
    0.6069032813169585,
    0.8742107312399411,
)
_SIGNED = (-2.0, -0.0, 0.0, 0.0, 3.0, -0.0)
_PERMUTED = tuple(_SIGNED[i] for i in (1, 2, 0, 4, 5, 3))
_SCALED = tuple(2 * x for x in _SIGNED[:3]) + tuple(x / 2 for x in _SIGNED[3:])

CASES = (
    Case(
        "construction",
        "construction",
        _CONSTRUCTION,
        _ZERO,
        "dot_TW",
        ("axis-construction-defect",),
    ),
    Case(
        "guard-rounding",
        "guard",
        _EVALUATION,
        _ZERO,
        "dot_TW",
        ("guard-evaluation-rounding",),
    ),
    Case("signed", "signed-control", _SIGNED, _ZERO, "pass"),
    Case("signed-permuted", "signed-control", _PERMUTED, _ZERO, "pass"),
    Case("signed-scaled", "signed-control", _SCALED, _ZERO, "pass"),
    Case(
        "zero-velocity",
        "excluded",
        (1.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        _ZERO,
        "invalid-velocity-norm",
    ),
    Case(
        "parallel",
        "excluded",
        (1.0, 0.0, 0.0, 2.0, 0.0, 0.0),
        _ZERO,
        "separation",
        ("represented-geometry-inadmissible",),
    ),
    Case(
        "antiparallel",
        "excluded",
        (1.0, 0.0, 0.0, -2.0, 0.0, 0.0),
        _ZERO,
        "separation",
        ("represented-geometry-inadmissible",),
    ),
    Case(
        "subtraction-flip",
        "excluded",
        (1.0, 0.0, 0.0, 1.0, SEP_LIMIT, 0.0),
        (0.0, 0.0, 0.0, 2.0**-55, 0.0, 0.0),
        "separation",
        ("subtraction-sensitive",),
    ),
    Case(
        "separator-false-pass",
        "excluded",
        (1.0, 0.75, 2.0, 1.0000000000026041, 0.75, 2.0),
        _ZERO,
        "pass",
        ("represented-geometry-inadmissible", "separator-rounding-mismatch"),
    ),
    Case(
        "separator-false-refusal",
        "excluded",
        (1.0, 0.0, 0.0, 0.9999999999999999, 6e-13, 7.999999999999999e-13),
        _ZERO,
        "separation",
        ("separator-rounding-mismatch",),
    ),
)


def manifest() -> dict[str, object]:
    """Describe the exact artificial inputs, units and ordered case roles."""
    return {
        "origin": "SSB",
        "orientation": "J2000",
        "position_unit": "m",
        "velocity_unit": "m/s",
        "thresholds_hex": {
            "separation": SEP_LIMIT.hex(),
            "vector": VECTOR_LIMIT.hex(),
            "direction_cosine_atol": AXIS_ATOL.hex(),
        },
        "cases": [
            {
                "id": case.id,
                "role": case.role,
                "spacecraft_si_hex": [x.hex() for x in case.spacecraft],
                "central_si_hex": [x.hex() for x in case.central],
                "expected_verdict": case.expected_verdict,
                "expected_findings": list(case.expected_findings),
            }
            for case in CASES
        ],
    }


def encode(data: object) -> bytes:
    """Serialize a canonical ASCII receipt, preserving signed hex words."""
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
