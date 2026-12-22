"""Read and authenticate the exact E33 scenario and audited E36 A-9 anchor."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import cast

from .. import explorer
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e33 import native
from ..research_e33.admission import load_archive
from ..research_e36 import audit as e36_audit
from ..research_e36.trial import CaseData, Command, T2, T3, admit_command, archived_seed, decode, digest, words

PINS = {
    "inputs.json": "56da439c45b28338e398952f3b66ddc45c9f3bfcb84a2460fb2c2ef703a67053",
    "process.json": "bd2cd605a8047aff017539dc654c8ee679bc22a998b2ccd4462f9cf915013c31",
    "audit.json": "0be32c0d97b66919aa09aaaf7a10c05c3820cea98f1c223b2c54aca7bfc35ea0",
    "T2-A-9/row.json.gz": "5443e1d17ad7b63cd1d4a51db0b60d6f464f0156a03c5151cf3a5e7d10dabd2c",
    "T3-A-9/row.json.gz": "2ae2f78fd6d9b9b9339669985abb80decc4b2d924643770cc15dcb36e66f5064",
}
ROLES = ("T2", "T3")
PROFILES = (T2, T3)
BOUNDARIES = ("departure-ignition", "departure-cutoff", "one-day", "arrival-ignition", "arrival-cutoff")
ARCS = ("departure-burn", "day-coast", "transit-coast", "arrival-burn")
ORIGIN_SLOTS = (0, 1, 3, 2)  # Keep the qualified lunar and Mars TNW bindings.
SETTINGS = ("departure-burn", "coast", "coast", "arrival-burn")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"E37: {message}")


def read(path: Path) -> CaseData:
    raw = path.read_bytes()
    result = json.loads(raw)
    require(isinstance(result, dict) and encode(result) == raw, f"noncanonical receipt {path.name}")
    return result


def anchor(repo: Path) -> CaseData:
    """Saved-only admission; no SPICE, spacecraft dynamics or altered historical hashes."""
    source = repo / "docs/adr/experiments/0435"
    for name, sha in PINS.items():
        require(file_sha256(source / name) == sha, f"E36 anchor digest differs: {name}")
    evidence, result, process = (read(source / name) for name in ("inputs.json", "audit.json", "process.json"))
    require(process["status"] == "returned" and result["confirmed"] is True and result["finalist"] == "A-9"
            and result["counts"] == {"arcs": 38, "cases": 19} and result["blocked"] is False,
            "E36 did not confirm the requested initializer")
    original = archived_seed(repo)
    archive = load_archive(repo)
    evidence_seed = evidence["seed"]
    require(all(original[k] == evidence_seed[k] for k in (
        "candidate_id", "epochs_tdb_s_hex", "initial_state_si_hex", "target_state_si_hex", "goal",
        "controls_hex", "archive_sha256", "initial_mass_kg_hex", "dry_mass_kg_hex", "thrust_n_hex", "isp_s_hex",
    )) and digest(evidence["manifest"]["forces"]) == original["resources"]["force_resources_sha256"],
            "archived candidate, scenario or forces differ")
    command, = (c for c in evidence["commands"] if c["id"] == "A-9")
    controls = decode(command["controls_hex"], 6)
    start, expected_cutoff, ignition, finish = decode(original["epochs_tdb_s_hex"], 4)
    cutoff, day, _ = admit_command(original["candidate_id"], archive.scenario.spacecraft, start, finish,
                                   Command("A-9", controls))
    require(cutoff == expected_cutoff and finish - controls[5] == ignition
            and command["controls_hex"][2:] == original["controls_hex"][2:], "original burn spans or arrival differ")
    reference = evidence["reference"]
    e36_audit.check_reference(reference, original)
    radii = {s["body"]: s["guard_radius_m"] for s in evidence["manifest"]["forces"]["collision"]["surfaces"]}
    prefix: CaseData = {}
    for role, profile in zip(ROLES, PROFILES, strict=True):
        relative = f"{role}-A-9/row.json.gz"
        require(process["digests"][relative] == PINS[relative], "profile bytes absent from E36 process")
        raw = gzip.decompress((source / relative).read_bytes())
        row = json.loads(raw)
        require(encode(row) == raw and row["status"] == "complete", "E36 row is not a canonical completion")
        measured = e36_audit.check_row(row, command, profile, evidence_seed, reference, radii,
                                       source / f"{role}-A-9/tnw-refusal.json")
        require(measured is not None and measured["eligible"] is True, "E36 anchor does not pass its retained audit")
        burn, coast = row["arcs"]
        prefix[role] = {
            "epochs": [*burn["native_epochs"], coast["native_epochs"][-1]],
            "states": [burn["history"][0]["vehicle"], burn["end_si_hex"], coast["end_si_hex"]],
        }
    return {"controls_hex": command["controls_hex"], "epochs": words((start, cutoff, day, ignition, finish)),
            "prefix": prefix, "reference": reference, "pins": PINS, "archive_sha256": archive.sha256}


def ideal_m2(saved: CaseData) -> CaseData:
    """Extend only the original ideal heliocentric arc to the two planned Mars epochs."""
    start, _, _, ignition, cutoff = decode(saved["epochs"], 5)
    reference = saved["reference"]
    initial = cast(explorer.Cartesian6, decode(reference["initial_heliocentric_si_hex"], 6))
    mu = float.fromhex(reference["solar_gm_m3_s2_hex"])
    samples = {}
    for name, epoch in (("arrival-ignition", ignition), ("arrival-cutoff", cutoff)):
        body = native._geometric_state("Sun", epoch)
        sun = (*body.position_m, *body.velocity_m_s)
        local = explorer.propagate_two_body(initial, epoch - start, mu)
        samples[name] = {"sun": words(sun), "local": words(local),
                         "state": words(tuple(x + y for x, y in zip(sun, local, strict=True)))}
    return samples
