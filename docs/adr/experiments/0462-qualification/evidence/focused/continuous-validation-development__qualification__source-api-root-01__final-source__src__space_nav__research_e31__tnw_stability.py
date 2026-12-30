"""Compare the fixed ADR0424 artificial TNW cases or independently audit a report."""

from __future__ import annotations

import argparse
from collections.abc import Callable
import hashlib
from pathlib import Path
import sys
from typing import Any

from .tnw_stability_cases import CASES, DESIGN_REVISION, Case, encode, manifest

_REPORT = "ariadna-tnw-stability-v1"
_PINNED_MANIFEST_SHA256 = (
    "997bbd88f5ecfa5c97a87a85c30d5528a684e52a35bf787e7ad76af1db06fd36"
)
_EXPECTED_TIES = {
    "exact_separation_verdict": "at-or-below",
    "positive_dot_rejects": False,
    "negative_dot_rejects": False,
}


def _evaluate_all(
    evaluate: Callable[[Case], dict[str, Any]],
    ties: Callable[[], dict[str, str | bool]],
) -> dict[str, Any]:
    fixed = manifest()
    manifest_sha256 = hashlib.sha256(encode(fixed)).hexdigest()
    if manifest_sha256 != _PINNED_MANIFEST_SHA256:
        raise ValueError("the preregistered fixture manifest changed")
    rows = [evaluate(case) for case in CASES]
    predicates = ties()
    if predicates != _EXPECTED_TIES or not all(row["baseline_matches"] for row in rows):
        outcome = "invalid-baseline"
    elif all(row["passed"] for row in rows):
        outcome = "supported"
    else:
        outcome = "negative"
    return {
        "schema": _REPORT,
        "design_revision": DESIGN_REVISION,
        "manifest_sha256": manifest_sha256,
        "manifest": fixed,
        "rows": rows,
        "ties": predicates,
        "outcome": outcome,
    }


def _write(path: Path, raw: bytes) -> None:
    with path.open("xb") as file:
        file.write(raw)


def main(argv: list[str] | None = None) -> int:
    """Create exclusive evidence files; a verified negative is a valid result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compare", "audit"))
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args(argv)
    if (args.action == "audit") != (args.receipt is not None):
        parser.error("--receipt is required only for audit")
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 14):
        parser.error(
            "use the pinned CPython 3.12.14 environment for the binary64 replay"
        )

    if args.action == "compare":
        from .tnw_stability_compare import evaluate, ties
    else:
        from .tnw_stability_audit import evaluate, ties

    try:
        result = _evaluate_all(evaluate, ties)
        expected = encode(result)
        if args.action == "compare":
            _write(args.report, expected)
        else:
            report = args.report.read_bytes()
            if report != expected:
                raise ValueError("report differs from independent recomputation")
            _write(
                args.receipt,
                encode(
                    {
                        "schema": "ariadna-tnw-stability-audit-v1",
                        "status": "verified",
                        "manifest_sha256": result["manifest_sha256"],
                        "report_sha256": hashlib.sha256(report).hexdigest(),
                        "outcome": result["outcome"],
                    }
                ),
            )
    except (OSError, ValueError, ArithmeticError) as error:
        print(f"TNW stability evidence refused: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
