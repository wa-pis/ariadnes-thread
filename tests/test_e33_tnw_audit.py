"""Artificial E33 witness refused and independently replayed without native code."""

from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import decode, encode, runtime_id
from space_nav.research_e33.tnw_audit import audit_witness

_SOURCE = Path(__file__).resolve().parents[1] / "src"
_COLD = """
import importlib.abc
import runpy
import sys

sys.path.insert(0, sys.argv.pop(1))

class Offline(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        banned = (
            'spiceypy', 'tudatpy', 'space_nav.trajectory',
            'space_nav.research_propagation',
            'space_nav.research_e31.tnw_diagnostic',
            'space_nav.research_e31.tnw_refusal_capture',
            'space_nav.research_e33.tnw_capture',
        )
        if any(fullname == mod or fullname.startswith(mod + '.') for mod in banned):
            raise AssertionError(f'cold witness audit imported {fullname}')

sys.meta_path.insert(0, Offline())
runpy.run_module('space_nav.research_e33.tnw_audit', run_name='__main__')
"""
_H = (1e-12).hex()
_Z = (0.0).hex()


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _hex(*values: float) -> list[str]:
    return [value.hex() for value in values]


def _event(stage: str, value: str | list[str]) -> dict[str, object]:
    return {"stage": stage, "value": value}


def _witness(ordinal: int = 0) -> tuple[dict[str, Any], dict[str, Any]]:
    # r=(2,0,0), v=(3,0,0). Their cross product is exactly zero in
    # both represented geometry and the normalized production arithmetic.
    origin = _hex(8192.0, 256.0, 2.0, 0.0, 0.0, 0.0)
    initial = _hex(8192.0, 256.0, 2.0, 4.0, 5.0, 6.0)
    central_initial = _hex(8190.0, 256.0, 2.0, 1.0, 5.0, 6.0)
    integration_origin = "AriadnaResearchOrigin2"
    admission = {
        "schema": "ariadna-e33-tnw-admission-v1",
        "candidate_id": "d0004-t0001",
        "inputs_sha256": "1" * 64,
        "command_sha256": "2" * 64,
        "profile": "precision-fixed-origin-rkdp87-t3-v1",
        "arc": "arrival-burn",
        "evaluation_ordinal": 1,
        "binding": {
            "qualification_sha256": "3" * 64,
            "origin_name": integration_origin,
            "origin_si_hex": origin,
            "epoch_tdb_s_hex": (100.0).hex(),
            "initial_ssb_si_hex": initial,
            "initial_local_si_hex": _hex(0.0, 0.0, 0.0, 4.0, 5.0, 6.0),
            "spacecraft_getter_si_hex": initial,
            "central_getter_si_hex": central_initial,
            "central_reference_si_hex": central_initial,
        },
        "guidance_sha256": "4" * 64,
        "recorder_sha256": "5" * 64,
        "runtime": runtime_id(),
    }
    admission_hash = _sha(encode(admission))
    invocation = {
        "admission_sha256": admission_hash,
        "callback_ordinal": ordinal,
        "epoch_tdb_s_hex": (100.5).hex(),
        "native_epoch_key": None,
    }
    payload = {
        "schema": "ariadna-e33-tnw-refusal-v1",
        "kind": "fixed-origin",
        "admission_sha256": admission_hash,
        "admission": deepcopy(admission),
        "frame": {
            "state_origin": "SSB",
            "orientation": "J2000",
            "epoch": "TDB seconds from J2000",
            "position_unit": "m",
            "velocity_unit": "m/s",
            "central_body": "Mars",
            "integration_origin": integration_origin,
            "state_addback_origin": integration_origin,
            "callback_state_addback": None,
        },
        "invocation": invocation.copy(),
        "spacecraft": {
            "role": "spacecraft",
            "invocation": invocation.copy(),
            "state_si_hex": _hex(3.0, 2.0, 3.0, 7.0, 5.0, 6.0),
        },
        "central": {
            "role": "central",
            "invocation": invocation.copy(),
            "state_si_hex": _hex(1.0, 2.0, 3.0, 4.0, 5.0, 6.0),
        },
        "relative_si_hex": _hex(2.0, 0.0, 0.0, 3.0, 0.0, 0.0),
        "thresholds_hex": {"separation": _H, "vector": _H},
        "replay": [
            _event("position_norm", (2.0).hex()),
            _event("velocity_norm", (3.0).hex()),
            _event("position_hat", _hex(1.0, 0.0, 0.0)),
            _event("T", _hex(1.0, 0.0, 0.0)),
            _event("scaled_cross", [_Z, _Z, _Z]),
            _event("separation", _Z),
            _event("verdict", "separation"),
        ],
        "exception": {
            "predicate": "separation",
            "type": "ValueError",
            "message": (
                "TNW basis is degenerate: normalized cross-product norm "
                "must be greater than 1e-12"
            ),
        },
    }
    return payload, admission


def _audit(capture: dict[str, Any], admission: dict[str, Any]) -> dict[str, object]:
    raw = encode(capture)
    return audit_witness(raw, expected_sha256=_sha(raw), expected_admission=admission)


def test_refusal_reproduces_and_repeated_labels_do_not_match_wrong_callback() -> None:
    first, admission = _witness()
    other, _ = _witness(1)
    result = _audit(first, admission)
    assert result["status"] == "reproduced"
    assert result["first_refusal"] == first["exception"]
    assert result["findings"] == ["represented-geometry-inadmissible"]
    assert (
        other["invocation"]["epoch_tdb_s_hex"] == first["invocation"]["epoch_tdb_s_hex"]
    )
    assert _audit(other, admission)["status"] == "reproduced"
    first["central"] = other["central"]
    with pytest.raises(ValueError, match="does not belong"):
        _audit(first, admission)


@pytest.mark.parametrize(
    ("field", "mutation", "reason"),
    [
        ("relative_si_hex", _hex(2.0, -0.0, 0.0, 3.0, 0.0, 0.0), "rounded-subtraction"),
        (
            "exception",
            {"predicate": "separation", "type": "ValueError", "message": "different"},
            "first-refusal",
        ),
        ("replay", [_event("position_norm", (3.0).hex())], "reached-trace"),
        ("replay", [_event("position_norm", (2.0).hex())], "missing-replay-stages"),
        ("spacecraft", None, "missing-state-or-difference"),
    ],
)
def test_nonreproducing_witness_never_passes(
    field: str, mutation: object, reason: str
) -> None:
    payload, admission = _witness()
    payload[field] = mutation
    result = _audit(payload, admission)
    assert result["status"] in {"insufficient-evidence", "replay-mismatch"}
    assert result["reason"] == reason


@pytest.mark.parametrize(
    "role", ["command", "origin", "native-time", "tolerance", "digest"]
)
def test_witness_rejects_rehashed_or_misbound_metadata(role: str) -> None:
    payload, admission = _witness()
    if role == "command":
        payload["admission"]["command_sha256"] = "6" * 64
    elif role == "origin":
        admission["binding"]["spacecraft_getter_si_hex"] = admission["binding"][
            "initial_local_si_hex"
        ]
        payload["admission"] = deepcopy(admission)
        payload["admission_sha256"] = _sha(encode(admission))
        for obj in (payload, payload["spacecraft"], payload["central"]):
            obj["invocation"]["admission_sha256"] = payload["admission_sha256"]
    elif role == "native-time":
        payload["invocation"]["native_epoch_key"] = "rounded-float-converted-to-time"
    elif role == "tolerance":
        payload["thresholds_hex"]["vector"] = (2e-12).hex()
    raw = encode(payload)
    expected_sha256 = "0" * 64 if role == "digest" else _sha(raw)
    with pytest.raises(ValueError):
        audit_witness(
            raw, expected_sha256=expected_sha256, expected_admission=admission
        )


def test_cold_audit_cannot_import_native_or_capture_and_writes_once(
    tmp_path: Path,
) -> None:
    payload, admission = _witness()
    capture_path = tmp_path / "tnw-refusal.json"
    admission_path = tmp_path / "admission.json"
    receipt = tmp_path / "audit.json"
    capture_path.write_bytes(encode(payload))
    admission_path.write_bytes(encode(admission))
    args = [
        sys.executable,
        "-I",
        "-c",
        _COLD,
        str(_SOURCE),
        "--capture",
        str(capture_path),
        "--capture-sha256",
        _sha(capture_path.read_bytes()),
        "--admission",
        str(admission_path),
        "--admission-sha256",
        _sha(admission_path.read_bytes()),
        "--receipt",
        str(receipt),
    ]
    first = subprocess.run(args, capture_output=True, check=False, text=True)
    assert first.returncode == 0, first.stderr
    before = receipt.read_bytes()
    assert decode(before) == _audit(payload, admission)
    second = subprocess.run(args, capture_output=True, check=False, text=True)
    assert second.returncode == 2, second.stderr
    assert receipt.read_bytes() == before
