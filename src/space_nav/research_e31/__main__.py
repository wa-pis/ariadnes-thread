"""Cold static admission, artificial qualification, retained entry and offline audit."""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import traceback
from typing import Any

from . import evidence

_SOURCE = "src/space_nav"
_QUALIFICATION = "ariadna-e31-qualification-v1"


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(value: Any) -> bytes:
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def _write(path: Path, value: Any) -> None:
    with path.open("xb") as stream:
        stream.write(_json(value))
        stream.flush()
        os.fsync(stream.fileno())


def _git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def _runtime() -> dict[str, Any]:
    prefix = Path(sys.prefix).resolve()
    builds = {}
    for package in ("tudatpy", "tudat-resources", "scipy", "numpy"):
        candidates = sorted((prefix / "conda-meta").glob(f"{package}-[0-9]*.json"))
        if len(candidates) != 1:
            raise ValueError(f"unique pinned Conda package required: {package}")
        builds[package] = {"build": candidates[0].stem, "sha256": _digest(candidates[0].read_bytes())}
    return {
        "python": list(sys.version_info[:3]), "platform": platform.platform(),
        "prefix": str(prefix), "packages": builds,
    }


def _runtime_sources(repo: Path) -> dict[str, str]:
    from . import campaign  # noqa: PLC0415

    here = Path(__file__).resolve().parent
    if here != repo / _SOURCE / "research_e31":
        raise ValueError("cold entry must use source from the requested checkout")
    if not Path(campaign.__file__).resolve().is_relative_to(here):
        raise ValueError("campaign loaded from a different checkout")
    return {
        str(path.relative_to(repo)): _digest(path.read_bytes())
        for path in sorted((repo / _SOURCE).rglob("*.py"))
    }


def _static(repo: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    from .campaign import _geometry  # noqa: PLC0415

    plan = evidence.admit(repo)
    _, geometry = _geometry(plan)
    return plan, {
        "schema": "ariadna-e31-static-v1",
        "name": evidence.VARIANT,
        "input_sha256": _digest(_json(plan)),
        "geometry_sha256": _digest(_json(geometry)),
        "phase_hex": plan["phase_hex"],
        "seed_q_hex": plan["seed_q_hex"],
        "probe_q_hex": plan["probe_q_hex"],
        "seed_controls_hex": plan["seed_controls_hex"],
        "probe_controls_hex": plan["probe_controls_hex"],
    }


def _qualify(repo: Path, path: Path, pin: str, static: dict[str, Any]) -> dict[str, Any]:
    if _git(repo, "rev-parse", "--show-toplevel") != str(repo) or _git(repo, "branch", "--show-current") != "dev":
        raise ValueError("retained E31 requires canonical project dev checkout")
    if _git(repo, "status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("retained E31 requires a clean frozen checkout")
    head = _git(repo, "rev-parse", "HEAD")
    rel = str(path.resolve(strict=True).relative_to(repo))
    data = path.read_bytes()
    if _digest(data) != pin or subprocess.check_output(["git", "-C", str(repo), "show", f"{head}:{rel}"]) != data:
        raise ValueError("qualification receipt SHA or committed identity mismatch")
    receipt = json.loads(data)
    if (receipt["schema"] != _QUALIFICATION or receipt["retained_executed"] is not False
            or any(receipt[key] is not True for key in ("portable_passed", "required_live_passed", "retained_ready"))
            or receipt["static"] != static or receipt["runtime"] != _runtime()
            or receipt["sources_sha256"] != _runtime_sources(repo)):
        raise ValueError("qualification, installed runtime or source inventory mismatch")
    if _git(repo, "rev-parse", "origin/dev") != head:
        raise ValueError("qualification must be pushed to origin/dev")
    return {"head": head, "qualification_sha256": pin, "runtime": receipt["runtime"]}


def _exercise(args: argparse.Namespace, plan: dict[str, Any]) -> dict[str, Any]:
    from .campaign import execute  # noqa: PLC0415

    fixture = args.fixture.expanduser().resolve(strict=True)
    spec = spec_from_file_location("_ariadna_e31_qualification_fixture", fixture)
    if spec is None or spec.loader is None:
        raise ValueError("qualification fixture must be a Python file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    if getattr(module, "qualification_only", None) is not True:
        raise ValueError("fixture must explicitly declare artificial qualification")
    plan = deepcopy(plan)
    plan["bundle"]["provenance"]["data_profile"] = "synthetic-qualification"
    return execute(plan, args.output, prepare=module.prepare, solver=getattr(module, "solver", None))


def _run(args: argparse.Namespace, repo: Path, plan: dict[str, Any], static: dict[str, Any]) -> dict[str, Any]:
    if not args.authorize_retained:
        raise ValueError("retained E31 requires separate explicit execution authority")
    output = args.output.resolve()
    if output.is_relative_to(repo) or output.exists() or not output.parent.is_dir():
        raise ValueError("retained output must be new and outside the checkout")
    try:
        # The existing research storage preflight is a readiness check, not a run quota.
        free_space = shutil.disk_usage(output.parent).free
        if free_space <= 1024**3:
            raise ValueError("retained E31 needs one GiB free before evaluation")
        seal = _qualify(repo, args.qualification, args.qualification_sha256, static)
        seal["output_initial_free_bytes"] = free_space
        sources = _runtime_sources(repo)
    except Exception as exc:
        output.mkdir()
        _write(output / "preflight-refusal.json", {
            "schema": "ariadna-e31-preflight-refusal-v1",
            "first_error": f"{type(exc).__name__}: {exc}", "native_evaluations": 0,
        })
        raise

    from .campaign import execute  # noqa: PLC0415

    def prepare(current: dict[str, Any]) -> tuple[Any, Any]:
        def frozen() -> None:
            if (_git(repo, "rev-parse", "HEAD") != seal["head"]
                    or _git(repo, "status", "--porcelain=v1", "--untracked-files=all")
                    or _runtime_sources(repo) != sources or evidence.admit(repo) != plan):
                raise ValueError("frozen E31 sources, input or checkout changed")

        frozen()
        from .native import prepare as prepare_native  # noqa: PLC0415

        evaluate, verify = prepare_native(current)

        def finish(deadline: float) -> None:
            verify(deadline)
            frozen()

        return evaluate, finish

    return execute({**plan, "qualification": seal}, output, prepare=prepare)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "exercise", "run"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--repository", type=Path, required=True)
        cmd.add_argument("--output", type=Path, required=True)
        if name == "exercise":
            cmd.add_argument("--fixture", type=Path, required=True)
        if name == "run":
            cmd.add_argument("--qualification", type=Path, required=True)
            cmd.add_argument("--qualification-sha256", required=True)
            cmd.add_argument("--authorize-retained", action="store_true")
    audit = sub.add_parser("audit")
    audit.add_argument("directory", type=Path)
    audit.add_argument("--output", type=Path, required=True)
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        if args.command == "audit":
            from .ledger_checker import verify  # noqa: PLC0415

            _write(args.output, verify(args.directory))
            return 0
        repo = args.repository.resolve(strict=True)
        if args.command == "run" and not args.authorize_retained:
            raise ValueError("retained E31 requires separate explicit execution authority")
        plan, static = _static(repo)
        if args.command == "check":
            _write(args.output, static)
            return 0
        result = _exercise(args, plan) if args.command == "exercise" else _run(args, repo, plan, static)
        if result["status"] != "completed":
            print(result["first_error"], file=sys.stderr)
            return 2
        return 0
    except Exception:
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
