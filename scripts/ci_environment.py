"""Stage and verify the recorded Linux Conda closure without solving it again."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any
from urllib.parse import urlsplit


LOCK_SHA256 = "dd5fa8f047192ee8dca8c8ed2c7cf12a5ec602d675a850eb1eb06fbd82ec2843"
SOURCE_SHA256 = "c2948772bfbe09677354f803d9ba79e4c78eb44c5916c98b8d58126832c0e4b7"
PACKAGE_COUNT = 389
DIRECT_PINS = {
    "python": "3.12.14", "tudatpy": "1.0.0", "tudat-resources": "2.4",
    "spiceypy": "8.2.0", "numpy": "1.26.4", "scipy": "1.17.1",
    "pytest": "8.4.2", "uv": "0.12.9", "setuptools": "83.0.0",
    "streamlit": "1.49.1", "plotly": "6.3.0", "ruff": "0.15.2",
}
DEFAULT_LOCK = Path(__file__).with_name("ci-linux-64.explicit")


def sha256(raw: bytes) -> str:
    """Return the digest of original bytes, without newline normalization."""
    return hashlib.sha256(raw).hexdigest()


def inspect_explicit(raw: bytes) -> dict[str, dict[str, str]]:
    """Reject ambiguous, foreign-platform or unapproved explicit records."""
    lines = raw.decode("utf-8").splitlines()
    if lines.count("# platform: linux-64") != 1 or lines.count("@EXPLICIT") != 1:
        raise ValueError("lock requires one linux-64 header and one @EXPLICIT marker")
    marker = lines.index("@EXPLICIT")
    if any(not line.startswith("#") for line in lines[:marker]):
        raise ValueError("lock contains data before its @EXPLICIT marker")
    records: dict[str, dict[str, str]] = {}
    urls: set[str] = set()
    for line in lines[marker + 1:]:
        url = urlsplit(line)
        parts = url.path.split("/")
        if (url.scheme != "https" or url.netloc != "conda.anaconda.org"
                or url.query or url.fragment or len(parts) != 4
                or parts[1] not in {"conda-forge", "tudat-team"}
                or parts[2] not in {"linux-64", "noarch"}):
            raise ValueError(f"unapproved explicit package URL: {line!r}")
        filename = parts[3]
        suffix = next((value for value in (".tar.bz2", ".conda")
                       if filename.endswith(value)), None)
        if suffix is None:
            raise ValueError(f"unsupported package archive: {filename!r}")
        fields = filename[:-len(suffix)].rsplit("-", 2)
        if (len(fields) != 3 or any(not re.fullmatch(r"[A-Za-z0-9_.+!-]+", value)
                                    for value in fields)):
            raise ValueError(f"invalid package filename: {filename!r}")
        name, version, build = fields
        if name in records or line in urls:
            raise ValueError(f"duplicate explicit package: {name}")
        urls.add(line)
        records[name] = {"version": version, "build": build, "url": line,
                         "channel": parts[1], "subdir": parts[2]}
    return records


def validate_reference(lock_file: Path, source_environments: list[Path]) -> tuple[dict[str, Any], bytes]:
    """Authenticate the measured closure and each unchanged source specification."""
    raw = lock_file.read_bytes()
    if sha256(raw) != LOCK_SHA256:
        raise ValueError("recorded explicit lock SHA256 differs from the measured reference")
    records = inspect_explicit(raw)
    if len(records) != PACKAGE_COUNT:
        raise ValueError(f"recorded environment requires exactly {PACKAGE_COUNT} packages")
    direct = {name: records.get(name, {}).get("version") for name in DIRECT_PINS}
    if direct != DIRECT_PINS:
        raise ValueError("explicit lock does not preserve all 12 direct version pins")
    sources = []
    for source in source_environments:
        source = source.resolve(strict=True)
        source_raw = source.read_bytes()
        if sha256(source_raw) != SOURCE_SHA256:
            raise ValueError(f"source environment.yml differs from the compared specification: {source}")
        dependencies = source_raw.decode("utf-8").partition("dependencies:\n")[2].splitlines()
        pins: dict[str, str] = {}
        for line in dependencies:
            match = re.fullmatch(r"  - ([a-z0-9_-]+)=([^\s=]+)", line)
            if match is None or match[1] in pins:
                raise ValueError(f"unsupported or duplicate source dependency: {line!r}")
            pins[match[1]] = match[2]
        if pins != DIRECT_PINS:
            raise ValueError(f"source specification does not contain exactly the 12 direct pins: {source}")
        sources.append({"path": str(source), "sha256": sha256(source_raw)})
    if not sources:
        raise ValueError("at least one source environment.yml must be authenticated")
    return ({"lock_file": str(lock_file.resolve()), "lock_sha256": sha256(raw),
             "lock_bytes": len(raw), "packages": len(records), "platform": "linux-64",
             "source_environments": sources,
             "direct_packages": {name: records[name] for name in DIRECT_PINS},
             "package_payload_hashes_recorded": False}, raw)


def outside_sources(path: Path, roots: list[Path], label: str) -> None:
    """Keep generated lock copies and receipts outside every source checkout."""
    if any(path.is_relative_to(root) for root in roots):
        raise ValueError(f"{label} must be outside the workspace and every source checkout")


def source_roots(source_environments: list[Path], workspace: Path | None) -> list[Path]:
    """Resolve forbidden generated-file roots without requiring source reads."""
    roots = [Path(__file__).resolve().parents[1],
             *(source.resolve().parent for source in source_environments)]
    if workspace is not None:
        roots.append(workspace.resolve())
    return roots


def stage(lock_file: Path, source_environments: list[Path], output: Path,
          workspace: Path, runner_temp: Path, report: Path) -> dict[str, Any]:
    """Stage identical bytes in runner storage and prove the action's relative path."""
    result, raw = validate_reference(lock_file, source_environments)
    workspace = workspace.resolve(strict=True)
    runner_temp = runner_temp.resolve(strict=True)
    output = output.resolve()
    roots = source_roots(source_environments, workspace)
    outside_sources(output, roots, "staged environment")
    outside_sources(report.resolve(), roots, "stage report")
    if not output.is_relative_to(runner_temp) or output.name != "environment.yml":
        raise ValueError("staged environment.yml must be below RUNNER_TEMP")
    relative = os.path.relpath(output, workspace)
    if (os.path.isabs(relative) or "\n" in relative or "\r" in relative
            or (workspace / relative).resolve() != output):
        raise ValueError("action environment-file does not recompose to the staged file")
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output.open("xb") as stream:
            stream.write(raw)
    except FileExistsError:
        if output.read_bytes() != raw:
            raise ValueError("refusing to overwrite a different staged environment") from None
    staged = output.read_bytes()
    if staged != raw:
        raise ValueError("staged environment differs from the authenticated lock bytes")
    return {**result, "output": str(output), "output_sha256": sha256(staged),
            "environment_file": relative, "workspace": str(workspace),
            "runner_temp": str(runner_temp), "relative_recomposition_matches": True}


def verify(lock_file: Path, source_environments: list[Path], actual_file: Path) -> dict[str, Any]:
    """Compare the complete raw installed inventory with the retained reference."""
    result, reference = validate_reference(lock_file, source_environments)
    actual = actual_file.read_bytes()
    result.update(actual_file=str(actual_file.resolve()), actual_sha256=sha256(actual),
                  actual_bytes=len(actual), raw_inventory_matches=actual == reference)
    return result


def write_report(path: Path, result: dict[str, Any]) -> None:
    """Keep each original success or failure receipt instead of replacing it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True) + "\n")


def main(argv: list[str] | None = None) -> int:
    """Expose standard-library-only staging before Conda and verification after it."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    for operation in ("stage", "verify"):
        command = commands.add_parser(operation)
        command.add_argument("--source-environment", type=Path, action="append", required=True)
        command.add_argument("--lock-file", type=Path, default=DEFAULT_LOCK)
        command.add_argument("--report", type=Path, required=True)
        command.add_argument("--workspace", type=Path, default=os.environ.get("GITHUB_WORKSPACE"))
        if operation == "stage":
            command.add_argument("--output", type=Path, required=True)
            command.add_argument("--runner-temp", type=Path, default=os.environ.get("RUNNER_TEMP"))
            command.add_argument("--github-output", type=Path, default=os.environ.get("GITHUB_OUTPUT"))
        else:
            command.add_argument("--actual", type=Path, required=True)
    args = parser.parse_args(argv)
    # An unsafe receipt destination must never receive even a failure report.
    # Check every writable transport before staging, including a symlink target.
    try:
        roots = source_roots(args.source_environment, args.workspace)
        outside_sources(args.report.resolve(), roots, "environment report")
        if args.operation == "stage" and args.github_output is not None:
            outside_sources(args.github_output.resolve(), roots, "GitHub output")
            if args.github_output.resolve() in {args.report.resolve(), args.output.resolve()}:
                raise ValueError("GitHub output, environment and report must be different files")
        if args.operation == "stage" and args.report.resolve() == args.output.resolve():
            raise ValueError("environment and report must be different files")
    except (OSError, ValueError) as error:
        print(f"unsafe environment destination: {error}", file=sys.stderr)
        return 1
    result: dict[str, Any] = {"schema_version": 1, "operation": args.operation, "success": False,
                              "expected_lock_sha256": LOCK_SHA256,
                              "expected_source_sha256": SOURCE_SHA256}
    try:
        if args.operation == "stage":
            if args.workspace is None or args.runner_temp is None or args.github_output is None:
                raise ValueError("stage requires GITHUB_WORKSPACE, RUNNER_TEMP and GITHUB_OUTPUT or their flags")
            result.update(stage(args.lock_file, args.source_environment, args.output,
                                args.workspace, args.runner_temp, args.report))
        else:
            result.update(verify(args.lock_file, args.source_environment, args.actual))
            if not result["raw_inventory_matches"]:
                raise ValueError("installed conda list --explicit differs from the complete recorded environment")
        result["success"] = True
    except (OSError, ValueError) as error:
        result["error"] = str(error)
    try:
        write_report(args.report, result)
        if result["success"] and args.operation == "stage":
            with args.github_output.open("a", encoding="utf-8") as stream:
                stream.write(f"environment_file={result['environment_file']}\n")
    except (OSError, ValueError) as error:
        print(f"environment receipt/output failed: {error}", file=sys.stderr)
        return 1
    if not result["success"]:
        print(result["error"], file=sys.stderr)
    return int(not result["success"])


if __name__ == "__main__":
    raise SystemExit(main())
