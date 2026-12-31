"""Cold E47 saved-input proposal and independent check; no retained dispatch."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
from typing import Any, Protocol

from . import model, optimization
from ..research_e31.tnw_refusal_contract import encode
from ..research_e37.inputs import read
from ..research_e41 import continuation_recovery as recovery, numerics as n

Record = dict[str, Any]
SCHEMA = "ariadna-e47-saved-proposal-v1"


class Boundary(Protocol):
    """Inject only authenticated saved data, retaining the actual cold entry."""

    def load(self, path: Path, pin: str) -> Record: ...


class SavedBoundary:
    """Read immutable JSON only; no ephemeris, optimizer or native side effect."""

    @staticmethod
    def load(path: Path, pin: str) -> Record:
        n.need(path.is_file() and not path.is_symlink(), "E47 unsafe input")
        raw = path.read_bytes()
        n.need(hashlib.sha256(raw).hexdigest() == pin, "E47 saved input digest differs")
        return read(path)


def sources(repo: Path) -> Record:
    """Bind every executable source byte, without loading scientific packages."""
    n.need(Path(__file__).resolve().parents[1] == repo / "src/space_nav",
           "E47 entry must execute the requested checkout")
    return {str(path.relative_to(repo)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((repo / "src/space_nav").rglob("*.py"))}



def runtime() -> Record:
    """Bind the Conda package records and interpreter without native imports."""
    metadata = Path(sys.prefix) / "conda-meta"
    packages = {}
    for prefix in ("python-3.12.14-", "numpy-1.26.4-", "scipy-1.17.1-", "tudatpy-1.0.0-",
                   "tudat-resources-2.4-", "spiceypy-8.2.0-"):
        matches = sorted(metadata.glob(prefix + "*.json"))
        n.need(len(matches) == 1, "E47 pinned Conda package differs: " + prefix)
        packages[matches[0].name] = hashlib.sha256(matches[0].read_bytes()).hexdigest()
    return {"python_sha256": hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
            "packages": packages}


def head(repo: Path) -> str:
    """Read the actual checkout revision without changing Git state."""
    return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"]).decode().strip()


def measured_revision(repo: Path, recorded: object) -> None:
    """Retain historical HEAD provenance while exact working-source pins govern.

    Publishing qualification/docs advances HEAD without changing the measured
    executable tree. Require that base commit to remain in the current history;
    the complete source/runtime identity is checked separately and stays exact.
    """
    n.need(type(recorded) is str and len(recorded) == 40
           and all(value in "0123456789abcdef" for value in recorded),
           "E47 proposal measured revision is invalid")
    result = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", recorded, "HEAD"],
                            capture_output=True, check=False)
    n.need(result.returncode == 0, "E47 proposal measured revision is not an ancestor")


def inputs(value: Record) -> tuple[Record, Record, n.Domain]:
    """Admit observed endpoint custody and exact SI control-domain operands."""
    observed = value["model"]
    current = model.from_legacy(observed) if observed["schema"] != model.SCHEMA else model.audit(observed)
    baseline = value["baseline"]
    n.need(current["baseline_scaled"] == list(n.scaled(baseline)), "E47 baseline differs")
    raw = value["domain"]
    dom = n.Domain(n.decode(raw["center_hex"], 7), n.decode(raw["epochs_tdb_s_hex"], 5),
                   n._number(raw["initial_mass_kg"], "initial mass"),
                   n._number(raw["dry_mass_kg"], "dry mass"),
                   n._number(raw["mass_rate_kg_s"], "mass rate"))
    n.need(dom.initial_mass_kg == 2000.0 and dom.dry_mass_kg == 500.0,
           "E47 fixed vehicle differs")
    return current, baseline, dom


def main(argv: list[str] | None = None, *, boundary: Boundary | None = None) -> None:
    """Prepare/check one atomic saved proposal; first physical work stays reserved."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("propose", "check", "static"))
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("input", type=Path)
    parser.add_argument("pin")
    parser.add_argument("--radius", type=float, default=2.0)
    args = parser.parse_args(argv)
    repo, output = args.repo.resolve(strict=True), args.output.absolute()
    if not sys.flags.isolated or output.is_relative_to(repo) or output.is_symlink():
        parser.error("requires isolated Python and output outside the checkout")
    adapter = SavedBoundary() if boundary is None else boundary
    value = adapter.load(args.input, args.pin)
    current, baseline, domain = inputs(value)
    identity = {"schema": SCHEMA, "input_sha256": args.pin, "sources": sources(repo), "runtime": runtime(),
                "retained_execution_authorized": False, "physical_validation": False}
    if args.mode == "static":
        recovery.durable_write(output, identity | {"static_admitted": current["admitted"],
            "domain_margins": domain.margins((0.0,) * 7)})
    elif args.mode == "propose":
        output.mkdir()
        recovery.sync_ancestors(output)
        ledger: list[Record] = []

        def returned(row: Record) -> None:
            recovery.durable_write(output / f"return-{len(ledger):08d}.json", row)
            ledger.append(row)

        proposed = optimization.solve(current, baseline, domain, args.radius, record_return=returned)
        n.need(proposed["solver_returns"] == ledger, "E47 solver ledger differs")
        recovery.durable_write(output / "proposal.json", identity | {"head": head(repo), "proposal": proposed})
    else:
        record = read(output / "proposal.json")
        n.need(all(record.get(k) == v for k, v in identity.items()), "E47 proposal identity differs")
        measured_revision(repo, record["head"])
        proposed = optimization.audit_prediction(current, baseline, record["proposal"], domain)
        n.need(encode(proposed) == encode(record["proposal"]), "E47 proposal replay differs")
        expected = {"proposal.json"} | {f"return-{i:08d}.json" for i in range(len(proposed["solver_returns"]))}
        n.need({path.name for path in output.iterdir()} == expected, "E47 uncommitted solver evidence")
        for i, row in enumerate(proposed["solver_returns"]):
            n.need((output / f"return-{i:08d}.json").read_bytes() == encode(row), "E47 raw return differs")
        sys.stdout.buffer.write(encode({"artifact_valid": True, "admitted": proposed["admitted"],
            "physical_validation": False, "retained_execution_authorized": False}))


if __name__ == "__main__":
    main()
