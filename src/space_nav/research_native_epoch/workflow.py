"""One qualified two-arc diagnostic and saved-only evidence review."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import ExitStack
import gzip
import hashlib
from pathlib import Path
from typing import Protocol

from . import inputs
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode
from ..research_e33 import native
from ..research_e33.admission import ArchiveAdmission, load_archive
from ..research_e36.trial import CaseData
from ..research_e37 import flight, verify
from ..research_e37.inputs import PROFILES, read, require
from ..research_e38 import evidence
from ..research_e38.__main__ import write


class Boundary(Protocol):
    """Inject data and evaluation; production admission and sequencing stay shared."""

    def saved(self, repo: Path) -> CaseData: ...
    def archive(self, repo: Path) -> ArchiveAdmission: ...
    def inputs(self, repo: Path) -> CaseData: ...
    def git(self, repo: Path, *args: str) -> bytes: ...
    def prepare(self, manifest: CaseData, archive: ArchiveAdmission,
                bundle: CaseData) -> tuple[native.NativeSetup, CaseData]: ...
    def evaluate(self, setup: native.NativeSetup, saved: CaseData, profile: str,
                 directory: Path, retain: Callable[[int, CaseData], None], *,
                 approach_only: bool, stop_after_day: bool) -> CaseData: ...


class NativeBoundary:
    """Real resource preparation is the sole ephemeris boundary."""

    saved = staticmethod(inputs.admit)
    archive = staticmethod(load_archive)
    inputs = staticmethod(native.qualification_inputs)
    evaluate = staticmethod(flight.evaluate)

    @staticmethod
    def git(repo: Path, *args: str) -> bytes:
        import subprocess

        return subprocess.check_output(["git", "-C", str(repo), *args])

    @staticmethod
    def prepare(manifest: CaseData, archive: ArchiveAdmission,
                bundle: CaseData) -> tuple[native.NativeSetup, CaseData]:
        setup = native.prepare(archive, manifest)
        old = bundle["original_base"]
        base = evidence.freeze(old["saved"], setup.seed.as_record(), setup.manifest,
                               float.fromhex(old["mass_rate"]), float.fromhex(old["runtime_tangent"]))
        evidence.verify_context(base, old["saved"], manifest["qualification_sha256"])
        return setup, base


def scientific_prefix(arc: CaseData) -> CaseData:
    """The original scientific payload is the comparator, not a reset state."""
    return {key: arc[key] for key in (
        "name", "settings", "entry", "attempted", "complete", "native_epochs", "end",
        "origin", "checks", "history", "last_admissible", "first_rejected", "termination_samples",
    )}


def saved_plan(bundle: CaseData) -> CaseData:
    """Describe the exact two-arc scope; never emit optimization or response work."""
    trial = bundle["trial"]
    return {"case": "case-00000039", "profile": PROFILES[0],
            "controls_hex": trial["controls_hex"], "epochs": trial["epochs"],
            "phase_hex": trial["phase_hex"], "reference_burn_sha256":
            hashlib.sha256(encode(bundle["burn"])).hexdigest(),
            "arcs": ["departure-burn", "day-coast"], "last_accepted": bundle["last_accepted"],
            "scientific_closure": False}


def collect(root: Path, bundle: CaseData, base: CaseData, setup: native.NativeSetup,
            boundary: Boundary, identity: CaseData) -> None:
    """Carry a fresh departure into its conditional coast and stop after that arc."""
    from .capture import CaptureSession

    folder = root / "flight"
    folder.mkdir()
    capture_dir = root / "epoch-capture"
    capture_dir.mkdir()
    saved = {k: bundle["trial"][k] for k in ("epochs", "controls_hex")}
    records: list[CaseData] = []
    prefix_match: bool | None = None
    session = CaptureSession(capture_dir, identity, qualifier=lambda: bundle["clock"])
    first_error = None
    row = None

    def cancelled() -> None:
        if (root / "cancel.request").exists():
            raise KeyboardInterrupt("E42 cancelled before next native arc")

    with ExitStack() as stack:
        stack.enter_context(session)
        seed = base["seed"]
        initial = [*seed["initial_state_si_hex"], seed["initial_mass_kg_hex"]]
        stack.enter_context(session.bind_arc(
            "departure-burn", incoming=initial, origin=initial[:3], metadata={
                "index": 0, "profile": PROFILES[0], "start_epoch_tdb_s_hex": saved["epochs"][0],
                "end_epoch_tdb_s_hex": saved["epochs"][1]}))

        def retain(index: int, record: CaseData) -> None:
            nonlocal prefix_match
            records.append(record)
            _publish(folder / f"arc-{index}.json.gz", gzip.compress(encode(record), mtime=0))
            if index == 0 and record["complete"]:
                prefix_match = scientific_prefix(record) == scientific_prefix(bundle["burn"])
                write(root / "prefix.json", {"match": prefix_match})
                require(prefix_match, "E42 fresh scientific burn prefix differs")
                cancelled()
                stack.enter_context(session.bind_arc(
                    "day-coast", incoming=record["end"], origin=record["end"][:3], metadata={
                        "index": 1, "profile": PROFILES[0], "start_epoch_tdb_s_hex": saved["epochs"][1],
                        "end_epoch_tdb_s_hex": saved["epochs"][2]}))

        try:
            cancelled()
            row = boundary.evaluate(setup, saved, PROFILES[0], folder, retain,
                                    approach_only=True, stop_after_day=True)
            write(folder / "profile.json", row)
        except (KeyboardInterrupt, ValueError, RuntimeError, TypeError, OSError, ArithmeticError) as fault:
            first_error = {"type": type(fault).__name__, "message": str(fault)}
    write(root / "capture.json", session.evidence())
    write(root / "result.json", {"row": row, "first_error": first_error,
          "prefix_match": prefix_match, "arc_records": len(records),
          "attempted_arcs": sum(int(a["attempted"]) for a in records),
          "target_closure": False, "physical_validation": False})


def audit_records(root: Path, bundle: CaseData, base: CaseData,
                  identity: CaseData) -> CaseData:
    """Independently check original scientific histories and exact epoch witnesses."""
    from .audit import audit_capture

    report, result = read(root / "capture.json"), read(root / "result.json")
    require(report["identity"] == identity, "diagnostic invocation identity differs")
    folder = root / "flight"
    paths = sorted(folder.glob("arc-*.json.gz"))
    require([p.name for p in paths] == [f"arc-{i}.json.gz" for i in range(len(paths))]
            and 0 <= len(paths) <= 2, "unaccounted diagnostic arcs")
    arcs = [inputs.compressed(p) for p in paths]
    require(len(arcs) == result["arc_records"]
            and result["attempted_arcs"] == sum(int(a["attempted"]) for a in arcs),
            "diagnostic arc accounting differs")
    prefix = bool(arcs and arcs[0]["complete"]
                  and scientific_prefix(arcs[0]) == scientific_prefix(bundle["burn"]))
    if len(arcs) == 2:
        require(prefix and arcs[1]["entry"] == arcs[0]["end"], "coast entered without exact fresh prefix")
    require(result["prefix_match"] is prefix or result["prefix_match"] is None and not prefix,
            "prefix disposition differs")
    prefix_path = root / "prefix.json"
    require(prefix_path.exists() is (result["prefix_match"] is not None),
            "prefix witness presence differs")
    if prefix_path.exists():
        prefix_receipt = read(prefix_path)
        require(type(prefix_receipt) is dict and set(prefix_receipt) == {"match"}
                and prefix_receipt["match"] is result["prefix_match"], "prefix witness differs")
    row = result["row"]
    first_error = result["first_error"]
    if row is None:
        require(type(first_error) is dict and set(first_error) == {"type", "message"}
                and type(first_error["type"]) is str and bool(first_error["type"])
                and type(first_error["message"]) is str,
                "missing profile lacks its original diagnostic exception")
    else:
        require(first_error is None, "returned profile includes an unaccounted custody exception")
    expected_flight = {p.name for p in paths}
    if row is not None:
        expected_flight.add("profile.json")
        if row["capture"]["status"] == "captured":
            expected_flight.add("tnw-refusal.json")
    require({p.name for p in folder.iterdir()} == expected_flight, "unaccounted diagnostic flight artifact")
    if row is not None:
        require(read(folder / "profile.json") == row, "profile changed")
        verify.assess(row, arcs, {"seed": base["seed"], "manifest": base["manifest"],
                      "saved": bundle["trial"]}, "T2", folder / "tnw-refusal.json",
                      approach_only=True, stop_after_day=True)
    checks = []
    raw_checks: list[CaseData] = []
    names = set()
    for ordinal, check in enumerate(report["checks"]):
        require(check["ordinal"] == ordinal, "epoch check order differs")
        name = check["path"]
        require(name == f"epoch-check-{ordinal:08d}.json", "unsafe epoch receipt path")
        if check["sha256"] is None:
            require(report["capture_errors"], "missing epoch witness without custody error")
            continue
        path = inputs.safe_file(root / "epoch-capture", name)
        from ..research_e31.tnw_refusal_contract import file_sha256

        require(file_sha256(path) == check["sha256"], "epoch witness bytes changed")
        raw = read(path)
        require(raw["ordinal"] == ordinal, "epoch raw ordinal differs")
        scope = raw["scope"]
        index = scope["metadata"]["index"]
        require(type(index) is int and index in range(len(arcs)), "epoch witness outside reached arc")
        arc = arcs[index]
        require(scope["arc"] == arc["name"] and scope["incoming"] == arc["entry"]
                and scope["origin"] == arc["entry"][:3]
                and scope["metadata"] == {"index": index, "profile": PROFILES[0],
                     "start_epoch_tdb_s_hex": bundle["trial"]["epochs"][index],
                     "end_epoch_tdb_s_hex": bundle["trial"]["epochs"][index+1]},
                "epoch witness scope differs from scientific arc")
        verdict = audit_capture(raw, expected_scope=scope, expected_identity=identity)
        require(verdict["artifact_valid"] is True, "invalid independent epoch witness")
        require(check["verdict"] == raw["verdict"]
                and check["capture_status"] == raw["capture"]["status"], "epoch summary differs")
        checks.append(verdict)
        raw_checks.append(raw)
        names.add(name)
    require({p.name for p in (root / "epoch-capture").iterdir()} == names,
            "extra epoch witness files")
    per_arc = [[r for r in raw_checks if r["scope"]["metadata"]["index"] == i] for i in range(len(arcs))]
    for i, arc in enumerate(arcs):
        if arc["complete"]:
            require([(r["kind"], r["scope"]["boundary"]) for r in per_arc[i]] == [
                ("native-start", "start"), ("exact-receipt", "start"), ("exact-receipt", "end")],
                "complete native arc lacks original epoch checks")
            require(all(r["verdict"] == "passed" and r["capture"]["status"] == "complete"
                        for r in per_arc[i]), "completed arc includes a refused epoch")
    failures = [r for r in raw_checks if r["verdict"] != "passed"]
    require(len(failures) <= 1 and (not failures or raw_checks[-1] == failures[0]),
            "later gate after first epoch refusal")
    expected_failure = None if not failures else {
        k: failures[0][k] for k in ("ordinal", "kind", "verdict", "original_error")}
    require(report["first_failure"] == expected_failure
            or report["capture_errors"] and any(c["sha256"] is None for c in report["checks"]),
            "first epoch failure differs")
    incomplete = report["status"] == "capture-incomplete" or bool(report["capture_errors"])
    refused = report["first_failure"] is not None
    require(report["status"] == ("capture-incomplete" if incomplete else "captured" if refused else "armed"),
            "epoch capture disposition differs")
    if failures and row is not None:
        failure = failures[0]
        require(row["status"] != "complete" and not arcs[-1]["complete"]
                and failure["scope"]["metadata"]["index"] == len(arcs)-1
                and failure["original_error"]["message"] in {row["error"]["message"], *(
                    cause["message"] for cause in row["capture"]["first_error"]["causes"])},
                "epoch refusal is not the final original arc error")
    outcome = ("capture-incomplete" if incomplete else "epoch-refusal-captured" if refused else
               "prefix-mismatch" if result["prefix_match"] is False else
               "cancelled" if result["first_error"] and result["first_error"]["type"] == "KeyboardInterrupt" else
               "earlier-native-refused" if row is None or row["status"] != "complete" else
               "diagnostic-not-reproduced")
    require(result["target_closure"] is False and result["physical_validation"] is False,
            "diagnostic promoted to scientific closure")
    return {"artifact_valid": not any(c["sha256"] is None for c in report["checks"]),
            "scientific_assessment_complete": row is not None,
            "capture_complete": not incomplete, "outcome": outcome, "checks": checks,
            "attempted_arcs": result["attempted_arcs"], "prefix_match": result["prefix_match"],
            "first_error": result["first_error"], "capture_first_failure": report["first_failure"],
            "target_closure": False, "physical_validation": False}
