"""Injected E46 progress, refresh, refusal and independent cold replay."""
from collections.abc import Iterable
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e36.trial import digest
from space_nav.research_e41 import continuation as c, numerics as n
from space_nav.research_e41.storage import trial_at
from test_e46_continuation_model import anchor, initial, row


class Store:
    def __init__(self, center: list[str], bundle: dict[str, Any], base: dict[str, Any]) -> None:
        self.center, self.bundle, self.base = center, bundle, base
        self.records: dict[str, dict[str, Any]] = {}
        self.calls: list[tuple[str, str]] = []
        self.fail_native = self.fail_profile = self.reject_first = False
        self.constant_response = False
        self.confirmations = 0
        for role in ('T2', 'T3'):
            self._record('baseline-'+role, center, role, None if role == 'T2' else row((0.0,)*6)['cutoff'])

    def _record(self, ref: str, raw: list[str], role: str, frozen: list[str] | None) -> str:
        z = tuple((float.fromhex(v)-float.fromhex(a))/d for v, a, d in zip(raw, self.center, n.D, strict=True))
        values = tuple((20.0 if i in (0, 3) else 0.0)+(0.0 if self.constant_response else 10.0*z[i])
                       for i in range(6))
        value = row(values)
        trial = trial_at(raw, self.bundle['anchor'], self.base)
        assert trial is not None
        value['trial'] = trial.record()
        if role == 'T3':
            value['cutoff'] = frozen
        self.records[ref] = {'raw': raw, 'role': role, 'frozen': frozen, 'row': value}
        return ref

    def observe(self, raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        self.calls.append((role, str(raw)))
        for ref, record in self.records.items():
            if (record['raw'], record['role'], record['frozen']) == (raw, role, frozen):
                return ref
        ref = self._record(f'case-{len(self.records)-2:08d}', raw, role, frozen)
        if len(self.calls) == 1:
            if self.fail_native:
                self.records[ref]['row']['status'] = 'blocked'
            if self.reject_first:
                self.records[ref]['row'] = row((20.0, 0.0, 0.0, 20.0, 0.0, 0.0))
        return ref

    def checked(self, ref: str, raw: list[str], role: str, frozen: list[str] | None = None) -> dict[str, Any]:
        record = self.records[ref]
        assert (record['raw'], record['role'], record['frozen']) == (raw, role, frozen)
        return self.row(ref)

    def row(self, ref: str) -> dict[str, Any]:
        return deepcopy(self.records[ref]['row'])

    def profiles(self, t2: str, t3: str) -> dict[str, Any]:
        return {'admitted': not self.fail_profile or t2 == 'baseline-T2',
                'profile_anchor': anchor(self.row(t2))}

    def references(self) -> set[str]:
        return set(self.records)

    def evidence(self, refs: Iterable[str]) -> dict[str, str]:
        return {ref: digest(self.records[ref]) for ref in sorted(set(refs))}

    def confirm(self, t2: str, t3: str) -> None:
        self.confirmations += 1

    def confirmation(self, t2: str, t3: str) -> dict[str, Any]:
        assert self.confirmations == 1
        return {'confirmed': True}


def setup() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], Store]:
    model, center, _ = initial()
    base = {'seed': {'initial_mass_kg_hex': (1000.0).hex(), 'dry_mass_kg_hex': (500.0).hex()},
            'mass_rate': (1.0).hex()}
    bundle = {'anchor': {'epochs_tdb_s_hex': n.words((0.0, 20.0, 100.0, 980.0, 1000.0))}}
    store = Store(center, bundle, base)
    value = {'center_hex': center, 't2': 'baseline-T2', 't3': 'baseline-T3',
             'model': model, 'radius_hex': (2.0).hex()}
    return bundle, base, value, store


def analytic_solver(model: dict[str, Any], baseline: dict[str, Any], dom: n.Domain, radius: float,
                    *, zero: bool = False) -> dict[str, Any]:
    """Produce a hand-known affine solution with a normal E41 raw return."""
    matrix, _, _ = n._model(model)
    values = n.scaled(baseline)
    offset = tuple(max(-radius, min(radius, -values[i]/matrix[i][i]))
                   if i < 6 and not zero else 0.0 for i in range(7))
    matrix, values = n._objective_workview(matrix, values, True)
    rows, limits = n._constraints(dom, radius)
    common = n._common(matrix, values, radius)
    objective, gradient = n._objective(matrix, values, common)
    returned = SimpleNamespace(x=offset, jac=gradient(offset), fun=objective(offset), status=0,
                               success=True, message='analytic artificial return', nit=1, nfev=1, njev=1)
    captured = n._capture(returned, 64, rows, limits, objective, gradient, dom)
    captured['continue'] = False
    raw = {'offset_hex': n.words(offset), 'original_offset_hex': n.words(offset),
           'ray_factor_hex': (1.0).hex(), 'radius': radius, 'objective_common_hex': common.hex(),
           'initial_batch': 64, 'solver_returns': [captured], 'solver_status': 0,
           'solver_calls': 1, 'solver_iterations': 1, 'objective_kind': 'relative-block-v1'}
    return n.audit_prediction(model, baseline, raw, dom)


def test_first_proposal_uses_no_stencil_and_closes_with_conditional_t3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bundle, base, value, store = setup()
    result = c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    assert result['outcome'] == 'numerical-orbit-closed' and result['accepted_steps'] == 1
    assert [role for role, _ in store.calls] == ['T2', 'T3']
    monkeypatch.setattr(store, 'observe', lambda *args: pytest.fail('cold dispatch'))
    monkeypatch.setattr(store, 'confirm', lambda *args: pytest.fail('cold confirmation'))
    assert c.audit(tmp_path, bundle, base, store) == result


def test_completed_bad_prediction_refreshes_then_resumes_progress(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    store.reject_first = True
    result = c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    assert result['outcome'] == 'numerical-orbit-closed' and result['accepted_steps'] >= 1
    events = [c.read(path) for path in sorted((tmp_path/'events').iterdir())]
    assert events[0]['result']['confirmed'] is False
    assert events[1]['kind'] == 'refresh' and len(events[1]['refs']) == 29
    assert events[1]['refs'][0] == 'baseline-T2'
    assert c.audit(tmp_path, bundle, base, store) == result


@pytest.mark.parametrize('failure', ['native', 'profile'])
def test_first_physical_failure_stops_without_acceptance(tmp_path: Path, failure: str) -> None:
    bundle, base, value, store = setup()
    store.fail_native = failure == 'native'
    store.fail_profile = failure == 'profile'
    result = c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    assert result['outcome'] == failure+'-refused' and result['accepted_steps'] == 0
    assert len(store.calls) == (1 if failure == 'native' else 2)
    assert c.audit(tmp_path, bundle, base, store) == result


def test_tampered_decision_or_dispatch_after_stop_is_rejected(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    first = tmp_path/'events/event-00000000.json'
    event = c.read(first)
    event['result']['confirmed'] = False
    first.write_bytes(c.encode(event))
    with pytest.raises(ValueError, match='actual decision'):
        c.audit(tmp_path, bundle, base, store)


def test_cancellation_after_prediction_dispatches_no_trial(tmp_path: Path) -> None:
    bundle, base, value, store = setup()

    def cancelled_solver(model: dict[str, Any], baseline: dict[str, Any], dom: n.Domain, radius: float) -> dict[str, Any]:
        proposal = analytic_solver(model, baseline, dom, radius)
        (tmp_path/'cancel.request').write_text('cancel')
        return proposal

    result = c.drive(tmp_path, bundle, base, store, value, solver=cancelled_solver)
    assert result['outcome'] == 'cancelled' and store.calls == []
    assert c.audit(tmp_path, bundle, base, store, expected_initial=value) == result


def test_extra_event_field_is_not_ignored(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    path = tmp_path/'events/event-00000000.json'
    event = c.read(path)
    event['physical_rank'] = 6
    path.write_bytes(c.encode(event))
    with pytest.raises(ValueError, match='event fields'):
        c.audit(tmp_path, bundle, base, store)


def test_surrogate_stop_refreshes_then_resolved_observed_model_progresses(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    calls = 0

    def stalled_once(model: dict[str, Any], baseline: dict[str, Any], dom: n.Domain, radius: float) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        return analytic_solver(model, baseline, dom, radius, zero=calls == 1)

    result = c.drive(tmp_path, bundle, base, store, value, solver=stalled_once)
    events = [c.read(path) for path in sorted((tmp_path/'events').iterdir())]
    assert events[0]['proposal']['action'] == 'stop'
    assert events[0]['candidate'] is None and events[0]['outcome'] == 'not-started'
    assert events[1]['kind'] == 'refresh' and events[1]['model']['kind'] == 'observed'
    assert result['outcome'] == 'numerical-orbit-closed'
    assert c.audit(tmp_path, bundle, base, store) == result


def test_surrogate_stop_unresolved_refresh_stops_once(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    store.constant_response = True

    def stalled(model: dict[str, Any], baseline: dict[str, Any], dom: n.Domain, radius: float) -> dict[str, Any]:
        return analytic_solver(model, baseline, dom, radius, zero=True)

    result = c.drive(tmp_path, bundle, base, store, value, solver=stalled)
    assert result['outcome'] == 'unresolved-current-response'
    assert result['accepted_steps'] == 0 and len(store.calls) == 28
    assert len(list((tmp_path/'events').iterdir())) == 2
    assert c.audit(tmp_path, bundle, base, store) == result


def test_solver_return_is_published_before_solver_exception(tmp_path: Path) -> None:
    bundle, base, value, store = setup()

    def interrupted(model: dict[str, Any], baseline: dict[str, Any], dom: n.Domain, radius: float,
                    *, record_return: Any) -> dict[str, Any]:
        record_return({'retained_before_exception': True})
        raise ValueError('artificial solver interruption')

    with pytest.raises(ValueError, match='artificial solver interruption'):
        c.drive(tmp_path, bundle, base, store, value, solver=interrupted)
    assert c.read(tmp_path/'solver/attempt-00000000/return-00000000.json') == {'retained_before_exception': True}
    assert store.calls == [] and list((tmp_path/'events').iterdir()) == []


def test_initial_h_anchor_is_checked_before_any_dispatch(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    value['model'] = initial(high_offset=1.0)[0]
    with pytest.raises(ValueError, match='initial H anchor'):
        c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    assert not (tmp_path/'initial.json').exists() and store.calls == []


@pytest.mark.parametrize("malformed", [False, True])
def test_unconsumed_valid_or_malformed_observation_is_refused(tmp_path: Path, malformed: bool) -> None:
    bundle, base, value, store = setup()
    result = c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    assert result["outcome"] == "numerical-orbit-closed"
    ref = "case-99999999"
    if malformed:
        store.records[ref] = {"malformed": True}
    else:
        raw = list(value["center_hex"])
        raw[-1] = (float.fromhex(raw[-1])+n.D[-1]).hex()
        store._record(ref, raw, "T2", None)
    with pytest.raises(ValueError, match="unconsumed or missing physical observation"):
        c.audit(tmp_path, bundle, base, store, expected_initial=value)


def test_unsolicited_confirmation_after_first_refusal_is_refused(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    store.fail_native = True
    result = c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    assert result["outcome"] == "native-refused" and store.confirmations == 0
    folder = tmp_path/"confirmation"
    folder.mkdir()
    (folder/"extra.json").write_text("{}\n")
    with pytest.raises(ValueError, match="unconsumed confirmation evidence"):
        c.audit(tmp_path, bundle, base, store, expected_initial=value)


@pytest.mark.parametrize("damage", ["reordered", "gap", "noncanonical"])
def test_resealed_case_order_cannot_replace_actual_dispatch_sequence(tmp_path: Path, damage: str) -> None:
    bundle, base, value, store = setup()
    c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    path = tmp_path/"events/event-00000000.json"
    event = c.read(path)
    first, second = event["candidate"], event["t3"]
    assert (first, second) == ("case-00000000", "case-00000001")
    if damage == "reordered":
        store.records[first], store.records[second] = store.records[second], store.records[first]
        event["candidate"], event["t3"] = second, first
    else:
        replacement = "case-00000002" if damage == "gap" else "case-000000000"
        store.records[replacement] = store.records.pop(first)
        event["candidate"] = replacement
    event["evidence"] = store.evidence([event["candidate"], event["t3"]])
    path.write_bytes(c.encode(event))
    with pytest.raises(ValueError, match="first-consumption order differs"):
        c.audit(tmp_path, bundle, base, store, expected_initial=value)


def stiff_setup(coefficient: float, physical_factor: float = 1.0
                ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], Store]:
    """An affine manufactured response with tiny represented closing controls."""
    from space_nav.research_e41 import continuation_model as models

    bundle, base, value, _ = setup()
    center = value["center_hex"]

    class StiffStore(Store):
        def _record(self, ref: str, raw: list[str], role: str, frozen: list[str] | None) -> str:
            super()._record(ref, raw, role, frozen)
            z = tuple((float.fromhex(v)-float.fromhex(a))/d
                      for v, a, d in zip(raw, self.center, n.D, strict=True))
            actual = row(tuple((20.0 if i in (0, 3) else 0.0)+physical_factor*coefficient*z[i]
                               for i in range(6)))
            actual["trial"] = self.records[ref]["row"]["trial"]
            if role == "T3":
                actual["cutoff"] = frozen
            self.records[ref]["row"] = actual
            return ref

    store = StiffStore(center, bundle, base)
    high = store.row("baseline-T2")
    matrix = [[coefficient if i == j else 0.0 for j in range(7)] for i in range(6)]
    prior = {"fine": matrix, "coarse": deepcopy(matrix), "noise": [0.01, 0.02],
             "widths": [0.25, 0.125]}
    previous = n.decode(center, 7)
    previous = (*previous[:6], previous[6]-n.D[6])
    value["model"] = models.initialize(prior, high, high, high, n.words(previous), center, anchor(high),
                                        provenance={"fixture": "artificial-stiff-affine"})
    return bundle, base, value, store


def test_tiny_actual_closed_pair_confirms_before_unused_broyden_update(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bundle, base, value, store = stiff_setup(1e18)
    monkeypatch.setattr(c.models, "accepted_update", lambda *a, **k: pytest.fail("closed pair needs no Broyden"))
    result = c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    event = c.read(tmp_path/"events/event-00000000.json")
    raw = store.records[event["candidate"]]["raw"]
    assert not c.models.secant_resolution(value["center_hex"], raw)["resolved"]
    assert event["deferred_update_reason"] == "closed-actual-pair" and event["next_model"] is None
    assert result["outcome"] == "numerical-orbit-closed" and result["accepted_steps"] == 1
    assert store.confirmations == 1 and len(store.calls) == 2
    assert c.audit(tmp_path, bundle, base, store, expected_initial=value) == result


def test_unresolved_accepted_h_secant_refreshes_at_new_anchor_before_next_proposal(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bundle, base, value, store = stiff_setup(1e18, physical_factor=0.5)
    monkeypatch.setattr(c.models, "accepted_update", lambda *a, **k: pytest.fail("unresolved secant needs refresh"))
    result = c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    events = [c.read(path) for path in sorted((tmp_path/"events").iterdir())]
    assert [event["kind"] for event in events] == ["attempt", "refresh", "attempt", "confirmation"]
    first, refresh = events[:2]
    assert first["deferred_update_reason"] == "unresolved-H-secant" and first["next_model"] is None
    assert refresh["refs"][0] == first["candidate"]
    assert refresh["model"]["kind"] == "observed"
    assert refresh["model"]["baseline_scaled"] == list(n.scaled(store.row(first["candidate"])))
    assert events[2]["deferred_update_reason"] == "closed-actual-pair"
    assert result["outcome"] == "numerical-orbit-closed" and result["accepted_steps"] == 2
    assert store.confirmations == 1
    assert c.audit(tmp_path, bundle, base, store, expected_initial=value) == result


def test_invalid_resolved_model_update_is_not_hidden_by_refresh(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bundle, base, value, store = stiff_setup(10.0, physical_factor=0.5)

    def invalid(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise ValueError("manufactured invalid model witness")

    monkeypatch.setattr(c.models, "accepted_update", invalid)
    with pytest.raises(ValueError, match="manufactured invalid model witness"):
        c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    assert [role for role, _ in store.calls] == ["T2", "T3"]
    assert not (tmp_path/"result.json").exists()



def test_maintained_default_solver_selects_relative_objective(tmp_path: Path) -> None:
    bundle, base, value, store = setup()
    result = c.drive(tmp_path, bundle, base, store, value)
    event = c.read(tmp_path/"events/event-00000000.json")
    assert event["proposal"]["objective_kind"] == "relative-block-v1"
    assert result["outcome"] == "numerical-orbit-closed"
    assert c.audit(tmp_path, bundle, base, store) == result


def test_legacy_proposal_recipe_cannot_dispatch_in_current_controller(tmp_path: Path) -> None:
    bundle, base, value, store = setup()

    def legacy(model: dict[str, Any], baseline: dict[str, Any], dom: n.Domain,
               radius: float) -> dict[str, Any]:
        proposed = analytic_solver(model, baseline, dom, radius)
        proposed.pop("objective_kind")
        return proposed

    with pytest.raises(ValueError, match="E46 proposal objective differs"):
        c.drive(tmp_path, bundle, base, store, value, solver=legacy)
    assert not store.calls


@pytest.mark.parametrize("recipe", [None, "gate-v1", True, "relative-block-v2"])
def test_cold_controller_requires_declared_current_objective(tmp_path: Path, recipe: object) -> None:
    bundle, base, value, store = setup()
    c.drive(tmp_path, bundle, base, store, value, solver=analytic_solver)
    path = tmp_path/"events/event-00000000.json"
    event = c.read(path)
    if recipe is None:
        event["proposal"].pop("objective_kind")
    else:
        event["proposal"]["objective_kind"] = recipe
    path.write_bytes(c.encode(event))
    with pytest.raises(ValueError, match="E46 proposal objective differs"):
        c.audit(tmp_path, bundle, base, store)
