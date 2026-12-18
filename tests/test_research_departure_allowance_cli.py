"""Cold ADR0420 proof on explicitly artificial, archive-shaped inputs."""

from __future__ import annotations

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

from test_research_departure_directional import _fixture as _grid_fixture
from test_research_departure_directional import _row as _grid_row


_MODULE = "space_nav.research_departure_allowance"
_ROOT = Path(__file__).resolve().parents[1]
_DIRECTIONAL = "ariadna-powered-departure-directional-"
_MICRON = Fraction(1, 1_000_000)
_EPOCHS = (2694, 2695, 2696, 2697)
_ROLES = ("wider-left", "wider-right", "withheld-left", "withheld-right")

# Directional L/U, T2/T3 empirical maxima, refined bounds, and status, in µm.
_CASES = (
    (104, 106, 2, 2, 100, 110, "unresolved"),
    (105, 107, 1, 2, 102, 110, "above"),
    (100, 103, 2, 3, 95, 108, "unresolved"),
    (97, 99, 2, 2, 93, 103, "unresolved"),
)


def _json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _um(value: int) -> str:
    return str(value * _MICRON)


def _pack(path: Path, schema: str, members: dict[str, bytes]) -> dict[str, Any]:
    index = {name: {"bytes": len(raw), "sha256": _digest(raw)} for name, raw in members.items()}
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as z:
        for name, raw in members.items():
            z.writestr(name, raw)
        z.writestr("manifest.json", _json({"schema": schema, "members": index}))
    raw = path.read_bytes()
    return {"path": path.name, "bytes": len(raw), "sha256": _digest(raw), "members": len(members) + 1}


@dataclass(frozen=True, slots=True)
class ArchivePair:
    """The two independent artificial outcome/capsule pairs."""

    paths: tuple[Path, Path, Path, Path]
    pins: tuple[str, str, str, str]


def _archives(root: Path, mutation: str = "") -> ArchivePair:
    old = _grid_fixture(root, "allowance-attribution")
    with ZipFile(old.capsule) as z:
        manifest = json.loads(z.read("manifest.json"))
        members = {n: z.read(n) for n in manifest["members"]}
    comparison = json.loads(members["comparison.json"])
    samples = comparison["witness"]["samples"]
    for sec, (lo, hi, e2, e3, _, _, _) in zip(_EPOCHS, _CASES, strict=True):
        sample = _grid_row(sec, (lo + hi) // 2, 6, e2, e3)
        sample["profiles"][1]["position_boxes_m"] = [[_um(lo), _um(hi)], ["0", "0"], ["0", "0"]]
        samples[sec - 1] = sample
    t2, t3 = samples[_EPOCHS[0] - 1]["profiles"]
    t2["wider_difference_bounds_m"] = [_um(0), _um(2)]
    t2["hidden_residual_bounds_m"] = [_um(2), _um(0)]
    t3["wider_difference_bounds_m"] = [_um(0), _um(0)]
    t3["hidden_residual_bounds_m"] = [_um(0), _um(2)]
    if mutation == "short-profile":
        t2["hidden_residual_bounds_m"].pop()
    if mutation == "bad-sum":
        t2["hidden_residual_bounds_m"][0] = _um(3)
    if mutation == "nonfinite":
        t2["wider_difference_bounds_m"][0] = "NaN"
    if mutation == "wrong-epoch":
        samples[_EPOCHS[0] - 1]["elapsed_s"] = _EPOCHS[0] + 1

    members["comparison.json"] = _json(comparison)
    comparison_pin = _digest(members["comparison.json"])
    old_review = json.loads(members["audit.json"])
    old_review["comparison_sha256"] = comparison_pin
    members["audit.json"] = _json(old_review)
    old_outcome = _read(old.outcome)
    old_outcome["comparison_sha256"] = comparison_pin
    old_outcome["audit_sha256"] = _digest(members["audit.json"])
    old_outcome["evidence"] = _pack(old.capsule, manifest["schema"], members)
    old.outcome.write_bytes(_json(old_outcome))
    old_pins = [_digest(x.read_bytes()) for x in (old.outcome, old.capsule)]

    admission = {
        "parent_sha256": old_pins, "comparison_sha256": comparison_pin,
        "prior_audit_sha256": old_outcome["audit_sha256"],
        "span_elapsed_s": "9189/2", "grid_labels": 4594, "target_count": 87, "target_elapsed_s": [2611, 2697],
        **{k: comparison[k] for k in (
            "data_profile", "native_endpoint_words", "state_frame", "query_time", "position",
            "scientific_calls", "spice_queries", "integrations", "native_interior_equality_claimed",
            "physical_acceptance",
        )},
    }
    if mutation == "bad-lineage":
        admission["comparison_sha256"] = "0" * 64
    if mutation == "bad-endpoint":
        admission["native_endpoint_words"] = ["0x0.0p+0", "0x1.0000000000000p+12"]

    rows = []
    labels = [[s["status"], s["reason"]] for s in samples]
    for sec in range(2611, 2698):
        prior = samples[sec - 1]
        if sec in _EPOCHS:
            lo, hi, _, _, new_lo, new_hi, status = _CASES[sec - _EPOCHS[0]]
        elif sec == 2611:
            lo = hi = 102
            new_lo, new_hi, status = 100, 104, "unresolved"
        else:
            lo = hi = 100
            new_lo, new_hi, status = 98, 102, "unresolved"
        reason = "overlaps-level" if status == "unresolved" else None
        rows.append({
            "elapsed_s": sec, "directional_norm_m": [_um(lo), _um(hi)],
            "old_screen_m": prior["norm_interval_m"], "refined_screen_m": [_um(new_lo), _um(new_hi)],
            "empirical_bound_m": prior["empirical_bound_m"], "timing_bound_m": prior["timing_bound_m"],
            "status": status, "reason": reason,
        })
        labels[sec - 1] = [status, reason]
    if mutation == "touch-upper":
        rows[-1]["directional_norm_m"][1] = _um(100)
        rows[-1]["refined_screen_m"][1] = _um(104)
    if mutation == "reorder-overlay":
        rows[-1], rows[-2] = rows[-2], rows[-1]
    if mutation == "missing-overlay":
        rows.pop()
    if mutation == "mismatch-screen":
        rows[-1]["old_screen_m"][0] = _um(90)
    if mutation == "reversed-direction":
        rows[-1]["directional_norm_m"].reverse()
    if mutation == "mismatch-status":
        rows[-1]["status"], rows[-1]["reason"] = "above", None
        labels[_EPOCHS[-1] - 1] = ["above", None]

    localization = {
        **comparison["witness"]["localization"],
        "earlier_unresolved_elapsed_s": [i for i in range(1, 2698) if labels[i - 1][0] == "unresolved"],
    }
    refinement = {
        "schema": _DIRECTIONAL + "refinement-v1", "admission": admission,
        "refinement": {"samples": rows, "labels": labels, "localization": localization},
    }
    refinement_raw = _json(refinement)
    audit = {"passed": True, "checked_samples": 87, "checked_labels": 4594, "localization_status": "unresolved"}
    review_raw = _json({
        "schema": _DIRECTIONAL + "audit-v1", "admission": admission, "audit": audit,
        "witness_sha256": _digest(refinement_raw) if mutation != "unbound-audit" else "0" * 64,
    })
    capsule = root / "artificial-directional.zip"
    meta = _pack(capsule, _DIRECTIONAL + "retained-evidence-v1",
                 {"refinement.json": refinement_raw, "audit.json": review_raw})
    outcome = root / "artificial-directional.json"
    outcome.write_bytes(_json({
        "schema": _DIRECTIONAL + "retained-outcome-v1", "experiment": "E29.53",
        "status": "audited-unresolved", "offline_admission": admission,
        "pinned_inputs_sha256": {
            "docs/adr/experiments/0417-powered-departure-grid-outcome.json": old_pins[0],
            "docs/adr/experiments/0417-powered-departure-grid-evidence.zip": old_pins[1],
        },
        "independent_audit": audit, "localization": localization,
        "run_counters": {
            "refinement_attempts": 1, "refinement_exit_code": 0, "audit_attempts": 1, "audit_exit_code": 0,
            "audit_passed": True, "first_failure": None, "checkout_unchanged": True, "retained_inputs_unchanged": True,
        },
        "summary": {
            "accepted_endpoint_bracket_changed": False, "anchor_gap_limit_s": 4,
            "target_count": 87, "target_elapsed_s": [2611, 2697],
        },
        "model_or_tolerance_changes": False, "rerun": False,
        **{k: old_outcome[k] for k in ("threshold_m", "timing_upper_limit_m", "empirical_upper_limit_m")},
        "refinement_sha256": _digest(refinement_raw), "audit_sha256": _digest(review_raw), "evidence": meta,
    }))
    paths = (old.outcome, old.capsule, outcome, capsule)
    return ArchivePair(paths, (old_pins[0], old_pins[1], _digest(outcome.read_bytes()), _digest(capsule.read_bytes())))


_COLD = """
import importlib.abc
from pathlib import Path
import runpy
import sys

module = sys.argv.pop(1)
sys.path.insert(0, str(Path.cwd() / "src"))

class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('forbidden import: ' + name)
        if name in (
            'space_nav.research_departure_grid.math', 'space_nav.research_departure_grid.audit',
            'space_nav.research_departure_refinement.producer', 'space_nav.research_departure_refinement.auditor',
        ):
            raise AssertionError('allowance path imported an earlier evaluator: ' + name)
        if sys.argv[1] != 'report' and name == module + '.producer':
            raise AssertionError('independent audit imported producer: ' + name)
        if sys.argv[1] != 'audit' and name == module + '.auditor':
            raise AssertionError('admission or report imported auditor: ' + name)

def deny_events(event, _):
    if event.startswith(('ctypes.dlopen', 'socket.', 'subprocess.')):
        raise AssertionError('forbidden audit event: ' + event)

sys.meta_path.insert(0, Guard())
sys.addaudithook(deny_events)
runpy.run_module(module, run_name='__main__')
"""


def _cold(command: str, fixture: ArchivePair, output: Path, *args: str,
          retained: bool = False) -> subprocess.CompletedProcess[str]:
    path_args = [str(x) for pair in zip(
        ("--grid-outcome", "--grid-capsule", "--directional-outcome", "--directional-capsule"),
        fixture.paths, strict=True,
    ) for x in pair]
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", _COLD, _MODULE, command, *path_args,
         "--output", str(output), *(() if retained else ("--artificial-pins", *fixture.pins)), *args],
        cwd=_ROOT, capture_output=True, text=True, check=False, timeout=30,
    )


def test_allowance_cold_report_and_independent_audit(tmp_path: Path) -> None:
    artificial = _archives(tmp_path)
    checked, output, audited = (tmp_path / n for n in ("checked.json", "report.json", "audit.json"))
    preflight = _cold("check", artificial, checked)
    assert preflight.returncode == 0, preflight.stderr
    pre = _read(checked)
    assert pre["reported"] is False
    admission = pre["admission"]
    assert admission["data_profile"] == "synthetic-qualification"
    for flag in ("scientific_calls", "spice_queries", "integrations"):
        assert admission[flag] == 0

    ran = _cold("report", artificial, output)
    assert ran.returncode == 0, ran.stderr
    witness = _read(output)
    assert witness["admission"] == admission
    rows = witness["report"]["rows"]
    assert [r["elapsed_s"] for r in rows] == list(_EPOCHS)
    assert [r["empirical_bound_m"] for r in rows] == list(map(_um, (4, 3, 5, 4)))
    assert [r["above_headroom_m"] for r in rows] == list(map(_um, (4, 5, 0, -3)))
    assert [r["allowance_excess_m"] for r in rows] == list(map(_um, (0, -2, 5, 7)))
    assert [r["status"] for r in rows] == ["unresolved", "above", "unresolved", "unresolved"]
    assert [r["reason"] for r in rows] == ["overlaps-level", None, "overlaps-level", "overlaps-level"]
    assert [r["no_below_certificate"] for r in rows] == ["certified"] * 3 + ["unavailable"]
    assert [r["refined_screen_m"] for r in rows] == [list(map(_um, c[4:6])) for c in _CASES]
    t2, t3 = rows[0]["profiles"]
    assert t2 == {"profile": "T2", "operands_m": dict(zip(_ROLES, map(_um, (0, 2, 2, 0)), strict=True)),
                  "maximum_m": _um(2), "maximum_roles": ["wider-right", "withheld-left"]}
    assert t3 == {"profile": "T3", "operands_m": dict(zip(_ROLES, map(_um, (0, 0, 0, 2)), strict=True)),
                  "maximum_m": _um(2), "maximum_roles": ["withheld-right"]}

    reviewed = _cold("audit", artificial, audited, "--witness", str(output))
    assert reviewed.returncode == 0, reviewed.stderr
    audit = _read(audited)
    assert audit["audit"] == {"passed": True, "checked_rows": 4, "checked_operands": 32, "certified_no_below_count": 3}
    assert audit["admission"] == admission
    assert audit["witness_sha256"] == _digest(output.read_bytes())
    assert tuple(_digest(p.read_bytes()) for p in artificial.paths) == artificial.pins
    old_output = output.read_bytes()
    duplicate = _cold("report", artificial, output)
    assert duplicate.returncode == 2 and output.read_bytes() == old_output


def test_allowance_upper_endpoint_equality_certifies_no_below(tmp_path: Path) -> None:
    artificial = _archives(tmp_path, "touch-upper")
    witness, audit = (tmp_path / n for n in ("report.json", "audit.json"))
    result = _cold("report", artificial, witness)
    assert result.returncode == 0, result.stderr
    row = _read(witness)["report"]["rows"][-1]
    assert row["directional_norm_m"][1] == _um(100)
    assert row["no_below_certificate"] == "certified"
    assert row["status"] == "unresolved"
    checked = _cold("audit", artificial, audit, "--witness", str(witness))
    assert checked.returncode == 0, checked.stderr
    assert _read(audit)["audit"]["certified_no_below_count"] == 4


@pytest.mark.parametrize("mutation", [
    "short-profile", "bad-sum", "nonfinite", "wrong-epoch", "bad-lineage", "bad-endpoint", "reorder-overlay",
    "missing-overlay", "mismatch-screen", "reversed-direction", "mismatch-status", "unbound-audit",
])
def test_allowance_rehashed_bad_archive_is_refused(tmp_path: Path, mutation: str) -> None:
    artificial = _archives(tmp_path, mutation)
    output = tmp_path / "forbidden.json"
    result = _cold("report", artificial, output)
    assert result.returncode == 2, result.stderr
    assert not output.exists()


@pytest.mark.parametrize("mutation", ["roles", "max", "headroom", "certificate", "profile-order", "row-order", "row-count"])
def test_allowance_independent_audit_refuses_forgery(tmp_path: Path, mutation: str) -> None:
    artificial = _archives(tmp_path)
    witness, audit = (tmp_path / n for n in ("forged.json", "audit.json"))
    result = _cold("report", artificial, witness)
    assert result.returncode == 0, result.stderr
    d = _read(witness)
    rows = d["report"]["rows"]
    row = rows[0]
    if mutation == "roles":
        row["profiles"][0]["maximum_roles"].remove("withheld-left")
    elif mutation == "max":
        row["profiles"][0]["maximum_m"] = _um(1)
    elif mutation == "headroom":
        row["above_headroom_m"] = _um(5)
    elif mutation == "certificate":
        row["no_below_certificate"] = "unavailable"
    elif mutation == "profile-order":
        row["profiles"].reverse()
    elif mutation == "row-order":
        rows.reverse()
    elif mutation == "row-count":
        rows.pop()
    witness.write_bytes(_json(d))
    checked = _cold("audit", artificial, audit, "--witness", str(witness))
    assert checked.returncode == 2, checked.stderr
    assert not audit.exists()


def test_allowance_static_refuses_wrong_outer_pin(tmp_path: Path) -> None:
    artificial = _archives(tmp_path)
    output = tmp_path / "forbidden.json"
    artificial.paths[2].write_bytes(artificial.paths[2].read_bytes() + b"\n")
    checked = _cold("check", artificial, output)
    assert checked.returncode == 2, checked.stderr
    assert not output.exists()


def test_allowance_retained_gate_checks_authority_and_qualification_before_inputs(tmp_path: Path) -> None:
    paths = tuple(tmp_path / name for name in ("old.json", "old.zip", "overlay.json", "overlay.zip"))
    # Neither gate may open an archive. All four input paths deliberately do not exist.
    inputs = ArchivePair((paths[0], paths[1], paths[2], paths[3]), ("x", "x", "x", "x"))
    output = tmp_path / "forbidden.json"
    no_auth = _cold("report", inputs, output, retained=True)
    assert no_auth.returncode == 2
    assert "separate E29.56 authorization" in no_auth.stderr
    q = tmp_path / "partial.json"
    raw = _json({
        "schema": "ariadna-powered-departure-allowance-qualification-v1", "experiment": "E29.55",
        "retained_ready": False, "portable_passed": True, "required_live_passed": False, "artificial_only": True,
        "retained_executed": False, "e29_56_authorized": False,
    })
    q.write_bytes(raw)
    partial = _cold("report", inputs, output, "--authorize-retained", "--qualification", str(q),
                    "--qualification-sha256", _digest(raw), retained=True)
    assert partial.returncode == 2
    assert "requires complete source-bound E29.55 qualification" in partial.stderr
    assert not output.exists()
