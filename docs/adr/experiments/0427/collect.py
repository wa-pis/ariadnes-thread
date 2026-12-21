"""Collect exactly one frozen ADR0119 M2 grid, with an exclusive receipt."""

from __future__ import annotations

from argparse import ArgumentParser
from collections.abc import Callable
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
from time import monotonic
from typing import Any, ParamSpec
from unittest.mock import patch

from space_nav import transfer
from space_nav.cli import _manifest
from space_nav.errors import EphemerisError, TransferSearchError
from space_nav.models import ImpulsiveTransferCandidate
from space_nav.scenario import load_scenario

ROOT = Path(__file__).resolve().parents[4]
SCENARIO = ROOT / "examples/r1_m2_reserve_reference.toml"
ARCHIVE = ROOT / "docs/adr/experiments/0119-m2-reference.json"
ARCHIVE_SHA256 = "3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0"
_Args = ParamSpec("_Args")


def canonical(value: Any) -> str:
    """Use round-tripping binary64 JSON spelling, including signed zero."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def require_same(observed: Any, expected: Any, label: str) -> None:
    """Point to the first changed field while preserving exact float words."""
    def compare(left: Any, right: Any, path: str) -> None:
        if isinstance(left, dict) and isinstance(right, dict) and left.keys() == right.keys():
            for key in right:
                compare(left[key], right[key], f"{path}.{key}")
        elif isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
            for index, (value, wanted) in enumerate(zip(left, right, strict=True)):
                compare(value, wanted, f"{path}[{index}]")
        elif canonical(left) != canonical(right):
            raise ValueError(f"{path} differs from the frozen reference")

    compare(json.loads(canonical(observed)), json.loads(canonical(expected)), label)


def _git(*args: str) -> str:
    return subprocess.check_output(("git", *args), cwd=ROOT, text=True).strip()


def _identity() -> dict[str, Any]:
    paths = [*sorted((ROOT / "src/space_nav").rglob("*.py")), Path(__file__).resolve(),
             SCENARIO, ROOT / "environment.yml", ROOT / "tests/data/reference_kernel_baseline.json"]
    return {
        "base_revision": _git("rev-parse", "HEAD"),
        "dirty_status": _git("status", "--short").splitlines(),
        "file_sha256": {str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest()
                        for path in paths},
    }


def _observe_solved(
    evaluate: Callable[_Args, ImpulsiveTransferCandidate],
    append: Callable[[ImpulsiveTransferCandidate], None],
) -> Callable[_Args, ImpulsiveTransferCandidate]:
    def evaluate_and_retain(
        *args: _Args.args, **kwargs: _Args.kwargs,
    ) -> ImpulsiveTransferCandidate:
        candidate = evaluate(*args, **kwargs)
        append(candidate)
        return candidate

    return evaluate_and_retain


def collect(record: dict[str, Any]) -> None:
    """Fail closed before analysis; keep the returned search even on parity failure."""
    require(Path(transfer.__file__).resolve() == ROOT / "src/space_nav/transfer.py",
            "M2 import is outside the measured checkout")
    archive_bytes = ARCHIVE.read_bytes()
    require(sha256(archive_bytes).hexdigest() == ARCHIVE_SHA256, "ADR0119 hash mismatch")
    archive = json.loads(archive_bytes)
    historical = archive["provenance"]
    original_search = archive["runs"][0]["search"]
    require_same(original_search, archive["runs"][1]["search"], "ADR0119 search copies")
    require(sha256(SCENARIO.read_bytes()).hexdigest() == historical["manifest"]["scenario_sha256"],
            "ADR0119 scenario bytes changed")
    scenario = load_scenario(SCENARIO)
    normalized = scenario.to_dict()
    require_same(normalized, historical["normalized_scenario"], "ADR0119 scenario")
    identity = _identity()

    def provenance() -> dict[str, Any]:
        return {
            "normalized_scenario": normalized,
            "versions": {name: version(name) for name in ("numpy", "scipy", "spiceypy")},
            "manifest": _manifest(SCENARIO, scenario.limits.random_seed),
            "transfer_model": transfer._transfer_model_manifest(scenario),
        }

    observed = provenance()
    record["provenance"] = observed | {"identity": identity}
    for key in ("manifest", "transfer_model", "versions"):
        require_same(observed[key], historical[key], f"ADR0119 {key}")
    baseline = json.loads((ROOT / "tests/data/reference_kernel_baseline.json").read_bytes())
    kernels = observed["manifest"]["spice"]
    require(kernels["kernel_list_status"] == "complete" and
            kernels["loaded_kernel_count"] == baseline["loaded_kernel_count"] and
            [{key: item[key] for key in ("name", "sha256")} for item in kernels["kernels"]]
            == baseline["kernels"], "ordered kernel baseline differs")

    solved: list[ImpulsiveTransferCandidate] = []
    observe = _observe_solved(transfer._evaluate_candidate, solved.append)
    started = monotonic()
    record["search_attempts"] = 1
    # This cold process only observes the existing evaluator's returned objects.
    # Changing its production source would invalidate historical M3 source pins.
    try:
        with patch.object(transfer, "_evaluate_candidate", observe):
            result = transfer._search_impulsive_transfers(scenario)
    finally:
        record["search_elapsed_seconds"] = monotonic() - started
        record["rows"] = [asdict(candidate) for candidate in solved]
    record["search"] = asdict(result)
    require(len(record["rows"]) == result.solved_candidates == result.evaluated_candidates == 1980,
            "full 44 × 45 grid was not returned")
    require(result.failed_candidates == 0 and result.mass_feasible_candidates == 256 and
            len(result.pareto_front) == 16, "historical counts changed")
    require_same(record["search"], original_search, "ADR0119 historical search")
    require_same(provenance(), observed, "post-search provenance")
    require_same(_identity(), identity, "post-search checkout")
    record["status"] = "passed"


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new JSON receipt outside the checkout")
    output = parser.parse_args().output.resolve()
    if output.is_relative_to(ROOT):
        parser.error("collect outside the measured checkout; archive after audit")
    record: dict[str, Any] = {
        "schema": "ariadna-e33-full-grid-v1", "archive_sha256": ARCHIVE_SHA256,
        "status": "failed", "search_attempts": 0,
    }
    started = monotonic()
    with output.open("x", encoding="utf-8") as receipt:
        try:
            collect(record)
        except (ValueError, KeyError, TypeError, RuntimeError, OSError, ImportError,
                EphemerisError, TransferSearchError, subprocess.SubprocessError) as exc:
            record["error"] = {"type": type(exc).__name__, "message": str(exc)}
        finally:
            record["elapsed_seconds"] = monotonic() - started
            receipt.write(canonical(record) + "\n")
    print(canonical({key: record[key] for key in (
        "status", "search_attempts", "elapsed_seconds",
    )} | {"error": record.get("error"), "receipt": str(output)}))
    return int(record["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())
