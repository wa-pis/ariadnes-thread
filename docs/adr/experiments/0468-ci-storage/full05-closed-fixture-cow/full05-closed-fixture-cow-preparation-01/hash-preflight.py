"""Read exact29 closed Full05 archives and frozen evidence; no payload writes."""
from __future__ import annotations

import ctypes as c
import hashlib
import importlib.util
import json
from pathlib import Path
import stat
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
OLD = BASE / "full02-temp-archive-assessment-01"
FULL = BASE / "numerical-ci-qualification-20261231-05"
ROOT = FULL / "pytest/pytest-of-agrudin/pytest-0"
REPO = Path("/Users/agrudin/dev/my/ariadna")
HELPER = OLD / "clone-controls-02.py"


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def descriptor(path: Path) -> dict:
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    digest = sha(path)
    after = path.lstat()
    assert (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) == (
        after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    return {"path": str(path), "bytes": after.st_size, "sha256": digest}


class BSD(c.Structure):
    _fields_ = [(name, c.c_uint32) for name in (
        "flags", "status", "xstatus", "pid", "ppid", "uid", "gid", "ruid", "rgid",
        "svuid", "svgid", "reserved")]
    _fields_ += [("comm", c.c_char * 16), ("name", c.c_char * 32)]
    _fields_ += [(name, c.c_uint32) for name in (
        "nfiles", "pgid", "jobc", "tdev", "tpgid", "nice")]
    _fields_ += [("start_sec", c.c_uint64), ("start_usec", c.c_uint64)]


def births(known: dict) -> dict:
    assert c.sizeof(BSD) == 136
    library = c.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_pidinfo.argtypes = [c.c_int, c.c_int, c.c_uint64, c.c_void_p, c.c_int]
    library.proc_pidinfo.restype = c.c_int
    rows = []
    for role, old in known.items():
        current = BSD()
        c.set_errno(0)
        count = library.proc_pidinfo(old["pid"], 3, 0, c.byref(current), 136)
        error = c.get_errno()
        if count == 136:
            observed = [int(current.start_sec), int(current.start_usec)]
            same = observed == old["birth"]
            state = "original_birth_alive" if same else "PID_reused_different_birth"
        elif count == 0 and error == 3:
            observed, same, state = None, False, "ESRCH"
        else:
            raise RuntimeError(f"unknown process query role={role} count={count} errno={error}")
        rows.append({"role": role, "pid": old["pid"], "expected_birth": old["birth"],
            "observed_birth": observed, "same_original_birth_alive": same,
            "query_returned_bytes": count, "query_errno": error, "state": state})
    assert len(rows) == 6 and not any(row["same_original_birth_alive"] for row in rows)
    advisory = []
    for role, pid in (("conda", 19243), ("conda_shell", 19244), ("pytest", 19263)):
        current = BSD()
        c.set_errno(0)
        count = library.proc_pidinfo(pid, 3, 0, c.byref(current), 136)
        error = c.get_errno()
        assert count == 0 and error == 3, (role, count, error)
        advisory.append({"role": role, "pid": pid, "query_returned_bytes": count,
            "query_errno": error, "state": "ESRCH", "historical_birth_not_saved": True})
    return {"time_ns": time.time_ns(), "all_original_six_births_absent": True, "rows": rows,
        "advisory_descendant_pids_absent": advisory,
        "scope": "Exact six saved Full05 births plus three saved advisory descendant PIDs via proc_pidinfo only; no enumeration/signals."}


def main() -> None:
    started = time.monotonic_ns()
    plan_path = OLD / "clone-plan-03.json"
    plan = json.loads(plan_path.read_bytes())
    assert sha(plan_path) == "2e7439f7e8b4cce182477c7614fcc713a2d052d0f881f8e895e3701b72e6b67d"
    assert sha(HELPER) == plan["helper_sha256"] == "c0c84ade94a4a513f04159f12c414d1d8277097135d64795a9845e38b655565d"
    paths = []
    for old in plan["paths"]:
        assert old.count("numerical-ci-qualification-20261230-02") == 1
        paths.append(Path(old.replace("numerical-ci-qualification-20261230-02",
            "numerical-ci-qualification-20261231-05")))
    assert len(paths) == len(set(paths)) == 29 and ROOT.resolve() == ROOT
    initial = []
    for path in paths:
        relative = path.relative_to(ROOT)
        assert len(relative.parts) == 3 and relative.parts[1:] == ("repo", "controls.tar.gz")
        assert relative.parts[0].startswith("test_")
        assert not any(p.is_symlink() for p in (ROOT, path.parent.parent, path.parent, path))
        value = path.lstat()
        assert stat.S_ISREG(value.st_mode) and value.st_nlink == 1 and value.st_size == 552317160
        initial.append({"path": str(path), "size": value.st_size, "ino": value.st_ino,
            "dev": value.st_dev, "mode": stat.S_IMODE(value.st_mode), "nlink": value.st_nlink,
            "flags": value.st_flags, "mtime_ns": value.st_mtime_ns,
            "ctime_ns": value.st_ctime_ns, "blocks": value.st_blocks})
    assert len({(row["dev"], row["ino"]) for row in initial}) == 29
    write(OUT / "initial-29-lstat.json", {"rows": initial})
    completion = json.loads((FULL / "owner-completion.json").read_bytes())
    terminal = json.loads((FULL / "native-owner-terminal.json").read_bytes())
    result = json.loads((FULL / "result.json").read_bytes())
    intent = json.loads((FULL / "intent.json").read_bytes())
    before = json.loads((FULL / "before.json").read_bytes())
    after_snapshot = json.loads((FULL / "after.json").read_bytes())
    assert sha(FULL / "intent.json") == "ead40be25015c4ee70f950484dc680d7a3bb66413454488130148228b8366eb2"
    assert sha(FULL / "result.json") == "532ef768fa9a882e1214beb0619b00d62758b522037d1299f71273a51954ce8e"
    assert sha(FULL / "owner-completion.json") == "255b8b2d1d932033dc896254bd045a969337553f39c879bd9f31e0e9fdf2a8c5"
    assert not completion["success"] and not completion["cancelled"] and completion["power_assertion_released"]
    assert not any(completion["final_same_identities"].values())
    assert all(row["print_after"] == 113 for row in completion["cleanup"])
    assert result["exit_code"] == 2 and result["raw_wait_status"] == 512 and not result["success"]
    assert terminal["termination_status"] == 2 and before == after_snapshot
    assert before["sources"] == intent["sources"] == json.loads((FULL / "expected-sources.json").read_bytes())
    source_digest = hashlib.sha256((json.dumps(intent["sources"], sort_keys=True, indent=2, allow_nan=False) + "\n").encode()).hexdigest()
    assert len(intent["sources"]) == intent["source_count"] == 184
    assert source_digest == intent["source_sha256"] == "a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de"
    known = {**completion["known"], "native_owner": completion["native_owner"],
        "controller": completion["controller"],
        "make": json.loads((FULL / "workload-start.json").read_bytes())["identity"]}
    write(OUT / "known-full05-births.json", {"known": known,
        "sources": [descriptor(FULL / "owner-completion.json"), descriptor(FULL / "workload-start.json")],
        "advisory_descendant_pid_source": descriptor(BASE / "ci-shard-integration-actual-01/full05-observations-01/resources-0000.json")})
    write(OUT / "old-births-before.json", births(known))
    protected_paths = [HELPER, plan_path]
    protected_paths += [FULL / name for name in ("before.json", "after.json", "result.json",
        "owner-completion.json", "native-owner-terminal.json", "workload-start.json", "workload-exit.json",
        "make.stdout", "make.stderr", "intent.json", "retain-e47.py", "prepare-retention-config.py",
        "worker-admission.json", "release.json", "expected-sources.json", "support-inputs.json",
        "cold-admission.json", "live-admission.json", "materialization.json")]
    protected_paths += [BASE / "ci-shard-integration-actual-01" / ("full05-failure-completion-audit-01" + suffix)
        for suffix in (".stdout", ".stderr", ".process.json")]
    protected_paths += [Path(value["path"]) for value in intent["pins"].values()]
    protected_paths += [REPO / name for name in intent["sources"]]
    protected_paths = list(dict.fromkeys(protected_paths))
    assert len(protected_paths) == len(set(protected_paths))
    protected = [descriptor(path) for path in protected_paths]
    source_rows = [row for row in protected if str(REPO) + "/" in row["path"] and Path(row["path"]).relative_to(REPO).as_posix() in intent["sources"]]
    assert len(source_rows) == 184
    assert all(row["sha256"] == intent["sources"][Path(row["path"]).relative_to(REPO).as_posix()] for row in source_rows)
    write(OUT / "source184-before.json", {"rows": source_rows, "count": 184, "source_sha256": source_digest,
        "exactly_matches_full05_intent_before_after": True, "no_project_module_imported": True})
    write(OUT / "protected-before.json", {"rows": protected})
    spec = importlib.util.spec_from_file_location("reviewed_cow02_readonly_pin", HELPER)
    assert spec and spec.loader
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    values = []
    for number, path in enumerate(paths):
        value = helper.pin(path)
        old = initial[number]
        assert all(value[key] == old[key] for key in ("path", "size", "ino", "dev", "nlink", "ctime_ns", "blocks"))
        assert value["preserved"]["mtime_ns"] == old["mtime_ns"]
        values.append(value)
        write(OUT / f"payload-{number:02d}-pin.json", value)
        print(json.dumps({"completed_payloads": len(values), "total": 29}), flush=True)
    write(OUT / "current-29-pins.json", {"rows": values})
    after = [descriptor(path) for path in protected_paths]
    assert after == protected
    write(OUT / "protected-after.json", {"rows": after, "exactly_equal_before": True})
    write(OUT / "old-births-after.json", births(known))
    hashes = sorted({row["sha256"] for row in values})
    sizes = sorted({row["size"] for row in values})
    cohorts = {}
    for number, row in enumerate(values):
        key = json.dumps({"sha256": row["sha256"], "size": row["size"],
            "clone_metadata": helper.clone_metadata(row)}, sort_keys=True)
        cohorts.setdefault(key, []).append(number)
    report = {"schema": "ariadna-full05-closed-archive-readonly-hash-preflight-v1",
        "time_ns": time.time_ns(), "elapsed_s": (time.monotonic_ns() - started) / 1e9,
        "old_plan": descriptor(plan_path), "reviewed_helper": descriptor(HELPER),
        "scope": "Exact29 suffixes; only Full02->Full05 root substitution; no other candidates.",
        "payload_count": len(values), "payload_sha256_values": hashes, "payload_size_values": sizes,
        "all29_same_sha256": len(hashes) == 1, "all29_same_size": len(sizes) == 1,
        "logical_bytes": sum(row["size"] for row in values),
        "reported_allocated_bytes": sum(row["blocks"] * 512 for row in values),
        "unique_inode_count": len({(row["dev"], row["ino"]) for row in values}),
        "metadata_cohorts": [{"indices": indices, **json.loads(key)} for key, indices in cohorts.items()],
        "all29_clone_metadata_equal": len(cohorts) == 1,
        "all_original_six_births_absent_before_after": True, "advisory_three_pids_ESRCH_before_after": True,
        "protected_pin_count": len(protected), "protected_raw_support_source184_pins_unchanged": True,
        "full05_saved_terminal": {"success": False, "exit_code": 2, "raw_wait_status": 512,
            "cleanup_absent": True, "power_released": True, "no_full05_qualification_issued": True},
        "no_clone_control_bulk_or_payload_write": True,
        "no_canonical_support_full05_science_claim_mutation": True,
        "limitation": "st_blocks can count shared extents; no physical-reclaim claim; distinct full metadata/SHA/size cohorts cannot be normalized."}
    write(OUT / "hash-preflight.json", report)
    print(json.dumps({key: value for key, value in report.items() if key != "metadata_cohorts"}, sort_keys=True))


if __name__ == "__main__":
    main()
