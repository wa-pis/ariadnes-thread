"""Independent ADR0400 saved-trace checks; artificial endpoints, no SPICE."""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
import math
from typing import Any

import pytest
from space_nav import research_orbit_audit as audit
from space_nav import research_orbit_closure as producer
from test_research_native_closure import Toy
from test_research_orbit_closure import fit, one_batch
from test_research_orbit_continuation import block as legacy_block
from test_research_orbit_epoch_span_audit import bundle as epoch_bundle, oracle
from test_research_orbit_span import near_bound_case


_METHOD = 'native-trf-padded-exact-epoch-span-v1'
_OLD = 'native-trf-lsmr-epoch-span-v1'
_RECIPE = {'method': 'trf', 'tr_solver': 'exact', 'loss': 'linear',
           'x_scale': [.25, .25, .1, .25, .25, .1, .25],
           'ftol': 1e-12, 'xtol': 1e-12, 'gtol': 1e-8, 'max_nfev': 18,
           'verbose': 0, 'workers': None, 'tr_options': {}}


def bundle(*, zero: bool = False) -> dict[str, Any]:
    data = epoch_bundle(zero=zero)
    data['method'] = _METHOD
    return data


def check(data: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    return audit.audit(data, result, deadline_s=60., clock=lambda: 0.)


def cap_solver(fun: Any, x: list[float], **settings: Any) -> Any:
    residual = fun(x)
    settings['jac'](x)
    trial = list(x)
    trial[0] += math.copysign(.001, residual[0])
    axis = max(range(3, 6), key=lambda index: abs(residual[index]))
    trial[axis] -= math.copysign(.001, residual[axis])
    for _ in range(17):
        residual = fun(trial)
    return fit(trial, residual, nfev=18, njev=1)


@pytest.fixture(scope='module')
def complete() -> tuple[dict[str, Any], dict[str, Any]]:
    data = bundle()
    result = producer.solve(data, factory=Toy(data), solver=cap_solver,
                            deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    return data, result


@pytest.fixture(scope='module')
def old_complete() -> tuple[dict[str, Any], dict[str, Any]]:
    return legacy_block()


def successor(data: dict[str, Any], result: dict[str, Any], method: str) -> dict[str, Any]:
    report = audit.check_continuation(data, result)
    assert report['eligible']
    updated = deepcopy(data)
    updated['method'] = method
    repeat = result['verification']['returned_repeat_id']
    updated['seed'] = deepcopy(result['rows'][repeat])
    previous = data['provenance'].get('continuation_source')
    anchor = previous['anchor_seed'] if previous else data['seed']
    updated['provenance']['continuation_source'] = {
        'schema': 'ariadna-e29-continuation-source-v1', 'capsule_sha256': 'a'*64,
        'request_sha256': 'b'*64, 'bundle_sha256': audit._pin(data),
        'result_sha256': audit._pin(result), 'audit_sha256': 'c'*64,
        'seed_row_sha256': audit._pin(updated['seed']), 'seed_row_id': repeat,
        'selected_row_id': result['selected_row_id'], 'phase_hex': report['returned_phase_hex'],
        'process_passed': True, 'anchor_seed': deepcopy(anchor), 'research_eligibility': report}
    return updated


def test_own_recipe_and_seven_word_return_preserve_physical_trace(
        complete: tuple[Any, Any]) -> None:
    data, result = complete
    before = deepcopy(data), deepcopy(result)
    report = check(data, result)
    assert report['method'] == result['method'] == _METHOD
    assert report['passed'] and report['complete'] and report['qualification_only']
    assert result['solver_settings'] == _RECIPE
    assert len(result['optimizer']['fun']) == 7 and result['optimizer']['fun'][-1].hex() == 0.0.hex()
    selected = result['observations'][result['selected_row_id']]
    assert [v.hex() for v in result['optimizer']['fun'][:6]] == [v.hex() for v in selected['scaled_residual']]
    assert all(len(row['parameters_hex']) == 6 for row in result['rows'])
    assert all(len(row['scaled_residual']) == 6 for row in result['observations'])
    assert all(len(matrix['matrix']) == 6 and all(len(row) == 7 for row in matrix['matrix'])
               for matrix in result['jacobians'])
    h, lo, hi, _ = oracle(data)
    assert result['h_hex'] == [v.hex() for v in h]
    assert result['bounds'] == {'lower_hex': [v.hex() for v in lo]+[(-math.tau).hex()],
                                'upper_hex': [v.hex() for v in hi]+[math.tau.hex()]}
    assert not report['confirmed_closure'] and not report['joint_progress_passed']
    assert not report['command_progress_passed'] and not report['scientific_acceptance']
    assert not report['model_adopted'] and not report['continuous_safety_verified']
    assert (data, result) == before


@pytest.mark.parametrize('damage', ['missing', 'extra', 'nonzero', 'negative-zero', 'boolean',
                                    'integer-zero', 'nonfinite', 'physical-word'])
def test_genuine_fun_shape_tail_and_first_six_words_refuse_in_both_checks(
        complete: tuple[Any, Any], damage: str) -> None:
    data, original = complete
    result = deepcopy(original)
    fun = result['optimizer']['fun']
    if damage == 'missing':
        fun.pop()
    elif damage == 'extra':
        fun.append(0.)
    elif damage == 'nonzero':
        fun[-1] = math.nextafter(0., math.inf)
    elif damage == 'negative-zero':
        fun[-1] = -0.
    elif damage == 'boolean':
        fun[-1] = False
    elif damage == 'integer-zero':
        fun[-1] = 0
    elif damage == 'nonfinite':
        fun[-1] = math.inf
    else:
        fun[0] = math.nextafter(fun[0], math.inf)
    for inspect in (check, audit.check_continuation):
        with pytest.raises(ValueError):
            inspect(data, result)


@pytest.mark.parametrize('damage', ['solver', 'options', 'ftol', 'xtol', 'gtol', 'max-nfev',
                                    'workers', 'verbose-bool', 'scale-bool', 'extra'])
def test_independent_exact_recipe_rejects_numerical_reinterpretation(damage: str) -> None:
    recipe = deepcopy(_RECIPE)
    if damage == 'solver':
        recipe['tr_solver'] = 'lsmr'
    elif damage == 'options':
        recipe['tr_options'] = {'regularize': True}
    elif damage in ('ftol', 'xtol', 'gtol'):
        recipe[damage] *= 10
    elif damage == 'max-nfev':
        recipe['max_nfev'] = 19
    elif damage == 'workers':
        recipe['workers'] = 1
    elif damage == 'verbose-bool':
        recipe['verbose'] = False
    elif damage == 'scale-bool':
        recipe['x_scale'][0] = True
    else:
        recipe['padding'] = True
    with pytest.raises(ValueError, match='recipe'):
        audit.check_solver_recipe(recipe, span=True, method=_METHOD)


@pytest.mark.parametrize('damage', ['raw-method', 'raw-recipe', 'bundle-method', 'ledger-padding',
                                    'jacobian-padding', 'claimed-closure'])
def test_method_identity_and_physical_dimensions_cannot_be_relabelled(
        complete: tuple[Any, Any], damage: str) -> None:
    data, result = deepcopy(complete)
    if damage == 'raw-method':
        result['method'] = _OLD
    elif damage == 'raw-recipe':
        result['solver_settings']['tr_solver'] = 'lsmr'
    elif damage == 'bundle-method':
        data['method'] = _OLD
    elif damage == 'ledger-padding':
        result['observations'][result['selected_row_id']]['scaled_residual'].append(0.)
    elif damage == 'jacobian-padding':
        result['jacobians'][0]['matrix'].append([0.]*7)
        result['jacobians'][0]['matrix_hex'].append([0.0.hex()]*7)
    else:
        result['closure_candidate'] = True
    with pytest.raises(ValueError):
        check(data, result)


def test_fraction_cost_uses_six_physical_words_and_old_false_flags_stay_false(
        complete: tuple[Any, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    data, result = complete
    expected = producer.research_continuation(data, result)
    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError('producer arithmetic must not be used by checker')
    monkeypatch.setattr(producer, 'research_continuation', forbidden)
    monkeypatch.setattr(producer, '_validate', forbidden)
    report = audit.check_continuation(data, result)
    assert report == expected and report['method'] == _METHOD and report['eligible']
    with localcontext() as context:
        context.prec = 200
        costs = []
        for key in ('baseline_row_id', 'returned_repeat_id'):
            physical = result['observations'][report[key]]['scaled_residual']
            costs.append(Fraction(sum((Decimal.from_float(v)**2 for v in physical), Decimal())/2))
    assert [report[key] for key in ('baseline_cost_fraction', 'returned_cost_fraction', 'reduction_fraction')] == [
        str(costs[0]), str(costs[1]), str(costs[0]-costs[1])]
    assert not result['progress']['joint_progress_passed'] and not result['progress']['command_progress_passed']
    assert not report['scientific_acceptance'] and not report['model_adopted']


@pytest.mark.parametrize(('parent', 'child'), [(_OLD, _OLD), (_OLD, _METHOD), (_METHOD, _METHOD)])
def test_explicit_parent_method_is_preserved_in_allowed_transitions(
        complete: tuple[Any, Any], old_complete: tuple[Any, Any], parent: str, child: str) -> None:
    source = old_complete if parent == _OLD else complete
    data = successor(*source, child)
    before = deepcopy(data)
    audit._span_input(data)
    assert data['provenance']['continuation_source']['research_eligibility']['method'] == parent
    assert data['method'] == child and data == before


@pytest.mark.parametrize('damage', ['reverse', 'unknown-source', 'unknown-child', 'source-ineligible',
                                    'source-failed', 'replaced-anchor'])
def test_bad_method_transition_or_source_cannot_enter_new_span(
        complete: tuple[Any, Any], damage: str) -> None:
    data = successor(*complete, _METHOD)
    proof = data['provenance']['continuation_source']
    if damage == 'reverse':
        data['method'] = _OLD
    elif damage == 'unknown-source':
        proof['research_eligibility']['method'] = 'native-trf-unpadded-exact-epoch-span-v1'
    elif damage == 'unknown-child':
        data['method'] = 'native-trf-unpadded-exact-epoch-span-v1'
    elif damage == 'source-ineligible':
        proof['research_eligibility']['eligible'] = False
    elif damage == 'source-failed':
        proof['process_passed'] = False
    else:
        proof['anchor_seed'] = deepcopy(data['seed'])
    with pytest.raises(ValueError):
        audit._span_input(data)


def test_actual_pinned_padded_root_has_same_once_only_tighter_gates() -> None:
    data, factory, _ = near_bound_case()
    new = bundle(zero=True)
    data.update(method=_METHOD, numerical_policy=new['numerical_policy'])
    data['inputs']['context']['candidate'] = new['inputs']['context']['candidate']
    result = producer.solve(data, factory=factory, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    report = check(data, result)
    assert report['passed'] and report['complete'] and report['confirmed_closure']
    assert result['nominal_closure'] and result['tighter_closure'] and result['numerical_agreement']
    assert result['optimizer']['fun'][-1].hex() == 0.0.hex()
    assert result['optimizer']['status'] == -2 and result['callbacks'][-1]['stop_requested']
    assert len(result['boundary_agreement']) == 4
    assert sum(row['role'] == 'returned-tighter' for row in result['rows']) == 1
    assert not report['scientific_acceptance'] and not report['model_adopted']


@pytest.mark.parametrize('failure', ['native', 'settings', 'mass', 'final'])
def test_new_method_partial_work_keeps_failed_classification(failure: str) -> None:
    data = bundle()
    result = producer.solve(data, factory=Toy(data, failure=failure), solver=one_batch,
                            deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'partial-failed'
    report = check(data, result)
    assert report['passed'] and not report['complete'] and not report['confirmed_closure']
    with pytest.raises(ValueError, match='complete source result'):
        audit.check_continuation(data, result)


def test_failed_initializer_audits_without_native_or_new_acceptance(complete: tuple[Any, Any]) -> None:
    data, original = complete
    result = deepcopy(original)
    result.update(status='preflight-refused', first_error='manufactured initializer failure',
        rows=[], observations=[], observation_plans=[], jacobians=[], callbacks=[],
        solver_calls=0, objective_requests=0, native_evaluations=0, control_attempts=0,
        attempted_arcs=0, completed_arcs=0, optimizer=None, selected_row_id=None,
        phase0_rad=None, phase0_hex=None, closure_candidate=False, final_resources_verified=False,
        collection_started_monotonic_s=None, collection_finished_monotonic_s=None, collection_elapsed_s=None)
    result['initializer'].update(status='failed', attempts=3, visits=result['initializer']['visits'][:3],
        brackets=[], refinements=[], selected_visit=None, selected_phase_rad=None,
        selected_phase_hex=None, first_error='manufactured initializer failure')
    report = check(data, result)
    assert report['passed'] and not report['complete'] and report['native_evaluations'] == 0
    assert report['method'] == _METHOD and not report['confirmed_closure']


def test_old_epoch_fun_stays_unpadded_and_cannot_accept_a_new_tail(old_complete: tuple[Any, Any]) -> None:
    data, original = old_complete
    assert check(data, original)['method'] == _OLD
    assert len(original['optimizer']['fun']) == 6
    corrupt = deepcopy(original)
    corrupt['optimizer']['fun'].append(0.)
    with pytest.raises(ValueError):
        check(data, corrupt)
    with pytest.raises(ValueError):
        audit.check_continuation(data, corrupt)
