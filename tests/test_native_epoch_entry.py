"""Cold E42 entry qualification with independent, offline scientific operands."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
import math
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import cast

import pytest

from space_nav import research_propagation as propagation
from space_nav.research_e31.tnw_refusal_contract import file_sha256, runtime_id
from space_nav.research_e33 import native
from space_nav.research_e33.admission import ArchiveAdmission
from space_nav.research_e36.trial import CaseData, digest
from space_nav.research_e37.inputs import ARCS, ORIGIN_SLOTS, PROFILES, SETTINGS, read
from space_nav.research_e38.__main__ import write
from space_nav.research_e41.storage import files
from space_nav.research_native_epoch.__main__ import FLAGS, SCHEMA
from space_nav.research_native_epoch.audit import _CLOCK
from space_nav.research_precision_profiles import get_profile

REPO = Path(__file__).resolve().parents[1]
HEAD = "1" * 40
type Invoke = Callable[..., subprocess.CompletedProcess[bytes]]


class Time:
    """Independent two-member clock; no native object or module is imported."""

    def __init__(self, value: float | int, seconds: float | None = None) -> None:
        if seconds is None:
            self.hours = math.floor(float(value) / 3600.0)
            self.seconds = float(value) - float(self.hours * 3600)
        else:
            assert type(value) is int and type(seconds) is float
            self.hours = value
            self.seconds = seconds
        if self.seconds < 0.0 or self.seconds >= 3600.0:
            shift = math.floor(self.seconds / 3600.0)
            self.hours += shift
            self.seconds -= float(shift * 3600)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Time) and self.hours == other.hours and self.seconds == other.seconds

    def __ne__(self, other: object) -> bool:
        return not self == other

    def __sub__(self, other: Time) -> Time:
        return Time(self.hours - other.hours, self.seconds - other.seconds)

    def __getstate__(self) -> tuple[int, float]:
        return self.hours, self.seconds

    def to_float(self) -> float:
        return float(self.hours * 3600) + self.seconds


# The recorded type is a scalar contract value, not a sys.modules substitute.
Time.__module__ = "tudatpy.kernel.astro.time_representation"


class UnavailableTime(Time):
    """The original arithmetic works but component capture is unavailable."""

    def __getstate__(self) -> tuple[int, float]:
        raise RuntimeError("manufactured unavailable scalar state")


def artificial_arcs(base: CaseData, trial: CaseData) -> list[CaseData]:
    """Manufacture stationary SI/SSB/J2000 histories with exact mass laws."""
    seed = base["seed"]
    entry = [*seed["initial_state_si_hex"], seed["initial_mass_kg_hex"]]
    radii = base["manifest"]["forces"]["collision"]["surfaces"]
    rate = float.fromhex(seed["thrust_n_hex"]) / (9.80665 * float.fromhex(seed["isp_s_hex"]))
    zero = 0.0.hex()
    result = []
    for index in range(2):
        labels = trial["epochs"][index:index + 2]
        at, end = map(float.fromhex, labels)
        final = list(entry)
        if index == 0:
            final[-1] = (float.fromhex(entry[-1]) - rate * (end - at)).hex()

        def sample(epoch: str, vehicle: list[str]) -> CaseData:
            return {"epoch": epoch, "vehicle": vehicle, "kind": "history",
                    "moon": [zero] * 6, "mars": [zero] * 6,
                    "positions": {item["body"]: [zero] * 3 for item in radii}}

        history = [sample(labels[0], entry), sample(labels[1], final)]
        origin = {"arc": SETTINGS[index], "origin_position_m_hex": entry[:3],
                  "origin_name": f"AriadnaResearchOrigin{ORIGIN_SLOTS[index]}",
                  "initial_local_state_si_hex": [zero] * 3 + entry[3:],
                  "terminal_local_state_si_hex": [zero] * 3 + final[3:],
                  "initial_epoch_tdb_s_hex": labels[0], "terminal_epoch_tdb_s_hex": labels[1]}
        result.append({"name": ARCS[index], "settings": get_profile(PROFILES[0]).settings_for(SETTINGS[index]),
                       "entry": entry, "attempted": True, "complete": True,
                       "native_epochs": [{"actual": t, "scheduled": t} for t in labels],
                       "end": final, "origin": [origin], "checks": 2, "history": history,
                       "last_admissible": history[-1], "first_rejected": None,
                       "termination_samples": []})
        entry = final
    return result


def tnw_admission(base: CaseData, saved: CaseData) -> CaseData:
    """Bind the manufactured startup to the same unmodified offline verifier."""
    seed = base["seed"]
    state = seed["initial_state_si_hex"]
    zero = 0.0.hex()
    return {"schema": "ariadna-e33-tnw-admission-v2", "candidate_id": seed["candidate_id"],
            "inputs_sha256": digest(seed), "command_sha256": digest(saved["controls_hex"]),
            "profile": PROFILES[0], "arc": "departure-burn", "evaluation_ordinal": 0,
            "guidance_sha256": "a" * 64, "recorder_sha256": "b" * 64, "runtime": runtime_id(),
            "binding": {"qualification_sha256": seed["resources"]["qualification_sha256"],
                        "origin_name": "AriadnaResearchOrigin0", "origin_si_hex": state[:3] + [zero] * 3,
                        "epoch_tdb_s_hex": saved["epochs"][0], "initial_ssb_si_hex": state,
                        "initial_local_si_hex": [zero] * 3 + state[3:],
                        "spacecraft_getter_si_hex": state, "central_getter_si_hex": [zero] * 6,
                        "central_reference_si_hex": [zero] * 6, "startup_ordinal": 0,
                        "startup_epoch_tdb_s_hex": saved["epochs"][0]}}


class EntryBoundary:
    """Substitute data/evaluation only; the actual entry still admits authority."""

    def __init__(self, repo: Path, output: Path, mode: str) -> None:
        self.repo, self.output, self.mode = repo, output, mode

    @staticmethod
    def saved(repo: Path) -> CaseData:
        print(f"cold-entry-pid:{os.getpid()}", flush=True)
        return read(repo / "fixture.json")["bundle"]

    @staticmethod
    def archive(repo: Path) -> ArchiveAdmission:
        return cast(ArchiveAdmission, SimpleNamespace(sha256=read(repo / "fixture.json")["archive_sha256"]))

    @staticmethod
    def inputs(repo: Path) -> CaseData:
        return {"runtime": read(repo / "fixture.json")["runtime"],
                "sources": {"src/space_nav/artificial.py": file_sha256(repo / "src/space_nav/artificial.py")}}

    @staticmethod
    def git(repo: Path, *args: str) -> bytes:
        fixture = read(repo / "fixture.json")
        match args:
            case ("rev-parse", "HEAD"):
                return (HEAD + "\n").encode()
            case ("rev-parse", "origin/dev"):
                return (("2" * 40 if fixture.get("unpushed") else HEAD) + "\n").encode()
            case ("rev-parse", "--show-toplevel"):
                return (str(repo) + "\n").encode()
            case ("branch", "--show-current"):
                return (fixture.get("branch", "dev") + "\n").encode()
            case ("status", "--porcelain=v1", "--untracked-files=all"):
                return b" M source.py\n" if fixture.get("dirty") else b""
            case ("show", revision):
                assert revision == f"{HEAD}:qualification.json"
                return (repo / "committed-qualification.json").read_bytes()
            case _:
                raise AssertionError(f"unexpected authority operation: {args}")

    def prepare(self, manifest: CaseData, archive: ArchiveAdmission,
                bundle: CaseData) -> tuple[native.NativeSetup, CaseData]:
        assert self.mode in ("run", "preflight"), "cold audit prepared a native environment"
        if bundle["fixture"] == "prepare-failure":
            raise RuntimeError("manufactured resource preparation failure")
        base = deepcopy(bundle["original_base"])
        base["manifest"] = manifest | {"forces": base["manifest"]["forces"]}
        resource = base["seed"]["resources"]
        resource["source_sha256"] = digest(manifest["sources"])
        resource["qualification_sha256"] = manifest["qualification_sha256"]
        base["seed"]["resources_sha256"] = digest(resource)
        if bundle["fixture"] == "cancel-before-first":
            (self.output / "cancel.request").write_bytes(b"")
        return cast(native.NativeSetup, SimpleNamespace(base=base, bundle=bundle)), base

    def evaluate(self, setup: native.NativeSetup, saved: CaseData, profile: str,
                 directory: Path, retain: Callable[[int, CaseData], None], *,
                 approach_only: bool, stop_after_day: bool) -> CaseData:
        assert self.mode == "run", "cold audit invoked the evaluator"
        assert approach_only is True and stop_after_day is True and profile == PROFILES[0]
        print(f"artificial-evaluator-pid:{os.getpid()}", flush=True)
        data = cast(SimpleNamespace, setup)
        base, bundle = data.base, data.bundle
        assert saved == {k: bundle["trial"][k] for k in ("epochs", "controls_hex")}
        arcs = artificial_arcs(base, bundle["trial"])
        admission = tnw_admission(base, saved)
        error = None
        records = []
        for index, record in enumerate(arcs):
            if index == 0 and bundle["fixture"] == "prefix-mismatch":
                record["checks"] += 1
            labels = saved["epochs"][index:index + 2]
            native_times = [Time(float.fromhex(label)) for label in labels]
            if bundle["fixture"] == "native-start-refusal" and index == 1:
                first = native_times[0]
                native_times[0] = Time(first.hours, first.seconds + 2**-30)
                assert native_times[0].to_float() == float.fromhex(labels[0])
            try:
                propagation._exact_native_start_receipt(native_times, float.fromhex(labels[0]), Time, ARCS[index])
                for boundary, label in enumerate(labels):
                    scheduled = float.fromhex(label)
                    actual = Time(scheduled)
                    if bundle["fixture"] in ("epoch-refusal", "publication-failure") and index == 1 and boundary == 1:
                        actual = Time(actual.hours, actual.seconds + 2**-30)
                        assert actual.to_float() == scheduled and actual != Time(scheduled)
                    if bundle["fixture"] == "capture-incomplete" and index == 1 and boundary == 0:
                        actual = UnavailableTime(scheduled)
                    if bundle["fixture"] == "publication-failure" and index == 1 and boundary == 1:
                        (directory.parent / "epoch-capture/epoch-check-00000005.json").mkdir()
                    propagation._exact_native_epoch_receipt(actual, scheduled)
            except (ValueError, RuntimeError) as fault:
                error = {"type": type(fault).__name__, "message": str(fault), "stage": ARCS[index]}
                record.update(complete=False, native_epochs=None, end=None)
            if bundle["fixture"] == "cancel-during-burn" and index == 0:
                (directory.parent / "cancel.request").write_bytes(b"")
            retain(index, record)
            records.append(record)
            if error is not None:
                break
        first = None if error is None else {
            "causes": [{k: error[k] for k in ("type", "message")}], "arc": error["stage"],
            "profile": profile, "native_arc_started": True}
        return {"profile": profile, "status": "complete" if error is None else "blocked",
                "attempted_arcs": len(records), "arc_records": len(records), "error": error,
                "capture": {"admissions": [admission], "first_error": first,
                            "status": "armed", "sidecar_sha256": None}}


@dataclass(frozen=True, slots=True)
class Entry:
    repo: Path
    tmp: Path
    invoke: Invoke


def replace(path: Path, value: CaseData) -> None:
    path.unlink(missing_ok=True)
    write(path, value)


@pytest.fixture
def entry(tmp_path: Path) -> Entry:
    repo = tmp_path / "repo"
    source = repo / "src/space_nav/artificial.py"
    source.parent.mkdir(parents=True)
    source.write_text('"""Stationary independent artificial evaluator."""\n')
    old = read(REPO / "docs/adr/experiments/0443/base.json")["base"]
    trial = read(REPO / "docs/adr/experiments/0445/campaign/observations/case-00000039/pair/trial.json")
    bundle = {"original_base": old, "trial": trial, "burn": artificial_arcs(old, trial)[0],
              "fixture": "success", "source_receipts": {"independent-case": "success"},
              "compatibility": {"old_sources_sha256": digest(old["manifest"]["sources"]),
                                "changed": {}, "new": {}, "review_required": True},
              "clock": deepcopy(_CLOCK), "last_accepted": "case-00000030"}
    write(repo / "fixture.json", {"bundle": bundle, "runtime": old["manifest"]["runtime"],
                                  "archive_sha256": old["seed"]["archive_sha256"]})
    wrapper = tmp_path / "cold_entry.py"
    wrapper.write_text(
        "import sys\nfrom pathlib import Path\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'scipy'):\n"
        "   raise AssertionError('cold entry imported native or optimizer: ' + fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        f"sys.path.insert(0, {str(Path(__file__).resolve().parent)!r})\n"
        "from test_native_epoch_entry import EntryBoundary\n"
        "from space_nav.research_native_epoch.__main__ import main\n"
        "main(boundary=EntryBoundary(Path(sys.argv[3]), Path(sys.argv[2]), sys.argv[1]))\n"
        "assert not any(k.split('.')[0] in ('tudatpy','spiceypy','scipy') for k in sys.modules)\n"
    )

    def invoke(mode: str, output: Path, *args: str,
               isolated: bool = True) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, "-IB" if isolated else "-B", str(wrapper), mode,
                               str(output), str(repo), *args], stdin=subprocess.DEVNULL,
                              capture_output=True, check=False)

    inventory = tmp_path / "inventory.json"
    process = invoke("inventory", inventory)
    assert process.returncode == 0, process.stderr.decode()
    qualification = {"schema": SCHEMA, **read(inventory), **dict.fromkeys(FLAGS, True),
                     "retained_executed": False}
    write(repo / "qualification.json", qualification)
    write(repo / "committed-qualification.json", qualification)
    return Entry(repo, tmp_path, invoke)


def qualified(repo: Path) -> tuple[str, str]:
    path = repo / "qualification.json"
    return str(path), file_sha256(path)


def scenario(entry: Entry, name: str) -> None:
    path = entry.repo / "fixture.json"
    fixture = read(path)
    fixture["bundle"]["fixture"] = name
    fixture["bundle"]["source_receipts"] = {"independent-case": name}
    replace(path, fixture)
    inventory = entry.tmp / f"inventory-{name}.json"
    process = entry.invoke("inventory", inventory)
    assert process.returncode == 0, process.stderr.decode()
    qualification = {"schema": SCHEMA, **read(inventory), **dict.fromkeys(FLAGS, True),
                     "retained_executed": False}
    for filename in ("qualification.json", "committed-qualification.json"):
        replace(entry.repo / filename, qualification)


def run(entry: Entry, name: str = "run") -> tuple[Path, subprocess.CompletedProcess[bytes]]:
    root = entry.tmp / name
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode == 0, process.stderr.decode()
    assert read(root / "process.json")["status"] == "returned"
    return root, process


def test_actual_cold_entry_two_arcs_preflight_and_saved_only_audit(entry: Entry) -> None:
    saved = entry.tmp / "saved.json"
    process = entry.invoke("saved", saved)
    assert process.returncode == 0, process.stderr.decode()
    assert read(saved)["arcs"] == ["departure-burn", "day-coast"]
    preflight = entry.tmp / "preflight.json"
    process = entry.invoke("preflight", preflight, *qualified(entry.repo))
    assert process.returncode == 0, process.stderr.decode()
    assert read(preflight)["attempted_arcs"] == 0
    assert read(preflight)["resources"]["logical_cpus"] >= 1
    root, executed = run(entry)
    result = read(root / "result.json")
    assert result["arc_records"] == result["attempted_arcs"] == 2 and result["prefix_match"] is True
    assert len(list((root / "flight").glob("arc-*.json.gz"))) == 2
    replay = entry.invoke("audit", root)
    assert replay.returncode == 0, replay.stderr.decode()
    audit = read(root / "audit.json")
    assert audit["artifact_valid"] and audit["outcome"] == "diagnostic-not-reproduced"
    assert audit["attempted_arcs"] == 2 and len(audit["checks"]) == 6
    assert all(c["epoch_gate_passed"] is True for c in audit["checks"])
    assert not audit["target_closure"] and not audit["physical_validation"]
    assert executed.stdout != replay.stdout and b"artificial-evaluator-pid:" not in replay.stdout
    process = read(root / "process.json")
    assert process["files"] == len(process["digests"])
    assert process["retained_bytes"] == sum((root / p).stat().st_size for p in process["digests"])


@pytest.mark.parametrize("name,outcome,attempts", [
    ("prefix-mismatch", "prefix-mismatch", 1),
    ("epoch-refusal", "epoch-refusal-captured", 2),
    ("native-start-refusal", "epoch-refusal-captured", 2),
    ("capture-incomplete", "capture-incomplete", 2),
    ("cancel-before-first", "cancelled", 0),
    ("cancel-during-burn", "cancelled", 1),
])
def test_cold_first_stop_preserves_attempts_and_has_no_later_dispatch(
    entry: Entry, name: str, outcome: str, attempts: int,
) -> None:
    scenario(entry, name)
    root, _ = run(entry)
    assert read(root / "result.json")["attempted_arcs"] == attempts
    replay = entry.invoke("audit", root)
    assert replay.returncode == 0, replay.stderr.decode()
    audit = read(root / "audit.json")
    assert audit["outcome"] == outcome and audit["attempted_arcs"] == attempts
    assert not (root / "flight/arc-2.json.gz").exists()
    if attempts < 2:
        assert not (root / "flight/arc-1.json.gz").exists()
    if name in ("epoch-refusal", "native-start-refusal"):
        assert audit["capture_first_failure"] is not None
        check = audit["checks"][-1]
        assert check["epoch_gate_passed"] is False
        expected = ("actual native boundary differs from the scheduled constructor" if name == "epoch-refusal"
                    else "native day-coast start differs from the common constructor epoch")
        assert check["first_error"]["message"] == expected
        assert check["witnesses"]["mathematical_actual_minus_expected_s"] != "0"
    if name == "capture-incomplete":
        assert audit["checks"][-1]["artifact_valid"] is True
        assert audit["checks"][-1]["capture_complete"] is False
        assert audit["checks"][-1]["epoch_gate_passed"] is None


@pytest.mark.parametrize("reason", ["unqualified", "dirty", "unpushed", "branch", "uncommitted",
                                   "incomplete", "source", "clock", "compatibility", "consumed"])
def test_cold_authority_refuses_before_output(entry: Entry, reason: str) -> None:
    arguments = qualified(entry.repo)
    if reason == "unqualified":
        arguments = ()
    elif reason in ("dirty", "unpushed", "branch"):
        fixture = read(entry.repo / "fixture.json")
        fixture[reason] = "topic" if reason == "branch" else True
        replace(entry.repo / "fixture.json", fixture)
    elif reason == "source":
        (entry.repo / "src/space_nav/artificial.py").write_text('"""Changed scientific input."""\n')
    elif reason in ("clock", "compatibility"):
        fixture = read(entry.repo / "fixture.json")
        fixture["bundle"][reason]["changed-after-qualification"] = True
        replace(entry.repo / "fixture.json", fixture)
    else:
        changed = read(entry.repo / "qualification.json")
        changed["retained_executed" if reason == "consumed" else "time_roundtrip_passed"] = reason == "consumed"
        replace(entry.repo / "qualification.json", changed)
        if reason != "uncommitted":
            replace(entry.repo / "committed-qualification.json", changed)
        arguments = qualified(entry.repo)
    root = entry.tmp / "refused"
    process = entry.invoke("run", root, *arguments)
    assert process.returncode != 0 and not root.exists()
    assert b"artificial-evaluator-pid:" not in process.stdout


@pytest.mark.parametrize("reason", ["missing", "altered", "extra-file", "extra-directory", "symlink"])
def test_cold_custody_refuses_changed_or_extra_evidence(entry: Entry, reason: str) -> None:
    root, _ = run(entry)
    witness = root / "epoch-capture/epoch-check-00000000.json"
    if reason == "missing":
        witness.unlink()
    elif reason == "altered":
        witness.write_bytes(witness.read_bytes() + b" ")
    elif reason == "extra-file":
        (root / "extra.json").write_bytes(b"{}")
    elif reason == "extra-directory":
        (root / "unclaimed-directory").mkdir()
    else:
        (root / "linked").symlink_to(witness)
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()
    assert b"artificial-evaluator-pid:" not in replay.stdout


def rebind_process(root: Path) -> None:
    """A new self-declared file ledger must not bypass semantic replay checks."""
    process = read(root / "process.json")
    pins = files(root, except_names=("process.json",))
    process.update(digests=pins, files=len(pins), retained_bytes=sum((root / p).stat().st_size for p in pins))
    replace(root / "process.json", process)


@pytest.mark.parametrize("reason", ["scalar", "extra-arc", "extra-file", "extra-flight-file"])
def test_cold_semantic_tamper_refused_even_with_recomputed_file_ledger(entry: Entry, reason: str) -> None:
    root, _ = run(entry)
    if reason == "scalar":
        witness = root / "epoch-capture/epoch-check-00000000.json"
        value = read(witness)
        value["operands"]["actual"]["full_periods"] += 1
        replace(witness, value)
        capture = read(root / "capture.json")
        capture["checks"][0]["sha256"] = file_sha256(witness)
        replace(root / "capture.json", capture)
    elif reason == "extra-arc":
        (root / "flight/arc-2.json.gz").write_bytes((root / "flight/arc-0.json.gz").read_bytes())
    elif reason == "extra-flight-file":
        (root / "flight/unclaimed.json").write_bytes(b"{}")
    else:
        (root / "extra.json").write_bytes(b"{}")
    rebind_process(root)
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()


def test_cold_missing_receipt_and_failed_preparation_cannot_be_audited(entry: Entry) -> None:
    missing = entry.repo / "does-not-exist.json"
    process = entry.invoke("run", entry.tmp / "missing", str(missing), "a" * 64)
    assert process.returncode != 0 and not (entry.tmp / "missing").exists()
    scenario(entry, "prepare-failure")
    root = entry.tmp / "failed"
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode != 0
    assert b"manufactured resource preparation failure" in process.stderr
    assert read(root / "process.json")["status"] == "process-error"
    assert read(root / "first-error.json") == {
        "type": "RuntimeError", "message": "manufactured resource preparation failure"}
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()


def test_cold_nonisolated_and_output_inside_checkout_are_refused(entry: Entry) -> None:
    process = entry.invoke("inventory", entry.tmp / "nonisolated.json", isolated=False)
    assert process.returncode != 0 and b"isolated Python" in process.stderr
    process = entry.invoke("run", entry.repo / "output", *qualified(entry.repo))
    assert process.returncode != 0 and not (entry.repo / "output").exists()


@pytest.mark.parametrize("flag", FLAGS)
def test_cold_every_qualification_proof_must_be_literally_true(entry: Entry, flag: str) -> None:
    qualification = read(entry.repo / "qualification.json")
    qualification[flag] = 1
    for name in ("qualification.json", "committed-qualification.json"):
        replace(entry.repo / name, qualification)
    output = entry.tmp / "nonboolean-proof"
    process = entry.invoke("run", output, *qualified(entry.repo))
    assert process.returncode != 0 and not output.exists()
    assert b"incomplete or consumed" in process.stderr


def test_cold_audit_rechecks_qualified_source_after_execution(entry: Entry) -> None:
    root, _ = run(entry)
    (entry.repo / "src/space_nav/artificial.py").write_text('"""Changed after capture."""\n')
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()
    assert b"inputs differ" in replay.stderr
    assert b"artificial-evaluator-pid:" not in replay.stdout


def test_cold_publication_failure_preserves_original_error_and_fails_custody(entry: Entry) -> None:
    scenario(entry, "publication-failure")
    root, _ = run(entry)
    result, capture = read(root / "result.json"), read(root / "capture.json")
    message = "actual native boundary differs from the scheduled constructor"
    assert result["row"]["error"] == {"type": "ValueError", "message": message, "stage": "day-coast"}
    assert capture["status"] == "capture-incomplete"
    assert capture["checks"][-1]["sha256"] is None
    assert capture["first_failure"]["original_error"] == {"type": "builtins.ValueError", "message": message}
    assert any(error["stage"] == "publication" for error in capture["capture_errors"])
    assert result["attempted_arcs"] == 2
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()
    assert b"artificial-evaluator-pid:" not in replay.stdout


def test_cold_refusal_cannot_be_hidden_by_erasing_first_failure(entry: Entry) -> None:
    scenario(entry, "epoch-refusal")
    root, _ = run(entry)
    report = read(root / "capture.json")
    assert report["first_failure"] is not None
    report.update(first_failure=None, status="armed")
    replace(root / "capture.json", report)
    rebind_process(root)
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()


def test_cold_erased_returned_profile_and_first_error_cannot_skip_scientific_audit(entry: Entry) -> None:
    root, _ = run(entry)
    result = read(root / "result.json")
    assert result["row"]["status"] == "complete" and result["first_error"] is None
    result.update(row=None, first_error=None)
    replace(root / "result.json", result)
    (root / "flight/profile.json").unlink()
    rebind_process(root)
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()
    assert b"artificial-evaluator-pid:" not in replay.stdout


@pytest.mark.parametrize("change", ["modified", "removed"])
def test_cold_prefix_receipt_must_match_reconstructed_prefix_with_rebuilt_ledger(
    entry: Entry, change: str,
) -> None:
    root, _ = run(entry)
    prefix = root / "prefix.json"
    assert read(prefix) == {"match": True}
    if change == "modified":
        replace(prefix, {"match": False})
    else:
        prefix.unlink()
    rebind_process(root)
    replay = entry.invoke("audit", root)
    assert replay.returncode != 0 and not (root / "audit.json").exists()
    assert b"artificial-evaluator-pid:" not in replay.stdout
