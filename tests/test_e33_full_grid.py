"""Offline E33 screen and independent audit qualification."""

from __future__ import annotations

from datetime import datetime, timedelta
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType
from unittest.mock import patch
from typing import Any
import unittest
from xml.etree import ElementTree

import pytest

from space_nav import transfer
from test_transfer import _fake_gm, _fake_lambert, _fake_state, _small_scenario

EXPERIMENTS = Path(__file__).resolve().parents[1] / "docs/adr/experiments"
SCREEN = EXPERIMENTS / "0427/grid_screen.py"
AUDIT = EXPERIMENTS / "0427/grid_audit.py"


def _load_experiment(path: Path) -> ModuleType:
    spec = spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


grid_screen = _load_experiment(SCREEN)
grid_audit = _load_experiment(AUDIT)
collector = _load_experiment(EXPERIMENTS / "0427/collect.py")


def test_isolated_observer_retains_dominated_rows_without_changing_m2(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(transfer, "_patched_conic_delta_v", lambda *_: 100.0)
    scenario = _small_scenario()
    inputs = {
        "monotonic": lambda: 0.0,
        "utc_to_tdb_fn": lambda epoch: (
            0.0 if epoch == scenario.search.departure_start_utc else 10.0
        ),
        "state_query": _fake_state,
        "gm_query": _fake_gm,
        "lambert_solver": _fake_lambert,
    }
    original = transfer._evaluate_candidate
    observed = []

    with patch.object(transfer, "_evaluate_candidate", collector._observe_solved(original, observed.append)):
        result = transfer._search_impulsive_transfers(scenario, **inputs)

    assert transfer._evaluate_candidate is original
    assert result == transfer._search_impulsive_transfers(scenario, **inputs)
    assert tuple(row.candidate_id for row in observed) == (
        "d0000-t0000", "d0000-t0001", "d0001-t0000", "d0001-t0001",
    )
    assert result.pareto_front[0] is observed[0]
    assert len(result.pareto_front) == 1


class ScreenTests(unittest.TestCase):
    def setUp(self) -> None:
        previous = EXPERIMENTS / "0426/screen.py"
        self.prior = grid_screen._screen_math(previous)

    @staticmethod
    def _row(cid: str, kg: float) -> dict[str, Any]:
        d, t = grid_screen._indices(cid)
        return {
            "candidate_id": cid,
            "departure_epoch_utc": f"2031-02-{1 + d % 20:02}T00:00:00Z",
            "departure_epoch_tdb_s": 9e8 + d * 1e5,
            "flight_time_s": (180 + t * 3) * 86400.0,
            "departure_v_infinity_m_s": [3.0, -4.0, 0.0],
            "arrival_v_infinity_m_s": [0.0, 0.0, 4.0],
            "departure_delta_v_m_s": 1800.0 + d,
            "arrival_delta_v_m_s": 2000.0 + t,
            "total_delta_v_m_s": 3800.0 + d + t,
            "final_mass_kg": kg,
            "mass_feasible": kg >= 500.0,
        }

    def test_independent_analytic_geometry_and_signed_reserve(self) -> None:
        scenario = {
            "spacecraft": {
                "initial_mass_kg": 2000.0,
                "dry_mass_kg": 500.0,
                "max_thrust_n": 1000.0,
                "isp_s": 450.0,
            },
            "departure_orbit": {
                "central_body": "Moon",
                "periapsis_altitude_m": 100000.0,
                "apoapsis_altitude_m": 100000.0,
                "inclination_rad": math.pi / 2,
                "raan_rad": 0.0,
            },
            "target_orbit": {
                "central_body": "Mars",
                "periapsis_altitude_m": 300000.0,
                "apoapsis_altitude_m": 10000000.0,
                "inclination_rad": math.radians(25),
                "raan_rad": 0.0,
            },
        }
        source = {
            "normalized_scenario": scenario,
            "provenance": {
                "transfer_model": {
                    "standard_gravity_m_s2": 9.80665,
                    "reference_radii_m": {"Moon": 1737400.0, "Mars": 3389500.0},
                    "gravitational_parameters": {
                        "values": {"Moon": 4.9028e12, "Mars": 4.2828e13}
                    },
                },
            },
        }
        rows = [self._row("d0000-t0000", mass_kg) for mass_kg in (400.0, 500.0, 550.0)]
        result, _, _ = grid_screen._add_metrics(rows, source, self.prior)
        r = result[1]
        self.assertAlmostEqual(
            r["departure_plane_mismatch_deg"], math.degrees(math.asin(4 / 5))
        )
        self.assertAlmostEqual(r["arrival_plane_mismatch_deg"], 65.0)
        self.assertAlmostEqual(r["departure_cross_plane_speed_m_s"], 4.0)
        self.assertAlmostEqual(
            r["arrival_cross_plane_speed_m_s"], 4.0 * math.cos(math.radians(25))
        )
        ve_m_s = 450.0 * 9.80665
        self.assertAlmostEqual(
            r["departure_burn_duration_s"], 2 * ve_m_s * (1 - math.exp(-1800 / ve_m_s))
        )
        self.assertEqual(r["ideal_residual_delta_v_m_s"], 0)
        self.assertLess(result[0]["ideal_residual_delta_v_m_s"], 0)
        self.assertAlmostEqual(
            result[2]["ideal_residual_delta_v_m_s"], ve_m_s * math.log(1.1)
        )
        self.assertEqual(
            grid_screen._reserve_screen(result, 0, self.prior)["eligible_count"], 2
        )
        self.assertEqual(
            grid_screen._reserve_screen(result, 50, self.prior)["eligible_count"], 1
        )

    def test_joint_goal_neighbors_over_single_cell_extremum(self) -> None:
        rows = {
            cid: {
                "candidate_id": cid,
                "max_plane_mismatch_deg": angle,
                "total_delta_v_m_s": 4000,
            }
            for cid, angle in (
                ("d0000-t0000", 1.0),
                ("d0002-t0003", 5.0),
                ("d0002-t0004", 7.0),
                ("d0003-t0004", 6.0),
            )
        }
        result = grid_screen._recommend({"joint_goals": list(rows)}, rows)
        self.assertEqual(result["candidate_id"], "d0002-t0004")
        self.assertEqual(result["adjacent_joint_goal_cells"], 2)
        self.assertEqual(
            grid_screen._recommend(
                {"joint_goals": [], "groups": {"balanced_geometry": None}}, rows
            )["reason"],
            "no-reserve-candidate",
        )

    def test_full_size_report_and_six_maps(self) -> None:
        archive_path = EXPERIMENTS / "0119-m2-reference.json"
        archive = archive_path.read_bytes()
        historical = {
            r["candidate_id"]: r
            for r in json.loads(archive)["runs"][0]["search"]["pareto_front"]
        }
        rows = []
        invented_feasible = 0
        for d in range(grid_screen.DEPARTURES):
            for t in range(grid_screen.FLIGHT_TIMES):
                cid = grid_screen._id(d, t)
                if cid in historical:
                    rows.append(historical[cid])
                else:
                    rows.append(
                        self._row(cid, 625.0 if invented_feasible < 240 else 200.0)
                    )
                    invented_feasible += 1
        receipt = {
            "schema": "ariadna-e33-full-grid-v1",
            "archive_sha256": grid_screen.ARCHIVE_SHA256,
            "status": "passed",
            "search_attempts": 1,
            "rows": rows,
        }
        raw = json.dumps(receipt).encode()
        with tempfile.TemporaryDirectory() as working:
            folder = Path(working)
            grid, report_path, maps = (
                folder / "grid.json",
                folder / "report.json",
                folder / "maps",
            )
            grid.write_bytes(raw)
            argv = [
                "--grid",
                str(grid),
                "--archive",
                str(archive_path),
                "--report",
                str(report_path),
                "--maps",
                str(maps),
            ]
            command = [sys.executable, "-I", "-S", "-B", str(SCREEN), *argv]
            first = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(first.returncode, 0, first.stderr.decode())
            report = json.loads(report_path.read_text())
            self.assertEqual(report["inventory"]["solved"], 1980)
            self.assertEqual(report["reserve_screens"]["0kg"]["eligible_count"], 256)
            top5 = report["reserve_screens"]["50kg"]["group_top5"]
            self.assertTrue(all(len(set(ids)) == 5 for ids in top5.values()))
            self.assertEqual(
                {name: ids[0] for name, ids in top5.items()},
                report["reserve_screens"]["50kg"]["groups"],
            )
            self.assertLessEqual(len(report["shortlist"]), 10)
            self.assertEqual(report["shortlist"][:4], list(grid_screen.HISTORICAL_IDS))
            self.assertEqual(len(list(maps.iterdir())), 6)
            for path in maps.iterdir():
                tree = ElementTree.parse(path)
                self.assertEqual(
                    [
                        x.get("data-candidate")
                        for x in tree.findall(".//*[@data-candidate]")
                    ],
                    [r["candidate_id"] for r in rows],
                )
                self.assertEqual(
                    [x.get("data-marker") for x in tree.findall(".//*[@data-marker]")],
                    report["shortlist"],
                )
            repeat = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(repeat.returncode, 2)
            self.assertIn(b"existing report", repeat.stderr)
            self.assertEqual(report, json.loads(report_path.read_text()))
        with self.assertRaisesRegex(ValueError, "one successful authenticated"):
            grid_screen.build_report(
                json.dumps({**receipt, "status": "failed"}).encode(),
                archive,
                self.prior,
            )
        with self.assertRaisesRegex(ValueError, "every grid cell once"):
            grid_screen.build_report(
                json.dumps({**receipt, "rows": rows[:-1]}).encode(), archive, self.prior
            )


def _artificial_grid(source: dict[str, Any]) -> dict[str, Any]:
    search = source["runs"][0]["search"]
    prior = {r["candidate_id"]: r for r in search["pareto_front"]}
    first = prior["d0001-t0035"]
    fourth = prior["d0004-t0000"]
    step = (fourth["departure_epoch_tdb_s"] - first["departure_epoch_tdb_s"]) / 3
    low_tdb = first["departure_epoch_tdb_s"] - step
    epoch_bounds = {
        1: (first["departure_epoch_tdb_s"], first["departure_epoch_utc"]),
        4: (fourth["departure_epoch_tdb_s"], fourth["departure_epoch_utc"]),
    }
    start_utc = datetime.fromisoformat("2031-01-01T00:00:00Z")
    rows = []
    invented = 0

    def impulse(v: list[float], mu: float, p: float, a: float) -> float:
        return math.hypot(*v, math.sqrt(2 * mu / p)) - math.sqrt(mu * (2 / p - 1 / a))

    for d in range(44):
        utc = start_utc + timedelta(days=364 * d / 43)
        dep_tdb, dep_utc = epoch_bounds.get(d, (low_tdb + step * d, utc.isoformat()))
        for t in range(45):
            cid = f"d{d:04d}-t{t:04d}"
            if cid in prior:
                rows.append(prior[cid])
                continue
            sep = (320.0 - 180.0) * 86400 / 44
            flight = 180.0 * 86400 + sep * t
            arr_utc = (utc + timedelta(seconds=flight)).isoformat()
            dep_v = [1000.0, 250.0, -1600.0]
            arr_v = [500.0, 6500.0 if invented < 240 else 8000.0, 1800.0]
            dep_dv = impulse(dep_v, 4902800205346.301, 1837400, 1837400)
            arr_dv = impulse(arr_v, 42828375010399.99, 3689500, 8539500)
            final = 2000 * math.exp(-(dep_dv + arr_dv) / (9.80665 * 450))
            rows.append(
                {
                    "candidate_id": cid,
                    "departure_epoch_utc": dep_utc.replace("+00:00", "Z"),
                    "arrival_epoch_utc": arr_utc.replace("+00:00", "Z"),
                    "departure_epoch_tdb_s": dep_tdb,
                    "arrival_epoch_tdb_s": dep_tdb + flight,
                    "flight_time_s": flight,
                    "departure_v_infinity_m_s": dep_v,
                    "arrival_v_infinity_m_s": arr_v,
                    "departure_delta_v_m_s": dep_dv,
                    "arrival_delta_v_m_s": arr_dv,
                    "total_delta_v_m_s": dep_dv + arr_dv,
                    "propellant_mass_kg": 2000.0 - final,
                    "final_mass_kg": final,
                    "mass_feasible": invented < 240,
                }
            )
            invented += 1
    return {
        "schema": "ariadna-e33-full-grid-v1",
        "archive_sha256": grid_audit._ARCHIVE_SHA256,
        "status": "passed",
        "search_attempts": 1,
        "provenance": source["provenance"],
        "search": search,
        "rows": rows,
    }


class AuditTests(unittest.TestCase):
    def test_artificial_cold_audit_and_tamper(self) -> None:
        archive_path = EXPERIMENTS / "0119-m2-reference.json"
        archive = archive_path.read_bytes()
        raw_object = _artificial_grid(json.loads(archive))
        raw = json.dumps(raw_object).encode()
        with tempfile.TemporaryDirectory() as working:
            folder = Path(working)
            grid, report, maps, receipt = [
                folder / x for x in ("grid", "report", "maps", "receipt")
            ]
            grid.write_bytes(raw)
            shared = [
                "--archive",
                str(archive_path),
                "--grid",
                str(grid),
                "--report",
                str(report),
                "--maps",
                str(maps),
            ]
            command = [sys.executable, "-I", "-S", "-B"]
            screened = subprocess.run(
                [*command, str(SCREEN), *shared],
                capture_output=True,
                check=False,
            )
            self.assertEqual(screened.returncode, 0, screened.stderr.decode())
            audit_args = [
                *command,
                str(AUDIT),
                *shared,
                "--receipt",
                str(receipt),
            ]
            audited = subprocess.run(audit_args, capture_output=True, check=False)
            self.assertEqual(audited.returncode, 0, audited.stderr.decode())
            result = json.loads(receipt.read_bytes())
            self.assertEqual(result["status"], "verified")
            self.assertEqual(result["inventory"]["solved"], 1980)
            self.assertFalse(result["physical_transfer_qualified"])
            self.assertEqual(len(result["map_sha256"]), 6)
            report_bytes = report.read_bytes()
            changed = json.loads(report_bytes)
            changed["rows"][0]["departure_cross_plane_speed_m_s"] += 0.1
            with self.assertRaisesRegex(grid_audit.AuditError, "cross_plane_speed"):
                grid_audit.audit(archive, raw, json.dumps(changed).encode())
            raw_object["rows"][0]["arrival_v_infinity_m_s"][0] += 1
            altered = json.dumps(raw_object).encode()
            changed = json.loads(report_bytes)
            changed["raw_grid_sha256"] = sha256(altered).hexdigest()
            with self.assertRaisesRegex(grid_audit.AuditError, "arrival impulse"):
                grid_audit.audit(archive, altered, json.dumps(changed).encode())
            svg = maps / "total_delta_v_m_s.svg"
            svg.write_text(
                svg.read_text().replace(
                    'data-candidate="d0000-t0000"', 'data-candidate="d0000-t0001"', 1
                )
            )
            content = receipt.read_bytes()
            bad_svg = subprocess.run(audit_args, capture_output=True, check=False)
            self.assertEqual(bad_svg.returncode, 2)
            self.assertIn(b"cell order/coverage", bad_svg.stderr)
            self.assertEqual(receipt.read_bytes(), content)
