"""Check, describe or independently audit the saved-only ADR0420 diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any
from zipfile import BadZipFile

from ..research_departure_refinement.evidence import digest, equal, read, regular, require
from .evidence import RETAINED_PINS, admit

SCHEMA = "ariadna-powered-departure-allowance-"


def runtime_sha256() -> dict[str, str]:
    """Bind the cold entry, its math and the reused evidence primitives."""
    root = Path(__file__).parent.parent
    paths = [root / "research_departure_allowance" / name
             for name in ("__init__.py", "__main__.py", "evidence.py", "producer.py", "auditor.py")]
    paths.append(root / "research_departure_refinement" / "evidence.py")
    return {path.relative_to(root).as_posix(): digest(path.read_bytes()) for path in paths}


def qualify(path: Path, pin: str) -> None:
    """Require full E29.55 qualification bound to these exact sources and retained inputs."""
    raw = regular(path)
    require(digest(raw) == pin, "immutable E29.55 qualification pin")
    q = read(raw)
    require(q["schema"] == SCHEMA + "qualification-v1"
            and q["experiment"] == "E29.55"
            and q["retained_ready"] is q["portable_passed"] is q["required_live_passed"] is q["artificial_only"] is True
            and q["retained_executed"] is q["e29_56_authorized"] is False
            and q["runtime_sha256"] == runtime_sha256()
            and q["retained_input_pins"] == list(RETAINED_PINS),
            "E29.56 requires complete source-bound E29.55 qualification")


def _write(path: Path, receipt: dict[str, Any]) -> None:
    with path.open("x") as out:
        json.dump(receipt, out, sort_keys=True, allow_nan=False)
        out.write("\n")


def main(argv: list[str] | None = None) -> int:
    """Run one selected stage, without importing either evaluator for static admission."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "report", "audit"))
    for name in ("grid-outcome", "grid-capsule", "directional-outcome", "directional-capsule", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--artificial-pins", nargs=4, metavar="SHA256")
    parser.add_argument("--witness", type=Path)
    parser.add_argument("--authorize-retained", action="store_true")
    parser.add_argument("--qualification", type=Path)
    parser.add_argument("--qualification-sha256")
    args = parser.parse_args(argv)
    retained = args.artificial_pins is None
    pins = RETAINED_PINS if retained else (
        args.artificial_pins[0], args.artificial_pins[1], args.artificial_pins[2], args.artificial_pins[3]
    )
    paths = (args.grid_outcome, args.grid_capsule, args.directional_outcome, args.directional_capsule)
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "fresh output required")
        require((args.witness is not None) == (args.command == "audit"), "audit requires exactly one witness")
        if retained and args.command != "check":
            require(args.authorize_retained and args.qualification is not None and args.qualification_sha256 is not None,
                    "retained attribution requires separate E29.56 authorization and full qualification")
            qualify(args.qualification, args.qualification_sha256)
        else:
            require(not args.authorize_retained and args.qualification is None and args.qualification_sha256 is None,
                    "retained authorization options apply only to retained report or audit")
        source, admission = admit(paths, pins, retained=retained)
        if args.command == "check":
            receipt = {"schema": SCHEMA + "admission-v1", "admission": admission, "reported": False}
        elif args.command == "report":
            from .producer import report

            receipt = {"schema": SCHEMA + "report-v1", "admission": admission, "report": report(source)}
        else:
            from .auditor import audit

            raw = regular(args.witness)
            witness = read(raw)
            require(set(witness) == {"schema", "admission", "report"} and witness["schema"] == SCHEMA + "report-v1"
                    and equal(witness["admission"], admission), "report admission differs from pinned evidence")
            receipt = {"schema": SCHEMA + "audit-v1", "admission": admission, "witness_sha256": digest(raw),
                       "audit": audit(source, witness["report"])}
        _write(args.output, receipt)
    except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError, BadZipFile) as exc:
        print(f"departure-allowance: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
