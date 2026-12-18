"""Cold proof using fabricated full-volume ADR0417-shaped receipts."""

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

import pytest


_TARGET = range(2611, 2698)
_ELAPSED = range(1, 4595)
_SPAN = Fraction(9189, 2)
_MICRON = Fraction(1, 1_000_000)
_POSITION_LEVEL = Fraction(1, 10_000)


def _json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def _sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _words(values: tuple[float, ...]) -> list[str]:
    return [value.hex() for value in values]


def _bounds(lo: Fraction, hi: Fraction) -> list[str]:
    return [str(lo), str(hi)]


def _profile(second: int, x_um: int, transverse_um: int, residual_um: int) -> dict[str, Any]:
    """Create canonical support/box/empirical receipts without running interpolation."""
    x = x_um * _MICRON
    radius = transverse_um * _MICRON
    residual = residual_um * _MICRON
    offsets = tuple(Fraction(j, 4) for j in (-3, -1, 1, 3))
    return {
        "support_indices": list(range(2 * second - 1, 2 * second + 3)),
        "time_boxes_s": [_bounds(second + d, second + d) for d in offsets],
        "position_m": [str(x), "0", "0"],
        "position_boxes_m": [_bounds(x, x), _bounds(-radius, radius), ["0", "0"]],
        "wider_difference_bounds_m": [str(residual), "0"],
        "hidden_residual_bounds_m": ["0", str(residual / 2)],
    }


def _row(second: int, x_um: int, transverse_um: int, t2_residual_um: int,
         t3_residual_um: int) -> dict[str, Any]:
    """Construct an old norm screen whose nominal vector has only an x component."""
    nominal = x_um * _MICRON
    timing = transverse_um * _MICRON
    combined = (t2_residual_um + t3_residual_um) * _MICRON
    lo = max(Fraction(), nominal - timing - combined)
    hi = nominal + timing + combined
    status = "below" if hi < _POSITION_LEVEL else "above" if lo > _POSITION_LEVEL else "unresolved"
    return {
        "elapsed_s": second,
        "status": status,
        "reason": "overlaps-level" if status == "unresolved" else None,
        "profiles": [
            _profile(second, 0, 0, t2_residual_um),
            _profile(second, x_um, transverse_um, t3_residual_um),
        ],
        "delta_position_m": [str(nominal), "0", "0"],
        "timing_bound_m": str(timing),
        "empirical_bound_m": str(combined),
        "norm_interval_m": _bounds(lo, hi),
    }


def _samples(case: str) -> list[dict[str, Any]]:
    """One old 88 s gap; the tighter screen can independently move either anchor."""
    refined_below = {2694} if case in {"four-seconds", "no-substitution"} else set()
    refined_above: set[int] = set()
    if case == "five-seconds":
        refined_below = {2693}
    if case == "no-substitution":
        refined_above.update(range(2630, 2633))
    if case == "earlier-run":
        refined_below = {2620}
        refined_above.update(range(2623, 2626))
    result = []
    for second in _ELAPSED:
        if second in _TARGET:
            # E=2 µm from two separately retained profile maxima; B=6 µm.
            # x=96 falls strictly below after tightening; x=104 rises above.
            # x=102 touches the threshold exactly (100 µm lower bound).
            x_um = 102 if second == 2611 else 100
            if second in refined_below:
                x_um = 96
            elif second in refined_above:
                x_um = 104
            row = _row(second, x_um, 6, 1, 1)
            assert (row["status"], row["reason"]) == ("unresolved", "overlaps-level")
        elif second in {1, _ELAPSED.stop - 1}:
            row = {
                "elapsed_s": second,
                "status": "unresolved",
                "reason": "missing-stencil",
                "profiles": None,
                "delta_position_m": None,
                "timing_bound_m": None,
                "empirical_bound_m": None,
                "norm_interval_m": None,
            }
        else:
            row = _row(second, 120 if second == 2 or second >= 2698 else 80, 0, 0, 0)
        result.append(row)
    return result


_GRID = "ariadna-powered-departure-grid-"
_MODULE = "space_nav.research_departure_refinement"
_COUNTERS = {
    "audit_attempts": 1,
    "audit_exit_code": 0,
    "audit_passed": True,
    "checkout_unchanged": True,
    "comparison_attempts": 1,
    "comparison_exit_code": 0,
    "retained_inputs_unchanged": True,
}
_NO_SCIENCE = {
    "scientific_calls": 0,
    "spice_queries": 0,
    "integrations": 0,
    "native_interior_equality_claimed": False,
    "physical_acceptance": False,
}
_SOURCE_NAMES = (
    "0415-powered-departure-outcome.json",
    "0415-powered-departure-evidence.zip",
    "0416-powered-departure-grid-full-qualification.json",
    "0416-powered-departure-grid-full-qualification-evidence.zip",
)


@dataclass(frozen=True, slots=True)
class _Fixture:
    outcome: Path
    capsule: Path
    pins: tuple[str, str]


def _fixture(root: Path, case: str, *, tamper: str | None = None) -> _Fixture:
    samples = _samples(case)
    if tamper == "wrong-e":
        samples[2611 - 1]["empirical_bound_m"] = "0"
    if tamper == "wrong-target":
        samples[2611 - 1]["reason"] = "timing-budget"
    if tamper == "noncanonical":
        samples[2611 - 1]["profiles"][0]["position_boxes_m"][0][0] = "0/2"

    inputs = {f"docs/adr/experiments/{name}": _sha(f"synthetic {name}".encode())
              for name in _SOURCE_NAMES}
    endpoint_epochs = _words((0., float(_SPAN)))
    metadata = {
        "parent_sha256": list(inputs.values())[:2],
        "data_profile": "synthetic-qualification",
        "archive_members": 6,
        "states": [9191, 9192],
        "native_endpoint_words": endpoint_epochs,
        "origin_position_m_hex": _words((0., 0., 0.)),
        "state_frame": "AriadnaResearchOrigin0/J2000",
        "query_time": "elapsed TDB seconds since ignition",
        "position": "m",
        **_NO_SCIENCE,
    }
    clock = {"mode": "artificial-clock"}
    unresolved_early = [1, *_TARGET]
    localization = {
        "status": "unresolved",
        "reason": "no-recent-interior-below",
        "bracket_elapsed_s": ["0", str(_SPAN)],
        "first_above_run_elapsed_s": [2698, 2699, 2700],
        "earlier_unresolved_elapsed_s": unresolved_early,
        "first_grid_crossing_claim": False,
    }
    start = _words((0., 0., 0., 0., 0., 0., 2.))
    t2_end = _words((2., 0., 0., 0., 0., 0., 1.))
    t3_end = _words((2.00012, 0., 0., 0., 0., 0., 1.))
    witness = {
        "endpoints": [
            {"elapsed_s": "0", "state_words": [start, start]},
            {"elapsed_s": str(_SPAN), "state_words": [t2_end, t3_end]},
        ],
        "localization": localization,
        "samples": samples,
    }
    report = {
        "passed": True,
        "time_axes_admitted": True,
        "checked_samples": len(_ELAPSED),
        "localization_status": "unresolved",
        "scientific_calls": 0,
    }
    members = {
        "admission.json": _json({
            **metadata, "schema": _GRID + "admission-v1", "admitted": True, "evaluated_grid": False,
        }),
        "comparison.json": _json({**metadata, "schema": _GRID + "comparison-v1", "clock": clock, "witness": witness}),
        "qualification.json": _json({"clock": clock, "diagnostic_grid_evaluations": 0, "qualified": True}),
        "completion.json": _json(_COUNTERS),
    }
    comparison_pin = _sha(members["comparison.json"])
    members["audit.json"] = _json({
        **metadata, "schema": _GRID + "audit-v1", "comparison_sha256": comparison_pin, "audit": report,
    })
    base = _sha(b"synthetic previous measurement")[:40]
    qualified_revision = _sha(b"synthetic previous qualification")[:40]
    members["preflight.json"] = _json({
        "admission_sha256": _sha(members["admission.json"]),
        "branch": "dev",
        "guard_sha256": _sha(b"synthetic original offline guard"),
        "pinned_inputs_sha256": inputs,
        "qualification_revision": qualified_revision,
        "qualifier_sha256": _sha(members["qualification.json"]),
        "revision": base,
        "runtime_sha256": {},
        "scope": "one saved comparison and one independent audit; no SPICE, integration or retuning",
    })
    manifest = {
        "schema": _GRID + "retained-evidence-v1",
        "members": {name: {"bytes": len(raw), "sha256": _sha(raw)} for name, raw in members.items()},
    }
    capsule = root / "artificial-capsule.zip"
    with ZipFile(capsule, "x", compression=ZIP_DEFLATED) as archive:
        for name, raw in members.items():
            archive.writestr(name, raw)
        archive.writestr("manifest.json", _json(manifest))
    zip_raw = capsule.read_bytes()
    outcome = root / "artificial-outcome.json"
    outcome.write_bytes(_json({
        **_NO_SCIENCE,
        "schema": _GRID + "retained-outcome-v1",
        "experiment": "E29.50",
        "process_status": "completed-and-independently-audited",
        "data_profile": "synthetic-qualification",
        "model_or_tolerance_changes": False,
        "rerun": False,
        "automation": "PAUSED",
        "archive_members": metadata["archive_members"],
        "retained_points": metadata["states"],
        "state_frame": metadata["state_frame"],
        "query_time": metadata["query_time"],
        "grid_epochs": len(_ELAPSED) + 2,
        "interior_query_count": len(_ELAPSED),
        "time_axes_admitted": True,
        "threshold_m": str(_POSITION_LEVEL),
        "timing_upper_limit_m": "1/100000",
        "empirical_upper_limit_m": "1/50000",
        "native_endpoint_words_tdb_s_hex": endpoint_epochs,
        "pinned_inputs_sha256": inputs,
        "measured_revision": base,
        "qualification_revision": qualified_revision,
        "runtime_sha256": {},
        "independent_audit": report,
        "run_counters": _COUNTERS,
        "classifications": dict(Counter(row["status"] for row in samples)),
        "unresolved_reasons": dict(Counter(row["reason"] for row in samples if row["status"] == "unresolved")),
        "localization": {
            **localization,
            "anchor_gap_limit_s": 4,
            "anchor_gap_s": 88,
            "last_prior_below_elapsed_s": 2610,
            "between_anchor_and_run_unresolved_count": len(_TARGET),
            "earlier_unresolved_count": len(unresolved_early),
        },
        "comparison_sha256": comparison_pin,
        "audit_sha256": _sha(members["audit.json"]),
        "evidence": {"path": capsule.name, "sha256": _sha(zip_raw), "bytes": len(zip_raw),
                     "members": len(members) + 1},
    }))
    return _Fixture(outcome, capsule, (_sha(outcome.read_bytes()), _sha(zip_raw)))


_COLD = """
import importlib.abc
import runpy
import sys

module = sys.argv.pop(1)
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('forbidden import: ' + name)
        if name in ('space_nav.research_departure_grid.math', 'space_nav.research_departure_grid.audit'):
            raise AssertionError('refinement imported the old time or interpolation path: ' + name)
        if sys.argv[1] in ('audit', 'check') and name == module + '.producer':
            raise AssertionError('independent audit imported producer: ' + name)

def deny_events(event, _):
    if event.startswith(('ctypes.dlopen', 'socket.', 'subprocess.')):
        raise AssertionError('forbidden audit event: ' + event)

sys.meta_path.insert(0, Guard())
sys.addaudithook(deny_events)
runpy.run_module(module, run_name='__main__')
"""


def _cold(command: str, fixture: _Fixture, output: Path, *args: str,
          retained: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", _COLD, _MODULE, command,
         "--outcome", str(fixture.outcome), "--capsule", str(fixture.capsule), "--output", str(output),
         *(() if retained else ("--artificial-pins", *fixture.pins)), *args],
        capture_output=True, text=True, check=False, timeout=30,
    )


@pytest.mark.parametrize(("case", "start", "end", "first_run", "status"), [
    ("four-seconds", "2694", "2698", 2698, "sampled-bracket"),
    ("five-seconds", "0", str(_SPAN), 2698, "unresolved"),
    ("no-substitution", "0", str(_SPAN), 2630, "unresolved"),
    ("earlier-run", "2620", "2623", 2623, "sampled-bracket"),
])
def test_directional_full_volume_cold_replay(tmp_path: Path, case: str, start: str, end: str,
                                             first_run: int, status: str) -> None:
    artificial = _fixture(tmp_path, case)
    check, result, audit = (tmp_path / name for name in ("check.json", "refinement.json", "audit.json"))
    if case == "four-seconds":
        checked = _cold("check", artificial, check)
        assert checked.returncode == 0, checked.stderr
    refined = _cold("refine", artificial, result)
    assert refined.returncode == 0, refined.stderr
    w = _read(result)
    assert w["schema"] == "ariadna-powered-departure-directional-refinement-v1"
    refinement = w["refinement"]
    assert [row["elapsed_s"] for row in refinement["samples"]] == list(_TARGET)
    assert len(refinement["labels"]) == len(_ELAPSED)
    with ZipFile(artificial.capsule) as source:
        original = json.loads(source.read("comparison.json"))["witness"]["samples"]
    for row, label in zip(original, refinement["labels"], strict=True):
        if row["elapsed_s"] not in _TARGET:
            assert label == [row["status"], row["reason"]]
    by_second = {row["elapsed_s"]: row for row in refinement["samples"]}
    for second, row in by_second.items():
        assert refinement["labels"][second - 1] == [row["status"], row["reason"]]
        assert row["old_screen_m"] == original[second - 1]["norm_interval_m"]
        assert row["timing_bound_m"] == "3/500000" and row["empirical_bound_m"] == "1/500000"
    touch = by_second[2611]
    assert touch["refined_screen_m"][0] == "1/10000"
    assert (touch["status"], touch["reason"]) == ("unresolved", "overlaps-level")
    empirical_overlap = by_second[2612]
    assert empirical_overlap["directional_norm_m"][0] == "1/10000"
    assert empirical_overlap["refined_screen_m"][0] == "49/500000"
    assert empirical_overlap["status"] == "unresolved"
    if case == "four-seconds":
        transverse = by_second[2694]
        assert transverse["directional_norm_m"] == ["3/31250", "48093659/500000000000"]
        assert transverse["refined_screen_m"] == ["47/500000", "49093659/500000000000"]
        assert transverse["status"] == "below"
    local = refinement["localization"]
    assert local["status"] == status
    assert local["bracket_elapsed_s"] == [start, end]
    assert local["first_above_run_elapsed_s"] == [first_run, first_run + 1, first_run + 2]
    assert local["first_grid_crossing_claim"] is False
    assert 1 in local["earlier_unresolved_elapsed_s"]

    reviewed = _cold("audit", artificial, audit, "--witness", str(result))
    assert reviewed.returncode == 0, reviewed.stderr
    a = _read(audit)["audit"]
    assert a["passed"] is True
    assert a["checked_samples"] == len(_TARGET)
    assert a["checked_labels"] == len(_ELAPSED)

    assert (_sha(artificial.outcome.read_bytes()), _sha(artificial.capsule.read_bytes())) == artificial.pins
    if case == "four-seconds":
        old = result.read_bytes()
        duplicate = _cold("refine", artificial, result)
        assert duplicate.returncode == 2 and result.read_bytes() == old


@pytest.mark.parametrize("tamper", ["wrong-e", "wrong-target", "noncanonical"])
def test_directional_cold_rejects_rehashed_bad_admission(tmp_path: Path, tamper: str) -> None:
    artificial = _fixture(tmp_path, "four-seconds", tamper=tamper)
    output = tmp_path / "forbidden-result.json"
    refused = _cold("refine", artificial, output)
    assert refused.returncode == 2, refused.stderr
    assert not output.exists()


def test_directional_cold_rejects_unpinned_capsule(tmp_path: Path) -> None:
    artificial = _fixture(tmp_path, "four-seconds")
    artificial.capsule.write_bytes(artificial.capsule.read_bytes() + b"unbound extra bytes")
    output = tmp_path / "forbidden-result.json"
    refused = _cold("check", artificial, output)
    assert refused.returncode == 2, refused.stderr
    assert not output.exists()


def test_directional_cold_retained_route_needs_explicit_authorization(tmp_path: Path) -> None:
    artificial = _fixture(tmp_path, "four-seconds")
    output = tmp_path / "forbidden-result.json"
    refused = _cold("refine", artificial, output, retained=True)
    assert refused.returncode == 2, refused.stderr
    assert "authorization" in refused.stderr
    assert not output.exists()


def test_directional_cold_audit_refuses_changed_witness(tmp_path: Path) -> None:
    artificial = _fixture(tmp_path, "four-seconds")
    result, audit = (tmp_path / name for name in ("refinement.json", "audit.json"))
    refined = _cold("refine", artificial, result)
    assert refined.returncode == 0, refined.stderr
    witness = _read(result)
    witness["refinement"]["localization"]["bracket_elapsed_s"] = ["2610", "2698"]
    result.write_bytes(_json(witness))
    refused = _cold("audit", artificial, audit, "--witness", str(result))
    assert refused.returncode == 2, refused.stderr
    assert not audit.exists()
