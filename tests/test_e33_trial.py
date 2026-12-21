"""Artificial E33 choreography, first refusal custody and cold whole-trial audit."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav import trajectory
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e33 import admission, audit, trial
from space_nav.research_e33.tnw_capture import BindingEvidence, CaptureCampaign
from space_nav.research_precision_profiles import IntegrationProfileId, get_profile
from test_e33_admission import _periapsis, _resources

_ROOT = Path(__file__).resolve().parents[1]
_ZERO = (0.0, 0.0, 0.0)


@pytest.fixture(scope="module")
def seed() -> admission.FrozenSeed:
    saved = admission.load_archive(_ROOT)
    resources = _resources(saved)
    return admission.prepare_seed(saved, resources, expected_resources_sha256=resources.sha256,
                                  element_converter=_periapsis)


def _hex(*values: float) -> list[str]:
    return [value.hex() for value in values]


def _campaign(seed: admission.FrozenSeed, directory: Path) -> CaptureCampaign:
    def probe(bodies: Any, coupled: Any, origin: str, central: str, epoch: float) -> BindingEvidence:
        assert coupled.origin == origin and coupled.epoch == epoch
        state = bodies.get("Spacecraft").state
        reference = coupled.reference
        return BindingEvidence(
            seed.resources.qualification_sha256, origin, (*state[:3], *_ZERO),
            state, bodies.get(central).state, reference,
        )

    return CaptureCampaign(
        directory, candidate_id=seed.candidate.candidate_id, inputs_sha256=seed.sha256,
        command_sha256=seed.controls_sha256, qualification_sha256=seed.resources.qualification_sha256,
        binding_probe=probe,
    )


def _fake_profile(
    seed: admission.FrozenSeed, profile: IntegrationProfileId, capture: CaptureCampaign, *,
    refuse: bool = False, miss: bool = False, epoch_drift: bool = False,
) -> dict[str, Any]:
    state, mass = seed.initial_state_si, seed.initial_mass_kg
    flow = seed.scenario.spacecraft.max_thrust_n / (9.80665 * seed.scenario.spacecraft.isp_s)
    receipts: list[dict[str, str]] = []
    arcs: list[dict[str, Any]] = []
    row: dict[str, Any] = {
        "profile": profile, "outcome": "completed", "reason": None,
        "attempted_arcs": 3, "completed_arcs": 3, "checked_state_count": 8,
        "settings": get_profile(profile).settings(), "native_epochs": receipts,
        "origin_ledger": {
            "mode": "arc-start-constant-inertial", "origin_rule": "incoming-canonical-ssb-position-v1",
            "global_origin": "SSB", "orientation": "J2000", "arcs": arcs,
        },
    }
    for index, role in enumerate(("departure-burn", "coast", "arrival-burn")):
        start, end = seed.epochs_tdb_s[index:index + 2]
        origin = f"AriadnaResearchOrigin{index}"
        arc = {
            "arc": role, "origin_name": origin, "origin_position_m_hex": _hex(*state[:3]),
            "initial_epoch_tdb_s_hex": start.hex(), "initial_local_state_si_hex": _hex(*_ZERO, *state[3:], mass),
            "terminal_local_state_si_hex": None,
        }
        arcs.append(arc)
        if index != 1:
            burn = "arrival" if index == 2 else "departure"
            body = "Mars" if index == 2 else "Moon"
            state_body = SimpleNamespace(state=state)
            reference = (state[0]-2, *state[1:4], state[4]-3, state[5])
            center = SimpleNamespace(state=reference)
            bodies = SimpleNamespace(
                get={"Spacecraft": state_body, body: center}.__getitem__,
                global_frame_origin=lambda: "SSB", global_frame_orientation=lambda: "J2000",
            )
            handle = capture.for_arc(profile, burn)
            base = 3 if index else 0
            callback = trajectory._build_tnw_direction_callback(
                seed.candidate.candidate_id, bodies, burn, seed.controls[base], seed.controls[base+1],
                refusal_recorder=handle,
            )
            handle.arm(
                bodies=bodies, coupled=SimpleNamespace(origin=origin, epoch=start, reference=reference),
                origin_name=origin, origin_position_m=state[:3], initial_state=state,
                local_state=(*_ZERO, *state[3:]), epoch_tdb_s=start,
            )
            callback(start)
            if refuse:
                state_body.state = (state[0], *state[1:3], state[3]+3, state[4]-3, state[5])
                try:
                    callback(start)
                except TrajectoryRefinementError as error:
                    capture.remember_error(
                        profile=profile, arc=role, native_arc_started=True, error=error,
                        partial_boundaries=[{
                            "label": "departure-ignition", "epoch_tdb_s_hex": start.hex(),
                            "state_si_hex": _hex(*state), "mass_kg_hex": mass.hex(),
                        }],
                    )
                    row.update(outcome="aborted", reason=str(error), attempted_arcs=1, completed_arcs=0)
                    handle.close()
                    return row
                raise AssertionError("artificial radial case did not refuse")
            handle.close()
            mass -= flow * seed.controls[base+2]
        position = state[:3]
        if index == 2:
            endpoint = seed.target_state_si
            if miss:
                endpoint = (endpoint[0] + 30_000.0, *endpoint[1:])
            local = (*(a-b for a, b in zip(endpoint[:3], position, strict=True)), *endpoint[3:])
        else:
            local = (1.0, 2.0, 3.0, *state[3:])
        arc["terminal_local_state_si_hex"] = _hex(*local, mass)
        arc["terminal_epoch_tdb_s_hex"] = end.hex()
        if index == 0:
            receipts.append({"scheduled": start.hex(), "actual": start.hex()})
        receipts.append({"scheduled": end.hex(), "actual": end.hex()})
        state = (*(a+b for a, b in zip(position, local[:3], strict=True)), *local[3:])
    if epoch_drift:
        receipts[2]["actual"] = receipts[1]["actual"]
    return row


def _audit(seed: admission.FrozenSeed, evidence: trial.TrialEvidence) -> dict[str, Any]:
    return audit.audit_trial(
        evidence.raw, seed=seed.as_record(), expected_seed_sha256=seed.sha256,
        expected_trial_sha256=evidence.sha256, witness=evidence.witness,
    )


@pytest.mark.parametrize("miss", [False, True])
def test_ordered_pair_and_independent_common_target(
    seed: admission.FrozenSeed, tmp_path: Path, miss: bool,
) -> None:
    campaign = _campaign(seed, tmp_path)
    visited: list[IntegrationProfileId] = []

    def evaluator(same: admission.FrozenSeed, profile: IntegrationProfileId, capture: CaptureCampaign) -> dict[str, Any]:
        assert same is seed and capture is campaign
        visited.append(profile)
        return _fake_profile(same, profile, capture, miss=miss)

    result = trial.run_trial(seed, campaign, evaluate=evaluator)
    assert visited == [audit.T2, audit.T3], json.loads(result.raw)["first_error"]
    verdict = _audit(seed, result)
    assert verdict["completed_pair"] is True
    assert verdict["boundary_agreement"] == [True] * 4
    assert verdict["closure_by_profile"] == [not miss, not miss]
    assert verdict["capture"]["status"] == "no-observed-refusal"
    with pytest.raises(ValueError, match="consumed"):
        trial.run_trial(seed, campaign, evaluate=evaluator)


def test_t2_native_coepoch_drift_blocks_t3(seed: admission.FrozenSeed, tmp_path: Path) -> None:
    def evaluator(same: admission.FrozenSeed, profile: IntegrationProfileId, capture: CaptureCampaign) -> dict[str, Any]:
        assert profile == audit.T2
        return _fake_profile(same, profile, capture, epoch_drift=True)

    evidence = trial.run_trial(seed, _campaign(seed, tmp_path), evaluate=evaluator)
    row = json.loads(evidence.raw)
    assert row["initializer"] is None and len(row["profiles"]) == 1
    assert "exact native epoch" in row["first_error"]["message"]
    with pytest.raises(ValueError, match="exact native epoch"):
        _audit(seed, evidence)


@pytest.mark.parametrize("lose_witness", [False, True])
def test_first_refusal_blocks_t3_and_is_checked_independently(
    seed: admission.FrozenSeed, tmp_path: Path, lose_witness: bool,
) -> None:
    campaign = _campaign(seed, tmp_path)

    def evaluator(same: admission.FrozenSeed, profile: IntegrationProfileId, capture: CaptureCampaign) -> dict[str, Any]:
        assert profile == audit.T2
        result = _fake_profile(same, profile, capture, refuse=True)
        if lose_witness:
            capture.sidecar_path.write_bytes(b"corrupt")
        return result

    evidence = trial.run_trial(seed, campaign, evaluate=evaluator)
    verdict = _audit(seed, evidence)
    assert verdict["completed_pair"] is False
    assert verdict["first_error"]["causes"][-1]["type"] == "ValueError"
    if lose_witness:
        assert evidence.witness is None and verdict["capture"]["status"] == "incomplete-capture"
    else:
        assert verdict["capture"]["status"] == "witnessed-first-refusal"
        assert verdict["capture"]["audit"]["invocation"]["callback_ordinal"] == 1
        for field in ("basis", "scope", "partial state"):
            tampered = deepcopy(json.loads(evidence.raw))
            if field == "basis":
                tampered["first_error"]["basis_refusal"]["message"] = "different cause"
                match = "original exception"
            elif field == "scope":
                tampered["capture"].update(status="armed", sidecar_sha256=None)
                match = "inconsistent consumed basis refusal"
            else:
                tampered["first_error"]["partial_boundaries"][0]["mass_kg_hex"] = "0x1.0p+0"
                match = "partial boundaries differ"
            tampered["capture"]["first_error"] = tampered["first_error"]
            raw = encode(tampered)
            with pytest.raises(ValueError, match=match):
                audit.audit_trial(
                    raw, seed=seed.as_record(), expected_seed_sha256=seed.sha256,
                    expected_trial_sha256=hashlib.sha256(raw).hexdigest(),
                    witness=None if field == "scope" else evidence.witness,
                )



def test_cold_trial_audit_uses_no_producer_or_native_modules(
    seed: admission.FrozenSeed, tmp_path: Path,
) -> None:
    def evaluator(same: admission.FrozenSeed, profile: IntegrationProfileId, capture: CaptureCampaign) -> dict[str, Any]:
        return _fake_profile(same, profile, capture, refuse=True)

    campaign = _campaign(seed, tmp_path)
    evidence = trial.run_trial(seed, campaign, evaluate=evaluator)
    script = """
import importlib.abc
import runpy
import sys
sys.path.insert(0, sys.argv.pop(1))
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.startswith(('tudatpy', 'spiceypy', 'space_nav.trajectory', 'space_nav.research_propagation',
                                 'space_nav.research_e33.trial', 'space_nav.research_e33.tnw_capture')):
            raise AssertionError('cold audit loaded producer or native module: ' + fullname)
sys.meta_path.insert(0, Guard())
runpy.run_module('space_nav.research_e33.audit', run_name='__main__')
"""
    (tmp_path / "seed.json").write_bytes(encode(seed.as_record()))
    (tmp_path / "trial.json").write_bytes(evidence.raw)
    receipt = tmp_path / "audit.json"
    call = subprocess.run(
        [sys.executable, "-c", script, str(_ROOT / "src"),
         "--seed", str(tmp_path / "seed.json"), "--seed-sha256", seed.sha256,
         "--trial", str(tmp_path / "trial.json"), "--trial-sha256", evidence.sha256,
         "--witness", str(campaign.sidecar_path), "--receipt", str(receipt)],
        capture_output=True, text=True, check=False,
    )
    assert call.returncode == 0, call.stderr
    verdict = json.loads(receipt.read_bytes())
    assert verdict["trial_sha256"] == evidence.sha256
    assert verdict["capture"]["status"] == "witnessed-first-refusal"
