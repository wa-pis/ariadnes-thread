"""Passive resource observations without changing execution or scientific gates."""
from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import platform
import time
from typing import Any

try:
    import resource
except ImportError:
    resource = None  # type: ignore[assignment]

_USAGE_COUNTERS = {
    "user_cpu_s": "ru_utime", "system_cpu_s": "ru_stime",
    "minor_faults": "ru_minflt", "major_faults": "ru_majflt",
    "input_blocks": "ru_inblock", "output_blocks": "ru_oublock",
    "voluntary_context_switches": "ru_nvcsw", "involuntary_context_switches": "ru_nivcsw",
}
_HOST_FILES = (
    "/proc/stat", "/proc/loadavg", "/proc/meminfo", "/proc/diskstats",
    "/proc/pressure/cpu", "/proc/pressure/io", "/proc/pressure/memory",
    "/proc/self/cgroup",
)
_CGROUP_FILES = (
    "cpu.max", "cpu.stat", "cpuset.cpus.effective", "cpu.pressure",
    "memory.current", "memory.peak", "memory.events", "memory.pressure",
    "io.stat", "io.pressure",
)
_THREAD_SETTINGS = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS",
)


def capture_usage() -> dict[str, Any]:
    """Read this process and reaped children; include cumulative RSS explicitly."""
    if resource is None:
        return {"available": False, "reason": "POSIX getrusage unavailable"}
    records: dict[str, Any] = {}
    try:
        for name, who in (("self", resource.RUSAGE_SELF), ("reaped_children", resource.RUSAGE_CHILDREN)):
            current = resource.getrusage(who)
            records[name] = {key: getattr(current, attribute) for key, attribute in _USAGE_COUNTERS.items()}
            records[name]["lifetime_maxrss_bytes"] = current.ru_maxrss * (
                1 if platform.system() == "Darwin" else 1024)
    except OSError as error:
        return {"available": False, "reason": type(error).__name__ + ": " + str(error.errno)}
    return {"available": True, **records}


def usage_interval(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Subtract additive counters, never subtract or sum lifetime RSS maxima."""
    if not before["available"] or not after["available"]:
        return {"available": False, "before": before, "after": after}
    delta = {who: {key: after[who][key] - before[who][key] for key in _USAGE_COUNTERS}
             for who in ("self", "reaped_children")}
    return {
        "available": True, "interval": delta,
        "counter_regression_observed": any(value < 0 for row in delta.values() for value in row.values()),
        "lifetime_maxrss_bytes": {
            who: {"before": before[who]["lifetime_maxrss_bytes"],
                  "after": after[who]["lifetime_maxrss_bytes"]}
            for who in ("self", "reaped_children")},
        "limits": ["SELF counters include this process's reporting work.",
                   "CHILDREN includes children/descendants reaped during the interval; running children are omitted.",
                   "RSS values are process-lifetime high-water observations, not interval peaks, deltas or sums.",
                   "Block counts are OS accounting, not unique physical bytes or device latency."],
    }


def _read_observation(name: str, files: dict[str, str], unavailable: dict[str, str]) -> None:
    """Bound optional virtual-file reads and preserve unavailable observations."""
    try:
        with Path(name).open() as stream:
            value = stream.read(131073)
        if len(value) > 131072:
            unavailable[name] = "counter file exceeds 128 KiB observation limit"
            return
        if name == "/proc/cpuinfo":
            value = "\n".join(line for line in value.splitlines() if line.partition(":")[0].strip()
                              in {"processor", "vendor_id", "model name", "cpu MHz", "cpu cores", "siblings"})
        files[name] = value
    except OSError as error:
        unavailable[name] = type(error).__name__ + ": " + str(error.errno)


def host_snapshot() -> dict[str, Any]:
    """Observe guest hardware, actual cgroup and VM counters without tuning them."""
    files: dict[str, str] = {}
    unavailable: dict[str, str] = {}
    for name in (*_HOST_FILES, "/proc/cpuinfo"):
        _read_observation(name, files, unavailable)
    cgroup = Path("/sys/fs/cgroup")
    for line in files.get("/proc/self/cgroup", "").splitlines():
        if line.startswith("0::/"):
            relative = line[4:]
            if Path(relative).is_absolute() or ".." in Path(relative).parts:
                unavailable["self_cgroup"] = "noncanonical cgroup path"
            else:
                cgroup = cgroup / relative
    for name in _CGROUP_FILES:
        _read_observation(str(cgroup / name), files, unavailable)
    affinity: list[int] | None = None
    if hasattr(os, "sched_getaffinity"):
        try:
            affinity = sorted(os.sched_getaffinity(0))
        except OSError as error:
            unavailable["affinity"] = type(error).__name__ + ": " + str(error.errno)
    return {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(), "monotonic_s": time.monotonic(),
        "platform": platform.platform(), "logical_cpus": os.cpu_count(), "affinity_cpus": affinity,
        "clock_ticks_per_second": os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else None,
        "cgroup_path": str(cgroup),
        "thread_environment": {name: os.environ.get(name) for name in _THREAD_SETTINGS},
        "files": files, "unavailable": unavailable,
        "limits": ["Guest-reported hardware is not physical-provider attestation.",
                   "VM/cgroup counters can include other runner work; ancestors may impose additional constraints.",
                   "No cache clearing, affinity changes, thread tuning or quota modification is performed."],
    }


def _integer_fields(value: str) -> dict[str, int]:
    """Parse optional integer counter rows without treating other fields as zero."""
    result = {}
    for line in value.splitlines():
        parts = line.split()
        if len(parts) == 2:
            try:
                result[parts[0]] = int(parts[1])
            except ValueError:
                pass
    return result


def host_interval(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Retain raw VM observations and comparable cumulative cgroup CPU deltas."""
    path = before["cgroup_path"] + "/cpu.stat"
    first = _integer_fields(before["files"].get(path, ""))
    last = _integer_fields(after["files"].get(path, ""))
    comparable = before["cgroup_path"] == after["cgroup_path"] and bool(first) and first.keys() == last.keys()
    return {
        "before": before, "after": after,
        "elapsed_s": after["monotonic_s"] - before["monotonic_s"],
        "cgroup_cpu_stat_delta": {name: last[name] - first[name] for name in first} if comparable else None,
        "limits": ["Whole-VM and cgroup counters are not exclusive process/test costs.",
                   "Raw snapshots remain authoritative; missing counters are unavailable, never zero."],
    }
