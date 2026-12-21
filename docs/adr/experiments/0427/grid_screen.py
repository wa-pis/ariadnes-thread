"""Screen one authenticated M2 grid and render six offline window maps."""

from __future__ import annotations

import argparse
from hashlib import sha256
from html import escape
import json
import math
from pathlib import Path
import runpy
from typing import Any

ARCHIVE_SHA256 = "3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0"
MATH_SHA256 = "74e63f9850ed8b7313989ebf7a403db9e3edb4461fe2e878ae0a8ab51cc656ab"
SCHEMA = "ariadna-e33-full-grid-screen-v1"
HISTORICAL_IDS = ("d0001-t0035", "d0004-t0000", "d0004-t0001", "d0004-t0006")
DEPARTURES, FLIGHT_TIMES = 44, 45
DAYS_S = 86400
Row = dict[str, Any]  # Decoded JSON candidate rows with scalar diagnostics.
GROUPS = (
    ("energy", "total_delta_v_m_s"),
    ("balanced_geometry", "max_plane_mismatch_deg"),
    ("lunar_departure", "departure_cross_plane_speed_m_s"),
    ("mars_arrival", "arrival_cross_plane_speed_m_s"),
)
HEURISTICS = (
    ("departure_plane_mismatch_deg", 10.0, False),
    ("arrival_plane_mismatch_deg", 10.0, False),
    ("ideal_dry_margin_kg", 200.0, True),
    ("total_delta_v_m_s", 4500.0, False),
    ("departure_burn_period_ratio", 0.4, False),
    ("arrival_burn_period_ratio", 0.15, False),
)
MAPS = (
    ("total_delta_v_m_s", "Total ideal delta-v", "km/s", 0.001),
    ("departure_plane_mismatch_deg", "Departure plane mismatch", "deg", 1.0),
    ("arrival_plane_mismatch_deg", "Arrival plane mismatch", "deg", 1.0),
    ("ideal_dry_margin_kg", "Ideal mass above dry mass", "kg", 1.0),
    ("max_plane_mismatch_deg", "Maximum plane mismatch", "deg", 1.0),
    ("worst_burn_period_ratio", "Maximum burn duration / orbital period", "%", 100.0),
)


def _screen_math(path: Path) -> dict[str, Any]:
    if sha256(path.read_bytes()).hexdigest() != MATH_SHA256:
        raise ValueError("ADR0426 screening source does not match the retained digest")
    return runpy.run_path(str(path))


def _id(departure: int, flight_time: int) -> str:
    return f"d{departure:04d}-t{flight_time:04d}"


def _indices(candidate_id: str) -> tuple[int, int]:
    return int(candidate_id[1:5]), int(candidate_id[7:11])


def _benefit_key(r: Row, field: str) -> tuple[float, float, str]:
    return r[field], r["total_delta_v_m_s"], r["candidate_id"]


def _add_metrics(
    raw: list[Row], source: dict[str, Any], prior: dict[str, Any]
) -> tuple[list[Row], float, float]:
    scenario = source["normalized_scenario"]
    model = source["provenance"]["transfer_model"]
    gm_m3_s2 = model["gravitational_parameters"]["values"]
    radii_m = model["reference_radii_m"]
    dep, arr = scenario["departure_orbit"], scenario["target_orbit"]
    dep_period_s = prior["_period_s"](dep, radii_m, gm_m3_s2)
    arr_period_s = prior["_period_s"](arr, radii_m, gm_m3_s2)
    dep_normal = prior["_normal"](dep["inclination_rad"], dep["raan_rad"])
    arr_normal = prior["_normal"](arr["inclination_rad"], arr["raan_rad"])
    vehicle = scenario["spacecraft"]
    initial_kg, dry_kg = vehicle["initial_mass_kg"], vehicle["dry_mass_kg"]
    ve_m_s = vehicle["isp_s"] * model["standard_gravity_m_s2"]
    thrust_n = vehicle["max_thrust_n"]
    enriched = []
    for row in raw:
        for field in (
            "departure_delta_v_m_s",
            "arrival_delta_v_m_s",
            "total_delta_v_m_s",
            "final_mass_kg",
        ):
            value = row[field]
            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
                or value <= 0.0
            ):
                raise ValueError(f"{row['candidate_id']}: invalid {field}")
        dep_v, arr_v = prior["_directions"](row)
        dep_angle_deg = prior["_plane_angle_deg"](dep_v, dep_normal)
        arr_angle_deg = prior["_plane_angle_deg"](arr_v, arr_normal)
        dep_exponent = -row["departure_delta_v_m_s"] / ve_m_s
        arr_exponent = -row["arrival_delta_v_m_s"] / ve_m_s
        middle_kg = initial_kg * math.exp(dep_exponent)
        dep_burn_s = -initial_kg * math.expm1(dep_exponent) * ve_m_s / thrust_n
        arr_burn_s = -middle_kg * math.expm1(arr_exponent) * ve_m_s / thrust_n
        dep_ratio, arr_ratio = dep_burn_s / dep_period_s, arr_burn_s / arr_period_s
        margin_kg = row["final_mass_kg"] - dry_kg
        if row["mass_feasible"] is not (margin_kg >= 0.0):
            raise ValueError(f"{row['candidate_id']}: inconsistent ideal mass flag")
        enriched.append(
            {
                **row,
                "departure_plane_mismatch_deg": dep_angle_deg,
                "arrival_plane_mismatch_deg": arr_angle_deg,
                "max_plane_mismatch_deg": max(dep_angle_deg, arr_angle_deg),
                "departure_cross_plane_speed_m_s": abs(
                    prior["_dot"](dep_v, dep_normal)
                ),
                "arrival_cross_plane_speed_m_s": abs(prior["_dot"](arr_v, arr_normal)),
                "departure_burn_duration_s": dep_burn_s,
                "arrival_burn_duration_s": arr_burn_s,
                "departure_burn_period_ratio": dep_ratio,
                "arrival_burn_period_ratio": arr_ratio,
                "worst_burn_period_ratio": max(dep_ratio, arr_ratio),
                "ideal_dry_margin_kg": margin_kg,
                "ideal_residual_delta_v_m_s": ve_m_s
                * math.log(row["final_mass_kg"] / dry_kg),
            }
        )
    return enriched, dep_period_s, arr_period_s


def _reserve_screen(
    rows: list[Row], reserve_kg: float, prior: dict[str, Any]
) -> dict[str, Any]:
    pool = [row for row in rows if row["ideal_dry_margin_kg"] >= reserve_kg]
    frontier = [r for r in pool if not any(prior["_dominates"](q, r) for q in pool)]
    passes = {
        field: {
            r["candidate_id"]
            for r in pool
            if (r[field] >= limit if lower_bound else r[field] <= limit)
        }
        for field, limit, lower_bound in HEURISTICS
    }
    top5 = {
        name: [
            row["candidate_id"]
            for row in sorted(pool, key=lambda row: _benefit_key(row, field))[:5]
        ]
        for name, field in GROUPS
    }
    return {
        "eligible_count": len(pool),
        "frontier": [r["candidate_id"] for r in frontier],
        "groups": {name: ids[0] if ids else None for name, ids in top5.items()},
        "group_top5": top5,
        "heuristic_pass_counts": {field: len(ids) for field, ids in passes.items()},
        "joint_goals": sorted(set.intersection(*passes.values())),
    }


def _neighbors(candidate_id: str, eligible: set[str]) -> int:
    d, t = _indices(candidate_id)
    return sum(
        _id(d + i, t + j) in eligible for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))
    )


def _recommend(reserve: dict[str, Any], rows: dict[str, Row]) -> dict[str, Any]:
    joint = set(reserve["joint_goals"])
    if joint:
        candidate_id = min(
            joint,
            key=lambda cid: (
                -_neighbors(cid, joint),
                *_benefit_key(rows[cid], "max_plane_mismatch_deg"),
            ),
        )
        return {
            "candidate_id": candidate_id,
            "reason": "joint-goals-with-grid-support",
            "adjacent_joint_goal_cells": _neighbors(candidate_id, joint),
        }
    candidate_id = reserve["groups"]["balanced_geometry"]
    return {
        "candidate_id": candidate_id,
        "reason": (
            "smallest-maximum-plane-angle-with-reserve"
            if candidate_id is not None
            else "no-reserve-candidate"
        ),
        "adjacent_joint_goal_cells": 0,
    }


def _shortlist(
    recommendation: dict[str, Any],
    reserve: dict[str, Any],
    rows: dict[str, Row],
    prior: dict[str, Any],
) -> list[str]:
    picks = list(HISTORICAL_IDS)
    for cid in (
        recommendation["candidate_id"],
        *(reserve["groups"][name] for name, _ in GROUPS),
    ):
        if cid is not None and cid not in picks:
            picks.append(cid)
    remaining = set(reserve["frontier"]) - set(picks)
    while len(picks) < 10 and remaining:
        departure_dates = {rows[cid]["departure_epoch_tdb_s"] for cid in picks}
        cid = min(
            remaining,
            key=lambda cid: (
                rows[cid]["departure_epoch_tdb_s"] in departure_dates,
                -min(prior["_distance_rad"](rows[cid], rows[ref]) for ref in picks),
                rows[cid]["total_delta_v_m_s"],
                cid,
            ),
        )
        picks.append(cid)
        remaining.remove(cid)
    return picks


def build_report(
    raw_grid: bytes, raw_archive: bytes, prior: dict[str, Any]
) -> dict[str, Any]:
    """Screen the unchanged 44 x 45 ideal grid and retain all diagnostics."""
    if sha256(raw_archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("ADR0119 archive SHA-256 does not match the pinned evidence")
    source = json.loads(raw_archive)
    grid = json.loads(raw_grid)
    if (
        grid.get("schema") != "ariadna-e33-full-grid-v1"
        or grid.get("archive_sha256") != ARCHIVE_SHA256
        or grid.get("status") != "passed"
        or type(grid.get("search_attempts")) is not int
        or grid["search_attempts"] != 1
    ):
        raise ValueError("expected one successful authenticated M2 grid collection")
    source_a, source_b = (run["search"] for run in source["runs"])
    if source_a != source_b or source["reserve_kg"] != 50:
        raise ValueError("archived M2 search or reserve is inconsistent")
    raw = sorted(grid["rows"], key=lambda r: r["candidate_id"])
    if [r["candidate_id"] for r in raw] != [
        _id(d, t) for d in range(DEPARTURES) for t in range(FLIGHT_TIMES)
    ]:
        raise ValueError("expected every grid cell once, with its stable candidate ID")
    raw_by_id = {r["candidate_id"]: r for r in raw}
    archived_front = source_a["pareto_front"]
    if len(archived_front) != 16 or any(
        raw_by_id[r["candidate_id"]] != r for r in archived_front
    ):
        raise ValueError("computed grid does not match the 16 archived Pareto rows")
    rows, dep_period_s, arr_period_s = _add_metrics(raw, source, prior)
    by_id = {r["candidate_id"]: r for r in rows}
    reserve_screens = {
        "0kg": _reserve_screen(rows, 0, prior),
        "50kg": _reserve_screen(rows, 50, prior),
    }
    if reserve_screens["0kg"]["eligible_count"] != 256:
        raise ValueError(
            "computed grid does not match the archive's 256 mass-feasible rows"
        )
    recommendation = _recommend(reserve_screens["50kg"], by_id)
    return {
        "schema": SCHEMA,
        "scope": "full-grid-ideal-only",
        "physical_validation": False,
        "source_sha256": ARCHIVE_SHA256,
        "raw_grid_sha256": sha256(raw_grid).hexdigest(),
        "metric_source_sha256": MATH_SHA256,
        "inventory": {
            "departure_count": DEPARTURES,
            "flight_time_count": FLIGHT_TIMES,
            "solved": len(rows),
            "mass_feasible": 256,
            "archived_pareto": 16,
        },
        "departure_period_s": dep_period_s,
        "arrival_period_s": arr_period_s,
        "rows": rows,
        "reserve_screens": reserve_screens,
        "recommendation": recommendation,
        "historical_ids": list(HISTORICAL_IDS),
        "shortlist": _shortlist(recommendation, reserve_screens["50kg"], by_id, prior),
    }


def _color(fraction: float) -> str:
    # Sequential blue lightness scale: direct monotonic low-to-high legend.
    low, high = (234, 247, 251), (3, 41, 96)
    return "#{:02x}{:02x}{:02x}".format(
        *(round(a + fraction * (b - a)) for a, b in zip(low, high, strict=True))
    )


def render_map(
    report: dict[str, Any], field: str, title: str, unit: str, scale: float
) -> str:
    """Render one self-contained map, with date across and flight days upwards."""
    rows = report["rows"]
    values = [r[field] * scale for r in rows]
    low, high = min(values), max(values)
    left, top, cell_w, cell_h = 90, 65, 16, 10
    plot_w, plot_h = DEPARTURES * cell_w, FLIGHT_TIMES * cell_h
    axis_y = top + plot_h
    legend_x = left + plot_w + 23
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1030" height="615" '
        'viewBox="0 0 1030 615" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)} ({escape(unit)})</title>',
        '<desc id="description">44 departure dates and 45 ideal flight durations. '
        "Numbered cells and the legend identify the comparison shortlist.</desc>",
        '<rect width="1030" height="615" fill="white"/>',
        '<g font-family="system-ui,sans-serif" fill="#19273c" font-size="12">',
        f'<text x="{left}" y="29" font-size="21" font-weight="700">'
        f"{escape(title)} ({escape(unit)})</text>",
        f'<text x="{left}" y="50" fill="#526175">M2 ideal grid · 1,980 cells · '
        "not a physical trajectory result</text>",
    ]
    for row, value in zip(rows, values, strict=True):
        d, t = _indices(row["candidate_id"])
        x, y = left + d * cell_w, axis_y - (t + 1) * cell_h
        color = _color((value - low) / (high - low) if high != low else 0.5)
        parts.append(
            f'<rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" '
            f'fill="{color}" data-candidate="{row["candidate_id"]}">'
            f"<title>{row['candidate_id']} · {value:.5g} {escape(unit)}</title></rect>"
        )
    parts.append(
        f'<rect x="{left}" y="{top}" width="{plot_w}" height="{plot_h}" '
        'fill="none" stroke="#526175"/>'
    )
    for d in (*range(0, DEPARTURES - 2, 7), DEPARTURES - 1):
        x = left + d * cell_w + cell_w / 2
        utc = escape(rows[d * FLIGHT_TIMES]["departure_epoch_utc"][:10])
        parts.append(
            f'<text x="{x}" y="{axis_y + 21}" text-anchor="middle">{utc}</text>'
        )
    for t in sorted({*range(0, FLIGHT_TIMES, 8), FLIGHT_TIMES - 1}):
        days = rows[t]["flight_time_s"] / DAYS_S
        y = axis_y - t * cell_h - cell_h / 2 + 4
        parts.append(f'<text x="{left - 7}" y="{y}" text-anchor="end">{days:g}</text>')
    parts.extend(
        [
            f'<text x="{left + plot_w / 2}" y="{axis_y + 50}" text-anchor="middle">'
            "Departure date (UTC)</text>",
            f'<text transform="translate(21,{top + plot_h / 2}) rotate(-90)" '
            'text-anchor="middle">Flight duration (days)</text>',
            f'<text x="{legend_x}" y="{top + 9}" font-weight="700">Map scale</text>',
        ]
    )
    for n in range(32):
        parts.append(
            f'<rect x="{legend_x + n * 5}" y="{top + 18}" width="5" height="12" '
            f'fill="{_color(n / 31)}"/>'
        )
    parts.extend(
        [
            f'<text x="{legend_x}" y="{top + 47}">{low:.5g}</text>',
            f'<text x="{legend_x + 160}" y="{top + 47}" text-anchor="end">{high:.5g}</text>',
            f'<text x="{legend_x}" y="{top + 78}" font-weight="700">Comparison set</text>',
        ]
    )
    rec = report["recommendation"]["candidate_id"]
    for n, cid in enumerate(report["shortlist"], start=1):
        d, t = _indices(cid)
        x, y = left + (d + 0.5) * cell_w, axis_y - (t + 0.5) * cell_h
        color = "#ae2100" if cid == rec else "#202432"
        parts.append(
            f'<text x="{x}" y="{y + 3}" text-anchor="middle" font-size="9" '
            f'font-weight="700" fill="{color}" stroke="#fff" stroke-width="1.8" '
            f'paint-order="stroke" data-marker="{cid}">{n}</text>'
        )
        mark = (
            " (suggested)"
            if cid == rec
            else (" (prior)" if cid in HISTORICAL_IDS else "")
        )
        parts.append(
            f'<text x="{legend_x}" y="{top + 78 + n * 21}" fill="{color}">'
            f"{n}. {cid}{mark}</text>"
        )
    return "\n".join([*parts, "</g>", "</svg>", ""])


def main(argv: list[str] | None = None) -> int:
    """Build fresh results from frozen files without loading SPICE."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--maps", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        prior = _screen_math(Path(__file__).resolve().parents[1] / "0426" / "screen.py")
        report = build_report(args.grid.read_bytes(), args.archive.read_bytes(), prior)
        payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        maps = [
            (field, render_map(report, field, title, unit, scale))
            for field, title, unit, scale in MAPS
        ]
        if args.report.exists():
            raise FileExistsError(f"existing report: {args.report}")
        args.maps.mkdir(exist_ok=False)
        with args.report.open("x", encoding="utf-8") as handle:
            handle.write(payload)
        for field, svg in maps:
            with (args.maps / f"{field}.svg").open("x", encoding="utf-8") as handle:
                handle.write(svg)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
