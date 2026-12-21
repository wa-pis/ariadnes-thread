"""Artificial E33 verification; invokes the producer and auditor with no native modules."""

from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import audit
import screen


def _fixture() -> dict:
    maneuver = math.log(2) * 1000
    control = {
        "candidate_id": screen.CONTROL_ID,
        "departure_epoch_tdb_s": 100.0,
        "arrival_epoch_tdb_s": 200.0,
        "flight_time_s": 100.0,
        "departure_delta_v_m_s": maneuver,
        "arrival_delta_v_m_s": maneuver,
        "total_delta_v_m_s": 2 * maneuver,
        "departure_v_infinity_m_s": [3.0, 0.0, 0.0],
        "arrival_v_infinity_m_s": [math.sqrt(3), 0.0, -1.0],
        "propellant_mass_kg": 1500.0,
        "final_mass_kg": 500.0,
        "mass_feasible": True,
    }
    # Equal energy and differing directions exercise domination and identity.
    rows = [control]
    for i in range(15):
        rows.append(
            {
                **control,
                "candidate_id": f"alternative-{i:02d}",
                "arrival_v_infinity_m_s": [math.sqrt(3), 0.0, 1.0 + i / 10],
            }
        )
    search = {
        "ephemeris_origin": "SSB",
        "orientation": "J2000",
        "time_scale": "TDB seconds since J2000",
        "evaluated_candidates": 1980,
        "solved_candidates": 1980,
        "failed_candidates": 0,
        "mass_feasible_candidates": 256,
        "pareto_front": rows,
    }
    orbit = {
        "central_body": "Moon",
        "inclination_rad": 0.0,
        "raan_rad": 0.0,
        "periapsis_altitude_m": 2.0,
        "apoapsis_altitude_m": 2.0,
    }
    scenario = {
        "departure_orbit": orbit,
        "target_orbit": {**orbit, "central_body": "Mars", "apoapsis_altitude_m": 16.0},
        "spacecraft": {
            "initial_mass_kg": 2000.0,
            "dry_mass_kg": 500.0,
            "isp_s": 100.0,
            "max_thrust_n": 1000.0,
        },
    }
    run = {"search": search, "selected": control}
    return {
        "runs": [run, deepcopy(run)],
        "reserve_kg": 50.0,
        "normalized_scenario": scenario,
        "provenance": {
            "normalized_scenario": scenario,
            "transfer_model": {
                "standard_gravity_m_s2": 10.0,
                "reference_radii_m": {"Moon": 2.0, "Mars": 1.0},
                "gravitational_parameters": {
                    "units": "m^3/s^2",
                    "values": {"Moon": 64.0, "Mars": 8.0},
                },
            },
        },
    }


def _fresh_report() -> tuple[bytes, str, dict]:
    raw = json.dumps(_fixture()).encode()
    digest = sha256(raw).hexdigest()
    with patch.object(screen, "ARCHIVE_SHA256", digest):
        return raw, digest, screen.build_report(raw)


class ScreeningTest(unittest.TestCase):
    def test_exact_plane_and_mass_examples(self) -> None:
        _, _, report = _fresh_report()
        control = next(
            row for row in report["rows"] if row["candidate_id"] == screen.CONTROL_ID
        )
        self.assertAlmostEqual(control["departure_plane_mismatch_deg"], 0)
        self.assertAlmostEqual(control["arrival_plane_mismatch_deg"], 30)
        self.assertAlmostEqual(control["departure_burn_duration_s"], 1000)
        self.assertAlmostEqual(control["arrival_burn_duration_s"], 500)
        self.assertAlmostEqual(report["departure_period_s"], math.tau)
        self.assertAlmostEqual(control["departure_burn_period_ratio"], 1000 / math.tau)
        self.assertEqual(control["ideal_dry_margin_kg"], 0)

    def test_polar_raan_and_signed_plane_symmetry(self) -> None:
        normal = screen._normal(math.pi / 2, math.pi / 2)
        for vector in ((1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)):
            self.assertAlmostEqual(screen._plane_angle_deg(vector, normal), 90.0)
        self.assertAlmostEqual(screen._plane_angle_deg((0.0, 2.0, 0.0), normal), 0.0)

    def test_control_and_dominance_with_no_nomination(self) -> None:
        _, _, result = _fresh_report()
        self.assertEqual(result["frontier"], ["alternative-00", screen.CONTROL_ID])
        self.assertEqual(
            result["shortlist"],
            [{"candidate_id": "alternative-00", "reason": "lowest-total-delta-v"}],
        )
        self.assertIsNone(result["recommendation"]["candidate_id"])

    def test_diversity_keeps_a_distinct_direction(self) -> None:
        control = dict(
            candidate_id=screen.CONTROL_ID,
            departure_v_infinity_m_s=[1, 0, 0],
            arrival_v_infinity_m_s=[1, 0, 0],
        )
        base = {**control, **dict.fromkeys(screen.METRICS, 1)}
        better_direction = {
            **base,
            "candidate_id": "later",
            "arrival_v_infinity_m_s": [-1, 0, 0],
        }
        front = [
            {**base, "candidate_id": "a"},
            {**base, "candidate_id": "b"},
            better_direction,
        ]
        self.assertEqual(
            [x["candidate_id"] for x in screen._shortlist(front, control)],
            ["a", "later", "b"],
        )

    def test_reserve_and_arrival_priority(self) -> None:
        control = dict(zip(screen.METRICS, (4000, 20, 20, 0.5), strict=True))
        a = {
            **control,
            "candidate_id": "cheap",
            "departure_plane_mismatch_deg": 10,
            "ideal_dry_margin_kg": 70,
        }
        b = {
            **control,
            "candidate_id": "arr",
            "arrival_plane_mismatch_deg": 12,
            "ideal_dry_margin_kg": 50,
        }
        c = {
            **b,
            "candidate_id": "bare",
            "arrival_plane_mismatch_deg": 1,
            "ideal_dry_margin_kg": 49,
        }
        self.assertEqual(
            screen._recommend([a, b, c], control, 50)["candidate_id"], "arr"
        )
        self.assertEqual(
            screen._recommend([a, c], control, 50)["candidate_id"], "cheap"
        )

    def test_wrong_digest_and_zero_vector_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            screen.build_report(b"{}")
        with self.assertRaisesRegex(ValueError, "nonzero"):
            screen._vector([0, 0, 0])

    def test_independent_checker_rejects_metric_and_selection_changes(self) -> None:
        raw, digest, report = _fresh_report()
        with patch.object(audit, "_ARCHIVE_SHA256", digest):
            accepted = audit.audit(raw, json.dumps(report).encode())
            self.assertEqual(len(accepted["verified_candidate_ids"]), 16)
            for path, replacement in (
                ("departure_period_s", 100),
                ("frontier", []),
                ("physical_validation", True),
            ):
                with self.subTest(path=path), self.assertRaises(audit.AuditError):
                    audit.audit(raw, json.dumps({**report, path: replacement}).encode())

    def test_cold_cli_with_synthetic_archive_and_exclusive_output(self) -> None:
        raw, digest, _ = _fresh_report()
        here = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            input_path = folder / "toy.json"
            input_path.write_bytes(raw)
            for name in ("screen.py", "audit.py"):
                # Pin the artificial fixture with a test-only source copy. The
                # actual CLI has no input capable of replacing its source pin.
                source = (here / name).read_text()
                self.assertEqual(source.count(screen.ARCHIVE_SHA256), 1)
                (folder / name).write_text(
                    source.replace(screen.ARCHIVE_SHA256, digest)
                )

            def cli(name: str, *args: str) -> subprocess.CompletedProcess:
                return subprocess.run(
                    [sys.executable, "-I", "-S", "-B", name, *args],
                    cwd=folder,
                    capture_output=True,
                    check=False,
                )

            self.assertEqual(
                cli(
                    "screen.py", "--archive", "toy.json", "--report", "report.json"
                ).returncode,
                0,
            )
            self.assertEqual(
                cli(
                    "audit.py",
                    "--archive",
                    "toy.json",
                    "--report",
                    "report.json",
                    "--receipt",
                    "receipt.json",
                ).returncode,
                0,
            )
            for name, output, options in (
                ("screen.py", "report.json", ("--report", "report.json")),
                (
                    "audit.py",
                    "receipt.json",
                    ("--report", "report.json", "--receipt", "receipt.json"),
                ),
            ):
                old = (folder / output).read_bytes()
                self.assertEqual(
                    cli(name, "--archive", "toy.json", *options).returncode, 2
                )
                self.assertEqual((folder / output).read_bytes(), old)


if __name__ == "__main__":
    unittest.main()
