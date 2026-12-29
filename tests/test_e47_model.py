"""Independent affine endpoint oracles and retained-response E47 checks."""
from __future__ import annotations

import builtins
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e41 import continuation_model as old, numerics as n
from space_nav.research_e47 import model as m

Record = dict[str, Any]


def _matrices() -> tuple[list[list[float]], list[list[float]]]:
    left = [[0.0] * 7 for _ in range(6)]
    right = [[0.0] * 7 for _ in range(6)]
    for i, axis in enumerate((0, 1, 2, 5)):
        left[i][axis] = 10.0
    right[4][3], right[5][4] = -10.0, -10.0
    # Arrival steering really influences reverse position; it is not a zero.
    right[0][3] = 0.5
    right[2][6] = 0.25
    return left, right


def _row(left: tuple[float, ...], right: tuple[float, ...]) -> Record:
    a = tuple(v * n.PROFILE_GATES[i // 3] for i, v in enumerate(left)) + (1000.0,)
    b = tuple(v * n.PROFILE_GATES[i // 3] for i, v in enumerate(right)) + (1000.0,)
    difference = tuple(x - y for x, y in zip(a, b, strict=True))
    return {"status": "complete", "eligible": True, "cutoff_reserve_kg": 100.0,
        "left_state_hex": n.words(a), "right_state_hex": n.words(b),
        "residual": {"signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": n.words(difference),
                     "position_m": math.hypot(*difference[:3]),
                     "speed_m_s": math.hypot(*difference[3:6]), "mass_kg": 0.0}}


def _anchor(row: Record, noise: float = 0.0) -> Record:
    return {"states": {"T2": row}, "left_profile_spread": {
        "position_m": noise * 10.0, "speed_m_s": noise * 1e-4},
        "right_profile_spread": {"position_m": 0.0, "speed_m_s": 0.0}}


def _fixture(noise: float = 0.0) -> tuple[Record, list[str], Record]:
    left, right = _matrices()
    baseline = _row((100.0,) * 6, (0.0,) * 6)
    rows = [baseline]
    for axis in range(7):
        for width in (0.25, 0.125):
            for sign in (1.0, -1.0):
                rows.append(_row(tuple(100.0 + sign * width * left[i][axis] for i in range(6)),
                                 tuple(sign * width * right[i][axis] for i in range(6))))
    response = m.observed(_anchor(baseline, noise), rows, (0.25, 0.125),
                          provenance={"oracle": "independent affine endpoint law"})
    return response, n.words((0.0, 0.0, 20.0, 0.0, 0.0, 20.0, 0.0)), baseline


def _move(center: list[str], axis: int, amount: float = 1.0) -> list[str]:
    values = list(n.decode(center, 7))
    values[axis] += n.D[axis] * amount
    return n.words(tuple(values))


def test_observed_model_preserves_real_arrival_position_and_endpoint_support() -> None:
    response, _, _ = _fixture()
    assert response["admitted"] and response["kind"] == "observed"
    assert response["fine"][0][3] == -0.5
    assert response["fine"][2][6] == -0.25
    left, right = _matrices()
    # SI velocity conversion is binary64; 1e-12 gate units = 1e-16 m/s.
    for side, expected in (("left", left), ("right", right)):
        for measured, row in zip(response["endpoint_response"][side]["fine"], expected, strict=True):
            assert measured == pytest.approx(row, rel=0.0, abs=1e-12)
    assert m.audit(response) == response


def test_affine_secant_obeys_independent_endpoint_law_without_cross_contamination() -> None:
    response, center, before = _fixture()
    after = _row((110.0, 100.0, 100.0, 100.0, 100.0, 100.0), (0.0,) * 6)
    result = m.propose_update(response, before, after, center, _move(center, 0), _anchor(after))
    assert result["accepted"]
    updated = result["model"]
    for side in m.SUPPORT:
        for key in m.LEVELS:
            assert updated["endpoint_response"][side][key] == response["endpoint_response"][side][key]
    assert updated["baseline_scaled"] == list(n.scaled(after))
    assert not updated["validation_required"]


def test_cumulative_drift_is_bounded_by_original_observation_envelope() -> None:
    response, center, before = _fixture(0.1)
    after = _row((110.8, 100.0, 100.0, 100.0, 100.0, 100.0), (0.0,) * 6)
    center1 = _move(center, 0)
    first = m.accepted_update(response, before, after, center, center1, _anchor(after, 0.1))
    assert first["admitted"]
    end = _row((122.4, 100.0, 100.0, 100.0, 100.0, 100.0), (0.0,) * 6)
    second = m.accepted_update(first, after, end, center1, _move(center1, 0), _anchor(end, 0.1))
    assert not second["admitted"] and second["validation_required"]
    assert "cumulative-column-drift" in second["diagnostics"]["reasons"]
    assert second["validation_plan"]["axes"] == [0]
    assert second["validation_plan"]["new_observations"] == 4
    assert not second["validation_plan"]["automatic_dispatch"]
    assert m.audit(second) == second


def test_large_directional_error_is_retained_and_targets_moving_column() -> None:
    response, center, before = _fixture()
    after = _row((150.0, 100.0, 100.0, 100.0, 100.0, 100.0), (0.0,) * 6)
    updated = m.accepted_update(response, before, after, center, _move(center, 0), _anchor(after))
    assert not updated["admitted"]
    assert "endpoint-secant-outside-measured-envelope" in updated["diagnostics"]["reasons"]
    assert updated["validation_plan"]["kind"] == "targeted-column-stencil"
    assert updated["validation_plan"]["axes"] == [0]
    assert updated["baseline_scaled"] == list(n.scaled(after))


def test_independently_observed_columns_detect_surrogate_drift() -> None:
    response, _, _ = _fixture()
    historical = deepcopy(response["inputs"]["legacy_observed"])
    for level, width in enumerate((0.25, 0.125)):
        for k, sign in enumerate((1.0, -1.0)):
            historical["inputs"]["rows"][1 + 2 * level + k] = _row(
                (100.0 + sign * width * 20.0, 100.0, 100.0, 100.0, 100.0, 100.0), (0.0,) * 6)
    changed = old._build(historical["inputs"])
    comparison = m.compare_with_observed(changed, response)
    assert comparison["suspect_axes"] == [0]
    assert not comparison["all_columns_within_envelope"]
    assert not comparison["physical_prediction_proven"]
    matching = m.compare_with_observed(response, response)
    assert matching["all_columns_within_envelope"]
    assert all(row["error_gate_units"] == 0.0 for row in matching["metrics"])


def test_inactive_endpoint_change_does_not_invent_absent_derivative() -> None:
    response, center, before = _fixture()
    after = _row((110.0, 100.0, 100.0, 100.0, 100.0, 100.0), (50.0, 0.0, 0.0, 0.0, 0.0, 0.0))
    updated = m.accepted_update(response, before, after, center, _move(center, 0), _anchor(after))
    assert not updated["admitted"]
    assert "inactive-endpoint-changed" in updated["diagnostics"]["reasons"]
    assert all(row[0] == 0.0 for row in updated["endpoint_response"]["right"]["fine"])


def test_unresolved_secant_cannot_be_admitted_or_cause_division_by_zero() -> None:
    response, center, before = _fixture()
    updated = m.accepted_update(response, before, before, center, center, _anchor(before))
    assert not updated["admitted"]
    assert "unresolved-represented-secant" in updated["diagnostics"]["reasons"]
    assert updated["validation_plan"]["kind"] == "represented-secant-check"
    assert updated["validation_plan"]["new_observations"] == 0
    assert updated["validation_plan"]["full_refresh_justification"] is None


def test_tiny_unresolved_nonzero_secant_retains_old_response_without_overflow() -> None:
    response, center, before = _fixture()
    tiny = list(center)
    tiny[0] = (1e-160).hex()
    after = _row((150.0, 100.0, 100.0, 100.0, 100.0, 100.0), (0.0,) * 6)
    updated = m.accepted_update(response, before, after, center, tiny, _anchor(after))
    assert not updated["admitted"]
    assert updated["endpoint_response"] == response["endpoint_response"]
    assert updated["baseline_scaled"] == list(n.scaled(after))


def test_measured_dependency_violation_refuses_instead_of_silently_zeroing() -> None:
    response, _, _ = _fixture()
    old_model = deepcopy(response["inputs"]["legacy_observed"])
    rows = old_model["inputs"]["rows"]
    # A right endpoint depending strongly on departure direction violates the
    # exact engine dependency graph. Change both widths with the same law.
    for level, width in enumerate((0.25, 0.125)):
        for k, sign in enumerate((1.0, -1.0)):
            rows[1 + 2 * level + k] = _row(
                (100.0 + sign * width * 10.0, 100.0, 100.0, 100.0, 100.0, 100.0),
                (sign * width * 20.0, 0.0, 0.0, 0.0, 0.0, 0.0))
    rebuilt = old._build(old_model["inputs"])
    changed = m.from_legacy(rebuilt)
    assert not changed["admitted"]
    assert changed["diagnostics"]["reasons"] == ["measured-absent-dependency"]
    assert changed["validation_plan"]["axes"] == [0]


def test_cold_replay_rejects_one_ulp_tampering_without_scientific_imports(
        monkeypatch: pytest.MonkeyPatch) -> None:
    response, center, before = _fixture()
    after = _row((110.0, 100.0, 100.0, 100.0, 100.0, 100.0), (0.0,) * 6)
    response = m.accepted_update(response, before, after, center, _move(center, 0), _anchor(after))
    original_import = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split(".")[0] in ("numpy", "scipy", "tudatpy", "spiceypy"):
            raise AssertionError("scientific import " + name)
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    assert m.audit(response) == response
    changed = deepcopy(response)
    changed["fine"][0][0] = math.nextafter(changed["fine"][0][0], math.inf)
    with pytest.raises(ValueError, match="saved operands"):
        m.audit(changed)


@pytest.mark.parametrize("field,value", [("status", "partial"), ("eligible", False)])
def test_unaccepted_observation_cannot_teach_model(field: str, value: object) -> None:
    response, center, before = _fixture()
    after = deepcopy(before)
    after[field] = value
    with pytest.raises(ValueError, match="complete and eligible"):
        m.accepted_update(response, before, after, center, _move(center, 0), _anchor(after))


def test_authentic_retained_e41_endpoints_reconstruct_with_existing_source_pins() -> None:
    repo = Path(__file__).resolve().parents[1]
    root = repo / "docs/adr/experiments/0445"
    retention_path = repo / old.RETENTION
    assert hashlib.sha256(retention_path.read_bytes()).hexdigest() == old.RETENTION_SHA256
    pins = json.loads(retention_path.read_bytes())["digests"]
    rows = []
    for i in (0, *range(2, 30)):
        name = f"campaign/observations/case-{i:08d}/observation.json"
        raw = (root / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == pins[name]
        rows.append(json.loads(raw))
    # The production gate stores the exact current profile anchor used in E41.
    gate = json.loads((root / "campaign/nodes/node-00000000/attempts/attempt-00000000/gate.json").read_bytes())
    assert len(rows) == 29 and gate["model"]["admitted"]
    # Profile spread is authenticated in the node record's profile review.
    name = "campaign/nodes/node-00000000/profile-audit.json"
    profile_bytes = (root / name).read_bytes()
    assert hashlib.sha256(profile_bytes).hexdigest() == pins[name]
    profile = json.loads(profile_bytes)
    converted = m.observed(profile["profile"]["profile_anchor"], rows, (0.25, 0.125),
                           provenance={"retention_sha256": old.RETENTION_SHA256})
    assert converted["fine"] == gate["model"]["fine"]
    assert converted["coarse"] == gate["model"]["coarse"]
    assert m.audit(converted) == converted
