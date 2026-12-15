"""Producer qualification for the fixed, artificial172-point locality ladder."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
from typing import Any

import pytest
from space_nav import research_orbit_closure as producer
from space_nav import research_orbit_goal as goal
from space_nav import research_sensitivity as sensitivity
from test_research_orbit_locality_audit import bundle, Polynomial


def collect(data: dict[str, Any], factory: Any = None, **kw: Any) -> dict[str, Any]:
    return producer.collect_locality(
        data,
        factory=factory or Polynomial(data),
        deadline_s=7200.0,
        clock=lambda: 0.0,
        **kw,
    )


def test_frozen_full172_plan_precedes_factory_and_never_optimizes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = bundle()
    original = deepcopy(data)
    snapshots = []

    def forbidden(*args: Any, **kw: Any) -> Any:
        raise AssertionError("locality must never initialize or optimize")

    monkeypatch.setattr(goal, "initialize", forbidden)
    import scipy.optimize

    monkeypatch.setattr(scipy.optimize, "least_squares", forbidden)
    toy = Polynomial(data)

    def prepare(inputs: Any, deadline: float) -> Any:
        assert len(snapshots) == 1 and len(snapshots[0]["plan"]) == 172
        assert snapshots[0]["rows"] == []
        assert snapshots[0]["plan_sha256"]
        return toy(inputs, deadline)

    result = collect(
        data, prepare, persist=lambda value: snapshots.append(deepcopy(value))
    )
    assert result["status"] == "completed", result["first_error"]
    assert result["native_evaluations"] == 172
    assert result["attempted_arcs"] == result["completed_arcs"] == 516
    assert result["solver_calls"] == result["initializer_calls"] == 0
    assert result["optimizer"] is None
    assert result["scientific_acceptance"] is result["closure_candidate"] is False
    assert result["final_resources_verified"]
    assert len(result["diagnostics"]["columns"]) == 84
    assert result["coordinate_units"] == [
        "rad",
        "rad",
        "dimensionless",
        "rad",
        "rad",
        "dimensionless",
    ]
    assert len(result["diagnostics"]["profile_contrasts"]) == 42
    assert len(result["diagnostics"]["center_replays"]) == 2
    assert len(result["diagnostics"]["profile_boundary_comparisons"]) == 86
    assert data == original
    assert len({point["phase_hex"] for point in result["observations"]}) == 1
    _, derivative = goal.target(
        goal.from_record(data["goal"]), float.fromhex(data["phase_hex"])
    )
    assert result["target_phase_column_hex"] == [(-v).hex() for v in derivative]
    plan = result["plan"]
    for first in range(86):
        assert plan[first]["parameters_hex"] == plan[first + 86]["parameters_hex"]
        assert plan[first]["controls_hex"] == plan[first + 86]["controls_hex"]
    center = [Fraction(float.fromhex(word)) for word in data["seed"]["parameters_hex"]]
    spans = sensitivity.decode(data["inputs"]["model"]["h_hex"])
    for row in plan:
        if row["axis"] is None:
            continue
        axis, level = row["axis"], row["level"]
        point = float(
            center[axis]
            + (1 if row["sign"] == "+" else -1) * Fraction(spans[axis]) / 4**level
        )
        offset = Fraction(point) - center[axis]
        assert row["parameters_hex"][axis] == point.hex()
        assert row["factor_hex"] == (4.0**-level).hex()
        assert row["actual_offset_ratio"] == [
            str(offset.numerator),
            str(offset.denominator),
        ]


@pytest.mark.parametrize(
    "curvature,cubic,noise",
    [
        (0, 0, Fraction()),
        (100, 0, Fraction()),
        (0, 100, Fraction()),
        (0, 0, Fraction(1, 2**30)),
    ],
)
def test_empirical_columns_retain_exact_actual_operand_secants(
    curvature: int, cubic: int, noise: Fraction
) -> None:
    data = bundle()
    result = collect(
        data, Polynomial(data, curvature=curvature, cubic=cubic, noise=noise)
    )
    assert result["status"] == "completed", result["first_error"]
    for column in result["diagnostics"]["columns"]:
        center, plus, minus = [
            result["rows"][column[key]]
            for key in ("center_row_id", "plus_row_id", "minus_row_id")
        ]
        axis = column["axis"]
        x0, xp, xm = [
            Fraction(float.fromhex(row["parameters_hex"][axis]))
            for row in (center, plus, minus)
        ]
        for name, a, b, span in [
            ("forward", plus, center, xp - x0),
            ("backward", center, minus, x0 - xm),
            ("central", plus, minus, xp - xm),
        ]:
            oracle = [
                float((Fraction(a) - Fraction(b)) / span)
                for a, b in zip(a["final_state_si"], b["final_state_si"])
            ]
            assert column[name + "_si"] == oracle
            assert column[name + "_hex"] == [v.hex() for v in oracle]
    if curvature:
        first, last = (
            result["diagnostics"]["columns"][0],
            result["diagnostics"]["columns"][6],
        )
        assert (
            first["one_sided_difference"]["position"]["difference_norm"]
            > last["one_sided_difference"]["position"]["difference_norm"]
        )
    if noise:
        first, last = (
            result["diagnostics"]["columns"][0],
            result["diagnostics"]["columns"][6],
        )
        assert last["central_si"][0] > first["central_si"][0]


def test_zero_null_subnormal_and_unrepresentable_nonzero_norms() -> None:
    zeros = [Fraction()] * 6
    contrast = producer._locality_contrast(zeros, zeros)
    assert contrast["position"] == {
        "difference_norm": 0.0,
        "reference_norm": 0.0,
        "relative": None,
        "reason": "zero-reference",
    }
    tiny = [Fraction(1, 2**1074), *zeros[1:]]
    contrast = producer._locality_contrast(tiny, zeros)
    assert contrast["position"]["relative"] == 1
    assert contrast["position"]["reference_norm"] == math.ulp(0.0)
    with pytest.raises(ValueError, match="representable locality"):
        producer._locality_contrast([Fraction(1, 2**1075), *zeros[1:]], zeros)
    with pytest.raises(ValueError, match="representable locality"):
        producer._locality_contrast([Fraction(2**1024), *zeros[1:]], zeros)


@pytest.mark.parametrize(
    "damage",
    [
        "phase",
        "seed-pin",
        "id",
        "process",
        "missing-pin",
        "retained-source",
        "collapsed",
        "out-of-bound",
    ],
)
def test_invalid_frozen_source_and_points_refuse_before_factory(damage: str) -> None:
    data = bundle()
    if damage == "phase":
        data["phase_hex"] = (0.8).hex()
    elif damage == "seed-pin":
        data["provenance"]["restart_seed_row_sha256"] = "f" * 64
    elif damage == "id":
        data["provenance"]["restart_seed_row_id"] = 999
    elif damage == "process":
        data["provenance"]["restart_process_passed"] = False
    elif damage == "missing-pin":
        del data["provenance"]["restart_result_sha256"]
    elif damage == "retained-source":
        data["provenance"]["data_profile"] = "retained"
    elif damage == "collapsed":
        data["inputs"]["model"]["h_hex"][0] = math.ulp(0.0).hex()
    else:
        data["seed"]["parameters_hex"][0] = (100.0).hex()
    calls = []

    def forbidden(*args: Any) -> Any:
        calls.append(True)
        raise AssertionError("factory forbidden")

    result = collect(data, forbidden)
    assert result["status"] == "preflight-refused" and result["first_error"]
    assert result["rows"] == [] and calls == []


@pytest.mark.parametrize("failure", ["native", "settings", "mass", "plan", "final"])
def test_partial_first_failure_preserved_with_valid_diagnostic_prefix(
    failure: str,
) -> None:
    data = bundle()
    toy = Polynomial(data)
    original = toy.evaluate

    def evaluate(row: dict[str, Any], deadline: float) -> None:
        if row["id"] == 17 and failure == "native":
            row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
            raise RuntimeError("first manufactured locality failure")
        original(row, deadline)
        if row["id"] == 17 and failure == "settings":
            row["settings"] = {}
        if row["id"] == 17 and failure == "mass":
            row["boundary_masses_kg"][1] += 1
        if row["id"] == 17 and failure == "plan":
            row["parameters_hex"][0] = (100.0).hex()

    def factory(inputs: Any, deadline: float) -> Any:
        def verify(end: float) -> None:
            if failure == "final":
                raise OSError("first manufactured final resource failure")

        return evaluate, verify

    result = collect(data, factory)
    assert result["status"] == "partial-failed" and result["first_error"]
    assert result["final_resources_verified"] is False
    if failure == "final":
        assert len(result["rows"]) == 172
        assert len(result["diagnostics"]["columns"]) == 84
    else:
        assert len(result["rows"]) == 18
        assert len(result["observations"]) == 17
        assert len(result["diagnostics"]["columns"]) == 8
        assert result["rows"][-1]["error"]
    assert result["scientific_acceptance"] is False


def test_plan_mutation_and_collection_clock_cannot_dispatch_extra_points() -> None:
    data = bundle()
    toy = Polynomial(data)

    def mutate(value: dict[str, Any]) -> None:
        if value["rows"]:
            value["plan"][1]["axis"] = 5

    # Persist receives a copy: an external sink cannot alter the live frozen plan.
    result = collect(data, toy, persist=mutate)
    assert result["status"] == "completed", result["first_error"]
    assert result["plan"][1]["axis"] == 0

    class Clock:
        now = 0.0

        def __call__(self) -> float:
            return self.now

    clock = Clock()

    def prepare(inputs: Any, deadline: float) -> Any:
        def evaluate(row: dict[str, Any], end: float) -> None:
            toy.evaluate(row, end)
            if row["id"] == 17:
                clock.now = 7081.0

        return evaluate, lambda _: None

    result = producer.collect_locality(
        data, factory=prepare, deadline_s=7200.0, clock=clock
    )
    assert result["status"] == "partial-failed"
    assert "deadline" in result["first_error"]
    assert len(result["rows"]) == 18
    assert result["collection_deadline_s"] == 7080.0
