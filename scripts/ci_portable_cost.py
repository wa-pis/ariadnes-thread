"""Measure portable cost without replacing any producer or content hash check."""
from __future__ import annotations

import argparse
from hashlib import sha256
import os
from pathlib import Path
import sys
import time
from typing import Any

from ci_performance import benchmark, write_json
from ci_resources import capture_usage, host_interval, host_snapshot, usage_interval

SUBJECT = "tests/test_research_continuous_cli.py"


def calibration(output: Path) -> None:
    """Fixed-work controls; never claim cleared caches or scientific results."""
    output.mkdir(parents=True, exist_ok=False)
    rows: list[dict[str, Any]] = []
    block = bytes(range(256)) * 4096
    payload = output / "manufactured.bin"
    with payload.open("xb") as stream:
        for _ in range(256):
            stream.write(block)
        stream.flush()
        os.fsync(stream.fileno())
    for operation in ("python_integer", "sha256_memory", "sha256_file"):
        for repeat in range(3):
            host = host_snapshot()
            before = capture_usage()
            started = time.monotonic()
            if operation == "python_integer":
                value = 0
                for index in range(3_000_000):
                    value = ((value << 1) ^ index) & 0xFFFFFFFF
                answer = str(value)
            else:
                digest = sha256()
                if operation == "sha256_memory":
                    for _ in range(256):
                        digest.update(block)
                else:
                    with payload.open("rb") as stream:
                        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                            digest.update(chunk)
                answer = digest.hexdigest()
            elapsed = time.monotonic() - started
            after = capture_usage()
            rows.append({"operation": operation, "repeat": repeat + 1,
                         "elapsed_s": elapsed, "answer": answer,
                         "work": {"iterations": 3_000_000} if operation == "python_integer"
                         else {"logical_bytes": 256 * len(block)},
                         "resources": usage_interval(before, after),
                         "host": host_interval(host, host_snapshot())})
    answers = {name: {row["answer"] for row in rows if row["operation"] == name}
               for name in ("python_integer", "sha256_memory", "sha256_file")}
    checks = {"three_repeats_per_control": all(
        sum(row["operation"] == name for row in rows) == 3 for name in answers),
        "identical_integer_results": len(answers["python_integer"]) == 1,
        "identical_fixed_byte_hashes": len(answers["sha256_memory"] | answers["sha256_file"]) == 1}
    write_json(output / "calibration.json", {
        "rows": rows, "checks": checks, "success": all(checks.values()),
        "data_generation_outside_timing": True,
        "cache_policy": "No cache clearing; execution order only, generated file may be cached.",
        "scope": "Fixed-work throughput controls, not science or physical-I/O attestation."})
    payload.unlink()
    if not all(checks.values()):
        raise ValueError("Fixed-work calibration results disagree; original observations retained")


def run(source: Path, output: Path) -> int:
    """Observe two unchanged ordinary passes and a distinct child-only probe."""
    source, output = source.resolve(strict=True), output.resolve()
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("measured source and external observations must be disjoint")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "hardware.initial.json", host_snapshot())
    calibration(output / "calibration-before")
    codes = []
    for mode, repetitions, child_only in (("ordinary", 2, False), ("counters", 1, True)):
        codes.append(benchmark(argparse.Namespace(
            source=source, output=output / mode, mode=mode, repetitions=repetitions,
            timeout_s=900., node=[SUBJECT], focused=True, child_only=child_only)))
        calibration(output / ("calibration-after-" + mode))
    write_json(output / "hardware.final.json", host_snapshot())
    write_json(output / "result.json", {
        "diagnostic_only": True, "full_lane_qualified": False,
        "subject": SUBJECT, "returncodes": codes, "success": all(code == 0 for code in codes),
        "limits": ["All original test cases and content checks execute unchanged.",
                   "Instrumented time is distinct from ordinary runtime attribution.",
                   "Independent runners are observations, not provider-causal experiments.",
                   "Failed/timed-out passes remain failed; no automatic retry."]})
    return next((code for code in codes if code), 0)


def main() -> int:
    """Run this requested diagnostic only on an independent Linux runner."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.error("Linux runner required; never run on the research host")
    return run(args.source, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
