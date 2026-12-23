"""Actual cold E43 entry with independent artificial data and clock objects."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import cast

import pytest

from space_nav import research_propagation as propagation
from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e33 import native
from space_nav.research_e36.trial import CaseData, digest
from space_nav.research_e37.inputs import ARCS, PROFILES, read
from space_nav.research_e41.storage import files
from space_nav.research_native_epoch import capture, inputs as terminal_inputs
from space_nav.research_native_epoch.__main__ import TERMINAL_FLAGS, TERMINAL_SCHEMA
from space_nav.research_native_epoch.audit import _CLOCK
from space_nav.research_native_epoch.terminal import (
    stage_terminal_constructor_argument, stage_terminal_history, stage_terminal_settings,
)
from space_nav.research_native_epoch.terminal_audit import audit_bridge_qualification
from space_nav.research_precision_profiles import get_profile
from test_native_epoch_entry import (
    Entry, EntryBoundary, Time as EpochTime, artificial_arcs, entry as epoch_entry,
    qualified, replace, tnw_admission,
)

REPO = Path(__file__).resolve().parents[1]


class Time(EpochTime):
    """Independent same-hour controls and mission labels without native imports."""

    def __hash__(self) -> int:
        return hash((self.hours, self.seconds))

    def __lt__(self, other: Time) -> bool:
        return (self.hours, self.seconds) < (other.hours, other.seconds)

    def __iadd__(self, seconds: float) -> None:
        step = type(self)(seconds)
        changed = type(self)(self.hours + step.hours, self.seconds + step.seconds)
        self.hours, self.seconds = changed.hours, changed.seconds


Time.__module__ = "tudatpy.kernel.astro.time_representation"


class UnavailableTime(Time):
    """Original clock operations succeed while scalar proof extraction fails."""

    def __getstate__(self) -> tuple[int, float]:
        raise RuntimeError("manufactured end scalar extraction failure")


class MassPropagatorSettings(SimpleNamespace):
    """Artificial native settings type; imported native modules remain forbidden."""


MassPropagatorSettings.__module__ = "tudatpy.kernel.dynamics.propagation_setup.propagator"


def stage(keys: list[Time], rows: list[list[float]], settings: CaseData, *,
          changed: bool = False, mass_backend: bool = False) -> None:
    """Exercise the real optional hooks around an artificial completed dispatch."""
    integrator = SimpleNamespace()
    processing = SimpleNamespace(results_save_frequency_in_steps=1,
                                 results_save_frequency_in_seconds=float("nan"))
    coupled_type = MassPropagatorSettings if mass_backend else SimpleNamespace
    coupled = coupled_type(processing_settings=processing)
    stage_terminal_constructor_argument(settings, integrator)
    stage_terminal_settings(coupled, integrator, phase="before")
    if changed:
        processing.results_save_frequency_in_steps = 2
    stage_terminal_settings(coupled, integrator, phase="after")
    stage_terminal_history(keys, dict(zip(keys, rows, strict=True)), backward=keys[-1] < keys[0])


def artificial_bridge(tmp_path: Path) -> tuple[CaseData, CaseData]:
    controls = []
    inputs = []
    manifest = read(REPO / terminal_inputs.TERMINAL_CONTROL_INPUTS)
    backend_recipe = manifest["qualification_backend"]
    words = [float(v).hex() for v in (1, -2, 3, -4, 5, -6, 2000)]
    for name, kind, stop, step in (("time", "time", 101.0, None),
                                    ("forward", "zero-ode", 101.0, 2.0),
                                    ("backward", "zero-ode", 99.0, -2.0)):
        item = {"id": name, "kind": kind, "predecessor_constructor": {
            "full_periods": 0, "seconds_into_period_hex": 100.0.hex()}, "scheduled_hex": stop.hex()}
        if step is not None:
            item["first_step_s_hex"] = step.hex()
        inputs.append(item)
        directory = tmp_path / name
        directory.mkdir()
        identity = {"control": name}
        predecessor, terminal = Time(100.0), Time(stop)
        keys = [predecessor, terminal]
        with capture.CaptureSession(directory, identity, qualifier=lambda: deepcopy(_CLOCK), terminal=True) as session:
            with session.bind_arc("clock-control", incoming=words, origin=None, metadata={
                "index": 0, "profile": "artificial-clock-control",
                "start_epoch_tdb_s_hex": 100.0.hex(), "end_epoch_tdb_s_hex": stop.hex()}):
                settings = get_profile(PROFILES[0]).settings_for("coast")
                if step is not None:
                    settings["initial_step_s"] = step
                stage(keys, [[float.fromhex(v) for v in words]] * 2, settings, mass_backend=True)
                with session.bind_boundary("end"):
                    propagation._exact_native_epoch_receipt(terminal, stop)
        report = session.evidence()
        capsule = read(directory / report["terminal"]["capsules"][0]["path"])
        epoch = read(directory / report["checks"][0]["path"])
        controls.append({"id": name, "kind": kind, "input": item, "capsule": capsule,
                         "epoch_witness": epoch, "known_predecessor": capture._snapshot(predecessor),
                         "constant_state_hex": words,
                         "backend": {
                             "kind": "source-bound-factory-arguments", "factory": "mass",
                             "settings_type": "MassPropagatorSettings",
                             "auxiliary_names": backend_recipe["auxiliary_names"], "mass_rate_models": {},
                             "initial_state_hex": words, "set_integrated_result": False,
                             "clear_numerical_solution": False,
                             "native_names_and_rates_readback": "unavailable",
                             "source_sha256": backend_recipe["source_sha256"]},
                         "history": [{"epoch": key.to_float().hex(), "vehicle": words} for key in keys]})
    installed = read(REPO / "docs/adr/experiments/0448-terminal-time-design.json")["installed_source_binary_sha256"]
    installed |= terminal_inputs.TERMINAL_INSTALLED_EXTRA
    installed |= backend_recipe["source_sha256"]
    manifest["controls"] = inputs
    pin = digest(manifest)
    bridge = {"schema": "ariadna-native-terminal-bridge-v1", "status": "conditional-lossless-saved-domain",
              "direct_internal_observation": False, "inputs_sha256": pin,
              "installed_sha256": installed, "controls": controls}
    verdict = audit_bridge_qualification(bridge, expected_inputs_sha256=pin,
                                         expected_installed_sha256=installed, expected_inputs=manifest)
    assert verdict["artifact_valid"] and verdict["qualified"], verdict
    return manifest, bridge


class TerminalBoundary(EntryBoundary):
    """Keep maintained admission/authorization/collection/audit in the cold child."""

    saved_terminal = staticmethod(EntryBoundary.saved)

    @staticmethod
    def inputs(repo: Path) -> CaseData:
        result = EntryBoundary.inputs(repo)
        result["sources"]["src/space_nav/trajectory.py"] = file_sha256(repo / "src/space_nav/trajectory.py")
        return result

    def evaluate(self, setup: native.NativeSetup, saved: CaseData, profile: str,
                 directory: Path, retain: Callable[[int, CaseData], None], *,
                 approach_only: bool, stop_after_day: bool) -> CaseData:
        assert self.mode == "run", "cold audit invoked evaluator"
        assert approach_only is True and stop_after_day is True and profile == PROFILES[0]
        print(f"terminal-evaluator-pid:{os.getpid()}", flush=True)
        data = cast(SimpleNamespace, setup)
        base, bundle = data.base, data.bundle
        arcs = artificial_arcs(base, bundle["trial"])
        admission = tnw_admission(base, saved)
        error = None
        records = []
        for index, record in enumerate(arcs):
            if index == 0 and bundle["fixture"] == "prefix-mismatch":
                record["checks"] += 1
            labels = saved["epochs"][index:index + 2]
            keys = [Time(float.fromhex(label)) for label in labels]
            if bundle["fixture"] == "epoch-refusal" and index == 1:
                final = keys[-1]
                keys[-1] = Time(final.hours, final.seconds + 2**-30)
            if bundle["fixture"] == "epoch-capture-incomplete" and index == 1:
                final = keys[-1]
                keys[-1] = UnavailableTime(final.hours, final.seconds)
            local = [record["origin"][0][key] for key in (
                "initial_local_state_si_hex", "terminal_local_state_si_hex")]
            try:
                stage(keys, [[float.fromhex(v) for v in row] for row in local],
                      record["settings"],
                      changed=bundle["fixture"] == "terminal-incomplete" and index == 1)
                propagation._exact_native_start_receipt(keys, float.fromhex(labels[0]), Time, ARCS[index])
                propagation._exact_native_epoch_receipt(keys[0], float.fromhex(labels[0]))
                propagation._exact_native_epoch_receipt(keys[-1], float.fromhex(labels[1]))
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


@pytest.fixture
def terminal_entry(tmp_path: Path) -> Entry:
    original = epoch_entry.__wrapped__(tmp_path)
    (original.repo / "src/space_nav/trajectory.py").write_bytes((REPO / "src/space_nav/trajectory.py").read_bytes())
    control_inputs, bridge = artificial_bridge(tmp_path)
    fixture = read(original.repo / "fixture.json")
    fixture["bundle"].update(terminal_design_sha256="d" * 64,
                              terminal_control_inputs_sha256=bridge["inputs_sha256"],
                              terminal_control_inputs=control_inputs,
                              terminal_installed_sha256=bridge["installed_sha256"])
    replace(original.repo / "fixture.json", fixture)
    wrapper = tmp_path / "cold_terminal.py"
    wrapper.write_text(
        "import sys\nfrom pathlib import Path\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy'):\n"
        "   raise AssertionError('cold terminal imported native or optimizer: '+fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        f"sys.path.insert(0, {str(Path(__file__).resolve().parent)!r})\n"
        "from test_native_terminal_entry import TerminalBoundary\n"
        "from space_nav.research_native_epoch.__main__ import main\n"
        "main(boundary=TerminalBoundary(Path(sys.argv[3]),Path(sys.argv[2]),sys.argv[1]))\n"
        "assert not any(k.split('.')[0] in ('tudatpy','spiceypy','scipy') for k in sys.modules)\n"
    )

    def invoke(mode: str, output: Path, *args: str,
               isolated: bool = True) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, "-IB" if isolated else "-B", str(wrapper), mode,
                               str(output), str(original.repo), *args, "--terminal"],
                              stdin=subprocess.DEVNULL, capture_output=True, check=False)

    entry = Entry(original.repo, tmp_path, invoke)
    inventory = tmp_path / "terminal-inventory.json"
    process = invoke("inventory", inventory)
    assert process.returncode == 0, process.stderr.decode()
    qualification = {"schema": TERMINAL_SCHEMA, **read(inventory), **dict.fromkeys(TERMINAL_FLAGS, True),
                     "terminal_bridge": bridge, "retained_executed": False}
    for name in ("qualification.json", "committed-qualification.json"):
        replace(entry.repo / name, qualification)
    return entry


def select(entry: Entry, name: str) -> None:
    data = read(entry.repo / "fixture.json")
    data["bundle"]["fixture"] = name
    replace(entry.repo / "fixture.json", data)


def execute(entry: Entry) -> Path:
    root = entry.tmp / "run"
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode == 0, process.stderr.decode()
    assert b"terminal-evaluator-pid:" in process.stdout or read(root / "result.json")["attempted_arcs"] == 0
    return root


def reledger(root: Path) -> None:
    process = read(root / "process.json")
    process["digests"] = files(root, except_names=("process.json",))
    process["files"] = len(process["digests"])
    process["retained_bytes"] = sum((root / p).stat().st_size for p in process["digests"])
    replace(root / "process.json", process)


def test_actual_terminal_cold_entry_and_native_free_audit(terminal_entry: Entry) -> None:
    entry = terminal_entry
    preflight = entry.tmp / "preflight.json"
    process = entry.invoke("preflight", preflight, *qualified(entry.repo))
    assert process.returncode == 0, process.stderr.decode()
    assert read(preflight)["attempted_arcs"] == 0
    root = execute(entry)
    assert read(root / "request.json")["stage"] == "E43.3"
    report = read(root / "capture.json")
    assert len(report["terminal"]["capsules"]) == 2 and len(report["checks"]) == 6
    process = entry.invoke("audit", root)
    assert process.returncode == 0, process.stderr.decode()
    audit = read(root / "audit.json")
    assert audit["artifact_valid"] and audit["capture_complete"]
    assert audit["attempted_arcs"] == 2 and audit["prefix_match"] is True
    assert len(audit["terminal"]["capsules"]) == 2
    assert all(v["history_bound"] and v["epoch_witness_bound"] for v in audit["terminal"]["capsules"])
    assert not audit["terminal"]["direct_internal_observation"]
    assert b"terminal-evaluator-pid:" not in process.stdout


@pytest.mark.parametrize("name,attempts,outcome", [
    ("prefix-mismatch", 1, "prefix-mismatch"),
    ("epoch-refusal", 2, "epoch-refusal-captured"),
    ("terminal-incomplete", 2, "capture-incomplete"),
    ("epoch-capture-incomplete", 2, "capture-incomplete"),
    ("cancel-before-first", 0, "cancelled"),
    ("cancel-during-burn", 1, "cancelled"),
])
def test_terminal_original_failure_and_cancellation_stop_later_work(
    terminal_entry: Entry, name: str, attempts: int, outcome: str,
) -> None:
    select(terminal_entry, name)
    root = execute(terminal_entry)
    assert read(root / "result.json")["attempted_arcs"] == attempts
    process = terminal_entry.invoke("audit", root)
    assert process.returncode == 0, process.stderr.decode()
    audited = read(root / "audit.json")
    assert audited["outcome"] == outcome and audited["attempted_arcs"] == attempts
    assert not (root / "flight/arc-2.json.gz").exists()


@pytest.mark.parametrize("reason", ["schema", "flag", "bridge", "dirty", "unpushed", "source", "missing",
                                    "backend-factory", "backend-processing", "backend-initial"])
def test_terminal_authority_refuses_before_native_output(terminal_entry: Entry, reason: str) -> None:
    entry = terminal_entry
    if reason in ("dirty", "unpushed"):
        data = read(entry.repo / "fixture.json")
        data[reason] = True
        replace(entry.repo / "fixture.json", data)
    elif reason == "source":
        (entry.repo / "src/space_nav/artificial.py").write_text('"""Changed after qualification."""\n')
    elif reason != "missing":
        q = read(entry.repo / "qualification.json")
        if reason == "schema":
            q["schema"] = "ariadna-e42-native-epoch-qualification-v1"
        elif reason == "flag":
            q["terminal_bridge_passed"] = 1
        elif reason == "backend-factory":
            q["terminal_bridge"]["controls"][0]["backend"]["factory"] = "custom_state"
        elif reason == "backend-processing":
            q["terminal_bridge"]["controls"][0]["backend"]["set_integrated_result"] = 0
        elif reason == "backend-initial":
            q["terminal_bridge"]["controls"][0]["backend"]["initial_state_hex"][-1] = 2001.0.hex()
        else:
            q["terminal_bridge"]["direct_internal_observation"] = True
        for name in ("qualification.json", "committed-qualification.json"):
            replace(entry.repo / name, q)
    root = entry.tmp / "refused"
    process = entry.invoke("run", root, *(() if reason == "missing" else qualified(entry.repo)))
    assert process.returncode != 0 and not root.exists()
    assert b"terminal-evaluator-pid:" not in process.stdout


@pytest.mark.parametrize("reason", ["missing", "extra", "row", "scope", "epoch", "summary", "prefix", "settings", "builder"])
def test_terminal_cold_audit_rejects_tampering_with_rebuilt_process_ledger(
    terminal_entry: Entry, reason: str,
) -> None:
    root = execute(terminal_entry)
    path = root / "epoch-capture/terminal-capsule-00000001.json"
    if reason == "missing":
        path.unlink()
    elif reason == "extra":
        (root / "epoch-capture/extra.json").write_bytes(b"{}")
    elif reason == "prefix":
        replace(root / "prefix.json", {"match": False})
    elif reason == "summary":
        report = read(root / "capture.json")
        report["terminal"]["capsules"] = report["terminal"]["capsules"][:1]
        replace(root / "capture.json", report)
    else:
        raw = read(path)
        if reason == "row":
            raw["saved"]["ordered_local_rows"][-1]["local_si_hex"][-1] = 1000.0.hex()
        elif reason == "scope":
            raw["scope"]["incoming"][-1] = 1000.0.hex()
        elif reason == "settings":
            for side in ("before", "after"):
                raw["settings"][side]["constructor"]["settings"]["minimum_step_s"] = 1.0
        elif reason == "builder":
            for side in ("before", "after"):
                raw["settings"][side]["constructor"]["builder_sha256"] = "a" * 64
        else:
            raw["epoch_witness"]["ordinal"] = 4
        replace(path, raw)
        report = read(root / "capture.json")
        report["terminal"]["capsules"][-1]["sha256"] = file_sha256(path)
        replace(root / "capture.json", report)
    reledger(root)
    process = terminal_entry.invoke("audit", root)
    assert process.returncode != 0 and not (root / "audit.json").exists()
    assert b"terminal-evaluator-pid:" not in process.stdout
