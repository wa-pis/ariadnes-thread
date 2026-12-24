"""Independent artificial primitive and custody refusals for E45 qualification."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest

from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch import ignition_contract, ignition_entry
from space_nav.research_native_epoch.ignition_controls_audit import audit_primitive, _origin
from ignition_entry_data import primitive, origin_challenge, synthetic_bundle

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def authority(tmp_path: Path) -> tuple[dict, dict, dict]:
    bundle, raw = synthetic_bundle(tmp_path)
    return bundle["native_control_inputs"], ignition_entry.bridge(raw, bundle), bundle["plan"]


@pytest.mark.parametrize("profile", ignition_contract.PROFILE_IDS)
@pytest.mark.parametrize("kind", ["time", "zero-ode"])
@pytest.mark.parametrize("index", [1, 24, 25, 99, 100, 4397])
def test_primitive_actual_words_and_domain(authority: tuple[dict, dict, dict], profile: str,
                                           kind: str, index: int) -> None:
    data, bridge, plan = authority
    segment, sources = plan["segments"][index], {"fixture-source": "f"*64}
    item = primitive(data, kind, index-1, profile, sources, bridge, segment=segment)
    proof = audit_primitive(item, kind=kind, ordinal=index-1, segment=segment, outside=None,
        profile=profile, frozen=data, frozen_sha256=ignition_contract.CONTROL_INPUTS_SHA256,
        sources=sources, bridge=bridge)
    assert proof["qualified"] is True
    assert proof["direct_internal_observation"] is False


@pytest.mark.parametrize("field", ["identity", "settings", "state", "ordinal", "bridge", "capsule", "history"])
def test_primitive_does_not_accept_summary_or_tampered_operands(authority: tuple[dict, dict, dict], field: str) -> None:
    data, bridge, plan = authority
    profile, sources, segment = ignition_contract.PROFILE_IDS[0], {"fixture-source": "f"*64}, plan["segments"][100]
    item = primitive(data, "time", 99, profile, sources, bridge, segment=segment)
    if field == "identity":
        item["identity"]["stage"] = "E44.2"
    elif field == "settings":
        item["capsule"]["settings"]["before"]["constructor"]["settings"]["initial_step_s"] *= 2
    elif field == "state":
        item["history"][-1]["local_si_hex"] = list(item["history"][-1]["local_si_hex"])
        item["history"][-1]["local_si_hex"][-1] = 1999.0.hex()
    elif field == "ordinal":
        item["epoch_witnesses"][-1]["ordinal"] += 1
    elif field == "bridge":
        bridge = deepcopy(bridge)
        bridge["qualified"] = False
    elif field == "capsule":
        item["capsule"]["capture"]["status"] = "capture-incomplete"
    else:
        item["history"] = list(reversed(item["history"]))
    with pytest.raises((ValueError, KeyError, TypeError)):
        audit_primitive(item, kind="time", ordinal=99, segment=segment, outside=None,
            profile=profile, frozen=data, frozen_sha256=ignition_contract.CONTROL_INPUTS_SHA256,
            sources=sources, bridge=bridge)


@pytest.mark.parametrize("index", [0, 1])
def test_original_outside_refusals_remain_required(authority: tuple[dict, dict, dict], index: int) -> None:
    data, bridge, _ = authority
    outside, profile, sources = data["outside_time_controls"][index], ignition_contract.PROFILE_IDS[0], {"fixture-source": "f"*64}
    item = primitive(data, "time", 0, profile, sources, bridge, outside=outside)
    proof = audit_primitive(item, kind="time", ordinal=0, segment=None, outside=outside,
        profile=profile, frozen=data, frozen_sha256=ignition_contract.CONTROL_INPUTS_SHA256,
        sources=sources, bridge=bridge)
    assert proof["qualified"] is True
    assert proof["epoch_gate_passed"] is False
    item["original_error"] = None
    with pytest.raises(ValueError):
        audit_primitive(item, kind="time", ordinal=0, segment=None, outside=outside,
            profile=profile, frozen=data, frozen_sha256=ignition_contract.CONTROL_INPUTS_SHA256,
            sources=sources, bridge=bridge)


@pytest.mark.parametrize("index", range(9))
def test_native_origin_readback_and_refusal_cannot_be_relabelled(index: int) -> None:
    data = read(ROOT/ignition_contract.CONTROL_INPUTS_PATH)
    descriptor = data["origin_challenge_ids"][index]
    item = origin_challenge(data, descriptor)
    _origin(item, descriptor, data)
    changed = deepcopy(item)
    changed["slot"] = 0
    with pytest.raises(ValueError):
        _origin(changed, descriptor, data)
