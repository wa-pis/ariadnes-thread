"""Manufactured E26 qualification; never run retained inputs or native physics."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import math
from types import SimpleNamespace
from typing import Any

import pytest
from space_nav import research_native_closure as closure
from space_nav import research_sensitivity as sensitivity
from test_research_central_trial import bundle as trial_bundle


def bundle(*, zero: bool = False) -> dict[str, Any]:
    previous = trial_bundle(zero=zero)
    inputs = previous['inputs']
    inputs['context']['initial_state'] = {'position_m': [0.]*3, 'velocity_m_s': [0.]*3}
    seed = deepcopy(previous['response']['baseline'])
    parameters = sensitivity.decode(seed['parameters_hex'])
    command = sensitivity.controls(parameters, inputs['maximum_burn_s'])
    first = inputs['initial_mass_kg']-inputs['mass_rate_kg_s']*command[2]
    seed.update(profile='nominal', outcome='completed', control_attempts=1, attempted_arcs=3,
                completed_arcs=3, settings=deepcopy(inputs['settings']['nominal']),
                boundary_masses_kg=[inputs['initial_mass_kg'], first, first, seed['final_mass_kg']],
                boundary_states_si=[[0.]*6, [0.]*6, [0.]*6, list(seed['final_state_si'])])
    return {'schema': 'ariadna-e26-input-v1', 'inputs': inputs, 'seed': seed,
            'provenance': {'original_capsule_sha256': 'a'*64, 'seed_capsule_sha256': 'b'*64}}


class Toy:
    def __init__(self, data: dict[str, Any], *, failure: str | None = None,
                 slope: float = 100., nonlinear: bool = False) -> None:
        self.data, self.failure, self.slope, self.nonlinear = data, failure, slope, nonlinear
        self.roles: list[str] = []
        self.final_verified = False

    def __call__(self, inputs: dict[str, Any], deadline: float) -> tuple[Any, Any]:
        assert inputs is self.data['inputs']
        return self.evaluate, self.verify

    def evaluate(self, row: dict[str, Any], deadline: float) -> None:
        self.roles.append(row['role'])
        if self.failure == 'native':
            row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
            raise RuntimeError('manufactured incomplete arc')
        inputs, seed = self.data['inputs'], self.data['seed']
        x = sensitivity.decode(row['parameters_hex'])
        x0 = sensitivity.decode(seed['parameters_hex'])
        residual = [r+self.slope*(a-b)+(20*(a-b)**2 if self.nonlinear else 0.)
                    for r, a, b in zip(seed['scaled_residual'], x, x0)]
        final = [target+r*unit for target, r, unit in zip(inputs['target_state_si'], residual, sensitivity.SCALES)]
        if row['parameters_hex'] == seed['parameters_hex']:
            final = list(seed['final_state_si'])
        if self.failure == 'seed' and row['role'] == 'seed-first':
            final[0] += 1.
        residual_si = [a-b for a, b in zip(final, inputs['target_state_si'])]
        commands = sensitivity.decode(row['controls_hex'])
        initial, rate = inputs['initial_mass_kg'], inputs['mass_rate_kg_s']
        first = initial-rate*commands[2]
        last = initial-rate*(commands[2]+commands[5])
        initial_state = inputs['context']['initial_state']
        row.update(outcome='completed', actual_profile=row['profile'], reason=None,
            settings=deepcopy(inputs['settings'][row['profile']]),
            control_attempts=1, attempted_arcs=3, completed_arcs=3,
            final_state_si=final, final_mass_kg=last, residual_si=residual_si,
            scaled_residual=[v/unit for v, unit in zip(residual_si, sensitivity.SCALES)],
            boundary_states_si=[[*initial_state['position_m'], *initial_state['velocity_m_s']],
                                [0.]*6, [0.]*6, final],
            boundary_masses_kg=[initial, first, first, last])
        if self.failure == 'settings':
            row['settings'] = {'wrong': True}
        if self.failure == 'mass':
            row['boundary_masses_kg'][2] += .1
        if self.failure == 'plan':
            row['parameters_hex'][0] = (2.).hex()
        if self.failure == 'repeat' and row['role'] == 'returned-repeat':
            row['final_state_si'][0] += 100.
            row['boundary_states_si'][-1] = row['final_state_si']
            row['residual_si'][0] += 100.
            row['scaled_residual'][0] += .1

    def verify(self, deadline: float) -> None:
        if self.failure == 'final':
            raise OSError('manufactured resource change')
        self.final_verified = True


def fit(x: Any, residual: Any, *, nfev: int, njev: int, status: int = 1,
        **changes: Any) -> SimpleNamespace:
    fields = {'x': list(x), 'fun': list(residual), 'grad': [0.]*6, 'active_mask': [0]*6,
              'cost': sum(v*v for v in residual)/2, 'optimality': 0.,
              'status': status, 'success': status > 0, 'message': 'manufactured normal return',
              'nfev': nfev, 'njev': njev}
    fields.update(changes)
    return SimpleNamespace(**fields)


def one_batch(fun: Any, x: Any, **kw: Any) -> SimpleNamespace:
    residual = fun(x)
    kw['jac'](x)
    return fit(x, residual, nfev=1, njev=1, status=3)


def test_actual_scipy_relinearizes_and_confirms_manufactured_closure() -> None:
    data = bundle()
    before = deepcopy(data)
    toy = Toy(data, nonlinear=True)
    result = closure.solve(data, factory=toy, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'completed', result['first_error']
    assert len(result['jacobians']) >= 2
    assert result['solver_calls'] == 1
    assert result['selected_row_id'] is not None
    assert result['nominal_closure'] is result['tighter_closure'] is result['numerical_agreement'] is True
    assert result['closure_candidate'] is True and toy.final_verified
    assert result['optimizer']['status'] == -2
    assert result['callbacks'][-1]['stop_requested'] is True
    assert result['attempted_arcs'] == result['completed_arcs'] == 3*result['native_evaluations']
    assert result['rows'][result['verification']['center_last_id']]['role'] == 'center-last'
    assert data == before


def test_fixed_solver_arguments_exact_central_matrix_and_durable_dispatch() -> None:
    data = bundle()
    toy = Toy(data)
    snapshots: list[dict[str, Any]] = []

    def solve(fun: Any, x: Any, **kw: Any) -> SimpleNamespace:
        assert kw['method'] == 'trf' and kw['tr_solver'] == 'exact'
        assert kw['loss'] == 'linear' and kw['x_scale'] == [.25, .25, .1, .25, .25, .1]
        assert kw['ftol'] == kw['xtol'] == kw['gtol'] == 1e-8
        assert kw['max_nfev'] == 40
        residual = fun(x)
        matrix = kw['jac'](x)
        assert matrix == [[100. if i == j else 0. for j in range(6)] for i in range(6)]
        return fit(x, residual, nfev=1, njev=1)

    result = closure.solve(data, factory=toy, deadline_s=closure.time.monotonic()+30,
                           solver=solve, persist=snapshots.append)
    assert result['status'] == 'completed', result['first_error']
    assert result['nominal_closure'] is False and result['tighter_closure'] is None
    assert toy.roles == ['seed-first', 'objective']+['probe']*12+['returned-repeat', 'seed-last']
    assert any(s['rows'] and s['rows'][-1]['outcome'] == 'attempted' for s in snapshots)
    assert snapshots[-1] == result
    matrix = result['jacobians'][0]
    assert matrix['plus_offset_hex'] == [(2**-10).hex()]*6
    assert matrix['minus_offset_hex'] == [(-2**-10).hex()]*6
    assert matrix['probe_ids'] == list(range(2, 14))


def test_prediction_uses_recorded_rounded_matrix_and_matching_local_center() -> None:
    data = bundle()
    toy = Toy(data)

    def solve(fun: Any, x: Any, **kw: Any) -> SimpleNamespace:
        fun(x)
        kw['jac'](x)
        trial = [v-.001 for v in x]
        residual = fun(trial)
        return fit(trial, residual, nfev=2, njev=1)

    result = closure.solve(data, factory=toy, solver=solve, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'completed', result['first_error']
    selected = result['rows'][result['selected_row_id']]
    prediction = selected['prediction']
    assert prediction['center_id'] == 1 and prediction['jacobian_id'] == 0
    delta = [Fraction(v)-Fraction(a) for v, a in zip(selected['parameters'], result['rows'][1]['parameters'])]
    assert prediction['response_scaled'] == [float(100*v) for v in delta]
    assert result['rows'][result['verification']['center_last_id']]['parameters_hex'] == result['rows'][1]['parameters_hex']
    assert selected['prediction_reason'] is None
    assert result['rows'][1]['prediction'] is None


@pytest.mark.parametrize('failure', ['native', 'seed', 'settings', 'mass', 'plan', 'repeat', 'final'])
def test_first_failure_is_retained_and_never_uses_fallback(failure: str) -> None:
    data = bundle()
    toy = Toy(data, failure=failure)
    snapshots = []
    result = closure.solve(data, factory=toy, solver=one_batch, deadline_s=closure.time.monotonic()+30,
                           persist=snapshots.append)
    assert result['status'] == 'partial-failed' and result['first_error']
    assert result['closure_candidate'] is False
    assert snapshots[-1] == result
    if failure in ('native', 'seed', 'settings', 'mass', 'plan'):
        assert result['solver_calls'] == 0 and result['selected_row_id'] is None
        assert len(result['rows']) == 1
    if failure == 'native':
        assert result['attempted_arcs'] == 2 and result['completed_arcs'] == 1


def test_full285_rows_and_four_reserved_confirmations() -> None:
    data = bundle(zero=True)
    toy = Toy(data)

    def solve(fun: Any, x: Any, **kw: Any) -> SimpleNamespace:
        for _ in range(20):
            fun(x)
            kw['jac'](x)
            residual = fun(x)
        return fit(x, residual, nfev=40, njev=20, status=0)

    result = closure.solve(data, factory=toy, solver=solve, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'completed', result['first_error']
    assert result['native_evaluations'] == len(result['rows']) == 285
    assert result['control_attempts'] == 285 and result['attempted_arcs'] == result['completed_arcs'] == 855
    assert result['termination'] == 'solver-limit' and result['optimizer']['success'] is False
    assert result['closure_candidate'] is True
    assert len(result['jacobians']) == 20 and result['objective_requests'] == 40


@pytest.mark.parametrize('kind', ['objectives', 'batches'])
def test_work_cap_error_consumes_episode_without_selection_or_postreplays(kind: str) -> None:
    data = bundle()
    toy = Toy(data)

    def solve(fun: Any, x: Any, **kw: Any) -> None:
        if kind == 'objectives':
            for _ in range(41):
                fun(x)
        else:
            fun(x)
            for _ in range(21):
                kw['jac'](x)

    result = closure.solve(data, factory=toy, solver=solve, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'partial-failed' and result['first_error']
    assert result['optimizer'] is None and result['selected_row_id'] is None
    assert result['native_evaluations'] <= 281
    assert 'returned-repeat' not in toy.roles


@pytest.mark.parametrize('damage', ['unmatched', 'probe', 'counts', 'status', 'nonfinite'])
def test_false_solver_return_never_promotes_a_probe_or_missing_command(damage: str) -> None:
    data = bundle()
    toy = Toy(data)

    def solve(fun: Any, x: Any, **kw: Any) -> SimpleNamespace:
        residual = fun(x)
        kw['jac'](x)
        fields: dict[str, Any] = {}
        target = list(x)
        if damage == 'unmatched':
            target[0] += .01
        elif damage == 'probe':
            target[0] += 2**-10
        elif damage == 'counts':
            fields['nfev'] = 40
        elif damage == 'status':
            fields['status'], fields['success'] = 9, True
        else:
            target[0] = float('nan')
        return fit(target, residual, **{'nfev': 1, 'njev': 1, **fields})

    result = closure.solve(data, factory=toy, solver=solve, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'partial-failed' and result['optimizer'] is not None
    assert result['selected_row_id'] is None and 'returned-repeat' not in toy.roles


def test_probe_at_inset_boundary_uses_original_physical_domain() -> None:
    data = bundle()
    toy = Toy(data)

    def solve(fun: Any, x: Any, **kw: Any) -> SimpleNamespace:
        point = list(x)
        point[0] = kw['bounds'][0][0]
        residual = fun(point)
        matrix = kw['jac'](point)
        assert math.isfinite(matrix[0][0])
        return fit(point, residual, nfev=1, njev=1)

    result = closure.solve(data, factory=toy, solver=solve, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'completed', result['first_error']
    probe = result['rows'][3]
    assert probe['parameters'][0] < float.fromhex(result['bounds']['lower_hex'][0])


def test_persist_failure_stops_before_further_native_dispatch() -> None:
    data = bundle()
    toy = Toy(data)

    def persist(state: dict[str, Any]) -> None:
        if state['rows']:
            raise OSError('manufactured durable write failure')

    result = closure.solve(data, factory=toy, solver=one_batch, persist=persist,
                           deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'partial-failed' and 'durable write' in result['first_error']
    assert result['native_evaluations'] == 1 and toy.roles == []


def test_input_mutation_stops_before_solver() -> None:
    data = bundle()
    toy = Toy(data)

    def factory(inputs: Any, deadline: float) -> Any:
        inputs['provenance']['changed'] = True
        return toy(inputs, deadline)

    result = closure.solve(data, factory=factory, solver=one_batch, deadline_s=closure.time.monotonic()+30)
    assert result['first_error'] and result['solver_calls'] == 0


def test_deadline_and_backward_clock_fail_without_fabricated_completion() -> None:
    data = bundle()
    toy = Toy(data)
    result = closure.solve(data, factory=toy, solver=one_batch, deadline_s=0.)
    assert result['status'] == 'preflight-refused' and result['native_evaluations'] == 0
    values = iter([10., 9., 10.])
    result = closure.solve(data, factory=toy, solver=one_batch, deadline_s=100., clock=lambda: next(values))
    assert result['status'] == 'preflight-refused' and 'backwards' in result['first_error']


def test_failed_second_probe_is_durably_owned_by_its_partial_batch() -> None:
    data = bundle()
    toy = Toy(data)
    snapshots = []

    def evaluate(row: dict[str, Any], deadline: float) -> None:
        if row['role'] == 'probe' and row['id'] == 3:
            row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
            raise RuntimeError('manufactured second probe failure')
        toy.evaluate(row, deadline)

    result = closure.solve(data, factory=lambda inputs, deadline: (evaluate, toy.verify),
                           solver=one_batch, deadline_s=closure.time.monotonic()+30, persist=snapshots.append)
    assert result['status'] == 'partial-failed'
    assert result['jacobians'][0]['status'] == 'failed'
    assert result['jacobians'][0]['probe_ids'] == [2, 3]
    assert result['rows'][-1]['id'] == 3 and result['rows'][-1]['completed_arcs'] == 1
    assert any(s['rows'] and s['rows'][-1]['id'] == 3 and s['rows'][-1]['outcome'] == 'attempted'
               and s['jacobians'][0]['probe_ids'] == [2, 3] for s in snapshots)
    assert result['selected_row_id'] is None


def test_asymmetric_rounded_probe_offsets_use_exact_actual_denominator() -> None:
    data = bundle()
    data['inputs']['model']['h_hex'][0] = (1e-5).hex()
    toy = Toy(data, nonlinear=True)
    result = closure.solve(data, factory=toy, solver=one_batch, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'completed', result['first_error']
    batch = result['jacobians'][0]
    assert float.fromhex(batch['plus_offset_hex'][0]) != -float.fromhex(batch['minus_offset_hex'][0])
    for axis in range(6):
        plus, minus = [result['rows'][i] for i in batch['probe_ids'][2*axis:2*axis+2]]
        span = Fraction(plus['parameters'][axis])-Fraction(minus['parameters'][axis])
        expected = [float((Fraction(a)-Fraction(b))/span).hex() for a, b in zip(
            plus['scaled_residual'], minus['scaled_residual'])]
        assert [row[axis] for row in batch['matrix_hex']] == expected


def test_cancelled_large_native_responses_remain_exact_recorded_secants() -> None:
    data = bundle()
    toy = Toy(data)
    seed = sensitivity.decode(data['seed']['parameters_hex'])

    def evaluate(row: dict[str, Any], deadline: float) -> None:
        toy.evaluate(row, deadline)
        delta = [a-b for a, b in zip(row['parameters'], seed)]
        if row['parameters_hex'] != data['seed']['parameters_hex']:
            value = math.fsum([1., 1e15*delta[0], (1e15+.125)*delta[1]])
            row['final_state_si'][0] = value*1000.
            row['residual_si'][0] = row['final_state_si'][0]
            row['scaled_residual'][0] = row['residual_si'][0]/1000.
            row['boundary_states_si'][-1] = list(row['final_state_si'])

    result = closure.solve(data, factory=lambda inputs, deadline: (evaluate, toy.verify),
                           solver=one_batch, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'completed', result['first_error']
    batch = result['jacobians'][0]
    for axis in (0, 1):
        plus, minus = [result['rows'][i] for i in batch['probe_ids'][2*axis:2*axis+2]]
        expected = ((Fraction(plus['scaled_residual'][0])-Fraction(minus['scaled_residual'][0]))
                    /(Fraction(plus['parameters'][axis])-Fraction(minus['parameters'][axis])))
        assert batch['matrix_hex'][0][axis] == float(expected).hex()


def test_mutating_frozen_inputs_during_durable_write_is_detected_before_native() -> None:
    data = bundle()
    toy = Toy(data)

    def persist(state: dict[str, Any]) -> None:
        data['inputs']['provenance']['changed_by_writer'] = True

    result = closure.solve(data, factory=toy, solver=one_batch, persist=persist,
                           deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'preflight-refused' and 'durable write' in result['first_error']
    assert toy.roles == []


def test_actual_dry_mass_equality_is_not_admitted_by_ledger_tolerance() -> None:
    data = bundle()
    toy = Toy(data)

    def evaluate(row: dict[str, Any], deadline: float) -> None:
        toy.evaluate(row, deadline)
        row['boundary_masses_kg'][1] = data['inputs']['dry_mass_kg']
        row['boundary_masses_kg'][2] = data['inputs']['dry_mass_kg']

    result = closure.solve(data, factory=lambda inputs, deadline: (evaluate, toy.verify),
                           solver=one_batch, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'partial-failed' and result['solver_calls'] == 0
    assert result['first_error']


def test_unrepresentable_burn_epochs_refuse_before_factory_or_native_dispatch() -> None:
    data = bundle()
    departure = 1e30
    data['inputs']['context']['candidate'] = {
        'departure_epoch_tdb_s': departure,
        'arrival_epoch_tdb_s': math.nextafter(departure, math.inf)}
    invoked = False

    def forbidden(inputs: Any, deadline: float) -> None:
        nonlocal invoked
        invoked = True
        raise AssertionError('collapsed burn epoch reached preparation')

    result = closure.solve(data, factory=forbidden, solver=one_batch,
                           deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'preflight-refused'
    assert 'representable burn/coast epochs' in result['first_error']
    assert result['native_evaluations'] == result['solver_calls'] == 0
    assert result['rows'] == [] and invoked is False


def test_preparation_clock_includes_factory_and_stops_before_first_native() -> None:
    data = bundle()
    toy = Toy(data)
    observed = [1000.]

    def factory(inputs: Any, deadline: float) -> Any:
        assert deadline == 1120.
        observed[0] += 121.
        return toy(inputs, deadline)

    result = closure.solve(data, factory=factory, solver=one_batch, deadline_s=3000.,
                           clock=lambda: observed[0])
    assert result['status'] == 'preflight-refused' and 'deadline' in result['first_error']
    assert result['preparation_elapsed_s'] == 121.
    assert result['native_evaluations'] == result['solver_calls'] == 0
    assert result['collection_started_monotonic_s'] is None and toy.roles == []


def test_collection_clock_is_shared_across_seed_objective_and_central_probes() -> None:
    data = bundle()
    toy = Toy(data)
    observed = [1000.]
    increments = iter([400., 400., 401.])

    def evaluate(row: dict[str, Any], deadline: float) -> None:
        assert deadline == 2200.
        toy.evaluate(row, deadline)
        observed[0] += next(increments)

    result = closure.solve(data, factory=lambda inputs, deadline: (evaluate, toy.verify),
                           solver=one_batch, deadline_s=3000., clock=lambda: observed[0])
    assert result['status'] == 'partial-failed' and 'deadline' in result['first_error']
    assert result['collection_elapsed_s'] == 1201.
    assert toy.roles == ['seed-first', 'objective', 'probe']
    assert result['native_evaluations'] == 3 and result['selected_row_id'] is None
    assert result['jacobians'][0]['status'] == 'failed'
    assert result['jacobians'][0]['probe_ids'] == [2]
    assert result['final_resources_verified'] is False


class RosenbrockToy(Toy):
    """Two-variable curved valley plus four fixed, unclosed residuals."""

    def evaluate(self, row: dict[str, Any], deadline: float) -> None:
        super().evaluate(row, deadline)
        x = sensitivity.decode(row['parameters_hex'])
        scaled = [10*(x[1]-x[0]**2), 1-x[0], 3., 4., 5., 6.]
        final = [target+r*unit for target, r, unit in zip(
            self.data['inputs']['target_state_si'], scaled, sensitivity.SCALES)]
        residual = [a-b for a, b in zip(final, self.data['inputs']['target_state_si'])]
        row.update(final_state_si=final, residual_si=residual,
                   scaled_residual=[v/unit for v, unit in zip(residual, sensitivity.SCALES)])
        row['boundary_states_si'][-1] = list(final)


def continuation_case() -> tuple[dict[str, Any], RosenbrockToy]:
    """An artificial continuation that exhausts actual pinned TRF's eighteen calls."""
    data = bundle()
    data['method'] = closure.CONTINUATION_METHOD
    x = [-1.2, 1., .5, -.25, -.125, .5]
    commands = sensitivity.controls(x, data['inputs']['maximum_burn_s'])
    data['seed'].update(parameters_hex=sensitivity.words(x), controls_hex=sensitivity.words(commands))
    toy = RosenbrockToy(data)
    seed = {'profile': 'nominal', 'role': 'seed-first', 'parameters_hex': sensitivity.words(x),
            'controls_hex': sensitivity.words(commands)}
    toy.evaluate(seed, 0.)
    seed.update(id=251, role='objective')
    data['seed'] = seed
    toy.roles.clear()
    return data, toy


def test_continuation_actual_pinned_scipy_returns_at_eighteen_and_confirms_endpoint() -> None:
    data, toy = continuation_case()
    before = deepcopy(data)
    result = closure.solve(data, factory=toy, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'completed', result['first_error']
    assert result['method'] == closure.CONTINUATION_METHOD
    assert result['solver_settings'] == {**closure._SETTINGS, 'max_nfev': 18}
    assert result['objective_requests'] == result['optimizer']['nfev'] == 18
    assert result['optimizer']['status'] == 0 and result['optimizer']['success'] is False
    assert result['termination'] == 'solver-limit'
    assert 1 < len(result['jacobians']) == result['optimizer']['njev'] <= 18
    selected = result['rows'][result['selected_row_id']]
    assert selected['role'] == 'objective'
    assert selected['parameters_hex'] == result['optimizer']['x_hex']
    assert toy.roles[-3:] == ['returned-repeat', 'center-last', 'seed-last']
    assert toy.final_verified and result['final_resources_verified']
    assert result['nominal_closure'] is result['closure_candidate'] is False
    assert result['tighter_closure'] is None
    assert data == before


@pytest.mark.parametrize('method', [None, closure.METHOD, '', 'native-trf-central-continuation-v2', 18, True])
def test_only_fixed_continuation_identity_is_admitted(method: Any) -> None:
    data = bundle()
    data['method'] = method
    invoked = False

    def forbidden(inputs: Any, deadline: float) -> None:
        nonlocal invoked
        invoked = True
        raise AssertionError('unrecognized method reached preparation')

    result = closure.solve(data, factory=forbidden, solver=one_batch,
                           deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'preflight-refused' and 'fixed continuation method' in result['first_error']
    assert result['native_evaluations'] == result['solver_calls'] == 0
    assert invoked is False


def test_continuation_eighteenth_call_is_hard_cap_without_fallback() -> None:
    data = bundle()
    data['method'] = closure.CONTINUATION_METHOD
    toy = Toy(data)

    def overrun(fun: Any, x: Any, **kw: Any) -> None:
        assert kw['max_nfev'] == 18
        for _ in range(19):
            fun(x)

    result = closure.solve(data, factory=toy, solver=overrun, deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'partial-failed'
    assert 'eighteen solver residual requests' in result['first_error']
    assert result['objective_requests'] == 18
    assert result['optimizer'] is result['selected_row_id'] is None
    assert result['native_evaluations'] == 19
    assert 'returned-repeat' not in toy.roles


@pytest.mark.parametrize('failure', ['seed', 'native', 'repeat', 'final'])
def test_continuation_keeps_seed_and_no_fallback_guards(failure: str) -> None:
    data = bundle()
    data['method'] = closure.CONTINUATION_METHOD
    toy = Toy(data, failure=failure)
    result = closure.solve(data, factory=toy, solver=one_batch,
                           deadline_s=closure.time.monotonic()+30)
    assert result['status'] == 'partial-failed' and result['first_error']
    assert result['method'] == closure.CONTINUATION_METHOD
    assert result['solver_settings']['max_nfev'] == 18
    assert result['closure_candidate'] is False
    if failure in ('seed', 'native'):
        assert result['solver_calls'] == 0 and result['selected_row_id'] is None
        assert toy.roles == ['seed-first']


def manufactured_model(*, residual: list[float] | None = None,
                       matrix: list[list[float]] | None = None,
                       h: list[float] | None = None) -> dict[str, Any]:
    """Closed artificial J9 capsule operands; no retained data or evaluation."""
    data = bundle(zero=True)
    inputs = data['inputs']
    if h is not None:
        inputs['model']['h_hex'] = sensitivity.words(h)
        inputs['model']['u16_hex'] = h[1].hex()
    x0 = sensitivity.decode(data['seed']['parameters_hex'])
    steps = [abs(v) for v in sensitivity.decode(inputs['model']['h_hex'])]
    steps[1] = abs(float.fromhex(inputs['model']['u16_hex']))
    r = [.25]*6 if residual is None else residual
    j = [[float(i == k) for k in range(6)] for i in range(6)] if matrix is None else matrix

    def row(x: list[float], identity: int, role: str, *, axis: int | None = None,
            sign: str | None = None) -> dict[str, Any]:
        command = sensitivity.controls(x, inputs['maximum_burn_s'])
        d = [Fraction(v)-Fraction(base) for v, base in zip(x, x0)]
        scaled = [float(Fraction(base)+sum((Fraction(a)*b for a, b in zip(values, d)), Fraction()))
                  for base, values in zip(r, j)]
        final = [value*unit for value, unit in zip(scaled, sensitivity.SCALES)]
        first = inputs['initial_mass_kg']-inputs['mass_rate_kg_s']*command[2]
        last = inputs['initial_mass_kg']-inputs['mass_rate_kg_s']*(command[2]+command[5])
        return {'id': identity, 'index': identity, 'role': role, 'profile': 'nominal',
                'parent': 126 if role == 'probe' else None, 'axis': axis, 'sign': sign,
                'parameters': x, 'parameters_hex': sensitivity.words(x),
                'controls': command, 'controls_hex': sensitivity.words(command), 'outcome': 'completed',
                'control_attempts': 1, 'attempted_arcs': 3, 'completed_arcs': 3,
                'reason': None, 'error': None, 'settings': deepcopy(inputs['settings']['nominal']),
                'final_state_si': final, 'residual_si': final,
                'scaled_residual': [v/unit for v, unit in zip(final, sensitivity.SCALES)],
                'final_mass_kg': last, 'boundary_masses_kg': [inputs['initial_mass_kg'], first, first, last],
                'boundary_states_si': [[0.]*6, [0.]*6, [0.]*6, final]}

    center = row(x0, 126, 'objective')
    probes, plans, plus_offsets, minus_offsets = [], [], [], []
    for axis in range(6):
        for sign, direction in (('+', 1), ('-', -1)):
            x = list(x0)
            x[axis] = float(Fraction(x0[axis])+direction*Fraction(steps[axis]))
            probe = row(x, 127+len(probes), 'probe', axis=axis, sign=sign)
            probes.append(probe)
            plans.append({key: probe[key] for key in ('axis', 'sign', 'parameters_hex', 'controls_hex')})
            (plus_offsets if direction > 0 else minus_offsets).append(
                float(Fraction(x[axis])-Fraction(x0[axis])).hex())
    columns = []
    for axis in range(6):
        plus, minus = probes[2*axis:2*axis+2]
        span = Fraction(plus['parameters'][axis])-Fraction(minus['parameters'][axis])
        columns.append([float((Fraction(a)-Fraction(b))/span)
                        for a, b in zip(plus['scaled_residual'], minus['scaled_residual'])])
    recorded = [list(values) for values in zip(*columns)]
    lower = [math.nextafter(float(Fraction(lo)+Fraction(step)), math.inf)
             for lo, step in zip(sensitivity.LOWER, steps)]
    upper = [math.nextafter(float(Fraction(hi)-Fraction(step)), -math.inf)
             for hi, step in zip(sensitivity.UPPER, steps)]
    return {'schema': 'ariadna-e28-model-v1', 'inputs': inputs, 'center': center,
            'jacobian': {'id': 9, 'center_id': 126, 'status': 'completed', 'first_error': None,
                         'probe_ids': list(range(127, 139)), 'probe_plan': plans,
                         'plus_offset_hex': plus_offsets, 'minus_offset_hex': minus_offsets,
                         'matrix': recorded, 'matrix_hex': [sensitivity.words(values) for values in recorded]},
            'probes': probes, 'bounds': {'lower_hex': sensitivity.words(lower), 'upper_hex': sensitivity.words(upper)},
            'h_hex': sensitivity.words(steps), 'provenance': {'manufactured_sha256': '0'*64}, 'history': []}


def affine_fit(z: list[float] | None = None, *, status: int = 1, nit: int = 1,
               **changes: Any) -> SimpleNamespace:
    fields = {'x': [0.]*6 if z is None else z, 'fun': [0.]*6, 'cost': 0.,
              'optimality': 0., 'active_mask': [0.]*6, 'status': status,
              'success': status > 0, 'message': 'manufactured linear return', 'nit': nit,
              'unbounded_sol': ([0.]*6, [], 0, [0.]*6)}
    fields.update(changes)
    return SimpleNamespace(**fields)


def test_affine_actual_pinned_scipy_witness_and_immutable_identity() -> None:
    model = manufactured_model()
    before = deepcopy(model)
    result = closure.produce_affine(model, deadline_s=closure.time.monotonic()+30.)
    assert result['status'] == 'completed', result['first_error']
    assert result['classification'] == 'affine-witness'
    assert all(Fraction(v) <= 1 for v in result['certificate']['block_norm_squared'])
    assert result['optimizer']['nit'] <= 100 and result['optimizer']['status'] > 0
    assert 'unbounded_sol' in result['optimizer']
    assert result['model'] == before == model and result['model'] is not model
    assert result['model_sha256'] == closure.ledger._pin(model)
    assert result['result_sha256'] == closure.ledger._pin({k: v for k, v in result.items() if k != 'result_sha256'})
    assert result['solver_calls'] == 1
    assert result['native_evaluations'] == result['spice_calls'] == result['integration_calls'] == 0
    assert result['scientific_acceptance'] is result['model_adopted'] is result['physical_target_closure'] is False


def test_affine_fixed_preconditioning_and_full_return_diagnostics() -> None:
    model = manufactured_model()
    calls = []

    def solve(a: Any, b: Any, **kw: Any) -> SimpleNamespace:
        calls.append(kw)
        assert {k: v for k, v in kw.items() if k != 'bounds'} == {
            'method': 'bvls', 'lsq_solver': 'exact', 'max_iter': 100, 'tol': 1e-10, 'verbose': 0}
        steps = sensitivity.decode(model['h_hex'])
        matrix = model['jacobian']['matrix']
        assert a == [[v*h for v, h in zip(row, steps)] for row in matrix]
        assert b == [-v for v in model['center']['scaled_residual']]
        for name, actual in zip(('lower_hex', 'upper_hex'), kw['bounds']):
            assert actual == [(float.fromhex(v)-base)/h for v, base, h in zip(
                model['bounds'][name], model['center']['parameters'], steps)]
        return affine_fit(status=0, nit=100, extra={'actual': [True, 7]})

    result = closure.produce_affine(model, solver=solve, deadline_s=closure.time.monotonic()+30.)
    assert result['status'] == 'completed' and result['classification'] == 'affine-witness'
    assert result['optimizer']['status'] == 0 and result['optimizer']['nit'] == 100
    assert result['optimizer']['extra'] == {'actual': [True, 7]}
    assert len(calls) == 1


@pytest.mark.parametrize(('residual', 'expected', 'cost'), [
    ([2., 0., 0., 0., 0., 0.], 'affine-box-exclusion', Fraction(2)),
    ([1., 1., 0., 0., 0., 0.], 'inconclusive', Fraction(1)),
    ([1.25, 0., 0., 0., 0., 0.], 'inconclusive', Fraction(25, 32)),
    ([0.]*6, 'affine-witness', Fraction(0)),
])
def test_affine_analytic_rankzero_strict_and_two_block_gates(
        residual: list[float], expected: str, cost: Fraction) -> None:
    model = manufactured_model(residual=residual, matrix=[[0.]*6 for _ in range(6)])
    result = closure.produce_affine(model, solver=lambda *a, **k: affine_fit(status=-1),
                                    deadline_s=closure.time.monotonic()+30.)
    assert result['status'] == 'completed', result['first_error']
    assert result['classification'] == expected
    assert Fraction(result['certificate']['cost']) == Fraction(result['certificate']['lower_bound']) == cost
    assert result['certificate']['gradient'] == ['0']*6
    if cost and cost <= 1:
        assert Fraction(result['certificate']['block_norm_squared'][0]) > 1
    assert result['optimizer']['status'] == -1 and result['optimizer']['success'] is False


def test_affine_nonzero_gradient_supporting_bound_has_independent_linear_oracle() -> None:
    # q0=10+(x0-.125), so q0 is minimized at the original lower x bound.
    matrix = [[0.]*6 for _ in range(6)]
    matrix[0][0] = 1.
    model = manufactured_model(residual=[10., 0., 0., 0., 0., 0.], matrix=matrix)
    result = closure.produce_affine(model, solver=lambda *a, **k: affine_fit(),
                                    deadline_s=closure.time.monotonic()+30.)
    certificate = result['certificate']
    expected = Fraction(50)+10*(Fraction(float.fromhex(model['bounds']['lower_hex'][0]))-Fraction(.125))
    assert Fraction(certificate['lower_bound']) == expected > 1
    assert certificate['gradient'] == ['10', '0', '0', '0', '0', '0']
    assert result['classification'] == 'affine-box-exclusion'
    for coordinate in (-1., 0., 1.):
        value = Fraction(10)+Fraction(coordinate)-Fraction(.125)
        assert value*value/2 >= expected


def test_affine_rounded_offsets_and_delivered_boundary_words_are_used_without_clip() -> None:
    model = manufactured_model(h=[1e-5]*6)
    assert model['jacobian']['plus_offset_hex'][0] != (-float.fromhex(
        model['jacobian']['minus_offset_hex'][0])).hex()
    x0 = model['center']['parameters']
    steps = sensitivity.decode(model['h_hex'])
    z = [0.]*6
    upper = float.fromhex(model['bounds']['upper_hex'][0])
    z[0] = (upper-x0[0])/steps[0]
    result = closure.produce_affine(model, solver=lambda *a, **k: affine_fit(z),
                                    deadline_s=closure.time.monotonic()+30.)
    delivered = x0[0]+steps[0]*z[0]
    assert result['delivered_x_hex'][0] == delivered.hex()
    assert result['status'] == ('completed' if delivered <= upper else 'partial-failed')
    z[0] = math.nextafter(z[0], math.inf)
    result = closure.produce_affine(model, solver=lambda *a, **k: affine_fit(z),
                                    deadline_s=closure.time.monotonic()+30.)
    assert float.fromhex(result['delivered_x_hex'][0]) > upper
    assert result['classification'] == 'refusal' and result['certificate'] is None
    assert result['optimizer']['x_hex'] == sensitivity.words(z)


@pytest.mark.parametrize('damage', ['center', 'batch', 'probe', 'matrix', 'bounds', 'span', 'bool', 'hex'])
def test_affine_invalid_operand_join_refuses_before_solver(damage: str) -> None:
    model = manufactured_model()
    if damage == 'center':
        model['center']['id'] = 125
    elif damage == 'batch':
        model['jacobian']['id'] = 8
    elif damage == 'probe':
        model['probes'][4]['parent'] = 125
    elif damage == 'matrix':
        model['jacobian']['matrix'][0][0] = 2.
        model['jacobian']['matrix_hex'][0][0] = (2.).hex()
    elif damage == 'bounds':
        model['bounds']['upper_hex'][0] = (1.).hex()
    elif damage == 'span':
        model['h_hex'][0] = (.1).hex()
    elif damage == 'bool':
        model['center']['scaled_residual'][0] = True
    else:
        model['probes'][0]['parameters_hex'][0] = '0x1.000P+0'
    calls = []
    result = closure.produce_affine(model, solver=lambda *a, **k: calls.append(1),
                                    deadline_s=closure.time.monotonic()+30.)
    assert result['status'] == 'preflight-refused' and result['classification'] == 'refusal'
    assert result['first_error'] and result['solver_calls'] == 0 and calls == []


@pytest.mark.parametrize('failure', ['raise', 'iterations', 'nan', 'status', 'mutation', 'mass', 'coast'])
def test_affine_first_solver_failure_preserves_actual_return_and_never_retries(failure: str) -> None:
    model = manufactured_model()
    calls = []

    def solve(*args: Any, **kwargs: Any) -> SimpleNamespace:
        calls.append(1)
        if failure == 'raise':
            raise RuntimeError('manufactured solver failure')
        if failure == 'iterations':
            return affine_fit(nit=101)
        if failure == 'nan':
            return affine_fit([float('nan')]*6)
        if failure == 'status':
            return affine_fit(status=9)
        if failure == 'mutation':
            model['provenance']['changed'] = True
        if failure == 'mass':
            model['inputs']['dry_mass_kg'] = 999.
        if failure == 'coast':
            model['inputs']['flight_time_s'] = 1.
        return affine_fit()

    result = closure.produce_affine(model, solver=solve, deadline_s=closure.time.monotonic()+30.)
    assert result['status'] == 'partial-failed' and result['classification'] == 'refusal'
    assert result['first_error'] and result['solver_calls'] == len(calls) == 1
    assert (result['optimizer'] is None) == (failure == 'raise')
    assert result['certificate'] is None
    if failure == 'nan':
        assert result['optimizer']['x'][0] == {'nonfinite': 'nan'}


def test_affine_deadlines_and_backward_clock_keep_return_without_retry() -> None:
    model = manufactured_model()
    result = closure.produce_affine(model, clock=lambda: 10., deadline_s=10.)
    assert result['status'] == 'preflight-refused' and result['solver_calls'] == 0
    observed = [10.]

    def solve(*args: Any, **kwargs: Any) -> SimpleNamespace:
        observed[0] = 131.
        return affine_fit(status=0, nit=100)

    result = closure.produce_affine(model, solver=solve, clock=lambda: observed[0], deadline_s=1000.)
    assert result['status'] == 'partial-failed' and 'deadline' in result['first_error']
    assert result['optimizer']['status'] == 0 and result['optimizer']['nit'] == 100
    assert result['elapsed_s'] == 121. and result['certificate'] is None
    times = iter([10., 9., 10.])
    result = closure.produce_affine(model, clock=lambda: next(times), deadline_s=100.)
    assert result['status'] == 'preflight-refused' and 'backwards' in result['first_error']


def test_affine_certificate_uses_rounded_matrix_and_actual_delivered_x_chart() -> None:
    model = manufactured_model(h=[1e-5]*6)
    z = [12345.6789, 0., 0., 0., 0., 0.]
    result = closure.produce_affine(model, solver=lambda *a, **k: affine_fit(z),
                                    deadline_s=closure.time.monotonic()+30.)
    assert result['status'] == 'completed', result['first_error']
    plus, minus = model['probes'][:2]
    unrounded = ((Fraction(plus['scaled_residual'][0])-Fraction(minus['scaled_residual'][0]))
                 /(Fraction(plus['parameters'][0])-Fraction(minus['parameters'][0])))
    recorded = Fraction(float.fromhex(model['jacobian']['matrix_hex'][0][0]))
    assert recorded != unrounded
    delivered = float.fromhex(result['delivered_x_hex'][0])
    delta = Fraction(delivered)-Fraction(model['center']['parameters'][0])
    baseline = Fraction(model['center']['scaled_residual'][0])
    assert Fraction(result['certificate']['q'][0]) == baseline+recorded*delta
    assert Fraction(result['certificate']['q'][0]) != baseline+unrounded*delta
    assert delta != Fraction(float.fromhex(model['h_hex'][0]))*Fraction(z[0])


def test_affine_negative_gradient_supports_upper_original_box_face() -> None:
    matrix = [[0.]*6 for _ in range(6)]
    matrix[0][0] = 1.
    model = manufactured_model(residual=[-10., 0., 0., 0., 0., 0.], matrix=matrix)
    result = closure.produce_affine(model, solver=lambda *a, **k: affine_fit(),
                                    deadline_s=closure.time.monotonic()+30.)
    expected = Fraction(50)-10*(Fraction(float.fromhex(model['bounds']['upper_hex'][0]))-Fraction(.125))
    assert Fraction(result['certificate']['lower_bound']) == expected > 1
    assert result['certificate']['gradient'] == ['-10', '0', '0', '0', '0', '0']
    assert result['classification'] == 'affine-box-exclusion'


def test_affine_final_budget_readback_cannot_leave_decisive_certificate() -> None:
    times = iter([10.]*6+[131.])
    result = closure.produce_affine(manufactured_model(), solver=lambda *a, **k: affine_fit(),
                                    clock=lambda: next(times), deadline_s=1000.)
    assert result['status'] == 'partial-failed' and result['classification'] == 'refusal'
    assert result['certificate'] is None and result['mapping_valid'] is True
    assert result['optimizer']['status'] == 1 and result['solver_calls'] == 1
    assert result['elapsed_s'] == 121.



def test_affine_rounded_clock_cap_stays_within_exact120_second_budget() -> None:
    from space_nav.research_native_closure_audit import audit_affine
    model = manufactured_model()
    started = math.nextafter(128., -math.inf)
    assert Fraction(started+120.)-Fraction(started) > 120
    result = closure.produce_affine(model, solver=lambda *a, **k: affine_fit(),
                                    clock=lambda: started, deadline_s=1000.)
    assert result['status'] == 'completed', result['first_error']
    assert result['deadline_s'] == math.nextafter(started+120., -math.inf)
    assert 0 < Fraction(result['deadline_s'])-Fraction(started) <= 120
    assert audit_affine(model, result)['classification'] == 'affine-witness'



@pytest.mark.parametrize('partial', [False, True])
def test_native_rounded_clock_caps_preserve_exact_limits_and_legacy_audit(partial: bool) -> None:
    from space_nav.research_native_closure_audit import audit
    from test_research_native_closure_audit import bundle as audited_bundle
    data = audited_bundle()
    started = math.nextafter(128., -math.inf)
    for duration in (120., 1200., 1320.):
        assert Fraction(started+duration)-Fraction(started) > Fraction(duration)
    result = closure.solve(data, factory=Toy(data, failure='seed' if partial else None),
                           solver=one_batch, clock=lambda: started, deadline_s=10000.)
    assert result['status'] == ('partial-failed' if partial else 'completed'), result['first_error']
    for key, base, duration in (('deadline_s', 'started_monotonic_s', 1320),
                                ('preparation_deadline_s', 'preparation_started_monotonic_s', 120),
                                ('collection_deadline_s', 'collection_started_monotonic_s', 1200)):
        assert 0 < Fraction(result[key])-Fraction(result[base]) <= duration
        assert result[key] == math.nextafter(started+duration, -math.inf)
    checked = audit(data, result)
    assert checked['status'] == ('passed-partial-evidence-only' if partial else 'passed-complete-evidence-only')
    assert checked['timing_passed'] is True
