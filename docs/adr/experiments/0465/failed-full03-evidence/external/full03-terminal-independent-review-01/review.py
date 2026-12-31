"""Read-only terminal review; all outputs stay in this external directory."""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time
from typing import Any

W = Path(__file__).resolve().parent
P = W.parent
F = P / "numerical-ci-qualification-20261230-03"
REPO = Path("/Users/agrudin/dev/my/ariadna")
CONTROLLER = REPO / "scripts/e47_qualification_owner.py"
EXPECTED_CONTROLLER = "960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc"
INTENT = "a036a04c2b8bf591c799d7bb412ca66eb36750b07ab783800b27a696007d8fbe"


def read(path: Path) -> Any:
    return json.loads(path.read_bytes())


def pin(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def put(name: str, value: Any) -> None:
    with (W / name).open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def main() -> None:
    assert pin(CONTROLLER)["sha256"] == EXPECTED_CONTROLLER
    spec = importlib.util.spec_from_file_location("held_full_owner", CONTROLLER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    intent = read(F / "intent.json")
    assert pin(F / "intent.json")["sha256"] == INTENT
    module.configure_installation(intent["installation"])
    before, after = read(F / "before.json"), read(F / "after.json")
    assert before == after
    result, completion = read(F / "result.json"), read(F / "owner-completion.json")
    native, observer = read(F / "native-owner-terminal.json"), read(F / "supervisor/observer-exit.json")
    admission, release = read(F / "live-admission.json"), read(F / "release.json")
    spawn, workload = read(F / "supervisor/worker-spawn.json"), read(F / "workload-start.json")
    assert result["exit_code"] == os.waitstatus_to_exitcode(result["raw_wait_status"]) == 2
    assert result["raw_wait_status"] == observer["raw_wait_status"] == 512
    assert observer["returncode"] == 2 and completion["receipt"] == observer
    assert completion["worker_result"] == result
    assert result["success"] is False and completion["success"] is False
    assert result["cancelled_signals"] == [] and completion["cancelled"] is False
    assert native["termination_reason"] == 1 and native["termination_status"] == 2
    assert native["owner_pid"] == completion["native_owner"]["pid"] == 40296
    assert native["controller_pid"] == completion["controller"]["pid"] == 40297
    assert completion["native_owner"] == admission["native_owner"]
    assert completion["controller"] == admission["controller"]
    assert completion["known"] == release["identities"]
    assert spawn["observer_identity"] == observer["observer_identity"] == completion["known"]["observer"]
    assert spawn["worker_pid"] == observer["worker_pid"] == completion["known"]["worker"]["pid"] == 40304
    assert admission["controller_responsible_pid"] == admission["native_owner_responsible_pid"] == 40296
    assert admission["native_owner"]["coalitions"] == admission["controller"]["coalitions"]
    assert admission["requester"]["coalitions"] != admission["native_owner"]["coalitions"]
    for descriptor in admission["implementation"].values():
        module.verify(descriptor)
    assert admission["implementation"] == intent["pins"]
    assert result["command"] == module.MAKE and result["mode"] == "full"
    assert result["source_count"] == len(before["sources"]) == 184
    assert result["source_sha256"] == module.digest(before["sources"])
    assert result["frozen_checkout"] and result["diagnostic_lifecycle_frozen"]
    logpins = {name: pin(F / ("make." + name)) for name in ("stdout", "stderr")}
    assert all(result["log_sha256"][name] == row["sha256"] for name, row in logpins.items())
    for name in ("stdout", "stderr"):
        assert pin(F / "supervisor" / ("worker." + name))["sha256"] == observer["worker_" + name + "_sha256"]
    stdout, stderr = (F / "make.stdout").read_text(), (F / "make.stderr").read_text()
    summary = "1 failed, 12844 passed, 53 skipped, 532 deselected in 10199.59s"
    failed = "tests/test_research_central_trial_cli.py::test_watchdog_is_active_before_first_request_read"
    assert summary in stdout and "FAILED " + failed in stdout
    assert "with pytest.raises(TimeoutError):" in stdout
    assert "assert (120977.251116 - 120977.089244458) < 0.15" in stdout
    assert "make: *** [test-unit] Error 1" in stderr
    assert "python -m pytest -q -ra --offline" in stdout
    assert "python -m pytest -q -ra -m live" not in stdout
    roots = {}
    for name in ("full03-terminal-owner-audit-01", "full03-current-frozen-gate-01"):
        base = P / "pareto-integration-01" / name
        process, value = read(Path(str(base) + ".process.json")), read(Path(str(base) + ".stdout"))
        assert process["raw_wait_status"] == process["returncode"] == 0
        for suffix in ("stdout", "stderr"):
            assert pin(Path(str(base) + "." + suffix))["sha256"] == process[suffix + "_sha256"]
        roots[name] = {"process": process, "value": value,
                       "pins": {suffix: pin(Path(str(base) + "." + suffix))
                                for suffix in ("stdout", "stderr", "process.json")}}
    root_audit = roots["full03-terminal-owner-audit-01"]["value"]
    own_audit = module.audit(F / "intent.json", INTENT)
    put("cold-owner-audit.json", own_audit)
    assert own_audit == root_audit and own_audit["cleanup_complete"] and not own_audit["success"]
    gate = roots["full03-current-frozen-gate-01"]["value"]
    assert gate["snapshot_sha256"] == module.digest(before)
    assert gate["frozen_current_equals_before_after"] and gate["permanent_claims_unchanged"]
    assert not any(gate["tracked_births_alive"].values()) and not gate["qualification_passed"]
    known = {"native_owner": admission["native_owner"], "controller": admission["controller"],
             **release["identities"], "make": workload["identity"]}
    expected_pids = {"native_owner": 40296, "controller": 40297, "observer": 40302,
                     "worker": 40304, "power": 40307, "make": 40373}
    observations = {}
    for name, expected in known.items():
        assert expected["pid"] == expected_pids[name]
        try:
            observed = module.identity(expected["pid"])
            error = None
        except (ValueError, OSError) as exc:
            observed = None
            error = {"type": type(exc).__name__, "text": str(exc)}
        alive = observed is not None and observed["birth"] == expected["birth"]
        observations[name] = {"expected": expected, "observed": observed, "error": error, "same_birth_alive": alive}
        assert not alive
    jobs = []
    for suffix in ("work", "power"):
        argv = ["/bin/launchctl", "print", "gui/501/" + intent["label"] + "." + suffix]
        probe = subprocess.run(argv, capture_output=True, check=False)
        (W / (suffix + ".print.stdout")).write_bytes(probe.stdout)
        (W / (suffix + ".print.stderr")).write_bytes(probe.stderr)
        jobs.append({"argv": argv, "returncode": probe.returncode,
                     "stdout": pin(W / (suffix + ".print.stdout")),
                     "stderr": pin(W / (suffix + ".print.stderr"))})
        assert probe.returncode == 113
    put("exact-known-quiescence.json", {"time_ns": time.time_ns(), "identities": observations, "jobs": jobs})
    registration = {}
    for name in ("work-bootstrap", "work-kickstart", "power-bootstrap", "power-kickstart"):
        row = read(F / (name + ".process.json"))
        registration[name] = row
        assert row["raw_wait_status"] == row["returncode"] == 0
        assert row["registration"]["responsible_pid"] == 40296
        assert row["registration"]["identity"]["coalitions"] == admission["native_owner"]["coalitions"]
    current = module.snapshot(intent)
    put("post-release-current-snapshot.json", current)
    current = read(W / "post-release-current-snapshot.json")
    changed_sections = [key for key in before if before[key] != current[key]]
    changed_files = [name for name in sorted(set(before["files"]) | set(current["files"]))
                     if before["files"].get(name) != current["files"].get(name)]
    assert current["sources"] == before["sources"]
    assert current["permanent_claims"] == before["permanent_claims"]
    names = ["intent.json", "before.json", "after.json", "result.json", "owner-completion.json",
             "native-owner-terminal.json", "supervisor/observer-exit.json", "live-admission.json",
             "release.json", "workload-start.json", "worker-admission.json", "supervisor/worker-spawn.json",
             "make.stdout", "make.stderr", "power-assertions-start.stdout", "power-assertions-final.stdout"]
    evidence = {name: pin(F / name) for name in names}
    put("review.json", {
        "schema": "ariadna-full03-terminal-independent-review-v1", "time_ns": time.time_ns(),
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "outcome": "failed qualification; historical terminal closure verified",
        "full_pass": False, "retainer_invoked_by_review": False, "new_qualification_written": False,
        "canonical_mutations_by_review": False, "signals_sent": False, "workloads_launched": False,
        "before_equals_after": True, "root_pre_release_gate": roots,
        "source_count": result["source_count"], "source_sha256": result["source_sha256"],
        "exit_code": 2, "raw_wait_status": 512, "cancelled_signals": [],
        "portable": {"failed": 1, "passed": 12844, "skipped": 53, "deselected": 532, "elapsed_s": 10199.59},
        "failure": {"test": failed, "line": 208, "expected_timeout_caught": True,
                    "asserted_upper_s": 0.15, "observed_elapsed_s": 120977.251116 - 120977.089244458},
        "live_suite_executed": False,
        "live_suite_evidence": "Make stops at test-unit failure; no live pytest command in complete log",
        "native_identity_continuity_verified": True, "registration": registration,
        "fresh_exact_births_absent": True, "fresh_exact_launchd_jobs_absent": True,
        "power_release_receipt": completion["power_assertion_released"],
        "cold_owner_audit": own_audit, "logs": logpins, "evidence": evidence,
        "post_release": {"root_announced": "Failed Full03 freeze released after actual root gate; test-only patch authorized",
                         "current_equals_historical_before": current == before,
                         "changed_sections": changed_sections, "changed_files": changed_files,
                         "sources_and_permanent_claims_unchanged": True},
        "observation_gap": {"from": "monitor-0199", "to": "monitor-0200",
                            "interpretation": "observation gap; no cause asserted"},
        "limitations": ["No live-suite PASS or new Q follows from this failed full run.",
                        "Current full snapshot need not equal old snapshot after root's announced release.",
                        "Fresh process inspection is restricted to the six exact known PID/birth pairs.",
                        "No proposed test patch was applied or executed by this review."]})
    print(json.dumps({"report": pin(W / "review.json"), "before_equals_after": True,
                      "cleanup_verified": True, "full_pass": False,
                      "post_release_changed_files": changed_files}, sort_keys=True))


if __name__ == "__main__":
    main()
