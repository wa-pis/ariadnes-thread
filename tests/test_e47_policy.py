"""E47 shared physical controller, measured trust decisions and cold entry."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e41 import continuation as c, numerics as n
from space_nav.research_e41.storage import trial_at
from space_nav.research_e47 import optimization, policy, trust
from test_e46_continuation_controller import Store
from test_e47_model import _fixture, _matrices, _row

Record = dict[str, Any]


class EndpointStore(Store):
    """Artificial evaluator; production controller and gates stay real."""

    def _record(self, ref: str, raw: list[str], role: str, frozen: list[str] | None) -> str:
        z = tuple((float.fromhex(v) - float.fromhex(a)) / d
                  for v, a, d in zip(raw, self.center, n.D, strict=True))
        left, right = _matrices()
        factor = 0.9 if getattr(self, "nonlinear", False) else 1.0
        value = _row(tuple(100.0 + factor * n._dot(row, z) for row in left),
                     tuple(factor * n._dot(row, z) for row in right))
        value["cutoff"] = frozen if frozen is not None else n.words((0.0,) * 6 + (1500.0,))
        trial = trial_at(raw, self.bundle["anchor"], self.base)
        assert trial is not None
        value["trial"] = trial.record()
        self.records[ref] = {"raw": raw, "role": role, "frozen": frozen, "row": value}
        return ref


@pytest.mark.parametrize(("first", "unresolved"), [(False, False), (True, False), (False, True)])
def test_shared_controller_retains_pair_then_stops(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, first: bool, unresolved: bool) -> None:
    response, center, _ = _fixture()
    center = n.words((0.0, 0.0, 100.0, 0.0, 0.0, 100.0, 0.0))
    base = {"seed": {"initial_mass_kg_hex": (2000.0).hex(), "dry_mass_kg_hex": (500.0).hex()},
            "mass_rate": (1.0).hex()}
    bundle = {"anchor": {"epochs_tdb_s_hex": n.words((0.0, 100.0, 1000.0, 9900.0, 10000.0))}}
    store = EndpointStore(center, bundle, base)
    store.records["baseline-T3"]["frozen"] = store.records["baseline-T2"]["row"]["cutoff"]
    store.records["baseline-T3"]["row"]["cutoff"] = store.records["baseline-T2"]["row"]["cutoff"]
    store.nonlinear = not first and not unresolved
    if unresolved:
        original = c.models.secant_resolution
        # Inject a represented-secant diagnostic fault. Actual tiny-word
        # arithmetic is checked separately in test_e47_model; this regression
        # verifies controller routing cannot purchase a full refresh first.
        monkeypatch.setattr(c.models, "secant_resolution",
                            lambda *args: original(*args) | {"resolved": False})

    class SelectedPolicy(policy.Policy):
        first_experiment = first
    initial = {"center_hex": center, "t2": "baseline-T2", "t3": "baseline-T3",
               "model": response, "radius_hex": (2.0).hex()}
    result = c.drive(tmp_path, bundle, base, store, initial,
                     solver=optimization.solve, policy=SelectedPolicy())
    assert result["accepted_steps"] == 1
    assert result["outcome"] == ("first-experiment-complete" if first
                                  else "targeted-model-validation-required")
    assert [role for role, _ in store.calls] == ["T2", "T3"]
    store.observe = lambda *args: pytest.fail("cold audit dispatched")
    assert c.audit(tmp_path, bundle, base, store, policy=SelectedPolicy()) == result
    event = json.loads((tmp_path / "events/event-00000000.json").read_bytes())
    assert event["next_model"]["validation_required"] is not first
    assert not event["next_model"]["validation_plan"]["automatic_dispatch"]
    if unresolved:
        assert event["next_model"]["validation_plan"]["kind"] == "represented-secant-check"
        assert event["next_model"]["validation_plan"]["new_observations"] == 0


@pytest.mark.parametrize("classification", ["numerical-error", "unsuitable-direction",
                                          "unreliable-linear-model", "physical-infeasibility"])
def test_declined_solver_direction_does_not_halve_radius(classification: str) -> None:
    dom = n.Domain((0.0, 0.0, 20.0, 0.0, 0.0, 20.0, 0.0),
                   (0.0, 20.0, 100.0, 980.0, 1000.0), 2000.0, 500.0, 1.0)
    proposal = {"admitted": False, "classification": classification, "reason": classification}
    result = trust.transition(2.0, proposal, {"confirmed": False}, dom)
    assert result["radius"] == 2.0 and not result["changed"]
    assert result["classification"] == classification and result["action"] == "stop"


def test_actual_signed_prediction_error_is_measured_independently() -> None:
    response, center, before = _fixture()
    dom = n.Domain(n.decode(center, 7), (0.0, 20.0, 100.0, 980.0, 1000.0), 2000.0, 500.0, 1.0)
    proposal = optimization.solve(response, before, dom, 0.25)
    assert proposal["admitted"]
    z = n.decode(proposal["offset_hex"], 7)
    left, right = _matrices()
    after = _row(tuple(100.0 + n._dot(row, z) for row in left), tuple(n._dot(row, z) for row in right))
    result = trust.step_result(before, after, response, proposal)
    assert result["confirmed"]
    assert max(result["prediction_error_norms"]) < 1e-11
    assert not result["uncertainty_is_rigorous_bound"]


def test_actual_cold_entry_static_proposal_check_and_tamper(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[1]
    saved = repo / "docs/adr/experiments/0460/observed-e46.json"
    pin = hashlib.sha256(saved.read_bytes()).hexdigest()
    output = tmp_path / "proposal"
    guard = """import builtins, runpy, sys
original = builtins.__import__
blocked = {'tudatpy', 'spiceypy'} | (set() if sys.argv[1] == 'propose' else {'numpy', 'scipy'})
def guarded(name, *args, **kwargs):
    if name.split('.')[0] in blocked:
        raise AssertionError('forbidden scientific import ' + name)
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
sys.argv = ['space_nav.research_e47', *sys.argv[1:]]
runpy.run_module('space_nav.research_e47', run_name='__main__')
"""
    command = [sys.executable, "-I", "-c", guard]
    for mode, target in (("static", tmp_path / "static.json"), ("propose", output), ("check", output)):
        result = subprocess.run(command + [mode, str(target), str(repo), str(saved), pin],
                                capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
    receipt = json.loads((output / "proposal.json").read_bytes())
    assert not receipt["retained_execution_authorized"]
    # Measured working-source pins survive later documentation/Q publication.
    # The prior actual commit is provenance; every source/runtime pin stays exact.
    receipt["head"] = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD^"], text=True).strip()
    (output / "proposal.json").write_bytes(encode(receipt))
    result = subprocess.run(command + ["check", str(output), str(repo), str(saved), pin],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    unchanged = json.loads((output / "proposal.json").read_bytes())
    receipt["sources"]["src/space_nav/research_e47/model.py"] = "0" * 64
    (output / "proposal.json").write_bytes(encode(receipt))
    result = subprocess.run(command + ["check", str(output), str(repo), str(saved), pin],
                            capture_output=True, text=True, check=False)
    assert result.returncode != 0 and "identity differs" in result.stderr
    receipt = unchanged
    receipt["proposal"]["offset_hex"][0] = (0.0).hex()
    (output / "proposal.json").write_bytes(encode(receipt))
    result = subprocess.run(command + ["check", str(output), str(repo), str(saved), pin],
                            capture_output=True, text=True, check=False)
    assert result.returncode != 0 and "differs" in result.stderr


@pytest.mark.parametrize("recorded", ["0" * 40, "BAD", True])
def test_saved_check_refuses_invalid_or_unknown_measured_revision(recorded: object) -> None:
    from space_nav.research_e47.__main__ import measured_revision

    with pytest.raises(ValueError, match="measured revision"):
        measured_revision(Path(__file__).resolve().parents[1], recorded)


def test_measured_revision_accepts_metadata_descendant_and_refuses_unrelated_commit(tmp_path: Path) -> None:
    from space_nav.research_e47.__main__ import measured_revision

    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(tmp_path),
            "-c", "user.name=E47 artificial control", "-c", "user.email=e47@example.invalid",
            "-c", "commit.gpgsign=false", *args], stderr=subprocess.DEVNULL, text=True).strip()

    git("init")
    (tmp_path / "source.py").write_text("UNCHANGED = True\n")
    git("add", "source.py")
    git("commit", "-m", "measured executable")
    recorded = git("rev-parse", "HEAD")
    (tmp_path / "qualification.json").write_text('{"metadata_only":true}\n')
    git("add", "qualification.json")
    git("commit", "-m", "publish metadata")
    measured_revision(tmp_path, recorded)
    unrelated = git("commit-tree", "HEAD^{tree}", "-m", "independent history")
    with pytest.raises(ValueError, match="not an ancestor"):
        measured_revision(tmp_path, unrelated)


@pytest.mark.parametrize("kind", ["strong", "poor-vector", "nonlinear", "surrogate", "ineligible", "native"])
def test_measured_prediction_quality_controls_radius(kind: str) -> None:
    dom = n.Domain((0.0, 0.0, 100.0, 0.0, 0.0, 100.0, 0.0),
                   (0.0, 100.0, 1000.0, 9900.0, 10000.0), 2000.0, 500.0, 1.0)
    proposal = {"admitted": True, "offset_hex": n.words((2.0,) + (0.0,) * 6)}
    result = {"confirmed": kind in ("strong", "poor-vector"), "local_capture_eligible": True,
        "mass_gate_pass": True, "cutoff_reserve_kg": 100.0,
        "initial_block_closed": [False, False], "fraction_of_prediction": [1.0, 1.0],
        "prediction_error_norms": [0.1, 0.1], "relative_prediction_errors": [0.1, 0.1],
        "empirical_directional_uncertainty": [0.01, 0.01], "current_observed_model": True,
        "refusal": None}
    if kind in ("poor-vector", "nonlinear", "surrogate"):
        result["relative_prediction_errors"] = [0.8, 0.8]
    if kind == "surrogate":
        result["current_observed_model"] = False
    if kind == "ineligible":
        result["local_capture_eligible"] = False
    if kind == "native":
        del result["prediction_error_norms"]
        result["refusal"] = "native-blocked"
    decision = trust.transition(2.0, proposal, result, dom)
    if kind == "strong":
        assert decision["radius"] == 4.0
    elif kind == "nonlinear":
        assert decision["radius"] == pytest.approx(2.0 * (0.25 / 0.8) ** 0.5)
        assert decision["action"] == "stop"
        assert decision["nonlinearity_attribution_is_conditional"]
    else:
        assert decision["radius"] == 2.0
    if kind in ("surrogate", "ineligible", "native"):
        assert decision["action"] == "stop"
