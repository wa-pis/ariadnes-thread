"""Independent ADR0394 checker oracles; all endpoints and sources are artificial."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
from typing import Any

import pytest
from space_nav import research_orbit_audit as audit
from space_nav import research_orbit_closure as producer
from test_research_native_closure import Toy
from test_research_native_closure_cli import _fill
from test_research_orbit_closure import fit
from test_research_orbit_span import bundle, run, near_bound_case


@pytest.fixture(scope='module')
def complete() -> tuple[dict[str, Any], dict[str, Any]]:
    data = bundle(zero=False)
    data['inputs']['model']['h_hex'][0] = (-1.2e-7).hex()
    data['inputs']['model']['h_hex'][1] = (.00390625).hex()
    data['inputs']['model']['u16_hex'] = (-.0009765625).hex()
    result = run(data, Toy(data, nonlinear=True))
    assert result['status'] == 'completed', result['first_error']
    return data, result


def check(data: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    return audit.audit(data, result, deadline_s=60., clock=lambda: 0.)


def test_independent_new_identity_original_words_effective_spans_and_recipe(complete: tuple[Any, Any]) -> None:
    data, result = complete
    original = deepcopy(data), deepcopy(result)
    report = check(data, result)
    assert report['schema'] == 'ariadna-e29-span-audit-v1'
    assert report['method'] == 'native-trf-lsmr-locality-span-v1'
    assert report['passed'] and report['complete'] and report['qualification_only']
    assert not report['scientific_acceptance'] and not report['model_adopted']
    assert result['original_h_hex'][0].startswith('-')
    assert result['base_h_hex'][1] == (.0009765625).hex()
    assert result['h_hex'][0] == float(Fraction(1.2e-7)/64).hex()
    assert result['h_hex'][1] == (2**-14).hex()
    assert result['solver_settings']['ftol'] == result['solver_settings']['xtol'] == 1e-12
    assert result['solver_settings']['gtol'] == 1e-8
    assert result['phase0_hex'] != data['provenance']['locality_basis']['phase_hex']
    assert (data, result) == original


def test_exact_endpoint_chord_oracle_differs_from_old_rounded_residual_method(complete: tuple[Any, Any]) -> None:
    data, result = complete
    batch = result['jacobians'][0]
    different = False
    for axis in range(6):
        ids = batch['probe_ids'][2*axis:2*axis+2]
        plus, minus = [result['rows'][identifier] for identifier in ids]
        op, om = [result['observations'][identifier] for identifier in ids]
        actual_span = Fraction(float.fromhex(plus['parameters_hex'][axis]))-Fraction(float.fromhex(minus['parameters_hex'][axis]))
        for component, scale in enumerate((1000., 1000., 1000., .01, .01, .01)):
            wanted = float((Fraction(plus['final_state_si'][component])-Fraction(minus['final_state_si'][component]))/
                           (actual_span*Fraction(scale)))
            assert batch['matrix'][component][axis].hex() == wanted.hex()
            old = float((Fraction(op['scaled_residual'][component])-Fraction(om['scaled_residual'][component]))/actual_span)
            different |= old.hex() != wanted.hex()
    assert different, 'Fixture must expose the original residual-rounding distinction'
    assert check(data, result)['passed']


@pytest.mark.parametrize('damage', ['policy', 'raw-h', 'base-h', 'effective-h', 'old-inset', 'shrunk-inset',
    'stopping', 'inner-limit', 'units', 'endpoint-column', 'residual-column', 'plan', 'selected-probe',
    'result-method', 'result-schema'])
def test_specific_new_metadata_or_arithmetic_tampering_refuses(complete: tuple[Any, Any], damage: str) -> None:
    data, original = complete
    result = deepcopy(original)
    if damage == 'policy':
        result['numerical_policy']['factors_hex'][0] = (1.).hex()
    elif damage == 'raw-h':
        result['original_h_hex'][0] = result['base_h_hex'][0]
    elif damage == 'base-h':
        result['base_h_hex'][1] = data['inputs']['model']['h_hex'][1]
    elif damage == 'effective-h':
        result['h_hex'][2] = result['base_h_hex'][2]
    elif damage in ('old-inset', 'shrunk-inset'):
        h = float.fromhex(result['base_h_hex'][2])
        old = math.nextafter(float(Fraction(1-1e-6)-Fraction(h)), -math.inf)
        result['bounds']['upper_hex'][2] = old.hex() if damage == 'old-inset' else math.nextafter(old, -math.inf).hex()
    elif damage == 'stopping':
        result['solver_settings']['xtol'] = 1e-8
    elif damage == 'inner-limit':
        result['solver_settings']['tr_options']['maxiter'] = 8
    elif damage == 'units':
        result['coordinate_units'][2] = 's'
    elif damage in ('endpoint-column', 'residual-column'):
        batch = result['jacobians'][0]
        if damage == 'endpoint-column':
            batch['matrix_hex'][0][0] = math.nextafter(batch['matrix'][0][0], math.inf).hex()
        else:
            for axis in range(6):
                p, m = [result['observations'][i] for i in batch['probe_ids'][2*axis:2*axis+2]]
                span = Fraction(float.fromhex(p['parameters_hex'][axis]))-Fraction(float.fromhex(m['parameters_hex'][axis]))
                for component in range(6):
                    value = float((Fraction(p['scaled_residual'][component])-Fraction(m['scaled_residual'][component]))/span)
                    batch['matrix'][component][axis] = value
                    batch['matrix_hex'][component][axis] = value.hex()
    elif damage == 'plan':
        result['jacobians'][0]['probe_plan'][0]['parameters_hex'][0] = data['seed']['parameters_hex'][0]
    elif damage == 'selected-probe':
        result['selected_row_id'] = result['jacobians'][0]['probe_ids'][0]
    elif damage == 'result-method':
        result['method'] = 'native-trf-lsmr-free-mars-phase-v1'
    else:
        result['schema'] = 'ariadna-e29-native-result-v1'
    with pytest.raises(ValueError):
        check(data, result)


@pytest.mark.parametrize('damage', ['extra', 'incomplete', 'hidden-profile', 'source-capsule', 'source-row',
    'source-id-bool', 'phase', 'source-process', 'invalid-pin', 'claimed-retained', 'factor', 'ftol'])
def test_empirical_basis_and_policy_are_independently_authenticated(damage: str) -> None:
    data = bundle()
    basis = data['provenance']['locality_basis']
    if damage == 'extra':
        basis['hidden'] = 0
    elif damage == 'incomplete':
        basis['complete'] = False
    elif damage == 'hidden-profile':
        basis['profile_agreement_passed'] = True
    elif damage == 'source-capsule':
        basis['source_capsule_sha256'] = 'f'*64
    elif damage == 'source-row':
        basis['source_row_sha256'] = 'f'*64
    elif damage == 'source-id-bool':
        basis['source_row_id'] = False
    elif damage == 'phase':
        basis['phase_hex'] = (.8).hex()
    elif damage == 'source-process':
        data['provenance']['restart_process_passed'] = False
    elif damage == 'invalid-pin':
        basis['result_sha256'] = 'z'*64
    elif damage == 'claimed-retained':
        data['provenance']['data_profile'] = 'retained'
    elif damage == 'factor':
        data['numerical_policy']['factors_hex'][2] = (1.).hex()
    else:
        data['numerical_policy']['ftol_hex'] = (1e-8).hex()
    with pytest.raises(ValueError):
        audit._span_input(data)


def test_actual_scipy_genuine_expanded_domain_return_and_tighter_evidence() -> None:
    data, factory, proof = near_bound_case()
    # Independent old-box impossibility inequality; target z is phase invariant.
    old = Fraction(float.fromhex(proof['old_upper_hex']))
    solution = Fraction(float.fromhex(proof['known_solution_hex'][2]))
    assert Fraction(proof['z_gain_m_per_fraction'])*(solution-old) > 1000
    assert data['goal']['inclination_rad'] == data['goal']['body_state_si'][2] == 0.
    result = producer.solve(data, factory=factory, deadline_s=1320., clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    report = check(data, result)
    assert report['confirmed_closure']
    assert result['selected_row_id'] not in [i for batch in result['jacobians'] for i in batch['probe_ids']]
    chosen = result['rows'][result['selected_row_id']]
    assert float.fromhex(chosen['parameters_hex'][2]) > float(old)
    for key in ('returned_repeat_id', 'returned_tighter_id'):
        assert result['rows'][result['verification'][key]]['parameters_hex'] == chosen['parameters_hex']


def test_nominal_and_tighter_roots_with_known_profile_difference_stay_unconfirmed() -> None:
    data = bundle()
    toy = Toy(data)
    def factory(inputs: Any, deadline: float) -> Any:
        def evaluate(row: dict[str, Any], end: float) -> None:
            toy.evaluate(row, end)
            if row['profile'] == 'tighter':
                final = list(row['final_state_si'])
                final[3] += .001
                _fill(inputs, row, final)
        return evaluate, lambda _: None
    result = run(data, factory)
    assert result['status'] == 'completed', result['first_error']
    report = check(data, result)
    assert report['passed'] and report['complete'] and not report['confirmed_closure']
    assert result['nominal_closure'] and result['tighter_closure'] and not result['numerical_agreement']
    tampered = deepcopy(result)
    tampered['numerical_agreement'] = True
    with pytest.raises(ValueError, match='four-boundary numerical gates'):
        check(data, tampered)


@pytest.mark.parametrize('failure', ['native', 'settings', 'mass', 'final'])
def test_valid_partial_evidence_does_not_promote_failed_native_work(failure: str) -> None:
    data = bundle()
    result = run(data, Toy(data, failure=failure))
    report = check(data, result)
    assert report['passed'] and not report['complete'] and not report['confirmed_closure']
    assert not report['scientific_acceptance'] and not result['closure_candidate']


def test_full239_by717_trace_uses_new_schema_without_new_caps() -> None:
    data = bundle()
    def full(fun: Any, x: Any, **settings: Any) -> Any:
        for _ in range(18):
            residual = fun(x)
            settings['jac'](x)
        return fit(x, residual, nfev=18, njev=18)
    result = run(data, solver=full)
    report = check(data, result)
    assert report['native_evaluations'] == 239 and report['attempted_arcs'] == 717
    assert report['jacobian_batches'] == 18 and report['confirmed_closure']


def test_span_and_legacy_recipe_are_distinct() -> None:
    settings = deepcopy(producer.SETTINGS)
    audit.check_solver_recipe(settings)
    with pytest.raises(ValueError):
        audit.check_solver_recipe(settings, span=True)
    settings.update(ftol=1e-12, xtol=1e-12)
    audit.check_solver_recipe(settings, span=True)
    with pytest.raises(ValueError):
        audit.check_solver_recipe(settings)


@pytest.fixture(scope='module', params=['span', 'legacy'])
def failed_tighter(request: pytest.FixtureRequest) -> tuple[dict[str, Any], dict[str, Any]]:
    from test_research_orbit_closure import bundle as legacy_bundle
    data = bundle() if request.param == 'span' else legacy_bundle(zero=True)
    toy = Toy(data)
    def factory(inputs: Any, deadline: float) -> Any:
        def evaluate(row: dict[str, Any], end: float) -> None:
            if row['profile'] == 'tighter':
                row.update(control_attempts=1, attempted_arcs=3, completed_arcs=3)
                raise TimeoutError('manufactured final tighter failure after charged arcs')
            toy.evaluate(row, end)
        return evaluate, lambda _: None
    result = run(data, factory)
    assert result['status'] == 'partial-failed'
    assert result['rows'][-1]['role'] == 'returned-tighter'
    assert result['verification']['returned_tighter_id'] is None
    return data, result


def test_failed_conditional_tighter_tail_is_retained_partial_evidence(failed_tighter: tuple[Any, Any]) -> None:
    data, result = failed_tighter
    original = deepcopy(data), deepcopy(result)
    report = check(data, result)
    assert report['passed'] and not report['complete'] and not report['confirmed_closure']
    assert result['nominal_closure'] is True and result['closure_candidate'] is False
    assert all(result[key] is None for key in ('tighter_closure', 'numerical_agreement', 'boundary_agreement'))
    assert result['rows'][-1]['error'] == result['first_error']
    assert result['rows'][-1]['attempted_arcs'] == result['rows'][-1]['completed_arcs'] == 3
    assert result['observations'][-1]['source_row_id'] == len(result['rows'])-2
    assert report['attempted_arcs'] == 3*len(result['rows'])
    assert (data, result) == original


@pytest.mark.parametrize('damage', ['parent', 'phase', 'command', 'nominal', 'error', 'first-error',
    'tighter_closure', 'numerical_agreement', 'boundary_agreement', 'extra-plan', 'completed-id'])
def test_failed_conditional_tighter_tail_cannot_change_or_promote_candidate(failed_tighter: tuple[Any, Any],
                                                                         damage: str) -> None:
    data, original = failed_tighter
    result = deepcopy(original)
    row = result['rows'][-1]
    if damage == 'parent':
        row['parent'] = result['selected_row_id']
    elif damage == 'phase':
        result['observation_plans'][-1]['phase_hex'] = (.8).hex()
    elif damage == 'command':
        result['observation_plans'][-1]['parameters_hex'][0] = (2.).hex()
    elif damage == 'nominal':
        result['nominal_closure'] = False
    elif damage == 'error':
        row.pop('error')
    elif damage == 'first-error':
        result['first_error'] = 'substituted later failure'
    elif damage in ('tighter_closure', 'numerical_agreement'):
        result[damage] = False
    elif damage == 'boundary_agreement':
        result[damage] = []
    elif damage == 'extra-plan':
        result['observation_plans'].append({**result['observation_plans'][-1], 'source_row_id':len(result['rows'])})
    else:
        result['verification']['returned_tighter_id'] = row['id']
    with pytest.raises(ValueError):
        check(data, result)
