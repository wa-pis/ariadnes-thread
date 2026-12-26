"""Saved E45 operands and exact installed refusal, without another native ABI."""

from __future__ import annotations

from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path

from native_epoch_clock_contract import Refusal
from space_nav.research_e36.trial import CaseData
from space_nav.research_native_epoch import ignition_contract as contract, ignition_entry


def _checked(repo: Path, name: str, expected: str) -> bytes:
    """Authenticate immutable repository bytes independently of prefix admission."""
    path = repo / name
    assert path.is_file() and not path.is_symlink(), name
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, name
    return raw


def static_ignition_operands(repo: Path) -> tuple[CaseData, dict[str, str]]:
    """Keep saved-plan positives independent of the actual installed-byte guard.

    This is test data, never CaptureSession qualification or dispatch authority.
    The real cold entry is always invoked separately with its guards unchanged.
    """
    design = json.loads(_checked(repo, contract.DESIGN_PATH, contract.DESIGN_SHA256))
    assert design["schema"] == "ariadna-e45-ignition-rebaseline-design-v1"
    assert design["execution_authority"] is design["runtime_changes"] is False
    assert design["base_revision"] == contract.BASE_REVISION
    for name, pin in design["evidence_files"].items():
        _checked(repo, name, pin)
    retention = json.loads(_checked(repo, contract.RETENTION_PATH, contract.RETENTION_SHA256))
    assert len(design["pins"]) == 18
    for name, pin in design["pins"].items():
        assert name.startswith("docs/adr/experiments/0445/")
        assert retention["digests"][name.removeprefix("docs/adr/experiments/0445/")] == pin
        _checked(repo, name, pin)
    trial = json.loads(_checked(repo, contract.TRIAL_PATH, contract.TRIAL_SHA256))
    raw_plan = gzip.decompress(_checked(repo, contract.PLAN_PATH, contract.PLAN_SHA256))
    assert sha256(raw_plan).hexdigest() == contract.PLAN_RAW_SHA256
    plan = json.loads(raw_plan)
    assert plan["trial"] == trial and plan["profiles"] == list(contract.PROFILE_IDS)
    segments = plan["segments"]
    assert len(segments) == 4398
    assert [row["index"] for row in segments] == list(range(4398))
    assert sum(row["logical_arc"] == "day-coast" for row in segments) == 24
    assert sum(row["logical_arc"] == "transit-coast" for row in segments) == 4373
    assert sum(row["endpoint_kind"] == "exact-hour" for row in segments) == 4395
    assert segments[0]["start_epoch_tdb_s_hex"] == trial["epochs"][0]
    assert segments[-1]["end_epoch_tdb_s_hex"] == trial["epochs"][3]
    for previous, row in zip(segments, segments[1:], strict=False):
        assert previous["end_epoch_tdb_s_hex"] == row["start_epoch_tdb_s_hex"]
    for row in segments:
        end = Fraction(float.fromhex(row["end_epoch_tdb_s_hex"]))
        native = row["target_native"]
        assert native["full_hours"] == end // 3600
        assert Fraction(float.fromhex(native["seconds_into_hour_hex"])) == end % 3600
    prior43 = json.loads(_checked(repo, contract.PRIOR_E43_PATH, contract.PRIOR_E43_SHA256))
    prior44 = json.loads(_checked(repo, contract.PRIOR_E44_PATH, contract.PRIOR_E44_SHA256))
    controls = json.loads(_checked(repo, contract.CONTROL_INPUTS_PATH, contract.CONTROL_INPUTS_SHA256))
    assert prior43["retained_executed"] is prior44["retained_executed"] is False
    assert prior43["terminal_bridge"] == prior44["terminal_bridge"]
    assert controls["qualification_only"] is True and controls["retained_executed"] is False
    assert controls["physical_validation"] is controls["target_closure"] is False
    assert controls["plan_sha256"] == contract.PLAN_RAW_SHA256
    fixture = controls["prior_fixture"]
    _checked(repo, fixture["path"], fixture["sha256"])
    installed: dict[str, str] = {}
    for inventory in (prior43["terminal_installed_sha256"], prior44["installed_source_binary_sha256"],
                      prior44["native_control_installed_sha256"],
                      controls["qualification_backend"]["source_sha256"],
                      controls["installed_dependency_sha256"]):
        for name, pin in inventory.items():
            assert name not in installed or installed[name] == pin
            installed[name] = pin
    # The published E45 inventory is immutable historical source evidence. A
    # later continuation must not relabel its sources as this old mission scope.
    qualification = json.loads(_checked(
        repo, "docs/adr/experiments/0455-recovery-qualification.json",
        "fe1374f866c512739451809d0f57125634d6e23b3ea674c1ecc2d8eca6aa9fb8"))
    sources = qualification["inputs"]["sources"]
    bundle = {"prior_E44_qualification": prior44,
              "original_base": {"manifest": {"sources": design["references"]["T2"]["old_source_pins"]}}}
    return plan | {"design_sha256": contract.DESIGN_SHA256,
                   "compatibility": ignition_entry.compatibility(sources, bundle)}, installed


def installed_ignition_refusal(prefix: Path, installed: dict[str, str]) -> Refusal | None:
    """Predict the original first E45 installed-file error in its actual order."""
    if not prefix.is_dir() or prefix.is_symlink():
        return Refusal(contract.IgnitionContractError, "E45: linked or missing evidence root")
    for name, pin in installed.items():
        relative = Path(name)
        assert not relative.is_absolute() and all(part not in (".", "..") for part in relative.parts)
        current = prefix
        for part in relative.parts:
            current /= part
            if current.is_symlink():
                return Refusal(contract.IgnitionContractError, "E45: linked retained component")
        if not current.is_file():
            return Refusal(contract.IgnitionContractError, f"E45: missing saved file: {name}")
        try:
            raw = current.read_bytes()
        except OSError as error:
            return Refusal(type(error), str(error))
        if sha256(raw).hexdigest() != pin:
            return Refusal(contract.IgnitionContractError, f"E45: saved digest differs: {name}")
    return None


def continuation_source_refusal(repo: Path) -> Refusal:
    """Predict the legacy entry's refusal of the distinct E46 source addition.

    This independent counterexample does not call mission compatibility and
    does not replace the earlier installed-prefix refusal in entry ordering.
    """
    prior = json.loads(_checked(repo, contract.PRIOR_E44_PATH, contract.PRIOR_E44_SHA256))
    name = "src/space_nav/research_native_epoch/continuation_inventory.py"
    assert name not in prior["inputs"]["sources"]
    assert (repo / name).is_file() and not (repo / name).is_symlink()
    assert not name.startswith("src/space_nav/research_native_epoch/ignition_")
    return Refusal(ValueError, "E37: E45 unrelated executable source change")
