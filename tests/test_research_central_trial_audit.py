"""Independent E24 artificial proposal/result and corruption oracles."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
from itertools import count
import subprocess
import sys
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest

from space_nav.research_central_trial import construct
from space_nav.research_central_trial_audit import _physical, audit_proposal, audit_result
from decimal import Decimal
from space_nav.research_central_trial_native import collect
from space_nav import research_central_trial_native as native
from test_research_central_trial import bundle as generation_bundle, fit

_SCALES = (1000., 1000., 1000., .01, .01, .01)


def _bundle() -> dict[str, Any]:
    data = generation_bundle()
    response = data["response"]
    for row in [response["baseline"], *response["mixed_baselines"].values(),
                *response["training"]["plus"], *response["training"]["minus"], *response["challenges"]]:
        row["scaled_residual"] = [value / scale for value, scale in zip(row["residual_si"], _SCALES)]
    base = response["baseline"]
    data["inputs"]["nominal_baseline"]["scaled_residual"] = list(base["scaled_residual"])
    data["inputs"]["historical_nominal"] = [
        {"controls_hex": list(base["controls_hex"]), "final_state_si": list(base["final_state_si"]),
         "final_mass_kg": base["final_mass_kg"], "source_member": "manufactured",
         "source_row_index": index} for index in range(107)]
    nominal = [base["controls_hex"]]
    for axis in range(6):
        nominal.extend([response["training"]["plus"][axis]["controls_hex"],
                        response["training"]["minus"][axis]["controls_hex"],
                        response["challenges"][2 * axis]["controls_hex"],
                        response["challenges"][2 * axis + 1]["controls_hex"]])
    nominal.append(base["controls_hex"])
    data["observed_controls_hex"] = deepcopy(nominal * 2 + [base["controls_hex"]] * 107)
    return data


def _proposal(bundle: dict[str, Any]) -> dict[str, Any]:
    result = construct(bundle, solver=lambda *args, **kwargs: fit())
    assert result["status"] == "ready", result
    return result


def _result(
    bundle: dict[str, Any], proposal: dict[str, Any], gain: float = 1., *, clock_start: float = 500.,
) -> dict[str, Any]:
    inputs = bundle["inputs"]
    center = [Fraction(float.fromhex(word)) for word in inputs["model"]["x0_hex"]]
    baseline = inputs["nominal_baseline"]

    def factory(admitted: dict[str, Any], deadline: float) -> tuple[Any, Any]:
        assert admitted == inputs

        def evaluate(row: dict[str, Any], row_deadline: float) -> None:
            assert row_deadline <= deadline + 120
            controls = [float.fromhex(word) for word in row["controls_hex"]]
            if row["role"] != "candidate":
                values = deepcopy(baseline)
            else:
                delta = [Fraction(float.fromhex(word)) - base for word, base in zip(row["parameters_hex"], center)]
                scaled = [float(Fraction(base) + Fraction(gain) * (index + 1) * d)
                          for index, (base, d) in enumerate(zip(baseline["scaled_residual"], delta))]
                si = [value * scale for value, scale in zip(scaled, _SCALES)]
                values = {"final_state_si": si, "residual_si": list(si),
                          "scaled_residual": [a / b for a, b in zip(si, _SCALES)],
                          "final_mass_kg": inputs["initial_mass_kg"]
                          - inputs["mass_rate_kg_s"] * (controls[2] + controls[5])}
            first = inputs["initial_mass_kg"] - inputs["mass_rate_kg_s"] * controls[2]
            row.update(values, boundary_masses_kg=[inputs["initial_mass_kg"], first, first, values["final_mass_kg"]],
                       outcome="completed", settings=deepcopy(inputs["settings"]["nominal"]),
                       control_attempts=1, attempted_arcs=3, completed_arcs=3)

        return evaluate, lambda final_deadline: None

    # This factory manufactures data, so its elapsed-time evidence also uses
    # explicit binary-exact ticks. Real-clock/watchdog coverage is separate.
    ticks = count(clock_start, .125)
    with patch.object(native, 'time', SimpleNamespace(monotonic=lambda: next(ticks))):
        result = collect(bundle, proposal, factory=factory, deadline_s=clock_start + 180.)
    assert result["status"] == "completed", result
    return result


@pytest.mark.parametrize('clock_start', [500., 500.000000014,
                                        math.nextafter(500., -math.inf),
                                        math.nextafter(500., math.inf)])
def test_fractional_clock_collector_receipt_preserves_exact_caps(clock_start: float) -> None:
    """The actual collector and unchanged independent auditor agree on strict caps."""
    bundle = _bundle()
    proposal = _proposal(bundle)
    result = _result(bundle, proposal, clock_start=clock_start)
    checked = audit_result(bundle, proposal, result)
    assert checked['passed'] and checked['rows_checked'] == 3
    for end, start, cap in [
        ('deadline_s', 'started_monotonic_s', 180.),
        ('preparation_deadline_s', 'preparation_started_monotonic_s', 60.),
        ('collection_deadline_s', 'collection_started_monotonic_s', 120.),
    ]:
        assert 0 < result[end]-result[start] <= cap
        assert 0 < Fraction(result[end])-Fraction(result[start]) <= Fraction(cap)


def _set(value: dict[str, Any], path: tuple[str | int, ...], replacement: Any) -> None:
    location: Any = value
    for part in path[:-1]:
        location = location[part]
    location[path[-1]] = replacement


def test_affine_proposal_and_full_three_row_result_have_independent_oracle() -> None:
    bundle = _bundle()
    before = deepcopy(bundle)
    proposal = _proposal(bundle)
    assert proposal["model"]["J_chart"][2] == [0., 0., 3., 0., 0., 0.]
    audited = audit_proposal(bundle, proposal)
    assert audited["status"] == "passed-proposal-evidence-only"
    assert audited["columns_checked"] == 6 and audited["novelty_controls_checked"] == 159
    result = _result(bundle, proposal)
    checked = audit_result(bundle, proposal, result)
    assert checked["status"] == "passed-prospective-evidence-only"
    assert checked["rows_checked"] == 3 and checked["attempted_arcs_checked"] == 9
    assert checked["progress_passed"] is True
    assert checked["closure"] is False
    assert checked["central"]["quality_ratios"] == pytest.approx([1., 1.], abs=1e-10)
    assert checked["central"]["defect_scaled"] == pytest.approx([0.] * 6, abs=1e-12)
    assert checked["scientific_acceptance"] is checked["model_adopted"] is False
    assert bundle == before


@pytest.mark.parametrize("gain", [0., -.5, .1, 2.])
def test_complete_negative_or_imperfect_response_keeps_evidence_success(gain: float) -> None:
    bundle = _bundle()
    proposal = _proposal(bundle)
    result = _result(bundle, proposal, gain)
    checked = audit_result(bundle, proposal, result)
    assert checked["passed"] is True
    assert checked["progress_passed"] is (gain >= .25)
    assert checked["central"]["quality_ratios"][0] == pytest.approx(gain, rel=2e-4, abs=1e-10)
    if gain == 0:
        assert checked["central"]["relative_response_defect"]["reason"] == "zero observed response"
        assert checked["central"]["relative_response_defect"]["value"] is None
    else:
        assert checked["central"]["relative_response_defect"]["reason"] is None
    assert checked["actual"]["closure"] is False


@pytest.mark.parametrize(("path", "replacement"), [
    (("schema",), "other"), (("status",), "refused"), (("first_error",), "failure"),
    (("context", "origin"), "Earth"), (("provenance", "e23"), {}),
    (("model", "x0_hex", 0), (0.).hex()), (("model", "J_chart", 0, 0), 2.),
    (("model", "A", 0, 0), 100.), (("model", "J_chart_hex", 0, 0), (0.).hex()),
    (("model", "s_hex", 2), (600.).hex()), (("model", "lower_hex", 0), (-1.).hex()),
    (("solver", "calls"), 2), (("solver", "method"), "BFGS"),
    (("solver", "maxiter"), 101), (("solver", "ftol"), 1e-8),
    (("solver", "raw", "success"), False), (("solver", "raw", "status"), True),
    (("solver", "raw", "nit"), 101), (("solver", "raw", "z", 0), -1.00001),
    (("solver", "raw", "z_hex", 0), (0.).hex()),
    (("candidate", "parameters_hex", 0), (0.).hex()),
    (("candidate", "controls", 2), 1.), (("candidate", "actual_delta_hex", 0), (0.).hex()),
    (("prediction", "predicted_scaled", 0), 1.),
    (("prediction", "predicted_reduction"), 1.), (("prediction", "position_reserve_met"), False),
    (("prediction", "position_nonregression"), 0), (("prediction", "ready"), False),
    (("scientific_acceptance",), True), (("model_adopted",), True), (("native_authorized",), True),
])
def test_proposal_tampering_is_rejected(path: tuple[str | int, ...], replacement: Any) -> None:
    bundle = _bundle()
    proposal = deepcopy(_proposal(bundle))
    _set(proposal, path, replacement)
    with pytest.raises(ValueError):
        audit_proposal(bundle, proposal)


@pytest.mark.parametrize("damage", ["history", "missing-control", "reordered-control", "novelty", "mass", "coast", "domain"])
def test_input_box_ledger_and_all_observed_control_joins(damage: str) -> None:
    bundle = _bundle()
    proposal = _proposal(bundle)
    if damage == "history":
        bundle["inputs"]["historical_nominal"].pop()
    elif damage == "missing-control":
        bundle["observed_controls_hex"].pop()
    elif damage == "reordered-control":
        rows = bundle["observed_controls_hex"]
        rows[1], rows[2] = rows[2], rows[1]
    elif damage == "novelty":
        words = proposal["candidate"]["controls_hex"]
        bundle["inputs"]["historical_nominal"][-1]["controls_hex"] = list(words)
        bundle["observed_controls_hex"][-1] = list(words)
    elif damage == "mass":
        bundle["inputs"]["dry_mass_kg"] = 999.
    elif damage == "coast":
        bundle["inputs"]["flight_time_s"] = 200.
    else:
        bundle["inputs"]["model"]["h_hex"][2] = (4.).hex()
    with pytest.raises(ValueError):
        audit_proposal(bundle, proposal)


@pytest.mark.parametrize(("path", "replacement"), [
    (("schema",), "other"), (("status",), "partial-failed"), (("first_error",), "failure"),
    (("profile",), "tighter"), (("proposal_sha256",), "0" * 64),
    (("inputs_sha256",), "0" * 64), (("context", "orientation"), "ECLIPJ2000"),
    (("source_sha256",), {"unverified": "0" * 64}), (("resource_sha256",), {"unverified": "0" * 64}),
    (("final_resources_verified",), False), (("objective_evaluations",), 4),
    (("attempted_arcs",), True), (("completed_arcs",), 8),
    (("plan", 1, "controls_hex", 2), (0.).hex()),
    (("rows", 1, "parameters_hex", 0), (0.).hex()),
    (("rows", 1, "settings"), {"manufactured": "tighter"}),
    (("rows", 1, "control_attempts"), 2), (("rows", 1, "attempted_arcs"), 4),
    (("rows", 1, "completed_arcs"), 2), (("rows", 1, "outcome"), "failed"),
    (("rows", 1, "error"), "native error"), (("rows", 1, "final_mass_kg"), 999.),
    (("rows", 1, "boundary_masses_kg", 2), 999.),
    (("rows", 1, "final_state_si", 0), float("nan")),
    (("rows", 1, "residual_si", 0), 999.),
    (("rows", 1, "elapsed_s"), 120.), (("elapsed_s",), 180.),
    (("collection_elapsed_s",), 121.), (("preparation_elapsed_s",), 61.),
    (("baseline_comparisons", "last_vs_first", "position_m"), 1.),
    (("model_adopted",), True),
])
def test_result_tampering_is_rejected(path: tuple[str | int, ...], replacement: Any) -> None:
    bundle = _bundle()
    proposal = _proposal(bundle)
    result = _result(bundle, proposal)
    _set(result, path, replacement)
    with pytest.raises(ValueError):
        audit_result(bundle, proposal, result)


def test_result_uses_exact_first_baseline_and_original_replay_thresholds() -> None:
    bundle = _bundle()
    proposal = _proposal(bundle)
    result = _result(bundle, proposal)
    result["rows"][0]["final_state_si"][0] += .001
    result["rows"][0]["residual_si"][0] += .001
    result["rows"][0]["scaled_residual"][0] = result["rows"][0]["residual_si"][0] / 1000
    with pytest.raises(ValueError, match="exact first saved baseline"):
        audit_result(bundle, proposal, result)
    result = _result(bundle, proposal)
    result["rows"][2]["final_state_si"][0] += 11.
    result["rows"][2]["residual_si"][0] += 11.
    result["rows"][2]["scaled_residual"][0] = result["rows"][2]["residual_si"][0] / 1000
    with pytest.raises(ValueError, match="replay gates"):
        audit_result(bundle, proposal, result)


def test_zero_block_generation_rules_do_not_use_epsilon() -> None:
    bundle = _bundle()
    for row in [bundle["response"]["baseline"], *bundle["response"]["mixed_baselines"].values(),
                *bundle["response"]["training"]["plus"], *bundle["response"]["training"]["minus"],
                *bundle["response"]["challenges"]]:
        for key in ("scaled_residual", "residual_si", "final_state_si"):
            row[key][:3] = [0.] * 3
    for key in ("scaled_residual", "residual_si", "final_state_si"):
        bundle["inputs"]["nominal_baseline"][key][:3] = [0.] * 3
    proposal = _proposal(bundle)
    assert proposal["prediction"]["position_gain"] is None
    assert proposal["prediction"]["position_reserve_met"] is True
    audit_proposal(bundle, proposal)
    proposal["prediction"]["position_gain"] = 0.
    with pytest.raises(ValueError):
        audit_proposal(bundle, proposal)


def test_cold_audit_imports_neither_generator_solver_nor_native() -> None:
    code = """
import sys
import space_nav.research_central_trial_audit
for name in sys.modules:
    assert name not in {'space_nav.research_central_trial', 'space_nav.research_central_trial_native'}
    assert not name.startswith(('scipy', 'numpy', 'tudatpy', 'spiceypy'))
"""
    completed = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True,
                               text=True, check=False, timeout=5)
    assert completed.returncode == 0, completed.stderr


def test_unrounded_central_matrix_survives_large_canceling_columns() -> None:
    bundle = _bundle()
    for axis in (0, 1):
        plus, minus = bundle["response"]["training"]["plus"][axis], bundle["response"]["training"]["minus"][axis]
        plus["scaled_residual"][0] = math.nextafter(1e12, math.inf) if axis == 0 else 1e12
        minus["scaled_residual"][0] = -1e12
        for row in (plus, minus):
            row["residual_si"][0] = row["scaled_residual"][0] * 1000
            row["final_state_si"][0] = row["residual_si"][0]
            row["scaled_residual"][0] = row["residual_si"][0] / 1000
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit([-.5, .5, -.5, -.5, -.5, -.5]))
    assert proposal["status"] == "ready", proposal
    x = [Fraction(float.fromhex(word)) for word in proposal["candidate"]["parameters_hex"]]
    x0 = [Fraction(float.fromhex(word)) for word in proposal["model"]["x0_hex"]]
    exact = Fraction()
    for axis in (0, 1):
        plus, minus = bundle["response"]["training"]["plus"][axis], bundle["response"]["training"]["minus"][axis]
        span = Fraction(float.fromhex(plus["parameters_hex"][axis])) - Fraction(float.fromhex(minus["parameters_hex"][axis]))
        exact += (Fraction(plus["scaled_residual"][0]) - Fraction(minus["scaled_residual"][0])) / span * (x[axis] - x0[axis])
    rounded = sum((Fraction(proposal["model"]["J_chart"][0][axis]) * (x[axis] - x0[axis])
                   for axis in (0, 1)), Fraction())
    assert rounded == 0 and exact != 0
    assert proposal["prediction"]["response_scaled"][0] == float(exact)
    audit_proposal(bundle, proposal)


def test_rank_deficient_useful_matrix_has_no_invented_rank_gate() -> None:
    bundle = _bundle()
    x0 = Fraction(float.fromhex(bundle["response"]["x0_hex"][0]))
    for row in [*bundle["response"]["training"]["plus"], *bundle["response"]["training"]["minus"]]:
        delta = Fraction(float.fromhex(row["parameters_hex"][0])) - x0
        row["residual_si"] = [float(Fraction(i + 1) * (1 + delta) * Fraction(scale))
                              for i, scale in enumerate(_SCALES)]
        row["scaled_residual"] = [value / scale for value, scale in zip(row["residual_si"], _SCALES)]
        row["final_state_si"] = list(row["residual_si"])
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit([-.5, 0., 0., 0., 0., 0.]))
    assert proposal["status"] == "ready", proposal
    assert all(row[1:] == [0.] * 5 for row in proposal["model"]["J_chart"])
    audit_proposal(bundle, proposal)


def test_successful_solver_cannot_override_actual_word_reserve_gate() -> None:
    bundle = _bundle()
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit([-1e-10] * 6))
    assert proposal["status"] == "refused"
    assert proposal["prediction"]["position_reserve_met"] is False
    proposal["status"], proposal["first_error"] = "ready", None
    with pytest.raises(ValueError, match="actual-word prediction gates"):
        audit_proposal(bundle, proposal)


def test_original_azimuth_domain_is_half_open_without_wrapping() -> None:
    bundle = _bundle()
    point = [Decimal.from_float(float.fromhex(word)) for word in bundle["response"]["x0_hex"]]
    point[0] = Decimal.from_float(math.pi)
    with pytest.raises(ValueError, match="half-open azimuth"):
        _physical(point, bundle["inputs"])
    point[0] = Decimal.from_float(-math.pi)
    assert _physical(point, bundle["inputs"])[0] == point[0]


_INTERIOR_METHOD = "central-slsqp-interior-two-block-v1"


def _interior_bundle(*, scale: float = 1.) -> dict[str, Any]:
    data = _bundle()
    data["generation_method"] = _INTERIOR_METHOD
    response = data["response"]
    rows = [response["baseline"], *response["mixed_baselines"].values(),
            *response["training"]["plus"], *response["training"]["minus"], *response["challenges"]]
    for row in {id(row): row for row in rows}.values():
        row["residual_si"] = [value * scale for value in row["residual_si"]]
        row["scaled_residual"] = [value / unit for value, unit in zip(row["residual_si"], _SCALES)]
        row["final_state_si"] = list(row["residual_si"])
    for key in ("scaled_residual", "residual_si", "final_state_si"):
        data["inputs"]["nominal_baseline"][key] = list(response["baseline"][key])
    for row in data["inputs"]["historical_nominal"]:
        row["final_state_si"] = list(response["baseline"]["final_state_si"])
    return data


def test_legacy_audit_schema_and_proposal_policy_fields_remain_unchanged() -> None:
    bundle = _bundle()
    proposal = _proposal(bundle)
    assert "generation_method" not in proposal
    assert not {"position_target", "velocity_target", "velocity_reserve"} & set(proposal["solver"])
    assert "velocity_reserve_met" not in proposal["prediction"]
    assert audit_proposal(bundle, proposal) == {
        "schema": "ariadna-e24-proposal-audit-v1", "status": "passed-proposal-evidence-only",
        "passed": True, "columns_checked": 6, "novelty_controls_checked": 159,
        "scientific_acceptance": False, "model_adopted": False, "native_authorized": False}


def test_interior_auditor_accepts_actual_word_gains_between_targets_and_floors() -> None:
    bundle = _interior_bundle(scale=10.)
    z = [-.00003] * 3 + [-.03] * 3
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit(z))
    assert proposal["status"] == "ready", proposal
    assert 1e-8 < proposal["prediction"]["position_gain"] < 2e-8
    assert 1e-5 < proposal["prediction"]["velocity_gain"] < 2e-5
    assert proposal["prediction"]["predicted_reduction"] > .001
    assert proposal["prediction"]["position_reserve_met"] is True
    assert proposal["prediction"]["velocity_reserve_met"] is True
    assert proposal["solver"]["position_reserve"] == "0.00000001"
    assert proposal["solver"]["position_target"] == "0.00000002"
    assert proposal["solver"]["velocity_target"] == "0.00002"
    assert proposal["solver"]["velocity_reserve"] == "0.00001"
    before = deepcopy((bundle, proposal))
    assert audit_proposal(bundle, proposal)["passed"] is True
    assert (bundle, proposal) == before


@pytest.mark.parametrize("block", ["position", "velocity"])
def test_interior_below_floor_cannot_be_promoted_by_a_successful_solver(block: str) -> None:
    bundle = _interior_bundle(scale=10.)
    z = [-1e-5] * 3 + [-.5] * 3 if block == "position" else [-.5] * 3 + [-.01] * 3
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit(z))
    assert proposal["status"] == "refused"
    assert proposal["solver"]["raw"]["success"] is True
    assert proposal["prediction"]["predicted_reduction"] > .001
    assert proposal["prediction"]["position_nonregression"] is True
    assert proposal["prediction"]["velocity_nonregression"] is True
    assert proposal["prediction"][block + "_reserve_met"] is False
    with pytest.raises(ValueError, match="ready successful proposal"):
        audit_proposal(bundle, proposal)
    # This is manufactured evidence; changing its label cannot override the words.
    forged = deepcopy(proposal)
    forged["status"], forged["first_error"] = "ready", None
    forged["prediction"][block + "_reserve_met"] = True
    forged["prediction"]["ready"] = True
    with pytest.raises(ValueError, match="actual-word prediction gates"):
        audit_proposal(bundle, forged)


@pytest.mark.parametrize(("path", "replacement"), [
    (("solver", "position_reserve"), "0.00000002"),
    (("solver", "position_target"), "0.00000001"),
    (("solver", "velocity_target"), "0.00001"),
    (("solver", "velocity_reserve"), "0.00002"),
    (("solver", "velocity_reserve"), 1e-5),
    (("prediction", "velocity_reserve_met"), False),
    (("prediction", "velocity_reserve_met"), 1),
])
def test_interior_fixed_policy_metadata_and_floor_flag_are_exact(
        path: tuple[str | int, ...], replacement: Any) -> None:
    bundle = _interior_bundle()
    proposal = _proposal(bundle)
    _set(proposal, path, replacement)
    with pytest.raises(ValueError):
        audit_proposal(bundle, proposal)


@pytest.mark.parametrize("removed", ["position_target", "velocity_target", "velocity_reserve"])
def test_interior_fixed_solver_metadata_cannot_be_omitted(removed: str) -> None:
    bundle = _interior_bundle()
    proposal = _proposal(bundle)
    del proposal["solver"][removed]
    with pytest.raises(ValueError):
        audit_proposal(bundle, proposal)


def test_interior_floor_flag_cannot_be_omitted_or_added_to_legacy() -> None:
    bundle = _interior_bundle()
    proposal = _proposal(bundle)
    del proposal["prediction"]["velocity_reserve_met"]
    with pytest.raises(ValueError):
        audit_proposal(bundle, proposal)
    legacy = _bundle()
    proposal = _proposal(legacy)
    proposal["prediction"]["velocity_reserve_met"] = True
    with pytest.raises(ValueError):
        audit_proposal(legacy, proposal)


@pytest.mark.parametrize("method", [None, False, 1, {}, "central-slsqp-interior-two-block-v2", "legacy"])
@pytest.mark.parametrize("location", ["bundle", "proposal", "both"])
def test_interior_unknown_or_null_method_never_joins(method: Any, location: str) -> None:
    bundle = _interior_bundle()
    proposal = _proposal(bundle)
    if location in ("bundle", "both"):
        bundle["generation_method"] = method
    if location in ("proposal", "both"):
        proposal["generation_method"] = method
    with pytest.raises(ValueError, match="recognized generation method"):
        audit_proposal(bundle, proposal)


@pytest.mark.parametrize("location", ["bundle", "proposal"])
def test_interior_method_requires_identical_presence(location: str) -> None:
    bundle = _interior_bundle()
    proposal = _proposal(bundle)
    del (bundle if location == "bundle" else proposal)["generation_method"]
    with pytest.raises(ValueError, match="generation method identity"):
        audit_proposal(bundle, proposal)


@pytest.mark.parametrize("part", [slice(0, 3), slice(3, 6)])
def test_interior_zero_blocks_pass_only_with_exact_zero_and_null_gain(part: slice) -> None:
    bundle = _interior_bundle()
    response = bundle["response"]
    for row in [response["baseline"], *response["mixed_baselines"].values(),
                *response["training"]["plus"], *response["training"]["minus"], *response["challenges"]]:
        for key in ("scaled_residual", "residual_si", "final_state_si"):
            row[key][part] = [0.] * 3
    for key in ("scaled_residual", "residual_si", "final_state_si"):
        bundle["inputs"]["nominal_baseline"][key][part] = [0.] * 3
    proposal = _proposal(bundle)
    gain = "position_gain" if part.start == 0 else "velocity_gain"
    assert proposal["prediction"][gain] is None
    assert proposal["prediction"]["position_reserve_met"] is True
    assert proposal["prediction"]["velocity_reserve_met"] is True
    assert audit_proposal(bundle, proposal)["passed"] is True
    proposal["prediction"][gain] = 0.
    with pytest.raises(ValueError):
        audit_proposal(bundle, proposal)


def test_interior_zero_velocity_baseline_does_not_allow_a_tiny_nonzero_prediction() -> None:
    bundle = _interior_bundle()
    response = bundle["response"]
    for row in [response["baseline"], *response["mixed_baselines"].values(), *response["challenges"]]:
        for key in ("scaled_residual", "residual_si", "final_state_si"):
            row[key][3:] = [0.] * 3
    for side, sign in (("plus", 1.), ("minus", -1.)):
        for row in response["training"][side]:
            row["residual_si"][3:] = [sign * 1e-200, 0., 0.]
            row["scaled_residual"][3:] = [value / scale for value, scale in zip(row["residual_si"][3:], _SCALES[3:])]
            row["final_state_si"][3:] = row["residual_si"][3:]
    for key in ("scaled_residual", "residual_si", "final_state_si"):
        bundle["inputs"]["nominal_baseline"][key][3:] = [0.] * 3
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit())
    assert proposal["status"] == "refused"
    assert proposal["prediction"]["velocity_gain"] is None
    assert proposal["prediction"]["velocity_reserve_met"] is False
    assert proposal["prediction"]["velocity_nonregression"] is False
    proposal["status"], proposal["first_error"] = "ready", None
    with pytest.raises(ValueError, match="actual-word prediction gates"):
        audit_proposal(bundle, proposal)


def test_interior_rank_deficient_useful_matrix_preserves_the_original_no_rank_gate() -> None:
    bundle = _interior_bundle()
    x0 = Fraction(float.fromhex(bundle["response"]["x0_hex"][0]))
    for row in [*bundle["response"]["training"]["plus"], *bundle["response"]["training"]["minus"]]:
        delta = Fraction(float.fromhex(row["parameters_hex"][0])) - x0
        row["residual_si"] = [float(Fraction(i + 1) * (1 + delta) * Fraction(scale))
                              for i, scale in enumerate(_SCALES)]
        row["scaled_residual"] = [value / scale for value, scale in zip(row["residual_si"], _SCALES)]
        row["final_state_si"] = list(row["residual_si"])
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit([-.5, 0., 0., 0., 0., 0.]))
    assert proposal["status"] == "ready", proposal
    assert all(row[1:] == [0.] * 5 for row in proposal["model"]["J_chart"])
    assert audit_proposal(bundle, proposal)["passed"] is True


def test_interior_unrounded_model_keeps_the_cancelled_response() -> None:
    bundle = _interior_bundle()
    for axis in (0, 1):
        plus, minus = bundle["response"]["training"]["plus"][axis], bundle["response"]["training"]["minus"][axis]
        plus["scaled_residual"][0] = math.nextafter(1e12, math.inf) if axis == 0 else 1e12
        minus["scaled_residual"][0] = -1e12
        for row in (plus, minus):
            row["residual_si"][0] = row["scaled_residual"][0] * 1000
            row["final_state_si"][0] = row["residual_si"][0]
            row["scaled_residual"][0] = row["residual_si"][0] / 1000
    proposal = construct(bundle, solver=lambda *args, **kwargs: fit([-.5, .5, -.5, -.5, -.5, -.5]))
    assert proposal["status"] == "ready", proposal
    assert proposal["prediction"]["response_scaled"][0] != 0.
    assert proposal["model"]["J_chart"][0][0] == proposal["model"]["J_chart"][0][1]
    assert audit_proposal(bundle, proposal)["passed"] is True


@pytest.mark.parametrize("gain", [0., .1, 1.])
def test_interior_result_keeps_evidence_success_and_unchanged_physical_gates(gain: float) -> None:
    bundle = _interior_bundle()
    proposal = _proposal(bundle)
    result = _result(bundle, proposal, gain)
    checked = audit_result(bundle, proposal, result)
    assert checked["schema"] == "ariadna-e24-result-audit-v1"
    assert checked["status"] == "passed-prospective-evidence-only"
    assert "generation_method" not in checked
    assert checked["passed"] is True
    assert checked["progress_passed"] is (gain >= .25)
    assert checked["closure"] is False
    assert checked["scientific_acceptance"] is checked["model_adopted"] is False


def test_interior_result_hashes_bind_the_method_in_bundle_and_embedded_proposal() -> None:
    bundle = _interior_bundle()
    proposal = _proposal(bundle)
    result = _result(bundle, proposal)
    del result["proposal"]["generation_method"]
    with pytest.raises(ValueError):
        audit_result(bundle, proposal, result)
    result = _result(bundle, proposal)
    del bundle["generation_method"]
    with pytest.raises(ValueError, match="generation method identity"):
        audit_result(bundle, proposal, result)
