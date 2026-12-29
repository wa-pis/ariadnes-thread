"""Small artificial checks for diagnostics; never execute scientific campaigns."""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@pytest.fixture
def performance(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    return importlib.import_module("ci_performance")


def test_original_entry_flags_argv_and_failure_survive_diagnostic_bootstrap(
    tmp_path: Path, performance: Any,
) -> None:
    original = [sys.executable, "-I", "-B", "-c", """
import json, sys
# space_nav.research_precision_campaign run_module: artificial launcher marker
assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert not any(k == 'space_nav' or k.startswith('space_nav.') for k in sys.modules)
print(json.dumps(sys.argv))
print('original artificial stderr', file=sys.stderr)
raise SystemExit(7)
""", "execution-repo", "request", "output"]
    path = tmp_path / "profile.json"
    command = performance.instrument_command(original, path, "counters")
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 7
    assert json.loads(result.stdout) == ["-c", "execution-repo", "request", "output"]
    assert result.stderr == "original artificial stderr\n"
    report = json.loads(path.read_text())
    assert report["complete"] is True and report["instrumented"] is True


def test_only_actual_isolated_precision_entries_are_wrapped(tmp_path: Path, performance: Any) -> None:
    command = [sys.executable, "-I", "-B", "-m", performance.MODULE, "request", "--output", "out"]
    changed = performance.instrument_command(command, tmp_path / "report", "cprofile")
    assert changed[:3] == command[:3]
    assert changed[-5:] == command[-5:]
    for other in ([sys.executable, "-m", performance.MODULE],
                  [sys.executable, "-I", "-B", "-m", "other_module"], ["git", "status"]):
        assert performance.instrument_command(other, tmp_path / "report", "counters") == other


def test_original_pin_stream_and_path_reads_have_distinct_logical_counts(
    tmp_path: Path, performance: Any,
) -> None:
    path = tmp_path / "input"
    path.write_bytes(b"abcde")
    namespace: dict[str, Any] = {}
    exec(compile("""
from hashlib import sha256
def _pin(path):
    digest = sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(2), b''):
            digest.update(chunk)
    return digest.hexdigest()
def _freeze(path):
    return _pin(path), _pin(path), path.read_bytes()
""", "manufactured/research_precision_campaign.py", "exec"), namespace)
    probe = performance.Probe(tmp_path / "profile.json", "counters")
    probe.start()
    try:
        namespace["_freeze"](path)
    finally:
        probe.stop()
    report = json.loads((tmp_path / "profile.json").read_text())
    assert report["pin_sha256_update_calls"] == 6
    assert report["pin_sha256_update_logical_input_bytes"] == 10
    assert report["path_read_bytes_returned_logical_bytes"] == 5
    assert report["path_read_bytes_calls"] == 1
    assert report["functions"]["manufactured/research_precision_campaign.py:_pin"]["completed"] == 2
    assert report["pin_distinct_path_strings"] == 1


def test_cprofile_includes_original_function_costs(tmp_path: Path, performance: Any) -> None:
    report = tmp_path / "profile.json"
    command = [sys.executable, "-I", "-B", "-c", """
# space_nav.research_precision_campaign run_module: artificial launcher marker
def original_work():
    return sum(range(100))
original_work()
"""]
    subprocess.run(performance.instrument_command(command, report, "cprofile"), check=True)
    data = json.loads(report.read_text())
    assert data["complete"] is True
    assert any("original_work" in row["function"] for row in data["cprofile_top_200"])


def test_failed_process_keeps_stderr_resource_accounting_and_return_code(
    tmp_path: Path, performance: Any,
) -> None:
    command = [sys.executable, "-B", "-c", "import sys; print('first failure',file=sys.stderr); sys.exit(3)"]
    assert performance.supervise(command, tmp_path, dict(os.environ), 5.) == 3
    report = json.loads((tmp_path / "resources.json").read_text())
    assert report["returncode"] == 3 and report["termination"] is None
    assert "first failure" in (tmp_path / "stderr.txt").read_text()
    assert report["elapsed_s"] >= 0 and report["user_cpu_s"] >= 0


def test_timeout_keeps_incomplete_pytest_events_and_stderr(tmp_path: Path, performance: Any) -> None:
    command = [sys.executable, "-B", "-c", "import sys,time; print('started',file=sys.stderr,flush=True); time.sleep(20)"]
    assert performance.supervise(command, tmp_path, dict(os.environ), .15) != 0
    report = json.loads((tmp_path / "resources.json").read_text())
    assert report["termination"] == "diagnostic_wall_timeout"
    assert "started" in (tmp_path / "stderr.txt").read_text()


def test_proc_tree_reads_only_supplied_tree_and_separates_io_fields(
    tmp_path: Path, performance: Any,
) -> None:
    directory = tmp_path / "123"
    (directory / "task/123").mkdir(parents=True)
    (directory / "task/123/children").write_text("")
    (directory / "stat").write_text("123 (name with spaces) " + " ".join(["S"] + ["0"] * 18 + ["456"]))
    (directory / "status").write_text("Name:\ttest\nVmRSS:\t12 kB\n")
    (directory / "io").write_text("rchar: 100\nread_bytes: 8\nsyscr: 5\nsyscw: 2\n")
    sample = performance.proc_tree(123, tmp_path)
    assert sample[(123, "456")] == {"rss_bytes": 12288,
                                    "io": {"rchar": 100, "read_bytes": 8, "syscr": 5, "syscw": 2}}
    assert performance.proc_tree(999, tmp_path) == {}


def test_pilot_rejects_skips_and_missing_summary_even_with_zero_pytest_exit(
    tmp_path: Path, performance: Any,
) -> None:
    assert performance.assess_pilot(tmp_path, ["test_positive"])['success'] is False
    (tmp_path / "pytest").mkdir()
    summary = {"complete": True, "selected": ["test_positive"], "incomplete": [],
               "collection_errors": [], "reports": {"test_positive": {
                   "setup": "passed", "call": "passed", "teardown": "passed"}}}
    (tmp_path / "pytest/summary.json").write_text(json.dumps(summary))
    (tmp_path / "junit.xml").write_text('<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"/></testsuites>')
    assert performance.assess_pilot(tmp_path, ["test_positive"])["success"] is True
    summary["reports"]["test_positive"]["call"] = "skipped"
    (tmp_path / "pytest/summary.json").write_text(json.dumps(summary))
    assert performance.assess_pilot(tmp_path, ["test_positive"])["success"] is False


def test_interrupt_during_proc_sampling_reaps_only_owned_process_group(
    tmp_path: Path, performance: Any, monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = performance.proc_tree
    interrupted = False

    def sample(pid: int) -> Any:
        nonlocal interrupted
        if not interrupted:
            interrupted = True
            raise KeyboardInterrupt
        return original(pid)

    monkeypatch.setattr(performance, "proc_tree", sample)
    command = [sys.executable, "-B", "-c", "import time; time.sleep(20)"]
    assert performance.supervise(command, tmp_path, dict(os.environ), 5.) != 0
    result = json.loads((tmp_path / "resources.json").read_text())
    assert result["complete"] is True and result["termination"] == "interrupted"


def test_subprocess_timeout_is_recorded_and_propagated(
    tmp_path: Path, performance: Any, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(subprocess, "Popen", performance.ORIGINAL_POPEN)
    performance.install_child_observer(tmp_path, "counters")
    with pytest.raises(subprocess.TimeoutExpired):
        subprocess.run([sys.executable, "-B", "-c", "import time; time.sleep(20)"],
                       capture_output=True, timeout=.1, check=False)
    reports = [json.loads(path.read_text()) for path in tmp_path.glob('subprocess-*.json')]
    assert len(reports) == 1
    assert reports[0]["timeout_observed"] is True
    assert reports[0]["returncode"] < 0 and reports[0]["complete"] is True


def test_focused_collection_rejects_omitted_module_and_duplicate_or_failed_nodes(
    tmp_path: Path, performance: Any,
) -> None:
    (tmp_path / "pytest").mkdir()
    path = tmp_path / "pytest/events.jsonl"
    modules = ["tests/test_a.py", "tests/test_b.py"]
    expected = ["tests/test_a.py::test_one", "tests/test_b.py::test_two"]
    path.write_text(json.dumps({"event": "collection", "nodeids": expected}) + "\n")
    assert performance.collection_inventory(tmp_path, modules) == expected
    for nodes in [expected[:1], expected + expected[:1], ["tests/test_other.py::test_extra"]]:
        path.write_text(json.dumps({"event": "collection", "nodeids": nodes}) + "\n")
        with pytest.raises(ValueError):
            performance.collection_inventory(tmp_path, modules)
    path.write_text(json.dumps({"event": "collection", "nodeids": expected}) + "\n" +
                    json.dumps({"event": "collect", "outcome": "failed"}) + "\n")
    with pytest.raises(ValueError):
        performance.collection_inventory(tmp_path, modules)


def test_workflow_bootstrap_is_limited_and_environment_shared() -> None:
    workflow = (SCRIPTS.parent / ".github/workflows/ci-performance.yml").read_text()
    assert "branches: [fix/ci-performance]" in workflow
    push = workflow.split("  push:\n", 1)[1].split("  workflow_dispatch:", 1)[0]
    assert "    paths:\n" in push
    assert "scripts/ci_*.py" in push
    assert "docs/" not in push and "CURRENT_STATE.md" not in push
    assert "workflow_dispatch:" in workflow and "pull_request:" not in workflow
    assert "contents: read" in workflow and "cancel-in-progress: false" in workflow
    assert workflow.count("uses: conda-incubator/setup-miniconda@") == 1
    assert "for variant in before after" in workflow
    assert "cmp \"$BEFORE/environment.yml\" \"$AFTER/environment.yml\"" in workflow
    assert 'cmp "$GITHUB_WORKSPACE/environment.yml" "$AFTER/environment.yml"' in workflow
    assert "environment-file: ${{ steps.ci_environment.outputs.environment_file }}\n" in workflow
    assert "environment-file: ${{ runner.temp }}" not in workflow
    assert 'scripts/ci_environment.py stage' in workflow
    assert '--output "$RUNNER_TEMP/ariadna-ci-environment/environment.yml"' in workflow
    assert workflow.index("id: ci_environment") < workflow.index("id: scientific_environment")
    assert workflow.index("id: scientific_environment") < workflow.index("id: environment_verified")
    assert workflow.index("id: environment_verified") < workflow.index("id: collection_comparison")
    assert "conda-version: '26.11.0'" in workflow and "auto-update-conda: false" in workflow
    assert "id: scientific_environment" in workflow
    verified = ("if: ${{ always() && steps.scientific_environment.outcome == 'success' "
                "&& steps.environment_verified.outcome == 'success' }}")
    assert workflow.count(verified) == 2
    assert "if: always()" in workflow and "fetch-depth: 0" in workflow
    assert "sudo apt-get install -y strace" in workflow
    normal = (SCRIPTS.parent / ".github/workflows/ci.yml").read_text()
    sanitizers = []
    for current, expected_setups in ((workflow, 1), (normal, 2)):
        setups = current.split("uses: conda-incubator/setup-miniconda@")[1:]
        assert len(setups) == expected_setups
        for setup in setups:
            block = setup.split("\n      - ", 1)[0]
            assert "\n        env:\n" in block
            assert block.index("\n        env:") < block.index("\n        with:")
            environment = block.split("\n        env:\n", 1)[1].split("\n        with:", 1)[0]
            assert environment.splitlines().count("          CONDA_ENVIRONMENT_SPECIFIER: explicit") == 1
            assert "miniconda-version: latest\n" in block
            assert "miniforge-" not in block and "mamba-version:" not in block
            assert "use-mamba: false\n" in block
            assert "conda-version: '26.11.0'\n" in block
            assert "auto-update-conda: false\n" in block
            assert "channels: conda-forge\n" in block
            assert "conda-remove-defaults: true\n" in block
        sanitizers.extend(block for block in current.split("      - ")
                          if block.startswith("name: Sanitize "))
    assert len(sanitizers) == 4
    for block in sanitizers:
        # A failed environment can leave an activation command in the login
        # profile. Preserve failure evidence with the host's available Python.
        assert "shell: bash --noprofile --norc -e -o pipefail {0}\n" in block
        assert "run: python3 " in block and " sanitize --output " in block
        assert ("if: always()\n" in block
                or "if: ${{ always() && inputs.verify_make_check }}\n" in block)


def test_runner_paths_are_initialized_in_steps_before_first_use() -> None:
    workflow = (SCRIPTS.parent / ".github/workflows/ci-performance.yml").read_text()
    before_steps, steps = workflow.split("    steps:\n", 1)
    assert "runner.temp" not in before_steps
    assert "Initialize isolated diagnostic paths on this runner" in steps
    for name, suffix in (("RESULTS", ""), ("BEFORE", "-before"), ("AFTER", "-after")):
        assignment = f'echo "{name}=$RUNNER_TEMP/ariadna-ci-performance{suffix}" >> "$GITHUB_ENV"'
        assert assignment in steps
        assert steps.index(assignment) < steps.index('mkdir -p "$RESULTS"')
    assert "ci_performance.py\" focused" in workflow
    assert "--output \"$RESULTS/candidate-focused\"" in workflow


def _paired_inventories() -> dict[str, list[str]]:
    portable = ["tests/test_science.py::test_first", "tests/test_science.py::test_second",
                "tests/test_archive.py::test_first", "tests/test_archive.py::test_second"]
    live = ["tests/test_live.py::test_first", "tests/test_live.py::test_second"]
    return {"all": portable + live, "portable": portable, "live": live, "archive": portable[-2:]}


def _write_inventories(directory: Path, inventories: dict[str, list[str]]) -> None:
    directory.mkdir()
    for name, nodes in inventories.items():
        (directory / f"{name}.after").write_text("\n".join(nodes) + ("\n" if nodes else ""))


def test_paired_collections_accept_only_five_infrastructure_modules_with_original_order(
    tmp_path: Path, performance: Any,
) -> None:
    before, after = tmp_path / "before", tmp_path / "after"
    baseline, candidate = _paired_inventories(), _paired_inventories()
    modules = ("tests/test_ci_observability.py", "tests/test_ci_performance.py",
               "tests/test_ci_performance_scaling.py", "tests/test_immutable_test_template.py",
               "tests/test_precision_test_checkout.py")
    additions = [module + "::test_added" for module in modules]
    for lane in ("all", "portable"):
        candidate[lane][1:1] = additions
    _write_inventories(before, baseline)
    _write_inventories(after, candidate)
    output = tmp_path / "comparison.json"
    assert performance.compare_collections(before, after, output) == 0
    report = json.loads(output.read_text())
    assert report["success"] and all(report["checks"].values())
    assert report["allowed_added_modules"] == list(modules)
    assert report["comparison"]["portable"]["added"] == sorted(additions)
    assert report["comparison"]["live"]["identical"] and report["comparison"]["archive"]["identical"]
    assert all(value["sha256"] for files in report["inputs"].values() for value in files.values())


@pytest.mark.parametrize("variant", ["before", "after"])
@pytest.mark.parametrize("name", ["all", "portable", "live", "archive"])
def test_paired_collections_refuse_missing_inventory_with_json_evidence(
    tmp_path: Path, performance: Any, variant: str, name: str,
) -> None:
    before, after = tmp_path / "before", tmp_path / "after"
    for directory in (before, after):
        _write_inventories(directory, _paired_inventories())
    (tmp_path / variant / f"{name}.after").unlink()
    output = tmp_path / "comparison.json"
    assert performance.compare_collections(before, after, output) == 1
    report = json.loads(output.read_text())
    assert report["success"] is False
    assert report["checks"]["valid_partitions"] is False
    assert f"{variant}.{name}" in report["read_errors"]


@pytest.mark.parametrize("variant", ["before", "after"])
@pytest.mark.parametrize("name", ["all", "portable", "live", "archive"])
def test_paired_collections_refuse_duplicate_nodes_in_either_revision(
    tmp_path: Path, performance: Any, variant: str, name: str,
) -> None:
    for side in ("before", "after"):
        inventories = _paired_inventories()
        if side == variant:
            inventories[name].append(inventories[name][0])
        _write_inventories(tmp_path / side, inventories)
    output = tmp_path / "comparison.json"
    assert performance.compare_collections(tmp_path / "before", tmp_path / "after", output) == 1
    report = json.loads(output.read_text())
    assert report["checks"]["valid_partitions"] is False
    assert report["partitions"][variant]["errors"][f"duplicates_{name}"]


@pytest.mark.parametrize("name", ["all", "portable", "live", "archive"])
def test_paired_collections_refuse_reordered_original_nodes(
    tmp_path: Path, performance: Any, name: str,
) -> None:
    candidate = _paired_inventories()
    candidate[name].reverse()
    _write_inventories(tmp_path / "before", _paired_inventories())
    _write_inventories(tmp_path / "after", candidate)
    output = tmp_path / "comparison.json"
    assert performance.compare_collections(tmp_path / "before", tmp_path / "after", output) == 1
    report = json.loads(output.read_text())
    assert report["checks"]["valid_partitions"] is True
    assert report["comparison"][name]["original_order_preserved"] is False


@pytest.mark.parametrize("change", ["omission", "move", "science", "lookalike", "live", "archive"])
def test_paired_collections_refuse_coverage_changes_even_with_valid_partitions(
    tmp_path: Path, performance: Any, change: str,
) -> None:
    candidate = _paired_inventories()
    original = candidate["portable"][0]
    added = "tests/test_ci_performance.py::test_added"
    if change == "omission":
        candidate["all"].remove(original)
        candidate["portable"].remove(original)
    elif change == "move":
        candidate["portable"].remove(original)
        candidate["live"].append(original)
    else:
        if change == "science":
            added = "tests/test_science.py::test_added"
        elif change == "lookalike":
            added = "tests/test_ci_performance.py_extra::test_added"
        candidate["all"].append(added)
        candidate["live" if change == "live" else "portable"].append(added)
        if change == "archive":
            candidate["archive"].append(added)
    _write_inventories(tmp_path / "before", _paired_inventories())
    _write_inventories(tmp_path / "after", candidate)
    output = tmp_path / "comparison.json"
    assert performance.compare_collections(tmp_path / "before", tmp_path / "after", output) == 1
    report = json.loads(output.read_text())
    assert report["success"] is False and report["checks"]["valid_partitions"] is True
    if change == "omission":
        assert report["comparison"]["all"]["omitted"] == [original]
    elif change == "move":
        assert report["moved_nodes"][original] == {"before": "portable", "after": "live"}
    elif change in {"science", "lookalike"}:
        assert report["unexpected_additions"] == [added]
    else:
        assert report["checks"][f"{change}_inventory_identical"] is False


@pytest.mark.parametrize("change", ["omitted_lane_node", "overlap", "extra_lane_node", "archive_in_live", "empty", "blank"])
def test_paired_collections_refuse_invalid_partition(
    tmp_path: Path, performance: Any, change: str,
) -> None:
    candidate = _paired_inventories()
    if change == "omitted_lane_node":
        candidate["portable"].pop(0)
    elif change == "overlap":
        candidate["live"].append(candidate["portable"][0])
    elif change == "extra_lane_node":
        candidate["portable"].append("tests/test_science.py::test_not_in_all")
    elif change == "archive_in_live":
        candidate["archive"] = candidate["live"][:1]
    elif change == "empty":
        candidate["archive"] = []
    else:
        candidate["all"].append("")
    _write_inventories(tmp_path / "before", _paired_inventories())
    _write_inventories(tmp_path / "after", candidate)
    output = tmp_path / "comparison.json"
    assert performance.compare_collections(tmp_path / "before", tmp_path / "after", output) == 1
    assert json.loads(output.read_text())["checks"]["valid_partitions"] is False


def test_compare_collections_cli_accepts_identical_inventories_and_refuses_missing_inputs(tmp_path: Path) -> None:
    for side in ("before", "after"):
        _write_inventories(tmp_path / side, _paired_inventories())
    output = tmp_path / "comparison.json"
    command = [sys.executable, "-B", str(SCRIPTS / "ci_performance.py"), "compare-collections",
               "--before", str(tmp_path / "before"), "--after", str(tmp_path / "after"), "--output", str(output)]
    assert subprocess.run(command, capture_output=True, check=False).returncode == 0
    assert json.loads(output.read_text())["success"] is True
    (tmp_path / "before/all.after").unlink()
    assert subprocess.run(command, capture_output=True, check=False).returncode == 1
    assert json.loads(output.read_text())["success"] is False


def test_workflow_compares_genuine_collections_before_paired_timings() -> None:
    workflow = (SCRIPTS.parent / ".github/workflows/ci-performance.yml").read_text()
    assert workflow.count("9e74fa07831fad3b283495308df186c7b9173f86") == 2
    step = workflow.split("      - name: Collect both real partitions", 1)[1].split("      - name:", 1)[0]
    assert "id: collection_comparison" in step and "if:" not in step
    assert 'cd "$measured"' in step and "for variant in before after" in step
    assert step.index("uv pip install --no-deps --no-build-isolation --editable .") < step.index('ci_runner.py" collect')
    assert 'ci_runner.py" collect --output "$RESULTS/$variant/collections"' in step
    assert 'cmp "$RESULTS/resolved-conda-explicit.txt"' in step
    assert 'cmp "$RESULTS/before/collection-environment/conda-explicit.txt"' in step
    assert 'ci_performance.py" compare-collections' in step
    assert workflow.index("id: collection_comparison") < workflow.index("- name: Ordinary first/repeat")
    assert "if: ${{ success() && steps.collection_comparison.outcome == 'success' }}" in workflow
    verified = ("if: ${{ always() && steps.scientific_environment.outcome == 'success' "
                "&& steps.environment_verified.outcome == 'success' }}")
    assert workflow.count(verified) == 2
    assert workflow.count("if: always()") == 2
