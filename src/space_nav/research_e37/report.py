"""Derive sample-based Mars approach metrics and plots from audited raw rows."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .flight import approach
from .verify import differences
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e33.audit import _under
from ..research_e36.trial import CaseData, decode


def observations(arcs: list[CaseData], bundle: CaseData, target: tuple[float, ...] | None) -> CaseData:
    goal = bundle["seed"]["goal"]
    groups = {a["name"]: a for a in arcs}
    coast = [s for a in arcs if a["name"] in ("day-coast", "transit-coast")
             for s in (a["history"] or a["termination_samples"])]
    approach_rows = [approach(s, goal) | {"sample_kind": s["kind"]} for s in coast]
    nearest = min(approach_rows, key=lambda a: (a["distance_m"], a["epoch_tdb_s"]), default=None)
    result: CaseData = {"sampled_minimum": nearest, "samples": len(coast),
                        "coverage": "accepted native history and labelled partial termination samples",
                        "arrival-ignition": None, "arrival-cutoff": None, "closure": None}
    for key, name in (("arrival-ignition", "transit-coast"), ("arrival-cutoff", "arrival-burn")):
        arc = groups.get(name)
        if arc is None or not arc["complete"]:
            continue
        x = arc["history"][-1]
        state = decode(x["vehicle"], 7)
        r = decode(bundle["ideal_m2"][key]["state"], 6)
        result[key] = approach(x, goal) | {"ideal_m2_difference": differences(state, r)}
        if key == "arrival-cutoff" and target is not None:
            result["closure"] = differences(state, target) | {
                "pass": _under(state[:3], target[:3], 1000.0) and _under(state[3:6], target[3:], 0.01),
            }
    return result


def _panel(directory: Path, filename: str, series: dict[str, list[tuple[float, float]]],
           xlabel: str, ylabel: str) -> None:
    all_points = [p for trace in series.values() for p in trace]
    if not all_points:
        return
    left, right = min(x for x, _ in all_points), max(x for x, _ in all_points)
    lo, hi = min(y for _, y in all_points), max(y for _, y in all_points)
    factor_x, factor_y = 840 / (right - left or 1.0), 370 / (hi - lo or 1.0)
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="500" viewBox="0 0 1000 500">',
             '<rect width="1000" height="500" fill="white"/>',
             f'<text x="115" y="25">{ylabel} (observed samples)</text>',
             f'<text x="115" y="50">{lo:.6g} to {hi:.6g}</text>',
             '<path d="M115 70V440H955" stroke="#111" fill="none"/>',
             f'<text x="115" y="465">{left:.6g} to {right:.6g}: {xlabel}</text>']
    for i, (name, trace) in enumerate(series.items()):
        color = ("#006da4", "#e4681f", "#483d83")[i % 3]
        coordinates = [(115 + (x - left) * factor_x, 440 - (y - lo) * factor_y) for x, y in trace]
        points = " ".join(f"{x:.3f},{y:.3f}" for x, y in coordinates)
        lines.append(f'<polyline points="{points}" stroke="{color}" fill="none"><title>{name}</title></polyline>')
        for x, y in coordinates if len(coordinates) <= 5 else ():
            lines.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="3" fill="{color}"/>')
        lines.append(f'<text x="{780 + i * 60}" y="50" fill="{color}">{name}</text>')
    _publish(directory / filename, ("\n".join([*lines, "</svg>"]) + "\n").encode())


def render(directory: Path, roles: dict[str, list[CaseData]], bundle: CaseData, pairs: list[CaseData]) -> None:
    t0 = float.fromhex(bundle["saved"]["epochs"][0])
    samples = io.StringIO(newline="")
    writer = csv.writer(samples, lineterminator="\n")
    writer.writerow(("profile", "arc", "kind", "epoch_tdb_s", "x_ssb_m", "y_ssb_m", "z_ssb_m",
                     "distance_mars_m", "relative_speed_m_s", "radial_m_s", "energy_j_kg", "mass_kg"))
    categories: dict[str, dict[str, list[tuple[float, float]]]] = {
        k: {} for k in ("trajectory", "mars-distance", "relative-speed", "mass")
    }
    for role, arcs in roles.items():
        for category in categories.values():
            category[role] = []
        for arc in arcs:
            for s in arc["history"] or arc["termination_samples"]:
                x, y, z, _, _, _, m = decode(s["vehicle"], 7)
                q = approach(s, bundle["seed"]["goal"])
                at = q["epoch_tdb_s"]
                elapsed = (at - t0) / 86400
                writer.writerow((role, arc["name"], s["kind"], at, x, y, z, q["distance_m"],
                                 q["speed_m_s"], q["radial_m_s"], q["energy_j_kg"], m))
                categories["trajectory"][role].append((x / 1e9, y / 1e9))
                categories["mars-distance"][role].append((elapsed, q["distance_m"] / 1e3))
                categories["relative-speed"][role].append((elapsed, q["speed_m_s"] / 1e3))
                categories["mass"][role].append((elapsed, m))
    _publish(directory / "samples.csv", samples.getvalue().encode())
    for k, xlabel, ylabel in (
        ("trajectory", "SSB/J2000 x (million km)", "SSB/J2000 y (million km)"),
        ("mars-distance", "elapsed TDB days", "distance to Mars center (km)"),
        ("relative-speed", "elapsed TDB days", "Mars-relative speed (km/s)"),
        ("mass", "elapsed TDB days", "spacecraft mass (kg)"),
    ):
        _panel(directory, f"{k}.svg", categories[k], xlabel, ylabel)
    for key, unit in (("position_m", "m"), ("speed_m_s", "m/s"), ("mass_kg", "kg")):
        _panel(directory, f"profile-{key}.svg", {"T3 vs T2": [
            ((float.fromhex(v["epoch"]["actual"]) - t0) / 86400, v[key]) for v in pairs
        ]}, "elapsed TDB days at exact common boundaries", f"profile difference ({unit})")
