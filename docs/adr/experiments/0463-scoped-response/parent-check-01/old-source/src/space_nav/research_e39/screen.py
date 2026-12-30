"""One fixed E39 Mars capture screen, with a saved-only replay of its decisions."""

from __future__ import annotations

import argparse
from collections.abc import Callable
import csv
from dataclasses import dataclass
import gzip
import io
import math
from pathlib import Path
import subprocess
import sys
import time

from .. import explorer
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33 import native
from ..research_e33.admission import load_archive
from ..research_e36.audit import _elliptic_fg
from ..research_e36.trial import CaseData, checked_seed, decode, mass_rate, words
from ..research_e37 import verify as e37
from ..research_e37.inputs import read
from ..research_e38 import evidence as ev, flight
from ..research_e38.__main__ import FAILURES, write
from ..research_orbit_audit import _binary_target, oracle_target
from ..research_precision_profiles import get_profile

SCHEMA = "ariadna-e39-mars-capture-qualification-v1"
PINS = {
    "context.json": "de6a8764a30c2f2eea02647aa7f94aa59c0298afb4837a2bd68a862bb8a2d182",
    "process.json": "6e713dc98320eccbf67cf30134be7fcc6285f8917b293078527ba0584c4d5d36",
    "audit.json": "338d84fc5d8f834237da0d67c0eefe392e42bc32dd7c430bd5bfcce57bf9a6c5",
}
DAY_S = 86400.0
Vector = tuple[float, float, float]


@dataclass(frozen=True, slots=True)
class Case:
    """One exact phase and command in the canonical TNW chart."""
    name: str
    phase_rad: float
    azimuth_deg: int = -180
    elevation_deg: int = 0

    def record(self) -> CaseData:
        return {"id": self.name, "phase_rad": self.phase_rad, "azimuth_deg": self.azimuth_deg,
                "elevation_deg": self.elevation_deg}

    def identity(self) -> tuple[float, int, int]:
        return self.phase_rad, self.azimuth_deg, self.elevation_deg


def anchor(repo: Path) -> CaseData:
    """Authenticate E38 and the unchanged saved source blocks without SPICE."""
    folder = repo/"docs/adr/experiments/0439"
    for filename, pin in PINS.items():
        ev.need(file_sha256(folder/filename) == pin, f"E39 E38 pin differs: {filename}")
    context, process, audit = (read(folder/name) for name in PINS)
    ev.need(process["status"] == "returned" and process["digests"]["context.json"] == PINS["context.json"]
            and audit["status"] == "verified-evidence" and audit["numerical_round_trip"] is True
            and audit["guarded_completion"] is True and audit["attempted_arcs"] == 4
            and audit["local_approach"] == "not-incoming-positive-energy", "E38 disposition differs")
    ev.verify_context(context, ev.anchor(repo), context["manifest"]["qualification_sha256"])
    return context


def context_for(base: CaseData, case: Case) -> CaseData:
    """Change only the registered arrival direction and cutoff phase."""
    original = base["saved"]
    control = original["saved"]["controls_hex"]
    target, _ = _binary_target(base["seed"]["goal"], case.phase_rad)
    saved = original | {
        "saved": original["saved"] | {"controls_hex": [*control[:3], math.radians(case.azimuth_deg).hex(),
                                                       math.radians(case.elevation_deg).hex(), control[5]]},
        "phase_rad": case.phase_rad, "target": words(tuple(target)),
    }
    return base | {"saved": saved, "cutoff": saved["target"] + base["cutoff"][-1:]}


def cross(a: Vector, b: Vector) -> Vector:
    return a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]


def scale(a: Vector, f: float) -> Vector:
    return a[0]*f, a[1]*f, a[2]*f


def dot(a: Vector, b: Vector) -> float:
    return math.fsum(x*y for x, y in zip(a, b, strict=True))


def angle(a: Vector, b: Vector) -> float:
    return math.atan2(math.hypot(*cross(a, b)), dot(a, b))


def conic(g: CaseData, mu: float, m2: Vector) -> CaseData:
    """Recover incoming velocity asymptote in Mars-relative J2000, SI."""
    r, v, h = (tuple(g[k]) for k in (
        "mars_relative_position_m", "mars_relative_velocity_m_s", "angular_momentum_m2_s",
    ))
    rn, hn = math.hypot(*r), math.hypot(*h)
    e_vec = tuple(a/mu-b/rn for a,b in zip(cross(v, h), r, strict=True))
    e = math.hypot(*e_vec)
    eps = g["energy_j_kg"]
    result = {"eccentricity": e, "osculating_periapsis_m": hn**2/(mu*(1+e)),
              "inclination_rad": math.atan2(math.hypot(h[0], h[1]), h[2]) if hn else None,
              "incoming_vinf_m_s": None, "m2_vinf_angle_rad": None, "m2_vinf_speed_miss_m_s": None}
    if eps > 0 and e > 1 and hn:
        p = scale(e_vec, 1/e)
        q = cross(scale(h, 1/hn), p)
        nu = -math.acos(-1/e)
        f = math.sqrt(mu)/(hn/math.sqrt(mu))
        u = tuple(f*(-math.sin(nu)*a + (e+math.cos(nu))*b) for a,b in zip(p,q,strict=True))
        # Recover speed from the energy invariant; require independent perifocal parity.
        speed = math.sqrt(2*eps)
        measured = math.hypot(*u)
        ev.need(abs(speed-measured) <= 1e-7 + 1e-11*speed, "asymptotic speed and energy disagree")
        result |= {"incoming_vinf_m_s": u, "m2_vinf_angle_rad": angle(u,m2),
                   "m2_vinf_speed_miss_m_s": abs(measured-math.hypot(*m2))}
    return result


def radii(base: CaseData) -> dict[str, float]:
    return {s["body"]: s["guard_radius_m"] for s in base["manifest"]["forces"]["collision"]["surfaces"]}


def measure(sample: CaseData, base: CaseData, t: float, m2: Vector) -> CaseData:
    g = ev.measure(sample, base["seed"]["goal"], radii(base)["Mars"], t,
                   float.fromhex(base["seed"]["thrust_n_hex"]),
                   reference_radius_m=ev.mars_reference(base["manifest"]["forces"]))
    return g | conic(g, base["seed"]["goal"]["gm_m3_s2"], m2)


def shortlist_key(row: CaseData) -> tuple[float, float, int]:
    return row["geometry"]["m2_vinf_angle_rad"], row["geometry"]["m2_vinf_speed_miss_m_s"], row["ordinal"]


def phase_key(row: CaseData) -> tuple:
    if row["eligible"]:
        return (0, *shortlist_key(row))
    g = row["geometry"]
    n = sum((g["radial_m_s"] >= 0, g["energy_j_kg"] <= 0, g["eccentricity"] <= 1))
    return (1, n, max(0., g["radial_m_s"]), max(0., -g["energy_j_kg"]), row["ordinal"])


def verify_reference(base: CaseData, ref: CaseData, m2: Vector) -> None:
    epochs = decode(base["saved"]["saved"]["epochs"], 5)
    reference = base["saved"]["saved"]["reference"]
    initial = decode(reference["initial_heliocentric_si_hex"], 6)
    mu = float.fromhex(reference["solar_gm_m3_s2_hex"])
    at, sun, local, ssb = (ref["epoch"], decode(ref["sun"], 6), decode(ref["local"], 6), decode(ref["ssb"], 6))
    t = epochs[3] - DAY_S
    other = _elliptic_fg(initial, t-epochs[0], mu)
    ev.need(at == t.hex() and ref["m2_arrival_vinf"] == words(m2)
            and words(tuple(a+b for a,b in zip(sun,local,strict=True))) == words(ssb)
            and math.dist(other[:3], local[:3]) <= 1e-3 and math.dist(other[3:], local[3:]) <= 1e-6,
            "M2 reference phase, geometric state or coepoch differs")


def reference_for(base: CaseData, m2: Vector) -> CaseData:
    start, _, _, at, _ = decode(base["saved"]["saved"]["epochs"], 5)
    at -= DAY_S
    ref = base["saved"]["saved"]["reference"]
    sun = native._geometric_state("Sun", at)
    sv = (*sun.position_m, *sun.velocity_m_s)
    local = explorer.propagate_two_body(decode(ref["initial_heliocentric_si_hex"], 6),
                                        at-start, float.fromhex(ref["solar_gm_m3_s2_hex"]))
    return {"epoch": at.hex(), "sun": words(sv), "local": words(local),
            "ssb": words(tuple(a+b for a,b in zip(sv,local,strict=True))), "m2_arrival_vinf": words(m2)}


def verify_coast(row: CaseData, base: CaseData, role: str, entry: list[str], ref: CaseData,
                 m2: Vector, t: float) -> CaseData:
    start = float.fromhex(base["saved"]["saved"]["epochs"][3])
    stop = start-DAY_S
    profile = ev.PROFILES[ev.ROLES.index(role)]
    settings = get_profile(profile).settings_for("coast")
    settings["initial_step_s"] = -float(settings["initial_step_s"])
    history, rejected = row["history"], row["first_rejected"]
    guards, dry = radii(base), float.fromhex(base["seed"]["dry_mass_kg_hex"])
    ev.need(row["role"] == role and row["profile"] == profile and row["leg"] == "reverse"
            and row["entry"] == entry and row["settings"] == settings and row["capture"]["status"] == "not-reached"
            and type(row["attempted"]) is bool and row["checks"] >= len(history), "coast dispatch or settings differ")
    prior = start
    for sample in history:
        at = float.fromhex(sample["epoch"])
        ev.need(stop <= at <= prior and sample["kind"] == "history" and sample["vehicle"][-1] == entry[-1]
                and e37._sample(sample,guards,dry) is None, "coast order, mass or guard differs")
        prior = at
    if row["last_admissible"] is not None:
        s = row["last_admissible"]
        ev.need(stop <= float.fromhex(s["epoch"]) <= start and s["vehicle"][-1] == entry[-1]
                and e37._sample(s,guards,dry) is None, "coast last admissible sample differs")
    out = {k: row[k] for k in ("status", "attempted", "end", "error", "first_rejected")}
    out.update(geometry=None, minimum_sampled_height_above_guard_m=None, position_m=None, speed_m_s=None)
    if row["status"] != "complete":
        ev.need(row["status"] in ("guard-refused", "blocked") and row["end"] is None
                and row["epochs"] is None and row["error"] is not None
                and (row["status"] == "guard-refused") == (rejected is not None), "invalid coast refusal")
        if rejected is not None:
            ev.need(stop <= float.fromhex(rejected["epoch"]) <= start and rejected["vehicle"][-1] == entry[-1]
                    and e37._sample(rejected,guards,dry) == rejected["reason"]
                    and rejected["reason"] in row["error"]["message"], "coast guard refusal differs")
        return out
    ev.need(row["attempted"] and row["error"] is None and rejected is None and len(history) >= 2
            and row["epochs"] == [{"actual": x.hex(), "scheduled": x.hex()} for x in (start,stop)]
            and history[0]["vehicle"] == entry and history[0]["epoch"] == start.hex()
            and history[-1]["vehicle"] == row["end"] and history[-1]["epoch"] == stop.hex() == ref["epoch"]
            and row["last_admissible"] == history[-1], "coast native boundaries differ")
    origin, = row["origin"]
    local = decode(origin["terminal_local_state_si_hex"], 7)
    translated = tuple(a+b for a,b in zip(decode(entry[:3],3),local[:3],strict=True)) + local[3:]
    ev.need(origin["arc"] == "coast" and origin["origin_name"] == "AriadnaResearchOrigin3"
            and origin["origin_position_m_hex"] == entry[:3]
            and origin["initial_local_state_si_hex"] == [0.0.hex()]*3 + entry[3:]
            and origin["initial_epoch_tdb_s_hex"] == start.hex() and origin["terminal_epoch_tdb_s_hex"] == stop.hex()
            and words(translated) == row["end"], "coast origin or exact carry differs")
    state, ideal = decode(row["end"],7), decode(ref["ssb"],6)
    minimum = min(math.dist(decode(s["vehicle"],7)[:3], decode(s["mars"],6)[:3])-guards["Mars"] for s in history)
    return out | {"geometry": measure(history[-1], base, t, m2), "minimum_sampled_height_above_guard_m": minimum,
                  "position_m": math.dist(state[:3],ideal[:3]), "speed_m_s": math.dist(state[3:6],ideal[3:])}


Leg = Callable[[Case, str, str, list[str]], CaseData]


def campaign(base: CaseData, run: Leg, admit: Callable[[CaseData], bool]) -> CaseData:
    """One deterministic screen. The cold auditor replays the same dispatch rules."""
    rows: list[CaseData] = []
    legs: list[CaseData] = []
    result: CaseData = {"rows": rows, "legs": legs, "centers": [], "shortlist": [], "finalist": None,
                        "confirmed": False, "disposition": "no-confirmed-seed", "comparison": {}}

    def leg(case: Case, role: str, kind: str, entry: list[str]) -> CaseData:
        summary = run(case, role, kind, entry)
        legs.append({"case": case.name, "role": role, "kind": kind, "attempted": summary["attempted"],
                     "status": summary["status"]})
        if summary["status"] == "blocked":
            result["disposition"] = "blocked"
        return summary

    cases: dict[str, Case] = {}
    seen: set[tuple[float, int, int]] = set()

    def screen(case: Case) -> None:
        if result["disposition"] == "blocked" or case.identity() in seen:
            return
        seen.add(case.identity())
        cases[case.name] = case
        s = leg(case, "T2", "reverse", context_for(base, case)["cutoff"])
        rows.append({"case": case.record(), "ordinal": len(rows), **s})

    screen(Case("control", base["saved"]["phase_rad"]))
    for index in range(12):
        screen(Case(f"p{index:02}", math.radians(index*30)))
    complete = [s for s in rows if s["case"]["id"].startswith("p") and s["status"] == "complete"]
    if result["disposition"] == "blocked":
        return result
    for s in sorted(complete, key=phase_key)[:2]:
        key = s["case"]["id"]
        result["centers"].append(key)
        for j,elevation in enumerate((-15,0,15)):
            for k,azimuth in enumerate((160,-180,-160)):
                screen(Case(f"{key}-a{3*j+k+1}", cases[key].phase_rad, azimuth, elevation))
        if result["disposition"] == "blocked":
            return result
    ev.need(len(rows) <= 29, "capture screen exceeded unique native budget")
    coasts = []
    for s in sorted((s for s in rows if s["eligible"]), key=shortlist_key)[:2]:
        key = s["case"]["id"]
        result["shortlist"].append(key)
        co = leg(cases[key], "T2", "coast", s["end"])
        s["coast"] = co
        if result["disposition"] == "blocked":
            return result
        if co["status"] == "complete":
            coasts.append(s)
    if not coasts:
        return result
    winner = min(coasts,key=lambda s: (s["coast"]["position_m"], s["coast"]["speed_m_s"], *shortlist_key(s)[::2]))
    case = cases[winner["case"]["id"]]
    result["finalist"] = case.name
    cutoff, left = context_for(base,case)["cutoff"], winner["end"]
    comp = result["comparison"]
    f2 = leg(case,"T2","forward",left)
    if f2["end"] is None:
        return result
    comp["T2_round_trip"] = ev.compare(f2["end"],cutoff)
    if not comp["T2_round_trip"]["pass"] or not admit(result):
        return result
    r3 = leg(case,"T3","reverse",cutoff)
    if r3["end"] is None:
        return result
    comp["T3_reverse"] = r3
    comp["reverse_pair"] = ev.compare(r3["end"],left)
    if not r3["eligible"] or not comp["reverse_pair"]["pass"]:
        return result
    f3 = leg(case,"T3","forward",left)
    if f3["end"] is None:
        return result
    comp["T3_round_trip"] = ev.compare(f3["end"],cutoff)
    comp["forward_pair"] = ev.compare(f3["end"],f2["end"])
    if not comp["T3_round_trip"]["pass"] or not comp["forward_pair"]["pass"]:
        return result
    c3 = leg(case,"T3","coast",r3["end"])
    if c3["end"] is None:
        return result
    comp["T3_coast"] = c3
    comp["coast_pair"] = ev.compare(c3["end"],winner["coast"]["end"])
    if comp["coast_pair"]["pass"]:
        result.update(confirmed=True, disposition="confirmed-local-initializer")
    return result


def reviewed_leg(raw: CaseData, context: CaseData, case: Case, role: str, kind: str, entry: list[str],
                 ref: CaseData, m2: Vector, directory: Path) -> CaseData:
    controls = context["saved"]["saved"]["controls_hex"]
    t = ev.tangent(controls)
    ev.need(t < 0, "capture command is not retrograde")
    if kind == "coast":
        return verify_coast(raw, context, role, entry, ref, m2, t)
    summary = ev.check_leg(raw, context, role, kind, entry, directory/"tnw-refusal.json")
    g = summary["geometry"]
    if g is not None:
        # Keep cutoff conversion independently tied to the same admitted orbit.
        target, _ = oracle_target(context["seed"]["goal"],case.phase_rad)
        x = decode(context["cutoff"][:6],6)
        ev.need(math.dist(x[:3],target[:3]) <= 1e-3 and math.dist(x[3:],target[3:]) <= 1e-6,
                "phase point disagrees with independent orbit oracle")
        g.update(conic(g,context["seed"]["goal"]["gm_m3_s2"],m2))
    summary["eligible"] = bool(kind == "reverse" and g and g["local_approach"] == "incoming-positive-energy"
                               and g["eccentricity"] > 1 and g["incoming_vinf_m_s"] is not None)
    return summary


def pin_authorization(repo: Path, receipt: Path, pin: str) -> CaseData:
    record = read(receipt)
    ev.need(record["E38_pins"] == PINS and record["controlled_coast_passed"] is True,
            "E39 qualification does not bind the coast and E38 archive")
    return native.authenticate(repo,receipt,pin,load_archive(repo).sha256,schema=SCHEMA)


def native_context(repo: Path, manifest: CaseData) -> tuple[CaseData, CaseData, Vector]:
    previous = anchor(repo)
    archive = load_archive(repo)
    setup = native.prepare(archive,manifest)
    checked_seed(previous["saved"]["original"],setup.seed)
    base = ev.freeze(previous["saved"], setup.seed.as_record(), setup.manifest,
                     mass_rate(archive.scenario.spacecraft), float.fromhex(previous["runtime_tangent"]))
    ev.verify_context(base,previous["saved"],manifest["qualification_sha256"])
    ev.need(base["cutoff"] == previous["cutoff"], "E38 common cutoff mass differs")
    m2 = archive.candidate.arrival_v_infinity_m_s
    ref = reference_for(base,m2)
    verify_reference(base,ref,m2)
    return base, ref, m2


def cold_gate(result: CaseData, root: Path, repo: Path) -> bool:
    with (root/"gate.out").open("xb") as out, (root/"gate.err").open("xb") as err:
        subprocess.run([sys.executable,"-IB","-m","space_nav.research_e39","_gate",str(root),str(repo)],
                       stdin=subprocess.DEVNULL, stdout=out, stderr=err, check=True)
    gate = read(root/"gate.json")
    ev.need(encode(gate["T2"]) == encode(receipt(result, root, t2_only=True)), "T2 admission differs from cold audit")
    return gate["eligible"] is True


def receipt(result: CaseData, root: Path, *, t2_only: bool) -> CaseData:
    paths = sorted((root/"arcs").rglob("*"))
    return {"finalist": result["finalist"], "T2_round_trip": result["comparison"].get("T2_round_trip"),
            "digests": {str(p.relative_to(root)): file_sha256(p)
                        for p in paths if p.is_file() and (not t2_only or p.parent.name.startswith("T2-"))}}


def execute(root: Path, repo: Path, manifest: CaseData) -> None:
    base, ref, m2 = native_context(repo,manifest)
    write(root/"inputs.json", {"base": base, "reference": ref})
    picked = load_archive(repo)

    def evaluate(case: Case, role: str, kind: str, entry: list[str]) -> CaseData:
        directory = root/"arcs"/case.name/f"{role}-{kind}"
        directory.mkdir(parents=True)
        setup = native.prepare(picked,manifest)
        ev.need(setup.seed.as_record() == base["seed"] and setup.manifest == base["manifest"], "resources changed")
        ctx = context_for(base,case)
        term = "reverse" if kind == "coast" else kind
        row = flight.evaluate(setup,ctx,role,term,entry,directory,
                              coast_duration_s=DAY_S if kind == "coast" else None)
        _publish(directory/"arc.json.gz",gzip.compress(encode(row),mtime=0))
        return reviewed_leg(row,ctx,case,role,kind,entry,ref,m2,directory)

    campaign(base,evaluate,lambda result: cold_gate(result,root,repo))


def review(root: Path, repo: Path, *, preliminary: bool) -> CaseData:
    request = read(root/"request.json")
    pin = request["qualification_sha256"]
    ev.need(request["stage"] == "E39.3" and is_sha256(pin), "invalid E39 request")
    data = read(root/"inputs.json")
    base, ref = data["base"], data["reference"]
    previous = anchor(repo)
    ev.verify_context(base,previous["saved"],pin)
    ev.need(base["cutoff"] == previous["cutoff"], "old cutoff mass differs")
    m2 = load_archive(repo).candidate.arrival_v_infinity_m_s
    verify_reference(base,ref,m2)
    used: set[Path] = set()
    stage: CaseData | None = None

    def audit_leg(case: Case, role: str, kind: str, entry: list[str]) -> CaseData:
        directory = root/"arcs"/case.name/f"{role}-{kind}"
        ev.need(directory not in used, "duplicate native arc")
        used.add(directory)
        raw = ev.compressed(directory/"arc.json.gz")
        allowed = {"arc.json.gz", "tnw-refusal.json"} if raw["status"] == "tnw-refused" else {"arc.json.gz"}
        ev.need({f.name for f in directory.iterdir()} == allowed, "extra arc evidence")
        return reviewed_leg(raw,context_for(base,case),case,role,kind,entry,ref,m2,directory)

    def gate(result: CaseData) -> bool:
        nonlocal stage
        stage = {"eligible": True, "T2": receipt(result,root,t2_only=True)}
        if preliminary:
            return False
        ev.need(encode(read(root/"gate.json")) == encode(stage), "T3 lacks exact cold T2 receipt")
        return True

    if not preliminary:
        process = read(root/"process.json")
        paths = {str(p.relative_to(root)): file_sha256(p) for p in root.rglob("*")
                 if p.is_file() and p != root/"process.json"}
        ev.need(process["status"] == "returned" and process["digests"] == paths, "process evidence differs")
    result = campaign(base,audit_leg,gate)
    ev.need({p for p in (root/"arcs").glob("*/*") if p.is_dir()} == used, "extra native dispatch")
    if preliminary:
        ev.need(stage is not None, "T2 is not eligible for T3")
        write(root/"gate.json",stage)
    elif stage is None:
        ev.need(not (root/"gate.json").exists(), "unexpected confirmation admission")
    count = sum(x["attempted"] for x in result["legs"])
    ev.need(count <= 35, "E39 native budget exceeded")
    return result | {"attempted_arcs": count, "m2_vinf_m_s": math.hypot(*m2),
                     "reachability_from_A9": None,
                     "conventions": {"state": "SI, SSB/J2000", "epoch": "TDB seconds since J2000",
                                     "geometry": "Mars-relative J2000"}}


def render(root: Path, result: CaseData) -> None:
    """Retain a shareable table and a simple measured phase/energy scatter."""
    columns = ("id", "phase_deg", "azimuth_deg", "elevation_deg", "status", "eligible",
               "radial_m_s", "energy_j_kg", "m2_vinf_angle_rad", "m2_vinf_speed_miss_m_s",
               "coast_position_m", "coast_speed_m_s")
    table = io.StringIO(newline="")
    writer = csv.DictWriter(table, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in result["rows"]:
        case = row["case"]
        c = row.get("coast",{})
        writer.writerow(case | {"phase_deg": math.degrees(case["phase_rad"]), "status": row["status"],
                               "eligible": row["eligible"], "coast_position_m":c.get("position_m"),
                               "coast_speed_m_s":c.get("speed_m_s")} | (row["geometry"] or {}))
    _publish(root/"screen.csv", table.getvalue().encode())
    plot_energy(root, result, "energy_j_kg", "Point-mass specific energy", "MJ/kg", 1e6)
    plot_energy(root, result, "radial_m_s", "Radial speed at ignition", "km/s", 1000.)


def plot_energy(root: Path, result: CaseData, key: str, name: str, unit: str, scale_by: float) -> None:
    items = [(row, row["geometry"][key]/scale_by) for row in result["rows"] if row["geometry"] is not None]
    low, high = min([0., *(y for _,y in items)]), max([0., *(y for _,y in items)])
    span = high-low or 1.
    top, height = 50., 280.
    axis = top+height*(high/span)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="730" height="410" viewBox="0 0 730 410">',
             '<rect width="730" height="410" fill="white"/>',
             f'<text x="50" y="25" font-size="18">{name} ({unit})</text>',
             f'<path d="M75,{axis:.2f}H695 M75,50V330 H695" stroke="#64748b" fill="none"/>',
             f'<text x="4" y="57">{high:.2f}</text><text x="4" y="333">{low:.2f}</text>',
             '<text x="75" y="355">0°</text><text x="665" y="355">360°</text>',
             '<text x="240" y="380">Cutoff true anomaly (degrees)</text>',
             '<text x="150" y="400">Green: locally eligible. Gray: completed, filtered.</text>']
    for row,y in items:
        x = 75+620*row["case"]["phase_rad"]/math.tau
        color = "#15803d" if row["eligible"] else "#64748b"
        parts.append(f'<circle cx="{x:.2f}" cy="{top+height*(high-y)/span:.2f}" r="4" fill="{color}">'
                     f'<title>{row["case"]["id"]}: {y:.6g} {unit}</title></circle>')
    parts.append("</svg>")
    _publish(root/f"{key}.svg", ("\n".join(parts)+"\n").encode())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("saved","inventory","preflight","run","audit","_gate"))
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", type=Path, nargs="?")
    parser.add_argument("pin", nargs="?")
    args = parser.parse_args()
    root, repo = args.output.resolve(), args.repo.resolve(strict=True)
    if not sys.flags.isolated or root.is_relative_to(repo):
        parser.error("requires isolated CPython and output outside the checkout")
    if args.mode == "saved":
        saved = anchor(repo)
        phase = saved["saved"]["phase_rad"]
        rows = [Case("control",phase)] + [Case(f"p{i:02}",math.radians(30*i)) for i in range(12)]
        write(root,{"E38_pins": PINS, "case_centers": [r.record() for r in rows],
                    "cutoffs": [context_for(saved,r)["cutoff"] for r in rows]})
        return
    if args.mode == "inventory":
        write(root,{"E38_pins": PINS,"inputs": native.qualification_inputs(repo),
                    "archive_sha256": load_archive(repo).sha256})
        return
    if args.mode in ("audit","_gate"):
        result = review(root,repo,preliminary=args.mode == "_gate")
        if args.mode == "audit":
            render(root,result)
            write(root/"audit.json", result)
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit qualified receipt and digest required")
    manifest = pin_authorization(repo,args.qualification.resolve(strict=True),args.pin)
    if args.mode == "preflight":
        base, ref, _ = native_context(repo,manifest)
        write(root,{"head":manifest["head"], "E38_pins":PINS, "reference":ref,
                    "force_resources_sha256":base["seed"]["resources"]["force_resources_sha256"],
                    "attempted_arcs":0})
        return
    root.mkdir()
    write(root/"request.json",{"stage":"E39.3","qualification_sha256":args.pin})
    status = "process-error"
    start = time.monotonic()
    try:
        execute(root,repo,manifest)
        status = "returned"
    except FAILURES as error:
        write(root/"first-error.json", {"type":type(error).__name__, "message":str(error)})
        raise
    finally:
        write(root/"process.json",{"status":status,"elapsed_s": time.monotonic()-start, "digests":receipt(
            {"finalist":None,"comparison":{}},root,t2_only=False)["digests"] | {
                str(p.relative_to(root)):file_sha256(p) for p in root.iterdir() if p.is_file()
            }})
