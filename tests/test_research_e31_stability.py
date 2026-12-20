"""Offline verification of the ADR0424 artificial TNW stability screen."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from space_nav.trajectory import _TnwBasis, _build_tnw_basis

_BLOCK_NATIVE = """
import importlib.abc
import runpy
import sys

producer_allowed = sys.argv[1] == 'compare'
forbidden = (
    'tudatpy', 'spiceypy', 'space_nav.trajectory',
    'space_nav.research_e31.native', 'space_nav.research_e31.campaign',
)
if not producer_allowed:
    forbidden += (
        'space_nav.research_e31.tnw_diagnostic',
        'space_nav.research_e31.tnw_stability_compare',
    )

class ColdGuard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if any(fullname == item or fullname.startswith(item + '.') for item in forbidden):
            raise AssertionError(f'cold TNW process imported {fullname}')

sys.meta_path.insert(0, ColdGuard())
runpy.run_module('space_nav.research_e31.tnw_stability', run_name='__main__')
"""


def _cold(action: str, *args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-c", _BLOCK_NATIVE, action, *map(str, args)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


@pytest.fixture(scope="module")
def report_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    report = tmp_path_factory.mktemp("tnw-stability") / "report.json"
    run = _cold("compare", "--report", report)
    assert run.returncode == 0, run.stderr
    assert report.is_file()
    return report


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _rows(path: Path) -> dict[str, Any]:
    return {row["id"]: row for row in _read(path)["rows"]}


def _replay(row: dict[str, Any]) -> dict[str, Any]:
    return {entry["stage"]: entry["value"] for entry in row["replay"]}


def _vector(words: list[str]) -> tuple[float, float, float]:
    x, y, z = map(float.fromhex, words)
    return x, y, z


def test_cold_audit_binds_all_cases_and_the_exact_report(
    report_file: Path,
    tmp_path: Path,
) -> None:
    report = _read(report_file)
    assert report["manifest_sha256"] == (
        "997bbd88f5ecfa5c97a87a85c30d5528a684e52a35bf787e7ad76af1db06fd36"
    )
    manifest = report["manifest"]
    assert {
        key: manifest[key]
        for key in ("origin", "orientation", "position_unit", "velocity_unit")
    } == {
        "origin": "SSB",
        "orientation": "J2000",
        "position_unit": "m",
        "velocity_unit": "m/s",
    }
    assert manifest["thresholds_hex"] == dict.fromkeys(
        ("separation", "vector", "direction_cosine_atol"),
        (1e-12).hex(),
    )
    assert tuple(row["id"] for row in report["rows"]) == (
        "construction",
        "guard-rounding",
        "signed",
        "signed-permuted",
        "signed-scaled",
        "zero-velocity",
        "parallel",
        "antiparallel",
        "subtraction-flip",
        "separator-false-pass",
        "separator-false-refusal",
    )
    assert [case["id"] for case in manifest["cases"]] == list(_rows(report_file))
    assert manifest["cases"][2]["spacecraft_si_hex"][1] == (-0.0).hex()
    assert manifest["cases"][2]["spacecraft_si_hex"][5] == (-0.0).hex()
    assert all(row["baseline_matches"] for row in report["rows"])
    assert report["ties"] == {
        "exact_separation_verdict": "at-or-below",
        "positive_dot_rejects": False,
        "negative_dot_rejects": False,
    }
    assert report["outcome"] in {"supported", "negative"}

    receipt = tmp_path / "receipt.json"
    run = _cold("audit", "--report", report_file, "--receipt", receipt)
    assert run.returncode == 0, run.stderr
    audit = _read(receipt)
    assert audit["status"] == "verified"
    assert (
        audit["report_sha256"] == hashlib.sha256(report_file.read_bytes()).hexdigest()
    )
    assert audit["manifest_sha256"] == report["manifest_sha256"]
    assert audit["outcome"] == report["outcome"]


def test_construction_and_guard_rounding_are_different_witnesses(
    report_file: Path,
) -> None:
    rows = _rows(report_file)
    construction = rows["construction"]
    baseline = construction["baseline"]
    events = _replay(baseline)
    tol = Fraction(1e-12)
    assert events["verdict"] == "dot_TW"
    assert abs(Fraction(baseline["axis_reference"]["axis_dots"]["TW"])) > tol
    shadow = construction["shadow"]
    assert shadow["axes_hex"]["T"] == events["T"]
    assert max(map(abs, _vector(shadow["scaled_cross_hex"]))) == 1
    assert construction["guard_observation"] is None

    guard = rows["guard-rounding"]
    observed = guard["guard_observation"]
    original = _replay(guard["baseline"])
    assert guard["shadow"] is None
    assert original["verdict"] == "dot_TW"
    assert "dot_NW" not in original
    assert observed["rounded_dot_hex"] == original["dot_TW"]
    assert (
        observed["exact_dot"] == guard["baseline"]["axis_reference"]["axis_dots"]["TW"]
    )
    assert abs(float.fromhex(observed["rounded_dot_hex"])) > float(tol)
    assert abs(Fraction(observed["exact_dot"])) <= tol
    assert observed["rounded_rejects"] is True
    assert observed["exact_rejects"] is False

    for row in (construction, guard):
        r = row["baseline"]["relative_si_hex"]
        with pytest.raises(ValueError, match="mutually orthogonal"):
            _build_tnw_basis(_vector(r[:3]), _vector(r[3:]))

    axes = tuple(_vector(shadow["axes_hex"][name]) for name in ("T", "N", "W"))
    if _replay(shadow)["verdict"] == "pass":
        _TnwBasis(*axes)
    else:
        with pytest.raises(ValueError, match="TNW basis"):
            _TnwBasis(*axes)


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("signed", ((0, 1, 0), (1, 0, 0), (0, 0, -1))),
        ("signed-permuted", ((1, 0, 0), (0, 0, 1), (0, -1, 0))),
        ("signed-scaled", ((0, 1, 0), (1, 0, 0), (0, 0, -1))),
    ],
)
def test_signed_shadow_agrees_with_production(
    report_file: Path,
    case: str,
    expected: tuple[tuple[int, int, int], ...],
) -> None:
    row = _rows(report_file)[case]
    shadow = row["shadow"]
    axes = tuple(_vector(shadow["axes_hex"][name]) for name in ("T", "N", "W"))
    assert axes == expected
    assert shadow["passed"] is True
    assert _replay(shadow)["verdict"] == "pass"
    assert shadow["exact_checks"] == dict.fromkeys(
        ("signed_reference", "unit", "orthogonal", "right_handed"),
        True,
    )
    relative = row["baseline"]["relative_si_hex"]
    assert _TnwBasis(*axes) == _build_tnw_basis(
        _vector(relative[:3]), _vector(relative[3:])
    )


@pytest.mark.parametrize(
    ("case", "getter", "rounded", "legacy", "dot_sign"),
    [
        (
            "zero-velocity",
            "invalid-zero-norm",
            "invalid-zero-norm",
            "invalid-velocity-norm",
            0,
        ),
        ("parallel", "at-or-below", "at-or-below", "separation", 1),
        ("antiparallel", "at-or-below", "at-or-below", "separation", -1),
        ("subtraction-flip", "above", "at-or-below", "separation", 1),
        ("separator-false-pass", "at-or-below", "at-or-below", "pass", 1),
        ("separator-false-refusal", "above", "above", "separation", 1),
    ],
)
def test_excluded_cases_never_construct_a_shadow(
    report_file: Path,
    case: str,
    getter: str,
    rounded: str,
    legacy: str,
    dot_sign: int,
) -> None:
    row = _rows(report_file)[case]
    assert row["shadow"] is None
    assert row["guard_observation"] is None
    baseline = row["baseline"]
    assert baseline["getter_geometry"]["verdict"] == getter
    assert baseline["rounded_geometry"]["verdict"] == rounded
    assert baseline["rounded_geometry"]["dot_sign"] == dot_sign
    events = _replay(baseline)
    assert events["verdict"] == legacy
    if case == "subtraction-flip":
        assert events["separation"] == (1e-12).hex()


@pytest.mark.parametrize(
    "tamper", ["omitted row", "changed input", "reversed axis", "later guard"]
)
def test_audit_refuses_tampered_scientific_evidence(
    report_file: Path,
    tmp_path: Path,
    tamper: str,
) -> None:
    report = _read(report_file)
    match tamper:
        case "omitted row":
            report["rows"].pop()
        case "changed input":
            report["manifest"]["cases"][0]["spacecraft_si_hex"][0] = (1.0).hex()
        case "reversed axis":
            report["rows"][2]["shadow"]["axes_hex"]["W"][2] = (1.0).hex()
        case "later guard":
            report["rows"][1]["baseline"]["replay"].insert(
                -1,
                {"stage": "dot_NW", "value": (0.0).hex()},
            )
    tampered = tmp_path / "tampered.json"
    tampered.write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    receipt = tmp_path / "receipt.json"
    run = _cold("audit", "--report", tampered, "--receipt", receipt)
    assert run.returncode == 2, run.stderr
    assert "differs from independent recomputation" in run.stderr
    assert not receipt.exists()
