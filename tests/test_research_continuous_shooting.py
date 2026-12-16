"""Independent artificial ADR0402 geometry and uncapped producer qualification."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace
from typing import Any

import pytest
from space_nav import research_continuous_shooting as shooting
from space_nav import research_orbit_closure as old
from test_research_native_closure import Toy
from test_research_orbit_padded_exact import bundle
from test_research_orbit_span import near_bound_case


def records(directory: Path, kind: str | None = None) -> list[dict[str, Any]]:
    values = [json.loads(path.read_bytes()) for path in sorted((directory/'records').glob('*.json'))]
    return [value for value in values if kind is None or value['kind'] == kind]


def point(settings: dict[str, Any], zero: list[float]) -> list[float]:
    from scipy.optimize._lsq.common import make_strictly_feasible
    import numpy as np
    return make_strictly_feasible(np.asarray(zero), *map(np.asarray, settings['bounds'])).tolist()


def returned(x: list[float], residual: list[float], matrix: list[list[float]], settings: dict[str, Any],
             *, nfev: int = 1, njev: int = 1, status: int = 3) -> SimpleNamespace:
    import numpy as np
    from scipy.optimize._lsq.common import CL_scaling_vector, find_active_constraints
    z = np.asarray(x)
    grad = np.asarray(matrix).T.dot(np.asarray(residual))
    lower, upper = map(np.asarray, settings['bounds'])
    return SimpleNamespace(x=z, fun=np.asarray(residual), grad=grad,
        active_mask=find_active_constraints(z, lower, upper, rtol=1e-12),
        cost=.5*np.dot(residual, residual), optimality=np.linalg.norm(grad*CL_scaling_vector(z, grad, lower, upper)[0], ord=np.inf),
        status=status, success=status > 0, message='artificial numerical termination', nfev=nfev, njev=njev)


def one_batch(fun: Any, zero: list[float], **settings: Any) -> Any:
    x = point(settings, zero)
    residual = fun(x)
    matrix = settings['jac'](x)
    assert len(residual) == len(matrix) == 7 and residual[-1].hex() == (0.).hex()
    assert all(value.hex() == (0.).hex() for value in matrix[-1])
    return returned(x, residual, matrix, settings)


def test_exact_fraction_mapping_inward_bounds_and_distinct_raw_aliases() -> None:
    center = [.1, -.3, 1.-2**-40, .25, -2., .7, 0.]
    lower = [math.nextafter(value-1., math.inf) for value in center]
    upper = [math.nextafter(value+1., -math.inf) for value in center]
    zlo, zhi = shooting.centered_bounds(center, lower, upper)
    for i, (c, a, b, x, y) in enumerate(zip(center, lower, upper, zlo, zhi)):
        assert Fraction(x) >= Fraction(a)-Fraction(c)
        assert Fraction(y) <= Fraction(b)-Fraction(c)
        for z in (x, y, 0., math.nextafter(0., math.inf)):
            displaced = [0.]*7
            displaced[i] = z
            actual = shooting.mapped_point(center, displaced, lower, upper)
            assert actual[i] == float(Fraction(c)+Fraction(z))
            assert a <= actual[i] <= b
    alias = [math.nextafter(0., math.inf)]+[0.]*6
    assert alias[0].hex() != (0.).hex()
    assert shooting.mapped_point(center, alias, lower, upper) == center
    with pytest.raises(ValueError):
        shooting.mapped_point(center, [math.inf]+[0.]*6, lower, upper)
    with pytest.raises(ValueError):
        shooting.centered_bounds(center, center, upper)


def test_no_research_quotas_and_full_volume_275_rows_without_restart(tmp_path: Path) -> None:
    data = bundle(zero=False)
    toy = Toy(data)
    calls = []

    def factory(inputs: Any, deadline: float) -> Any:
        assert deadline == sys.float_info.max
        evaluate, verify = toy(inputs, deadline)
        def checked(row: Any, adapter: float) -> None:
            assert adapter == sys.float_info.max
            attempts = records(tmp_path, 'native-attempt')
            assert attempts[-1]['payload']['point']['id'] == row['id']
            evaluate(row, adapter)
        return checked, verify

    def continuous(fun: Any, zero: Any, **settings: Any) -> Any:
        calls.append(True)
        assert zero == [0.]*7 and settings['max_nfev'] == sys.maxsize
        assert settings['tr_solver'] == 'exact' and settings['tr_options'] == {}
        x = point(settings, zero)
        for _ in range(21):
            residual = fun(x)
            matrix = settings['jac'](x)
        return returned(x, residual, matrix, settings, nfev=21, njev=21)

    result = shooting.solve(data, tmp_path, factory=factory, solver=continuous, clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    assert len(calls) == result['counters']['solver_calls'] == 1
    assert result['counters']['objective_requests'] == result['counters']['jacobians'] == 21
    assert result['counters']['native_evaluations'] == 275
    assert result['counters']['attempted_arcs'] == result['counters']['completed_arcs'] == 825
    assert result['final_resources_verified'] and toy.final_verified
    assert not result['confirmed_closure'] and result['termination'] == 'step-stagnation'
    previous = None
    for index, value in enumerate(records(tmp_path)):
        raw = (tmp_path/f'records/{index:012d}.json').read_bytes()
        assert value['sequence'] == index and value['previous_sha256'] == previous
        previous = sha256(raw).hexdigest()
    assert result['records'] == len(records(tmp_path)) and result['last_record_sha256'] == previous
    assert json.loads((tmp_path/'checkpoint.json').read_bytes()) == result
    assert json.loads((tmp_path/'result.json').read_bytes()) == result
    assert not any(result[key] for key in ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified'))
    with pytest.raises(ValueError, match='fresh empty'):
        shooting.solve(data, tmp_path, factory=toy, solver=continuous)


def test_initial_center_matches_pinned_physical_recipe_and_secondary_start(tmp_path: Path) -> None:
    import numpy as np
    from scipy.optimize._lsq.common import make_strictly_feasible
    data = bundle(zero=False)
    # Use an independently pinned binary64 near-upper source, updating the
    # artificial anchor consistently through the existing fixture helper.
    from test_research_orbit_span import repin, _fill
    _, x, _, lo, hi = old._validate(data)
    x[2] = math.nextafter(hi[2], -math.inf)
    data['seed'].update(parameters=x, parameters_hex=[v.hex() for v in x])
    from space_nav import research_sensitivity as sensitivity
    data['seed']['controls_hex'] = sensitivity.words(sensitivity.controls(x, data['inputs']['maximum_burn_s']))
    _fill(data['inputs'], data['seed'], list(data['seed']['final_state_si']))
    repin(data)
    result = shooting.solve(data, tmp_path, factory=Toy(data), solver=one_batch, clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    plan = json.loads((tmp_path/'plan.json').read_bytes())
    qlo, qhi = lo+[-math.tau], hi+[math.tau]
    expected = make_strictly_feasible(np.asarray(x+[0.]), np.asarray(qlo), np.asarray(qhi)).tolist()
    assert plan['incoming_q_hex'] == [v.hex() for v in x+[0.]]
    assert plan['center_q_hex'] == [v.hex() for v in expected]
    expected_z = make_strictly_feasible(np.zeros(7), *[np.asarray([float.fromhex(v) for v in plan['z_bounds'][key]])
                                                     for key in ('lower_hex', 'upper_hex')]).tolist()
    assert plan['initial_z_hex'] == [v.hex() for v in expected_z]
    first = records(tmp_path, 'native-completed')[0]['payload']
    assert first['row']['parameters_hex'] == data['seed']['parameters_hex']
    startup = records(tmp_path, 'startup')[0]['payload']
    assert startup['initial_z_hex'] == plan['initial_z_hex']
    assert math.isfinite(startup['initial_delta']) and startup['initial_delta'] > 0
    # Independent pinned TRF arithmetic order: reciprocal multiplication,
    # rather than algebraically equivalent divisions that can round differently.
    matrix = records(tmp_path, 'jacobian-completed')[0]['payload']['matrix']
    first_objective = next(value['payload'] for value in records(tmp_path, 'native-completed')
                           if value['payload']['row']['role'] == 'objective')
    residual = first_objective['observation']['scaled_residual']+[0.]
    gradient = np.asarray(matrix+[[0.]*7]).T.dot(np.asarray(residual))
    raw_z = np.asarray(expected_z)
    lower, upper = [np.asarray([float.fromhex(v) for v in plan['z_bounds'][key]])
                    for key in ('lower_hex', 'upper_hex')]
    inverse = 1/np.asarray([.25, .25, .1, .25, .25, .1, .25])
    v = np.ones(7)
    v[gradient < 0] = (upper-raw_z)[gradient < 0]
    v[gradient > 0] = (raw_z-lower)[gradient > 0]
    v[gradient != 0] *= inverse[gradient != 0]
    expected_delta = float(np.linalg.norm(raw_z*inverse/np.sqrt(v))) or 1.
    assert startup['gradient_hex'] == [float(value).hex() for value in gradient]
    assert startup['initial_delta'].hex() == expected_delta.hex()


def test_actual_pinned_scipy_near_bound_known_root_is_independently_confirmed(tmp_path: Path) -> None:
    data, factory, _ = near_bound_case()
    data.update(method=old.PADDED_EXACT_EPOCH_SPAN_METHOD, numerical_policy=old.span_policy(old.PADDED_EXACT_EPOCH_SPAN_METHOD))
    data['inputs']['context']['candidate'] = {'departure_epoch_tdb_s': 2.**29, 'arrival_epoch_tdb_s': 2.**30}
    before = deepcopy(data)
    result = shooting.solve(data, tmp_path, factory=factory, clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    assert result['confirmed_closure'] and result['nominal_closure'] and result['tighter_closure']
    assert result['numerical_agreement'] and result['termination'] == 'callback-stop'
    raw = records(tmp_path, 'optimizer-return')[0]['payload']
    assert raw['optimizer']['status'] == -2 and not raw['optimizer']['success']
    assert raw['raw_z_hex'] == raw['optimizer']['x_hex']
    assert len(raw['optimizer']['fun']) == 7 and raw['optimizer']['fun'][-1].hex() == (0.).hex()
    assert len(records(tmp_path, 'native-completed')) == result['counters']['native_evaluations']
    assert sum(v['payload']['row']['role'] == 'returned-repeat' for v in records(tmp_path, 'native-completed')) == 1
    assert sum(v['payload']['row']['profile'] == 'tighter' for v in records(tmp_path, 'native-completed')) == 1
    assert data == before


def test_actual_pinned_scipy_nonroot_termination_stays_nonroot(tmp_path: Path) -> None:
    data = bundle(zero=False)
    result = shooting.solve(data, tmp_path, factory=Toy(data, slope=0.), clock=lambda: 0.)
    assert result['status'] == 'completed', result['first_error']
    assert result['counters']['solver_calls'] == 1 and not result['nominal_closure']
    assert not result['confirmed_closure'] and result['verification']['returned_tighter'] is None
    assert result['termination'] in ('stationary', 'cost-stagnation', 'step-stagnation', 'cost-step-stagnation')


@pytest.mark.parametrize('which', ['native', 'settings', 'mass', 'seed', 'repeat', 'final'])
def test_native_integrity_failures_are_preserved_without_retry(which: str, tmp_path: Path) -> None:
    data = bundle(zero=False)
    toy = Toy(data, failure=which)
    result = shooting.solve(data, tmp_path, factory=toy, solver=one_batch, clock=lambda: 0.)
    assert result['status'] == 'partial-failed' and result['first_error']
    assert records(tmp_path, 'failure') and not result['confirmed_closure']
    assert len(records(tmp_path, 'native-attempt')) == result['counters']['native_evaluations']
    assert result['counters']['solver_calls'] <= 1
    if which in ('native', 'settings', 'mass'):
        assert records(tmp_path, 'native-failed')


def test_keyboard_interrupt_preserves_failed_native_row_and_partial_jacobian(tmp_path: Path) -> None:
    data = bundle(zero=False)
    toy = Toy(data)
    def factory(inputs: Any, deadline: float) -> Any:
        evaluate, verify = toy(inputs, deadline)
        def interrupted(row: Any, end: float) -> None:
            if row['role'] == 'probe':
                row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
                raise KeyboardInterrupt('artificial interruption')
            evaluate(row, end)
        return interrupted, verify
    result = shooting.solve(data, tmp_path, factory=factory, solver=one_batch, clock=lambda: 0.)
    assert result['status'] == 'partial-failed' and result['termination'] == 'interrupted'
    assert result['first_error'] == 'KeyboardInterrupt: artificial interruption'
    failed = records(tmp_path, 'native-failed')[0]['payload']
    assert failed['row']['attempted_arcs'] == 2 and failed['row']['completed_arcs'] == 1
    assert records(tmp_path, 'jacobian-failed') and result['counters']['jacobians'] == 0


@pytest.mark.parametrize('damage', ['unreturned-alias', 'callback-alias', 'negative-zero-tail', 'old-cap'])
def test_raw_return_and_callback_identity_cannot_select_a_probe_or_q_only_alias(damage: str, tmp_path: Path) -> None:
    data = bundle(zero=False)
    def solver(fun: Any, zero: Any, **settings: Any) -> Any:
        z = point(settings, zero)
        residual = fun(z)
        matrix = settings['jac'](z)
        alias = list(z)
        alias[0] = math.nextafter(alias[0], math.inf)
        assert shooting.mapped_point([float.fromhex(v) for v in json.loads((tmp_path/'plan.json').read_bytes())['center_q_hex']],
            alias, *[[float.fromhex(v) for v in json.loads((tmp_path/'plan.json').read_bytes())['q_bounds'][key]]
                     for key in ('lower_hex', 'upper_hex')]) == shooting.mapped_point(
            [float.fromhex(v) for v in json.loads((tmp_path/'plan.json').read_bytes())['center_q_hex']], z,
            *[[float.fromhex(v) for v in json.loads((tmp_path/'plan.json').read_bytes())['q_bounds'][key]]
              for key in ('lower_hex', 'upper_hex')])
        if damage == 'callback-alias':
            settings['callback'](alias)
        fit = returned(z, residual, matrix, settings)
        if damage == 'unreturned-alias':
            fit.x = alias
        elif damage == 'negative-zero-tail':
            fit.fun[-1] = -0.
        elif damage == 'old-cap':
            fit.status, fit.success = 0, False
        return fit
    result = shooting.solve(data, tmp_path, factory=Toy(data), solver=solver, clock=lambda: 0.)
    assert result['status'] == 'partial-failed' and result['first_error']
    if damage == 'callback-alias':
        assert records(tmp_path, 'callback-request')
    else:
        assert records(tmp_path, 'optimizer-return')
    assert result['selected'] is None and not result['confirmed_closure']


def test_changed_immutable_input_refuses_before_factory(tmp_path: Path) -> None:
    data = bundle(zero=False)
    data['provenance']['locality_basis']['source_row_sha256'] = 'f'*64
    def forbidden(*args: Any) -> Any:
        raise AssertionError('factory must not run')
    result = shooting.solve(data, tmp_path, factory=forbidden, solver=one_batch)
    assert result['status'] == 'preflight-refused' and result['counters']['native_evaluations'] == 0
    assert records(tmp_path, 'failure') and result['first_error']
