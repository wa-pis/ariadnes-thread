"""Offline qualification for the E31.5 saved TNW diagnostic."""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e31 import tnw, tnw_archive, tnw_audit_math, tnw_diagnostic
from space_nav.trajectory import _build_tnw_basis

_ROOT = Path(__file__).resolve().parents[1]
_ZERO = (0.0,) * 6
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
_BLOCK_NATIVE = """
import importlib.abc
import runpy
import sys

allowed_producer = sys.argv.pop(1) == 'diagnose'

class NoNative(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        banned = (
            'tudatpy', 'spiceypy', 'space_nav.trajectory',
            'space_nav.research_e31.native', 'space_nav.research_e31.campaign',
        )
        if not allowed_producer:
            banned += ('space_nav.research_e31.tnw_diagnostic',)
        if any(fullname == item or fullname.startswith(item + '.') for item in banned):
            raise AssertionError(f'cold TNW process imported {fullname}')

sys.meta_path.insert(0, NoNative())
runpy.run_module('space_nav.research_e31.tnw', run_name='__main__')
"""


def _math(
    craft: tuple[float, ...],
    body: tuple[float, ...] = _ZERO,
) -> dict[str, Any]:
    actual = tnw_diagnostic.compute(craft, body)
    assert actual == tnw_audit_math.compute(craft, body)
    return dict(actual)


def _capture(craft: tuple[float, ...] = _SIGNED) -> dict[str, Any]:
    identity = {
        "candidate_id": "artificial",
        "command_id": "artificial-1",
        "role": "probe-t2",
        "profile": "T2",
        "burn": "arrival",
        "callback_ordinal": 13,
        "epoch_tdb_s_hex": (100.0).hex(),
        "native_epoch_key": "test-key",
    }
    reference = _math(craft)
    return {
        "schema": "ariadna-tnw-callback-v1",
        "kind": "artificial",
        "guidance_sha256": "18fa8f16c9783979395596442740bb25c8713826da2516da83dddb8f0c8b4093",
        "identity": identity,
        "frame": {
            "state_origin": "SSB",
            "orientation": "J2000",
            "epoch": "TDB seconds from J2000",
            "position_unit": "m",
            "velocity_unit": "m/s",
            "central_body": "Mars",
            "integration_origin": "Mars",
            "state_addback_origin": "Mars",
        },
        "spacecraft": {
            "role": "spacecraft",
            "state_origin": "SSB",
            "identity": dict(identity),
            "state_si_hex": [word.hex() for word in craft],
        },
        "central": {
            "role": "central",
            "state_origin": "SSB",
            "identity": dict(identity),
            "state_si_hex": [word.hex() for word in _ZERO],
        },
        "relative_si_hex": reference["relative_si_hex"],
        "replay": reference["replay"],
    }


def _bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True).encode()


def _cold(action: str, *args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-c", _BLOCK_NATIVE, action, action, *map(str, args)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


@pytest.mark.parametrize(
    ("delta", "verdict"),
    [
        (Fraction(-1, 2**400), "at-or-below"),
        (Fraction(0), "at-or-below"),
        (Fraction(1, 2**400), "above"),
    ],
)
def test_exact_separation_policy_has_strict_tie(delta: Fraction, verdict: str) -> None:
    assert tnw_diagnostic.separation_verdict(delta) == verdict
    assert tnw_audit_math.separation_verdict(delta) == verdict


@pytest.mark.parametrize("speed", [2.0, -2.0, 0.0])
def test_parallel_antiparallel_and_zero(speed: float) -> None:
    state = (1.0, 0.0, 0.0, speed, 0.0, 0.0)
    result = _math(state)
    geometry = result["rounded_geometry"]
    if speed == 0.0:
        assert geometry == {
            "verdict": "invalid-zero-norm",
            "dot_sign": 0,
            "d": None,
            "sine_squared": None,
        }
        assert result["replay"][-1]["value"] == "invalid-velocity-norm"
        assert not result["findings"]
    else:
        assert geometry["dot_sign"] == math.copysign(1, speed)
        assert Fraction(geometry["d"]) < 0
        assert geometry["sine_squared"] == "0"
        assert result["findings"] == ["represented-geometry-inadmissible"]
        assert result["replay"][-1]["value"] == "separation"


def test_signed_reference_and_production_handedness() -> None:
    result = _math(_SIGNED)
    axes = _build_tnw_basis(_SIGNED[:3], _SIGNED[3:])
    assert axes.t_hat == (0.0, 1.0, 0.0)
    assert axes.n_hat == (1.0, 0.0, 0.0)
    assert axes.w_hat == (0.0, 0.0, -1.0)
    assert result["relative_si_hex"][1] == (-0.0).hex()
    reference = result["axis_reference"]
    assert reference["ideal_rays"] == {
        "T": ["0", "3", "0"],
        "N": ["18", "0", "0"],
        "W": ["0", "0", "-6"],
    }
    assert reference["axis_dots"] == {"TN": "0", "TW": "0", "NW": "0"}
    assert reference["axis_norms_squared"] == {"T": "1", "N": "1", "W": "1"}
    assert reference["ideal_axis_dot_signs"] == {"T": 1, "N": 1, "W": 1}
    assert reference["handedness_residual_squared"] == "0"
    assert result["replay"][-1]["value"] == "pass"


def test_subtraction_can_move_exact_geometry_through_the_gate() -> None:
    craft = (1.0, 0.0, 0.0, 1.0, 1e-12, 0.0)
    body = (0.0, 0.0, 0.0, 2.0**-55, 0.0, 0.0)
    result = _math(craft, body)
    assert Fraction(result["getter_geometry"]["d"]) > 0
    assert Fraction(result["rounded_geometry"]["d"]) < 0
    assert result["relative_si_hex"][3] == (1.0).hex()
    assert result["findings"] == ["subtraction-sensitive"]
    assert result["replay"][-2:] == [
        {"stage": "separation", "value": (1e-12).hex()},
        {"stage": "verdict", "value": "separation"},
    ]


@pytest.mark.parametrize(
    ("craft", "geometry", "verdict"),
    [
        ((1.0, 0.75, 2.0, 1.0000000000026041, 0.75, 2.0), "at-or-below", "pass"),
        (
            (1.0, 0.0, 0.0, 0.9999999999999999, 6e-13, 7.999999999999999e-13),
            "above",
            "separation",
        ),
    ],
)
def test_binary64_separator_disagrees_with_exact_geometry(
    craft: tuple[float, ...],
    geometry: str,
    verdict: str,
) -> None:
    result = _math(craft)
    assert result["rounded_geometry"]["verdict"] == geometry
    assert result["replay"][-1]["value"] == verdict
    assert "separator-rounding-mismatch" in result["findings"]
    assert ("represented-geometry-inadmissible" in result["findings"]) == (
        geometry == "at-or-below"
    )


@pytest.mark.parametrize(
    ("craft", "cause"),
    [
        (_CONSTRUCTION, "axis-construction-defect"),
        (_EVALUATION, "guard-evaluation-rounding"),
    ],
)
def test_reproduced_guard_distinguishes_axes_and_evaluation(
    craft: tuple[float, ...],
    cause: str,
) -> None:
    with pytest.raises(ValueError, match="mutually orthogonal"):
        _build_tnw_basis(craft[:3], craft[3:])
    result = _math(craft)
    assert result["findings"] == [cause]
    assert result["rounded_geometry"]["verdict"] == "above"
    assert result["replay"][-1] == {"stage": "verdict", "value": "dot_TW"}
    assert result["replay"][-2]["stage"] == "dot_TW"
    assert abs(float.fromhex(result["replay"][-2]["value"])) > 1e-12
    exact_dot = abs(Fraction(result["axis_reference"]["axis_dots"]["TW"]))
    assert (exact_dot > Fraction(1e-12)) == (cause == "axis-construction-defect")
    assert {row["stage"] for row in result["replay"]}.isdisjoint(
        {"dot_NW", "handedness"}
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("callback_ordinal", 14),
        ("epoch_tdb_s_hex", (101.0).hex()),
        ("native_epoch_key", None),
        ("command_id", "different"),
        ("profile", "T3"),
        ("burn", "departure"),
        ("role", "seed-t2"),
        ("callback_ordinal", True),
    ],
)
def test_refuse_mixed_getter_identity(field: str, value: Any) -> None:
    capture = _capture()
    capture["central"]["identity"][field] = value
    with pytest.raises(tnw.EvidenceError, match="provenance mismatch"):
        tnw._callback(_bytes(capture), tnw_diagnostic.compute)


def test_refuse_ambiguous_addback_or_nonfinite_words() -> None:
    capture = _capture()
    capture["frame"]["state_addback_origin"] = None
    with pytest.raises(tnw.EvidenceError, match="inconsistent getter frame"):
        tnw._callback(_bytes(capture), tnw_diagnostic.compute)
    capture = _capture()
    capture["frame"].update(
        integration_origin="AriadnaResearchOrigin2",
        state_addback_origin="AriadnaResearchOrigin2",
    )
    assert (
        tnw._callback(_bytes(capture), tnw_diagnostic.compute)["status"] == "reproduced"
    )
    capture["spacecraft"]["state_si_hex"][0] = "inf"
    with pytest.raises(tnw.EvidenceError, match="noncanonical binary64"):
        tnw._callback(_bytes(capture), tnw_diagnostic.compute)


@pytest.mark.parametrize(
    ("tier", "role", "burn", "origin", "accepted"),
    [
        ("t2", "probe-t2", "arrival", "AriadnaResearchOrigin2", True),
        ("t3", "seed-t3", "departure", "AriadnaResearchOrigin0", True),
        ("t2", "probe-t2", "arrival", "Mars", False),
        ("t3", "seed-t3", "arrival", "SSB", False),
        ("t2", "seed-t3", "arrival", "AriadnaResearchOrigin2", False),
        ("t1", "probe-t2", "arrival", "AriadnaResearchOrigin2", False),
    ],
)
def test_bind_saved_roles_and_profiles_to_the_declared_burn_origin(
    tier: str,
    role: str,
    burn: str,
    origin: str,
    accepted: bool,
) -> None:
    # Invented partitions exercise admission for the saved kind without live capture.
    snapshot = _capture(_CONSTRUCTION)
    snapshot["kind"] = "saved-callback"
    fields = {
        "role": role,
        "profile": f"precision-fixed-origin-rkdp87-{tier}-v1",
        "burn": burn,
    }
    snapshot["identity"].update(fields)
    for getter in ("spacecraft", "central"):
        snapshot[getter]["identity"].update(fields)
    snapshot["frame"].update(
        central_body="Mars" if burn == "arrival" else "Moon",
        integration_origin=origin,
        state_addback_origin=None if origin == "SSB" else origin,
    )
    if accepted:
        report = tnw._callback(_bytes(snapshot), tnw_diagnostic.compute)
        assert report["status"] == "reproduced"
        assert report["reference"]["findings"] == ["axis-construction-defect"]
    else:
        with pytest.raises(
            tnw.EvidenceError,
            match="saved callback role, profile or fixed integration origin",
        ):
            tnw._callback(_bytes(snapshot), tnw_diagnostic.compute)


@pytest.mark.parametrize(
    ("change", "status"),
    [
        ("missing-getter", "insufficient-evidence"),
        ("truncated", "insufficient-evidence"),
        ("signed-zero", "replay-mismatch"),
        ("wrong-dot", "replay-mismatch"),
        ("unreached-guard", "replay-mismatch"),
    ],
)
def test_no_attribution_for_missing_or_contradictory_evidence(
    change: str, status: str
) -> None:
    capture = _capture(_CONSTRUCTION)
    if change == "missing-getter":
        capture["central"] = None
    elif change == "truncated":
        capture["replay"].pop()
    elif change == "signed-zero":
        signed = _capture()
        signed["relative_si_hex"][1] = (0.0).hex()
        capture = signed
    elif change == "wrong-dot":
        capture["replay"][-2]["value"] = (0.0).hex()
    else:
        capture["replay"].insert(-1, {"stage": "handedness", "value": (0.0).hex()})
    result = tnw._callback(_bytes(capture), tnw_diagnostic.compute)
    assert result["status"] == status
    assert "reference" not in result


@pytest.mark.parametrize("craft", [_SIGNED, _CONSTRUCTION, _EVALUATION])
def test_fresh_commands_verify_capture_and_refuse_changed_report(
    tmp_path: Path,
    craft: tuple[float, ...],
) -> None:
    capture = tmp_path / "capture.json"
    capture.write_bytes(_bytes(_capture(craft)))
    digest = hashlib.sha256(capture.read_bytes()).hexdigest()
    report, receipt = tmp_path / "report.json", tmp_path / "audit.json"
    args = ("--capture", capture, "--capture-sha256", digest, "--report", report)
    result = _cold("diagnose", *args)
    assert result.returncode == 0, result.stderr
    result = _cold("audit", *args, "--receipt", receipt)
    assert result.returncode == 0, result.stderr
    assert (
        json.loads(receipt.read_bytes())["report_sha256"]
        == hashlib.sha256(report.read_bytes()).hexdigest()
    )
    data = json.loads(report.read_bytes())
    assert data["status"] == "reproduced"
    data["reference"]["findings"] = ["fabricated"]
    report.write_bytes(_bytes(data))
    wrong = tmp_path / "wrong.json"
    result = _cold("audit", *args, "--receipt", wrong)
    assert result.returncode == 2 and "independent recomputation" in result.stderr
    assert not wrong.exists()


def test_refuse_wrong_capture_hash_and_existing_output(tmp_path: Path) -> None:
    source, report = tmp_path / "capture.json", tmp_path / "report.json"
    source.write_bytes(_bytes(_capture()))
    params = ("--capture", source, "--capture-sha256")
    refused = _cold("diagnose", *params, "0" * 64, "--report", report)
    assert refused.returncode == 2 and "digest mismatch" in refused.stderr
    assert not report.exists()
    report.write_text("original")
    refused = _cold(
        "diagnose",
        *params,
        hashlib.sha256(source.read_bytes()).hexdigest(),
        "--report",
        report,
    )
    assert refused.returncode == 2
    assert report.read_text() == "original"


def test_archived_cutoff_controls_and_missing_probe_in_fresh_processes(
    tmp_path: Path,
) -> None:
    report = tmp_path / "report.json"
    receipt = tmp_path / "control-audit.json"
    args = ("--repository", _ROOT, "--report", report)
    result = _cold("diagnose", *args)
    assert result.returncode == 0, result.stderr
    result = _cold("audit", *args, "--receipt", receipt)
    assert result.returncode == 0, result.stderr
    data = json.loads(report.read_bytes())
    assert (
        json.loads(receipt.read_bytes())["report_sha256"]
        == hashlib.sha256(report.read_bytes()).hexdigest()
    )
    controls = data["controls"]
    assert [row["role"] for row in controls] == ["seed-t2-cutoff", "seed-t3-cutoff"]
    for row, sine in zip(
        controls, (0.9045192232027688, 0.9045188950765805), strict=True
    ):
        assert row["epoch_tdb_s_hex"] == "0x1.ded341cb4c44bp+29"
        assert row["getter_geometry"] == row["rounded_geometry"]
        geometry = row["getter_geometry"]
        assert geometry["verdict"] == "above"
        assert math.sqrt(Fraction(geometry["sine_squared"])) == pytest.approx(
            sine, abs=1e-15, rel=0
        )
        assert "replay" not in row and "findings" not in row
    failure = data["historical_failure"]
    assert failure["status"] == "insufficient-evidence"
    assert {"findings", "replay", "reference", "getter_geometry"}.isdisjoint(failure)


def test_archive_refuses_altered_capsule(tmp_path: Path) -> None:
    original = _ROOT / "docs" / "adr" / "experiments"
    shadow = tmp_path / "docs" / "adr" / "experiments"
    shadow.mkdir(parents=True)
    for name in ("0422-e31-450-kg-outcome.json", "0422-e31-450-kg-evidence.zip"):
        raw = (original / name).read_bytes()
        (shadow / name).write_bytes(raw[::-1] if name.endswith(".zip") else raw)
    with pytest.raises(ValueError, match="digest|SHA|hash|pinned bytes changed"):
        tnw_archive.read_controls(tmp_path)
