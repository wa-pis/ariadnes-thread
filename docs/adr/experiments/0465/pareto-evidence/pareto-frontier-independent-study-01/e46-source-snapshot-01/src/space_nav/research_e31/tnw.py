"""Saved TNW evidence and cold verification. No ephemerides or propagation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..research_precision_profiles import (
    FIXED_ORIGIN_PROFILE_IDS,
    STEP_REFINEMENT_PROFILE_ID,
)
from .tnw_archive import read_controls

_GUIDANCE_SHA256 = "18fa8f16c9783979395596442740bb25c8713826da2516da83dddb8f0c8b4093"
_FRAME = {
    "state_origin": "SSB",
    "orientation": "J2000",
    "epoch": "TDB seconds from J2000",
    "position_unit": "m",
    "velocity_unit": "m/s",
}
_BODY = {"departure": "Moon", "arrival": "Mars"}
_RESEARCH_ORIGIN = {
    "departure": "AriadnaResearchOrigin0",
    "arrival": "AriadnaResearchOrigin2",
}
_SAVED_ROLE_PROFILE = {
    **dict.fromkeys(
        ("seed-t2", "probe-t2", "objective", "probe", "returned-repeat"),
        FIXED_ORIGIN_PROFILE_IDS[2],
    ),
    **dict.fromkeys(
        ("seed-t3", "probe-t3", "returned-tighter"), STEP_REFINEMENT_PROFILE_ID
    ),
}
_REPORT = "ariadna-tnw-diagnostic-v1"
_Compute = Callable[[tuple[float, ...], tuple[float, ...]], dict[str, Any]]


class EvidenceError(ValueError):
    """The saved source or report did not fulfill the evidence contract."""


def _unique_object(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise EvidenceError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _json(raw: bytes) -> Any:
    def bad_constant(value: str) -> Any:
        raise EvidenceError(f"invalid JSON number: {value}")

    return json.loads(
        raw, object_pairs_hook=_unique_object, parse_constant=bad_constant
    )


def _encode(value: Any) -> bytes:
    return (
        json.dumps(value, allow_nan=False, sort_keys=True, indent=2) + "\n"
    ).encode()


def _fields(value: Any, keys: str, label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise EvidenceError(f"unexpected fields: {label}")
    return value


def _text(value: Any, label: str) -> None:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise EvidenceError(f"invalid {label}")


def _word(value: Any, label: str) -> float:
    if not isinstance(value, str):
        raise EvidenceError(f"{label} must be a binary64 hex word")
    result = float.fromhex(value)
    if not math.isfinite(result) or result.hex() != value:
        raise EvidenceError(f"invalid/noncanonical binary64 word: {label}")
    return result


def _state(words: Any, label: str) -> tuple[float, ...]:
    if not isinstance(words, list) or len(words) != 6:
        raise EvidenceError(f"{label} must contain six binary64 words")
    return tuple(_word(word, f"{label}[{i}]") for i, word in enumerate(words))


def _getter(
    record: Any, identity: dict[str, Any], role: str
) -> tuple[float, ...] | None:
    if record is None:
        return None
    data = _fields(record, "role identity state_origin state_si_hex", role)
    if (
        data["role"] != role
        or data["state_origin"] != _FRAME["state_origin"]
        or _encode(data["identity"]) != _encode(identity)
    ):
        raise EvidenceError(f"callback or getter provenance mismatch: {role}")
    return _state(data["state_si_hex"], role)


def _callback(raw: bytes, compute: _Compute) -> dict[str, Any]:
    base = {
        "schema": _REPORT,
        "source": {"capture_sha256": hashlib.sha256(raw).hexdigest()},
    }
    snapshot = _fields(
        _json(raw),
        "schema kind guidance_sha256 identity frame spacecraft central relative_si_hex replay",
        "capture",
    )
    if snapshot["schema"] != "ariadna-tnw-callback-v1" or snapshot["kind"] not in (
        "artificial",
        "saved-callback",
    ):
        raise EvidenceError("unsupported capture schema or kind")
    if snapshot["guidance_sha256"] != _GUIDANCE_SHA256:
        raise EvidenceError("different pinned guidance source")
    identity = _fields(
        snapshot["identity"],
        "candidate_id command_id role profile burn callback_ordinal epoch_tdb_s_hex native_epoch_key",
        "identity",
    )
    for key in ("candidate_id", "command_id", "role", "profile", "burn"):
        _text(identity[key], key)
    if identity["burn"] not in _BODY:
        raise EvidenceError("invalid burn")
    if (
        type(identity["callback_ordinal"]) is not int
        or identity["callback_ordinal"] < 0
    ):
        raise EvidenceError("invalid callback ordinal")
    _word(identity["epoch_tdb_s_hex"], "projected callback epoch")
    if identity["native_epoch_key"] is not None:
        _text(identity["native_epoch_key"], "native epoch key")
    frame = _fields(
        snapshot["frame"],
        "state_origin orientation epoch position_unit velocity_unit central_body integration_origin "
        "state_addback_origin",
        "frame",
    )
    body = _BODY[identity["burn"]]
    research_origin = _RESEARCH_ORIGIN[identity["burn"]]
    if (
        any(frame[key] != value for key, value in _FRAME.items())
        or frame["central_body"] != body
        or (frame["integration_origin"], frame["state_addback_origin"])
        not in (("SSB", None), (body, body), (research_origin, research_origin))
    ):
        raise EvidenceError(
            "inconsistent getter frame, units, integration origin or add-back"
        )
    if snapshot["kind"] == "saved-callback" and (
        _SAVED_ROLE_PROFILE.get(identity["role"]) != identity["profile"]
        or (frame["integration_origin"], frame["state_addback_origin"])
        != (research_origin, research_origin)
    ):
        raise EvidenceError(
            "saved callback role, profile or fixed integration origin is inconsistent"
        )
    spacecraft = _getter(snapshot["spacecraft"], identity, "spacecraft")
    central = _getter(snapshot["central"], identity, "central")
    relative = snapshot["relative_si_hex"]
    observed = snapshot["replay"]
    if relative is not None:
        _state(relative, "rounded subtraction")
    if not isinstance(observed, list):
        raise EvidenceError("replay must be a list of observed stages")

    result = base | {
        "kind": snapshot["kind"],
        "guidance_sha256": _GUIDANCE_SHA256,
        "identity": identity,
        "frame": frame,
    }
    if spacecraft is None or central is None or relative is None:
        return result | {
            "status": "insufficient-evidence",
            "reason": "missing-state-or-difference",
        }
    reference = compute(spacecraft, central)
    if relative != reference["relative_si_hex"]:
        return result | {"status": "replay-mismatch", "reason": "rounded-subtraction"}
    expected = reference["replay"]
    for index, event in enumerate(observed):
        if index >= len(expected) or _encode(event) != _encode(expected[index]):
            return result | {"status": "replay-mismatch", "reason": f"stage[{index}]"}
    if len(observed) < len(expected):
        return result | {
            "status": "insufficient-evidence",
            "reason": "missing-replay-stages",
        }
    return result | {"status": "reproduced", "reference": reference}


def _controls(repository: Path, compute: _Compute) -> dict[str, Any]:
    archive = read_controls(repository)
    rows = []
    for item in archive["controls"]:
        data = compute(
            _state(item["spacecraft_si_hex"], "saved spacecraft"),
            _state(item["central_si_hex"], "saved Mars"),
        )
        # These endpoints do not contain callback observations. Use only geometry.
        rows.append(
            item
            | {
                "status": "archive-control",
                "relative_si_hex": data["relative_si_hex"],
                "getter_geometry": data["getter_geometry"],
                "rounded_geometry": data["rounded_geometry"],
                "ideal_rays": data["axis_reference"]["ideal_rays"],
            }
        )
    return {
        "schema": _REPORT,
        "kind": "retained-cutoff-controls",
        "source": archive["source"],
        "controls": rows,
        "historical_failure": archive["historical_failure"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("diagnose", "audit"))
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--capture", type=Path, help="saved callback JSON")
    source.add_argument(
        "--repository", type=Path, help="repository with pinned ADR0422 controls"
    )
    parser.add_argument(
        "--capture-sha256", help="expected SHA-256 from the saved evidence source"
    )
    parser.add_argument(
        "--report", type=Path, required=True, help="new diagnostic or report to audit"
    )
    parser.add_argument("--receipt", type=Path, help="new audit receipt")
    return parser


def _write(path: Path, value: Any) -> None:
    with path.open("xb") as file:
        file.write(_encode(value))


def main(argv: list[str] | None = None) -> int:
    """Compare saved SI vectors and verify their TNW arithmetic from scratch."""
    parser = _parser()
    args = parser.parse_args(argv)
    if (args.capture is None) != (args.capture_sha256 is None):
        parser.error("--capture and --capture-sha256 must be supplied together")
    if (args.action == "audit") != (args.receipt is not None):
        parser.error("--receipt is required only for audit")
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 14):
        parser.error(
            "use the pinned CPython 3.12.14 environment for the binary64 replay"
        )

    if args.action == "audit":
        # Import no diagnostic producer, trajectory, or native bindings in this process.
        from .tnw_audit_math import compute
    else:
        from .tnw_diagnostic import compute

    try:
        if args.capture is not None:
            raw = args.capture.read_bytes()
            if hashlib.sha256(raw).hexdigest() != args.capture_sha256:
                raise EvidenceError("capture digest mismatch")
            expected = _callback(raw, compute)
        else:
            expected = _controls(args.repository, compute)
        if args.action == "audit":
            report = args.report.read_bytes()
            if _encode(_json(report)) != _encode(expected):
                raise EvidenceError("report differs from independent recomputation")
            _write(
                args.receipt,
                {
                    "schema": "ariadna-tnw-audit-v1",
                    "status": "verified",
                    "report_sha256": hashlib.sha256(report).hexdigest(),
                    "source": expected["source"],
                    "verified_kind": expected["kind"],
                },
            )
        else:
            _write(args.report, expected)
    except (OSError, ValueError, OverflowError) as error:
        print(f"TNW evidence refused: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
