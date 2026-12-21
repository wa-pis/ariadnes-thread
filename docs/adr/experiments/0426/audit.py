"""Independently verify one E33 report against the immutable ADR0119 archive."""

from __future__ import annotations

import argparse
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from typing import Any

_ARCHIVE_SHA256 = "3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0"
_CONTROL = "d0001-t0035"
_REPORT_SCHEMA = "ariadna-e33-m2-screen-v1"
_PI = Decimal("3.1415926535897932384626433832795028841971693993751058209749445923")
_LIMIT_BYTES = 1024 * 1024
_OBJECTIVES = (
    "total_delta_v_m_s",
    "departure_plane_mismatch_deg",
    "arrival_plane_mismatch_deg",
    "worst_burn_period_ratio",
)
_TOLERANCES = {
    "departure_plane_mismatch_deg": 1e-10,
    "arrival_plane_mismatch_deg": 1e-10,
    "departure_burn_duration_s": 1e-8,
    "arrival_burn_duration_s": 1e-8,
    "departure_burn_period_ratio": 1e-11,
    "arrival_burn_period_ratio": 1e-11,
    "worst_burn_period_ratio": 1e-11,
    "departure_period_s": 1e-8,
    "arrival_period_s": 1e-8,
    "ideal_dry_margin_kg": 1e-9,
}
_D3 = tuple[Decimal, Decimal, Decimal]


class AuditError(ValueError):
    """The reported screen cannot be reconciled with its retained input."""


def _check(condition: bool, diagnostic: str) -> None:
    if not condition:
        raise AuditError(diagnostic)


def _unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        _check(key not in result, f"duplicate JSON key {key}")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise AuditError(f"invalid JSON constant {value}")


def _decode(raw: bytes) -> dict[str, Any]:
    _check(len(raw) <= _LIMIT_BYTES, "input exceeds the audit size limit")
    value = json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid_constant)
    _check(isinstance(value, dict), "expected a JSON object")
    return value


def _read(path: Path) -> bytes:
    with path.open("rb") as stream:
        return stream.read(_LIMIT_BYTES + 1)


def _encoding(value: object) -> str:
    """Compare copied archive values without conflating booleans and numbers."""
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _decimal(value: float | int) -> Decimal:
    return Decimal.from_float(value) if isinstance(value, float) else Decimal(value)


def _dot(left: _D3, right: _D3) -> Decimal:
    return sum((a * b for a, b in zip(left, right, strict=True)), Decimal(0))


def _unit(values: list[float]) -> _D3:
    x, y, z = (_decimal(value) for value in values)
    magnitude = _dot((x, y, z), (x, y, z)).sqrt()
    _check(magnitude > 0, "zero excess-velocity direction")
    return x / magnitude, y / magnitude, z / magnitude


def _cross(left: _D3, right: _D3) -> _D3:
    a, b, c = left
    x, y, z = right
    return b * z - c * y, c * x - a * z, a * y - b * x


def _plane_normal(orbit: dict[str, Any]) -> _D3:
    # Form ascending node and transverse basis first. Their cross product
    # independently fixes the J2000 normal without the producer's expression.
    inc, node = orbit["inclination_rad"], orbit["raan_rad"]
    c, s = _decimal(math.cos(node)), _decimal(math.sin(node))
    ci, si = _decimal(math.cos(inc)), _decimal(math.sin(inc))
    normal = _cross((c, s, Decimal(0)), (-s * ci, c * ci, si))
    length = _dot(normal, normal).sqrt()
    x, y, z = normal
    return x / length, y / length, z / length


def _period(
    orbit: dict[str, Any], radii: dict[str, float], gms: dict[str, float]
) -> Decimal:
    body = orbit["central_body"]
    a = (
        _decimal(radii[body])
        + (
            _decimal(orbit["periapsis_altitude_m"])
            + _decimal(orbit["apoapsis_altitude_m"])
        )
        / 2
    )
    return 2 * _PI * (a**3 / _decimal(gms[body])).sqrt()


def _angle(v: _D3, normal: _D3) -> float:
    return math.degrees(math.asin(min(1.0, float(abs(_dot(v, normal))))))


def _distance(pair1: tuple[_D3, _D3], pair2: tuple[_D3, _D3]) -> float:
    # The producer uses atan2 with a cross product. The acos comparison is
    # equivalent for the fixed, distinct retained directions.
    return max(
        math.acos(max(-1.0, min(1.0, float(_dot(a, b)))))
        for a, b in zip(pair1, pair2, strict=True)
    )


def _agrees(observed: Any, expected: float, tolerance: float, field: str) -> None:
    _check(
        type(observed) in (float, int)
        and math.isfinite(observed)
        and abs(observed - expected) <= tolerance,
        f"metric mismatch for {field}",
    )


def _selection(
    values: dict[str, dict[str, float]],
    directions: dict[str, tuple[_D3, _D3]],
    reserve_kg: float,
) -> tuple[list[str], list[dict[str, str]], str | None, str]:
    # Use explicit componentwise partial order, with equality allowed only for
    # the weak comparison. Nothing is rounded for shortlist decisions.
    def dominates(a: str, b: str) -> bool:
        differences = [values[a][key] - values[b][key] for key in _OBJECTIVES]
        return max(differences) <= 0 and min(differences) < 0

    front = sorted(b for b in values if not any(dominates(a, b) for a in values))
    eligible = [name for name in front if name != _CONTROL]
    order: list[str] = []
    roles: list[str] = []
    for key, role in zip(
        _OBJECTIVES,
        (
            "lowest-total-delta-v",
            "lowest-departure-mismatch",
            "lowest-arrival-mismatch",
            "lowest-worst-burn-ratio",
        ),
        strict=True,
    ):
        if not eligible:
            break
        name = min(
            eligible, key=lambda a: (values[a][key], values[a][_OBJECTIVES[0]], a)
        )
        if name not in order:
            order.append(name)
            roles.append(role)

    while len(order) < min(5, len(eligible)):
        name = min(
            set(eligible) - set(order),
            key=lambda a: (
                -min(
                    _distance(directions[a], directions[b]) for b in [_CONTROL, *order]
                ),
                values[a][_OBJECTIVES[0]],
                a,
            ),
        )
        order.append(name)
        roles.append("directional-diversity")

    for first, second in ((2, 1), (1, 2)):
        priority = [_OBJECTIVES[i] for i in (first, second, 3, 0)]
        options = [
            a
            for a in order
            if values[a]["ideal_dry_margin_kg"] >= reserve_kg
            and values[a][priority[0]] < values[_CONTROL][priority[0]]
        ]
        if options:
            recommendation = min(
                options, key=lambda a: (*(values[a][k] for k in priority), a)
            )
            reason = (
                "smaller-arrival-plane-mismatch"
                if first == 2
                else "smaller-departure-plane-mismatch"
            )
            break
    else:
        recommendation = None
        reason = "no-plane-improvement-with-ideal-reserve"

    shortlist = [
        {"candidate_id": name, "reason": role}
        for name, role in zip(order, roles, strict=True)
    ]
    return front, shortlist, recommendation, reason


def audit(archive_raw: bytes, report_raw: bytes) -> dict[str, Any]:
    """Return a receipt after independently recomputing every retained row."""
    archive_sha = sha256(archive_raw).hexdigest()
    _check(archive_sha == _ARCHIVE_SHA256, "archive digest differs from ADR0119")
    archive, report = _decode(archive_raw), _decode(report_raw)
    _check(report.get("schema") == _REPORT_SCHEMA, "unexpected report schema")
    _check(report.get("source_sha256") == archive_sha, "report source digest mismatch")
    _check(report.get("control_id") == _CONTROL, "unexpected control candidate")
    _check(
        report.get("scope") == "archived-ideal-only"
        and report.get("physical_validation") is False,
        "invalid screening scope",
    )

    first, second = archive["runs"]
    search = first["search"]
    _check(search == second["search"], "retained search copies differ")
    _check(first["selected"] == second["selected"], "retained control copies differ")
    scenario = archive["normalized_scenario"]
    _check(
        scenario == archive["provenance"]["normalized_scenario"],
        "scenario copies differ",
    )
    _check(
        search["orientation"] == "J2000"
        and search["ephemeris_origin"] == "SSB"
        and search["time_scale"] == "TDB seconds since J2000",
        "unrecognized retained frame or time scale",
    )
    retained = search["pareto_front"]
    original = {candidate["candidate_id"]: candidate for candidate in retained}
    _check(len(original) == len(retained), "archive contains duplicate IDs")
    _check(
        original[_CONTROL] == first["selected"],
        "control differs from retained selection",
    )
    inventory = {
        "evaluated": search["evaluated_candidates"],
        "solved": search["solved_candidates"],
        "failed": search["failed_candidates"],
        "mass_feasible": search["mass_feasible_candidates"],
        "retained": len(original),
        "equal_search_copies": 2,
    }
    _check(
        _encoding(report.get("inventory")) == _encoding(inventory),
        "report inventory differs from archive",
    )
    rows = report["rows"]
    _check(
        isinstance(rows, list) and all(isinstance(row, dict) for row in rows),
        "invalid report rows",
    )
    _check(
        [row.get("candidate_id") for row in rows] == sorted(original),
        "retained row IDs/order differ",
    )

    model = archive["provenance"]["transfer_model"]
    ship = scenario["spacecraft"]
    _check(ship["dry_mass_kg"] == 500, "archive is not the 500 kg dry-mass scenario")
    _check(
        model["gravitational_parameters"]["units"] == "m^3/s^2",
        "unexpected archived GM units",
    )
    values: dict[str, dict[str, float]] = {}
    directions: dict[str, tuple[_D3, _D3]] = {}
    with localcontext() as context:
        context.prec = 60
        dep, arr = scenario["departure_orbit"], scenario["target_orbit"]
        radii = model["reference_radii_m"]
        gms = model["gravitational_parameters"]["values"]
        dep_period, arr_period = _period(dep, radii, gms), _period(arr, radii, gms)
        dep_normal, arr_normal = _plane_normal(dep), _plane_normal(arr)
        g_isp = _decimal(model["standard_gravity_m_s2"]) * _decimal(ship["isp_s"])
        mass0 = _decimal(ship["initial_mass_kg"])
        dry = _decimal(ship["dry_mass_kg"])
        kg_per_second = _decimal(ship["max_thrust_n"]) / g_isp
        for key, period in (
            ("departure_period_s", dep_period),
            ("arrival_period_s", arr_period),
        ):
            _agrees(report[key], float(period), _TOLERANCES[key], key)
        for row in rows:
            name = row["candidate_id"]
            source = original[name]
            _check(
                all(_encoding(row.get(k)) == _encoding(v) for k, v in source.items()),
                f"copied archive fields differ for {name}",
            )
            dv1 = _decimal(source["departure_delta_v_m_s"])
            dv2 = _decimal(source["arrival_delta_v_m_s"])
            mass1 = mass0 * (-dv1 / g_isp).exp()
            mass2 = mass1 * (-dv2 / g_isp).exp()
            t1, t2 = (mass0 - mass1) / kg_per_second, (mass1 - mass2) / kg_per_second
            fraction1, fraction2 = t1 / dep_period, t2 / arr_period
            v1 = _unit(source["departure_v_infinity_m_s"])
            v2 = _unit(source["arrival_v_infinity_m_s"])
            directions[name] = (v1, v2)
            metrics = {
                "departure_plane_mismatch_deg": _angle(v1, dep_normal),
                "arrival_plane_mismatch_deg": _angle(v2, arr_normal),
                "departure_burn_duration_s": float(t1),
                "arrival_burn_duration_s": float(t2),
                "departure_burn_period_ratio": float(fraction1),
                "arrival_burn_period_ratio": float(fraction2),
                "worst_burn_period_ratio": float(max(fraction1, fraction2)),
                "ideal_dry_margin_kg": float(mass2 - dry),
            }
            for field, expected in metrics.items():
                _agrees(row[field], expected, _TOLERANCES[field], f"{name}.{field}")
            _agrees(
                source["final_mass_kg"], float(mass2), 1e-9, f"{name}.final_mass_kg"
            )
            _agrees(
                source["propellant_mass_kg"],
                float(mass0 - mass2),
                1e-9,
                f"{name}.propellant_mass_kg",
            )
            _agrees(
                source["total_delta_v_m_s"],
                float(dv1 + dv2),
                1e-10,
                f"{name}.total_delta_v_m_s",
            )
            _check(source["mass_feasible"] is (mass2 >= dry), f"{name}.mass_feasible")
            _agrees(
                source["flight_time_s"],
                source["arrival_epoch_tdb_s"] - source["departure_epoch_tdb_s"],
                1e-6,
                f"{name}.flight_time_s",
            )
            values[name] = {**metrics, _OBJECTIVES[0]: source[_OBJECTIVES[0]]}

        front, shortlist, recommendation, reason = _selection(
            values, directions, archive["reserve_kg"]
        )
    _check(
        report.get("frontier") == front,
        "Pareto frontier differs from independent result",
    )
    _check(
        report.get("shortlist") == shortlist,
        "shortlist differs from independent result",
    )
    recommendation_row = report.get("recommendation")
    _check(
        isinstance(recommendation_row, dict)
        and "candidate_id" in recommendation_row
        and recommendation_row["candidate_id"] == recommendation
        and recommendation_row.get("reason") == reason,
        "recommendation differs from independent result",
    )
    return {
        "schema": "ariadna-e33-m2-audit-v1",
        "status": "verified",
        "source_sha256": archive_sha,
        "report_sha256": sha256(report_raw).hexdigest(),
        "inventory": inventory,
        "verified_candidate_ids": sorted(original),
        "frontier": front,
        "shortlist": shortlist,
        "recommendation_candidate_id": recommendation,
        "recommendation_reason": reason,
        "absolute_metric_tolerances": _TOLERANCES,
        "mass_recompute_tolerance_kg": 1e-9,
        "total_delta_v_recompute_tolerance_m_s": 1e-10,
        "epoch_difference_tolerance_s": 1e-6,
        "physical_transfer_qualified": False,
    }


def main(argv: list[str] | None = None) -> int:
    """Read archive and report offline; create a receipt without replacement."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        receipt = audit(_read(args.archive), _read(args.report))
        output = json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n"
        with args.receipt.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(output)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ArithmeticError,
        RecursionError,
    ) as exc:
        print(f"E33 audit: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
