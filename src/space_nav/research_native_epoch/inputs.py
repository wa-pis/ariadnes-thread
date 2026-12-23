"""Saved-only E42 input custody and explicit old/new source identities."""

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
