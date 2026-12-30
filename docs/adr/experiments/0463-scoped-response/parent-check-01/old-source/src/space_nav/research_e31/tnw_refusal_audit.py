"""Independently audit one artificial TNW refusal from an admitted sidecar."""

from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path
import sys
from typing import cast

from .tnw_audit_math import compute
from .tnw_refusal_contract import (
    CAPTURE_SCHEMA,
    MAX_BYTES,
    CaptureAdmission,
    decode,
    encode,
    is_sha256,
)

_RECEIPT_SCHEMA = "ariadna-tnw-refusal-audit-v1"
_LIMIT_HEX = (1e-12).hex()
_SCALAR_STAGES = frozenset(
    (
        "position_norm",
        "velocity_norm",
        "separation",
        "unit_T",
        "unit_N",
        "unit_W",
        "dot_TN",
        "dot_TW",
        "dot_NW",
        "handedness",
    )
)
_VECTOR_STAGES = frozenset(("position_hat", "T", "scaled_cross", "W", "N"))
_NORM_STAGES = frozenset(("position_norm", "velocity_norm"))
_SEPARATION_ERROR = (
    "TNW basis is degenerate: normalized cross-product norm must be greater than 1e-12"
)
_UNIT_ERROR = "TNW basis axes must be unit vectors"
_PAIR_ERROR = "TNW basis axes must be mutually orthogonal"
_REFUSALS = {
    "invalid-position-norm": "relative_position_m must have finite nonzero norm",
    "invalid-velocity-norm": "relative_velocity_m_s must have finite nonzero norm",
    "separation": _SEPARATION_ERROR,
    "unit_T": _UNIT_ERROR,
    "unit_N": _UNIT_ERROR,
    "unit_W": _UNIT_ERROR,
    "dot_TN": _PAIR_ERROR,
    "dot_TW": _PAIR_ERROR,
    "dot_NW": _PAIR_ERROR,
    "handedness": "TNW basis must satisfy T cross N equals W",
}


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _read_bounded(path: Path) -> bytes:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f"{path.name} exceeds the {MAX_BYTES}-byte limit")
    return raw


def _fields(value: object, names: str, label: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != set(names.split()):
        raise ValueError(f"unexpected {label} fields")
    return cast(dict[str, object], value)


def _float_word(value: object, label: str) -> float:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a binary64 hex word")
    try:
        result = float.fromhex(value)
    except OverflowError as error:
        raise ValueError(f"nonfinite {label}") from error
    if not math.isfinite(result) or result.hex() != value:
        raise ValueError(f"invalid or noncanonical {label}")
    return result


def _vector_words(value: object, arity: int, label: str) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != arity:
        raise ValueError(f"{label} must have {arity} binary64 words")
    return tuple(_float_word(word, label) for word in value)


def _safe_nonnegative_int(value: object, label: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")
    return value


def _expected_exception(verdict: str) -> dict[str, object]:
    return {"predicate": verdict, "type": "ValueError", "message": _REFUSALS[verdict]}


def _require_digest(raw: bytes, expected: str, label: str) -> str:
    actual = _digest(raw)
    if not is_sha256(expected) or actual != expected:
        raise ValueError(f"{label} SHA-256 mismatch")
    return actual


def _readback(
    record: object,
    invocation: dict[str, object],
    role: str,
) -> tuple[float, ...] | None:
    if record is None:
        return None
    row = _fields(record, "role invocation state_si_hex", role)
    if row["role"] != role or encode(row["invocation"]) != encode(invocation):
        raise ValueError(f"{role} readback does not belong to this invocation")
    if row["state_si_hex"] is None:
        return None
    return _vector_words(row["state_si_hex"], 6, f"{role} SI state")


def _trace(value: object) -> list[dict[str, object]]:
    if (
        not isinstance(value, list)
        or len(value) > len(_SCALAR_STAGES | _VECTOR_STAGES) + 1
    ):
        raise ValueError("invalid trace size or type")
    result: list[dict[str, object]] = []
    for row in value:
        stage = _fields(row, "stage value", "trace stage")
        name, word = stage["stage"], stage["value"]
        if not isinstance(name, str):
            raise ValueError("invalid trace stage name")
        if name in _VECTOR_STAGES:
            _vector_words(word, 3, name)
        elif name in _SCALAR_STAGES:
            if not (
                name in _NORM_STAGES and word == {"nonfinite": "positive-infinity"}
            ):
                _float_word(word, name)
        elif name == "verdict":
            if not isinstance(word, str) or word not in _REFUSALS:
                raise ValueError("a refusal trace must identify its failing predicate")
        else:
            raise ValueError(f"unknown trace stage: {name}")
        result.append(stage)
    return result


def _typed_replay(reference: dict[str, object]) -> list[dict[str, object]]:
    # The legacy independent math uses float.hex() in its own report. The
    # sidecar deliberately distinguishes reached infinite norms from words.
    return [
        {"stage": row["stage"], "value": {"nonfinite": "positive-infinity"}}
        if row["stage"] in _NORM_STAGES and row["value"] == "inf"
        else row
        for row in cast(list[dict[str, object]], reference["replay"])
    ]


def audit_capture(
    raw: bytes,
    *,
    admission: CaptureAdmission,
    expected_sha256: str,
) -> dict[str, object]:
    """Verify one artificial callback using separately trusted admission and digest."""
    capture_sha256 = _require_digest(raw, expected_sha256, "capture")
    capture = _fields(
        decode(raw),
        "schema kind admission_sha256 admission frame invocation spacecraft central "
        "relative_si_hex thresholds_hex replay exception",
        "capture",
    )
    if capture["schema"] != CAPTURE_SCHEMA or capture["kind"] != "artificial":
        raise ValueError("only an artificial TNW refusal capture is supported")
    if (
        capture["admission_sha256"] != admission.sha256
        or encode(capture["admission"]) != encode(admission.as_record())
        or encode(capture["frame"]) != encode(admission.frame())
    ):
        raise ValueError("capture provenance does not match trusted admission")
    if capture["thresholds_hex"] != {"separation": _LIMIT_HEX, "vector": _LIMIT_HEX}:
        raise ValueError("capture thresholds differ from the qualified reference")

    invocation = _fields(
        capture["invocation"],
        "admission_sha256 callback_ordinal epoch_tdb_s_hex native_epoch_key",
        "invocation",
    )
    if invocation["admission_sha256"] != admission.sha256:
        raise ValueError("invocation does not belong to trusted admission")
    _safe_nonnegative_int(invocation["callback_ordinal"], "callback ordinal")
    _float_word(invocation["epoch_tdb_s_hex"], "callback TDB epoch")
    if invocation["native_epoch_key"] is not None:
        raise ValueError("artificial float callback did not supply a native time key")
    spacecraft = _readback(capture["spacecraft"], invocation, "spacecraft")
    central = _readback(capture["central"], invocation, "central")
    relative = capture["relative_si_hex"]
    if relative is not None:
        _vector_words(relative, 6, "relative SI state")
    observed = _trace(capture["replay"])
    exception = _fields(capture["exception"], "predicate type message", "exception")
    predicate = exception["predicate"]
    if (
        not isinstance(predicate, str)
        or predicate not in _REFUSALS
        or exception["type"] != "ValueError"
    ):
        raise ValueError("unsupported TNW refusal exception")
    if not isinstance(exception["message"], str):
        raise ValueError("invalid refusal message")

    source = {
        "schema": _RECEIPT_SCHEMA,
        "kind": "artificial",
        "capture_sha256": capture_sha256,
        "admission_sha256": admission.sha256,
        "invocation": invocation,
    }
    if spacecraft is None or central is None or relative is None:
        return source | {
            "status": "insufficient-evidence",
            "reason": "missing-state-or-difference",
        }
    try:
        reference = compute(spacecraft, central)
    except (ValueError, ArithmeticError):
        return source | {
            "status": "replay-mismatch",
            "reason": "unreproducible-operands",
        }
    if relative != reference["relative_si_hex"]:
        return source | {"status": "replay-mismatch", "reason": "rounded-subtraction"}
    expected = _typed_replay(reference)
    verdict = cast(str, expected[-1]["value"])
    if verdict == "pass" or exception != _expected_exception(verdict):
        return source | {"status": "replay-mismatch", "reason": "first-refusal"}
    for index, event in enumerate(observed):
        if index >= len(expected) or event != expected[index]:
            return source | {"status": "replay-mismatch", "reason": f"stage[{index}]"}
    if len(observed) < len(expected):
        return source | {
            "status": "insufficient-evidence",
            "reason": "missing-replay-stages",
        }
    return source | {
        "status": "reproduced",
        "first_refusal": exception,
        "findings": reference["findings"],
        "reference": reference,
    }


def main(argv: list[str] | None = None) -> int:
    """Read an externally identified admission and sidecar, then emit one receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--capture-sha256", required=True)
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args(argv)
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 14):
        parser.error(
            "use the pinned CPython 3.12.14 environment for the binary64 replay"
        )

    try:
        if args.capture.name.endswith(".tmp"):
            raise ValueError("a temporary capture cannot be audited")
        admission_raw = _read_bounded(args.admission)
        admission_sha256 = _require_digest(
            admission_raw, args.admission_sha256, "admission"
        )
        admission = CaptureAdmission.from_bytes(admission_raw)
        if admission.sha256 != admission_sha256:
            raise ValueError("trusted admission must use the canonical byte encoding")
        receipt = audit_capture(
            _read_bounded(args.capture),
            admission=admission,
            expected_sha256=args.capture_sha256,
        )
        output = encode(receipt)
        with args.receipt.open("xb") as stream:
            stream.write(output)
    except (OSError, ValueError, OverflowError) as error:
        print(f"TNW refusal evidence rejected: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
