"""Artificial data-boundary E45 custody and independent frozen-plan checks."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_native_epoch import ignition_contract as contract

REPO = Path(__file__).resolve().parents[1]


def encoded(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = encoded(value)
    path.write_bytes(gzip.compress(raw, mtime=0) if path.suffix == ".gz" else raw)


@pytest.fixture
def trial() -> dict[str, Any]:
    return read_json(REPO / contract.TRIAL_PATH)


def test_frozen_plan_matches_independent_serialized_design(trial: dict[str, Any]) -> None:
    actual = contract.plan(trial)
    raw = gzip.decompress((REPO / contract.PLAN_PATH).read_bytes())
    assert encoded(actual) == raw
    assert sha256(raw).hexdigest() == contract.PLAN_RAW_SHA256
    rows = actual["segments"]
    assert len(rows) == 4398
    assert [row["index"] for row in rows] == list(range(4398))
    assert sum(row["logical_arc"] == "day-coast" for row in rows) == 24
    assert sum(row["logical_arc"] == "transit-coast" for row in rows) == 4373
    assert sum(row["endpoint_kind"] == "exact-hour" for row in rows) == 4395
    assert rows[24]["end_epoch_tdb_s_hex"] == rows[25]["start_epoch_tdb_s_hex"] == trial["epochs"][2]
    assert rows[-1]["end_epoch_tdb_s_hex"] == trial["epochs"][3]
    for previous, row in zip(rows, rows[1:], strict=False):
        assert previous["end_epoch_tdb_s_hex"] == row["start_epoch_tdb_s_hex"]
    for row in rows:
        end = Fraction(float.fromhex(row["end_epoch_tdb_s_hex"]))
        target = row["target_native"]
        assert target["full_hours"] == end // 3600
        assert Fraction(float.fromhex(target["seconds_into_hour_hex"])) == end % 3600
        assert "ordinal" not in row
    assert actual["execution_authority"] is actual["physical_validation"] is actual["target_closure"] is False


@pytest.mark.parametrize("field,value", [
    ("index", True), ("origin_slot", True), ("coast_ordinal", False),
    ("ordinal", 1), ("name", "day-coast-0100"),
    ("end_epoch_tdb_s_hex", "nan"), ("endpoint_kind", "original-burn"),
])
def test_segment_rejects_typed_alias_or_changed_word(
    trial: dict[str, Any], field: str, value: Any,
) -> None:
    row = contract.plan(trial)["segments"][1]
    row[field] = value
    with pytest.raises(contract.IgnitionContractError):
        contract.validate_segment(row)


@pytest.mark.parametrize("index", [0, 24, 25, 99, 100, 999, 1000, 4397])
def test_segment_validation_is_exact_and_independent_copy(trial: dict[str, Any], index: int) -> None:
    source = contract.plan(trial)["segments"][index]
    result = contract.validate_segment(source)
    result["target_native"]["full_hours"] = 0
    assert source["target_native"]["full_hours"] > 0
    assert contract.validate_segment(source) == source


@pytest.mark.parametrize("change", ["omit", "extra", "reorder99", "alias", "case39", "phase"])
def test_plan_rejects_changed_topology_and_unaccepted_probe(trial: dict[str, Any], change: str) -> None:
    value = contract.plan(trial)
    if change == "omit":
        value["segments"].pop()
    elif change == "extra":
        value["segments"].append(deepcopy(value["segments"][-1]))
    elif change == "reorder99":
        value["segments"][99:101] = value["segments"][99:101][::-1]
    elif change == "alias":
        value["execution_authority"] = 0
    elif change == "case39":
        value["trial"]["controls_hex"][1] = "0x1.cc355ad792c75p-3"
    else:
        value["trial"]["phase_hex"] = "0x0.0p+0"
    with pytest.raises(contract.IgnitionContractError):
        contract.validate_plan(value)


def test_original_profile_settings_match_independent_saved_inventory() -> None:
    design = read_json(REPO / contract.DESIGN_PATH)
    for role, identity in zip(("T2", "T3"), contract.PROFILE_IDS, strict=True):
        for coast, logical in ((False, "departure-burn"), (True, "day-coast"), (True, "transit-coast")):
            expected = design["integrator_settings_by_profile_and_logical_arc"][role][logical]["settings"]
            assert encoded(contract.profile_settings(role, coast=coast)) == encoded(expected)
            assert contract.profile_settings(identity, coast=coast) == expected
    with pytest.raises(contract.IgnitionContractError):
        contract.profile_settings("T2", coast=1)  # type: ignore[arg-type]


class ArtificialArchive:
    """Manufactured archive bytes; real admission runs with injected frozen pins."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.root, self.monkeypatch = root, monkeypatch
        self.design = read_json(REPO / contract.DESIGN_PATH)
        self.design["evidence_files"] = {}
        self.design["reviews"] = {}
        self.trial = read_json(REPO / contract.TRIAL_PATH)
        self.prefix = root / "installed"
        self.prefix.mkdir()
        monkeypatch.setattr(contract.sys, "prefix", str(self.prefix))
        raw = b"artificial installed Time source\n"
        (self.prefix / "time.h").write_bytes(raw)
        self.installed = {"time.h": sha256(raw).hexdigest()}
        self.paths = list(self.design["pins"])
        resources = {"position_unit": "m", "velocity_unit": "m/s",
                     "time_scale": "TDB seconds since J2000", "aberration": "NONE"}
        context = {"seed": {"candidate_id": "d0004-t0001", "initial_mass_kg_hex": float(2000).hex(),
                            "dry_mass_kg_hex": float(500).hex(), "resources": resources,
                            "resources_sha256": sha256(encoded(resources)).hexdigest()},
                   "manifest": {"sources": {"science.py": "a" * 64}}}
        context_sha = sha256(encoded(context)).hexdigest()
        for role, case, identity in zip(("T2", "T3"), (30, 31), contract.PROFILE_IDS, strict=True):
            base = f"docs/adr/experiments/0445/campaign/observations/case-{case:08d}"
            ref = self.design["references"][role]
            ref["original_context_sha256"] = context_sha
            ref["old_source_pins"] = context["manifest"]["sources"]
            write_json(root / f"{base}/context.json", context)
            write_json(root / f"{base}/case.json", {"context_sha256": context_sha,
                "frozen": ref["reverse_entry7_hex"], "trial": self.trial})
            write_json(root / f"{base}/observation.json", {"trial": self.trial, "profile": identity,
                "status": "complete", "eligible": True})
            write_json(root / f"{base}/pair/trial.json", self.trial)
            write_json(root / f"{base}/pair/left/profile.json", {"profile": identity,
                "status": "complete", "error": None})
            for i, (logical, field) in enumerate((("departure-burn", "burn_end7_hex"),
                    ("day-coast", "day_end7_hex"), ("transit-coast", "ignition_end7_hex"))):
                start, end = self.trial["epochs"][i:i + 2]
                write_json(root / f"{base}/pair/left/arc-{i}.json.gz", {"name": logical,
                    "complete": True, "attempted": True, "first_rejected": None,
                    "end": ref[field], "history": [{"vehicle": ref[field]}],
                    "settings": self.design["integrator_settings_by_profile_and_logical_arc"][role][logical]["settings"],
                    "native_epochs": [{"actual": start, "scheduled": start},
                                      {"actual": end, "scheduled": end}]})
            reverse_settings = deepcopy(self.design["integrator_settings_by_profile_and_logical_arc"][role]["departure-burn"]["settings"])
            reverse_settings["initial_step_s"] *= -1
            write_json(root / f"{base}/pair/right/arc.json.gz", {"profile": identity,
                "status": "complete", "attempted": True, "error": None,
                "entry": ref["reverse_entry7_hex"], "end": ref["reverse_ignition7_hex"],
                "history": [{"vehicle": ref["reverse_ignition7_hex"]}],
                "settings": reverse_settings,
                "epochs": [{"actual": self.trial["epochs"][i], "scheduled": self.trial["epochs"][i]}
                           for i in (4, 3)]})
        plan_path = root / contract.PLAN_PATH
        plan_path.parent.mkdir(parents=True, exist_ok=True)
        plan_path.write_bytes((REPO / contract.PLAN_PATH).read_bytes())
        bridge = {"artificial": True}
        prior43 = {"schema": "ariadna-e43-terminal-time-qualification-v1", "terminal_bridge": bridge,
            "terminal_bridge_passed": True, "retained_executed": False, "clock": {"period_s": 3600},
            "terminal_installed_sha256": self.installed, "terminal_control_inputs": {},
            "terminal_control_inputs_sha256": "b" * 64}
        prior44 = {"schema": "ariadna-e44-checkpoint-ladder-qualification-v1", "terminal_bridge": bridge,
            "retained_executed": False, "installed_source_binary_sha256": self.installed,
            "native_control_installed_sha256": self.installed,
            **{k: True for k in ("portable_passed", "live_passed", "armed_cold_passed",
                                "static_domain_passed", "origin_reuse_passed", "controlled_ladder_passed")}}
        for path, value, constant in ((contract.PRIOR_E43_PATH, prior43, "PRIOR_E43_SHA256"),
                                      (contract.PRIOR_E44_PATH, prior44, "PRIOR_E44_SHA256")):
            write_json(root / path, value)
            monkeypatch.setattr(contract, constant, sha256((root / path).read_bytes()).hexdigest())
        self.controls = read_json(REPO / contract.CONTROL_INPUTS_PATH)
        self.controls["qualification_backend"]["source_sha256"] = self.installed
        self.controls["installed_dependency_sha256"] = self.installed
        self.controls["prior_fixture"] = {"path": "prior-fixture.json", "sha256": sha256(encoded({})).hexdigest()}
        write_json(root / "prior-fixture.json", {})
        self.seal()

    def seal(self) -> None:
        pins = {name: sha256((self.root / name).read_bytes()).hexdigest() for name in self.paths}
        self.design["pins"] = pins
        for settings in self.design["integrator_settings_by_profile_and_logical_arc"].values():
            for row in settings.values():
                row["sha256"] = pins[row["source_path"]]
        write_json(self.root / contract.RETENTION_PATH, {"digests": {
            name.removeprefix("docs/adr/experiments/0445/"): pin for name, pin in pins.items()}})
        retention_sha = sha256((self.root / contract.RETENTION_PATH).read_bytes()).hexdigest()
        self.design["reference_authority_sha256"] = retention_sha
        self.monkeypatch.setattr(contract, "RETENTION_SHA256", retention_sha)
        write_json(self.root / contract.DESIGN_PATH, self.design)
        design_sha = sha256((self.root / contract.DESIGN_PATH).read_bytes()).hexdigest()
        self.monkeypatch.setattr(contract, "DESIGN_SHA256", design_sha)
        self.controls["design_sha256"] = design_sha
        write_json(self.root / contract.CONTROL_INPUTS_PATH, self.controls)
        self.monkeypatch.setattr(contract, "CONTROL_INPUTS_SHA256",
                                sha256((self.root / contract.CONTROL_INPUTS_PATH).read_bytes()).hexdigest())


@pytest.fixture
def archive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ArtificialArchive:
    return ArtificialArchive(tmp_path, monkeypatch)


def test_actual_admission_authenticates_artificial_archive(archive: ArtificialArchive) -> None:
    bundle = contract.admit_static(archive.root)
    assert bundle["trial"] == archive.trial
    assert bundle["original_base"] == bundle["reference_contexts"]["T2"]
    assert len(bundle["plan"]["segments"]) == 4398
    assert set(bundle["archived_burns"]) == set(bundle["archived_rights"]) == {"T2", "T3"}
    assert bundle["native_control_installed_sha256"] == archive.installed
    assert bundle["native_control_inputs_sha256"] == contract.CONTROL_INPUTS_SHA256


@pytest.mark.parametrize("target", ["design", "plan", "retention", "reference", "installed", "controls"])
def test_custody_refuses_changed_bytes(archive: ArtificialArchive, target: str) -> None:
    path = {"design": archive.root / contract.DESIGN_PATH, "plan": archive.root / contract.PLAN_PATH,
            "retention": archive.root / contract.RETENTION_PATH, "reference": archive.root / contract.TRIAL_PATH,
            "installed": archive.prefix / "time.h", "controls": archive.root / contract.CONTROL_INPUTS_PATH}[target]
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(contract.IgnitionContractError):
        contract.admit_static(archive.root)


@pytest.mark.parametrize("change", ["incomplete", "context", "settings-alias", "native-word", "T3-target", "profile"])
def test_resealed_data_still_requires_exact_historical_semantics(
    archive: ArtificialArchive, change: str,
) -> None:
    base = "docs/adr/experiments/0445/campaign/observations/case-00000031/"
    if change in ("incomplete", "settings-alias", "native-word"):
        path = archive.root / f"{base}pair/left/arc-0.json.gz"
        value = json.loads(gzip.decompress(path.read_bytes()))
        if change == "incomplete":
            value["complete"] = False
        elif change == "settings-alias":
            value["settings"]["assess_termination_on_minor_steps"] = 0
        else:
            value["native_epochs"][0]["actual"] = "-0x0.0p+0"
    elif change == "T3-target":
        path = archive.root / f"{base}case.json"
        value = read_json(path)
        value["frozen"][-1] = "0x1.f400000000000p+10"
    elif change == "context":
        path = archive.root / f"{base}context.json"
        value = read_json(path)
        value["manifest"]["sources"]["science.py"] = "c" * 64
    else:
        path = archive.root / f"{base}observation.json"
        value = read_json(path)
        value["profile"] = contract.PROFILE_IDS[0]
    write_json(path, value)
    archive.seal()
    with pytest.raises(contract.IgnitionContractError):
        contract.admit_static(archive.root)


def test_symlink_is_not_accepted_as_pinned_evidence(archive: ArtificialArchive) -> None:
    path = archive.root / contract.TRIAL_PATH
    original = path.read_bytes()
    replacement = archive.root / "replacement.json"
    replacement.write_bytes(original)
    path.unlink()
    path.symlink_to(replacement)
    with pytest.raises(contract.IgnitionContractError, match="linked"):
        contract.admit_static(archive.root)


def test_actual_retained_admission_is_cold_and_science_free() -> None:
    """Authenticate saved operands and require actual admission or its exact refusal."""
    from checkpoint_ci_admission import exception_line
    from ignition_ci_admission import installed_ignition_refusal, static_ignition_operands

    _, installed = static_ignition_operands(REPO)
    refusal = installed_ignition_refusal(Path(sys.prefix), installed)
    if (platform.system(), platform.machine()) == ("Darwin", "arm64"):
        assert refusal is None
    code = """import sys
from importlib.abc import MetaPathFinder
from pathlib import Path
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):
   raise AssertionError('forbidden import '+fullname)
sys.meta_path.insert(0,Guard())
try:
 from space_nav.research_native_epoch.ignition_contract import admit_static, CONTROL_INPUTS_SHA256
 bundle=admit_static(Path(sys.argv[1]))
 assert len(bundle['plan']['segments'])==4398
 assert bundle['plan']['native_attempts_if_both_profiles_complete']==8796
 assert bundle['trial']==bundle['plan']['trial']
 assert bundle['trial']['controls_hex']!=bundle['original_base']['seed']['controls_hex']
 assert bundle['trial']['epochs']!=bundle['original_base']['seed']['epochs_tdb_s_hex']
 assert bundle['original_base']==bundle['reference_contexts']['T2']==bundle['reference_contexts']['T3']
 assert bundle['original_base']['cutoff']!=bundle['archived_rights']['T2']['entry']
 assert bundle['archived_rights']['T2']['entry']==bundle['archived_rights']['T3']['entry']
 assert bundle['archived_rights']['T2']['settings']['initial_step_s']==-0.0625
 assert bundle['archived_rights']['T3']['settings']['initial_step_s']==-0.03125
 assert bundle['native_control_inputs_sha256']==CONTROL_INPUTS_SHA256
 assert len(bundle['native_control_installed_sha256'])==39
 print('actual-retained-admission:4398/8796;installed:39')
finally:
 assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)
 print('science-imports:0')
"""
    result = subprocess.run([sys.executable, "-IB", "-c", code, str(REPO)],
                            stdin=subprocess.DEVNULL, capture_output=True, check=False)
    if refusal is not None:
        assert result.returncode != 0
        assert result.stderr.decode().splitlines()[-1] == exception_line(refusal)
        assert result.stdout == b"science-imports:0\n"
        return
    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout == b"actual-retained-admission:4398/8796;installed:39\nscience-imports:0\n"
