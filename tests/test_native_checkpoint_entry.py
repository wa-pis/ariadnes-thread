"""Full-size artificial E44 cold entry and independent custody replay."""
from __future__ import annotations

from collections.abc import Callable
from functools import wraps
import gzip
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from typing import ParamSpec, cast
import xml.etree.ElementTree as ET

import pytest

from space_nav import research_propagation as propagation
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e33 import native
from space_nav.research_e33.admission import ArchiveAdmission
from space_nav.research_e36.trial import CaseData, digest, words
from space_nav.research_e37.inputs import PROFILES, read
from space_nav.research_native_epoch import capture, ladder_contract, ladder_entry, ladder_workflow
from space_nav.research_native_epoch.terminal_audit import audit_bridge_qualification
from space_nav.research_precision_profiles import get_profile
from test_native_epoch_entry import Entry, EntryBoundary, entry as epoch_entry, qualified, replace, tnw_admission
from test_native_terminal_entry import Time, artificial_bridge, reledger, stage

REPO = Path(__file__).resolve().parents[1]
FLAGS = ("portable_passed", "live_passed", "armed_cold_passed", "static_domain_passed",
         "origin_reuse_passed", "controlled_ladder_passed")
SCHEMA = "ariadna-e44-checkpoint-ladder-qualification-v1"
Parameters = ParamSpec("Parameters")


def isolated_main_case(test: Callable[Parameters, None]) -> Callable[Parameters, None]:
    """Execute the unchanged direct-main body in a genuine isolated Python."""
    @wraps(test)
    def run(*args: Parameters.args, **kwargs: Parameters.kwargs) -> None:
        if sys.flags.isolated:
            test(*args, **kwargs)
            return
        current = os.environ["PYTEST_CURRENT_TEST"]
        assert current.endswith(" (call)")
        nodeid = current.removesuffix(" (call)")
        assert nodeid.startswith("tests/test_native_checkpoint_entry.py::" + test.__name__)
        environment = dict(os.environ)
        for name in ("ARIADNA_CI_REPORT_DIR", "PYTEST_ADDOPTS", "PYTEST_PLUGINS",
                     "PYTEST_CURRENT_TEST", "PYTHONPATH"):
            environment.pop(name, None)
        environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        launcher = (
            "import sys\nfrom importlib.abc import MetaPathFinder\n"
            "assert sys.flags.isolated == 1\n"
            "class ForbidScience(MetaPathFinder):\n"
            " def find_spec(self,fullname:str,path:object=None,target:object=None)->None:\n"
            "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy'):\n"
            "   raise AssertionError('isolated checkpoint body imported science: '+fullname)\n"
            "sys.meta_path.insert(0,ForbidScience())\n"
            "import pytest\nraise SystemExit(pytest.main(sys.argv[1:]))\n"
        )
        with tempfile.TemporaryDirectory(prefix="ariadna-checkpoint-main-") as name:
            temporary = Path(name).resolve()
            assert not temporary.is_relative_to(REPO)
            junit = temporary / "junit.xml"
            process = subprocess.run(
                [sys.executable, "-IB", "-c", launcher, "--offline", "-q", "-p", "no:ci_report",
                 "-o", f"cache_dir={temporary / 'cache'}", f"--basetemp={temporary / 'pytest'}",
                 f"--junitxml={junit}", nodeid],
                cwd=REPO, env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=20.)
            assert process.returncode == 0, process.stdout.decode() + process.stderr.decode()
            cases = list(ET.parse(junit).getroot().iter("testcase"))
            assert len(cases) == 1 and cases[0].get("name") == nodeid.split("::", 1)[1]
            assert all(cases[0].find(outcome) is None for outcome in ("failure", "error", "skipped"))
    return run


def manufactured_arcs(base: CaseData, bundle: CaseData, profile: str) -> list[CaseData]:
    """Known same-hour arithmetic, exact local carry and independent guard rows."""
    seed = base["seed"]
    entry = [*seed["initial_state_si_hex"], seed["initial_mass_kg_hex"]]
    rate = float.fromhex(seed["thrust_n_hex"])/(9.80665*float.fromhex(seed["isp_s_hex"]))
    zero = 0.0.hex()
    coast_origin = None
    local_end = None
    previous = None
    result = []
    for segment in bundle["plan"]["segments"]:
        index = segment["index"]
        at, end = [float.fromhex(segment[k]) for k in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
        if index == 1:
            coast_origin = entry[:3]
        center = entry[:3] if index == 0 else coast_origin
        assert center is not None
        local = [zero]*3 + entry[3:] if index <= 1 else local_end
        assert local is not None
        final_local = list(local)
        if index == 0:
            final_local[-1] = (float.fromhex(entry[-1])-rate*(end-at)).hex()
        else:
            final_local[:3] = [float(index).hex(), (-0.0).hex(), float(index*2).hex()]
            if profile == PROFILES[1] and bundle["fixture"] == "comparison-refusal" and index == 4:
                final_local[0] = (float.fromhex(final_local[0])+11.0).hex()
        values = [float.fromhex(v) for v in final_local]
        final = words(tuple(values[i]+float.fromhex(center[i]) for i in range(3)) + tuple(values[3:]))
        surfaces = base["manifest"]["forces"]["collision"]["surfaces"]

        bodies = bundle.get("native_control_inputs", {}).get("fixture", {}).get("body_states_si_hex", {})

        def sample(label: str, vehicle: list[str]) -> CaseData:
            return {"epoch": label, "vehicle": vehicle, "kind": "history",
                    "moon": bodies.get("Moon", [zero]*6), "mars": bodies.get("Mars", [zero]*6),
                    "positions": {s["body"]: bodies.get(s["body"], [zero]*6)[:3] for s in surfaces}}

        history = [sample(at.hex(), entry), sample(end.hex(), final)]
        origin = {"arc": "departure-burn" if index == 0 else "coast",
                  "origin_position_m_hex": center,
                  "origin_name": f"AriadnaResearchOrigin{segment['origin_slot']}",
                  "initial_local_state_si_hex": local, "terminal_local_state_si_hex": final_local,
                  "initial_epoch_tdb_s_hex": at.hex(), "terminal_epoch_tdb_s_hex": end.hex()}
        first_key, last_key = Time(at), Time(end)
        first_snapshot, last_snapshot = capture._snapshot(first_key), capture._snapshot(last_key)
        handoff = {"previous_end": previous, "current_first": first_snapshot, "current_end": last_snapshot,
                   "equal": None if previous is None else {
                       "type": "builtins.bool", "status": "value", "value": True},
                   "components_equal": None if previous is None else True}
        binding = None if index == 0 else {
            "name": "AriadnaResearchOrigin1", "index": 1, "origin_position_m_hex": center,
            "frame_origin": "SSB", "frame_orientation": "J2000",
            "constant_state_si_hex": center + [zero]*3,
            "lineage": "captured-at-installation-before-native-dispatch",
            "body_identity_checked": True, "ephemeris_identity_checked": True}
        record = {"name": segment["name"], "segment": segment, "settings": get_profile(profile).settings_for(
            "departure-burn" if index == 0 else "coast"),
            "entry": entry, "attempted": True, "complete": True,
            "native_epochs": [{"actual": t, "scheduled": t} for t in (at.hex(), end.hex())],
            "end": final, "origin": [origin], "checks": 2, "history": history,
            "last_admissible": history[-1], "first_rejected": None, "termination_samples": [],
            "local_entry_si_hex": local, "local_end_si_hex": final_local,
            "origin_action": "burn" if index == 0 else "install" if index == 1 else "reuse",
            "origin_binding": binding, "native_handoff": handoff}
        result.append(record)
        entry, local_end, previous = final, final_local, last_snapshot
    return result


class UnavailableStartTime(Time):
    """The original start comparison works but its optional snapshot is unavailable."""

    def __getstate__(self) -> tuple[int, float]:
        raise RuntimeError("manufactured missing native-start scalar capture")


class OriginalGateInterruptedTime(Time):
    """Independent original inequality operation raises before returning a predicate."""

    def __ne__(self, other: object) -> bool:
        raise KeyboardInterrupt("manufactured original native-start interruption")


# Type names are scalar fixture values, with no imported native module substitute.
OriginalGateInterruptedTime.__module__ = Time.__module__
OriginalGateInterruptedTime.__qualname__ = "Time"


def emit(record: CaseData, *, refusal: bool = False, incomplete: bool = False,
         missing_start: bool = False, original_interrupt: bool = False) -> tuple[Time, Time]:
    """Real optional stage hooks and the unchanged original gates, fake operands."""
    segment = record["segment"]
    start, stop = [float.fromhex(segment[k]) for k in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
    first = (OriginalGateInterruptedTime(start) if original_interrupt else
             UnavailableStartTime(start) if missing_start else Time(start))
    last = Time(stop)
    if refusal:
        last = Time(last.hours, last.seconds + 2**-30)
    stage([first, last], [[float.fromhex(v) for v in record["local_entry_si_hex"]],
                         [float.fromhex(v) for v in record["local_end_si_hex"]]],
          record["settings"], changed=incomplete)
    propagation._exact_native_start_receipt([first, last], start, Time, record["name"])
    propagation._exact_native_epoch_receipt(first, start)
    propagation._exact_native_epoch_receipt(last, stop)
    return first, last


def controlled_ladder(root: Path, bundle: CaseData, source: CaseData, bridge: CaseData) -> CaseData:
    """Full 50-observation fixture is authority only inside this injected boundary."""
    observations = []
    dependencies = []
    for role, profile in zip(("T2", "T3"), PROFILES, strict=True):
        folder = root / role
        folder.mkdir(parents=True)
        identity = {"stage": "E44.2", "kind": bundle["native_control_inputs"]["fixture"]["model_id"],
                    "frozen_inputs_sha256": bundle["native_control_inputs_sha256"],
                    "plan_sha256": digest(bundle["plan"]), "clock": bundle["clock"],
                    "profile": profile, "source_sha256": source,
                    "terminal_bridge_sha256": bridge["canonical_record_sha256"]}
        with capture.CaptureSession(folder, identity, qualifier=lambda: bundle["clock"], terminal=True) as session:
            for record in manufactured_arcs(bundle["original_base"], bundle, profile):
                segment = record["segment"]
                with session.bind_arc(record["name"], incoming=record["entry"],
                                      origin=record["origin"][0]["origin_position_m_hex"],
                                      metadata=ladder_workflow.metadata(segment, profile)):
                    keys = emit(record)
                report = session.evidence()
                capsule = read(folder / report["terminal"]["capsules"][-1]["path"])
                epochs = [read(folder / receipt["path"]) for receipt in report["checks"][-3:]]
                observations.append({"profile": profile, "segment": segment, "arc": record,
                                     "identity": identity, "capsule": capsule, "epoch_witness": epochs[-1],
                                     "epoch_witnesses": epochs})
                declaration = bundle["native_control_inputs"]["fixture"]["environment_dependencies"]
                moon = bundle["native_control_inputs"]["fixture"]["body_states_si_hex"]["Moon"]
                dependencies.append({"profile": profile, "index": segment["index"],
                    "constructor_outputs": [dict(output) for output in declaration["outputs"]],
                    "history": [{"native": capture._snapshot(key), "state_si_hex": list(moon)} for key in keys],
                    "state_history_count": len(keys), "state_native_keys": [capture._snapshot(key) for key in keys]})
    return {"schema": "ariadna-e44-controlled-ladder-v1", "plan_sha256": digest(bundle["plan"]),
            "source_sha256": source, "observations": observations, "native_dependencies": dependencies}


class CheckpointBoundary(EntryBoundary):
    """Only data and evaluator are replaced; maintained CLI/admission/audit run."""

    @staticmethod
    def inputs(repo: Path) -> CaseData:
        value = EntryBoundary.inputs(repo)
        paths = ["src/space_nav/trajectory.py", "src/space_nav/research_propagation.py",
                 "src/space_nav/research_e37/flight.py", *(
                     f"src/space_nav/research_native_epoch/{name}.py" for name in (
                         "audit", "capture", "terminal", "terminal_audit", "ladder_contract",
                         "ladder_arithmetic", "ladder_controls_audit"))]
        value["sources"].update({path: file_sha256(REPO / path) for path in paths})
        return value

    def evaluate(self, setup: native.NativeSetup, saved: CaseData, profile: str,
                 directory: Path, retain: Callable[[int, CaseData], None], *,
                 prefix_check: Callable[[CaseData], None] | None,
                 endpoint_check: Callable[[int, CaseData], None],
                 cancelled: Callable[[], None]) -> CaseData:
        assert self.mode == "run", "cold audit invoked evaluator"
        assert prefix_check is None
        print(f"checkpoint-evaluator-pid:{os.getpid()}:{profile}", flush=True)
        data = cast(SimpleNamespace, setup)
        base, bundle = data.base, data.bundle
        assert saved == bundle["trial"]
        records = []
        error = None
        admission = tnw_admission(base, saved)
        admission["profile"] = profile
        admission["evaluation_ordinal"] = PROFILES.index(profile)
        for record in manufactured_arcs(base, bundle, profile):
            cancelled()
            index = record["segment"]["index"]
            if bundle["fixture"] == "prefix-mismatch" and index == 0:
                record["checks"] += 1
            try:
                emit(record, refusal=bundle["fixture"] == "epoch-refusal" and index == 3,
                     incomplete=bundle["fixture"] == "missing-proof" and index == 3,
                     missing_start=bundle["fixture"] == "missing-start-capture" and index == 3,
                     original_interrupt=bundle["fixture"] == "original-gate-interruption" and index == 3)
            except KeyboardInterrupt:
                record.update(complete=False, native_epochs=None, end=None, local_end_si_hex=None,
                              history=[], last_admissible=None, checks=0)
                retain(index, record)
                raise
            except (ValueError, RuntimeError) as fault:
                error = {"type": type(fault).__name__, "message": str(fault), "stage": record["name"]}
                record.update(complete=False, native_epochs=None, end=None, local_end_si_hex=None)
            if bundle["fixture"] == "publication-failure" and index == 0:
                # Obstruct the real atomic publisher at the evaluator/data boundary.
                # The actual original gates already reached this native attempt.
                (directory / "arc-0.json.gz").mkdir()
            try:
                retain(index, record)
            except OSError as fault:
                error = {"type": type(fault).__name__, "message": str(fault), "stage": record["name"]}
                records.append(record)
                break
            records.append(record)
            if error is not None:
                break
            if bundle["fixture"] == "cancel-after-coast" and index == 3:
                (directory.parent.parent / "cancel.request").write_bytes(b"")
            endpoint_check(index, record)
        first = None if error is None else {
            "causes": [{k: error[k] for k in ("type", "message")}], "arc": error["stage"],
            "profile": profile, "native_arc_started": True}
        return {"profile": profile, "status": "complete" if error is None else "blocked",
                "attempted_arcs": len(records), "arc_records": len(records), "error": error,
                "capture": {"admissions": [admission], "first_error": first,
                            "status": "armed", "sidecar_sha256": None}}


@pytest.fixture
def checkpoint_entry(tmp_path: Path) -> Entry:
    original = epoch_entry.__wrapped__(tmp_path)
    (tmp_path / "bridge").mkdir()
    inputs, raw_bridge = artificial_bridge(tmp_path / "bridge")
    bridge = audit_bridge_qualification(
        raw_bridge, expected_inputs_sha256=raw_bridge["inputs_sha256"],
        expected_installed_sha256=raw_bridge["installed_sha256"], expected_inputs=inputs)
    data = read(original.repo / "fixture.json")
    bundle = data["bundle"]
    bundle.update(plan=ladder_contract.plan(bundle["trial"]), design_sha256="d"*64,
                  installed_source_binary_sha256=raw_bridge["installed_sha256"],
                  prior_E43_qualification={
                      "terminal_bridge": raw_bridge, "terminal_control_inputs": inputs,
                      "terminal_control_inputs_sha256": raw_bridge["inputs_sha256"],
                      "terminal_installed_sha256": raw_bridge["installed_sha256"]})
    native_inputs_path = REPO / "docs/adr/experiments/0450-checkpoint-controlled-inputs-v3.json"
    native_inputs = read(native_inputs_path)
    bundle.update(native_control_inputs=native_inputs,
                  native_control_inputs_sha256=file_sha256(native_inputs_path),
                  native_control_installed_sha256=raw_bridge["installed_sha256"])
    initial = native_inputs["fixture"]["initial_state_si_hex"]
    bundle["original_base"]["seed"]["initial_state_si_hex"] = list(initial)
    bundle["original_base"]["saved"]["original"]["initial_state_si_hex"] = list(initial)
    from space_nav.research_native_epoch.ladder_controls_audit import audit_controls
    from test_research_checkpoint_control_audit import controls_fixture

    bundle["prior_E43_qualification"]["inputs"] = CheckpointBoundary.inputs(original.repo)
    native_controls, control_kwargs = controls_fixture(
        source_sha256=bundle["prior_E43_qualification"]["inputs"]["sources"], bridge_qualification=bridge)
    assert control_kwargs["expected_inputs"] == native_inputs
    assert control_kwargs["expected_inputs_sha256"] == bundle["native_control_inputs_sha256"]
    bundle["native_control_installed_sha256"] = control_kwargs["expected_installed_sha256"]
    native_controls_audit = audit_controls(native_controls, **control_kwargs)
    assert native_controls_audit["qualified"] is True, native_controls_audit
    bundle["burn"] = manufactured_arcs(bundle["original_base"], bundle, PROFILES[0])[0]
    replace(original.repo / "fixture.json", data)
    wrapper = tmp_path / "cold_checkpoint.py"
    wrapper.write_text(
        "import sys\nfrom pathlib import Path\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self,fullname,path=None,target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy'):\n"
        "   raise AssertionError('cold checkpoint imported scientific runtime: '+fullname)\n"
        "sys.meta_path.insert(0,ForbidScience())\n"
        f"sys.path.insert(0,{str(Path(__file__).resolve().parent)!r})\n"
        "from test_native_checkpoint_entry import CheckpointBoundary\n"
        "from space_nav.research_native_epoch.__main__ import main\n"
        "main(boundary=CheckpointBoundary(Path(sys.argv[3]),Path(sys.argv[2]),sys.argv[1]))\n"
        "assert not any(k.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy') for k in sys.modules)\n")
    def invoke(mode: str, output: Path, *args: str,
               isolated: bool = True) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, "-IB" if isolated else "-B", str(wrapper), mode,
                               str(output), str(original.repo), *args, "--checkpoint-ladder"],
                              stdin=subprocess.DEVNULL, capture_output=True, check=False)

    entry = Entry(original.repo, tmp_path, invoke)
    inventory_path = tmp_path / "checkpoint-inventory.json"
    process = invoke("inventory", inventory_path)
    assert process.returncode == 0, process.stderr.decode()
    inventory = read(inventory_path)
    controlled = controlled_ladder(tmp_path / "controlled", bundle, inventory["inputs"]["sources"], bridge)
    qualification = {"schema": SCHEMA, **inventory, **dict.fromkeys(FLAGS, True),
                     "terminal_bridge": raw_bridge, "controlled_ladder": controlled,
                     "native_controls": native_controls, "native_controls_audit": native_controls_audit,
                     "retained_executed": False}
    for name in ("qualification.json", "committed-qualification.json"):
        replace(entry.repo / name, qualification)
    return entry


def select(entry: Entry, name: str) -> None:
    data = read(entry.repo / "fixture.json")
    data["bundle"]["fixture"] = name
    replace(entry.repo / "fixture.json", data)


def execute(entry: Entry) -> tuple[Path, subprocess.CompletedProcess[bytes]]:
    root = entry.tmp / "run"
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode == 0, process.stderr.decode()
    assert read(root / "process.json")["status"] == "returned"
    return root, process


def test_full_size_actual_cold_entry_and_independent_audit(checkpoint_entry: Entry) -> None:
    entry = checkpoint_entry
    preflight = entry.tmp / "preflight.json"
    process = entry.invoke("preflight", preflight, *qualified(entry.repo))
    assert process.returncode == 0, process.stderr.decode()
    root, process = execute(entry)
    assert process.stdout.count(b"checkpoint-evaluator-pid:") == 2
    assert read(root / "request.json")["stage"] == "E44.3"
    assert read(root / "result.json")["attempted_arcs"] == 50
    for role in ("T2", "T3"):
        report = read(root / role / "capture.json")
        assert len(report["checks"]) == 75 and len(report["terminal"]["capsules"]) == 25
        assert len(list((root / role / "decisions").glob("*.json"))) == 25
        last = json_arc(root / role / "flight/arc-24.json.gz")
        assert last["origin_action"] == "reuse" and float.fromhex(last["local_entry_si_hex"][0]) == 23
        assert last["local_entry_si_hex"][1] == (-0.0).hex()
    audit = entry.invoke("audit", root)
    assert audit.returncode == 0, audit.stderr.decode()
    report = read(root.parent / f"{root.name}-audit.json")
    assert report["artifact_valid"] and report["capture_complete"] and report["complete"]
    assert report["attempted_arcs"] == 50 and report["outcome"] == "checkpoint-profiles-confirmed"
    assert report["direct_internal_observation"] is report["target_closure"] is report["physical_validation"] is False
    assert b"checkpoint-evaluator-pid:" not in audit.stdout


def json_arc(path: Path) -> CaseData:
    from space_nav.research_native_epoch.inputs import compressed
    return compressed(path)


def audit_saved(entry: Entry, root: Path) -> tuple[subprocess.CompletedProcess[bytes], CaseData | None]:
    process = entry.invoke("audit", root)
    path = root.parent / f"{root.name}-audit.json"
    return process, read(path) if path.exists() else None


@pytest.mark.parametrize(("case", "attempted", "profiles"), [
    ("prefix-mismatch", 1, 1),
    ("epoch-refusal", 4, 1),
    ("missing-proof", 4, 1),
    ("missing-start-capture", 4, 1),
    ("original-gate-interruption", 4, 1),
    ("cancel-after-coast", 4, 1),
    ("comparison-refusal", 30, 2),
])
def test_first_failure_prevents_next_segment_and_cold_audits(
    checkpoint_entry: Entry, case: str, attempted: int, profiles: int,
) -> None:
    entry = checkpoint_entry
    select(entry, case)
    root, process = execute(entry)
    result = read(root / "result.json")
    assert result["attempted_arcs"] == attempted
    assert len(result["profiles"]) == profiles and result["complete"] is False
    assert process.stdout.count(b"checkpoint-evaluator-pid:") == profiles
    raw = sorted(root.glob("T*/flight/arc-*.json.gz"))
    assert len(raw) == attempted
    if profiles == 1:
        assert not (root / "T3").exists()
    audit, report = audit_saved(entry, root)
    assert audit.returncode == 0, audit.stderr.decode()
    assert report is not None and report["artifact_valid"] is True
    assert report["complete"] is False and report["attempted_arcs"] == attempted
    assert report["outcome"] == "checkpoint-path-refused-or-incomplete"
    assert b"checkpoint-evaluator-pid:" not in audit.stdout
    if case == "epoch-refusal":
        capture_report = read(root / "T2/capture.json")
        assert capture_report["first_failure"]["ordinal"] == 11
        assert capture_report["checks"][-1]["verdict"] == "refused"
        assert result["profiles"][0]["row"]["error"]["type"] == "ValueError"
    elif case in ("missing-proof", "missing-start-capture"):
        assert report["capture_complete"] is False
        if case == "missing-start-capture":
            capture_report = read(root / "T2/capture.json")
            assert len(capture_report["checks"]) == 10
            assert capture_report["checks"][-1]["capture_status"] == "incomplete"
            assert capture_report["first_failure"] is None
    elif case == "original-gate-interruption":
        capture_report = read(root / "T2/capture.json")
        assert capture_report["first_failure"]["ordinal"] == 9
        assert capture_report["first_failure"]["original_error"]["type"] == "builtins.KeyboardInterrupt"
        assert result["profiles"][0]["first_error"]["type"] == "KeyboardInterrupt"
        assert report["capture_complete"] is False
    elif case == "cancel-after-coast":
        assert result["profiles"][0]["first_error"]["type"] == "KeyboardInterrupt"


def test_cancellation_before_first_native_dispatch_retains_interruption(checkpoint_entry: Entry) -> None:
    entry = checkpoint_entry
    select(entry, "cancel-before-first")
    root = entry.tmp / "run"
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode != 0
    assert read(root / "process.json")["status"] == "interrupted"
    assert read(root / "first-error.json")["type"] == "KeyboardInterrupt"
    assert list(root.glob("T*/flight/arc-*.json.gz")) == []
    assert b"checkpoint-evaluator-pid:" not in process.stdout
    audit, report = audit_saved(entry, root)
    assert audit.returncode != 0 and report is None


def change_qualification(entry: Entry, mutate: Callable[[CaseData], None]) -> None:
    value = read(entry.repo / "qualification.json")
    mutate(value)
    for name in ("qualification.json", "committed-qualification.json"):
        replace(entry.repo / name, value)


@pytest.mark.parametrize("case", ["dirty", "unpushed", "branch", "unqualified", "old-schema", "source",
                                  "missing-receipt", "bridge", "controlled-count", "controlled-order",
                                  "controlled-local-word", "controlled-origin", "controlled-stage", "controlled-start",
                                  "controlled-guard-position",
                                  "uncommitted",
                                  "missing-native-controls", "native-controls-audit",
                                  "dependency-count", "dependency-order", "dependency-outputs", "dependency-word",
                                  "dependency-native-key", "dependency-count-type", "dependency-projection",
                                  "dependency-endpoint", "dependency-missing-key", "dependency-extra-field"])
def test_authority_refusal_precedes_preparation_and_native(checkpoint_entry: Entry, case: str) -> None:
    entry = checkpoint_entry
    data = read(entry.repo / "fixture.json")
    if case in ("dirty", "unpushed", "branch"):
        data[case] = "feature" if case == "branch" else True
        replace(entry.repo / "fixture.json", data)
    elif case == "unqualified":
        change_qualification(entry, lambda q: q.update(origin_reuse_passed=False))
    elif case == "old-schema":
        change_qualification(entry, lambda q: q.update(schema="ariadna-native-terminal-qualification-v1"))
    elif case == "source":
        (entry.repo / "src/space_nav/artificial.py").write_text("# changed after qualification\n")
    elif case == "missing-receipt":
        (entry.repo / "qualification.json").unlink()
    elif case == "bridge":
        change_qualification(entry, lambda q: q["terminal_bridge"].update(inputs_sha256="f"*64))
    elif case == "controlled-count":
        change_qualification(entry, lambda q: q["controlled_ladder"]["observations"].pop())
    elif case == "controlled-order":
        def swap(q: CaseData) -> None:
            obs = q["controlled_ladder"]["observations"]
            obs[1], obs[2] = obs[2], obs[1]
        change_qualification(entry, swap)
    elif case == "controlled-local-word":
        def change_word(q: CaseData) -> None:
            q["controlled_ladder"]["observations"][2]["arc"]["local_entry_si_hex"][1] = 0.0.hex()
        change_qualification(entry, change_word)
    elif case == "controlled-origin":
        def change_origin(q: CaseData) -> None:
            q["controlled_ladder"]["observations"][3]["arc"]["origin_binding"]["frame_orientation"] = "ECLIPJ2000"
        change_qualification(entry, change_origin)
    elif case == "controlled-guard-position":
        def change_position(q: CaseData) -> None:
            row = q["controlled_ladder"]["observations"][0]["arc"]["history"][0]
            row["positions"]["Sun"][0] = (2.0**40 + 1.0).hex()
        change_qualification(entry, change_position)
    elif case == "controlled-stage":
        def change_stage(q: CaseData) -> None:
            q["controlled_ladder"]["observations"][0]["identity"]["stage"] = "E43.3"
        change_qualification(entry, change_stage)
    elif case == "controlled-start":
        def remove_start(q: CaseData) -> None:
            q["controlled_ladder"]["observations"][0]["epoch_witnesses"].pop(0)
        change_qualification(entry, remove_start)
    elif case.startswith("dependency-"):
        def change_dependency(q: CaseData) -> None:
            receipts = q["controlled_ladder"]["native_dependencies"]
            value = receipts[0]
            if case == "dependency-count":
                receipts.pop()
            elif case == "dependency-order":
                receipts[0], receipts[1] = receipts[1], receipts[0]
            elif case == "dependency-outputs":
                value["constructor_outputs"].reverse()
            elif case == "dependency-word":
                value["history"][0]["state_si_hex"][0] = (-0.0).hex()
            elif case == "dependency-native-key":
                key = value["history"][0]["native"]
                key["seconds_into_period_hex"] = (float.fromhex(key["seconds_into_period_hex"]) + 2**-41).hex()
            elif case == "dependency-count-type":
                value["state_history_count"] = float(value["state_history_count"])
            elif case == "dependency-projection":
                for key in (value["history"][0]["native"], value["state_native_keys"][0]):
                    key["seconds_into_period_hex"] = (float.fromhex(key["seconds_into_period_hex"]) + 0.25).hex()
            elif case == "dependency-endpoint":
                for key in (value["history"][-1]["native"], value["state_native_keys"][-1]):
                    key["type"] = "tudatpy.astro.time_representation.Time"
            elif case == "dependency-missing-key":
                value["state_native_keys"].pop()
            elif case == "dependency-extra-field":
                value["unobserved"] = True
        change_qualification(entry, change_dependency)
    elif case == "missing-native-controls":
        change_qualification(entry, lambda q: q.pop("native_controls"))
    elif case == "native-controls-audit":
        change_qualification(entry, lambda q: q["native_controls_audit"].update(qualified=False))
    elif case == "uncommitted":
        value = read(entry.repo / "qualification.json")
        value["extra"] = "different committed receipt"
        replace(entry.repo / "qualification.json", value)
    output = entry.tmp / "denied"
    args = qualified(entry.repo) if case != "missing-receipt" else [str(entry.repo / "qualification.json"), "f"*64]
    process = entry.invoke("run", output, *args)
    assert process.returncode != 0, case
    assert not output.exists(), case
    assert b"checkpoint-evaluator-pid:" not in process.stdout


def rewrite_arc(root: Path, role: str, index: int, mutate: Callable[[CaseData], None]) -> None:
    path = root / role / f"flight/arc-{index}.json.gz"
    value = json_arc(path)
    mutate(value)
    path.write_bytes(gzip.compress(encode(value), mtime=0))


@pytest.mark.parametrize("case", ["raw-digest", "extra-file", "local-signed-zero", "origin-frame",
                                  "origin-reinstall", "origin-bool-alias", "handoff", "handoff-bool-alias", "first-native-type",
                                  "missing-decision", "deleted-prior-decision",
                                  "root-empty-directory", "profile-empty-directory", "source-after-run",
                                  "erased-first-error", "erased-original-error"])
def test_cold_audit_rejects_artifact_or_semantic_tamper(checkpoint_entry: Entry, case: str) -> None:
    entry = checkpoint_entry
    select(entry, "prefix-mismatch" if case == "erased-first-error" else
           "epoch-refusal" if case == "erased-original-error" else "complete")
    root, _ = execute(entry)
    if case == "raw-digest":
        with (root / "T2/flight/arc-2.json.gz").open("ab") as stream:
            stream.write(b"changed raw bytes")
    elif case == "extra-file":
        (root / "T2/decisions/unexplained.json").write_bytes(b"{}")
        reledger(root)
    elif case == "local-signed-zero":
        rewrite_arc(root, "T2", 2, lambda a: a["local_entry_si_hex"].__setitem__(1, 0.0.hex()))
        reledger(root)
    elif case == "origin-frame":
        rewrite_arc(root, "T2", 2, lambda a: a["origin_binding"].update(frame_orientation="ECLIPJ2000"))
        reledger(root)
    elif case == "origin-reinstall":
        rewrite_arc(root, "T2", 2, lambda a: a.update(origin_action="install"))
        reledger(root)
    elif case == "first-native-type":
        def change_type(arc: CaseData) -> None:
            first = arc["native_handoff"]["current_first"]
            first["type"] = ("tudatpy.astro.time_representation.Time"
                             if first["type"] != "tudatpy.astro.time_representation.Time" else
                             "tudatpy.kernel.astro.time_representation.Time")
        rewrite_arc(root, "T2", 0, change_type)
        reledger(root)
    elif case == "origin-bool-alias":
        rewrite_arc(root, "T2", 2, lambda a: a["origin_binding"].update(body_identity_checked=1))
        reledger(root)
    elif case == "handoff-bool-alias":
        rewrite_arc(root, "T2", 2, lambda a: a["native_handoff"]["equal"].update(value=1))
        reledger(root)
    elif case == "handoff":
        rewrite_arc(root, "T2", 2, lambda a: a["native_handoff"].update(components_equal=False))
        reledger(root)
    elif case == "missing-decision":
        (root / "T2/decisions/segment-24.json").unlink()
        reledger(root)
    elif case == "deleted-prior-decision":
        (root / "T2/decisions/segment-02.json").unlink()
        reledger(root)
    elif case == "root-empty-directory":
        (root / "unexplained").mkdir()
        reledger(root)
    elif case == "profile-empty-directory":
        (root / "T2/unexplained").mkdir()
        reledger(root)
    elif case == "source-after-run":
        (entry.repo / "src/space_nav/artificial.py").write_text("# changed after returned process\n")
    elif case == "erased-original-error":
        profile = read(root / "T2/result.json")
        profile["row"] = None
        profile["first_error"] = {"type": "RuntimeError", "message": "invented later error"}
        (root / "T2/profile.json").unlink()
        replace(root / "T2/result.json", profile)
        result = read(root / "result.json")
        result["profiles"][0] = profile
        replace(root / "result.json", result)
        reledger(root)
    elif case == "erased-first-error":
        profile = read(root / "T2/result.json")
        profile["first_error"] = None
        replace(root / "T2/result.json", profile)
        result = read(root / "result.json")
        result["profiles"][0] = profile
        replace(root / "result.json", result)
        reledger(root)
    audit, report = audit_saved(entry, root)
    assert audit.returncode != 0, case
    assert report is None
    assert b"checkpoint-evaluator-pid:" not in audit.stdout


def test_qualification_has_one_run_and_one_cold_audit_claim(checkpoint_entry: Entry) -> None:
    entry = checkpoint_entry
    root, _ = execute(entry)
    repeated = entry.invoke("run", entry.tmp / "alternate-run", *qualified(entry.repo))
    assert repeated.returncode != 0 and b"checkpoint-evaluator-pid:" not in repeated.stdout
    assert list((entry.tmp / "alternate-run").glob("T*/flight/arc-*.json.gz")) == []
    process, report = audit_saved(entry, root)
    assert process.returncode == 0 and report is not None, process.stderr.decode()
    second = entry.invoke("audit", root)
    assert second.returncode != 0 and b"checkpoint-evaluator-pid:" not in second.stdout


def test_publication_failure_preserves_returned_actual_attempt_count(checkpoint_entry: Entry) -> None:
    entry = checkpoint_entry
    select(entry, "publication-failure")
    root, process = execute(entry)
    result = read(root / "result.json")
    profile = result["profiles"][0]
    assert result["attempted_arcs"] == profile["attempted_arcs"] == profile["row"]["attempted_arcs"] == 1
    assert profile["retained_attempted_arcs"] == 0
    assert profile["attempted_arcs_status"] == "returned-evaluator"
    assert result["attempted_arcs_status"] == "returned-evaluators"
    assert profile["row"]["error"]["type"] == "FileExistsError"
    assert profile["complete"] is False and result["complete"] is False
    assert profile["accepted_endpoints"] == 0 and not (root / "T3").exists()
    assert len(read(root / "T2/capture.json")["checks"]) == 3
    assert process.stdout.count(b"checkpoint-evaluator-pid:") == 1
    audit, report = audit_saved(entry, root)
    assert audit.returncode != 0 and report is None


def fail_main_publication(monkeypatch: pytest.MonkeyPatch, root: Path,
                          seam: str, secondary: BaseException) -> None:
    """Fault only the named publication seam after actual entry admission."""
    real_write, real_files, real_stat = ladder_entry.write, ladder_entry.files, Path.stat
    inventory_returned = False

    def write(path: Path, payload: object) -> None:
        if path == root / f"{seam}.json":
            raise secondary
        real_write(path, payload)

    def files(path: Path, *, except_names: tuple[str, ...] = ()) -> dict[str, str]:
        nonlocal inventory_returned
        if seam == "files":
            raise secondary
        pins = real_files(path, except_names=except_names)
        inventory_returned = True
        return pins

    def stat(path: Path, *, follow_symlinks: bool = True) -> os.stat_result:
        nonlocal inventory_returned
        if seam == "stat" and inventory_returned and path == root / "request.json":
            inventory_returned = False
            raise secondary
        return real_stat(path, follow_symlinks=follow_symlinks)

    monkeypatch.setattr(ladder_entry, "write", write)
    monkeypatch.setattr(ladder_entry, "files", files)
    monkeypatch.setattr(Path, "stat", stat)


@pytest.mark.parametrize("seam", ["first-error", "files", "stat", "process"])
@pytest.mark.parametrize("kind", ["interruption", "ordinary"])
@isolated_main_case
def test_actual_main_preserves_exact_original_across_publication_failure(
    checkpoint_entry: Entry, monkeypatch: pytest.MonkeyPatch, seam: str, kind: str,
) -> None:
    entry, root = checkpoint_entry, checkpoint_entry.tmp / "run"
    original = KeyboardInterrupt("original execution interruption") if kind == "interruption" else RuntimeError(
        "original execution refusal")
    secondary = OSError(f"secondary {seam} publication failure")
    boundary = CheckpointBoundary(entry.repo, root, "run")

    def prepare(manifest: CaseData, archive: ArchiveAdmission,
                bundle: CaseData) -> tuple[native.NativeSetup, CaseData]:
        raise original

    monkeypatch.setattr(boundary, "prepare", prepare)
    fail_main_publication(monkeypatch, root, seam, secondary)
    with pytest.raises(type(original)) as caught:
        ladder_entry.main(["run", str(root), str(entry.repo), *qualified(entry.repo)], boundary=boundary)
    assert caught.value is original
    assert any(str(secondary) in note for note in original.__notes__)
    assert list(root.glob("T*/flight/arc-*.json.gz")) == []
    if seam == "first-error":
        assert not (root / "first-error.json").exists()
        assert read(root / "process.json")["status"] == (
            "interrupted" if kind == "interruption" else "process-error")
    else:
        assert read(root / "first-error.json") == {"type": type(original).__name__, "message": str(original)}
        assert not (root / "process.json").exists()


@pytest.mark.parametrize("seam", ["files", "stat", "process"])
@isolated_main_case
def test_actual_main_preserves_unexpected_active_base_exception(
    checkpoint_entry: Entry, monkeypatch: pytest.MonkeyPatch, seam: str,
) -> None:
    entry, root = checkpoint_entry, checkpoint_entry.tmp / "run"
    original, secondary = SystemExit("unexpected active exit"), OSError(f"secondary {seam} failure")
    boundary = CheckpointBoundary(entry.repo, root, "run")

    def prepare(manifest: CaseData, archive: ArchiveAdmission,
                bundle: CaseData) -> tuple[native.NativeSetup, CaseData]:
        raise original

    monkeypatch.setattr(boundary, "prepare", prepare)
    fail_main_publication(monkeypatch, root, seam, secondary)
    with pytest.raises(SystemExit) as caught:
        ladder_entry.main(["run", str(root), str(entry.repo), *qualified(entry.repo)], boundary=boundary)
    assert caught.value is original
    assert any(str(secondary) in note for note in original.__notes__)
    assert not (root / "process.json").exists()
    assert list(root.glob("T*/flight/arc-*.json.gz")) == []


@pytest.mark.parametrize("seam", ["files", "stat", "process"])
@pytest.mark.parametrize("kind", ["ordinary", "interruption"])
@isolated_main_case
def test_actual_main_first_cleanup_failure_after_complete_body_remains_fatal(
    checkpoint_entry: Entry, monkeypatch: pytest.MonkeyPatch, seam: str, kind: str,
) -> None:
    entry, root = checkpoint_entry, checkpoint_entry.tmp / "run"
    secondary = OSError(f"first {seam} custody failure") if kind == "ordinary" else KeyboardInterrupt(
        f"first {seam} cleanup interruption")
    fail_main_publication(monkeypatch, root, seam, secondary)
    with pytest.raises(type(secondary)) as caught:
        ladder_entry.main(["run", str(root), str(entry.repo), *qualified(entry.repo)],
                          boundary=CheckpointBoundary(entry.repo, root, "run"))
    assert caught.value is secondary
    assert read(root / "result.json")["complete"] is True
    assert len(list(root.glob("T*/flight/arc-*.json.gz"))) == 50
    assert read(root / "first-error.json") == {"type": type(secondary).__name__, "message": str(secondary)}
    assert not (root / "process.json").exists()


@pytest.mark.parametrize("seam", ["first-error", "files", "stat", "process"])
@isolated_main_case
def test_actual_main_real_cancellation_survives_publication_failure(
    checkpoint_entry: Entry, monkeypatch: pytest.MonkeyPatch, seam: str,
) -> None:
    entry, root = checkpoint_entry, checkpoint_entry.tmp / "run"
    select(entry, "cancel-before-first")
    secondary = OSError(f"secondary {seam} after real cancellation")
    fail_main_publication(monkeypatch, root, seam, secondary)
    with pytest.raises(KeyboardInterrupt) as caught:
        ladder_entry.main(["run", str(root), str(entry.repo), *qualified(entry.repo)],
                          boundary=CheckpointBoundary(entry.repo, root, "run"))
    assert any(str(secondary) in note for note in caught.value.__notes__)
    assert (root / "cancel.request").is_file()
    assert list(root.glob("T*/flight/arc-*.json.gz")) == []
    if seam == "first-error":
        assert read(root / "process.json")["status"] == "interrupted"
    else:
        assert read(root / "first-error.json")["type"] == "KeyboardInterrupt"
        assert not (root / "process.json").exists()


@pytest.mark.parametrize("seam", ["files", "stat", "process"])
@isolated_main_case
def test_actual_main_caller_exception_cannot_hide_first_cleanup_failure(
    checkpoint_entry: Entry, monkeypatch: pytest.MonkeyPatch, seam: str,
) -> None:
    entry, root = checkpoint_entry, checkpoint_entry.tmp / "run"
    unrelated = RuntimeError("unrelated caller error still being handled")
    secondary = OSError(f"first {seam} failure belongs to main")
    fail_main_publication(monkeypatch, root, seam, secondary)
    try:
        raise unrelated
    except RuntimeError:
        with pytest.raises(OSError) as caught:
            ladder_entry.main(["run", str(root), str(entry.repo), *qualified(entry.repo)],
                              boundary=CheckpointBoundary(entry.repo, root, "run"))
    assert caught.value is secondary
    assert getattr(unrelated, "__notes__", []) == []
    assert read(root / "result.json")["complete"] is True
    assert len(list(root.glob("T*/flight/arc-*.json.gz"))) == 50
    assert read(root / "first-error.json") == {"type": "OSError", "message": str(secondary)}
    assert not (root / "process.json").exists()


def test_cold_main_nonisolated_guard_precedes_checkpoint_boundary(checkpoint_entry: Entry) -> None:
    root = checkpoint_entry.tmp / "nonisolated-main"
    process = checkpoint_entry.invoke("inventory", root, isolated=False)
    assert process.returncode == 2
    assert b"requires isolated Python and output outside the checkout" in process.stderr
    assert not root.exists()
