"""Screen the saved ADR0119 ideal transfers; no dynamics or ephemeris access."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any, cast

ARCHIVE_SHA256 = "3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0"
CONTROL_ID = "d0001-t0035"
SCHEMA = "ariadna-e33-m2-screen-v1"
METRICS = (
    "total_delta_v_m_s",
    "departure_plane_mismatch_deg",
    "arrival_plane_mismatch_deg",
    "worst_burn_period_ratio",
)
REASONS = (
    "lowest-total-delta-v",
    "lowest-departure-mismatch",
    "lowest-arrival-mismatch",
    "lowest-worst-burn-ratio",
)
_Vector = tuple[float, float, float]
_Row = dict[str, Any]  # Verified JSON archive rows with added scalar metrics.


def _dot(a: _Vector, b: _Vector) -> float:
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def _cross(a: _Vector, b: _Vector) -> _Vector:
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def _vector(raw: object) -> _Vector:
    if (
        not isinstance(raw, list)
        or len(raw) != 3
        or any(type(x) not in (float, int) or not math.isfinite(x) for x in raw)
        or not math.hypot(*raw)
    ):
        raise ValueError(
            "expected three finite, nonzero excess velocity components in m/s"
        )
    return cast(_Vector, tuple(float(x) for x in raw))


def _normal(inclination_rad: float, raan_rad: float) -> _Vector:
    return (
        math.sin(inclination_rad) * math.sin(raan_rad),
        -math.sin(inclination_rad) * math.cos(raan_rad),
        math.cos(inclination_rad),
    )


def _plane_angle_deg(vector: _Vector, normal: _Vector) -> float:
    return math.degrees(
        math.atan2(abs(_dot(vector, normal)), math.hypot(*_cross(vector, normal)))
    )


def _direction_separation_rad(a: _Vector, b: _Vector) -> float:
    return math.atan2(math.hypot(*_cross(a, b)), _dot(a, b))


def _dominates(a: _Row, b: _Row) -> bool:
    return all(a[k] <= b[k] for k in METRICS) and any(a[k] < b[k] for k in METRICS)


def _directions(row: _Row) -> tuple[_Vector, _Vector]:
    return (
        _vector(row["departure_v_infinity_m_s"]),
        _vector(row["arrival_v_infinity_m_s"]),
    )


def _distance_rad(a: _Row, b: _Row) -> float:
    return max(
        _direction_separation_rad(u, v)
        for u, v in zip(_directions(a), _directions(b), strict=True)
    )


def _shortlist(front: list[_Row], control: _Row) -> list[dict[str, str]]:
    choices: list[dict[str, str]] = []
    used = {CONTROL_ID}
    eligible = [r for r in front if r["candidate_id"] != CONTROL_ID]
    by_id = {r["candidate_id"]: r for r in eligible}
    if not eligible:
        return choices
    for metric, reason in zip(METRICS, REASONS, strict=True):
        row = min(eligible, key=lambda r: (r[metric], r[METRICS[0]], r["candidate_id"]))
        cid = row["candidate_id"]
        if cid not in used:
            used.add(cid)
            choices.append({"candidate_id": cid, "reason": reason})
    while len(choices) < min(5, len(eligible)):
        references = [control, *(by_id[pick["candidate_id"]] for pick in choices)]
        row = min(
            (r for r in eligible if r["candidate_id"] not in used),
            key=lambda r: (
                -min(_distance_rad(r, s) for s in references),
                r[METRICS[0]],
                r["candidate_id"],
            ),
        )
        cid = row["candidate_id"]
        choices.append({"candidate_id": cid, "reason": "directional-diversity"})
        used.add(cid)
    return choices


def _recommend(
    shortlist: list[_Row], control: _Row, ideal_reserve_kg: float
) -> dict[str, str | None]:
    for first, second, reason in (
        (METRICS[2], METRICS[1], "smaller-arrival-plane-mismatch"),
        (METRICS[1], METRICS[2], "smaller-departure-plane-mismatch"),
    ):
        improvements = [
            r
            for r in shortlist
            if r["ideal_dry_margin_kg"] >= ideal_reserve_kg
            and r[first] < control[first]
        ]
        if improvements:
            row = min(
                improvements,
                key=lambda r: (
                    r[first],
                    r[second],
                    r[METRICS[3]],
                    r[METRICS[0]],
                    r["candidate_id"],
                ),
            )
            return {"candidate_id": row["candidate_id"], "reason": reason}
    return {"candidate_id": None, "reason": "no-plane-improvement-with-ideal-reserve"}


def _period_s(
    orbit: dict[str, Any], radii_m: dict[str, float], gm_m3_s2: dict[str, float]
) -> float:
    body = orbit["central_body"]
    a_m = (
        radii_m[body]
        + (orbit["periapsis_altitude_m"] + orbit["apoapsis_altitude_m"]) / 2
    )
    return math.tau * math.sqrt(a_m**3 / gm_m3_s2[body])


def build_report(raw_archive: bytes) -> dict[str, Any]:
    """Bind the retained M2 reference and return a reproducible comparative report."""
    source_sha256 = sha256(raw_archive).hexdigest()
    if source_sha256 != ARCHIVE_SHA256:
        raise ValueError("ADR0119 archive SHA-256 does not match the pinned evidence")
    source = json.loads(raw_archive)
    run, repeat = source["runs"]
    search = run["search"]
    expected = (1980, 1980, 0, 256)
    counter_keys = (
        "evaluated_candidates",
        "solved_candidates",
        "failed_candidates",
        "mass_feasible_candidates",
    )
    if (
        search != repeat["search"]
        or tuple(search[k] for k in counter_keys) != expected
        or (search["ephemeris_origin"], search["orientation"], search["time_scale"])
        != ("SSB", "J2000", "TDB seconds since J2000")
        or len(search["pareto_front"]) != 16
    ):
        raise ValueError("unexpected retained search scope or coordinate contract")
    model = source["provenance"]["transfer_model"]
    scenario = source["normalized_scenario"]
    vehicle = scenario["spacecraft"]
    departure = scenario["departure_orbit"]
    arrival = scenario["target_orbit"]
    gm_m3_s2 = model["gravitational_parameters"]["values"]
    radii_m = model["reference_radii_m"]
    departure_period_s = _period_s(departure, radii_m, gm_m3_s2)
    arrival_period_s = _period_s(arrival, radii_m, gm_m3_s2)
    departure_normal = _normal(departure["inclination_rad"], departure["raan_rad"])
    arrival_normal = _normal(arrival["inclination_rad"], arrival["raan_rad"])
    initial_kg = vehicle["initial_mass_kg"]
    dry_kg = vehicle["dry_mass_kg"]
    thrust_n = vehicle["max_thrust_n"]
    ve_m_s = vehicle["isp_s"] * model["standard_gravity_m_s2"]
    rows = []
    for row in sorted(search["pareto_front"], key=lambda r: r["candidate_id"]):
        dep_v_m_s, arr_v_m_s = _directions(row)
        e_dep = -row["departure_delta_v_m_s"] / ve_m_s
        e_arr = -row["arrival_delta_v_m_s"] / ve_m_s
        middle_kg = initial_kg * math.exp(e_dep)
        departure_burn_s = -initial_kg * math.expm1(e_dep) * ve_m_s / thrust_n
        arrival_burn_s = -middle_kg * math.expm1(e_arr) * ve_m_s / thrust_n
        d_ratio = departure_burn_s / departure_period_s
        a_ratio = arrival_burn_s / arrival_period_s
        rows.append(
            {
                **row,
                "departure_plane_mismatch_deg": _plane_angle_deg(
                    dep_v_m_s, departure_normal
                ),
                "arrival_plane_mismatch_deg": _plane_angle_deg(
                    arr_v_m_s, arrival_normal
                ),
                "departure_burn_duration_s": departure_burn_s,
                "arrival_burn_duration_s": arrival_burn_s,
                "departure_burn_period_ratio": d_ratio,
                "arrival_burn_period_ratio": a_ratio,
                "worst_burn_period_ratio": max(d_ratio, a_ratio),
                "ideal_dry_margin_kg": row["final_mass_kg"] - dry_kg,
            }
        )
    by_id = {r["candidate_id"]: r for r in rows}
    control = by_id[CONTROL_ID]
    if (
        len(by_id) != 16
        or run["selected"] != repeat["selected"]
        or run["selected"]["candidate_id"] != CONTROL_ID
    ):
        raise ValueError("missing, duplicated or changed control")
    front = [b for b in rows if not any(_dominates(a, b) for a in rows)]
    chosen = _shortlist(front, control)
    return {
        "schema": SCHEMA,
        "source_sha256": source_sha256,
        "inventory": dict(
            zip(
                (
                    "evaluated",
                    "solved",
                    "failed",
                    "mass_feasible",
                    "retained",
                    "equal_search_copies",
                ),
                (*expected, len(rows), 2),
                strict=True,
            )
        ),
        "control_id": CONTROL_ID,
        "departure_period_s": departure_period_s,
        "arrival_period_s": arrival_period_s,
        "rows": rows,
        "frontier": [r["candidate_id"] for r in front],
        "shortlist": chosen,
        "recommendation": _recommend(
            [by_id[p["candidate_id"]] for p in chosen], control, source["reserve_kg"]
        ),
        "scope": "archived-ideal-only",
        "physical_validation": False,
    }


def main(argv: list[str] | None = None) -> int:
    """Write the offline report once; never replace retained evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = build_report(args.archive.read_bytes())
        payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        with args.report.open("x", encoding="utf-8") as handle:
            handle.write(payload)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
