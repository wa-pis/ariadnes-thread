"""Saved-only E41 custody of E40's accepted continuous command and native row."""

from __future__ import annotations

from copy import deepcopy
import math
from pathlib import Path, PurePosixPath

from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33.admission import ArchiveAdmission, load_archive
from ..research_e36.trial import CaseData, decode, digest, words
from ..research_e37.inputs import read
from ..research_e38.evidence import verify_context
from ..research_e40.__main__ import BASE, SCHEMA, admit_saved
from ..research_e40.anchor import E39, PROFILE_GATES, seam
from ..research_e40.branch import audit_trial, make_trial
from ..research_e40.response import Probe

ROOT = Path("docs/adr/experiments/0443")
QUALIFICATION = Path("docs/adr/experiments/0442-seam-qualification.json")
QUALIFICATION_SHA256 = (
    "c2a889c74ad176e4632bdbb266fca5c2930db32bf06949983557d3002295989e"
)
E40 = {
    "request.json": "b4704d701625cd980387bb3368a604ab0d470558db8902fd33ad2e3f868b771f",
    "base.json": "69385b34a565e640832be946414befc3602cd6f955ac98499d647525661fd7a6",
    "process.json": "3409f3f456fa30753f4b1adb30ae0b5bbc42684b9742734098d855471a862a0f",
    "audit.json": "c6ebcf5d5aaea202a79b5c9938f954d6b4049b4066745772a208b202b85b7c47",
    "rows/correction/trial.json": "1b03af94d675f36cb945bdedcd329c9cacce1d76582dc7f5ab97eaadcd4abcd7",
}
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ANCILLARY = {
    ".gitattributes": "06ba2d5db36c4f5334da5d4234d3a5034b1d926b17d2c517cd134ce4d9ce5235",
    "audit.err": EMPTY_SHA256,
    "audit.out": EMPTY_SHA256,
    "native.err": "1397844b0149dcafb73bfb3273ae8071dfffc7c14990efbae4732665ba63c1a6",
    "native.out": EMPTY_SHA256,
    "preflight.json": "9f5625c9b89cd2d983a3b608cf5f93cb71c16c371b9f0215cef9789a3c2d91c8",
}
RAW_FILE_COUNT = 185
CONVENTION = "SI, SSB origin, J2000 orientation; TDB seconds since J2000"


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(f"E41 anchor: {message}")


def _path(root: Path, name: str) -> Path:
    """Admit canonical relative file names without following a symbolic link."""
    relative = PurePosixPath(name)
    need(
        isinstance(name, str)
        and bool(relative.parts)
        and not relative.is_absolute()
        and str(relative) == name
        and all(part not in (".", "..") for part in relative.parts)
        and "\\" not in name,
        "unsafe retained path",
    )
    current = root
    need(
        current.is_dir() and not current.is_symlink(), "linked or missing archive root"
    )
    for component in relative.parts:
        current = current / component
        need(not current.is_symlink(), f"linked retained path: {name}")
    return current


def _pin(root: Path, name: str, expected: str) -> None:
    path = _path(root, name)
    need(path.is_file() and is_sha256(expected), f"missing retained file: {name}")
    need(file_sha256(path) == expected, f"retained digest differs: {name}")


def _inventory(root: Path, raw: CaseData) -> dict[str, str]:
    need(
        type(raw) is dict and len(raw) == RAW_FILE_COUNT,
        "raw process inventory differs",
    )
    for name, pin in raw.items():
        need(type(name) is str and is_sha256(pin), "invalid raw process inventory")
        _path(root, name)
    need(
        all(raw.get(name) == pin for name, pin in E40.items() if name in raw)
        and all(
            raw.get(name) == E40[name]
            for name in ("request.json", "base.json", "rows/correction/trial.json")
        )
        and "process.json" not in raw
        and "audit.json" not in raw,
        "process receipt linkage differs",
    )
    expected = (
        raw | ANCILLARY | {name: E40[name] for name in ("process.json", "audit.json")}
    )
    directories = {
        str(parent)
        for name in expected
        for parent in PurePosixPath(name).parents
        if str(parent) != "."
    }
    actual_files, actual_directories = set(), set()
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        need(not path.is_symlink(), f"linked retained artifact: {name}")
        if path.is_file():
            actual_files.add(name)
        elif path.is_dir():
            actual_directories.add(name)
        else:
            need(False, f"unsupported retained artifact: {name}")
    need(actual_files == set(expected), "missing or extra retained artifacts")
    need(actual_directories == directories, "missing or extra retained directories")
    for name, pin in expected.items():
        _pin(root, name, pin)
    return dict(raw)


def _lineage(
    repo: Path, base: CaseData, qualification: CaseData, archive: ArchiveAdmission
) -> CaseData:
    """Authenticate saved resources and unchanged shared sources, without native work."""
    seed, manifest = base["seed"], base["manifest"]
    need(
        archive.as_record() == seed["archive"]
        and archive.sha256 == seed["archive_sha256"] == qualification["archive_sha256"]
        and qualification["schema"] == SCHEMA
        and qualification["source_receipts"] == E39
        and qualification["inputs"] == {k: manifest[k] for k in ("runtime", "sources")}
        and qualification["baseline_sha256"] == file_sha256(repo / BASE)
        and all(
            qualification.get(key) is True
            for key in ("portable_passed", "live_passed", "armed_cold_passed")
        )
        and qualification.get("retained_executed") is False,
        "qualification or underlying archive differs",
    )
    resources = seed["resources"]
    need(
        resources["position_unit"] == "m"
        and resources["velocity_unit"] == "m/s"
        and resources["time_scale"] == "TDB seconds since J2000"
        and resources["aberration"] == "NONE"
        and resources["kernels"] == seed["archive"]["kernels"]
        and digest(resources) == seed["resources_sha256"],
        "resource conventions or kernel lineage differ",
    )
    for name, pin in manifest["sources"].items():
        need(
            name.startswith("src/space_nav/") and name.endswith(".py"),
            "foreign shared source path",
        )
        _pin(repo, name, pin)
    return {
        "archive_sha256": archive.sha256,
        "force_resources_sha256": resources["force_resources_sha256"],
        "runtime_sha256": resources["runtime_sha256"],
        "retained_source_sha256": resources["source_sha256"],
        "retained_qualification_sha256": resources["qualification_sha256"],
        "shared_sources": deepcopy(manifest["sources"]),
        "kernels": deepcopy(resources["kernels"]),
        "shared_source_bytes_match": True,
        "current_complete_source_inventory_claimed": False,
    }


def admit(repo: Path) -> CaseData:
    """Admit the exact E40 T2 center in SI, SSB/J2000 and TDB; no science dispatch."""
    repo = repo.absolute()
    root = _path(repo, ROOT.as_posix())
    for name, pin in E40.items():
        _pin(root, name, pin)
    _pin(repo, QUALIFICATION.as_posix(), QUALIFICATION_SHA256)
    request, bundle, process, audit = (
        read(root / name)
        for name in ("request.json", "base.json", "process.json", "audit.json")
    )
    qualification = read(repo / QUALIFICATION)
    need(
        request == {"stage": "E40.3", "qualification_sha256": QUALIFICATION_SHA256}
        and process["status"] == "returned"
        and type(process["elapsed_s"]) in (int, float)
        and math.isfinite(process["elapsed_s"])
        and process["elapsed_s"] >= 0
        and audit["outcome"] == "first-step-confirmed"
        and audit["step"]["confirmed"] is True
        and audit["step"]["local_capture_eligible"] is True
        and audit["physical_validation"] is False
        and audit["orbit_closure"] is False
        and audit["elapsed_s"] == process["elapsed_s"],
        "retained process or accepted outcome differs",
    )
    original, old_base, _ = admit_saved(repo)
    base = bundle["base"]
    need(
        original["state_convention"] == CONVENTION
        and bundle["baseline_sha256"] == file_sha256(repo / BASE)
        and base["saved"] == old_base["saved"],
        "original seam, conventions or base differs",
    )
    verify_context(base, old_base["saved"], QUALIFICATION_SHA256)
    archive = load_archive(repo)
    lineage = _lineage(repo, base, qualification, archive)
    proposal = audit["proposal"]
    need(proposal["admitted"] is True, "retained correction proposal was refused")
    offsets = decode(proposal["offset_hex"], 7)
    probe = Probe("correction", offsets)
    center = words(probe.controls(original["controls_and_phase_hex"]))
    trial = make_trial(probe, original, base)
    need(trial is not None, "retained correction is analytically inadmissible")
    if trial is None:
        raise AssertionError("unreachable")
    frozen = read(root / "rows/correction/trial.json")
    need(
        frozen == trial.record() == audit["step"]["physical_trial"]["trial"]
        and all(
            trial.epochs[i].hex() == original["epochs_tdb_s_hex"][i] for i in (0, 2, 4)
        ),
        "continuous proposal, physical commands or mission epochs differ",
    )
    directory = root / "rows/correction"
    row = audit_trial(trial, base, directory, archive.candidate.arrival_v_infinity_m_s)
    need(
        encode(row) == encode(audit["step"]["physical_trial"])
        and row["status"] == "complete"
        and row["eligible"] is True
        and row["epoch"] == frozen["epochs"][3]
        and row["cutoff_reserve_kg"] > 0
        and row["residual"] == seam(row["left_state_hex"], row["right_state_hex"])
        and row["residual"]["mass_kg"] <= PROFILE_GATES[2],
        "retained correction raw audit differs",
    )
    raw_pins = _inventory(root, process["digests"])
    receipts = {
        "E40": dict(E40),
        "E40_qualification": QUALIFICATION_SHA256,
        "native_artifacts": raw_pins,
        "prior": deepcopy(original["source_receipts"]),
    }
    anchor = {
        "candidate": original["candidate"],
        "departure": original["departure"],
        "arrival": original["arrival"],
        "state_convention": CONVENTION,
        "science_dispatches": 0,
        "controls_and_phase_hex": center,
        "epochs_tdb_s_hex": frozen["epochs"],
        "states": {"T2": row},
        "source_receipts": receipts,
    }
    return {
        "anchor": anchor,
        "center_hex": center,
        "trial": frozen,
        "retained_t2": row,
        "retained_t2_path": str(directory),
        "base": base,
        "original_base": base,
        "source_receipts": receipts,
        "resource_lineage": lineage,
    }
