"""E40.1 saved-only seam check from E37 and E39 native state words."""

from decimal import Decimal, localcontext
import math
from pathlib import Path

from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e33.admission import load_archive
from space_nav.research_e36.trial import CaseData, decode, words
from space_nav.research_e37.inputs import read
from space_nav.research_e38 import evidence as left_archive
from space_nav.research_e39.screen import (
    Case,
    anchor as e38_anchor,
    context_for,
    reviewed_leg,
)

E39 = {
    "inputs.json": "b9be4a10247152daec3309b349ee6341b1ff1da68ffe7824795d9c6e72f62a14",
    "process.json": "76b194b45a1d61c4fd45b1ddb1ed8fbf585de57a403201933acafeb99f32e067",
    "audit.json": "77147ea8365675ae2c5dd3cefcb14aecba08afe8aead7dec79235f713d807dc8",
}
PROFILE_GATES = (10.0, 0.0001, 0.000001)


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(f"E40: {message}")


def seam(left: list[str], right: list[str]) -> CaseData:
    """Subtract exact stored binary64 operands without an intermediate rounded subtraction."""
    x, y = decode(left, 7), decode(right, 7)
    with localcontext() as ctx:
        ctx.prec = 100
        delta = [Decimal(a) - Decimal(b) for a, b in zip(x, y, strict=True)]
        pos, vel = [
            sum(v * v for v in group).sqrt() for group in (delta[:3], delta[3:6])
        ]
    direct = [a - b for a, b in zip(x, y, strict=True)]
    need(
        words(tuple(direct)) == words(tuple(map(float, delta)))
        and abs(float(pos) - math.dist(x[:3], y[:3])) <= math.ulp(float(pos))
        and abs(float(vel) - math.dist(x[3:6], y[3:6])) <= math.ulp(float(vel)),
        "binary64 and Decimal seam differ",
    )
    return {
        "signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": words(tuple(direct)),
        "position_m": float(pos),
        "speed_m_s": float(vel),
        "mass_kg": abs(float(delta[6])),
    }


def saved(repo: Path) -> CaseData:
    root = repo / "docs/adr/experiments/0441"
    for filename, digest in E39.items():
        need(
            file_sha256(root / filename) == digest, f"source digest differs: {filename}"
        )
    data, process, audit = (read(root / name) for name in E39)
    need(
        process["status"] == "returned"
        and process["digests"]["inputs.json"] == E39["inputs.json"]
        and audit["confirmed"] is True
        and audit["disposition"] == "confirmed-local-initializer"
        and audit["finalist"] == "p06-a2"
        and audit["conventions"]["state"] == "SI, SSB/J2000"
        and audit["conventions"]["epoch"] == "TDB seconds since J2000",
        "archive status, frame or epoch",
    )
    base = data["base"]
    previous = e38_anchor(repo)
    left = left_archive.anchor(repo)
    need(previous["saved"] == left == base["saved"], "ancestry differs")
    left_archive.verify_context(base, left, base["manifest"]["qualification_sha256"])
    (row,) = (r for r in audit["rows"] if r["case"]["id"] == "p06-a2")
    case = Case("p06-a2", math.pi, -180, -15)
    need(
        row["case"] == case.record() and row["eligible"] is True,
        "finalist control differs",
    )
    context = context_for(base, case)
    controls = context["saved"]["saved"]["controls_hex"]
    epochs = left["saved"]["epochs"]
    need(
        controls[:3] == left["saved"]["controls_hex"][:3]
        and controls[5] == left["saved"]["controls_hex"][5]
        and (float.fromhex(epochs[-1]) - float.fromhex(controls[5])).hex() == epochs[3],
        "A-9 or ignition differs",
    )
    m2 = load_archive(repo).candidate.arrival_v_infinity_m_s
    states = {}
    raw_pins = {}
    e37_process = read(repo / "docs/adr/experiments/0437/process.json")
    for role in ("T2", "T3"):
        left_sample = left["left"][role]
        rel = f"arcs/p06-a2/{role}-reverse/arc.json.gz"
        path = root / rel
        pin = process["digests"][rel]
        need(file_sha256(path) == pin, "right arc bytes differ")
        raw = left_archive.compressed(path)
        right = raw["history"][-1]
        normalized = reviewed_leg(
            raw,
            context,
            case,
            role,
            "reverse",
            context["cutoff"],
            data["reference"],
            m2,
            path.parent,
        )
        measured = row if role == "T2" else audit["comparison"]["T3_reverse"]
        need(
            normalized["eligible"]
            and normalized["end"] == measured["end"]
            and left_sample["epoch"] == right["epoch"] == epochs[3]
            and left_sample["mars"] == right["mars"]
            and left_sample["positions"] == right["positions"],
            "epoch, ephemeris, local eligibility or right join differs",
        )
        s = seam(left_sample["vehicle"], right["vehicle"])
        need(s["mass_kg"] <= PROFILE_GATES[2], "seam mass exceeds gate")
        archived_left = f"{role}/arc-2.json.gz"
        raw_pins[role] = {
            "E37_left": e37_process["digests"][archived_left],
            "E39_right": pin,
        }
        states[role] = {
            "left_state_hex": left_sample["vehicle"],
            "right_state_hex": right["vehicle"],
            "residual": s,
        }
    left_pair = seam(states["T2"]["left_state_hex"], states["T3"]["left_state_hex"])
    right_pair = seam(states["T2"]["right_state_hex"], states["T3"]["right_state_hex"])
    for pair in (left_pair, right_pair):
        need(
            all(
                pair[k] <= gate
                for k, gate in zip(
                    ("position_m", "speed_m_s", "mass_kg"), PROFILE_GATES, strict=True
                )
            ),
            "profile spread exceeds unchanged numerical gates",
        )
    return {
        "candidate": "d0004-t0001",
        "departure": "A-9",
        "arrival": "p06-a2",
        "state_convention": "SI, SSB origin, J2000 orientation; TDB seconds since J2000",
        "science_dispatches": 0,
        "epochs_tdb_s_hex": epochs,
        "controls_and_phase_hex": [*controls, math.pi.hex()],
        "source_receipts": {
            "E37": left_archive.PINS,
            "E39": E39,
            "native_arcs": raw_pins,
        },
        "states": states,
        "left_profile_spread": left_pair,
        "right_profile_spread": right_pair,
    }
