"""Saved-only E43 admission and explicit campaign authority boundaries."""

from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import CaseData, digest
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch import inputs, workflow
from space_nav.research_native_epoch.__main__ import FLAGS, SCHEMA, receipt
from test_historical_ci_admission import checked_bytes

REPO = Path(__file__).resolve().parents[1]


def cold_retained_terminal(tmp_path: Path) -> tuple[Path, subprocess.CompletedProcess[bytes]]:
    """Invoke the unchanged historical entry with scientific imports forbidden."""
    wrapper = tmp_path / "saved.py"
    wrapper.write_text(
        "import sys\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy'):\n"
        "   raise AssertionError('static admission imported science: '+fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        "from space_nav.research_native_epoch.__main__ import main\n"
        "try:\n main()\nfinally:\n"
        " assert not any(k.split('.')[0] in ('tudatpy','spiceypy','scipy') for k in sys.modules)\n"
        " print('static-science-imports:0', flush=True)\n"
    )
    output = tmp_path / "saved.json"
    process = subprocess.run([sys.executable, "-IB", str(wrapper), "saved", str(output),
                              str(REPO), "--terminal"], capture_output=True, check=False)
    return output, process


def assert_terminal_plan(plan: CaseData) -> None:
    """Keep every original portable assertion separate from historical admission."""
    assert plan["terminal_design_sha256"] == inputs.TERMINAL_DESIGN_SHA
    assert plan["arcs"] == ["departure-burn", "day-coast"]
    assert plan["native_observation"] == "adjacent-saved-keys"
    assert plan["direct_internal_observation"] is False
    assert plan["source_receipts"][inputs.TERMINAL_CONTROL_INPUTS] == inputs.TERMINAL_CONTROL_INPUTS_SHA
    assert plan["source_receipts"][inputs.TERMINAL_PRIOR_CONTROL_INPUTS] == inputs.TERMINAL_PRIOR_CONTROL_INPUTS_SHA
    assert plan["source_receipts"][inputs.TERMINAL_FIRST_FAILURE] == inputs.TERMINAL_FIRST_FAILURE_SHA
    assert set(plan["compatibility"]) == {"E41", "E42"}
    assert plan["compatibility"]["E42"]["review_required"] is True
    assert plan["scientific_closure"] is False


def static_terminal_plan() -> CaseData:
    """Authenticate immutable archive/history without asserting execution compatibility."""
    checked_bytes(REPO / inputs.TERMINAL_DESIGN, inputs.TERMINAL_DESIGN_SHA)
    checked_bytes(REPO / inputs.DESIGN, inputs.DESIGN_SHA)
    design = read(REPO / inputs.TERMINAL_DESIGN)
    prior_design = read(REPO / inputs.DESIGN)
    checked_bytes(REPO / "docs/adr/experiments/0445/retention.json", prior_design["retention_sha256"])
    for name, pin in prior_design["retained_inputs_sha256"].items():
        checked_bytes(inputs.safe_file(REPO, name), pin)
    for name, pin in design["retained_inputs_sha256"].items():
        checked_bytes(inputs.safe_file(REPO, name), pin)
    for path, revision in ((inputs.DESIGN, inputs.OLD_HEAD),
                           (inputs.TERMINAL_DESIGN, inputs.TERMINAL_OLD_HEAD)):
        historical = read(REPO / path)
        for name, pin in historical["source_sha256"].items():
            raw = subprocess.check_output(["git", "-C", str(REPO), "show", f"{revision}:{name}"])
            assert hashlib.sha256(raw).hexdigest() == pin
    retained = REPO / "docs/adr/experiments/0447"
    retention = read(retained / "retention.json")
    assert retention["measured_revision"] == inputs.TERMINAL_OLD_HEAD
    assert retention["retained_run_dispatches"] == retention["cold_audit_dispatches"] == 1
    assert {p.relative_to(retained).as_posix() for p in retained.rglob("*") if p.is_file()} == (
        set(retention["files"]) | {"retention.json"})
    for name, record in retention["files"].items():
        raw = checked_bytes(inputs.safe_file(retained, name), record["sha256"])
        assert len(raw) == record["bytes"]
    checkpoint_design_path = REPO / "docs/adr/experiments/0450-exact-hour-coast-design.json"
    checked_bytes(checkpoint_design_path,
                  "32c7aee4459b93c9731c890d3f5d3ee12c6adc2aa2d12619b5722ad14ec77d22")
    qualification_path = "docs/adr/experiments/0448-native-terminal-qualification.json"
    checked_bytes(REPO / qualification_path,
                  read(checkpoint_design_path)["retained_inputs_sha256"][qualification_path])
    qualification = read(REPO / qualification_path)
    old_qualification = read(REPO / "docs/adr/experiments/0446-native-epoch-qualification.json")
    assert qualification["clock"] == old_qualification["clock"]
    old_sources = old_qualification["inputs"]["sources"]
    current_sources = {path.relative_to(REPO).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                       for path in sorted((REPO / "src/space_nav").rglob("*.py"))}
    assert old_sources.keys() <= current_sources.keys()
    additions = current_sources.keys() - old_sources.keys()
    assert additions <= {"src/space_nav/research_native_epoch/terminal.py",
                         "src/space_nav/research_native_epoch/terminal_audit.py"}
    changes = {name: {"old": pin, "new": current_sources[name]}
               for name, pin in old_sources.items() if current_sources[name] != pin}
    assert changes.keys() <= inputs.TERMINAL_ALLOWED
    original_base = read(REPO / "docs/adr/experiments/0445/campaign/base.json")
    compatibility = {"E41": inputs.source_compatibility(REPO, original_base["manifest"]["sources"]),
                     "E42": {"old_sources_sha256": digest(old_sources),
                             "new_sources_sha256": digest(current_sources), "changed": changes,
                             "new": {name: current_sources[name] for name in additions},
                             "review_required": True}}
    controls = {inputs.TERMINAL_PRIOR_CONTROL_INPUTS: inputs.TERMINAL_PRIOR_CONTROL_INPUTS_SHA,
                inputs.TERMINAL_CONTROL_INPUTS: inputs.TERMINAL_CONTROL_INPUTS_SHA,
                inputs.TERMINAL_FIRST_FAILURE: inputs.TERMINAL_FIRST_FAILURE_SHA}
    controls |= read(REPO / inputs.TERMINAL_CONTROL_INPUTS)["source_reviews_sha256"]
    for name, pin in controls.items():
        checked_bytes(inputs.safe_file(REPO, name), pin)
    trial = read(REPO / "docs/adr/experiments/0445/campaign/observations/case-00000039/pair/trial.json")
    bundle = {"trial": trial,
              "burn": inputs.compressed(REPO / "docs/adr/experiments/0445/campaign/observations/case-00000039/pair/left/arc-0.json.gz"),
              "last_accepted": "case-00000030", "terminal_design_sha256": inputs.TERMINAL_DESIGN_SHA}
    return workflow.saved_plan(bundle, terminal=True) | {
        "source_receipts": prior_design["retained_inputs_sha256"] | design["retained_inputs_sha256"] | controls,
        "compatibility": compatibility, "clock": qualification["clock"]}


def installed_terminal_refusal(prefix: Path) -> str | None:
    """Predict the exact installed-file refusal without importing any native module."""
    design = read(REPO / inputs.TERMINAL_DESIGN)
    controls = read(REPO / inputs.TERMINAL_CONTROL_INPUTS)
    installed = (design["installed_source_binary_sha256"] | inputs.TERMINAL_INSTALLED_EXTRA
                 | controls["qualification_backend"]["source_sha256"])
    for name, pin in installed.items():
        try:
            path = inputs.safe_file(prefix, name)
        except ValueError as error:
            assert str(error) in {"E37: missing diagnostic input", "E37: linked diagnostic input",
                                  "E37: linked diagnostic root"}
            return f"ValueError: {error}"
        if hashlib.sha256(path.read_bytes()).hexdigest() != pin:
            return "ValueError: E37: E43 installed source or binary changed"
    return None


def test_retained_terminal_saved_admission_is_cold_and_native_free(tmp_path: Path) -> None:
    """Portable custody plus exact incompatibility refusal; compatible hosts replay positively."""
    assert_terminal_plan(static_terminal_plan())
    output, process = cold_retained_terminal(tmp_path)
    assert process.stdout == b"static-science-imports:0\n"
    refusal = installed_terminal_refusal(Path(sys.prefix))
    if refusal is None:
        assert process.returncode == 0, process.stderr.decode()
        assert_terminal_plan(read(output))
    else:
        assert process.returncode != 0
        assert process.stderr.decode().splitlines()[-1] == refusal
        assert not output.exists()


@pytest.mark.archive
def test_strict_historical_terminal_saved_positive(tmp_path: Path) -> None:
    """Preserve the unmodified positive scientific admission on its compatible build."""
    output, process = cold_retained_terminal(tmp_path)
    assert process.returncode == 0, process.stderr.decode()
    assert_terminal_plan(read(output))


def test_actual_cold_terminal_saved_accepts_artificial_boundary(tmp_path: Path) -> None:
    from test_native_terminal_entry import terminal_entry

    entry = terminal_entry.__wrapped__(tmp_path)
    output = tmp_path / "artificial-saved.json"
    process = entry.invoke("saved", output)
    assert process.returncode == 0, process.stderr.decode()
    plan = read(output)
    assert plan["terminal_design_sha256"] == "d" * 64
    assert plan["arcs"] == ["departure-burn", "day-coast"]
    assert plan["native_observation"] == "adjacent-saved-keys"
    assert plan["direct_internal_observation"] is plan["scientific_closure"] is False


@pytest.mark.parametrize("damage", ["archive", "history", "binary"])
def test_retained_terminal_authentication_reports_distinct_first_faults(
    damage: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Challenge production admission at three independently controlled data boundaries."""
    design = read(REPO / inputs.TERMINAL_DESIGN)
    if damage == "archive":
        name = next(iter(design["retained_inputs_sha256"]))
        changed = tmp_path / "changed-retained-input"
        raw = (REPO / name).read_bytes()
        changed.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        original_safe_file = inputs.safe_file

        def redirected(root: Path, relative: str) -> Path:
            return changed if root == REPO and relative == name else original_safe_file(root, relative)

        monkeypatch.setattr(inputs, "safe_file", redirected)
        with pytest.raises(ValueError, match="^E37: E43 retained input changed$"):
            inputs.admit_terminal(REPO)
    elif damage == "history":
        empty = tmp_path / "empty-history"
        subprocess.run(["git", "init", "-q", str(empty)], check=True)
        absent = subprocess.run(["git", "-C", str(empty), "cat-file", "-e",
                                 inputs.TERMINAL_OLD_HEAD + "^{commit}"], capture_output=True, check=False)
        assert absent.returncode != 0
        original_check_output = subprocess.check_output

        def missing_object(command: list[str]) -> bytes:
            assert command[:2] == ["git", "-C"] and command[3] == "show"
            return original_check_output([*command[:2], str(empty), *command[3:]], stderr=subprocess.PIPE)

        monkeypatch.setattr(inputs.subprocess, "check_output", missing_object)
        with pytest.raises(subprocess.CalledProcessError) as caught:
            inputs.admit_terminal(REPO)
        assert caught.value.returncode == 128
        assert caught.value.cmd[-1].startswith(inputs.TERMINAL_OLD_HEAD + ":")
        assert inputs.TERMINAL_OLD_HEAD.encode() in caught.value.stderr
        assert (b"invalid object name" in caught.value.stderr
                or b"does not exist" in caught.value.stderr)
    else:
        # Other installed digests are controlled inputs to isolate the kernel
        # comparison on every architecture. The challenged kernel is actual
        # changed file bytes, hashed by the unmodified production hash routine.
        controls = read(REPO / inputs.TERMINAL_CONTROL_INPUTS)
        installed = (design["installed_source_binary_sha256"] | inputs.TERMINAL_INSTALLED_EXTRA
                     | controls["qualification_backend"]["source_sha256"])
        prefix = tmp_path / "artificial-installed-boundary"
        kernel = prefix / "lib/python3.12/site-packages/tudatpy/kernel.so"
        for name in installed:
            path = prefix / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"explicit artificial dependency-boundary bytes\n")
        kernel.write_bytes(b"mutated artificial native binary\n")
        original_sha = inputs.file_sha256
        hashed_kernel: list[Path] = []

        def installed_digest(path: Path) -> str:
            if path == kernel:
                hashed_kernel.append(path)
                return original_sha(path)
            if path.is_relative_to(prefix):
                return installed[path.relative_to(prefix).as_posix()]
            return original_sha(path)

        monkeypatch.setattr(inputs, "sys", SimpleNamespace(prefix=str(prefix)))
        monkeypatch.setattr(inputs, "file_sha256", installed_digest)
        with pytest.raises(ValueError, match="^E37: E43 installed source or binary changed$"):
            inputs.admit_terminal(REPO)
        assert hashed_kernel == [kernel]


def test_terminal_scope_preserves_physical_plan_and_binds_new_measurement() -> None:
    trial = read(REPO / "docs/adr/experiments/0445/campaign/observations/case-00000039/pair/trial.json")
    bundle = {"trial": trial, "burn": {"science": "immutable"},
              "last_accepted": "case-00000030", "terminal_design_sha256": "a" * 64}
    old = workflow.saved_plan(bundle)
    new = workflow.saved_plan(bundle, terminal=True)
    assert {key: new[key] for key in old} == old
    assert new["terminal_design_sha256"] == "a" * 64
    changed = deepcopy(bundle)
    changed["terminal_design_sha256"] = "b" * 64
    assert digest(workflow.saved_plan(changed, terminal=True)) != digest(new)
    assert workflow.saved_plan(changed) == old


def test_terminal_cannot_relabel_the_consumed_e42_qualification() -> None:
    raw = encode({"schema": SCHEMA, **dict.fromkeys(FLAGS, True), "retained_executed": False})
    with pytest.raises(ValueError, match="encoding/schema"):
        receipt(raw, digest({"schema": SCHEMA, **dict.fromkeys(FLAGS, True),
                             "retained_executed": False}), {}, terminal=True)
