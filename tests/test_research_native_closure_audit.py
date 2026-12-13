"""Manufactured independent E26 trace, scientific-gate and corruption checks."""
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
import math
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_native_closure import solve
from space_nav.research_native_closure_audit import _closed, _local, _prediction, audit
from test_research_central_trial_audit import _bundle

_SCALES = (1000., 1000., 1000., .01, .01, .01)


def bundle() -> dict[str, Any]:
    previous = _bundle()
    previous["inputs"]["context"]["initial_state"] = {"position_m": [0.]*3, "velocity_m_s": [0.]*3}
    seed = deepcopy(previous["response"]["baseline"])
    seed.update(profile="nominal", outcome="completed", settings={"manufactured": "nominal"},
                control_attempts=1, attempted_arcs=3, completed_arcs=3)
    parameters = [float.fromhex(word) for word in seed["parameters_hex"]]
    controls = [float.fromhex(word) for word in seed["controls_hex"]]
    first = 1000.-controls[2]
    seed.update(parameters=parameters, controls=controls, boundary_masses_kg=[1000., first, first, seed["final_mass_kg"]],
                boundary_states_si=[[0.]*6, [0.]*6, [0.]*6, list(seed["final_state_si"])])
    return {"schema": "ariadna-e26-input-v1", "inputs": previous["inputs"], "seed": seed,
            "provenance": {"manufactured_sha256": "0"*64}}


class Clock:
    def __init__(self) -> None:
        self.now = 100.

    def __call__(self) -> float:
        self.now += .0001
        return self.now


def result(data: dict[str, Any], *, closed: bool = False, nonlinear: bool = False,
           fail_role: str | None = None, finalizer_failure: bool = False,
           tighter_shift: float = 0.) -> dict[str, Any]:
    seed = data["seed"]
    center = [Fraction(float.fromhex(word)) for word in seed["parameters_hex"]]
    base = [Fraction(value) for value in seed["scaled_residual"]]
    slope = 8 if closed else 1
    step = .125 if closed else .01

    def factory(inputs: dict[str, Any], deadline: float) -> tuple[Any, Any]:
        def evaluate(row: dict[str, Any], cap: float) -> None:
            assert cap >= deadline
            if row["role"] == fail_role:
                row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
                raise RuntimeError("manufactured native stop")
            x = [Fraction(float.fromhex(word)) for word in row["parameters_hex"]]
            delta = [a-b for a, b in zip(x, center)]
            scaled = [float(r+Fraction(slope*(i+1))*d+(Fraction(10)*d*d if nonlinear else 0))
                      for i, (r, d) in enumerate(zip(base, delta))]
            si = [value*scale for value, scale in zip(scaled, _SCALES)]
            if row["profile"] == "tighter":
                si[3] += tighter_shift
            controls = row["controls"]
            mass = inputs["initial_mass_kg"]-inputs["mass_rate_kg_s"]*(controls[2]+controls[5])
            first = inputs["initial_mass_kg"]-inputs["mass_rate_kg_s"]*controls[2]
            row.update(final_state_si=si, residual_si=list(si),
                       scaled_residual=[a/b for a, b in zip(si, _SCALES)], final_mass_kg=mass,
                       boundary_masses_kg=[inputs["initial_mass_kg"], first, first, mass],
                       boundary_states_si=[[0.]*6, [0.]*6, [0.]*6, list(si)],
                       settings=deepcopy(inputs["settings"][row["profile"]]), outcome="completed",
                       control_attempts=1, attempted_arcs=3, completed_arcs=3)

        def verify(cap: float) -> None:
            if finalizer_failure:
                raise RuntimeError("manufactured final resource stop")

        return evaluate, verify

    def solver(fun: Any, x0: list[float], **kwargs: Any) -> Any:
        fun(x0)
        kwargs["jac"](x0)
        point = [value-step for value in x0]
        residual = fun(point)
        kwargs["jac"](point)
        status = 3
        try:
            kwargs["callback"](SimpleNamespace(x=point))
        except StopIteration:
            status = -2
        cost = float(sum((Fraction(value)**2 for value in residual), Fraction())/2)
        return SimpleNamespace(x=point, fun=residual, cost=cost, optimality=0., grad=[0.]*6,
                               active_mask=[0]*6, status=status, success=status > 0,
                               message="manufactured return", nfev=2, njev=2)

    return solve(data, factory=factory, solver=solver, clock=Clock(), deadline_s=1420.)


def test_affine_complete_trace_distinguishes_local_global_and_terminal_decisions() -> None:
    data = bundle()
    observed = result(data)
    assert observed["status"] == "completed", observed["first_error"]
    before = deepcopy((data, observed))
    checked = audit(data, observed)
    assert checked["status"] == "passed-complete-evidence-only"
    assert checked["rows_checked"] == 30
    assert checked["jacobians_checked"] == 2
    assert checked["final_local"]["progress_passed"] is True
    assert checked["final_local"]["quality_ratios"] == pytest.approx([1., 1.], abs=1e-10)
    assert checked["global_seed"]["nonregression_both"] is True
    assert "quality_ratios" not in checked["global_seed"]
    assert checked["nominal_closure"] is False and checked["confirmed_closure"] is False
    assert (data, observed) == before


def test_nonlinear_trials_retain_measured_prediction_defect_without_a_gate_change() -> None:
    data = bundle()
    checked = audit(data, result(data, nonlinear=True))
    assert checked["passed"] is True
    assert checked["final_local"]["quality_ratios"][0] < 1.
    assert checked["confirmed_closure"] is False


def test_callback_stop_is_not_solver_success_but_both_profiles_can_confirm_closure() -> None:
    data = bundle()
    observed = result(data, closed=True)
    assert observed["status"] == "completed", observed["first_error"]
    assert observed["optimizer"]["status"] == -2 and observed["optimizer"]["success"] is False
    checked = audit(data, observed)
    assert checked["nominal_closure"] is checked["tighter_closure"] is True
    assert checked["numerical_agreement"] is checked["confirmed_closure"] is True
    assert checked["scientific_acceptance"] is checked["model_adopted"] is False


def test_tighter_failure_does_not_promote_nominal_closure() -> None:
    data = bundle()
    checked = audit(data, result(data, closed=True, tighter_shift=.02))
    assert checked["nominal_closure"] is True and checked["tighter_closure"] is False
    assert checked["numerical_agreement"] is False and checked["confirmed_closure"] is False


@pytest.mark.parametrize("role", ["objective", "probe", "returned-repeat", "center-last", "seed-last", "returned-tighter"])
def test_native_failure_is_retained_and_never_uses_a_probe_or_callback_fallback(role: str) -> None:
    data = bundle()
    observed = result(data, closed=role == "returned-tighter", fail_role=role)
    assert observed["status"] == "partial-failed"
    checked = audit(data, observed)
    assert checked["status"] == "passed-partial-evidence-only"
    assert checked["confirmed_closure"] is False
    if role in ("objective", "probe"):
        assert observed["selected_row_id"] is None


def test_final_resource_failure_preserves_the_complete_trace_without_confirmation() -> None:
    data = bundle()
    checked = audit(data, result(data, closed=True, finalizer_failure=True))
    assert checked["status"] == "passed-partial-evidence-only"
    assert checked["confirmed_closure"] is False


def _set(value: dict[str, Any], path: tuple[str | int, ...], replacement: Any) -> None:
    target: Any = value
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = replacement


@pytest.mark.parametrize(("path", "replacement"), [
    (("schema",), "other"), (("method",), "forward"), (("bundle_sha256",), "f"*64),
    (("solver_settings", "max_nfev"), 41), (("solver_settings", "x_scale", 2), 600.),
    (("seed_parameters_hex", 0), (0.).hex()), (("h_hex", 1), (.1).hex()),
    (("bounds", "lower_hex", 2), (0.).hex()), (("source_sha256",), {"unverified": "0"*64}),
    (("native_evaluations",), 285), (("objective_requests",), 41), (("solver_calls",), 2),
    (("attempted_arcs",), True), (("completed_arcs",), 856),
    (("jacobians", 0, "matrix_hex", 0, 0), (600.).hex()),
    (("jacobians", 0, "matrix", 0, 0), 2.), (("jacobians", 0, "center_id"), 0),
    (("jacobians", 0, "plus_offset_hex", 1), (.001).hex()),
    (("jacobians", 0, "probe_plan", 0, "sign"), "-"),
    (("rows", 1, "prediction"), {}), (("rows", 2, "parent"), 0),
    (("rows", 2, "parameters_hex", 1), (0.).hex()),
    (("rows", 2, "settings"), {"manufactured": "tighter"}),
    (("rows", 2, "boundary_masses_kg", 2), 999.),
    (("rows", 2, "residual_si", 0), 999.), (("rows", 2, "completed_arcs"), 2),
    (("rows", 2, "elapsed_s"), 1.), (("rows", 2, "boundary_states_si", 3, 0), 1.),
    (("optimizer", "x_hex", 0), (0.).hex()), (("optimizer", "fun", 0), 99.),
    (("optimizer", "nfev"), 40), (("optimizer", "success"), False),
    (("selected_row_id",), 2), (("verification", "center_last_id"), 0),
    (("callbacks", 0, "row_id"), 2), (("callbacks", 0, "stop_requested"), True),
    (("best_probe_id",), 0), (("final_resources_verified",), False),
    (("nominal_closure",), True), (("closure_candidate",), True),
    (("scientific_acceptance",), True), (("continuous_safety_verified",), True),
])
def test_trace_corruption_is_rejected(path: tuple[str | int, ...], replacement: Any) -> None:
    data = bundle()
    observed = result(data)
    _set(observed, path, replacement)
    with pytest.raises(ValueError):
        audit(data, observed)


def test_exact_float_terminal_boundaries_do_not_use_a_display_tolerance() -> None:
    row = {"residual_si": [1000., 0., 0., .01, 0., 0.]}
    assert _closed(row) is True
    row["residual_si"][3] = math.nextafter(.01, math.inf)
    assert _closed(row) is False
    row["residual_si"][3] = .01
    row["residual_si"][0] = math.nextafter(1000., math.inf)
    assert _closed(row) is False


def test_local_quality_threshold_and_absent_prediction_have_exact_classification() -> None:
    base = {"scaled_residual": [1., 0., 0., 0., 0., 0.], "residual_si": [1000., 0., 0., 0., 0., 0.]}
    trial = {"scaled_residual": [0.]*6, "residual_si": [0.]*6}
    with localcontext() as context:
        context.prec = 90
        exact = _local([trial, trial], [base, base], Decimal(2))
        assert exact["quality_ratios"] == [Decimal("0.25")]*2 and exact["progress_passed"] is True
        below = _local([trial, trial], [base, base], Decimal.from_float(math.nextafter(2., math.inf)))
        assert below["progress_passed"] is False
        for prediction in (None, Decimal(0), Decimal(-1)):
            missing = _local([trial, trial], [base, base], prediction)
            assert missing["quality_ratios"] == [None, None] and missing["progress_passed"] is False


def test_supplied_word_prediction_preserves_large_cancellation_and_tiny_nonzero() -> None:
    center = {"parameters_hex": [0.0.hex()]*6, "scaled_residual": [0.]*6}
    matrix = [[Decimal.from_float(1e16), Decimal.from_float(-math.nextafter(1e16, math.inf)),
               Decimal(0), Decimal(0), Decimal(0), Decimal(0)]] + [[Decimal(0)]*6 for _ in range(5)]
    with localcontext() as context:
        context.prec = 90
        predicted = _prediction(center, matrix, [Decimal(1)]*6)
        assert predicted["response_scaled"][0] == -2
        matrix[0][0], matrix[0][1] = Decimal.from_float(1e-200), Decimal(0)
        assert _prediction(center, matrix, [Decimal(1)]*6)["response_scaled"][0] != 0


def test_independent_cold_import_has_no_producer_solver_or_native_dependency() -> None:
    code = """
import sys
import space_nav.research_native_closure_audit
for name in sys.modules:
    assert name not in {'space_nav.research_native_closure', 'space_nav.research_sensitivity_native'}
    assert not name.startswith(('scipy', 'numpy', 'tudatpy', 'spiceypy'))
"""
    checked = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True,
                             text=True, timeout=5, check=False)
    assert checked.returncode == 0, checked.stderr


def test_full285_rows_and_twenty_batches_are_independently_checked() -> None:
    from test_research_native_closure import Toy, bundle as shared_bundle, fit
    data = shared_bundle(zero=True)

    def solver(fun: Any, x: Any, **kwargs: Any) -> Any:
        for _ in range(20):
            fun(x)
            kwargs["jac"](x)
            residual = fun(x)
        return fit(x, residual, nfev=40, njev=20, status=0)

    observed = solve(data, factory=Toy(data), solver=solver, clock=Clock(), deadline_s=1420.)
    checked = audit(data, observed)
    assert checked["rows_checked"] == 285 and checked["jacobians_checked"] == 20
    assert observed["attempted_arcs"] == observed["completed_arcs"] == 855
    assert checked["confirmed_closure"] is True
    assert checked["final_local"]["quality_ratios"] == [None, None]
    assert checked["final_local"]["progress_passed"] is False


def test_no_model_return_has_no_local_quality_but_retains_global_seed_comparison() -> None:
    from test_research_native_closure import Toy, fit
    data = bundle()

    def solver(fun: Any, x: Any, **kwargs: Any) -> Any:
        return fit(x, fun(x), nfev=1, njev=0)

    observed = solve(data, factory=Toy(data), solver=solver, clock=Clock(), deadline_s=1420.)
    checked = audit(data, observed)
    assert checked["final_local"]["prediction_reason"] == "no model"
    assert checked["final_local"]["quality_ratios"] == [None, None]
    assert checked["global_seed"]["reductions"] == [0., 0.]


@pytest.mark.parametrize("cap", ["objectives", "batches"])
def test_partial_work_cap_evidence_retains_all_completed_attempts_without_selection(cap: str) -> None:
    from test_research_native_closure import Toy
    data = bundle()

    def solver(fun: Any, x: Any, **kwargs: Any) -> None:
        if cap == "objectives":
            for _ in range(41):
                fun(x)
        else:
            fun(x)
            for _ in range(21):
                kwargs["jac"](x)

    observed = solve(data, factory=Toy(data), solver=solver, clock=Clock(), deadline_s=1420.)
    checked = audit(data, observed)
    assert checked["status"] == "passed-partial-evidence-only"
    assert checked["confirmed_closure"] is False and observed["selected_row_id"] is None


def test_failed_exact_seed_replay_is_valid_negative_evidence_and_stops_before_solver() -> None:
    from test_research_native_closure import Toy, one_batch
    data = bundle()
    observed = solve(data, factory=Toy(data, failure="seed"), solver=one_batch, clock=Clock(), deadline_s=1420.)
    checked = audit(data, observed)
    assert checked["seed_replay_passed"] is False
    assert checked["status"] == "passed-partial-evidence-only"
    assert checked["rows_checked"] == 1 and observed["solver_calls"] == 0


@pytest.mark.parametrize("key", ["returned_repeat_id", "center_last_id", "seed_last_id"])
def test_negative_or_boolean_verification_ids_cannot_alias_real_replay_rows(key: str) -> None:
    data = bundle()
    observed = result(data)
    observed["verification"][key] = -1
    with pytest.raises(ValueError, match="verification row identity"):
        audit(data, observed)


_CONTINUATION = "native-trf-central-continuation-v1"


def continuation_bundle() -> dict[str, Any]:
    data = bundle()
    data["method"] = _CONTINUATION
    return data


def test_continuation_normal_status0_return_keeps_eighteen_requests_and_all_replays() -> None:
    from test_research_native_closure import Toy, fit
    data = continuation_bundle()
    before = deepcopy(data)

    def solver(fun: Any, x: Any, **kwargs: Any) -> Any:
        assert kwargs["max_nfev"] == 18
        for index in range(18):
            point = [value-index*.001 for value in x]
            residual = fun(point)
            kwargs["jac"](point)
        return fit(point, residual, nfev=18, njev=18, status=0)

    observed = solve(data, factory=Toy(data), solver=solver, clock=Clock(), deadline_s=1420.)
    assert observed["status"] == "completed", observed["first_error"]
    assert observed["method"] == _CONTINUATION and observed["solver_settings"]["max_nfev"] == 18
    assert observed["objective_requests"] == 18 and len(observed["jacobians"]) == 18
    assert observed["optimizer"]["status"] == 0 and observed["optimizer"]["success"] is False
    assert observed["termination"] == "solver-limit"
    checked = audit(data, observed)
    assert checked["status"] == "passed-complete-evidence-only"
    assert checked["confirmed_closure"] is False and checked["nominal_closure"] is False
    assert checked["final_local"]["quality_ratios"] == pytest.approx([1., 1.], abs=1e-10)
    for key in ("returned_repeat_id", "center_last_id", "seed_last_id"):
        assert observed["verification"][key] is not None
    assert data == before


def test_continuation_global_reductions_use_the_new_observation_seed() -> None:
    from test_research_native_closure import Toy, fit
    data = continuation_bundle()
    earlier = result(bundle())
    data["seed"] = deepcopy(earlier["rows"][earlier["selected_row_id"]])
    assert data["seed"]["parameters_hex"] != bundle()["seed"]["parameters_hex"]

    def solver(fun: Any, x: Any, **kwargs: Any) -> Any:
        fun(x)
        kwargs["jac"](x)
        point = [value-.001 for value in x]
        return fit(point, fun(point), nfev=2, njev=1, status=0)

    observed = solve(data, factory=Toy(data), solver=solver, clock=Clock(), deadline_s=1420.)
    assert observed["status"] == "completed", observed["first_error"]
    checked = audit(data, observed)
    repeated = observed["rows"][observed["verification"]["returned_repeat_id"]]
    expected = float((sum(Fraction(value)**2 for value in data["seed"]["scaled_residual"])
                      - sum(Fraction(value)**2 for value in repeated["scaled_residual"]))/2)
    assert checked["global_seed"]["reductions"] == [expected, expected]
    assert "quality_ratios" not in checked["global_seed"]
    assert checked["final_local"]["quality_ratios"] == pytest.approx([1., 1.], abs=1e-10)


@pytest.mark.parametrize("method", [None, False, 1, {}, "native-trf-central-full-v1", "native-trf-central-continuation-v2"])
def test_unknown_null_or_explicit_legacy_bundle_method_is_rejected(method: Any) -> None:
    data = continuation_bundle()
    observed = result(data)
    data["method"] = method
    with pytest.raises(ValueError, match="recognized fixed continuation method"):
        audit(data, observed)


@pytest.mark.parametrize("method", [None, False, {}, "native-trf-central-full-v1", "native-trf-central-continuation-v2"])
def test_continuation_result_method_must_join_the_input_identity(method: Any) -> None:
    data = continuation_bundle()
    observed = result(data)
    observed["method"] = method
    with pytest.raises(ValueError, match="result schema/method"):
        audit(data, observed)


def test_continuation_method_cannot_be_inferred_from_a_result_when_absent_in_bundle() -> None:
    data = continuation_bundle()
    observed = result(data)
    del data["method"]
    with pytest.raises(ValueError, match="result schema/method"):
        audit(data, observed)


@pytest.mark.parametrize(("path", "replacement"), [
    (("solver_settings", "max_nfev"), 40), (("objective_requests",), 19),
    (("solver_settings", "ftol"), 1e-7), (("solver_settings", "x_scale", 2), 600.),
    (("verification", "center_last_id"), None), (("selected_row_id",), 2),
    (("final_resources_verified",), False), (("rows", 1, "settings"), {"manufactured": "tighter"}),
    (("rows", 2, "boundary_masses_kg", 2), 999.), (("nominal_closure",), True),
])
def test_continuation_tampering_preserves_every_original_guard(
        path: tuple[str | int, ...], replacement: Any) -> None:
    data = continuation_bundle()
    observed = result(data)
    assert observed["status"] == "completed", observed["first_error"]
    _set(observed, path, replacement)
    with pytest.raises(ValueError):
        audit(data, observed)


def test_continuation_nineteenth_request_is_retained_failure_without_fallback() -> None:
    from test_research_native_closure import Toy
    data = continuation_bundle()

    def solver(fun: Any, x: Any, **kwargs: Any) -> None:
        for _ in range(19):
            fun(x)

    observed = solve(data, factory=Toy(data), solver=solver, clock=Clock(), deadline_s=1420.)
    checked = audit(data, observed)
    assert checked["status"] == "passed-partial-evidence-only"
    assert observed["objective_requests"] == 18 and observed["selected_row_id"] is None
    assert observed["optimizer"] is None and checked["confirmed_closure"] is False
    assert all(value is None for value in observed["verification"].values())


def test_legacy_absence_keeps_old_method_settings_and_audit_schema() -> None:
    data = bundle()
    observed = result(data)
    assert "method" not in data
    assert observed["method"] == "native-trf-central-full-v1"
    assert observed["solver_settings"]["max_nfev"] == 40
    checked = audit(data, observed)
    assert checked["schema"] == "ariadna-e26-native-closure-audit-v1"
    assert "method" not in checked
    assert checked["status"] == "passed-complete-evidence-only"
    assert checked["rows_checked"] == 30


def _affine_pin(value: Any) -> str:
    return sha256((json.dumps(value, sort_keys=True, allow_nan=False)+"\n").encode()).hexdigest()


def _affine_repin(model: dict[str, Any], observed: dict[str, Any]) -> None:
    observed["model"] = deepcopy(model)
    observed["model_sha256"] = _affine_pin(model)
    observed["result_sha256"] = _affine_pin({k: v for k, v in observed.items() if k != "result_sha256"})


def _affine_case(*, residual: list[float] | None = None, matrix: list[list[float]] | None = None,
                 h: list[float] | None = None, z: list[float] | None = None,
                 status: int = 1) -> tuple[dict[str, Any], dict[str, Any]]:
    from space_nav.research_native_closure import produce_affine
    from test_research_native_closure import affine_fit, manufactured_model
    model = manufactured_model(residual=residual, matrix=matrix, h=h)
    observed = produce_affine(model, solver=lambda *a, **k: affine_fit(z, status=status),
                              clock=lambda: 100., deadline_s=130.)
    assert observed["status"] == "completed", observed["first_error"]
    return model, observed


@pytest.mark.parametrize("status", [-1, 0, 1, 2, 3])
def test_affine_independent_witness_survives_every_actual_solver_status(status: int) -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case(status=status)
    before = deepcopy((model, observed))
    checked = audit_affine(model, observed)
    assert checked["classification"] == "affine-witness"
    assert checked["certificate"]["block_norm_squared"] == ["3/16", "3/16"]
    assert checked["certificate"]["cost"] == "3/16"
    assert checked["physical_target_closure"] is checked["model_adopted"] is False
    assert (model, observed) == before


@pytest.mark.parametrize(("residual", "classification", "cost"), [
    ([2., 0., 0., 0., 0., 0.], "affine-box-exclusion", "2"),
    ([1., 1., 0., 0., 0., 0.], "inconclusive", "1"),
    ([1.25, 0., 0., 0., 0., 0.], "inconclusive", "25/32"),
    ([0.]*6, "affine-witness", "0"),
])
def test_affine_rankzero_exact_zero_equal_bound_and_separate_block_gates(
        residual: list[float], classification: str, cost: str) -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case(residual=residual, matrix=[[0.]*6 for _ in range(6)], status=0)
    checked = audit_affine(model, observed)
    certificate = checked["certificate"]
    assert checked["classification"] == classification
    assert certificate["gradient"] == ["0"]*6
    assert certificate["cost"] == certificate["lower_bound"] == cost
    if 0 < Fraction(cost) <= 1:
        assert Fraction(certificate["block_norm_squared"][0]) > 1


def test_affine_block_boundary_uses_the_exact_saved_binary_word_without_epsilon() -> None:
    from space_nav.research_native_closure_audit import audit_affine
    for word, expected in ((1., "affine-witness"), (math.nextafter(1., math.inf), "inconclusive")):
        model, observed = _affine_case(residual=[word, 0., 0., 0., 0., 0.],
                                      matrix=[[0.]*6 for _ in range(6)])
        checked = audit_affine(model, observed)
        assert checked["classification"] == expected
        assert Fraction(checked["certificate"]["block_norm_squared"][0]) == Fraction(word)**2


@pytest.mark.parametrize("sign", [-1, 1])
def test_affine_support_uses_correct_original_box_face_and_exact_quadratic_oracle(sign: int) -> None:
    from space_nav.research_native_closure_audit import audit_affine
    matrix = [[0.]*6 for _ in range(6)]
    matrix[0][0] = float(sign)
    model, observed = _affine_case(residual=[10., 0., 0., 0., 0., 0.], matrix=matrix, status=-1)
    checked = audit_affine(model, observed)
    certificate = checked["certificate"]
    face = Fraction(float.fromhex(model["bounds"]["lower_hex" if sign > 0 else "upper_hex"][0]))
    center = Fraction(model["center"]["parameters"][0])
    expected = 50+10*sign*(face-center)
    assert Fraction(certificate["lower_bound"]) == expected > 1
    assert checked["classification"] == "affine-box-exclusion"
    # C(y)-[C(x)+g*(y-x)] is the nonnegative quadratic remainder.
    for y in (face, Fraction(0), Fraction(1)):
        q = 10+sign*(y-center)
        support = 50+10*sign*(y-center)
        assert q*q/2-support == (y-center)**2/2
        assert q*q/2 >= expected


def test_affine_certificate_uses_actual_binary_x_and_single_rounded_matrix_words() -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case(h=[1e-5]*6, z=[.1]*6,
                                  matrix=[[.1 if i == j else 0. for j in range(6)] for i in range(6)])
    checked = audit_affine(model, observed)
    center = [Fraction(v) for v in model["center"]["parameters"]]
    delta = [Fraction(float.fromhex(v))-base for v, base in zip(observed["delivered_x_hex"], center)]
    assert checked["certificate"]["delta"] == [str(v) for v in delta]
    assert delta != [Fraction(float.fromhex(v))*Fraction(.1) for v in model["h_hex"]]
    raw_differs = False
    for axis in range(6):
        plus, minus = model["probes"][2*axis:2*axis+2]
        raw = ((Fraction(plus["scaled_residual"][axis])-Fraction(minus["scaled_residual"][axis]))
               /(Fraction(plus["parameters"][axis])-Fraction(minus["parameters"][axis])))
        word = Fraction(float.fromhex(model["jacobian"]["matrix_hex"][axis][axis]))
        raw_differs = raw_differs or raw != word
        expected = Fraction(model["center"]["scaled_residual"][axis])+word*delta[axis]
        assert Fraction(checked["certificate"]["q"][axis]) == expected
    assert raw_differs


@pytest.mark.parametrize(("path", "replacement"), [
    (("certificate", "q", 0), "0"), (("certificate", "block_norm_squared", 0), "0"),
    (("certificate", "cost"), "0"), (("certificate", "gradient", 0), "0"),
    (("certificate", "lower_bound"), "2"), (("classification",), "affine-box-exclusion"),
    (("delivered_x_hex", 0), (0.).hex()), (("controls_hex", 0), (0.).hex()),
    (("mapping_valid",), False), (("optimizer", "x_hex", 0), (1.).hex()),
    (("optimizer", "status"), True), (("optimizer", "nit"), 101),
    (("native_evaluations",), True), (("spice_calls",), 1), (("integration_calls",), 1),
    (("scientific_acceptance",), True), (("physical_target_closure",), True),
    (("solver_calls",), 2), (("solver_settings", "tol"), 1e-8),
    (("finished_monotonic_s",), 99.), (("first_error",), "ignored"),
])
def test_affine_rehashed_result_tampering_is_rejected(
        path: tuple[str | int, ...], replacement: Any) -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case()
    _set(observed, path, replacement)
    _affine_repin(model, observed)
    with pytest.raises(ValueError):
        audit_affine(model, observed)


@pytest.mark.parametrize(("path", "replacement"), [
    (("center", "id"), 125), (("jacobian", "id"), 8), (("jacobian", "center_id"), 125),
    (("jacobian", "probe_ids", 0), 126), (("probes", 0, "parent"), 125),
    (("probes", 0, "axis"), True), (("probes", 0, "sign"), "-"),
    (("jacobian", "plus_offset_hex", 0), (.1).hex()),
    (("jacobian", "matrix_hex", 0, 0), (.1).hex()),
    (("bounds", "lower_hex", 0), (0.).hex()), (("h_hex", 0), (.1).hex()),
    (("center", "controls_hex", 0), (0.).hex()),
    (("center", "boundary_masses_kg", 2), 999.),
    (("inputs", "context", "orientation"), "ECLIPJ2000"),
])
def test_affine_rehashed_source_identity_secant_mapping_and_mass_tampering_is_rejected(
        path: tuple[str | int, ...], replacement: Any) -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case()
    _set(model, path, replacement)
    _affine_repin(model, observed)
    with pytest.raises(ValueError):
        audit_affine(model, observed)


@pytest.mark.parametrize("damage", ["mass", "states-count", "state-dimension", "initial", "final", "profile", "counts"])
def test_affine_independent_complete_saved_row_invariants_are_required(damage: str) -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case()
    row = model["probes"][0]
    if damage == "mass":
        model["inputs"]["dry_mass_kg"] = row["boundary_masses_kg"][1]
        row["boundary_masses_kg"][1] = model["inputs"]["dry_mass_kg"]
    elif damage == "states-count":
        row["boundary_states_si"].pop()
    elif damage == "state-dimension":
        row["boundary_states_si"][1] = [0.]*5
    elif damage == "initial":
        row["boundary_states_si"][0][0] = 1.
    elif damage == "final":
        row["boundary_states_si"][-1] = [1.]*6
    elif damage == "profile":
        row["actual_profile"] = "tighter"
    else:
        row["completed_arcs"] = True
    _affine_repin(model, observed)
    with pytest.raises(ValueError):
        audit_affine(model, observed)


def test_affine_all_saved_boundaries_strictly_exceed_dry_even_within_ledger_tolerance() -> None:
    from space_nav.research_native_closure_audit import _affine_row
    model, _ = _affine_case()
    inputs, row = model["inputs"], model["center"]
    inputs.update(initial_mass_kg=1000., dry_mass_kg=999.99, mass_rate_kg_s=1.,
                  maximum_burn_s=1000.-999.99)
    x = [.125, -.125, .999998, -.25, -.125, .999998]
    duration = x[2]*inputs["maximum_burn_s"]
    commands = [x[0], x[1], x[5]*duration, x[3], x[4], (1-x[5])*duration]
    first, last = 1000.-commands[2], 1000.-(commands[2]+commands[5])
    row.update(parameters=x, parameters_hex=[v.hex() for v in x], controls=commands,
               controls_hex=[v.hex() for v in commands], final_mass_kg=last,
               boundary_masses_kg=[1000., first, first, last])
    _affine_row(row, inputs, 126, "objective")
    assert 0 < first-inputs["dry_mass_kg"] < 1e-6
    row["boundary_masses_kg"][1:3] = [inputs["dry_mass_kg"]]*2
    with pytest.raises(ValueError, match="original saved mass ledger"):
        _affine_row(row, inputs, 126, "objective")


@pytest.mark.parametrize(("path", "replacement", "label"), [
    (("inputs", "maximum_burn_s"), 499., "available propellant"),
    (("inputs", "model", "B_hex", 0, 0), "not-a-hex-word", "hexadecimal"),
    (("inputs", "settings", "tighter"), [], "profiles/provenance"),
    (("inputs", "nominal_baseline", "residual_si", 0), 999., "baseline residual"),
    (("inputs", "historical_nominal", 0, "final_mass_kg"), 0., "observation mass"),
    (("inputs", "provenance"), [], "profiles/provenance"),
    (("inputs", "flight_time_s"), 300., "positive coast"),
])
def test_affine_original_input_invariants_are_independently_rechecked(
        path: tuple[str | int, ...], replacement: Any, label: str) -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case()
    _set(model, path, replacement)
    _affine_repin(model, observed)
    with pytest.raises(ValueError, match=label):
        audit_affine(model, observed)


def test_affine_partial_failure_retains_invalid_actual_solver_diagnostics_without_promotion() -> None:
    from space_nav.research_native_closure import produce_affine
    from space_nav.research_native_closure_audit import audit_affine
    from test_research_native_closure import affine_fit, manufactured_model
    model = manufactured_model()
    observed = produce_affine(model, solver=lambda *a, **k: affine_fit(status=9),
                              clock=lambda: 100., deadline_s=130.)
    assert observed["optimizer"]["status"] == 9 and observed["first_error"]
    checked = audit_affine(model, observed)
    assert checked["classification"] == "refusal" and checked["certificate"] is None
    observed.update(solver_calls=0, status="preflight-refused")
    _affine_repin(model, observed)
    with pytest.raises(ValueError, match="without a solver call"):
        audit_affine(model, observed)


def test_affine_independent_deadline_and_backwards_clock_fail_without_a_certificate() -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model, observed = _affine_case()
    for values, deadline in (([100., 160.], 160.), ([100., 99.], 130.)):
        readings = iter(values)
        with pytest.raises(ValueError, match="monotonic deadline"):
            audit_affine(model, observed, clock=lambda: next(readings), deadline_s=deadline)


def test_affine_just_outside_original_box_refuses_without_clipping_or_a_new_solve() -> None:
    from space_nav.research_native_closure import produce_affine
    from space_nav.research_native_closure_audit import audit_affine
    from test_research_native_closure import affine_fit, manufactured_model
    model = manufactured_model(h=[1e-5]*6)
    origin = model["center"]["parameters"][0]
    h = float.fromhex(model["h_hex"][0])
    upper = float.fromhex(model["bounds"]["upper_hex"][0])
    z = [math.nextafter((upper-origin)/h, math.inf)]+[0.]*5
    observed = produce_affine(model, solver=lambda *a, **k: affine_fit(z),
                              clock=lambda: 100., deadline_s=130.)
    assert float.fromhex(observed["delivered_x_hex"][0]) > upper
    assert observed["solver_calls"] == 1 and observed["certificate"] is None
    checked = audit_affine(model, observed)
    assert checked["classification"] == "refusal" and checked["certificate"] is None


def test_affine_cold_auditor_rejects_producer_solver_and_native_imports() -> None:
    code = """
import importlib.abc
import sys
class Forbidden(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in {'space_nav.research_native_closure', 'space_nav.research_sensitivity_native'} or fullname.startswith(('scipy', 'numpy', 'tudatpy', 'spiceypy')):
            raise AssertionError('forbidden import: '+fullname)
sys.meta_path.insert(0, Forbidden())
from space_nav.research_native_closure_audit import audit_affine, validate_affine_model
assert callable(audit_affine) and callable(validate_affine_model)
"""
    checked = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True,
                             text=True, timeout=5, check=False)
    assert checked.returncode == 0, checked.stderr
