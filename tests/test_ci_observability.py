"""Exercise passive reporting, first-failure visibility and fail-closed evidence."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
import importlib
import io
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from typing import Any
import xml.etree.ElementTree as ET

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def test_recorded_environment_stages_identical_bytes_outside_all_compared_checkouts(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    guard = importlib.import_module("ci_environment")
    workspace, runner_temp = tmp_path / "workspace", tmp_path / "runner-temp"
    workspace.mkdir()
    runner_temp.mkdir()
    source_bytes = (SCRIPTS.parent / "environment.yml").read_bytes()
    source_environments = []
    for name in ("before", "after"):
        root = runner_temp / name
        root.mkdir()
        source = root / "environment.yml"
        source.write_bytes(source_bytes)
        source_environments.append(source)
    output = runner_temp / "ci-environment/environment.yml"
    report, github_output = runner_temp / "stage.json", tmp_path / "github-output"
    monkeypatch.setenv("RUNNER_TEMP", str(runner_temp))
    arguments = ["stage", "--workspace", str(workspace), "--output", str(output),
                 "--report", str(report), "--github-output", str(github_output)]
    for source in source_environments:
        arguments.extend(["--source-environment", str(source)])
    assert guard.main(arguments) == 0
    result = json.loads(report.read_text())
    assert result["success"] is True and result["packages"] == 389
    assert result["lock_sha256"] == guard.LOCK_SHA256
    assert result["output_sha256"] == guard.LOCK_SHA256
    assert result["package_payload_hashes_recorded"] is False
    assert {item["sha256"] for item in result["source_environments"]} == {guard.SOURCE_SHA256}
    assert {name: item["version"] for name, item in result["direct_packages"].items()} == guard.DIRECT_PINS
    relative = result["environment_file"]
    assert not Path(relative).is_absolute() and relative.startswith("..")
    assert (workspace / relative).resolve() == output.resolve()
    assert github_output.read_text() == f"environment_file={relative}\n"
    assert output.read_bytes() == guard.DEFAULT_LOCK.read_bytes()
    assert all(source.read_bytes() == source_bytes for source in source_environments)
    verified = runner_temp / "verified.json"
    assert guard.main(["verify", "--source-environment", str(source_environments[0]),
                       "--actual", str(output), "--report", str(verified)]) == 0
    assert json.loads(verified.read_text())["raw_inventory_matches"] is True


@pytest.mark.parametrize("mutation", ["source", "lock", "inside-source", "outside-temp", "symlink"])
def test_recorded_environment_refuses_changed_inputs_or_unisolated_stage_without_action_output(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    guard = importlib.import_module("ci_environment")
    workspace, runner_temp = tmp_path / "workspace", tmp_path / "runner-temp"
    workspace.mkdir()
    runner_temp.mkdir()
    source, lock = workspace / "environment.yml", tmp_path / "reference.explicit"
    source.write_bytes((SCRIPTS.parent / "environment.yml").read_bytes())
    lock.write_bytes(guard.DEFAULT_LOCK.read_bytes())
    output = runner_temp / "ci-environment/environment.yml"
    if mutation == "source":
        source.write_bytes(source.read_bytes().replace(b"numpy=1.26.4", b"numpy=1.26.3"))
    elif mutation == "lock":
        lock.write_bytes(lock.read_bytes().replace(b"\n", b"\r\n"))
    elif mutation == "inside-source":
        output = workspace / "ci-environment/environment.yml"
    elif mutation == "outside-temp":
        output = tmp_path / "elsewhere/environment.yml"
    elif mutation == "symlink":
        escape = tmp_path / "elsewhere"
        escape.mkdir()
        (runner_temp / "ci-environment").symlink_to(escape, target_is_directory=True)
    report, github_output = runner_temp / "stage.json", tmp_path / "github-output"
    assert guard.main(["stage", "--source-environment", str(source), "--lock-file", str(lock),
                       "--output", str(output), "--workspace", str(workspace),
                       "--runner-temp", str(runner_temp), "--report", str(report),
                       "--github-output", str(github_output)]) == 1
    result = json.loads(report.read_text())
    assert result["success"] is False and result["error"]
    assert not github_output.exists() and not output.exists()


@pytest.mark.parametrize("mutation", ["platform", "marker", "foreign", "host", "channel",
                                     "http", "query", "fragment", "credentials", "duplicate"])
def test_recorded_environment_rejects_ambiguous_or_unapproved_explicit_records(
        monkeypatch: pytest.MonkeyPatch, mutation: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    guard = importlib.import_module("ci_environment")
    raw = guard.DEFAULT_LOCK.read_bytes()
    original = raw.split(b"\n")[5]
    replacements = {
        "platform": (b"# platform: linux-64", b"# platform: osx-arm64"),
        "marker": (b"@EXPLICIT\n", b"@EXPLICIT\n@EXPLICIT\n"),
        "foreign": (b"/linux-64/", b"/osx-arm64/"),
        "host": (b"conda.anaconda.org", b"other.example.invalid"),
        "channel": (b"/conda-forge/", b"/unapproved/"),
        "http": (b"https://", b"http://"),
        "query": (original, original + b"?token=forbidden"),
        "fragment": (original, original + b"#unrecorded-hash"),
        "credentials": (b"https://conda.anaconda.org", b"https://user:pass@conda.anaconda.org"),
        "duplicate": (original, original + b"\n" + original),
    }
    with pytest.raises(ValueError):
        guard.inspect_explicit(raw.replace(*replacements[mutation], 1))


@pytest.mark.parametrize("mutation", ["extra-package", "missing-package", "version", "header", "newlines"])
def test_recorded_environment_keeps_mismatched_actual_inventory_and_original_failure_receipt(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    guard = importlib.import_module("ci_environment")
    raw = guard.DEFAULT_LOCK.read_bytes()
    original = raw.split(b"\n")[5]
    changed = {
        "extra-package": raw + b"https://conda.anaconda.org/conda-forge/noarch/extra-1.0-build.conda\n",
        "missing-package": raw.replace(original + b"\n", b"", 1),
        "version": raw.replace(b"numpy-1.26.4-", b"numpy-1.26.3-", 1),
        "header": raw.replace(b"# created-by: conda 26.11.0", b"# created-by: conda 26.11.1"),
        "newlines": raw.replace(b"\n", b"\r\n"),
    }[mutation]
    actual, report = tmp_path / "actual.txt", tmp_path / "verification.json"
    actual.write_bytes(changed)
    arguments = ["verify", "--source-environment", str(SCRIPTS.parent / "environment.yml"),
                 "--actual", str(actual), "--report", str(report)]
    assert guard.main(arguments) == 1
    result = json.loads(report.read_text())
    assert result["success"] is False and result["raw_inventory_matches"] is False
    assert result["actual_sha256"] == guard.sha256(changed)
    assert result["lock_sha256"] == guard.LOCK_SHA256 and actual.read_bytes() == changed
    failure_receipt = report.read_bytes()
    actual.write_bytes(raw)
    assert guard.main(arguments) == 1
    assert report.read_bytes() == failure_receipt


@pytest.mark.parametrize("operation,unsafe", [("stage", "report"), ("verify", "report"),
                                              ("stage", "github-output")])
def test_recorded_environment_never_writes_unsafe_reports_or_action_outputs_inside_sources(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str, unsafe: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    guard = importlib.import_module("ci_environment")
    workspace, runner_temp = tmp_path / "workspace", tmp_path / "runner-temp"
    workspace.mkdir()
    runner_temp.mkdir()
    source = workspace / "environment.yml"
    source.write_bytes((SCRIPTS.parent / "environment.yml").read_bytes())
    actual = runner_temp / "actual.txt"
    actual.write_bytes(guard.DEFAULT_LOCK.read_bytes())
    report = workspace / "forbidden-report.json" if unsafe == "report" else runner_temp / "report.json"
    github_output = source if unsafe == "github-output" else runner_temp / "github-output"
    arguments = [operation, "--source-environment", str(source), "--report", str(report),
                 "--workspace", str(workspace)]
    output = runner_temp / "environment/environment.yml"
    if operation == "stage":
        arguments.extend(["--output", str(output), "--runner-temp", str(runner_temp),
                          "--github-output", str(github_output)])
    else:
        arguments.extend(["--actual", str(actual)])
    before = {path.relative_to(workspace): path.read_bytes()
              for path in workspace.rglob("*") if path.is_file()}
    assert guard.main(arguments) == 1
    assert {path.relative_to(workspace): path.read_bytes()
            for path in workspace.rglob("*") if path.is_file()} == before
    assert not output.exists() and not report.exists()


@pytest.mark.parametrize("operation", ["stage", "verify"])
def test_recorded_environment_uses_the_authenticated_lock_bytes_when_the_file_changes_later(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    guard = importlib.import_module("ci_environment")
    workspace, runner_temp = tmp_path / "workspace", tmp_path / "runner-temp"
    workspace.mkdir()
    runner_temp.mkdir()
    source = workspace / "environment.yml"
    source.write_bytes((SCRIPTS.parent / "environment.yml").read_bytes())
    lock, actual = runner_temp / "lock.txt", runner_temp / "actual.txt"
    reference = guard.DEFAULT_LOCK.read_bytes()
    changed = reference.replace(b"numpy-1.26.4-", b"numpy-1.26.3-", 1)
    lock.write_bytes(reference)
    actual.write_bytes(changed)
    authenticate = guard.validate_reference

    def replace_after_authentication(lock_file: Path, sources: list[Path]) -> tuple[dict[str, Any], bytes]:
        validated = authenticate(lock_file, sources)
        lock_file.write_bytes(changed)
        return validated

    monkeypatch.setattr(guard, "validate_reference", replace_after_authentication)
    report = runner_temp / "report.json"
    arguments = [operation, "--source-environment", str(source), "--lock-file", str(lock),
                 "--workspace", str(workspace), "--report", str(report)]
    if operation == "stage":
        output = runner_temp / "staged/environment.yml"
        arguments.extend(["--output", str(output), "--runner-temp", str(runner_temp),
                          "--github-output", str(runner_temp / "github-output")])
        assert guard.main(arguments) == 0
        assert output.read_bytes() == reference
        assert json.loads(report.read_text())["output_sha256"] == guard.LOCK_SHA256
    else:
        arguments.extend(["--actual", str(actual)])
        assert guard.main(arguments) == 1
        assert json.loads(report.read_text())["raw_inventory_matches"] is False


def plugin_environment(output: Path) -> dict[str, str]:
    env = dict(os.environ)
    env.update(PYTHONPATH=str(SCRIPTS), ARIADNA_CI_REPORT_DIR=str(output), PYTHONUNBUFFERED="1")
    return env


def project(root: Path, source: str) -> None:
    root.mkdir(exist_ok=True)
    (root / "pytest.ini").write_text("[pytest]\n")
    (root / "test_example.py").write_text(source)


def invoke(root: Path, output: Path, *options: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "pytest", "-p", "ci_report", "-q", *options],
                          cwd=root, env=plugin_environment(output), capture_output=True,
                          text=True, check=False)


def test_reporting_preserves_actual_order_selection_outcomes(tmp_path: Path) -> None:
    root = tmp_path / "project"
    project(root, """import pytest
@pytest.mark.parametrize('value', [3, 1, 2])
def test_values(value): assert value > 0
@pytest.mark.skip(reason='declared artificial historical check')
def test_explicit_skip(): pass
""")
    plain = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"],
                           cwd=root, capture_output=True, text=True, check=True)
    result = invoke(root, tmp_path / "report")
    assert result.returncode == 0
    summary = json.loads((tmp_path / "report/summary.json").read_text())
    assert summary["selected"] == [line for line in plain.stdout.splitlines() if "::" in line]
    assert summary["complete"] is True
    assert [phases.get("call") for phases in summary["reports"].values()].count("passed") == 3
    events = [json.loads(line) for line in (tmp_path / "report/events.jsonl").read_text().splitlines()]
    assert [event["nodeid"] for event in events if event["event"] == "start"] == summary["selected"]
    assert any("declared artificial historical check" in event.get("skip_reason", "")
               for event in events)


@pytest.mark.parametrize("omit_archive", [False, True])
def test_actual_collections_preserve_archive_selection_and_reject_an_omitted_node(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, omit_archive: bool) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    root, output = tmp_path / "project", tmp_path / "reports"
    project(root, """import pytest
@pytest.mark.parametrize('value', [3, 1])
def test_portable(value): pass
@pytest.mark.live
def test_live(): pass
@pytest.mark.archive
def test_archive(): pass
""")
    (root / "pytest.ini").write_text("[pytest]\nmarkers =\n live: live lane\n archive: historical lane\n")
    (root / "conftest.py").write_text("""import pytest
def pytest_addoption(parser):
    parser.addoption('--offline', action='store_true')
    parser.addoption('--run-archive', action='store_true')
def pytest_collection_modifyitems(config, items):
    kept, excluded = [], []
    for item in items:
        archive = item.get_closest_marker('archive')
        if archive and not config.getoption('--run-archive'):
            item.add_marker(pytest.mark.skip(reason='artificial historical environment'))
        if config.getoption('--offline') and (item.get_closest_marker('live')
""" + f"                                               or ({omit_archive!r} and archive)):\n" + """            excluded.append(item)
        else:
            kept.append(item)
    if excluded:
        config.hook.pytest_deselected(items=excluded)
        items[:] = kept
""")
    output.mkdir()
    monkeypatch.chdir(root)
    assert runner.collect(output, "after") == int(omit_archive)
    prefix = "test_example.py::test_"
    all_nodes = [prefix + name for name in ("portable[3]", "portable[1]", "live", "archive")]
    assert (output / "all.after").read_text().splitlines() == all_nodes
    assert (output / "live.after").read_text().splitlines() == [prefix + "live"]
    assert (output / "archive.after").read_text().splitlines() == [prefix + "archive"]
    expected_portable = [all_nodes[0], all_nodes[1], *([] if omit_archive else [all_nodes[3]])]
    assert (output / "portable.after").read_text().splitlines() == expected_portable
    validation = json.loads((output / "collections.after.json").read_text())
    assert validation["success"] is (not omit_archive)
    assert validation["errors"] == ({"omitted_nodes": [prefix + "archive"]} if omit_archive else {})
    for name, options in {"all": [], **runner.LANES}.items():
        result = json.loads((output / f"collect-{name}.after.result.json").read_text())
        assert result["command"] == [sys.executable, "-m", "pytest", "-p", "ci_report",
                                     "--collect-only", "-q", *options]
        assert (output / f"collect-{name}.after/nodeids.txt").read_text() == (output / f"{name}.after").read_text()
    if not omit_archive:
        monkeypatch.setattr(runner, "snapshot", lambda: {"head": "artificial-fixed", "files": {}})
        assert runner.lane_run(output, "portable") == 0
        assert json.loads((output / "collections.pre-lane.json").read_text()) == validation
        result = json.loads((output / "result.json").read_text())
        assert result["success"] is True and result["checks"]["collection_partition"] is True
        assert result["collections"] == validation and result["tests"] == len(expected_portable)
        summary = json.loads((output / "pytest/summary.json").read_text())
        assert summary["selected"] == expected_portable
        assert summary["reports"][prefix + "archive"]["setup"] == "skipped"


@pytest.mark.parametrize("mutation", ["missing", "omitted", "overlap"])
def test_standalone_lane_refuses_invalid_partition_before_starting_any_tests(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    portable, live, archive = (f"test_fixture.py::test_{name}" for name in ("portable", "live", "archive"))
    inventories = {"all": [portable, live, archive], "portable": [portable, archive],
                   "live": [live], "archive": [archive]}
    if mutation == "omitted":
        inventories["portable"].remove(archive)
    elif mutation == "overlap":
        inventories["live"].append(portable)
    for name, nodes in inventories.items():
        if mutation != "missing" or name != "all":
            (tmp_path / f"{name}.after").write_text("\n".join(nodes) + "\n")

    def unexpected_execution(*args: Any, **kwargs: Any) -> Any:
        pytest.fail("invalid partition must fail before snapshot or pytest execution")

    monkeypatch.setattr(runner, "snapshot", unexpected_execution)
    monkeypatch.setattr(runner, "run", unexpected_execution)
    assert runner.lane_run(tmp_path, "portable") == 1
    validation = json.loads((tmp_path / "collections.pre-lane.json").read_text())
    assert validation["success"] is False and validation["errors"]
    result = json.loads((tmp_path / "result.json").read_text())
    assert result["success"] is False and result["tests_started"] is False
    assert result["checks"]["collection_partition"] is False and result["collections"] == validation
    assert not (tmp_path / "pytest").exists()


@pytest.mark.parametrize("inventory,mutation,error", [
    ("all", "missing", "missing_all"),
    ("portable", "missing", "missing_portable"),
    ("live", "missing", "missing_live"),
    ("archive", "missing", "missing_archive"),
    ("all", "empty", "empty_all"),
    ("portable", "empty", "empty_portable"),
    ("live", "empty", "empty_live"),
    ("archive", "empty", "empty_archive"),
    ("all", "duplicate", "duplicates_all"),
    ("portable", "duplicate", "duplicates_portable"),
    ("live", "duplicate", "duplicates_live"),
    ("archive", "duplicate", "duplicates_archive"),
    ("live", "overlap", "overlapping_lanes"),
    ("portable", "omit", "omitted_nodes"),
    ("portable", "extra", "extra_nodes"),
    ("archive", "extra", "extra_archive_nodes"),
    ("all", "blank", "blank_all"),
])
def test_collection_validation_rejects_incomplete_or_ambiguous_inventories(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
        inventory: str, mutation: str, error: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    portable, live, archive = (f"test_fixture.py::test_{name}" for name in ("portable", "live", "archive"))
    inventories = {"all": [portable, live, archive], "portable": [portable, archive],
                   "live": [live], "archive": [archive]}
    nodes = inventories[inventory]
    if mutation == "empty":
        nodes.clear()
    elif mutation == "duplicate":
        nodes.append(nodes[0])
    elif mutation == "overlap":
        nodes.append(portable)
    elif mutation == "omit":
        nodes.remove(archive)
    elif mutation == "extra":
        nodes.append("test_fixture.py::test_not_collected")
    elif mutation == "blank":
        nodes.append("")
    for name, values in inventories.items():
        if name != inventory or mutation != "missing":
            (tmp_path / f"{name}.after").write_text("\n".join(values) + ("\n" if values else ""))
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    result = runner.validate_collections(tmp_path, "after")
    assert result["success"] is False and error in result["errors"]
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == before


def test_failed_collection_keeps_all_reports_without_validating_partial_inventories(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    labels = []

    def failed_collect(command: list[str], output: Path, label: str, env: dict[str, str],
                       *, quiet_collection: bool) -> int:
        labels.append(label)
        report = Path(env["ARIADNA_CI_REPORT_DIR"])
        report.mkdir()
        (report / "nodeids.txt").write_text("test_fixture.py::test_preserved\n")
        return 7 if label == "collect-live.after" else 0

    def unexpected_validation(output: Path, suffix: str) -> dict[str, Any]:
        pytest.fail("failed collections must retain their own original failure")

    monkeypatch.setattr(runner, "run", failed_collect)
    monkeypatch.setattr(runner, "validate_collections", unexpected_validation)
    assert runner.collect(tmp_path, "after") == 1
    assert labels == [f"collect-{name}.after" for name in ("all", *runner.LANES)]
    assert all((tmp_path / f"{name}.after").is_file() for name in ("all", *runner.LANES))
    assert not (tmp_path / "collections.after.json").exists()


@pytest.mark.parametrize("missing", ["commit", "path", "historical-input"])
def test_history_checks_design_pin_fields_and_names_the_missing_git_object(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: str,
) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    monkeypatch.chdir(repo)
    (repo / "src").mkdir()
    revisions = []
    for name in ("original", "checkpoint"):
        (repo / f"src/{name}.py").write_text("# manufactured history operand\n")
        if name == "original":
            (repo / "src/legacy.py").write_text("# immutable historical input operand\n")
        subprocess.run(["git", "add", "src"], check=True)
        subprocess.run(["git", "-c", "user.name=CI", "-c", "user.email=ci@example.invalid",
                        "commit", "-qm", name], check=True)
        revisions.append(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip())
    designs = repo / "docs/adr/experiments"
    designs.mkdir(parents=True)
    (designs / "original.json").write_text(json.dumps({"source_sha256": {"src/original.py": "0" * 64}}))
    checkpoint = {"base_source_sha256": {"src/checkpoint.py": "0" * 64},
                  "source_sha256": {"src/not-the-declared-field.py": "0" * 64}}
    (designs / "checkpoint.json").write_text(json.dumps(checkpoint))
    history = {revisions[0]: ("original.json", "source_sha256"),
               revisions[1]: ("checkpoint.json", "base_source_sha256")}
    monkeypatch.setattr(runner, "HISTORY", history)
    historical_inputs = {revisions[0]: ("src/legacy.py",)}
    monkeypatch.setattr(runner, "HISTORICAL_INPUTS", historical_inputs)
    output = tmp_path / "evidence"
    runner.history(output)
    assert json.loads((output / "history.json").read_text()) == {
        revisions[0]: ["src/legacy.py", "src/original.py"], revisions[1]: ["src/checkpoint.py"]}
    if missing == "commit":
        unknown = "f" * 40
        history[unknown] = history.pop(revisions[1])
        required = unknown + "^{commit}"
    elif missing == "path":
        checkpoint["base_source_sha256"]["src/missing.py"] = "0" * 64
        (designs / "checkpoint.json").write_text(json.dumps(checkpoint))
        required = revisions[1] + ":src/missing.py"
    else:
        historical_inputs[revisions[0]] = ("src/missing-historical.py",)
        required = revisions[0] + ":src/missing-historical.py"
    with pytest.raises(RuntimeError, match=re.escape(required)) as caught:
        runner.history(output)
    assert "fetch-depth: 0" in str(caught.value)


@pytest.mark.parametrize("optional_present,missing_core,optional_code", [
    (False, False, 0), (True, False, 0), (True, False, 7), (False, True, 0),
])
def test_diagnostics_use_collected_optional_groups_and_remain_incomplete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    optional_present: bool, missing_core: bool, optional_code: int,
) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    nodes = runner.DIAGNOSTICS[int(missing_core):]
    optional_nodes = {target: [target + "[second]", target + "[first]"]
                      for target in runner.OPTIONAL_DIAGNOSTICS} if optional_present else {}
    nodes = [*nodes, *(node for matches in optional_nodes.values() for node in matches)]
    commands: list[list[str]] = []

    def fake_collect(output: Path, suffix: str) -> int:
        for lane in runner.LANES:
            (output / f"{lane}.{suffix}").write_text("\n".join(nodes) + "\n")
        return 0

    def fake_snapshot() -> dict[str, str]:
        return {"head": "unchanged"}

    def fake_run(command: list[str], output: Path, label: str, env: dict[str, str]) -> int:
        commands.append(command)
        return optional_code if command[-1] in optional_nodes.get(runner.OPTIONAL_DIAGNOSTICS[0], []) else 0

    monkeypatch.setattr(runner, "collect", fake_collect)
    monkeypatch.setattr(runner, "snapshot", fake_snapshot)
    monkeypatch.setattr(runner, "run", fake_run)
    assert runner.diagnose(tmp_path, "portable") == 1
    result = json.loads((tmp_path / "result.json").read_text())
    assert result["mode"] == "diagnostic-only" and result["complete"] is False
    assert result["any_failure"] is (missing_core or optional_code != 0)
    assert [entry["target"] for entry in result["targets"]] == [
        *runner.DIAGNOSTICS, *runner.OPTIONAL_DIAGNOSTICS]
    for entry in result["targets"]:
        target = entry["target"]
        expected = [node for node in nodes if node == target or node.startswith(target + "[")]
        assert entry["status"] == ("executed" if expected else "absent")
        assert entry["optional"] is (target in runner.OPTIONAL_DIAGNOSTICS)
        if expected:
            assert entry["nodeids"] == expected
        else:
            assert entry["error"] == "target absent from collection"
    assert [command[command.index("-rA") + 1:] for command in commands] == [
        entry["nodeids"] for entry in result["targets"] if entry["status"] == "executed"]


@pytest.mark.parametrize("phase", ["call", "setup"])
def test_first_traceback_is_flushed_while_later_test_still_runs(tmp_path: Path, phase: str) -> None:
    root, output = tmp_path / "project", tmp_path / "report"
    fixture = "@pytest.fixture\ndef broken(): raise RuntimeError('first-setup-failure')\n"
    first = ("def test_first(broken): pass\n" if phase == "setup" else
             "def test_first(): raise RuntimeError('first-call-failure')\n")
    release = tmp_path / "release"
    project(root, "import pytest, time\nfrom pathlib import Path\n" + fixture + first +
            "def test_later():\n deadline=time.monotonic()+10\n"
            f" while not Path({str(release)!r}).exists():\n"
            "  assert time.monotonic()<deadline\n  time.sleep(0.01)\n")
    with (tmp_path / "console").open("w") as console:
        process = subprocess.Popen([sys.executable, "-m", "pytest", "-p", "ci_report", "-q"],
                                   cwd=root, env=plugin_environment(output), stdout=console,
                                   stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 8
            started_later = False
            while time.monotonic() < deadline:
                events = (output / "events.jsonl").read_text() if (output / "events.jsonl").exists() else ""
                started_later = "CI start: test_example.py::test_later" in (tmp_path / "console").read_text()
                if f"first-{phase}-failure" in events and started_later:
                    break
                time.sleep(0.01)
            assert started_later, (tmp_path / "console").read_text()
            assert process.poll() is None
            assert f"first-{phase}-failure" in (tmp_path / "console").read_text()
            assert f'"phase": "{phase}"' in events
        finally:
            release.touch()
            process.wait(timeout=15)
    assert process.returncode == 1


@pytest.mark.parametrize("source,event", [
    ("raise RuntimeError('first-collection-failure')\n", "collect"),
    ("def test_interrupted(): raise KeyboardInterrupt\ndef test_unreached(): pass\n", "start"),
])
def test_collection_and_interruptions_remain_incomplete(tmp_path: Path, source: str, event: str) -> None:
    root, output = tmp_path / "project", tmp_path / "report"
    project(root, source)
    result = invoke(root, output)
    assert result.returncode != 0
    summary = json.loads((output / "summary.json").read_text())
    assert summary["complete"] is False
    assert f'"event": "{event}"' in (output / "events.jsonl").read_text()
    if event == "collect":
        assert "first-collection-failure" in result.stdout


def test_missing_empty_incomplete_and_changed_reports_cannot_pass(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    output = tmp_path / "reports"
    output.mkdir()
    with pytest.raises(FileNotFoundError):
        runner.validate_reports(output, "portable")
    (output / "pytest").mkdir()
    summary: dict[str, Any] = {
        "exitstatus": 0, "selected": ["test_x.py::test_pass"], "complete": True,
        "reports": {"test_x.py::test_pass": {"setup": "passed", "call": "passed", "teardown": "passed"}},
    }
    (output / "pytest/summary.json").write_text(json.dumps(summary))
    (output / "pytest.result.json").write_text('{"returncode": 0, "elapsed_s": 1}')
    (output / "snapshot.before.json").write_text('{"head": "measured", "files": {}}')
    (output / "snapshot.after.json").write_text('{"head": "measured", "files": {}}')
    (output / "portable.after").write_text("test_x.py::test_pass\n")
    (output / "live.after").write_text("test_x.py::test_live\n")
    (output / "all.after").write_text("test_x.py::test_pass\ntest_x.py::test_live\n")
    (output / "archive.after").write_text("test_x.py::test_pass\n")
    (output / "junit.xml").write_text('<testsuites><testsuite><testcase name="test_pass"/></testsuite></testsuites>')
    assert runner.validate_reports(output, "portable")["success"] is True
    (output / "all.after").write_text("test_x.py::test_pass\ntest_x.py::test_live\ntest_x.py::test_omitted\n")
    incomplete_partition = runner.validate_reports(output, "portable")
    assert incomplete_partition["success"] is False
    assert incomplete_partition["checks"]["collection_partition"] is False
    assert incomplete_partition["collections"]["errors"] == {"omitted_nodes": ["test_x.py::test_omitted"]}
    (output / "all.after").write_text("test_x.py::test_pass\ntest_x.py::test_live\n")
    for changed in ({"complete": False}, {"selected": []}, {"exitstatus": 2}):
        (output / "pytest/summary.json").write_text(json.dumps(summary | changed))
        assert runner.validate_reports(output, "portable")["success"] is False
    (output / "pytest/summary.json").write_text(json.dumps(summary))
    (output / "snapshot.after.json").write_text('{"head": "changed", "files": {}}')
    assert runner.validate_reports(output, "portable")["success"] is False
    (output / "junit.xml").unlink()
    with pytest.raises(FileNotFoundError):
        runner.validate_reports(output, "portable")


def test_stream_runner_preserves_exit_code_and_separate_pipes(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    code = runner.run([sys.executable, "-c", "import sys; print('out'); print('err', file=sys.stderr); sys.exit(7)"],
                      tmp_path, "probe")
    assert code == 7
    assert (tmp_path / "probe.stdout").read_text() == "out\n"
    assert (tmp_path / "probe.stderr").read_text() == "err\n"
    assert json.loads((tmp_path / "probe.result.json").read_text())["returncode"] == 7


def test_resource_accounting_measures_reaped_child_and_grandchild_cpu(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    child = "import time\nstart=time.process_time()\nwhile time.process_time()-start<.03: pass\n"
    code = ("import json,resource,subprocess,sys,time\n"
            "start=time.process_time()\nwhile time.process_time()-start<.04: pass\n"
            f"subprocess.run([sys.executable,'-c',{child!r}],check=True)\n"
            "own=resource.getrusage(resource.RUSAGE_SELF)\n"
            "children=resource.getrusage(resource.RUSAGE_CHILDREN)\n"
            "print(json.dumps({'cpu_s':own.ru_utime+own.ru_stime+children.ru_utime+children.ru_stime}))\n"
            "raise SystemExit(7)\n")
    assert runner.run([sys.executable, "-c", code], tmp_path, "resource-probe") == 7
    measured = json.loads((tmp_path / "resource-probe.result.json").read_text())
    child_cpu = json.loads((tmp_path / "resource-probe.stdout").read_text())["cpu_s"]
    usage = measured["resources"]["process"]
    assert usage["available"] is True and not usage["counter_regression_observed"]
    actual = usage["interval"]["reaped_children"]
    assert actual["user_cpu_s"] + actual["system_cpu_s"] >= child_cpu - .005
    assert child_cpu >= .07
    assert "RSS values are process-lifetime" in " ".join(usage["limits"])
    assert set(usage["lifetime_maxrss_bytes"]["reaped_children"]) == {"before", "after"}
    assert measured["resources"]["host"]["before"]["monotonic_s"] <= measured["resources"]["host"]["after"]["monotonic_s"]


def test_phase_resources_preserve_failure_skip_and_actual_child_cpu(tmp_path: Path) -> None:
    root, output = tmp_path / "project", tmp_path / "report"
    project(root, """import pytest, subprocess, sys
def child():
    subprocess.run([sys.executable, '-c',
                    'import time; start=time.process_time()\\nwhile time.process_time()-start<.02: pass'], check=True)
@pytest.fixture
def prepared():
    child()
    yield
    child()
def test_failure(prepared):
    child()
    assert False, 'original artificial failure'
@pytest.mark.skip(reason='original artificial platform skip')
def test_skip(): pass
""")
    result = invoke(root, output)
    assert result.returncode == 1
    summary = json.loads((output / "summary.json").read_text())
    assert summary["complete"] is True and summary["exitstatus"] == 1
    failed = "test_example.py::test_failure"
    skipped = "test_example.py::test_skip"
    assert summary["reports"][failed] == {"setup": "passed", "call": "failed", "teardown": "passed"}
    assert summary["reports"][skipped] == {"setup": "skipped", "teardown": "passed"}
    events = [json.loads(line) for line in (output / "events.jsonl").read_text().splitlines()]
    reports = [event for event in events if event["event"] == "report"]
    assert len(reports) == 5
    for event in reports:
        assert event["resources"]["available"] is True
        assert not event["resources"]["counter_regression_observed"]
        if event["nodeid"] == failed:
            cpu = event["resources"]["interval"]["reaped_children"]
            assert cpu["user_cpu_s"] + cpu["system_cpu_s"] >= .02
        if event["outcome"] == "failed":
            assert "original artificial failure" in event["traceback"]
        if event["outcome"] == "skipped":
            assert "original artificial platform skip" in event["skip_reason"]


def test_resource_unavailability_and_lifetime_rss_are_explicit(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    resources = importlib.import_module("ci_resources")
    before = resources.capture_usage()
    after = resources.capture_usage()
    before["reaped_children"]["lifetime_maxrss_bytes"] = 2**30
    after["reaped_children"]["lifetime_maxrss_bytes"] = 2**30
    observed = resources.usage_interval(before, after)
    assert observed["lifetime_maxrss_bytes"]["reaped_children"] == {"before": 2**30, "after": 2**30}
    assert "lifetime_maxrss_bytes" not in observed["interval"]["reaped_children"]
    with monkeypatch.context() as unavailable_resource:
        unavailable_resource.setattr(resources, "resource", None)
        unavailable = resources.capture_usage()
    assert unavailable == {"available": False, "reason": "POSIX getrusage unavailable"}
    assert resources.usage_interval(unavailable, unavailable)["available"] is False


def test_host_observations_keep_missing_counters_unknown_and_do_not_dump_environment(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    resources = importlib.import_module("ci_resources")
    monkeypatch.setenv("UNRELATED_SECRET_TOKEN", "must-not-be-recorded")
    monkeypatch.setenv("OMP_NUM_THREADS", "3")
    observed_paths = []
    samples = {"/proc/self/cgroup": "0::/fixture\n",
               "/proc/cpuinfo": "model name : Artificial CPU\nserial : must-not-be-recorded\n",
               "/sys/fs/cgroup/fixture/cpu.stat": "usage_usec 100\nnr_throttled 2\n"}

    def optional_file(path: Path, *args: Any, **kwargs: Any) -> io.StringIO:
        observed_paths.append(str(path))
        if str(path) not in samples:
            raise FileNotFoundError(2, "artificial missing counter")
        return io.StringIO(samples[str(path)])

    # Restore the shared Path class before the outer CI reporter observes CALL.
    with monkeypatch.context() as counter_files:
        counter_files.setattr(resources.Path, "open", optional_file)
        before = resources.host_snapshot()
        samples["/sys/fs/cgroup/fixture/cpu.stat"] = "usage_usec 140\nnr_throttled 5\n"
        after = resources.host_snapshot()
        samples.pop("/sys/fs/cgroup/fixture/cpu.stat")
        missing = resources.host_snapshot()
    measured = resources.host_interval(before, after)
    assert measured["cgroup_cpu_stat_delta"] == {"usage_usec": 40, "nr_throttled": 3}
    assert "/sys/fs/cgroup/fixture/cpu.max" in before["unavailable"]
    assert "/sys/fs/cgroup/cpu.stat" not in observed_paths
    assert "must-not-be-recorded" not in json.dumps(measured)
    assert before["thread_environment"]["OMP_NUM_THREADS"] == "3"
    assert resources.host_interval(after, missing)["cgroup_cpu_stat_delta"] is None


@pytest.mark.parametrize("mode", ["pass", "failure", "mutation"])
def test_developer_macro_runs_real_make_and_detects_failure_or_mutation(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    root = tmp_path / "artificial-checkout"
    root.mkdir()
    recipe = "check:\n\t@echo 'verified $(ENV)'\n"
    if mode == "failure":
        recipe += "\t@exit 9\n"
    elif mode == "mutation":
        recipe += "\t@echo changed > artificial-new-source.txt\n"
    (root / "Makefile").write_text(recipe)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "Makefile"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=CI fixture",
                    "-c", "user.email=ci-fixture@example.invalid", "-c", "commit.gpgsign=false",
                    "commit", "-qm", "artificial acceptance fixture"], check=True)
    monkeypatch.chdir(root)
    monkeypatch.setenv("CONDA_DEFAULT_ENV", "space-nav-artificial-check")
    monkeypatch.setenv("CONDA_PREFIX", sys.prefix)
    # These boundaries are qualified separately; this fixture exercises real
    # make execution, its exit status and the complete checkout freeze.
    monkeypatch.setattr(runner, "prepare", lambda output: None)
    monkeypatch.setattr(runner, "smoke", lambda output: 0)
    output = tmp_path / "reports"
    code = runner.developer_check(output)
    assert (code == 0) is (mode == "pass")
    assert "verified space-nav-artificial-check" in (output / "make-check.stdout").read_text()
    result = json.loads((output / "result.json").read_text())
    assert result["success"] is (mode == "pass")
    assert result["checkout_unchanged"] is (mode != "mutation")


_MAKE_TRANSPORT = frozenset({"MAKEFLAGS", "MAKEOVERRIDES", "MFLAGS", "GNUMAKEFLAGS", "MAKELEVEL"})


def _isolated_make_environment(environment: dict[str, str]) -> dict[str, str]:
    """Keep the deliberate CONDA operand separate from parent Make overrides."""
    return {name: value for name, value in environment.items() if name not in _MAKE_TRANSPORT}


@pytest.mark.parametrize("outer_make", [False, True], ids=["direct", "outer-cli-override"])
def test_make_directory_variable_collision_is_cleared_at_ci_boundary(
        tmp_path: Path, outer_make: bool) -> None:
    """The setup action's directory variable must not become Make's executable."""
    prefix, binary = tmp_path / "artificial-conda-prefix", tmp_path / "bin"
    prefix.mkdir()
    binary.mkdir()
    executable = binary / "conda"
    executable.write_text("#!/bin/sh\nprintf 'artificial-conda-command:%s\\n' \"$*\"\n")
    executable.chmod(0o755)
    (tmp_path / "Makefile").write_text("CONDA ?= conda\ncheck:\n\t@$(CONDA) run -n $(ENV) echo fixture\n")
    env = dict(os.environ)
    if outer_make:
        # Obtain real GNU Make CLI transport, without capturing unrelated
        # environment values or inheriting the caller's own Make overrides.
        keys = tuple(sorted(_MAKE_TRANSPORT | {"CONDA"}))
        (tmp_path / "capture-make-environment.py").write_text(
            "import json, os\nfrom pathlib import Path\n"
            f"keys = {keys!r}\n"
            "Path('outer-make-environment.json').write_text(\n"
            "    json.dumps({key: os.environ[key] for key in keys if key in os.environ}))\n")
        (tmp_path / "outer.mk").write_text("capture:\n\t@\"$(PYTHON)\" capture-make-environment.py\n")
        env = _isolated_make_environment(env)
        captured = subprocess.run(["make", "-f", "outer.mk", f"CONDA={executable}",
                                   f"PYTHON={sys.executable}", "capture"], cwd=tmp_path, env=env,
                                  capture_output=True, text=True, check=False)
        assert captured.returncode == 0, captured.stderr
        transport = json.loads((tmp_path / "outer-make-environment.json").read_text())
        assert transport["CONDA"] == str(executable)
        assert any("CONDA=" in transport.get(name, "") for name in ("MAKEFLAGS", "MAKEOVERRIDES"))
        env.update(transport)
    env.update(CONDA=str(prefix), PATH=str(binary) + os.pathsep + os.environ["PATH"])
    command = ["make", "ENV=space-nav-artificial-check", "check"]
    expected = "artificial-conda-command:run -n space-nav-artificial-check echo fixture"
    if outer_make:
        # This is the original false-negative mechanism: a parent's executable
        # overrides the deliberately colliding directory environment operand.
        leaked = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
        assert leaked.returncode == 0 and expected in leaked.stdout, leaked.stderr
    env = _isolated_make_environment(env)
    assert env["CONDA"] == str(prefix) and not _MAKE_TRANSPORT.intersection(env)
    inherited = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert inherited.returncode != 0 and "Permission denied" in inherited.stderr
    cleared = subprocess.run(["env", "-u", "CONDA", *command], cwd=tmp_path, env=env,
                             capture_output=True, text=True, check=False)
    assert cleared.returncode == 0, cleared.stderr
    assert expected in cleared.stdout


def test_published_diagnostics_remove_secrets_and_private_urls(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    common = importlib.import_module("ci_common")
    monkeypatch.setenv("ARTIFICIAL_TEST_TOKEN", "artificial-secret-for-redaction")
    value = common.redact("artificial-secret-for-redaction https://private.example/test "
                          "https://user:pass@github.com/org/repo https://github.com/org/repo")
    assert "artificial-secret" not in value and "private.example" not in value and "user:pass" not in value
    assert "https://github.com/org/repo" in value


def test_redaction_tolerates_environment_keys_disappearing_during_value_lookup(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    common = importlib.import_module("ci_common")
    secret = 'artificial-secret-"<&-for-redaction'
    values = {"PYTEST_CURRENT_TEST": "artificial test phase",
              "ARTIFICIAL_TEST_TOKEN": secret}

    class VanishingEnvironment(Mapping[str, str]):
        def __iter__(self) -> Iterator[str]:
            return iter(tuple(values))

        def __len__(self) -> int:
            return len(values)

        def __getitem__(self, name: str) -> str:
            if name == "PYTEST_CURRENT_TEST":
                values.pop(name, None)
            return values[name]

    with monkeypatch.context() as context:
        context.setattr(common.os, "environ", VanishingEnvironment())
        value = common.redact(secret + " " + json.dumps(secret)[1:-1] +
                              " https://private.example/path https://github.com/org/repo")
    assert "PYTEST_CURRENT_TEST" not in values
    assert value == "[redacted-secret] [redacted-secret] [redacted-url] https://github.com/org/repo"


def test_redaction_is_bounded_for_realistic_two_megabyte_nodeids(tmp_path: Path) -> None:
    code = """
from ci_common import redact
word = 'x' * 2_000_063
assert redact(word) == word
assert redact(word + ' https://private.example/path') == word + ' [redacted-url]'
"""
    subprocess.run([sys.executable, "-c", code], env=plugin_environment(tmp_path),
                   capture_output=True, text=True, timeout=2, check=True)


def test_quiet_collection_keeps_exact_artifact_and_immediate_errors(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    nodeid = "tests/test_large.py::test_case[" + "x" * 2_000_063 + "]"
    code = ("import sys; print('tests/test_large.py::test_case[' + 'x'*2_000_063 + ']'); "
            "print('CI collect: first failure'); print('RuntimeError: first-collection-failure', file=sys.stderr); "
            "sys.exit(2)")
    status = runner.run([sys.executable, "-c", code], tmp_path, "collection",
                        quiet_collection=True)
    console = capsys.readouterr().out
    assert status == 2 and nodeid not in console
    assert "first-collection-failure" in console and "CI collect: first failure" in console
    assert nodeid in (tmp_path / "collection.stdout").read_text()
    assert nodeid in (tmp_path / "collection.log").read_text()


@pytest.mark.parametrize("ending", ["", "\n"])
def test_console_parts_preserve_actual_two_megabyte_nodeid_and_unicode_error(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], ending: str) -> None:
    from test_r1_oem_reader import test_file_limits_and_truncation as file_limits

    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    payloads = next(mark.args[1] for mark in file_limits.pytestmark if mark.name == "parametrize")
    payload = max(payloads, key=len)
    nodeid = "tests/test_r1_oem_reader.py::test_file_limits_and_truncation[" + payload.decode("ascii") + "]"
    assert len(nodeid) == 2_000_063
    originals = ["CI start: " + nodeid + ending,
                 "CI report: " + nodeid + " setup\nRuntimeError: " + "🚀" * 5000 + ending]
    for original in originals:
        runner.console_write(original)
        lines = capsys.readouterr().out.splitlines(keepends=True)
        assert all(len(line) <= 4096 and len(line.encode("utf-8")) <= 16_384 for line in lines)
        parts = [re.fullmatch(r"CI console part (\d+)/(\d+): (.*)\n", line) for line in lines]
        assert all(part is not None for part in parts)
        assert [int(part[1]) for part in parts] == list(range(1, len(parts) + 1))
        assert all(int(part[2]) == len(parts) for part in parts)
        assert json.loads("".join(part[3] for part in parts)) == original
    short = "CI report: short-node setup\nRuntimeError: artificial short failure\n"
    runner.console_write(short)
    assert capsys.readouterr().out == short
    # The central subprocess transport changes only the console presentation.
    code = "import sys; sys.stdout.write('CI start: ' + 'X'*2_000_063 + '\\n'); sys.exit(7)"
    status = runner.run([sys.executable, "-c", code], tmp_path, "large-runtime")
    assert status == 7
    assert (tmp_path / "large-runtime.stdout").read_text() == "CI start: " + "X" * 2_000_063 + "\n"
    assert (tmp_path / "large-runtime.log").read_text() == (tmp_path / "large-runtime.stdout").read_text()
    assert all(len(line) <= 4096 for line in capsys.readouterr().out.splitlines(keepends=True))


def test_sanitize_includes_junit_and_preserves_structured_artifacts(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    runner = importlib.import_module("ci_runner")
    secret = 'artificial-secret-"<&-for-redaction'
    monkeypatch.setenv("ARTIFICIAL_TEST_TOKEN", secret)
    private = 'https://private.example/path"quoted'
    (tmp_path / "summary.json").write_text(json.dumps({"failure": secret, "url": private}))
    (tmp_path / "events.jsonl").write_text(json.dumps({"traceback": secret + " " + private}) + "\n")
    tree = ET.Element("testsuite")
    ET.SubElement(tree, "failure", message=private).text = secret
    (tmp_path / "junit.xml").write_bytes(ET.tostring(tree))
    (tmp_path / "portable.after").write_text(secret + " " + private + "\n")
    (tmp_path / "interrupted.json").write_text('{"partial": "' + secret)
    runner.sanitize(tmp_path)
    assert json.loads((tmp_path / "summary.json").read_text())["failure"] == "[redacted-secret]"
    assert json.loads((tmp_path / "events.jsonl").read_text())["traceback"].startswith("[redacted-secret]")
    assert ET.parse(tmp_path / "junit.xml").getroot().find("failure").text == "[redacted-secret]"
    for path in tmp_path.iterdir():
        assert secret not in path.read_text() and "private.example" not in path.read_text()


def test_workflow_independence_and_event_groups_are_explicit() -> None:
    text = (SCRIPTS.parent / ".github/workflows/ci.yml").read_text()
    assert "fail-fast: false" in text
    assert "github.event_name }}-" in text and "github.run_id" in text
    assert "cancel-in-progress: ${{ github.event_name == 'pull_request' }}" in text
    assert "needs: [ruff, regression, portable_union]" in text
    assert 'test "$RUFF_RESULT" = success' in text and 'test "$REGRESSION_RESULT" = success' in text
    assert "continue-on-error" not in text and "|| true" not in text
    assert "if: always()\n    needs: [ruff, regression, portable_union]" in text
    assert "pytest_minutes: 345" in text and "job_minutes: 360" in text
    assert "pytest_minutes: 60" in text and "job_minutes: 90" in text
    assert "fetch-depth: 0" in text


def test_external_interrupt_is_not_a_passing_session(tmp_path: Path) -> None:
    root, output = tmp_path / "project", tmp_path / "report"
    project(root, "import time\ndef test_wait(): time.sleep(30)\n")
    process = subprocess.Popen([sys.executable, "-m", "pytest", "-p", "ci_report", "-q"],
                               cwd=root, env=plugin_environment(output), stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            events = (output / "events.jsonl").read_text() if (output / "events.jsonl").exists() else ""
            if '"event": "start"' in events:
                break
            time.sleep(0.01)
        process.send_signal(signal.SIGINT)
        process.wait(timeout=10)
        assert process.returncode != 0
        assert json.loads((output / "summary.json").read_text())["complete"] is False
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
