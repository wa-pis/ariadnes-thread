"""Saved-only epoch input custody and explicit campaign source identities."""

from __future__ import annotations

import gzip
from pathlib import Path
import subprocess
import sys

from .capture import qualified_clock
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import read, require

DESIGN = "docs/adr/experiments/0446-native-epoch-design.json"
DESIGN_SHA = "5e6571c24904f91df37cfa68a15ff87404553ed46a0a87dd9e0ea80b6958af3c"
OLD_HEAD = "15c743fe9530d9d737d5263fbca9b7ff67612946"
ALLOWED = frozenset({"src/space_nav/research_propagation.py",
                     "src/space_nav/research_e37/flight.py",
                     "src/space_nav/research_e37/verify.py"})


def compressed(path: Path) -> CaseData:
    """Read canonical data only, never deserialize an executable native object."""
    import json

    raw = gzip.decompress(path.read_bytes())
    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw, "noncanonical diagnostic arc")
    return value


def safe_file(root: Path, name: str) -> Path:
    """Admit an ordinary relative file with no linked path components."""
    relative = Path(name)
    require(not relative.is_absolute() and bool(relative.parts)
            and ".." not in relative.parts and relative.as_posix() == name,
            "unsafe diagnostic input path")
    current = root
    require(not current.is_symlink(), "linked diagnostic root")
    for component in relative.parts:
        current /= component
        require(not current.is_symlink(), "linked diagnostic input")
    require(current.is_file(), "missing diagnostic input")
    return current


def source_compatibility(repo: Path, old: CaseData) -> CaseData:
    """Record changed source identities; never assert instrumentation is old bytes."""
    current = {p.relative_to(repo).as_posix(): file_sha256(p)
               for p in sorted((repo / "src/space_nav").rglob("*.py"))}
    require(set(old) <= set(current), "historical source removed")
    require(all(p in old or p.startswith("src/space_nav/research_native_epoch/")
                for p in current), "unrelated new source")
    changed = {name: {"old": pin, "new": current[name]}
               for name, pin in old.items() if current[name] != pin}
    require(set(changed) <= ALLOWED, "unrelated physical/source modification")
    return {"old_sources_sha256": digest(old), "new_sources_sha256": digest(current),
            "changed": changed, "new": {k: v for k, v in current.items() if k not in old},
            "review_required": True}


def admit(repo: Path) -> CaseData:
    """Authenticate fixed case39 and accepted references without native imports."""
    require(file_sha256(safe_file(repo, DESIGN)) == DESIGN_SHA, "E42 design changed")
    design = read(repo / DESIGN)
    require(design["base_revision"] == OLD_HEAD, "E42 base changed")
    retention_path = safe_file(repo, "docs/adr/experiments/0445/retention.json")
    require(file_sha256(retention_path) == design["retention_sha256"], "E41 retention changed")
    retention = read(retention_path)
    for name, pin in design["retained_inputs_sha256"].items():
        path = safe_file(repo, name)
        suffix = path.relative_to(retention_path.parent).as_posix()
        require(file_sha256(path) == pin == retention["digests"][suffix], "E42 retained input changed")
    for name, pin in design["source_sha256"].items():
        import hashlib

        raw = subprocess.check_output(["git", "-C", str(repo), "show", f"{OLD_HEAD}:{name}"])
        require(hashlib.sha256(raw).hexdigest() == pin, "historical source identity changed")
        if name not in ALLOWED:
            require(file_sha256(safe_file(repo, name)) == pin, "unrelated design source changed")
    installed = ("include/tudat/basics/timeType.h",
                 "lib/python3.12/site-packages/tudatpy/astro/time_representation/expose_time_representation.cpp")
    for name, pin in design["installed_source_sha256"].items():
        suffixes = [suffix for suffix in installed if name.endswith("/" + suffix)]
        require(len(suffixes) == 1, "unrecognized installed Time source")
        require(file_sha256(Path(sys.prefix) / suffixes[0]) == pin, "installed Time source changed")
    campaign = retention_path.parent / "campaign"
    base = read(campaign / "base.json")
    case = campaign / "observations/case-00000039"
    observation, trial = read(case / "observation.json"), read(case / "pair/trial.json")
    burn, coast = (compressed(case / f"pair/left/arc-{i}.json.gz") for i in (0, 1))
    require(read(case / "context.json") == base and observation["trial"] == trial
            and observation["status"] == "blocked" and observation["attempted_arcs"] == 2
            and observation["error"] == {"type": "ValueError", "stage": "day-coast",
                 "message": "actual native boundary differs from the scheduled constructor"},
            "E41 refusal identity differs")
    require(burn["complete"] is True and coast["complete"] is False
            and burn["end"] == coast["entry"] and burn["native_epochs"][1] == {
                "actual": trial["epochs"][1], "scheduled": trial["epochs"][1]},
            "E41 scientific burn prefix differs")
    result = read(campaign / "result.json")
    require(result["last_accepted"] == "case-00000030" and result["orbit_closure"] is False,
            "last accepted reference differs")
    return {"original_base": base, "trial": trial, "burn": burn,
            "source_receipts": design["retained_inputs_sha256"],
            "design_sha256": DESIGN_SHA, "last_accepted": result["last_accepted"],
            "compatibility": source_compatibility(repo, base["manifest"]["sources"]),
            "clock": dict(qualified_clock())}


TERMINAL_DESIGN = "docs/adr/experiments/0448-terminal-time-design.json"
TERMINAL_DESIGN_SHA = "ec68455a424f970768b2a9cc07c361f8b9490f59f0ae1a799b9e16d50726729a"
TERMINAL_PRIOR_CONTROL_INPUTS = "docs/adr/experiments/0448-native-control-inputs.json"
TERMINAL_PRIOR_CONTROL_INPUTS_SHA = "241559e98b85b10c1c558faa905586bc052399e9e943505d954b7b58a23cf3e7"
TERMINAL_CONTROL_INPUTS = "docs/adr/experiments/0448-native-control-inputs-v2.json"
TERMINAL_CONTROL_INPUTS_SHA = "561e9e151c1a1d49e5f56b6248545abc42f2ea1f1adc97b9eaf1cb11b85f792e"
TERMINAL_FIRST_FAILURE = "docs/adr/experiments/0448-qualification/controlled-first/retention.json"
TERMINAL_FIRST_FAILURE_SHA = "0912e123c65821585d969bd7e06b2624918f4bfb169def64b30a95add8d5c569"
TERMINAL_INSTALLED_EXTRA = {
    "lib/python3.12/site-packages/tudatpy/dynamics/propagation_setup/integrator/expose_integrator.cpp":
        "325bb3952d05c144fe88277b61efe3d93a04e8f123eead99d98c630c44d7dcf6",
}
TERMINAL_OLD_HEAD = "19e3b38064edebe98212d762228ae1949981de66"
TERMINAL_ALLOWED = frozenset({
    "src/space_nav/research_propagation.py",
    "src/space_nav/research_e37/flight.py",
    "src/space_nav/research_native_epoch/inputs.py",
    "src/space_nav/research_native_epoch/workflow.py",
    "src/space_nav/research_native_epoch/__main__.py",
    "src/space_nav/research_native_epoch/__init__.py",
    "src/space_nav/research_native_epoch/capture.py",
})


def admit_terminal(repo: Path) -> CaseData:
    """Authenticate E43's immutable E42 witness without loading native science."""
    import hashlib

    require(file_sha256(safe_file(repo, TERMINAL_DESIGN)) == TERMINAL_DESIGN_SHA,
            "E43 design changed")
    require(file_sha256(safe_file(repo, TERMINAL_PRIOR_CONTROL_INPUTS)) == TERMINAL_PRIOR_CONTROL_INPUTS_SHA,
            "E43 original frozen control inputs changed")
    require(file_sha256(safe_file(repo, TERMINAL_CONTROL_INPUTS)) == TERMINAL_CONTROL_INPUTS_SHA,
            "E43 refined frozen control inputs changed")
    prior_inputs = read(repo / TERMINAL_PRIOR_CONTROL_INPUTS)
    control_inputs = read(repo / TERMINAL_CONTROL_INPUTS)
    require(control_inputs["schema"] == "ariadna-e43-frozen-native-control-inputs-v2"
            and encode(control_inputs["prior_manifest"]) == encode({
                "path": TERMINAL_PRIOR_CONTROL_INPUTS, "sha256": TERMINAL_PRIOR_CONTROL_INPUTS_SHA})
            and encode(control_inputs["failed_qualification"]) == encode({
                "path": TERMINAL_FIRST_FAILURE, "sha256": TERMINAL_FIRST_FAILURE_SHA}),
            "E43 refined control lineage differs")
    require(all(encode(control_inputs[key]) == encode(prior_inputs[key]) for key in (
        "controls", "constant_state_hex", "coefficient_set", "minor_step_termination")),
        "E43 refinement changed frozen scientific control words")
    control_receipts = {TERMINAL_PRIOR_CONTROL_INPUTS: TERMINAL_PRIOR_CONTROL_INPUTS_SHA,
                        TERMINAL_CONTROL_INPUTS: TERMINAL_CONTROL_INPUTS_SHA,
                        TERMINAL_FIRST_FAILURE: TERMINAL_FIRST_FAILURE_SHA}
    require(file_sha256(safe_file(repo, TERMINAL_FIRST_FAILURE)) == TERMINAL_FIRST_FAILURE_SHA,
            "E43 first qualification failure changed")
    first_failure = read(repo / TERMINAL_FIRST_FAILURE)
    require(first_failure["qualified"] is False and first_failure["full_suites_started"] is False
            and first_failure["retained_mission_dispatch"] is False
            and first_failure["outcome"] == "custom-state-feasibility-refused-before-integration",
            "E43 original failed qualification disposition differs")
    failed_root = (repo / TERMINAL_FIRST_FAILURE).parent
    failed_files = set(first_failure["files"]) | {"retention.json"}
    require({p.relative_to(failed_root).as_posix() for p in failed_root.rglob("*") if p.is_file()} == failed_files,
            "E43 first qualification artifact inventory differs")
    failed_dirs = {p.as_posix() for name in failed_files for p in Path(name).parents
                   if p.as_posix() != "."}
    require({p.relative_to(failed_root).as_posix() for p in failed_root.rglob("*") if p.is_dir()} == failed_dirs,
            "E43 first qualification directories differ")
    for name, pin in first_failure["files"].items():
        path = safe_file(failed_root, name)
        require(file_sha256(path) == pin["sha256"] and path.stat().st_size == pin["bytes"],
                "E43 first qualification evidence changed")
    for name, pin in control_inputs["source_reviews_sha256"].items():
        require(file_sha256(safe_file(repo, name)) == pin, "E43 backend source review changed")
        control_receipts[name] = pin
    design = read(repo / TERMINAL_DESIGN)
    require(design["schema"] == "ariadna-e43-terminal-time-design-v1"
            and design["prior_e41_e42_consumed"] is True
            and design["automatic_retry"] is False, "E43 design identity differs")
    for name, pin in design["retained_inputs_sha256"].items():
        require(file_sha256(safe_file(repo, name)) == pin, "E43 retained input changed")
    retained = repo / "docs/adr/experiments/0447"
    retention = read(retained / "retention.json")
    require(retention["measured_revision"] == TERMINAL_OLD_HEAD
            and retention["qualification_sha256"] == design["retained_inputs_sha256"][
                "docs/adr/experiments/0446-native-epoch-qualification.json"]
            and retention["retained_run_dispatches"] == retention["cold_audit_dispatches"] == 1,
            "E42 retained authority differs")
    expected = set(retention["files"]) | {"retention.json"}
    require({p.relative_to(retained).as_posix() for p in retained.rglob("*") if p.is_file()} == expected,
            "E42 retained artifact inventory differs")
    expected_dirs = {p.as_posix() for name in expected for p in Path(name).parents
                     if p.as_posix() != "."}
    require({p.relative_to(retained).as_posix() for p in retained.rglob("*") if p.is_dir()} == expected_dirs,
            "E42 retained directories differ")
    for name, pin in retention["files"].items():
        path = safe_file(retained, name)
        require(file_sha256(path) == pin["sha256"] and path.stat().st_size == pin["bytes"],
                "E42 retained bytes changed")
    for name, pin in design["source_sha256"].items():
        raw = subprocess.check_output(["git", "-C", str(repo), "show", f"{TERMINAL_OLD_HEAD}:{name}"])
        require(hashlib.sha256(raw).hexdigest() == pin, "E43 historical source changed")
        if name not in TERMINAL_ALLOWED:
            require(file_sha256(safe_file(repo, name)) == pin, "unrelated E43 source changed")
    installed = design["installed_source_binary_sha256"] | TERMINAL_INSTALLED_EXTRA
    backend_pins = control_inputs["qualification_backend"]["source_sha256"]
    require(all(name not in installed or installed[name] == pin for name, pin in backend_pins.items()),
            "E43 backend source conflicts with the original installed lineage")
    installed |= backend_pins
    for name, pin in installed.items():
        require(file_sha256(safe_file(Path(sys.prefix), name)) == pin,
                "E43 installed source or binary changed")
    for name, pin in design["source_review_sha256"].items():
        require(file_sha256(safe_file(repo / "docs/adr/experiments/0448-source", name)) == pin,
                "E43 source review changed")
    qualified = read(repo / "docs/adr/experiments/0446-native-epoch-qualification.json")
    old_sources = qualified["inputs"]["sources"]
    current_sources = {p.relative_to(repo).as_posix(): file_sha256(p)
                       for p in sorted((repo / "src/space_nav").rglob("*.py"))}
    new_modules = {"src/space_nav/research_native_epoch/terminal.py",
                   "src/space_nav/research_native_epoch/terminal_audit.py"}
    require(set(old_sources) <= set(current_sources)
            and set(current_sources) - set(old_sources) <= new_modules,
            "unrelated E43 source addition or removal")
    changed = {name: {"old": pin, "new": current_sources[name]}
               for name, pin in old_sources.items() if current_sources[name] != pin}
    require(set(changed) <= TERMINAL_ALLOWED, "unrelated E43 source modification")
    terminal_compatibility = {
        "old_sources_sha256": digest(old_sources), "new_sources_sha256": digest(current_sources),
        "changed": changed,
        "new": {name: current_sources[name] for name in current_sources.keys() - old_sources.keys()},
        "review_required": True}
    bundle = admit(repo)
    audit = read(retained / "run/audit.json")
    capture = read(retained / "run/capture.json")
    failure = read(retained / "run/epoch-capture/epoch-check-00000005.json")
    require(audit["artifact_valid"] is True and audit["capture_complete"] is True
            and audit["outcome"] == "epoch-refusal-captured" and audit["attempted_arcs"] == 2
            and audit["prefix_match"] is True and len(audit["checks"]) == 6
            and audit["target_closure"] is False and audit["physical_validation"] is False
            and capture["checks"][-1]["ordinal"] == failure["ordinal"] == 5
            and failure["verdict"] == "refused", "E42 saved witness disposition differs")
    burn, coast = (compressed(retained / f"run/flight/arc-{i}.json.gz") for i in (0, 1))
    require(burn == bundle["burn"] and coast["entry"] == burn["end"]
            and coast["complete"] is False, "E42 fresh scientific prefix differs")
    return bundle | {"terminal_design_sha256": TERMINAL_DESIGN_SHA,
                     "terminal_control_inputs_sha256": TERMINAL_CONTROL_INPUTS_SHA,
                     "terminal_control_inputs": control_inputs,
                     "terminal_source_sha256": design["source_sha256"],
                     "terminal_installed_sha256": installed,
                     "compatibility": {"E41": bundle["compatibility"], "E42": terminal_compatibility},
                     "source_receipts": bundle["source_receipts"] | design["retained_inputs_sha256"] | control_receipts}
