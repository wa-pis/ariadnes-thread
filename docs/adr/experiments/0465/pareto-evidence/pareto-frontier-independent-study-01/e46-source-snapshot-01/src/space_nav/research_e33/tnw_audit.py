"""Audit a fixed-origin TNW refusal from independently admitted bytes."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
import hashlib
from pathlib import Path
import sys
from typing import cast

from ..research_e31.tnw_audit_math import compute
from ..research_e31.tnw_refusal_audit import (
    _expected_exception,
    _fields,
    _float_word,
    _read_bounded,
    _readback,
    _require_digest,
    _safe_nonnegative_int,
    _trace,
    _typed_replay,
    _vector_words,
)
from ..research_e31.tnw_refusal_contract import decode, encode, is_sha256, runtime_id

_CAPTURE_SCHEMA = "ariadna-e33-tnw-refusal-v1"
_ADMISSION_SCHEMA = "ariadna-e33-tnw-admission-v1"
_NATIVE_ADMISSION_SCHEMA = "ariadna-e33-tnw-admission-v2"
_NATIVE_CAPTURE_SCHEMA = "ariadna-e33-tnw-refusal-v2"
_AUDIT_SCHEMA = "ariadna-e33-tnw-refusal-audit-v1"
_LIMIT_HEX = (1e-12).hex()
_PROFILE_ORDINAL = {
    "precision-fixed-origin-rkdp87-t2-v1": 0,
    "precision-fixed-origin-rkdp87-t3-v1": 1,
}
_BURN_SCOPE = {
    "departure-burn": ("Moon", "AriadnaResearchOrigin0"),
    "arrival-burn": ("Mars", "AriadnaResearchOrigin2"),
}


def _check_binding(value: object, integration_origin: str, *, startup: bool) -> None:
    binding = _fields(
        value,
        "qualification_sha256 origin_name origin_si_hex epoch_tdb_s_hex "
        "initial_ssb_si_hex initial_local_si_hex spacecraft_getter_si_hex "
        "central_getter_si_hex central_reference_si_hex"
        + (" startup_ordinal startup_epoch_tdb_s_hex" if startup else ""),
        "trusted origin binding",
    )
    if binding["origin_name"] != integration_origin or not is_sha256(
        binding["qualification_sha256"]
    ):
        raise ValueError("fixed origin or qualification identity does not match")
    _float_word(binding["epoch_tdb_s_hex"], "origin TDB epoch")
    if startup:
        _safe_nonnegative_int(binding["startup_ordinal"], "startup callback ordinal")
        if binding["startup_epoch_tdb_s_hex"] != binding["epoch_tdb_s_hex"]:
            raise ValueError("startup callback label differs from frozen ignition")
    vectors = {
        label: _vector_words(binding[label], 6, label)
        for label in (
            "origin_si_hex",
            "initial_ssb_si_hex",
            "initial_local_si_hex",
            "spacecraft_getter_si_hex",
            "central_getter_si_hex",
            "central_reference_si_hex",
        )
    }
    origin, ssb, local = (
        vectors[label]
        for label in ("origin_si_hex", "initial_ssb_si_hex", "initial_local_si_hex")
    )
    if (
        not any(origin[:3])
        or tuple(x.hex() for x in origin[3:]) != ((0.0).hex(),) * 3
        or tuple(x.hex() for x in local[:3]) != ((0.0).hex(),) * 3
        or tuple(x.hex() for x in origin[:3]) != tuple(x.hex() for x in ssb[:3])
        or tuple(x.hex() for x in local[3:]) != tuple(x.hex() for x in ssb[3:])
        or binding["spacecraft_getter_si_hex"] != binding["initial_ssb_si_hex"]
        or binding["central_getter_si_hex"] != binding["central_reference_si_hex"]
    ):
        raise ValueError(
            "binding does not establish stationary local and SSB getter states"
        )


def _admitted_frame(admission: Mapping[str, object]) -> dict[str, object]:
    record = _fields(
        dict(admission),
        "schema candidate_id inputs_sha256 command_sha256 profile arc "
        "evaluation_ordinal binding guidance_sha256 recorder_sha256 runtime",
        "trusted fixed-origin admission",
    )
    if record["schema"] not in (_ADMISSION_SCHEMA, _NATIVE_ADMISSION_SCHEMA) or record["runtime"] != runtime_id():
        raise ValueError("unexpected fixed-origin admission schema or runtime")
    if record["candidate_id"] != "d0004-t0001":
        raise ValueError("fixed-origin capture requires the selected E33 candidate")
    for field in (
        "inputs_sha256",
        "command_sha256",
        "guidance_sha256",
        "recorder_sha256",
    ):
        if not is_sha256(record[field]):
            raise ValueError(f"invalid admitted digest: {field}")
    profile = record["profile"]
    ordinal = _safe_nonnegative_int(record["evaluation_ordinal"], "evaluation ordinal")
    if not isinstance(profile, str) or _PROFILE_ORDINAL.get(profile) != ordinal:
        raise ValueError("unexpected evaluation ordinal or profile")
    arc = record["arc"]
    if not isinstance(arc, str) or arc not in _BURN_SCOPE:
        raise ValueError("capture must refer to a declared powered arc")
    central, integration_origin = _BURN_SCOPE[arc]
    _check_binding(record["binding"], integration_origin, startup=record["schema"] == _NATIVE_ADMISSION_SCHEMA)
    return {
        "state_origin": "SSB",
        "orientation": "J2000",
        "epoch": "TDB seconds from J2000",
        "position_unit": "m",
        "velocity_unit": "m/s",
        "central_body": central,
        "integration_origin": integration_origin,
        "state_addback_origin": integration_origin,
        "callback_state_addback": None,
    }


def audit_witness(
    raw: bytes,
    *,
    expected_sha256: str,
    expected_admission: Mapping[str, object],
) -> dict[str, object]:
    """Independently replay one E33 refusal using an external digest and scope."""
    capture_sha256 = _require_digest(raw, expected_sha256, "fixed-origin capture")
    capture = _fields(
        decode(raw),
        "schema kind admission_sha256 admission frame invocation spacecraft central "
        "relative_si_hex thresholds_hex replay exception",
        "fixed-origin capture",
    )
    startup = expected_admission.get("schema") == _NATIVE_ADMISSION_SCHEMA
    schema = _NATIVE_CAPTURE_SCHEMA if startup else _CAPTURE_SCHEMA
    if capture["schema"] != schema or capture["kind"] != "fixed-origin":
        raise ValueError("only a versioned fixed-origin TNW refusal is supported")
    if encode(capture) != raw:
        raise ValueError("fixed-origin capture must use canonical bytes")
    frame = _admitted_frame(expected_admission)
    admission_bytes = encode(dict(expected_admission))
    admission_sha256 = hashlib.sha256(admission_bytes).hexdigest()
    if (
        capture["admission_sha256"] != admission_sha256
        or encode(capture["admission"]) != admission_bytes
        or capture["frame"] != frame
    ):
        raise ValueError(
            "capture provenance does not match trusted fixed-origin admission"
        )
    if capture["thresholds_hex"] != {"separation": _LIMIT_HEX, "vector": _LIMIT_HEX}:
        raise ValueError("capture thresholds differ from the qualified reference")

    invocation = _fields(
        capture["invocation"],
        "admission_sha256 callback_ordinal epoch_tdb_s_hex native_epoch_key",
        "fixed-origin invocation",
    )
    if invocation["admission_sha256"] != admission_sha256:
        raise ValueError("invocation does not belong to trusted fixed-origin admission")
    callback_ordinal = _safe_nonnegative_int(invocation["callback_ordinal"], "callback ordinal")
    _float_word(invocation["epoch_tdb_s_hex"], "callback TDB epoch")
    if invocation["native_epoch_key"] is not None:
        raise ValueError("float callback did not supply a native time key")

    spacecraft = _readback(capture["spacecraft"], invocation, "spacecraft")
    central = _readback(capture["central"], invocation, "central")
    if startup:
        binding = cast(dict[str, object], expected_admission["binding"])
        startup_ordinal = _safe_nonnegative_int(binding["startup_ordinal"], "startup ordinal")
        if callback_ordinal < startup_ordinal:
            raise ValueError("witness precedes runtime ignition attestation")
        if callback_ordinal == startup_ordinal and (
            invocation["epoch_tdb_s_hex"] != binding["startup_epoch_tdb_s_hex"]
            or spacecraft is None or [word.hex() for word in spacecraft] != binding["spacecraft_getter_si_hex"]
            or central is None or [word.hex() for word in central] != binding["central_getter_si_hex"]
        ):
            raise ValueError("same-invocation witness differs from ignition attestation")
    relative = capture["relative_si_hex"]
    if relative is not None:
        _vector_words(relative, 6, "rounded relative SI state")
    observed = _trace(capture["replay"])
    exception = _fields(capture["exception"], "predicate type message", "exception")
    if exception["type"] != "ValueError" or not isinstance(exception["message"], str):
        raise ValueError("invalid builder exception")
    source = {
        "schema": _AUDIT_SCHEMA,
        "capture_sha256": capture_sha256,
        "admission_sha256": admission_sha256,
        "invocation": invocation,
        "profile": expected_admission["profile"],
        "arc": expected_admission["arc"],
        "evaluation_ordinal": expected_admission["evaluation_ordinal"],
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
    if len(observed) > len(expected) or observed != expected[: len(observed)]:
        return source | {"status": "replay-mismatch", "reason": "reached-trace"}
    if len(observed) != len(expected):
        return source | {
            "status": "insufficient-evidence",
            "reason": "missing-replay-stages",
        }
    return source | {
        "status": "reproduced",
        "first_refusal": exception,
        "findings": reference["findings"],
    }


def main(argv: list[str] | None = None) -> int:
    """Check one externally pinned sidecar in a fresh offline process."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--capture-sha256", required=True)
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.capture.name != "tnw-refusal.json":
            raise ValueError("only the published witness can be audited")
        admission_bytes = _read_bounded(args.admission)
        _require_digest(admission_bytes, args.admission_sha256, "trusted admission")
        admission = decode(admission_bytes)
        if not isinstance(admission, dict) or encode(admission) != admission_bytes:
            raise ValueError("trusted admission must use canonical bytes")
        receipt = audit_witness(
            _read_bounded(args.capture),
            expected_sha256=args.capture_sha256,
            expected_admission=admission,
        )
        with args.receipt.open("xb") as stream:
            stream.write(encode(receipt))
    except (OSError, ValueError, OverflowError) as error:
        print(f"E33 TNW refusal evidence rejected: {error}", file=sys.stderr)
        return 2
    return 0 if receipt["status"] == "reproduced" else 2


if __name__ == "__main__":
    raise SystemExit(main())
