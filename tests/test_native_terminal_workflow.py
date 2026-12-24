"""Saved-only E43 admission and explicit campaign authority boundaries."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import subprocess
import sys

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch import inputs, workflow
from space_nav.research_native_epoch.__main__ import FLAGS, SCHEMA, receipt

REPO = Path(__file__).resolve().parents[1]


@pytest.mark.archive
def test_retained_terminal_saved_admission_is_cold_and_native_free(tmp_path: Path) -> None:
    """Positive admission requires the historical E43-qualified source checkout."""
    wrapper = tmp_path / "saved.py"
    wrapper.write_text(
        "import sys\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy'):\n"
        "   raise AssertionError('static admission imported science: '+fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        "from space_nav.research_native_epoch.__main__ import main\nmain()\n"
        "assert not any(k.split('.')[0] in ('tudatpy','spiceypy','scipy') for k in sys.modules)\n"
    )
    output = tmp_path / "saved.json"
    process = subprocess.run([sys.executable, "-IB", str(wrapper), "saved", str(output),
                              str(REPO), "--terminal"], capture_output=True, check=False)
    assert process.returncode == 0, process.stderr.decode()
    plan = read(output)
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


def cold_saved(tmp_path: Path, selector: str) -> tuple[Path, subprocess.CompletedProcess[bytes]]:
    """Use actual retained admission with science forbidden on success and refusal."""
    wrapper = tmp_path / "saved.py"
    wrapper.write_text(
        "import sys\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):\n"
        "   raise AssertionError('static admission imported science: '+fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        "from space_nav.research_native_epoch.__main__ import main\n"
        "try:\n main()\nfinally:\n"
        " assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)\n"
        " print('static-science-imports:0', flush=True)\n"
    )
    output = tmp_path / "saved.json"
    process = subprocess.run([sys.executable, "-IB", str(wrapper), "saved", str(output),
                              str(REPO), selector], stdin=subprocess.DEVNULL, capture_output=True, check=False)
    return output, process


def test_current_checkpoint_sources_cannot_enter_consumed_terminal_scope(tmp_path: Path) -> None:
    output, process = cold_saved(tmp_path, "--terminal")
    assert process.returncode != 0
    assert process.stderr.decode().splitlines()[-1] == (
        "ValueError: E37: unrelated E43 source addition or removal")
    assert process.stdout == b"static-science-imports:0\n"
    assert not output.exists()
    assert {path.name for path in tmp_path.iterdir()} == {"saved.py"}


@pytest.mark.archive
def test_current_checkpoint_saved_entry_is_cold_and_native_free(tmp_path: Path) -> None:
    output, process = cold_saved(tmp_path, "--checkpoint-ladder")
    assert process.returncode == 0, process.stderr.decode()
    assert process.stdout == b"static-science-imports:0\n"
    plan = read(output)
    trial = read(REPO / "docs/adr/experiments/0445/campaign/observations/case-00000039/pair/trial.json")
    design = read(REPO / "docs/adr/experiments/0450-exact-hour-coast-design.json")
    assert plan["schema"] == "ariadna-e44-checkpoint-plan-v1"
    assert plan["method_id"] == "exact-hour-checkpoint-coast-v1"
    assert plan["design_sha256"] == "32c7aee4459b93c9731c890d3f5d3ee12c6adc2aa2d12619b5722ad14ec77d22"
    assert plan["trial"] == {key: trial[key] for key in ("controls_hex", "epochs", "phase_hex")}
    assert plan["profiles"] == design["profiles"]
    assert plan["origin_name"] == "AriadnaResearchOrigin1"
    assert plan["segments_per_complete_profile"] == 25
    assert plan["maximum_recipe_attempts_if_all_reached"] == 50
    segments = plan["segments"]
    assert [segment["index"] for segment in segments] == list(range(25))
    assert segments[0]["name"] == "departure-burn" and segments[0]["origin_slot"] == 0
    assert segments[0]["start_epoch_tdb_s_hex"] == trial["epochs"][0]
    assert segments[0]["end_epoch_tdb_s_hex"] == trial["epochs"][1]
    assert [segment["origin_slot"] for segment in segments[1:]] == [1]*24
    assert [segment["target_native"] for segment in segments[1:]] == [
        stop["native_constructor"] for stop in design["schedule"]["coast_stops"]]
    assert all(current["start_epoch_tdb_s_hex"] == previous["end_epoch_tdb_s_hex"]
               for previous, current in zip(segments, segments[1:]))
    assert segments[-1]["end_epoch_tdb_s_hex"] == trial["epochs"][2]
    assert plan["target_closure"] is plan["physical_validation"] is False
    assert plan["compatibility"]["review_required"] is True
    assert {path.name for path in tmp_path.iterdir()} == {"saved.py", "saved.json"}


def test_ignition_sources_cannot_enter_consumed_checkpoint_scope(tmp_path: Path) -> None:
    """Current E45 sources must not silently broaden historical E44 authority."""
    output, process = cold_saved(tmp_path, "--checkpoint-ladder")
    assert process.returncode != 0
    assert process.stderr.decode().splitlines()[-1] == "ValueError: E37: E44 unrelated executable source change"
    assert process.stdout == b"static-science-imports:0\n"
    assert not output.exists()
