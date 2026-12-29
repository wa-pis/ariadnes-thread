"""Manufactured archive/file-count scaling; no scientific qualification or cache clearing.

Each sample calls the unchanged producer freeze twice and the unchanged independent
auditor hash on every frozen member. Generated workspaces are disposable; JSON
retains recipes, exact member hashes and resource observations, not those fixtures.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import importlib
import importlib.util
import json
from pathlib import Path
import random
import resource
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import FrameType
from typing import Any, Callable, Iterator
import zipfile

MIB = 1024 * 1024
SCIENCE = {"numpy", "scipy", "tudatpy", "spiceypy"}


def write_json(path: Path, value: Any) -> None:
    """Keep a complete or partial manufactured observation outside its checkout."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".pending")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def roots(source: Path, output: Path) -> tuple[Path, Path]:
    """Refuse overlapping or pre-existing output roots before creating fixtures."""
    source = source.resolve(strict=True)
    output = output.resolve()
    if not (source / "src/space_nav/__init__.py").is_file():
        raise ValueError("actual source package required")
    if output == source or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("source and output must be disjoint")
    if output.exists() or output.is_symlink():
        raise ValueError("fresh output required")
    return source, output


def tools(source: Path) -> tuple[Any, Any, Callable[[Path, Path], Path]]:
    """Load actual production code and its explicitly named test-only checkout helper."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source / "src"))
    producer = importlib.import_module("space_nav.research_precision_campaign")
    auditor = importlib.import_module("space_nav.research_precision_audit")
    if Path(producer.__file__).resolve() != source / "src/space_nav/research_precision_campaign.py":
        raise ValueError("actual producer is outside declared source")
    if Path(auditor.__file__).resolve() != source / "src/space_nav/research_precision_audit.py":
        raise ValueError("actual independent auditor is outside declared source")
    helper = source / "tests/precision_test_checkout.py"
    spec = importlib.util.spec_from_file_location("ci_scaling_checkout", helper)
    if spec is None or spec.loader is None:
        raise ValueError("explicit test checkout helper required")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return producer, auditor, module.create_checkout


@contextmanager
def git_observer() -> Iterator[list[dict[str, Any]]]:
    """Time real Git subprocesses without replacing their commands or results."""
    original = subprocess.check_output
    rows: list[dict[str, Any]] = []

    def observed(command: Any, *args: Any, **kwargs: Any) -> Any:
        started = time.monotonic()
        try:
            return original(command, *args, **kwargs)
        finally:
            rows.append({"command": command, "wall_s": time.monotonic() - started,
                         "cwd": str(kwargs.get("cwd", Path.cwd()))})

    subprocess.check_output = observed
    try:
        yield rows
    finally:
        subprocess.check_output = original


def maxrss_bytes(value: resource.struct_rusage) -> int:
    """Convert platform process-lifetime maximum RSS to bytes, not a phase delta."""
    return int(value.ru_maxrss) * (1 if sys.platform == "darwin" else 1024)


def measured(operation: Callable[[], Any], evidence: Path | None = None) -> tuple[Any, dict[str, Any]]:
    """Measure the real operation; resource values distinguish self and Git children."""
    before = resource.getrusage(resource.RUSAGE_SELF)
    child_before = resource.getrusage(resource.RUSAGE_CHILDREN)
    started = time.monotonic()
    first_error = None
    git: list[dict[str, Any]] = []
    try:
        with git_observer() as git:
            value = operation()
    except BaseException as exc:
        first_error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        elapsed = time.monotonic() - started
        after = resource.getrusage(resource.RUSAGE_SELF)
        child_after = resource.getrusage(resource.RUSAGE_CHILDREN)
        metrics = {
            "complete": first_error is None, "first_error": first_error,
            "wall_s": elapsed, "self_user_cpu_s": after.ru_utime - before.ru_utime,
            "self_system_cpu_s": after.ru_stime - before.ru_stime,
            "children_user_cpu_s": child_after.ru_utime - child_before.ru_utime,
            "children_system_cpu_s": child_after.ru_stime - child_before.ru_stime,
            "self_inblock": after.ru_inblock - before.ru_inblock,
            "self_oublock": after.ru_oublock - before.ru_oublock,
            "children_inblock": child_after.ru_inblock - child_before.ru_inblock,
            "children_oublock": child_after.ru_oublock - child_before.ru_oublock,
            "process_lifetime_maxrss_before_bytes": maxrss_bytes(before),
            "process_lifetime_maxrss_after_bytes": maxrss_bytes(after),
            "git_subprocess_count": len(git), "git_subprocesses": git,
            "git_subprocess_wall_s": sum(row["wall_s"] for row in git),
        }
        if evidence is not None:
            write_json(evidence, metrics)
    return value, metrics


def independent_members(repository: Path, expected: dict[str, str], auditor: Any) -> dict[str, str]:
    """Use the real independent auditor's full-content hash on every frozen path."""
    actual = {name: auditor._pin(repository / name) for name in expected}
    if actual != expected:
        raise ValueError("independent current frozen checkout members differ")
    return actual


def sample(repository: Path, producer: Any, auditor: Any,
           output: Path | None = None) -> dict[str, Any]:
    """Run the actual two-freeze/one-independent-hash pattern over this whole tree."""
    phases = []
    frozen, metrics = measured(lambda: producer._freeze(repository),
                               None if output is None else output / "producer-before.json")
    logical_bytes = sum((repository / name).stat().st_size for name in frozen["files"])
    scope = {"hashed_file_count": len(frozen["files"]),
             "sha256_logical_input_bytes": logical_bytes}
    phases.append({"phase": "producer-before", **scope, **metrics})
    after, metrics = measured(lambda: producer._freeze(repository),
                              None if output is None else output / "producer-after.json")
    phases.append({"phase": "producer-after", **scope, **metrics})
    if frozen != after:
        raise ValueError("manufactured checkout changed between original freezes")

    checked, metrics = measured(lambda: independent_members(repository, after["files"], auditor),
                                None if output is None else output / "independent-auditor.json")
    phases.append({"phase": "independent-auditor-frozen-members", **scope, **metrics})
    return {"head": frozen["head"], "status": frozen["status"], "files": checked,
            "phases": phases, "all_original_checks_passed": True}


def add_generated_data(repository: Path, archive_bytes: int, file_count: int) -> None:
    """Create a real stored ZIP in bounded chunks and ordinary independently named files."""
    if type(archive_bytes) is not int or type(file_count) is not int or min(archive_bytes, file_count) < 0:
        raise ValueError("nonnegative integer fixture dimensions required")
    directory = repository / "docs/artificial-scaling"
    directory.mkdir(parents=True)
    generator = random.Random(458)
    info = zipfile.ZipInfo("artificial.bin", date_time=(2000, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_STORED
    with zipfile.ZipFile(directory / "evidence.zip", "w") as archive:
        with archive.open(info, "w") as stream:
            remaining = archive_bytes
            while remaining:
                size = min(65536, remaining)
                stream.write(generator.randbytes(size))
                remaining -= size
    for index in range(file_count):
        (directory / f"member-{index:06d}.txt").write_text(f"artificial member {index:012d}\n")
    subprocess.run(["git", "-C", str(repository), "add", "-f", "docs"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repository), "-c", "core.hooksPath=/dev/null",
                    "-c", "commit.gpgsign=false", "-c", "user.name=CI scaling fixture",
                    "-c", "user.email=scaling@example.invalid", "commit", "-qm", "artificial data"],
                   check=True, capture_output=True)


def campaign(source: Path, output: Path, *, archive_sizes: list[int], file_counts: list[int],
             fixed_archive_bytes: int, fixed_file_count: int) -> dict[str, Any]:
    """Measure one factor at a time; first/repeat does not assert an OS cache state."""
    source, output = roots(source, output)
    dimensions = [*archive_sizes, *file_counts, fixed_archive_bytes, fixed_file_count]
    if not dimensions or any(type(value) is not int or value < 0 for value in dimensions):
        raise ValueError("nonnegative integer dimensions required")
    producer, auditor, create_checkout = tools(source)
    output.mkdir(parents=True)
    recipe = {"diagnostic_only": True, "scientific_qualification": False,
              "source": str(source), "source_head": subprocess.check_output(
                  ["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip(),
              "python": sys.version, "prefix": sys.prefix, "seed": 458,
              "archive_payload_bytes": archive_sizes, "file_counts": file_counts,
              "fixed_archive_payload_bytes": fixed_archive_bytes, "fixed_file_count": fixed_file_count,
              "cache_policy": "No cache clearing. First/repeat labels are execution order only.",
              "scope": "Actual producer _freeze twice, actual independent auditor _pin for every frozen member; not a full campaign audit.",
              "limits": ["Git timing observer adds overhead; no uninstrumented performance claim.",
                         "Logical hashed bytes are not unique physical reads or reclaimable bytes.",
                         "inblock/oublock are platform block counters, not byte counts.",
                         "RSS fields are process-lifetime maxima, not per-phase peak memory.",
                         "Actual source bytes are fixed; this matrix varies archive bytes and extra file count only.",
                         "Fixture generation/copy/commit costs are outside hash-phase timings.",
                         "Generated temporary checkouts are removed; recipes and hash inventories remain."]}
    write_json(output / "recipe.json", recipe)
    configurations = [("archive-payload", size, fixed_file_count) for size in archive_sizes]
    configurations += [("file-count", fixed_archive_bytes, count) for count in file_counts]
    rows = []
    try:
        for index, (factor, size, count) in enumerate(configurations):
            with TemporaryDirectory(prefix="ariadna-ci-scaling-", dir=output.parent) as temporary:
                full = create_checkout(Path(temporary) / "full", source)
                compact = create_checkout(Path(temporary) / "compact", source)
                add_generated_data(full, size, count)
                archive_file_bytes = (full / "docs/artificial-scaling/evidence.zip").stat().st_size
                for variant, repository in (("full-manufactured", full), ("compact-package", compact)):
                    for repetition in ("first", "repeat"):
                        name = f"case-{index:02d}-{variant}-{repetition}.json"
                        row = {"factor": factor, "archive_payload_bytes": size, "extra_file_count": count,
                               "generated_archive_file_logical_bytes": archive_file_bytes,
                               "archive_in_measured_checkout": repository == full,
                               "variant": variant, "repetition": repetition,
                               **sample(repository, producer, auditor, output / Path(name).stem)}
                        write_json(output / name, row)
                        rows.append(name)
        imported = sorted(name for name in sys.modules if name.split(".")[0] in SCIENCE)
        if imported:
            raise ValueError("scientific imports forbidden: " + repr(imported))
        result = {"complete": True, "diagnostic_only": True, "rows": rows, "scientific_imports": imported}
    except BaseException as exc:
        write_json(output / "result.json", {"complete": False, "diagnostic_only": True,
                                            "rows": rows, "first_error": f"{type(exc).__name__}: {exc}"})
        raise
    write_json(output / "result.json", result)
    return result


def main() -> int:
    """Run the declared remote manufactured matrix; no native dependencies are needed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive-bytes", nargs="+", type=int, default=[0, 16 * MIB, 128 * MIB])
    parser.add_argument("--file-counts", nargs="+", type=int, default=[32, 512])
    parser.add_argument("--fixed-archive-bytes", type=int, default=16 * MIB)
    parser.add_argument("--fixed-file-count", type=int, default=32)
    args = parser.parse_args()
    campaign(args.source, args.output, archive_sizes=args.archive_bytes, file_counts=args.file_counts,
             fixed_archive_bytes=args.fixed_archive_bytes, fixed_file_count=args.fixed_file_count)
    return 0


if __name__ == "__main__":
    def interrupted(signum: int, frame: FrameType | None) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    raise SystemExit(main())
