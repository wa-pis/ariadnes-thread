"""Saved-only independent checks for the E36 two-arc observations."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

from ..research_e31.tnw_refusal_contract import encode
from ..research_precision_profiles import get_profile
from ..research_e33.tnw_audit import _admitted_frame, audit_witness

Row = dict[str, Any]
_LUNAR_MU = 4_902_800_121_846.8
_MOON_GUARD = 1_737_400.0


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"E36 audit: {message}")


def _values(data: object, size: int) -> tuple[float, ...]:
    _need(isinstance(data, list) and len(data) == size, "state shape")
    values = tuple(float.fromhex(word) for word in data)
    _need(all(math.isfinite(v) for v in values) and [v.hex() for v in values] == data, "state words")
    return values


def _norm(values: tuple[float, ...]) -> float:
    return math.sqrt(math.fsum(x*x for x in values))


def _delta(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(a[i] - b[i] for i in range(len(a)))


def _elliptic_fg(state: tuple[float, ...], dt_s: float, mu: float) -> tuple[float, ...]:
    """Independently advance an elliptic state via eccentric anomaly and f/g."""
    r0, v0 = state[:3], state[3:]
    radius = _norm(r0)
    inverse_a = 2/radius - _norm(v0)**2/mu
    _need(mu > 0 and dt_s > 0 and inverse_a > 0, "elliptic M2 reference domain")
    a = 1/inverse_a
    time_per_rad = a * math.sqrt(a/mu)
    target = dt_s / time_per_rad
    c = 1 - radius/a
    s = math.fsum(r*v for r, v in zip(r0, v0, strict=True)) / math.sqrt(mu*a)
    _need(c*c+s*s < 1, "elliptic eccentricity")
    left, right = target - 3.0, target + 3.0
    for _ in range(64):
        mid = (left + right) / 2
        residual = mid - c*math.sin(mid) + 2*s*math.sin(mid/2)**2 - target
        if residual > 0:
            right = mid
        else:
            left = mid
    d = (left + right)/2
    one_minus_cos = 2*math.sin(d/2)**2
    f = 1 - a/radius*one_minus_cos
    g = dt_s - time_per_rad*(d-math.sin(d))
    r = tuple(f*x + g*y for x, y in zip(r0, v0, strict=True))
    rn = _norm(r)
    fdot = -math.sqrt(mu*a)*math.sin(d)/(radius*rn)
    gdot = 1 - a/rn*one_minus_cos
    return (*r, *(fdot*x + gdot*y for x,y in zip(r0,v0,strict=True)))


def check_reference(reference: Row, seed: Row) -> tuple[float, ...]:
    """Reconstruct the archived Lambert departure chart and analytic ideal point."""
    start = float.fromhex(seed["epochs_tdb_s_hex"][0])
    _need(reference["start_tdb_s_hex"] == start.hex()
          and reference["horizon_tdb_s_hex"] == (start + 86400).hex(), "fixed reference epochs")
    moon_raw = seed["resources"]["moon_state"]
    moon = [w["binary64"] for k in ("position_m", "velocity_m_s") for w in moon_raw[k]]
    excess = [w["binary64"] for w in seed["archive"]["candidate"]["departure_v_infinity_m_s"]]
    _need(reference["moon_at_start_si_hex"] == moon and reference["excess_m_s_hex"] == excess,
          "fixed Moon and excess operands")
    sun = _values(reference["sun_at_start_si_hex"], 6)
    sun_end = _values(reference["sun_at_horizon_si_hex"], 6)
    rv = _delta(_values(moon, 6), sun)
    excess_m_s = _values(excess, 3)
    initial = (*rv[:3], *(rv[i+3] + excess_m_s[i] for i in range(3)))
    _need(_values(reference["initial_heliocentric_si_hex"], 6) == initial, "heliocentric initial state")
    live = _values(reference["heliocentric_si_hex"], 6)
    _need(_values(reference["state_si_hex"], 6) == tuple(live[i]+sun_end[i] for i in range(6)),
          "single Sun add-back")
    recomputed = _elliptic_fg(initial, 86400.0, float.fromhex(reference["solar_gm_m3_s2_hex"]))
    _need(_norm(_delta(live[:3], recomputed[:3])) <= 0.001 and
          _norm(_delta(live[3:], recomputed[3:])) <= 1e-6, "independent M2 sample failed")
    return tuple(recomputed[i]+sun_end[i] for i in range(6))


def sample_metrics(sample: Row) -> tuple[float, float, float]:
    vehicle = _values(sample["vehicle"], 7)
    moon = _values(sample["moon"], 6)
    r = _delta(vehicle[:3], moon[:3])
    v = _delta(vehicle[3:6], moon[3:])
    rn = _norm(r)
    return (rn-_MOON_GUARD, math.fsum(x*y for x,y in zip(r,v,strict=True))/rn,
            math.fsum(x*x for x in v)/2-_LUNAR_MU/rn)


def sample_summary(sample: Row, command: tuple[float, ...], *, powered: bool) -> Row:
    """Describe sampled geometry; the reconstructed TNW direction is not a native getter."""
    vehicle = _values(sample["vehicle"], 7)
    relative = _delta(vehicle[:6], _values(sample["moon"], 6))
    r, v = relative[:3], relative[3:]
    radius, speed = _norm(r), _norm(v)
    height, radial, energy = sample_metrics(sample) if radius > 0 else (-_MOON_GUARD, None, None)
    direction = None
    status = "coast"
    if powered:
        status = "undefined-sampled-basis"
        if radius > 1e-12 and speed > 1e-12:
            ru = tuple(x/radius for x in r)
            tu = tuple(x/speed for x in v)
            def cross(x: tuple[float, ...], y: tuple[float, ...]) -> tuple[float, ...]:
                return tuple(x[i-2]*y[i-1]-x[i-1]*y[i-2] for i in range(3))
            angular = cross(ru,tu)
            ln = _norm(angular)
            if ln > 1e-12:
                wu = tuple(x/ln for x in angular)
                nu = cross(wu,tu)
                az, el = command[:2]
                coeff = (math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))
                direction = [math.fsum(a*b for a,b in zip(coeff, xyz, strict=True))
                             for xyz in zip(tu, nu, wu, strict=True)]
                status = "reconstructed-from-guard-sample"
    return {"epoch_tdb_s_hex": sample["epoch"], "kind": sample["kind"],
            "relative_si_hex": [v.hex() for v in relative], "mass_kg": vehicle[-1],
            "height_m": height, "radial_m_s": radial, "energy_j_kg": energy,
            "direction_kind": status, "direction_j2000": direction,
            "reason": sample.get("reason")}


def guard_reason(sample: Row, radii: dict[str, float], dry_mass: float) -> str:
    """Replay the same exact dry-first and ordered spherical comparison on saved operands."""
    x = _values(sample["vehicle"], 7)
    if x[6] <= dry_mass:
        return "rejected-dry-mass"
    _need(set(sample["bodies"]) == set(radii), "guard body coverage")
    _need(sample["bodies"]["Moon"] == sample["moon"][:3], "guard/specimen Moon mismatch")
    for body, radius in radii.items():
        if math.dist(x[:3], _values(sample["bodies"][body], 3)) <= radius:
            return f"rejected-impact:{body}"
    raise ValueError("E36 audit: reported guard predicates all clear")


def check_row(
    row: Row, command: Row, profile: str, seed: Row, reference: Row,
    radii: dict[str, float], witness: Path,
) -> Row | None:
    """Check record custody and classify one row without an evaluator."""
    start, _, _, finish = _values(seed["epochs_tdb_s_hex"], 4)
    t0mass = float.fromhex(seed["initial_mass_kg_hex"])
    dry = float.fromhex(seed["dry_mass_kg_hex"])
    q = float.fromhex(seed["thrust_n_hex"]) / (9.80665 * float.fromhex(seed["isp_s_hex"]))
    _need(all(row[k] == command[k] for k in ("id", "controls_hex")) and row["profile"] == profile,
          "row command/profile substitution")
    u = _values(command["controls_hex"], 6)
    epochs = (start, start+u[2], start+86400.0)
    expected_entry = (*_values(seed["initial_state_si_hex"], 6), t0mass)
    _need(0 <= len(row["arcs"]) <= 2 and row["attempted_arcs"] == sum(x["attempted"] for x in row["arcs"]),
          "arc accounting")
    capture = row["capture"]
    admits = capture["admissions"]
    _need(len(admits) <= 1 and capture["status"] != "capture-error", "capture custody failed")
    _need((row["error"] is None) == (capture["first_error"] is None), "first error custody")
    if row["error"] is not None:
        _need(capture["first_error"]["causes"][0] == row["error"], "first error was masked")
    if admits:
        _admitted_frame(admits[0])
        moon = seed["resources"]["moon_state"]
        _need(admits[0]["schema"] == "ariadna-e33-tnw-admission-v2"
              and admits[0]["candidate_id"] == seed["candidate_id"]
              and admits[0]["inputs_sha256"] == hashlib.sha256(encode(seed)).hexdigest()
              and admits[0]["command_sha256"] == hashlib.sha256(encode(command["controls_hex"])).hexdigest()
              and admits[0]["binding"]["central_reference_si_hex"] == [
                  item["binary64"] for k in ("position_m", "velocity_m_s") for item in moon[k]
              ], "startup bound to a different seed or chart")
        bound = admits[0]["binding"]
        origin = row["arcs"][0]["origin"][0]
        _need(admits[0]["profile"] == profile and admits[0]["arc"] == "departure-burn"
              and bound["epoch_tdb_s_hex"] == start.hex()
              and bound["initial_ssb_si_hex"] == seed["initial_state_si_hex"]
              and bound["initial_local_si_hex"] == origin["initial_local_state_si_hex"][:6]
              and bound["qualification_sha256"] == seed["resources"]["qualification_sha256"],
              "startup attestation differs")
    if row["status"] == "tnw-refused":
        _need(len(admits) == 1 and len(row["arcs"]) == 1 and row["attempted_arcs"] == 1, "TNW scope")
        reproduced = audit_witness(witness.read_bytes(), expected_sha256=capture["sidecar_sha256"],
                                   expected_admission=admits[0])
        _need(reproduced["status"] == "reproduced", "TNW refusal not reproduced")
    else:
        _need(not witness.exists(), "unexpected TNW sidecar")
    for i, arc in enumerate(row["arcs"]):
        name = ("departure-burn", "coast")[i]
        checks = arc["accepted_checks"]
        rejected = arc["first_rejected"]
        _need(arc["arc"] == name and arc["settings"] == get_profile(profile).settings_for(name)
              and arc["checks"] == len(checks) + int(rejected is not None)
              and [s for s in checks if s["kind"] == "history"] == arc["history"]
              and arc["last_admissible"] == (checks[-1] if checks else None),
              "arc settings, order or sample coverage")
        if checks:
            heights = [math.dist(_values(s["vehicle"], 7)[:3], _values(s["moon"], 6)[:3]) for s in checks]
            _need(arc["lowest_sample"] == checks[heights.index(min(heights))]
                  and min(heights) > radii["Moon"], "clearance or minimum among checked samples")
        if i:
            _need(row["arcs"][0]["complete"], "coast entered after refused burn")
        if arc["first_rejected"] is not None:
            sample = arc["first_rejected"]
            _need(guard_reason(sample, radii, dry) == sample["reason"], "guard refusal differs")
            _need(not arc["complete"], "unsafe arc marked complete")
        if not arc["complete"]:
            _need(i == len(row["arcs"])-1, "ran after failed arc")
            break
        _need(arc["attempted"] and arc["history"] and arc["first_rejected"] is None, "completion custody")
        times = [float.fromhex(s["epoch"]) for s in arc["history"]]
        _need(times == sorted(times) and times[0] == epochs[i] and times[-1] == epochs[i+1],
              "history epoch order or boundary")
        _need(arc["native_epochs"] == [
            {"actual": t.hex(), "scheduled": t.hex()} for t in epochs[i:i+2]
        ], "exact native epoch receipts")
        _need(_values(arc["history"][0]["vehicle"], 7) == expected_entry, "boundary state reset")
        observed = _values(arc["end_si_hex"], 7)
        _need(_values(arc["history"][-1]["vehicle"], 7) == observed, "history endpoint differs")
        _need(all(s["kind"] == "history" and sample_metrics(s)[0] > 0
                  and _values(s["vehicle"], 7)[6] > dry for s in arc["history"]), "unsafe history")
        minimum = sample_metrics(arc["lowest_sample"])[0]
        _need(0 < minimum <= min(sample_metrics(s)[0] for s in arc["history"]),
              "invalid minimum within checked samples")
        if i:
            _need(all(_values(s["vehicle"], 7)[6] == expected_entry[6] for s in arc["history"]),
                  "coast mass changed")
        else:
            used = q * (epochs[1]-start)
            _need(abs(t0mass-observed[6]-used) <= max(1e-8, 1e-11*used), "burn mass law")
        expected_entry = observed
    if row["status"] == "guard-refused":
        rejected = row["arcs"][-1]["first_rejected"]
        _need(rejected is not None and row["error"]["message"] == (
            f"{row['arcs'][-1]['arc']} at {float.fromhex(rejected['epoch'])} TDB s: {rejected['reason']}"
        ), "missing guard operands or mismatched first error")
    if row["status"] != "complete":
        _need(row["status"] in ("guard-refused", "tnw-refused", "blocked") and row["error"] is not None,
              "unknown refusal or missing original error")
        return None
    _need(len(row["arcs"]) == 2 and all(x["complete"] for x in row["arcs"]) and len(admits) == 1,
          "cannot accept incomplete or unbound row")
    actual_reserve = expected_entry[-1] - q * (finish - (finish-u[5])) - dry
    _need(actual_reserve > 0 and row["reserve_kg"] == actual_reserve, "arrival reserve differs")
    ref = _values(reference["state_si_hex"], 6)
    dr, dv = _norm(_delta(expected_entry[:3], ref[:3])), _norm(_delta(expected_entry[3:6], ref[3:]))
    _, radial, energy = sample_metrics(row["arcs"][-1]["history"][-1])
    return {"id": row["id"], "position_m": dr, "speed_m_s": dv, "radial_m_s": radial,
            "energy_j_kg": energy, "mass_kg": expected_entry[-1], "reserve_kg": actual_reserve,
            "eligible": radial > 0 and energy > 0,
            "scores_m": [math.sqrt(dr*dr+(dt*dv)**2) for dt in (43200.0, 86400.0, 172800.0)]}


def paired(t2: Row, t3: Row) -> list[Row]:
    """Compare the three actual native boundaries; do not score a rounded coepoch."""
    _need(t2["status"] == t3["status"] == "complete" and t2["controls_hex"] == t3["controls_hex"],
          "cannot pair incomplete or different commands")
    result = []
    for i, name in enumerate(("ignition", "cutoff", "horizon")):
        a, b = [row["arcs"][max(0,i-1)] for row in (t2,t3)]
        which = int(i > 0)
        _need(a["native_epochs"][which] == b["native_epochs"][which], "paired native epoch mismatch")
        if i:
            x, y = [_values(arc["end_si_hex"], 7) for arc in (a,b)]
        else:
            x, y = [_values(arc["history"][0]["vehicle"], 7) for arc in (a,b)]
        p, v, m = _norm(_delta(x[:3],y[:3])), _norm(_delta(x[3:6],y[3:6])), abs(x[6]-y[6])
        result.append({"boundary": name, "position_m": p, "speed_m_s": v, "mass_kg": m,
                       "pass": p <= 10 and v <= 1e-4 and m <= 1e-6})
    return result
