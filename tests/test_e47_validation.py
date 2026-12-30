"""Coordinate-only measured response and shared validation dispatch/cold replay."""
from __future__ import annotations

import builtins
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e41 import continuation as c, continuation_model as legacy, numerics as n
from space_nav.research_e47 import model, optimization, policy, validation
from test_e47_model import _anchor, _fixture, _matrices, _row
from test_e47_policy import EndpointStore

Record = dict[str, Any]


def _scoped() -> tuple[Record, list[str], Record]:
    center = n.words((0.0, 0.0, 100.0, 0.0, 0.0, 100.0, 0.0))
    left, right = _matrices()
    baseline = _row((100.0,) * 6, (0.0,) * 6)
    rows, offsets = [baseline], [[0.0] * 7]
    for axis in (3, 4, 6):
        for width in n.WIDTHS:
            for sign in (1.0, -1.0):
                z = tuple(sign * width if j == axis else 0.0 for j in range(7))
                raw = n.words(n.Probe("oracle", z).controls(center))
                represented = legacy.secant_resolution(center, raw)["offset"]
                rows.append(_row(tuple(100.0 + n._dot(row, tuple(represented)) for row in left),
                                 tuple(n._dot(row, tuple(represented)) for row in right)))
                offsets.append(represented)
    value = model.scoped_observed(_anchor(baseline), rows, n.WIDTHS, axes=[3, 4, 6],
        center_hex=center, represented_offsets=offsets, provenance={"oracle": "independent endpoint law"})
    return value, center, baseline


def _setup() -> tuple[Record, Record, Record, EndpointStore]:
    good, _, _ = _fixture()
    center = n.words((0.0, 0.0, 100.0, 0.0, 0.0, 100.0, 0.0))
    base = {"seed": {"initial_mass_kg_hex": (2000.0).hex(), "dry_mass_kg_hex": (500.0).hex()},
            "mass_rate": (1.0).hex()}
    bundle = {"anchor": {"epochs_tdb_s_hex": n.words((0.0, 100.0, 1000.0, 9900.0, 10000.0))}}
    store = EndpointStore(center, bundle, base)
    store.records["baseline-T3"]["frozen"] = store.records["baseline-T2"]["row"]["cutoff"]
    store.records["baseline-T3"]["row"]["cutoff"] = store.records["baseline-T2"]["row"]["cutoff"]
    previous = n.words(tuple(x - d * 0.1 for x, d in zip(n.decode(center, 7), n.D, strict=True)))
    baseline = store.row("baseline-T2")
    bad = model.accepted_update(good, baseline, baseline, previous, center, _anchor(baseline))
    assert bad["validation_required"] and bad["validation_plan"]["axes"] == list(range(7))
    state = {"center_hex": center, "t2": "baseline-T2", "t3": "baseline-T3", "model": bad,
             "radius_hex": (1.5).hex()}
    return bundle, base, state, store


def test_coordinate_measurements_preserve_unknown_complement_and_real_right_position(
        monkeypatch: pytest.MonkeyPatch) -> None:
    value, _, _ = _scoped()
    assert value["admitted"] and value["surrogate_rank"] <= 3 and value["physical_rank"] is None
    assert value["scope"] == {"kind": "coordinate", "axes": [3, 4, 6],
        "unmeasured_columns": "undefined", "radius_cap_normalized": 0.125}
    assert value["fine"][0][3] == pytest.approx(-0.5)
    assert value["fine"][2][6] == pytest.approx(-0.25)
    for side in model.SUPPORT:
        for axis in (0, 1, 2, 5):
            assert value["reference"]["column_uncertainty"][side][axis] == [None, None]
            assert all(row[axis] == 0.0 for row in value["endpoint_response"][side]["fine"])
    original = builtins.__import__
    def guard(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            raise AssertionError('cold scientific import ' + name)
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', guard)
    assert model.audit(value) == value
    for key in ("fine", "endpoint_response", "scope"):
        altered = deepcopy(value)
        if key == "fine":
            altered[key][0][0] = 10.0
        elif key == "endpoint_response":
            altered[key]["right"]["fine"][0][3] = 0.0
        else:
            altered[key]["radius_cap_normalized"] = 1.5
        with pytest.raises(ValueError, match="differs"):
            model.audit(altered)


def test_accepted_scoped_step_invalidates_current_response_without_learning_columns() -> None:
    value, center, before = _scoped()
    z = (0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0)
    raw = n.words(n.Probe("candidate", z).controls(center))
    left, right = _matrices()
    after = _row(tuple(100.0 + n._dot(row, z) for row in left), tuple(n._dot(row, z) for row in right))
    updated = model.accepted_update(value, before, after, center, raw, _anchor(after))
    assert not updated["admitted"] and updated["validation_required"]
    assert updated["validation_plan"]["axes"] == [3, 4, 6]
    assert updated["fine"] == value["fine"] and updated["physical_rank"] is None
    assert model.audit(updated) == updated
    raw = n.words(n.Probe("bad", (0.1,) + (0.0,) * 6).controls(center))
    with pytest.raises(ValueError, match="leaves measured"):
        model.accepted_update(value, before, after, center, raw, _anchor(after))


def test_starting_plan_is_bound_to_accepted_pair_scope_radius_and_profiles() -> None:
    bundle, base, state, store = _setup()
    plan = validation.starting_plan(state, bundle, base, store, rationale="Right-only scope tests cheaper current responses; left controls frozen")
    assert plan["axes"] == [3, 4, 6] and plan["new_observations"] == 12
    assert plan["radius_hex"] == (1.5).hex() and plan["global_radius_unchanged"]
    assert plan["scoped_local_radius_cap_normalized"] == plan["widths"][1] == 0.125
    assert not plan["local_cap_is_curvature_bound"] and store.calls == []
    assert validation.audit_starting_plan(plan, state, bundle, base, store) == plan
    for key, value in (("axes", [0, 1, 2, 5]), ("radius_hex", (2.0).hex()),
                       ("accepted_profile_sha256", '0' * 64), ("noise_floor", [0.0, 0.0])):
        altered = deepcopy(plan)
        altered[key] = value
        if encode(altered) == encode(plan):
            continue
        with pytest.raises(ValueError):
            validation.audit_starting_plan(altered, state, bundle, base, store)
    with pytest.raises(ValueError, match="cheaper-scope"):
        validation.starting_plan(state, bundle, base, store, axes=list(range(7)), rationale="full refresh")


@pytest.mark.parametrize("native_failure", [False, True])
def test_shared_controller_retains_plan_before_probes_and_replays_partial_evidence(
        tmp_path: Path, native_failure: bool) -> None:
    bundle, base, state, store = _setup()
    plan = validation.starting_plan(state, bundle, base, store, rationale="Measure right-only scope before a restricted correction")
    original = store.observe
    def observe(raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        retained = c.read(tmp_path / 'validation-plans/refresh-00000000.json')
        assert retained['state_sha256'] == c.digest(state)
        assert all(raw[axis] == state['center_hex'][axis] for axis in (0, 1, 2, 5))
        return original(raw, role, frozen)
    store.observe = observe
    store.fail_native = native_failure
    def solver(response: Record, baseline: Record, domain: n.Domain, radius: float) -> Record:
        assert response['scope']['axes'] == [3, 4, 6] and radius == 1.5
        result = optimization.solve(response, baseline, domain, radius)
        (tmp_path/'cancel.request').write_text('artificial stop after measured refresh and solver receipt')
        return result
    selected = policy.Policy(starting_plan=plan)
    result = c.drive(tmp_path, bundle, base, store, state, solver=solver, policy=selected)
    event = c.read(tmp_path/'events/event-00000000.json')
    assert event['kind'] == 'refresh' and event['validation_plan']['path'].startswith('validation-plans/')
    assert len(store.calls) == (1 if native_failure else 12)
    assert result['outcome'] == ('native-refused' if native_failure else 'cancelled')
    assert result['last_center_hex'] == state['center_hex']
    store.observe = lambda *args: pytest.fail('cold dispatched')
    assert c.audit(tmp_path, bundle, base, store, policy=policy.Policy(starting_plan=plan)) == result
    path = tmp_path / event['validation_plan']['path']
    altered = c.read(path)
    altered['scope']['axes'] = [0, 1, 2]
    path.write_bytes(encode(altered))
    with pytest.raises(ValueError, match='validation plan'):
        c.audit(tmp_path, bundle, base, store, policy=policy.Policy(starting_plan=plan))


def test_scoped_model_replays_in_fresh_cold_python_and_rejects_relabelled_width(tmp_path: Path) -> None:
    value, _, _ = _scoped()
    path = tmp_path / "scoped.json"
    path.write_bytes(encode(value))
    source = Path(__file__).resolve().parents[1] / "src"
    script = """import builtins,json,sys
sys.path.insert(0,sys.argv[1])
original=builtins.__import__
def guard(name: str, *args: object, **kwargs: object) -> object:
    if name.split('.')[0] in {'numpy','scipy','tudatpy','spiceypy'}:
        raise AssertionError('cold scientific import '+name)
    return original(name,*args,**kwargs)
builtins.__import__=guard
from space_nav.research_e47.model import audit
with open(sys.argv[2],'rb') as stream: value=json.load(stream)
audit(value)
"""
    result = subprocess.run([sys.executable, "-IB", "-c", script, str(source), str(path)],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    altered = deepcopy(value)
    altered["inputs"]["widths"] = [0.5, 0.25]
    with pytest.raises(ValueError, match="commanded width"):
        model.audit(altered)


def test_explicit_full_fallback_is_not_an_automatic_later_refresh() -> None:
    value, center, before = _scoped()
    raw = n.words(n.Probe("accepted", (0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0)).controls(center))
    after = _row((100.0,) * 6, (0.05, 0.0, 0.0, 0.0, -1.0, 0.0))
    bad = model.accepted_update(value, before, after, center, raw, _anchor(after))
    state = {"center_hex": raw, "t2": "baseline-T2", "t3": "baseline-T3",
             "model": bad, "radius_hex": (1.5).hex()}
    domain = n.Domain(n.decode(raw, 7), (0.0, 100.0, 1000.0, 9900.0, 10000.0),
                      2000.0, 500.0, 1.0)
    record, _ = validation._record(state, domain, tuple(range(7)), "Explicit full fallback",
                                   "The previously measured right-only span cannot provide useful progress")
    assert record["scope"] is None and record["new_observations"] == 28
    selected = policy.Policy(starting_plan=record | {"accepted_profile_sha256": "0" * 64})
    assert selected.refresh_refusal(bad) is None
    changed = deepcopy(bad)
    changed["provenance"] = {"different-parent": True}
    assert selected.refresh_refusal(changed) == "explicit-new-validation-selection-required"


def test_direct_shared_controller_refuses_unchecked_start_selection_before_observation(tmp_path: Path) -> None:
    bundle, base, state, store = _setup()
    selected = validation.starting_plan(state, bundle, base, store, rationale="Right-only scope")
    selected["accepted_profile_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="starting validation plan differs"):
        c.drive(tmp_path, bundle, base, store, state, policy=policy.Policy(starting_plan=selected))
    assert store.calls == [] and not (tmp_path / "initial.json").exists()


def test_constant_fresh_left_shift_cannot_hide_in_zero_signed_columns() -> None:
    value, _, _ = _scoped()
    inputs = deepcopy(value["inputs"])
    shifted = [inputs["rows"][0]]
    for row in inputs["rows"][1:]:
        left = n.decode(row["left_state_hex"], 7)
        right = n.decode(row["right_state_hex"], 7)
        shifted.append(_row(tuple(left[i] / n.PROFILE_GATES[i // 3] + 20.0 for i in range(6)),
                            tuple(right[i] / n.PROFILE_GATES[i // 3] for i in range(6))))
    inputs["rows"] = shifted
    checked = model._build_scoped(inputs)
    assert checked["fine"] == value["fine"]
    assert not checked["admitted"] and checked["validation_required"]
    assert checked["diagnostics"]["reasons"] == ["fixed-endpoint-baseline-disagreement"]
    assert len(checked["diagnostics"]["fixed_endpoint_failures"]) == 24
    assert checked["diagnostics"]["even_response_is_not_a_curvature_bound"]
    assert all(not row["passed"] for row in checked["diagnostics"]["fixed_endpoint_baseline_screen"]["left"]["comparisons"])
    assert model.audit(checked) == checked
