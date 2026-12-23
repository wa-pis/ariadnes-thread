"""E41 paired profiles and guarded confirmation from exact native prefixes.

All public state words are SI in SSB/J2000; epochs are TDB seconds since J2000.
The adapters reuse E37 forward prefixes and the E38 signed arrival engine.
"""

from __future__ import annotations

from collections.abc import Callable
import math
from pathlib import Path

from .. import trajectory
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import file_sha256
from ..research_e33 import native
from ..research_e33.audit import _under
from ..research_e33.admission import ArchiveAdmission
from ..research_e36.trial import CaseData, decode, digest, words
from ..research_e37 import flight as forward, verify
from ..research_e37.inputs import PROFILES, ROLES, read
from ..research_e38 import evidence, flight as arrival
from ..research_e38.__main__ import write
from ..research_e39.screen import conic
from ..research_e40.anchor import PROFILE_GATES, seam
from ..research_e40.branch import Trial, left_plan, publish_arc, require_setup
from ..research_orbit_audit import _binary_target, oracle_target
from ..research_precision_profiles import IntegrationProfileId


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(f"E41: {message}")


def _profile(role: str) -> IntegrationProfileId:
    need(role in ROLES, "unknown native profile role")
    return PROFILES[ROLES.index(role)]


def _resource(base: CaseData) -> str:
    seed = {k: v for k, v in base["seed"].items() if k != "resources_sha256"}
    seed["resources"] = {k: v for k, v in seed["resources"].items()
                         if k not in ("source_sha256", "qualification_sha256")}
    manifest = {k: v for k, v in base["manifest"].items()
                if k not in ("head", "sources", "qualification_sha256")}
    return digest({"seed": seed, "manifest": manifest})


def _engine(base: CaseData) -> str:
    shared = ("trajectory.py", "research_propagation.py", "research_precision_profiles.py",
              "research_e33/native.py", "research_e33/tnw_capture.py",
              "research_e33/tnw_audit.py", "research_e37/flight.py", "research_e37/verify.py",
              "research_e38/flight.py", "research_e38/evidence.py")
    sources = base["manifest"].get("sources", {})
    return digest({name: pin for name, pin in sources.items()
                   if name in {f"src/space_nav/{suffix}" for suffix in shared}})


def _same_context(base: CaseData, prefix_base: CaseData) -> None:
    need(_resource(base) == _resource(prefix_base) and _engine(base) == _engine(prefix_base),
         "reused prefix physical resources or shared native engine differ")


def _pins(directory: Path) -> dict[str, str]:
    pins = {}
    for path in sorted(directory.rglob("*")):
        need(not path.is_symlink(), "symbolic native evidence path")
        if path.is_file():
            pins[str(path.relative_to(directory))] = file_sha256(path)
    return pins


def right_plan(
    trial: Trial, base: CaseData, left: CaseData, *, role: str = "T2",
    frozen_target: list[str] | None = None,
) -> CaseData:
    """Link T2 mass to its actual left state; T3 uses the exact frozen T2 target."""
    _profile(role)
    saved = left_plan(trial, base)["saved"]
    need(left["epoch"] == saved["epochs"][3], "left ignition epoch differs")
    need((role == "T2") == (frozen_target is None),
         "T3 needs frozen T2 cutoff; T2 derives its actual cutoff")
    goal = base["seed"]["goal"]
    state, _ = _binary_target(goal, trial.phase_rad)
    oracle, _ = oracle_target(goal, trial.phase_rad)
    exact = tuple(map(float, oracle))
    need(math.dist(state[:3], exact[:3]) <= 1e-3
         and math.dist(state[3:], exact[3:]) <= 1e-6, "cutoff target oracle differs")
    ignition, finish = trial.epochs[3:]
    q = float.fromhex(base["mass_rate"])
    thrust, isp = decode([base["seed"]["thrust_n_hex"], base["seed"]["isp_s_hex"]], 2)
    need(q == thrust / (9.80665 * isp), "resource mass flow differs")
    mass = decode(left["vehicle"], 7)[-1] - q * (finish - ignition)
    cutoff = words((*state, mass)) if frozen_target is None else list(frozen_target)
    decoded = decode(cutoff, 7)
    need(cutoff[:6] == words(tuple(state)), "frozen cutoff orbit state differs")
    dry = float.fromhex(base["seed"]["dry_mass_kg_hex"])
    need(mass > dry and decoded[-1] > dry, "represented arrival burn exhausts reserve")
    return base | {"cutoff": cutoff,
                   "saved": {"saved": saved, "left": {role: left}}}


def _check_cancelled(cancelled: Callable[[], bool] | None) -> None:
    if cancelled is not None and cancelled():
        raise KeyboardInterrupt("E41 cancellation requested before next native arc")


def fly(
    trial: Trial, base: CaseData, archive: ArchiveAdmission, manifest: CaseData,
    directory: Path, *, role: str = "T2", frozen_cutoff: list[str] | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> None:
    """Retain attempted native halves; never substitute a state after a refusal."""
    profile = _profile(role)
    need((role == "T2") == (frozen_cutoff is None), "invalid frozen target profile role")
    need(trajectory._prepare_burn_controls(
        archive.candidate.candidate_id, archive.scenario.spacecraft,
        trial.epochs[0], trial.epochs[-1], trial.controls) == trial.controls,
        "native control admission differs")
    _check_cancelled(cancelled)
    ldir = directory / "left"
    ldir.mkdir()
    setup = native.prepare(archive, manifest)
    require_setup(setup, base)
    _check_cancelled(cancelled)

    def retain(index: int, arc: CaseData) -> None:
        publish_arc(ldir / f"arc-{index}.json.gz", arc)
        _check_cancelled(cancelled)

    row = forward.evaluate(setup, left_plan(trial, base)["saved"], profile, ldir,
                           retain, approach_only=True)
    write(ldir / "profile.json", row)
    if row["status"] != "complete":
        return
    left = evidence.compressed(ldir / "arc-2.json.gz")["history"][-1]
    context = right_plan(trial, base, left, role=role, frozen_target=frozen_cutoff)
    _check_cancelled(cancelled)
    rdir = directory / "right"
    rdir.mkdir()
    setup = native.prepare(archive, manifest)
    require_setup(setup, base)
    _check_cancelled(cancelled)
    publish_arc(rdir / "arc.json.gz", arrival.evaluate(
        setup, context, role, "reverse", context["cutoff"], rdir))


def _read_left(
    trial: Trial, base: CaseData, directory: Path, role: str,
) -> tuple[CaseData, list[CaseData]]:
    _profile(role)
    need(read(directory / "trial.json") == trial.record(), "native trial receipt differs")
    ldir = directory / "left"
    result, arcs = verify.read_role(ldir, left_plan(trial, base), role, approach_only=True)
    need({p.name for p in ldir.iterdir()} == {
        "profile.json", *(f"arc-{i}.json.gz" for i in range(len(arcs))),
        *({"tnw-refusal.json"} if result["status"] == "tnw-refused" else set()),
    }, "unaccounted forward artifacts")
    return result, arcs


def audit_pair(
    trial: Trial, base: CaseData, directory: Path, m2: tuple[float, float, float], *,
    role: str = "T2", frozen_target: list[str] | None = None,
) -> CaseData:
    """Independently audit raw halves, exact custody and moving ignition/mass."""
    _profile(role)
    need((role == "T2") == (frozen_target is None), "invalid frozen target profile role")
    result, arcs = _read_left(trial, base, directory, role)
    attempts = result["attempted_arcs"]
    common: CaseData = {
        "role": role, "profile": _profile(role), "trial": trial.record(),
        "resource_sha256": _resource(base), "engine_sha256": _engine(base),
        "exact_context_sha256": digest(base), "left_boundaries": result["states"],
        "raw_prefix_sha256": _pins(directory / "left"), "raw_pair_sha256": _pins(directory),
    }
    if result["status"] != "complete":
        need({p.name for p in directory.iterdir()} == {"left", "trial.json"},
             "right dispatched after left refusal")
        return common | {"status": result["status"], "error": result["error"],
                         "attempted_arcs": attempts}
    left = arcs[-1]["history"][-1]
    context = right_plan(trial, base, left, role=role, frozen_target=frozen_target)
    rdir = directory / "right"
    raw = evidence.compressed(rdir / "arc.json.gz")
    reviewed = evidence.check_leg(raw, context, role, "reverse", context["cutoff"],
                                 rdir / "tnw-refusal.json")
    need({p.name for p in directory.iterdir()} == {"left", "right", "trial.json"}
         and {p.name for p in rdir.iterdir()} == (
             {"arc.json.gz", "tnw-refusal.json"} if reviewed["status"] == "tnw-refused"
             else {"arc.json.gz"}), "unaccounted paired artifacts")
    attempts += reviewed["attempted"]
    if reviewed["status"] != "complete":
        return common | {"status": reviewed["status"], "error": reviewed["error"],
                         "attempted_arcs": attempts, "cutoff": context["cutoff"]}
    right = raw["history"][-1]
    need(right["epoch"] == left["epoch"]
         and all(right[k] == left[k] for k in ("mars", "moon", "positions")),
         "right and left exact epoch or ephemeris differ")
    residual = seam(left["vehicle"], right["vehicle"])
    cutoff = decode(context["cutoff"], 7)
    geometry = reviewed["geometry"] | conic(
        reviewed["geometry"], base["seed"]["goal"]["gm_m3_s2"], m2)
    eligible = (geometry["local_approach"] == "incoming-positive-energy"
                and geometry["eccentricity"] > 1
                and geometry["incoming_vinf_m_s"] is not None
                and evidence.tangent(words(trial.controls)) < 0)
    return common | {
        "status": "complete", "attempted_arcs": attempts, "epoch": left["epoch"],
        "residual": residual, "left_state_hex": left["vehicle"],
        "right_state_hex": right["vehicle"], "cutoff": context["cutoff"],
        "right_boundary": {"epoch": {"actual": right["epoch"], "scheduled": right["epoch"]},
                           "state": right["vehicle"]},
        "cutoff_reserve_kg": cutoff[-1] - float.fromhex(base["seed"]["dry_mass_kg_hex"]),
        "geometry": geometry, "eligible": eligible,
        "mass_pass": _under(decode(left["vehicle"], 7)[6:],
                            decode(right["vehicle"], 7)[6:], PROFILE_GATES[2]),
        "seam_pass": evidence.compare(left["vehicle"], right["vehicle"])["pass"],
    }


def compare_profiles(t2: CaseData, t3: CaseData) -> CaseData:
    """Check every available forward boundary and both ignition sides independently."""
    need((t2["role"], t3["role"]) == ROLES
         and t2["profile"] == PROFILES[0] and t3["profile"] == PROFILES[1],
         "profile comparison roles differ")
    need(t2["trial"] == t3["trial"] and t2["resource_sha256"] == t3["resource_sha256"]
         and t2["engine_sha256"] == t3["engine_sha256"],
         "profile command, epochs, phase or native resources differ")
    if "cutoff" in t2 and "cutoff" in t3:
        need(t2["cutoff"] == t3["cutoff"], "profile frozen cutoff differs")
    a, b = t2["left_boundaries"], t3["left_boundaries"]
    checks = verify.paired({"states": a}, {"states": b})
    complete = t2["status"] == t3["status"] == "complete"
    left = right = None
    if complete:
        need(len(a) == len(b) == 4, "profile forward boundaries incomplete")
        left = seam(t2["left_state_hex"], t3["left_state_hex"])
        right = seam(t2["right_state_hex"], t3["right_state_hex"])
        x, y = t2["right_boundary"], t3["right_boundary"]
        need(x["epoch"] == y["epoch"], "reverse profile epoch differs")
        checks.append({"boundary": "right-arrival-ignition", "epoch": x["epoch"],
                       **right, "pass": evidence.compare(
                           t2["right_state_hex"], t3["right_state_hex"])["pass"]})
    passed = complete and all(c["pass"] for c in checks) and len(checks) == 5
    profile_anchor = {"states": {"T2": t2, "T3": t3},
                      "left_profile_spread": left, "right_profile_spread": right}
    return profile_anchor | {"pass": passed, "admitted": passed, "boundaries": checks,
                             "profile_anchor": profile_anchor}


def _confirmation_plan(
    trial: Trial, base: CaseData, left: CaseData, role: str, frozen_target: list[str] | None,
) -> CaseData:
    context = right_plan(trial, base, left, role=role,
                         frozen_target=frozen_target if role == "T3" else None)
    need(frozen_target is None or context["cutoff"] == frozen_target,
         "confirmation frozen cutoff differs from actual T2 mass")
    return context


def confirm_forward(
    trial: Trial, base: CaseData, archive: ArchiveAdmission, manifest: CaseData,
    pair_directory: Path, directory: Path, *, role: str = "T2",
    frozen_target: list[str] | None = None, prefix_base: CaseData | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> None:
    """Continue the verified exact actual forward prefix through one new Mars burn."""
    original = base if prefix_base is None else prefix_base
    _same_context(base, original)
    result, arcs = _read_left(trial, original, pair_directory, role)
    need(result["status"] == "complete", "confirmation lacks a complete actual prefix")
    left = arcs[-1]["history"][-1]
    context = _confirmation_plan(trial, base, left, role, frozen_target)
    prefix = directory / "left"
    prefix.mkdir()
    for path in sorted((pair_directory / "left").iterdir()):
        _publish(prefix / path.name, path.read_bytes())
    write(directory / "trial.json", trial.record())
    write(directory / "reuse.json", {
        "role": role, "resource_sha256": _resource(base),
        "prefix_context_sha256": digest(original), "arrival_context_sha256": digest(base),
        "engine_sha256": _engine(base), "prefix_sha256": _pins(pair_directory / "left"),
        "reused_native_arcs": result["attempted_arcs"],
        "entry": left["vehicle"], "cutoff": context["cutoff"],
    })
    _check_cancelled(cancelled)
    path = directory / "forward"
    path.mkdir()
    setup = native.prepare(archive, manifest)
    require_setup(setup, base)
    _check_cancelled(cancelled)
    publish_arc(path / "arc.json.gz", arrival.evaluate(
        setup, context, role, "forward", left["vehicle"], path))


def _terminal_closure(actual: list[str], target: list[str]) -> CaseData:
    state, expected = decode(actual, 7), decode(target, 7)
    return verify.differences(state, expected) | {
        "pass": _under(state[:3], expected[:3], 1000.0)
        and _under(state[3:6], expected[3:6], 0.01),
    }


def audit_confirmation(
    trial: Trial, base: CaseData, pair_directory: Path, directory: Path, *,
    role: str = "T2", frozen_target: list[str] | None = None,
    prefix_base: CaseData | None = None,
) -> CaseData:
    """Audit prefix reuse, physical continuation and the unchanged terminal gates."""
    original = base if prefix_base is None else prefix_base
    _same_context(base, original)
    source, source_arcs = _read_left(trial, original, pair_directory, role)
    result, arcs = _read_left(trial, original, directory, role)
    need(source["status"] == result["status"] == "complete", "confirmation prefix incomplete")
    pins = _pins(pair_directory / "left")
    need(_pins(directory / "left") == pins and arcs == source_arcs,
         "confirmation reused prefix bytes differ")
    left = arcs[-1]["history"][-1]
    context = _confirmation_plan(trial, base, left, role, frozen_target)
    need(read(directory / "reuse.json") == {
        "role": role, "resource_sha256": _resource(base), "prefix_sha256": pins,
        "prefix_context_sha256": digest(original), "arrival_context_sha256": digest(base),
        "engine_sha256": _engine(base),
        "reused_native_arcs": source["attempted_arcs"],
        "entry": left["vehicle"], "cutoff": context["cutoff"],
    }, "confirmation prefix reuse receipt differs")
    path = directory / "forward"
    raw = evidence.compressed(path / "arc.json.gz")
    reviewed = evidence.check_leg(raw, context, role, "forward", left["vehicle"],
                                 path / "tnw-refusal.json")
    need({p.name for p in directory.iterdir()} - {"verdict.json"} == {
        "trial.json", "reuse.json", "left", "forward"}
         and {p.name for p in path.iterdir()} == (
             {"arc.json.gz", "tnw-refusal.json"} if reviewed["status"] == "tnw-refused"
             else {"arc.json.gz"}), "unaccounted confirmation artifacts")
    if raw["history"]:
        need(all(raw["history"][0][k] == left[k] for k in (
            "epoch", "vehicle", "mars", "moon", "positions")),
            "confirmation actual prefix join differs")
    closure = fixed = endpoint = None
    if reviewed["status"] == "complete":
        endpoint = raw["history"][-1]
        state = decode(endpoint["vehicle"], 7)
        closure = _terminal_closure(endpoint["vehicle"], context["cutoff"])
        if "target_state_si_hex" in base["seed"]:
            fixed = verify.differences(state, decode(base["seed"]["target_state_si_hex"], 6))
    return {
        "role": role, "profile": _profile(role), "status": reviewed["status"],
        "error": reviewed["error"], "trial": trial.record(),
        "resource_sha256": _resource(base), "engine_sha256": _engine(base),
        "cutoff": context["cutoff"],
        "attempted_arcs": int(reviewed["attempted"]),
        "reused_native_arcs": source["attempted_arcs"],
        "raw_prefix_sha256": pins, "raw_confirmation_sha256": {
            k: v for k, v in _pins(directory).items() if k != "verdict.json"},
        "left_boundaries": result["states"], "endpoint": endpoint,
        "terminal_state_hex": None if endpoint is None else endpoint["vehicle"],
        "closure": closure, "fixed_point_difference": fixed,
        "confirmed": closure is not None and closure["pass"],
    }



def compare_confirmations(t2: CaseData, t3: CaseData | None) -> CaseData:
    """Require both terminal closures and all original cross-profile boundary gates."""
    if t3 is None:
        return {"confirmed": False, "pass": False, "boundaries": [],
                "profiles": {"T2": t2}, "reason": "T3 confirmation not reached",
                "attempted_arcs": t2["attempted_arcs"],
                "reused_native_arcs": t2["reused_native_arcs"]}
    need((t2["role"], t3["role"]) == ROLES
         and t2["profile"] == PROFILES[0] and t3["profile"] == PROFILES[1],
         "confirmation comparison roles differ")
    need(t2["trial"] == t3["trial"] and t2["cutoff"] == t3["cutoff"]
         and t2["resource_sha256"] == t3["resource_sha256"]
         and t2["engine_sha256"] == t3["engine_sha256"],
         "confirmation command, target or native lineage differs")
    a, b = list(t2["left_boundaries"]), list(t3["left_boundaries"])
    for row, boundaries in ((t2, a), (t3, b)):
        endpoint = row["endpoint"]
        if endpoint is not None:
            boundaries.append({"epoch": {"actual": endpoint["epoch"], "scheduled": endpoint["epoch"]},
                               "state": endpoint["vehicle"]})
    checks = verify.paired({"states": a}, {"states": b})
    passed = (t2["confirmed"] and t3["confirmed"] and len(a) == len(b) == 5
              and all(check["pass"] for check in checks))
    return {"confirmed": passed, "pass": passed, "boundaries": checks,
            "profiles": {"T2": t2, "T3": t3},
            "attempted_arcs": t2["attempted_arcs"] + t3["attempted_arcs"],
            "reused_native_arcs": t2["reused_native_arcs"] + t3["reused_native_arcs"]}
