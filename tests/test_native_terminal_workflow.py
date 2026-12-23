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


def test_retained_terminal_saved_admission_is_cold_and_native_free(tmp_path: Path) -> None:
    """The real retained-domain static path authenticates bytes before science."""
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
