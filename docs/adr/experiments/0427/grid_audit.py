"""Audit the E33 full M2 grid and offline screen without native or producer imports."""

from __future__ import annotations

import argparse
from datetime import datetime
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from typing import Any
from xml.etree import ElementTree

_ARCHIVE_SHA256 = "3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0"
_SCHEMA = "ariadna-e33-full-grid-screen-v1"
_GRID_SCHEMA = "ariadna-e33-full-grid-v1"
_PROXY_SOURCE_SHA256 = (
    "74e63f9850ed8b7313989ebf7a403db9e3edb4461fe2e878ae0a8ab51cc656ab"
)
_HISTORY = ("d0001-t0035", "d0004-t0000", "d0004-t0001", "d0004-t0006")
_COUNTS = dict(
    evaluated_candidates=1980,
    solved_candidates=1980,
    failed_candidates=0,
    mass_feasible_candidates=256,
)
_D3 = tuple[Decimal, Decimal, Decimal]
_F3 = tuple[float, float, float]
_DIRECTIONS = tuple[_F3, _F3]
_PI = Decimal("3.1415926535897932384626433832795028841971693993751058209749445923")
_GOALS = {
    "departure_plane_mismatch_deg": (10.0, False),
    "arrival_plane_mismatch_deg": (10.0, False),
    "ideal_dry_margin_kg": (200.0, True),
    "total_delta_v_m_s": (4500.0, False),
    "departure_burn_period_ratio": (0.40, False),
    "arrival_burn_period_ratio": (0.15, False),
}
_GROUPS = {
    "energy": "total_delta_v_m_s",
    "balanced_geometry": "max_plane_mismatch_deg",
    "lunar_departure": "departure_cross_plane_speed_m_s",
    "mars_arrival": "arrival_cross_plane_speed_m_s",
}
_AXES = (
    "total_delta_v_m_s",
    "departure_plane_mismatch_deg",
    "arrival_plane_mismatch_deg",
    "worst_burn_period_ratio",
)
_MAPS = {
    "total_delta_v_m_s": ("km/s", 0.001),
    "departure_plane_mismatch_deg": ("deg", 1.0),
    "arrival_plane_mismatch_deg": ("deg", 1.0),
    "ideal_dry_margin_kg": ("kg", 1.0),
    "max_plane_mismatch_deg": ("deg", 1.0),
    "worst_burn_period_ratio": ("%", 100.0),
}
_SVG_NS = {"svg": "http://www.w3.org/2000/svg"}
_LIMIT_BYTES = 16 * 1024 * 1024
_EPOCH_TOLERANCE_S = 1e-6
_UTC_LABEL_TOLERANCE_S = 1e-3
_DV_TOLERANCE_M_S = 1e-9
_MASS_TOLERANCE_KG = 1e-9
_TOLERANCES = {
    "departure_plane_mismatch_deg": 1e-10,
    "arrival_plane_mismatch_deg": 1e-10,
    "max_plane_mismatch_deg": 1e-10,
    "departure_cross_plane_speed_m_s": 1e-9,
    "arrival_cross_plane_speed_m_s": 1e-9,
    "departure_burn_duration_s": 1e-8,
    "arrival_burn_duration_s": 1e-8,
    "departure_burn_period_ratio": 1e-11,
    "arrival_burn_period_ratio": 1e-11,
    "worst_burn_period_ratio": 1e-11,
    "departure_period_s": 1e-8,
    "arrival_period_s": 1e-8,
    "ideal_residual_delta_v_m_s": 1e-9,
    "ideal_dry_margin_kg": _MASS_TOLERANCE_KG,
}


class AuditError(ValueError):
    """The full grid or screen cannot be reconciled with the frozen inputs."""


def _check(condition: bool, diagnostic: str) -> None:
    if not condition:
        raise AuditError(diagnostic)


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    decoded: dict[str, Any] = {}
    for key, value in pairs:
        _check(key not in decoded, f"duplicate JSON key {key}")
        decoded[key] = value
    return decoded


def _invalid_constant(value: str) -> None:
    raise AuditError(f"invalid JSON constant {value}")


def _decode(raw: bytes) -> dict[str, Any]:
    _check(len(raw) <= _LIMIT_BYTES, "input exceeds the audit size limit")
    value = json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid_constant)
    _check(isinstance(value, dict), "expected a JSON object")
    return value


def _encoding(value: object) -> str:
    """Compare binary64 JSON round trips, including -0.0, and strict JSON types."""
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _read(path: Path) -> bytes:
    with path.open("rb") as stream:
        return stream.read(_LIMIT_BYTES + 1)


def _decimal(value: Any) -> Decimal:
    _check(type(value) in (float, int) and math.isfinite(value), "non-finite operand")
    return Decimal(value)


def _vector(values: list[float]) -> _D3:
    x, y, z = (_decimal(value) for value in values)
    return x, y, z


def _dot(left: _D3, right: _D3) -> Decimal:
    return sum((a * b for a, b in zip(left, right, strict=True)), Decimal(0))


def _orbit_basis(orbit: dict[str, Any]) -> tuple[_D3, _D3, _D3]:
    # Rotate into the line of nodes, in-plane transverse direction and pole.
    i, node = orbit["inclination_rad"], orbit["raan_rad"]
    c, s = _decimal(math.cos(node)), _decimal(math.sin(node))
    ci, si = _decimal(math.cos(i)), _decimal(math.sin(i))
    return (c, s, Decimal(0)), (-s * ci, c * ci, si), (s * si, -c * si, ci)


def _geometry(vector: _D3, basis: tuple[_D3, _D3, _D3]) -> tuple[Decimal, float, _F3]:
    nodeward, transverse, poleward = (_dot(vector, axis) for axis in basis)
    speed = _dot(vector, vector).sqrt()
    _check(speed > 0, "zero excess-velocity direction")
    x, y, z = (float(component / speed) for component in vector)
    tangent = (nodeward**2 + transverse**2).sqrt()
    angle = math.degrees(math.atan2(float(abs(poleward)), float(tangent)))
    return abs(poleward), angle, (x, y, z)


def _orbit_terms(
    orbit: dict[str, Any], radii: dict[str, float], gms: dict[str, float]
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    body = orbit["central_body"]
    radius = _decimal(radii[body])
    periapsis = radius + _decimal(orbit["periapsis_altitude_m"])
    a = (periapsis + radius + _decimal(orbit["apoapsis_altitude_m"])) / 2
    mu = _decimal(gms[body])
    return periapsis, a, mu, 2 * _PI * (a**3 / mu).sqrt()


def _patched_conic_impulse(
    vector: _D3, periapsis: Decimal, semimajor: Decimal, mu: Decimal
) -> Decimal:
    # Vis-viva for both the hyperbola and parking/capture ellipse.
    escape_sq = 2 * mu / periapsis
    return abs(
        (_dot(vector, vector) + escape_sq).sqrt() - (escape_sq - mu / semimajor).sqrt()
    )


def _agrees(observed: Any, expected: float, tolerance: float, field: str) -> None:
    _check(
        type(observed) in (float, int)
        and math.isfinite(observed)
        and abs(observed - expected) <= tolerance,
        f"metric mismatch for {field}: {observed!r} vs {expected:.16g}",
    )


def _classic_front(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Sorted sweep: a candidate advances only the running propellant minimum.
    front = []
    best = math.inf
    for row in sorted(
        rows,
        key=lambda obj: (
            obj["flight_time_s"],
            obj["propellant_mass_kg"],
            obj["candidate_id"],
        ),
    ):
        propellant = row["propellant_mass_kg"]
        if propellant < best:
            front.append(row)
            best = propellant
    return front


def _grid_ids(departures: int, flights: int) -> list[str]:
    return [
        f"d{dep:04d}-t{flight:04d}"
        for dep in range(departures)
        for flight in range(flights)
    ]


def _utc(value: str) -> datetime:
    _check(isinstance(value, str) and value.endswith("Z"), "expected UTC timestamp")
    return datetime.fromisoformat(value)


def _verify_grid(
    rows: list[dict[str, Any]], search: dict[str, Any], row_fields: set[str]
) -> None:
    _check(isinstance(rows, list) and len(rows) == 1980, "grid row count is not 1980")
    _check(
        [r["candidate_id"] for r in rows] == _grid_ids(44, 45),
        "incorrect grid coverage/order",
    )
    start_dep = _decimal(rows[0]["departure_epoch_tdb_s"])
    end_dep = _decimal(rows[-1]["departure_epoch_tdb_s"])
    time_min = _decimal(search["time_of_flight_min_s"])
    time_max = _decimal(search["time_of_flight_max_s"])
    _check(end_dep > start_dep and time_max > time_min > 0, "non-increasing axes")
    for row, name in (
        (rows[0], "departure_start_utc"),
        (rows[-1], "departure_end_utc"),
    ):
        gap_s = (_utc(row["departure_epoch_utc"]) - _utc(search[name])).total_seconds()
        _agrees(gap_s, 0.0, _UTC_LABEL_TOLERANCE_S, f"UTC endpoint {name}")
    for index, row in enumerate(rows):
        identifier = row["candidate_id"]
        _check(set(row) == row_fields, f"unexpected or missing fields in {identifier}")
        dep_index, tof_index = divmod(index, 45)
        departure_axis = rows[dep_index * 45]
        tof_axis = rows[tof_index]
        dep_fraction, tof_fraction = Decimal(dep_index) / 43, Decimal(tof_index) / 44
        departure = start_dep * (1 - dep_fraction) + end_dep * dep_fraction
        tof = time_min * (1 - tof_fraction) + time_max * tof_fraction
        _check(
            _encoding(row["departure_epoch_tdb_s"])
            == _encoding(departure_axis["departure_epoch_tdb_s"])
            and row["departure_epoch_utc"] == departure_axis["departure_epoch_utc"]
            and _encoding(row["flight_time_s"]) == _encoding(tof_axis["flight_time_s"]),
            f"inconsistent axes for {identifier}",
        )
        _agrees(
            row["departure_epoch_tdb_s"],
            float(departure),
            _EPOCH_TOLERANCE_S,
            identifier,
        )
        _agrees(row["flight_time_s"], float(tof), _EPOCH_TOLERANCE_S, identifier)
        _agrees(
            row["arrival_epoch_tdb_s"],
            row["departure_epoch_tdb_s"] + row["flight_time_s"],
            0.0,
            f"{identifier} arrival epoch",
        )
        _check(
            _utc(row["arrival_epoch_utc"]) > _utc(row["departure_epoch_utc"]),
            f"non-increasing UTC epochs for {identifier}",
        )


def _metrics(
    rows: list[dict[str, Any]], scenario: dict[str, Any], model: dict[str, Any]
) -> tuple[dict[str, dict[str, float]], dict[str, _DIRECTIONS], tuple[float, float]]:
    craft = scenario["spacecraft"]
    initial_mass = _decimal(craft["initial_mass_kg"])
    dry_mass = _decimal(craft["dry_mass_kg"])
    ve = _decimal(craft["isp_s"]) * _decimal(model["standard_gravity_m_s2"])
    thrust = _decimal(craft["max_thrust_n"])
    radii, gms = model["reference_radii_m"], model["gravitational_parameters"]["values"]
    orbits = [scenario["departure_orbit"], scenario["target_orbit"]]
    bases = [_orbit_basis(orbit) for orbit in orbits]
    left, right = [_orbit_terms(orbit, radii, gms) for orbit in orbits]
    all_metrics: dict[str, dict[str, float]] = {}
    directions: dict[str, _DIRECTIONS] = {}
    for row in rows:
        key = row["candidate_id"]
        departure = _vector(row["departure_v_infinity_m_s"])
        arrival = _vector(row["arrival_v_infinity_m_s"])
        dep_dv = _decimal(row["departure_delta_v_m_s"])
        arr_dv = _decimal(row["arrival_delta_v_m_s"])
        _agrees(
            float(dep_dv),
            float(_patched_conic_impulse(departure, *left[:3])),
            _DV_TOLERANCE_M_S,
            f"{key} departure impulse",
        )
        _agrees(
            float(arr_dv),
            float(_patched_conic_impulse(arrival, *right[:3])),
            _DV_TOLERANCE_M_S,
            f"{key} arrival impulse",
        )
        _agrees(
            row["total_delta_v_m_s"],
            float(dep_dv + arr_dv),
            _DV_TOLERANCE_M_S,
            f"{key} total impulse",
        )
        after_dep = initial_mass * (-dep_dv / ve).exp()
        final = initial_mass * (-(dep_dv + arr_dv) / ve).exp()
        _agrees(
            row["final_mass_kg"], float(final), _MASS_TOLERANCE_KG, f"{key} final mass"
        )
        _agrees(
            row["propellant_mass_kg"],
            float(initial_mass - final),
            _MASS_TOLERANCE_KG,
            f"{key} propellant",
        )
        _check(
            row["mass_feasible"] is (final >= dry_mass),
            f"{key} mass feasibility mismatch",
        )
        dep_cross, dep_angle, dep_direction = _geometry(departure, bases[0])
        arr_cross, arr_angle, arr_direction = _geometry(arrival, bases[1])
        dep_duration = (initial_mass - after_dep) / (thrust / ve)
        arr_duration = (after_dep - final) / (thrust / ve)
        dep_ratio, arr_ratio = dep_duration / left[3], arr_duration / right[3]
        all_metrics[key] = {
            "total_delta_v_m_s": row["total_delta_v_m_s"],
            "departure_plane_mismatch_deg": dep_angle,
            "arrival_plane_mismatch_deg": arr_angle,
            "max_plane_mismatch_deg": max(dep_angle, arr_angle),
            "departure_cross_plane_speed_m_s": float(dep_cross),
            "arrival_cross_plane_speed_m_s": float(arr_cross),
            "departure_burn_duration_s": float(dep_duration),
            "arrival_burn_duration_s": float(arr_duration),
            "departure_burn_period_ratio": float(dep_ratio),
            "arrival_burn_period_ratio": float(arr_ratio),
            "worst_burn_period_ratio": float(max(dep_ratio, arr_ratio)),
            "ideal_residual_delta_v_m_s": float(ve * (final / dry_mass).ln()),
            "ideal_dry_margin_kg": float(final - dry_mass),
        }
        directions[key] = dep_direction, arr_direction
    return all_metrics, directions, (float(left[3]), float(right[3]))


def _reserve_record(
    values: dict[str, dict[str, float]], reserve_kg: float
) -> dict[str, Any]:
    eligible = {
        key: m for key, m in values.items() if m["ideal_dry_margin_kg"] >= reserve_kg
    }
    # Independent sweep in lexicographic 4D order. An earlier tuple is
    # either identical or weakly smaller in the first non-equal coordinate.
    points = {key: tuple(m[field] for field in _AXES) for key, m in eligible.items()}
    survivors: dict[str, tuple[float, ...]] = {}
    for key in sorted(points, key=points.__getitem__):
        point = points[key]
        if not any(
            old != point and all(a <= b for a, b in zip(old, point, strict=True))
            for old in survivors.values()
        ):
            survivors[key] = point

    predicates = {}
    for field, (bound, lower) in _GOALS.items():
        predicates[field] = (
            {key for key, row in eligible.items() if row[field] >= bound}
            if lower
            else {key for key, row in eligible.items() if row[field] <= bound}
        )
    top = {
        group: sorted(
            eligible,
            key=lambda a: (eligible[a][field], eligible[a]["total_delta_v_m_s"], a),
        )[:5]
        for group, field in _GROUPS.items()
    }
    return {
        "eligible_count": len(eligible),
        "frontier": sorted(survivors),
        "groups": {
            group: leaders[0] if leaders else None for group, leaders in top.items()
        },
        "group_top5": top,
        "heuristic_pass_counts": {
            field: len(keys) for field, keys in predicates.items()
        },
        "joint_goals": sorted(set.intersection(*predicates.values())),
    }


def _coord(candidate_id: str) -> tuple[int, int]:
    departure, duration = candidate_id.split("-")
    return int(departure[1:]), int(duration[1:])


def _distance(left: _DIRECTIONS, right: _DIRECTIONS) -> float:
    # Chord distance is monotone in the angular separation between unit
    # vectors, so max/min order is preserved without the producer's angle.
    return max(math.dist(a, b) for a, b in zip(left, right, strict=True))


def _choices(
    reserve: dict[str, Any],
    values: dict[str, dict[str, float]],
    directions: dict[str, _DIRECTIONS],
) -> tuple[dict[str, Any], list[str]]:
    joint = reserve["joint_goals"]
    neighbors: dict[str, int] = {}
    for candidate in joint:
        x, y = _coord(candidate)
        neighbors[candidate] = sum(
            abs(x - a) + abs(y - b) == 1 for a, b in map(_coord, joint)
        )
    if joint:
        candidate = min(
            joint,
            key=lambda cid: (
                -neighbors[cid],
                values[cid]["max_plane_mismatch_deg"],
                values[cid]["total_delta_v_m_s"],
                cid,
            ),
        )
        reason = "joint-goals-with-grid-support"
    else:
        candidate = reserve["groups"]["balanced_geometry"]
        reason = (
            "smallest-maximum-plane-angle-with-reserve"
            if candidate
            else "no-reserve-candidate"
        )
    recommendation = {
        "candidate_id": candidate,
        "reason": reason,
        "adjacent_joint_goal_cells": neighbors.get(candidate, 0),
    }
    picks = list(
        dict.fromkeys(
            [
                *_HISTORY,
                *([candidate] if candidate else []),
                *(value for value in reserve["groups"].values() if value is not None),
            ]
        )
    )
    while len(picks) < 10:
        remaining = set(reserve["frontier"]) - set(picks)
        if not remaining:
            break
        dates = {_coord(key)[0] for key in picks}
        unused = {key for key in remaining if _coord(key)[0] not in dates}
        picks.append(
            min(
                unused or remaining,
                key=lambda key: (
                    -min(
                        _distance(directions[key], directions[prev]) for prev in picks
                    ),
                    values[key]["total_delta_v_m_s"],
                    key,
                ),
            )
        )
    return recommendation, picks


def _without_kernel_paths(manifest: dict[str, Any]) -> dict[str, Any]:
    spice = manifest["spice"]
    return {
        **manifest,
        "spice": {
            **spice,
            "kernels": [
                {field: value for field, value in item.items() if field != "source"}
                for item in spice["kernels"]
            ],
        },
    }


def audit(archive_raw: bytes, grid_raw: bytes, report_raw: bytes) -> dict[str, Any]:
    """Independently verify M2 parity and recalculate every screening decision."""
    archive_sha, grid_sha = (
        sha256(archive_raw).hexdigest(),
        sha256(grid_raw).hexdigest(),
    )
    _check(archive_sha == _ARCHIVE_SHA256, "immutable ADR0119 digest mismatch")
    archive, grid, report = map(_decode, (archive_raw, grid_raw, report_raw))
    _check(
        grid.get("schema") == _GRID_SCHEMA
        and grid.get("status") == "passed"
        and type(grid.get("search_attempts")) is int
        and grid["search_attempts"] == 1
        and grid.get("archive_sha256") == archive_sha,
        "grid does not record passed parity against ADR0119",
    )
    _check(
        report.get("schema") == _SCHEMA
        and report.get("scope") == "full-grid-ideal-only"
        and report.get("physical_validation") is False
        and report.get("raw_grid_sha256") == grid_sha
        and report.get("source_sha256") == archive_sha
        and report.get("metric_source_sha256") == _PROXY_SOURCE_SHA256,
        "unexpected screen scope, schema or input digests",
    )
    first, second = archive["runs"]
    search = first["search"]
    _check(
        _encoding(search) == _encoding(second["search"]) == _encoding(grid["search"]),
        "legacy public search does not replay both archived searches exactly",
    )
    for field, count in _COUNTS.items():
        _check(
            type(search[field]) is int and search[field] == count, f"invalid {field}"
        )

    historical_provenance = archive["provenance"]
    provenance = grid["provenance"]
    for field in ("normalized_scenario", "transfer_model", "versions"):
        _check(
            _encoding(provenance[field]) == _encoding(historical_provenance[field]),
            f"replayed {field} differs from ADR0119",
        )
    _check(
        _encoding(_without_kernel_paths(provenance["manifest"]))
        == _encoding(_without_kernel_paths(historical_provenance["manifest"])),
        "scenario fingerprint, versions, reference conventions or ordered kernels differ",
    )
    classic = search["pareto_front"]
    rows = grid["rows"]
    _check(len(classic) == 16, "historical Pareto count changed")
    scenario = archive["normalized_scenario"]
    model = historical_provenance["transfer_model"]
    with localcontext() as ctx:
        ctx.prec = 60
        _verify_grid(rows, scenario["search"], set(classic[0]))
        _check(
            _encoding(_classic_front(rows)) == _encoding(classic),
            "all-row recomputation disagrees with archived 16 Pareto rows",
        )
        values, directions, periods = _metrics(rows, scenario, model)

    period_fields = ("departure_period_s", "arrival_period_s")
    for field, value in zip(period_fields, periods, strict=True):
        _agrees(report[field], value, _TOLERANCES[field], field)
    measured = report["rows"]
    _check(
        [row["candidate_id"] for row in measured] == list(values),
        "report row coverage/order differs from the verified grid",
    )
    for row, output in zip(rows, measured, strict=True):
        name = row["candidate_id"]
        _check(
            _encoding({field: output[field] for field in row}) == _encoding(row),
            f"raw operands changed in the screen row {name}",
        )
        for field, value in values[name].items():
            _agrees(
                output[field], value, _TOLERANCES.get(field, 0.0), f"{name} {field}"
            )

    reserves = {
        "0kg": _reserve_record(values, 0.0),
        "50kg": _reserve_record(values, archive["reserve_kg"]),
    }
    _check(
        reserves["0kg"]["eligible_count"] == 256,
        "independent mass-feasible count changed",
    )
    _check(
        _encoding(report["reserve_screens"]) == _encoding(reserves),
        "reserve sensitivity, augmented fronts, group winners or goal counts disagree",
    )
    suggestion, shortlist = _choices(reserves["50kg"], values, directions)
    _check(
        _encoding(report["recommendation"]) == _encoding(suggestion)
        and _encoding(report["shortlist"]) == _encoding(shortlist)
        and _encoding(report["historical_ids"]) == _encoding(list(_HISTORY)),
        "shortlist/history/recommendation mismatch",
    )
    inventory = {
        "departure_count": 44,
        "flight_time_count": 45,
        "solved": 1980,
        "mass_feasible": 256,
        "archived_pareto": 16,
    }
    _check(
        _encoding(report["inventory"]) == _encoding(inventory),
        "report inventory mismatch",
    )
    return {
        "schema": "ariadna-e33-full-grid-audit-v1",
        "status": "verified",
        "source_sha256": archive_sha,
        "raw_grid_sha256": grid_sha,
        "report_sha256": sha256(report_raw).hexdigest(),
        "inventory": inventory,
        "legacy_pareto_ids": [row["candidate_id"] for row in classic],
        "reserve_screens": reserves,
        "recommendation": suggestion,
        "shortlist": shortlist,
        "physical_transfer_qualified": False,
        "epoch_absolute_tolerance_s": _EPOCH_TOLERANCE_S,
        "utc_endpoint_label_tolerance_s": _UTC_LABEL_TOLERANCE_S,
        "patched_conic_absolute_tolerance_m_s": _DV_TOLERANCE_M_S,
        "mass_absolute_tolerance_kg": _MASS_TOLERANCE_KG,
        "absolute_metric_tolerances": _TOLERANCES,
    }


def _audit_maps(
    folder: Path, rows: list[dict[str, Any]], shortlist: list[str]
) -> dict[str, str]:
    filenames = {f"{field}.svg" for field in _MAPS}
    _check({p.name for p in folder.iterdir()} == filenames, "incorrect SVG set")
    digests = {}
    locations = None
    ids = [row["candidate_id"] for row in rows]
    for field, (unit, scale) in _MAPS.items():
        name = f"{field}.svg"
        raw = _read(folder / name)
        _check(len(raw) <= _LIMIT_BYTES, f"{name}: SVG size limit exceeded")
        root = ElementTree.fromstring(raw)
        cells = root.findall(".//svg:rect[@data-candidate]", _SVG_NS)
        _check(
            [cell.get("data-candidate") for cell in cells] == ids,
            f"{name}: cell order/coverage",
        )
        markers = root.findall(".//svg:text[@data-marker]", _SVG_NS)
        _check(
            [x.get("data-marker") for x in markers] == shortlist
            and [x.text for x in markers]
            == list(map(str, range(1, len(shortlist) + 1))),
            f"{name}: marker order/coverage",
        )
        labels = {e.text for e in root.findall(".//svg:text", _SVG_NS)}
        _check(
            {"Departure date (UTC)", "Flight duration (days)"} <= labels
            and {
                rows[0]["departure_epoch_utc"][:10],
                rows[-1]["departure_epoch_utc"][:10],
            }
            <= labels
            and {f"{rows[i]['flight_time_s'] / 86400:g}" for i in (0, 44)} <= labels,
            f"{name}: axes or endpoint ticks absent",
        )
        xy = []
        for cell, row in zip(cells, rows, strict=True):
            cid = row["candidate_id"]
            label = cell.findtext("svg:title", default="", namespaces=_SVG_NS)
            _check(
                label == f"{cid} · {row[field] * scale:.5g} {unit}",
                f"{name}: {cid} tooltip",
            )
            xy.append((float(cell.attrib["x"]), float(cell.attrib["y"])))
        _check(
            len(set(xy)) == len(xy)
            and all(math.isfinite(a) for p in xy for a in p)
            and all(a[0] < b[0] for a, b in zip(xy[::45], xy[45::45], strict=False))
            and all(a[1] > b[1] for a, b in zip(xy[:44], xy[1:45], strict=True)),
            f"{name}: departure/flight axes misoriented or overlapping",
        )
        _check(
            locations is None or xy == locations,
            f"{name}: mismatched window coordinates",
        )
        locations = xy
        digests[name] = sha256(raw).hexdigest()
    return digests


def main(argv: list[str] | None = None) -> int:
    """Verify fresh evidence and write a separate no-overwrite audit receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--grid", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--maps", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report_raw = _read(args.report)
        receipt = audit(_read(args.archive), _read(args.grid), report_raw)
        receipt["map_sha256"] = _audit_maps(
            args.maps, _decode(report_raw)["rows"], receipt["shortlist"]
        )
        body = json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n"
        with args.receipt.open("x", encoding="utf-8") as output:
            output.write(body)
    except (
        OSError,
        ValueError,
        ArithmeticError,
        TypeError,
        KeyError,
        ElementTree.ParseError,
    ) as exc:
        print(f"audit refused: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
