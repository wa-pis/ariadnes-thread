"""Saved-only E38 admission and separate evidential checks on native output."""

from __future__ import annotations

from decimal import Decimal, localcontext
import gzip
import json
import math
from pathlib import Path

from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e33.audit import _check_native_manifest, _under
from ..research_e33.tnw_audit import _admitted_frame, audit_witness
from ..research_e36.trial import CaseData, archived_seed, decode, digest, words
from ..research_e37 import inputs as e37, verify as prior
from ..research_orbit_audit import _binary_target, _sin_cos
from ..research_precision_profiles import get_profile

PINS = {
    "inputs.json": "5f68adad3f1a3f6c77d5f79969e3082dd39ccf0d934dc00913480f847c8a190c",
    "process.json": "94998ebbdee1e9b7034345f4161a74408072aed0720ebf3fbf94d44bdc35376d",
    "audit.json": "7772e5fadf2a903333b088e8ef666f0a323e29a6b437475fd469ac33fbaf5410",
    "phase.json": "952d94e72aa2a664ffd80cdbfe4afc15aec21d97bde7f75a4a9b61ce996e269e",
}
ROLES = e37.ROLES
PROFILES = e37.PROFILES
ARC = "arrival-burn"


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(f"E38: {message}")


def compressed(path: Path) -> CaseData:
    raw = gzip.decompress(path.read_bytes())
    row = json.loads(raw)
    need(type(row) is dict and encode(row) == raw, "noncanonical saved arc")
    return row


def anchor(repo: Path) -> CaseData:
    root = repo / "docs/adr/experiments/0437"
    for name, pin in PINS.items():
        need(file_sha256(root / name) == pin, f"E37 pin differs: {name}")
    bundle, process, audit, phase = (e37.read(root / name) for name in PINS)
    need(process["status"] == "returned" and set(audit["profiles"]) == set(ROLES)
         and audit["status"] == "verified-evidence" and audit["numerical_agreement"] is True
         and audit["attempted_arcs"] == 8 and audit["phase_error"] is None
         and process["digests"]["inputs.json"] == PINS["inputs.json"]
         and process["digests"]["phase.json"] == PINS["phase.json"], "E37 did not verify both profiles")
    saved, original = e37.anchor(repo), archived_seed(repo)
    prior.verify_inputs(bundle, saved, original, bundle["manifest"]["qualification_sha256"])
    goal = original["goal"]
    target, _ = _binary_target(goal, audit["phase_rad"])
    need(phase["trace"]["selected_phase_rad"] == audit["phase_rad"] and phase["error"] is None
         and phase["target"] == audit["target"] == words(tuple(target)), "common phase or cutoff target differs")
    left = {}
    for role, profile in zip(ROLES, PROFILES, strict=True):
        for name in ("arc-2.json.gz", "profile.json"):
            path = f"{role}/{name}"
            need(file_sha256(root / path) == process["digests"][path], f"E37 worker digest differs: {path}")
        coast = compressed(root / role / "arc-2.json.gz")
        row = e37.read(root / role / "profile.json")
        summary = audit["profiles"][role]
        at = saved["epochs"][3]
        sample = coast["history"][-1]
        need(coast["attempted"] and coast["complete"] and coast["name"] == "transit-coast"
             and row["profile"] == profile and row["status"] == summary["status"] == "complete"
             and summary["E36_exact_match"] is True and summary["closure"]["pass"] is False
             and sample["epoch"] == at and coast["native_epochs"][-1] == {"actual": at, "scheduled": at}
             and sample["vehicle"] == coast["end"] == summary["states"][3]["state"]
             and summary["states"][3]["epoch"] == coast["native_epochs"][-1], "E37 preburn state join differs")
        left[role] = sample
    need(left["T2"]["mars"] == left["T3"]["mars"], "preburn Mars ephemeris differs")
    ars = saved["controls_hex"]
    ignition, finish = decode(saved["epochs"][3:], 2)
    need(finish - float.fromhex(ars[5]) == ignition, "command and ignition differ")
    return {"pins": PINS, "saved": saved, "original": original, "forces": bundle["manifest"]["forces"],
            "left": left, "phase_rad": audit["phase_rad"], "target": words(tuple(target)),
            "reference_manifest": bundle["manifest"]["runtime"]}


def tangent(controls: list[str]) -> float:
    """Independent high precision evaluation of the archived TNW T coefficient."""
    az, el = decode(controls[3:5], 2)
    with localcontext() as ctx:
        ctx.prec = 115
        return float(_sin_cos(Decimal(az))[1] * _sin_cos(Decimal(el))[1])


def measure(
    sample: CaseData, goal: CaseData, guard_m: float, u_t: float, thrust_n: float, *,
    reference_radius_m: float | None = None,
) -> CaseData:
    """Describe one coepoch Mars-relative sample; osculating energy uses point gravity."""
    vehicle, mars = decode(sample["vehicle"], 7), decode(sample["mars"], 6)
    r = tuple(a - b for a, b in zip(vehicle[:3], mars[:3], strict=True))
    v = tuple(a - b for a, b in zip(vehicle[3:6], mars[3:], strict=True))
    distance, speed = math.hypot(*r), math.hypot(*v)
    need(distance > 0 and vehicle[-1] > 0, "undefined Mars geometry or mass")
    h = tuple(r[i-2] * v[i-1] - r[i-1] * v[i-2] for i in range(3))
    inclination, raan = (goal[k] for k in ("inclination_rad", "raan_rad"))
    goal_normal = (math.sin(inclination) * math.sin(raan),
                   -math.sin(inclination) * math.cos(raan), math.cos(inclination))
    hn = math.hypot(*h)
    plane = math.acos(max(-1., min(1., math.fsum(a / hn * b for a, b in zip(h, goal_normal))))) if hn else None
    radial = math.fsum(a / distance * b for a, b in zip(r, v))
    energy = 0.5 * speed**2 - goal["gm_m3_s2"] / distance
    classification = ("indeterminate" if not hn or not radial or not energy else
                      "incoming-positive-energy" if radial < 0 and energy > 0 else "not-incoming-positive-energy")
    return {"epoch": sample["epoch"], "mars_relative_position_m": r, "mars_relative_velocity_m_s": v,
            "radius_m": distance, "height_above_guard_m": distance-guard_m, "speed_m_s": speed,
            "altitude_above_orbit_reference_m": None if reference_radius_m is None else distance-reference_radius_m,
            "radial_m_s": radial, "energy_j_kg": energy, "angular_momentum_m2_s": h,
            "plane_angle_rad": plane, "mass_kg": vehicle[-1], "local_approach": classification,
            "thrust_only_power_w_kg": thrust_n / vehicle[-1] * speed * u_t}


def compare(actual: list[str], expected: list[str]) -> CaseData:
    a, b = decode(actual, 7), decode(expected, 7)
    return {"residual_si": tuple(x-y for x, y in zip(a, b, strict=True)),
            "position_m": math.dist(a[:3], b[:3]), "speed_m_s": math.dist(a[3:6], b[3:6]),
            "mass_kg": abs(a[-1]-b[-1]), "pass": _under(a[:3], b[:3], 10.0)
            and _under(a[3:6], b[3:6], 1e-4) and _under(a[6:], b[6:], 1e-6)}


def freeze(saved: CaseData, seed: CaseData, manifest: CaseData, rate: float, runtime_tangent: float) -> CaseData:
    start, end = decode(saved["saved"]["epochs"][3:], 2)
    m_left = decode(saved["left"]["T2"]["vehicle"], 7)[-1]
    return {"saved": saved, "seed": seed, "manifest": manifest,
            "mass_rate": rate.hex(), "runtime_tangent": runtime_tangent.hex(),
            "cutoff": saved["target"] + [(m_left-rate*(end-start)).hex()]}


def verify_context(context: CaseData, saved: CaseData, pin: str) -> None:
    seed, manifest = context["seed"], context["manifest"]
    original = saved["original"]
    excluded = {"resources", "resources_sha256"}
    need(context["saved"] == saved and {k: v for k, v in seed.items() if k not in excluded}
         == {k: v for k, v in original.items() if k not in excluded}, "seed or archived operands differ")
    allowed = {"source_sha256", "qualification_sha256"}
    need({k: v for k, v in seed["resources"].items() if k not in allowed}
         == {k: v for k, v in original["resources"].items() if k not in allowed}
         and encode(manifest["forces"]) == encode(saved["forces"])
         and manifest["runtime"] == saved["reference_manifest"],
         "physical resources or environment drift")
    _check_native_manifest(seed, manifest, pin)
    thrust, isp = decode([seed["thrust_n_hex"], seed["isp_s_hex"]], 2)
    rate = thrust / (9.80665*isp)
    start, finish = decode(saved["saved"]["epochs"][3:], 2)
    mass = decode(saved["left"]["T2"]["vehicle"], 7)[-1] - rate*(finish-start)
    u_t = tangent(saved["saved"]["controls_hex"])
    need(context["mass_rate"] == rate.hex() and mass > float.fromhex(seed["dry_mass_kg_hex"])
         and context["cutoff"] == [*saved["target"], mass.hex()]
         and abs(float.fromhex(context["runtime_tangent"]) - u_t) <= 4*math.ulp(u_t),
         "mass flow, common cutoff state or TNW tangent differs")


def mars_reference(forces: CaseData) -> float:
    mars, = (body for body in forces["harmonics"] if body["body"] == "Mars")
    return mars["orbit_shape_radius_m"]


def check_leg(row: CaseData, context: CaseData, role: str, leg: str,
              entry: list[str], witness: Path) -> CaseData:
    profile = PROFILES[ROLES.index(role)]
    saved, seed = context["saved"], context["seed"]
    a, b = saved["saved"]["epochs"][3:]
    backward = leg == "reverse"
    first, last = (b, a) if backward else (a, b)
    start, stop = decode([first, last], 2)
    expected = get_profile(profile).settings_for(ARC)
    if backward:
        expected["initial_step_s"] = -float(expected["initial_step_s"])
    need(row["role"] == role and row["leg"] == leg and row["profile"] == profile
         and row["entry"] == entry and row["settings"] == expected and type(row["attempted"]) is bool,
         "role, epoch direction, settings or entry differs")
    radii = {s["body"]: s["guard_radius_m"] for s in context["manifest"]["forces"]["collision"]["surfaces"]}
    dry = float.fromhex(seed["dry_mass_kg_hex"])
    history, final, rejected = row["history"], row["last_admissible"], row["first_rejected"]
    need(type(row["checks"]) is int and row["checks"] >= len(history), "guard count differs")
    prior_epoch = start
    for s in history:
        at = float.fromhex(s["epoch"])
        need((stop <= at <= prior_epoch if backward else prior_epoch <= at <= stop)
             and s["kind"] == "history" and prior._sample(s, radii, dry) is None,
             "guarded sample order, frame, mass or clearance differs")
        prior_epoch = at
    if final is not None:
        need(min(start, stop) <= float.fromhex(final["epoch"]) <= max(start, stop)
             and prior._sample(final, radii, dry) is None, "last admissible sample rejected")
    if rejected is not None:
        need(min(start, stop) <= float.fromhex(rejected["epoch"]) <= max(start, stop)
             and prior._sample(rejected, radii, dry) == rejected["reason"], "first guard refusal does not reproduce")
    status, error, capture = row["status"], row["error"], row["capture"]
    refusal, admissions = capture["first_error"], capture["admissions"]
    need(status in ("complete", "tnw-refused", "guard-refused", "blocked")
         and (error is None) == (refusal is None) == (status == "complete") and len(admissions) <= 1,
         "missing first failure, unknown status or repeated startup")
    if admissions:
        admission, = admissions
        binding = admission["binding"]
        _admitted_frame(admission)
        need(admission["schema"] == "ariadna-e33-tnw-admission-v2" and admission["profile"] == profile and admission["arc"] == ARC
             and admission["candidate_id"] == seed["candidate_id"] and admission["inputs_sha256"] == digest(seed)
             and admission["command_sha256"] == digest(saved["saved"]["controls_hex"])
             and binding["qualification_sha256"] == seed["resources"]["qualification_sha256"]
             and binding["epoch_tdb_s_hex"] == first and binding["initial_ssb_si_hex"] == entry[:6]
             and (not history or binding["central_reference_si_hex"] == history[0]["mars"]),
             "native scope or TNW binding differs")
    if error is not None:
        need(refusal["causes"][0] == error and refusal["arc"] == ARC and refusal["profile"] == profile
             and refusal["native_arc_started"] is row["attempted"] and row["end"] is None and row["epochs"] is None,
             "first failure identity or fabricated partial endpoint")
    if status == "tnw-refused":
        need(len(admissions) == 1 and capture["status"] == "captured" and row["attempted"], "missing TNW custody")
        verdict = audit_witness(witness.read_bytes(), expected_sha256=capture["sidecar_sha256"],
                                expected_admission=admissions[0])
        need(verdict["status"] == "reproduced" and refusal["basis_refusal"] == {
            **verdict["first_refusal"], "profile": profile, "arc": ARC,
            "callback_ordinal": verdict["invocation"]["callback_ordinal"],
        }, "TNW witness does not reproduce")
    else:
        need(not witness.exists() and capture["sidecar_sha256"] is None
             and capture["status"] == ("armed" if admissions else "not-reached"), "unexpected TNW witness or status")
    summary: CaseData = {"status": status, "attempted": row["attempted"], "error": error,
                         "rejected": rejected, "minimum_sampled_height_above_guard_m": None,
                         "end": row["end"], "geometry": None}
    if history:
        summary["minimum_sampled_height_above_guard_m"] = min(
            math.dist(decode(s["vehicle"], 7)[:3], decode(s["mars"], 6)[:3])-radii["Mars"] for s in history)
    if status != "complete":
        need((status == "guard-refused") == (rejected is not None) or status == "tnw-refused",
             "guard failure classified incorrectly")
        return summary
    need(row["attempted"] and len(admissions) == len(row["origin"]) == 1 and history and rejected is None
         and row["epochs"] == [{"actual": t, "scheduled": t} for t in (first, last)]
         and history[0]["epoch"] == first and history[0]["vehicle"] == entry
         and history[-1]["epoch"] == last and history[-1]["vehicle"] == row["end"] and final == history[-1],
         "native start or completed endpoint differs")
    origin, = row["origin"]
    local = decode(origin["terminal_local_state_si_hex"], 7)
    root = decode(entry[:3], 3)
    resolved = tuple(a + b for a, b in zip(root, local[:3], strict=True)) + local[3:]
    need(origin["arc"] == ARC and origin["origin_name"] == "AriadnaResearchOrigin2"
         and origin["origin_position_m_hex"] == entry[:3] and origin["initial_epoch_tdb_s_hex"] == first
         and origin["terminal_epoch_tdb_s_hex"] == last
         and origin["initial_local_state_si_hex"] == [0.0.hex()]*3 + entry[3:]
         and words(resolved) == row["end"], "stationary origin or SSB add-back differs")
    lost = float.fromhex(context["mass_rate"]) * (stop-start)
    need(abs(float.fromhex(entry[-1])-resolved[-1]-lost) <= max(1e-8, 1e-11*abs(lost)),
         "signed mass-flow law does not reproduce")
    mars_cutoff = words(tuple(seed["goal"]["body_state_si"]))
    need(history[0 if backward else -1]["mars"] == mars_cutoff, "cutoff Mars frame or epoch differs")
    summary["geometry"] = measure(
        history[-1], seed["goal"], radii["Mars"], tangent(saved["saved"]["controls_hex"]),
        float.fromhex(seed["thrust_n_hex"]), reference_radius_m=mars_reference(context["manifest"]["forces"]),
    )
    if backward:
        need(history[-1]["mars"] == saved["left"][role]["mars"], "reverse endpoint and saved Mars frame/epoch differ")
        summary["approach_difference"] = compare(saved["left"][role]["vehicle"], row["end"])
    return summary
