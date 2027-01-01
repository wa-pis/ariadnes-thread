"""Manufactured CI proof checks; never run scientific tests or install an env."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def put(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


@pytest.fixture
def proof(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    helper = importlib.import_module("ci_shards")
    evidence = importlib.import_module("ci_shard_evidence")
    assert Path(helper.__file__).resolve() == SCRIPTS / "ci_shards.py"
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    nodes = ["tests/test_a.py::test_pass", "tests/test_a.py::test_skip",
             "tests/test_b.py::test_pass", "tests/test_c.py::TestC::test_param[a::b.c]"]
    inventories = {"portable": nodes, "live": ["tests/test_live.py::test_live"],
                   "archive": [nodes[1]], "all": nodes + ["tests/test_live.py::test_live"]}
    weights = tmp_path / "weights.json"
    put(weights, {"schema": "ariadna-ci-portable-file-weights-v1", "baseline_portable_count": len(nodes),
                  "baseline_portable_sorted_sha256": helper.digest(sorted(nodes)),
                  "weights_s": {"tests/test_a.py": 3., "tests/test_b.py": 2., "tests/test_c.py": 1.}})
    artifacts = tmp_path / "artifacts"
    roots = []
    source_files = {"scripts/ci_shards.py": helper.sha(Path(helper.__file__)),
                    "scripts/ci_shard_evidence.py": helper.sha(Path(evidence.__file__)),
                    "scripts/ci_runner.py": helper.sha(Path(helper.runner.__file__)),
                    "scripts/ci_environment.py": helper.sha(Path(evidence.environment_guard.__file__)),
                    "scripts/ci-linux-64.explicit": evidence.environment_guard.LOCK_SHA256,
                    "environment.yml": evidence.environment_guard.SOURCE_SHA256}
    for i in range(3):
        root = artifacts / f"validation-portable-shard-{i + 1}-123-1"
        roots.append(root)
        root.mkdir(parents=True)
        for name, values in inventories.items():
            (root / (name + ".after")).write_text("\n".join(values) + "\n")
        plan = helper.plan_for(root, weights)
        put(root / "shard-plan.json", plan)
        chosen = helper.selected(plan, inventories, i)
        reports = {node: ({"setup": "skipped", "teardown": "passed"} if node == nodes[1]
                         else {"setup": "passed", "call": "passed", "teardown": "passed"}) for node in chosen}
        put(root / "pytest/summary.json", {"exitstatus": 0, "complete": True, "incomplete": [],
            "collection_errors": [], "selected": chosen, "reports": reports})
        raw = root / "conda-explicit.before-install.txt"
        raw.write_bytes(evidence.environment_guard.DEFAULT_LOCK.read_bytes())
        environment = evidence.environment_guard.verify(evidence.environment_guard.DEFAULT_LOCK,
                                                       [evidence.SOURCE_ENVIRONMENT], raw)
        put(root / "environment-verified.json", {**environment, "schema_version": 1,
            "operation": "verify", "success": True,
            "expected_lock_sha256": evidence.environment_guard.LOCK_SHA256,
            "expected_source_sha256": evidence.environment_guard.SOURCE_SHA256})
        context = {"shard": i, "head": "a" * 40, "run_id": "123", "run_attempt": "1",
                   "executable": sys.executable, "junit_path": str(root / "junit.xml"),
                   "tool_sha256": source_files["scripts/ci_shards.py"],
                   "runner_sha256": source_files["scripts/ci_runner.py"],
                   "evidence_tool_sha256": source_files["scripts/ci_shard_evidence.py"],
                   "environment_tool_sha256": source_files["scripts/ci_environment.py"],
                   "lock_sha256": evidence.environment_guard.LOCK_SHA256,
                   "source_environment_sha256": evidence.environment_guard.SOURCE_SHA256,
                   "conda_explicit_path": str(raw),
                   "lock_path": str(evidence.environment_guard.DEFAULT_LOCK.resolve()),
                   "measured_source_environment": str(evidence.SOURCE_ENVIRONMENT.resolve())}
        put(root / "shard-context.json", context)
        before = {"head": "a" * 40, "status": "", "files": source_files}
        put(root / "snapshot.before.json", before)
        put(root / "snapshot.after.json", before)
        files = [name for name in plan["files"] if plan["assignments"][name] == i]
        put(root / "pytest.result.json", {"returncode": 0, "elapsed_s": 1., "command": [
            sys.executable, "-m", "pytest", "-p", "ci_report", "-vv", "-rA", "--tb=short",
            "--show-capture=no", "--offline", "--junitxml=" + str(root / "junit.xml"), *files]})
        tree = ET.Element("testsuites")
        suite = ET.SubElement(tree, "testsuite")
        for node in chosen:
            classname, name = evidence.junit_identity(node)
            case = ET.SubElement(suite, "testcase", classname=classname, name=name)
            if node == nodes[1]:
                ET.SubElement(case, "skipped")
        ET.ElementTree(tree).write(root / "junit.xml", encoding="utf-8")
    return helper, evidence, artifacts, roots, weights


def test_exact_three_shard_union_replays_whole_files_and_raw_environment(proof, tmp_path: Path) -> None:
    helper, _, artifacts, _, weights = proof
    helper.union(artifacts, tmp_path / "union", weights)
    result = helper.read(tmp_path / "union/portable-union.json")
    assert result["portable_nodes"] == 4 and result["exact_disjoint_union"] is True
    assert result["raw_conda_inventory_replayed_against_pinned_lock"] is True
    assert result["exact_unique_junit_identities_replayed"] is True


@pytest.mark.parametrize("mutation", ["duplicate", "wrong_name", "wrong_class", "missing_identity", "wrong_skip", "failure"])
def test_shard_refuses_same_count_wrong_junit_identities_or_outcomes(proof, mutation: str) -> None:
    helper, _, _, roots, weights = proof
    path = roots[0] / "junit.xml"
    tree = ET.parse(path)
    cases = tree.findall(".//testcase")
    assert len(cases) == 2
    if mutation == "duplicate":
        cases[1].attrib.update(cases[0].attrib)
    elif mutation == "wrong_name":
        cases[0].set("name", "unrelated_test")
    elif mutation == "wrong_class":
        cases[0].set("classname", "unrelated.module")
    elif mutation == "missing_identity":
        del cases[0].attrib["classname"]
    elif mutation == "wrong_skip":
        ET.SubElement(cases[0], "skipped")
    else:
        ET.SubElement(cases[0], "failure")
    tree.write(path, encoding="utf-8")
    with pytest.raises(ValueError):
        helper.validate_shard(roots[0], 0, weights)


@pytest.mark.parametrize("mutation", ["missing_raw", "changed_raw", "forged_claims", "wrong_actual_sha",
                                      "wrong_lock_sha", "wrong_source", "wrong_direct_pin", "missing_receipt"])
def test_shard_refuses_missing_or_changed_raw_environment_even_when_claims_match(proof, mutation: str) -> None:
    helper, _, _, roots, weights = proof
    root = roots[0]
    raw, receipt_path = root / "conda-explicit.before-install.txt", root / "environment-verified.json"
    receipt = helper.read(receipt_path)
    if mutation == "missing_raw":
        raw.unlink()
    elif mutation in ("changed_raw", "forged_claims"):
        raw.write_bytes(raw.read_bytes() + b"\n")
        if mutation == "forged_claims":
            receipt["actual_sha256"] = helper.sha(raw)
            receipt["actual_bytes"] = raw.stat().st_size
    elif mutation == "wrong_actual_sha":
        receipt["actual_sha256"] = "0" * 64
    elif mutation == "wrong_lock_sha":
        receipt["lock_sha256"] = "0" * 64
    elif mutation == "wrong_source":
        receipt["source_environments"][0]["sha256"] = "0" * 64
    elif mutation == "wrong_direct_pin":
        receipt["direct_packages"]["python"]["version"] = "0"
    else:
        receipt_path.unlink()
    if mutation != "missing_receipt":
        put(receipt_path, receipt)
    with pytest.raises((ValueError, FileNotFoundError)):
        helper.validate_shard(root, 0, weights)


@pytest.mark.parametrize("mutation", ["source", "head", "extra_artifact", "missing_artifact", "nonzero", "incomplete"])
def test_union_refuses_cross_job_source_head_or_completion_changes(proof, tmp_path: Path, mutation: str) -> None:
    helper, _, artifacts, roots, weights = proof
    if mutation in ("source", "head"):
        for name in ("snapshot.before.json", "snapshot.after.json"):
            value = helper.read(roots[1] / name)
            if mutation == "source":
                value["files"]["unrelated-existing-data.json"] = "0" * 64
            else:
                value["head"] = "b" * 40
            put(roots[1] / name, value)
    elif mutation == "extra_artifact":
        (artifacts / "unreviewed-extra").mkdir()
    elif mutation == "missing_artifact":
        roots[2].rename(artifacts / "wrong-run-name")
    elif mutation == "nonzero":
        value = helper.read(roots[1] / "pytest.result.json")
        value["returncode"] = 1
        put(roots[1] / "pytest.result.json", value)
    else:
        value = helper.read(roots[1] / "pytest/summary.json")
        value["complete"] = False
        put(roots[1] / "pytest/summary.json", value)
    with pytest.raises(ValueError):
        helper.union(artifacts, tmp_path / "union", weights)


def test_junit_parameter_encoding_protects_colons_dots_and_xml_controls(proof) -> None:
    _, evidence, _, _, _ = proof
    assert evidence.junit_identity("tests/test_a.py::Outer::Inner::test_x[a::b.c]") == (
        "tests.test_a.Outer.Inner", "test_x[a::b.c]")
    assert evidence.junit_identity("tests/test_a.py::test_x[bell\x07]")[1] == "test_x[bell#x07]"


def test_union_sanitizer_is_explicit_no_login_fifth_block_and_required_by_aggregate() -> None:
    root = SCRIPTS.parent
    normal = (root / ".github/workflows/ci.yml").read_text()
    performance = (root / ".github/workflows/ci-performance.yml").read_text()
    union = normal.split("  portable_union:\n", 1)[1].split("  quality:\n", 1)[0]
    assert "name: Sanitize all available union evidence\n        if: always()\n" in union
    assert "shell: bash --noprofile --norc -e -o pipefail {0}\n" in union
    assert "run: python3 tooling/scripts/ci_runner.py sanitize --output" in union
    assert "needs: [ruff, regression, portable_union]" in normal
    assert 'test "$PORTABLE_UNION_RESULT" = success' in normal
    blocks = [block for text in (normal, performance) for block in text.split("      - ")
              if block.startswith("name: Sanitize ")]
    assert len(blocks) == 5
    assert all("shell: bash --noprofile --norc -e -o pipefail {0}\n" in block for block in blocks)


@pytest.mark.parametrize("operand", ["lock", "source"])
def test_replay_refuses_changed_reference_inputs(proof, tmp_path: Path,
                                                 monkeypatch: pytest.MonkeyPatch, operand: str) -> None:
    helper, evidence, _, roots, weights = proof
    if operand == "lock":
        path = tmp_path / "changed.explicit"
        path.write_bytes(evidence.environment_guard.DEFAULT_LOCK.read_bytes() + b"\n")
        monkeypatch.setattr(evidence.environment_guard, "DEFAULT_LOCK", path)
    else:
        path = tmp_path / "changed-environment.yml"
        path.write_bytes(evidence.SOURCE_ENVIRONMENT.read_bytes() + b"\n")
        monkeypatch.setattr(evidence, "SOURCE_ENVIRONMENT", path)
    with pytest.raises(ValueError, match="SHA256|specification"):
        helper.validate_shard(roots[0], 0, weights)


def test_actual_run_boundary_emits_all_raw_replay_operands_without_pytest_dispatch(
    proof, monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper, evidence, _, roots, weights = proof
    root = roots[0]
    before = helper.read(root / "snapshot.before.json")
    monkeypatch.chdir(SCRIPTS.parent)
    monkeypatch.setattr(helper.runner, "snapshot", lambda: before)
    calls = []
    def fake_run(command, output, label, env):
        calls.append(command)
        assert output == root and label == "pytest" and "--offline" in command
        put(root / "pytest.result.json", {"command": command, "returncode": 0, "elapsed_s": 1.})
        return 0
    monkeypatch.setattr(helper.runner, "run", fake_run)
    assert helper.run_shard(root, 0, weights) == 0
    context = helper.read(root / "shard-context.json")
    assert len(calls) == 1
    assert context["conda_explicit_path"] == str(root / "conda-explicit.before-install.txt")
    assert context["lock_path"] == str(evidence.environment_guard.DEFAULT_LOCK.resolve())
    assert context["measured_source_environment"] == str(evidence.SOURCE_ENVIRONMENT.resolve())
    assert context["environment_tool_sha256"] == helper.sha(Path(evidence.environment_guard.__file__))
    assert context["evidence_tool_sha256"] == helper.sha(Path(evidence.__file__))
    assert context["lock_sha256"] == evidence.environment_guard.LOCK_SHA256
    assert context["source_environment_sha256"] == evidence.environment_guard.SOURCE_SHA256


def test_injected_run_cancellation_retains_snapshot_and_never_issues_shard_success(
    proof, monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper, _, _, roots, weights = proof
    root = roots[0]
    before = helper.read(root / "snapshot.before.json")
    snapshots = []
    def snapshot():
        snapshots.append(True)
        return before
    def cancel(*args):
        raise KeyboardInterrupt
    monkeypatch.setattr(helper.runner, "snapshot", snapshot)
    monkeypatch.setattr(helper.runner, "run", cancel)
    with pytest.raises(KeyboardInterrupt):
        helper.run_shard(root, 0, weights)
    assert len(snapshots) == 2
    assert helper.read(root / "snapshot.after.json") == before
    assert not (root / "shard-result.json").exists()


@pytest.mark.parametrize("mutation", ["failed_setup", "failed_call", "failed_teardown", "missing_setup",
                                      "missing_call", "missing_teardown", "unknown_phase", "unknown_outcome"])
def test_shard_refuses_forged_complete_summary_with_damaged_raw_phases(proof, mutation: str) -> None:
    helper, _, _, roots, weights = proof
    path = roots[0] / "pytest/summary.json"
    summary = helper.read(path)
    node = next(node for node, phases in summary["reports"].items() if phases.get("call") == "passed")
    phases = summary["reports"][node]
    if mutation.startswith("failed_"):
        phases[mutation.removeprefix("failed_")] = "failed"
    elif mutation.startswith("missing_"):
        del phases[mutation.removeprefix("missing_")]
    elif mutation == "unknown_phase":
        phases["made_up"] = "passed"
    else:
        phases["call"] = "unknown"
    put(path, summary)
    with pytest.raises(ValueError, match="test phases"):
        helper.validate_shard(roots[0], 0, weights)


def test_exact_call_skip_remains_admitted_with_completed_teardown(proof) -> None:
    helper, evidence, _, roots, _ = proof
    root = roots[0]
    path = root / "pytest/summary.json"
    summary = helper.read(path)
    node = next(node for node, phases in summary["reports"].items() if phases.get("call") == "passed")
    summary["reports"][node]["call"] = "skipped"
    put(path, summary)
    tree = ET.parse(root / "junit.xml")
    ET.SubElement(tree.findall(".//testcase")[0], "skipped")
    tree.write(root / "junit.xml", encoding="utf-8")
    evidence.validate_junit(root / "junit.xml", summary["selected"], summary["reports"])
