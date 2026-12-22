"""Re-use native E37/E38 arcs and reconstruct the paired seam independently."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import gzip
import math
from pathlib import Path

from .anchor import PROFILE_GATES, need, seam
from .response import Probe
from .. import trajectory
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode
from ..research_e33 import native
from ..research_e33.admission import ArchiveAdmission
from ..research_e36.trial import CaseData, decode, words
from ..research_e37 import flight as forward, verify
from ..research_e37.inputs import read
from ..research_e38 import evidence, flight as reverse
from ..research_e38.__main__ import write
from ..research_e39.screen import conic
from ..research_orbit_audit import _binary_target, oracle_target

ROLE = "T2"


@dataclass(frozen=True, slots=True)
class Trial:
    controls: tuple[float, ...]
    epochs: tuple[float, ...]
    phase_rad: float
    analytic_reserve_kg: float

    def record(self) -> CaseData:
        return {
            "controls_hex": words(self.controls),
            "epochs": words(self.epochs),
            "phase_hex": self.phase_rad.hex(),
            "analytic_reserve_kg": self.analytic_reserve_kg,
            "time_margins_s": [
                b - a for a, b in zip(self.epochs[:-1], self.epochs[1:], strict=True)
            ],
            "elevation_margins_rad": [
                math.pi / 2 - abs(self.controls[i]) for i in (1, 4)
            ],
        }


def make_trial(probe: Probe, anchor: CaseData, base: CaseData) -> Trial | None:
    raw = probe.controls(anchor["controls_and_phase_hex"])
    first, _, day, _, cutoff = decode(anchor["epochs_tdb_s_hex"], 5)
    az = []
    for value in (raw[0], raw[3]):
        w = math.remainder(value, math.tau)
        az.append(-math.pi if w == math.pi else w)
    controls = (az[0], raw[1], raw[2], az[1], raw[4], raw[5])
    epochs = (first, first + raw[2], day, cutoff - raw[5], cutoff)
    seed = base["seed"]
    m0, dry, q = (
        Fraction(float.fromhex(k))
        for k in (
            seed["initial_mass_kg_hex"],
            seed["dry_mass_kg_hex"],
            base["mass_rate"],
        )
    )
    tau = sum((Fraction(raw[i]) for i in (2, 5)), Fraction(0))
    reserve = m0 - q * tau - dry
    represented = (
        Fraction(epochs[1]) - Fraction(first) + Fraction(cutoff) - Fraction(epochs[3])
    )
    if not (
        all(a < b for a, b in zip(epochs[:-1], epochs[1:], strict=True))
        and all(abs(raw[i]) <= math.pi / 2 for i in (1, 4))
        and reserve > 0
        and m0 - q * represented > dry
        and raw[2] > 0
        and raw[5] > 0
    ):
        return None
    return Trial(controls, epochs, raw[6] % math.tau, float(reserve))


def left_plan(trial: Trial, base: CaseData) -> CaseData:
    return {
        "seed": base["seed"],
        "manifest": base["manifest"],
        "saved": {"epochs": words(trial.epochs), "controls_hex": words(trial.controls)},
    }


def right_plan(trial: Trial, base: CaseData, left: CaseData) -> CaseData:
    controls = left_plan(trial, base)["saved"]
    need(left["epoch"] == controls["epochs"][3], "left ignition epoch differs")
    state, _ = _binary_target(base["seed"]["goal"], trial.phase_rad)
    ignition, stop = trial.epochs[3:]
    mass = float.fromhex(left["vehicle"][-1]) - float.fromhex(base["mass_rate"]) * (
        stop - ignition
    )
    need(
        mass > float.fromhex(base["seed"]["dry_mass_kg_hex"]),
        "represented arrival burn exhausts reserve",
    )
    return base | {
        "cutoff": words((*state, mass)),
        "saved": {"saved": controls, "left": {ROLE: left}},
    }


def publish_arc(path: Path, row: CaseData) -> None:
    _publish(path, gzip.compress(encode(row), mtime=0))


def fly(
    trial: Trial,
    base: CaseData,
    archive: ArchiveAdmission,
    manifest: CaseData,
    directory: Path,
) -> None:
    """Write all attempted arcs; no numerical substitute on refusal."""
    vehicle = archive.scenario.spacecraft
    candidate = archive.candidate.candidate_id
    need(
        trajectory._prepare_burn_controls(
            candidate, vehicle, trial.epochs[0], trial.epochs[-1], trial.controls
        )
        == trial.controls,
        "native control admission differs",
    )
    ldir = directory / "left"
    ldir.mkdir()
    left_setup = native.prepare(archive, manifest)
    require_setup(left_setup, base)
    row = forward.evaluate(
        left_setup,
        left_plan(trial, base)["saved"],
        evidence.PROFILES[0],
        ldir,
        lambda i, a: publish_arc(ldir / f"arc-{i}.json.gz", a),
        approach_only=True,
    )
    write(ldir / "profile.json", row)
    if row["status"] != "complete":
        return
    lsample = evidence.compressed(ldir / "arc-2.json.gz")["history"][-1]
    ctx = right_plan(trial, base, lsample)
    rdir = directory / "right"
    rdir.mkdir()
    right_setup = native.prepare(archive, manifest)
    require_setup(right_setup, base)
    arc = reverse.evaluate(right_setup, ctx, ROLE, "reverse", ctx["cutoff"], rdir)
    publish_arc(rdir / "arc.json.gz", arc)


def require_setup(setup: native.NativeSetup, base: CaseData) -> None:
    need(
        setup.seed.as_record() == base["seed"] and setup.manifest == base["manifest"],
        "trial resource drift",
    )


def audit_trial(
    trial: Trial, base: CaseData, directory: Path, m2: tuple[float, float, float]
) -> CaseData:
    """Read shared per-arc witnesses, rebuild the split and review the signed residual."""
    ldir, rdir = directory / "left", directory / "right"
    lp = left_plan(trial, base)
    forward_result, arcs = verify.read_role(ldir, lp, ROLE, approach_only=True)
    need(
        {p.name for p in ldir.iterdir()}
        == {
            "profile.json",
            *(f"arc-{i}.json.gz" for i in range(len(arcs))),
            *(
                {"tnw-refusal.json"}
                if forward_result["status"] == "tnw-refused"
                else set()
            ),
        },
        "unaccounted forward artifacts",
    )
    attempts = forward_result["attempted_arcs"]
    if forward_result["status"] != "complete":
        need(
            {p.name for p in directory.iterdir()} == {"left", "trial.json"},
            "right dispatched after left refusal",
        )
        return {
            "status": forward_result["status"],
            "error": forward_result["error"],
            "attempted_arcs": attempts,
        }
    left = arcs[-1]["history"][-1]
    ctx = right_plan(trial, base, left)
    raw = evidence.compressed(rdir / "arc.json.gz")
    rr = evidence.check_leg(
        raw, ctx, ROLE, "reverse", ctx["cutoff"], rdir / "tnw-refusal.json"
    )
    need(
        {p.name for p in directory.iterdir()} == {"left", "right", "trial.json"}
        and {p.name for p in rdir.iterdir()}
        == (
            {"arc.json.gz", "tnw-refusal.json"}
            if rr["status"] == "tnw-refused"
            else {"arc.json.gz"}
        ),
        "unaccounted paired artifacts",
    )
    attempts += rr["attempted"]
    if rr["status"] != "complete":
        return {
            "status": rr["status"],
            "error": rr["error"],
            "attempted_arcs": attempts,
        }
    cutoff = decode(ctx["cutoff"], 7)
    oracle, _ = oracle_target(base["seed"]["goal"], trial.phase_rad)
    target = tuple(map(float, oracle))
    need(
        math.dist(cutoff[:3], target[:3]) <= 1e-3
        and math.dist(cutoff[3:6], target[3:6]) <= 1e-6,
        "cutoff target oracle differs",
    )
    right = raw["history"][-1]
    need(
        right["epoch"] == left["epoch"]
        and all(right[k] == left[k] for k in ("mars", "moon", "positions")),
        "right and left exact epoch or ephemeris differ",
    )
    r = seam(left["vehicle"], right["vehicle"])
    need(
        r["mass_kg"] <= PROFILE_GATES[2], "continuous linked mass fails precision gate"
    )
    geometry = rr["geometry"] | conic(
        rr["geometry"], base["seed"]["goal"]["gm_m3_s2"], m2
    )
    eligible = (
        geometry["local_approach"] == "incoming-positive-energy"
        and geometry["eccentricity"] > 1
        and geometry["incoming_vinf_m_s"] is not None
        and evidence.tangent(words(trial.controls)) < 0
    )
    return {
        "status": "complete",
        "attempted_arcs": attempts,
        "epoch": left["epoch"],
        "residual": r,
        "left_state_hex": left["vehicle"],
        "right_state_hex": right["vehicle"],
        "cutoff": ctx["cutoff"],
        "cutoff_reserve_kg": cutoff[-1]
        - float.fromhex(base["seed"]["dry_mass_kg_hex"]),
        "geometry": geometry,
        "eligible": eligible,
        "trial": trial.record(),
    }


def checked_base(repo: Path, manifest: CaseData, archive: ArchiveAdmission) -> CaseData:
    """Revalidate the pinned force model before execution and bind stored operands."""
    old = read(repo / "docs/adr/experiments/0441/inputs.json")["base"]
    setup = native.prepare(archive, manifest)
    current = evidence.freeze(
        old["saved"],
        setup.seed.as_record(),
        setup.manifest,
        float.fromhex(old["mass_rate"]),
        float.fromhex(old["runtime_tangent"]),
    )
    evidence.verify_context(current, old["saved"], manifest["qualification_sha256"])
    return current
