"""Saved-only independent ADR0402 evidence, including uncapped artificial work."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import shutil
from typing import Any

import pytest
from space_nav import research_continuous_audit as checker
from space_nav import research_continuous_shooting as producer
from space_nav import research_orbit_closure as old
from test_research_continuous_shooting import one_batch, point, returned, records
from test_research_native_closure import Toy
from test_research_orbit_padded_exact import bundle
from test_research_orbit_span import near_bound_case


def encoded(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def replace(value: Any, refs: dict[str, dict[str, str]]) -> Any:
    if type(value) is dict:
        if set(value) == {'path', 'sha256'} and value['path'] in refs:
            return refs[value['path']]
        return {key: replace(item, refs) for key, item in value.items()}
    if type(value) is list:
        return [replace(item, refs) for item in value]
    return value


def rewrite(directory: Path, mutate: Any) -> None:
    """Rechain a semantic forgery so rejection cannot rely on stale hashes."""
    prior = None
    refs: dict[str, dict[str, str]] = {}
    for path in sorted((directory/'records').glob('*.json')):
        value = json.loads(path.read_bytes())
        mutate(value)
        value = replace(value, refs)
        value['previous_sha256'] = prior
        raw = encoded(value)
        path.write_bytes(raw)
        prior = sha256(raw).hexdigest()
        relative = 'records/'+path.name
        refs[relative] = {'path': relative, 'sha256': prior}
    result = replace(json.loads((directory/'result.json').read_bytes()), refs)
    result['last_record_sha256'] = prior
    for name in ('result.json', 'checkpoint.json'):
        (directory/name).write_bytes(encoded(result))


@pytest.fixture(scope='module')
def saved(tmp_path_factory: Any) -> dict[str, Path]:
    root = tmp_path_factory.mktemp('continuous-independent-evidence')
    result: dict[str, Path] = {}
    data = bundle(zero=False)
    directory = root/'nonroot'
    raw = producer.solve(data, directory, factory=Toy(data), solver=one_batch, clock=lambda: 0.)
    assert raw['status'] == 'completed', raw['first_error']
    result['nonroot'] = directory

    data, factory, _ = near_bound_case()
    data.update(method=old.PADDED_EXACT_EPOCH_SPAN_METHOD,
                numerical_policy=old.span_policy(old.PADDED_EXACT_EPOCH_SPAN_METHOD))
    data['inputs']['context']['candidate'] = {'departure_epoch_tdb_s': 2.**29, 'arrival_epoch_tdb_s': 2.**30}
    directory = root/'root'
    raw = producer.solve(data, directory, factory=factory, clock=lambda: 0.)
    assert raw['status'] == 'completed' and raw['confirmed_closure'], raw['first_error']
    result['root'] = directory
    return result


def copy_saved(saved: dict[str, Path], tmp_path: Path, kind: str = 'nonroot') -> Path:
    return Path(shutil.copytree(saved[kind], tmp_path/'science'))


def test_saved_nonroot_and_actual_pinned_scipy_root_separate_closure_from_acceptance(saved: dict[str, Path]) -> None:
    for name, closed in (('nonroot', False), ('root', True)):
        result = checker.audit(saved[name])
        assert result['passed'] and result['complete']
        assert result['confirmed_closure'] is closed
        assert all(result[field] is False for field in ('scientific_acceptance', 'model_adopted', 'continuous_safety_verified'))
        raw = json.loads((saved[name]/'result.json').read_bytes())
        assert result['native_evaluations'] == raw['counters']['native_evaluations']
        assert result['input_sha256'] == sha256((saved[name]/'input.json').read_bytes()).hexdigest()
        selected = next(v for v in records(saved[name], 'native-completed') if v['payload']['row']['id'] ==
                        json.loads((saved[name]/raw['selected']['path']).read_bytes())['payload']['row']['id'])
        exact = sum((Fraction(v)**2 for v in selected['payload']['observation']['scaled_residual']), Fraction())/2
        assert result['returned_exact_cost_fraction'] == str(exact)


def test_saved_checker_does_not_call_producer_or_optimizer(saved: dict[str, Path], monkeypatch: Any) -> None:
    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError('independent audit cannot call producer')
    monkeypatch.setattr(producer, 'mapped_point', forbidden)
    monkeypatch.setattr(producer, 'centered_bounds', forbidden)
    monkeypatch.setattr(producer, 'solve', forbidden)
    import scipy.optimize
    monkeypatch.setattr(scipy.optimize, 'least_squares', forbidden)
    assert checker.audit(saved['nonroot'])['passed']


def test_more_than_239_native_rows_and_717_arcs_are_accepted_without_restart(tmp_path: Path) -> None:
    data = bundle(zero=False)
    def solver(fun: Any, zero: Any, **settings: Any) -> Any:
        z = point(settings, zero)
        for _ in range(21):
            residual = fun(z)
            matrix = settings['jac'](z)
        return returned(z, residual, matrix, settings, nfev=21, njev=21)
    raw = producer.solve(data, tmp_path, factory=Toy(data), solver=solver, clock=lambda: 0.)
    assert raw['counters']['native_evaluations'] == 275
    assert raw['counters']['attempted_arcs'] == 825
    checked = checker.audit(tmp_path)
    assert checked['complete'] and checked['objective_requests'] == checked['jacobians'] == 21


@pytest.mark.parametrize('which', ['native', 'settings', 'mass', 'plan', 'seed', 'repeat', 'final'])
def test_genuine_partial_failures_remain_unadopted(which: str, tmp_path: Path) -> None:
    data = bundle(zero=False)
    raw = producer.solve(data, tmp_path, factory=Toy(data, failure=which), solver=one_batch, clock=lambda: 0.)
    assert raw['status'] == 'partial-failed' and raw['first_error']
    result = checker.audit(tmp_path)
    assert result['passed'] and not result['complete'] and not result['confirmed_closure']
    assert result['first_error'] == raw['first_error']


def test_interrupted_native_probe_preserves_failed_prefix_and_counts(tmp_path: Path) -> None:
    data = bundle(zero=False)
    toy = Toy(data)
    def factory(inputs: Any, deadline: float) -> Any:
        evaluate, verify = toy(inputs, deadline)
        def interrupted(row: Any, adapter: float) -> None:
            if row['role'] == 'probe':
                row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
                raise KeyboardInterrupt('manufactured interruption')
            evaluate(row, adapter)
        return interrupted, verify
    raw = producer.solve(data, tmp_path, factory=factory, solver=one_batch, clock=lambda: 0.)
    assert raw['termination'] == 'interrupted' and raw['counters']['jacobians'] == 0
    checked = checker.audit(tmp_path)
    assert checked['passed'] and not checked['complete'] and checked['native_evaluations'] == 3


def test_bad_admitted_geometry_refuses_before_factory_and_is_valid_failed_evidence(tmp_path: Path) -> None:
    data = bundle(zero=False)
    data['provenance']['locality_basis']['source_row_sha256'] = 'f'*64
    def forbidden(*args: Any) -> Any:
        raise AssertionError('factory cannot run')
    raw = producer.solve(data, tmp_path, factory=forbidden, solver=one_batch, clock=lambda: 0.)
    assert raw['status'] == 'preflight-refused' and not (tmp_path/'plan.json').exists()
    checked = checker.audit(tmp_path)
    assert checked['passed'] and not checked['complete'] and checked['native_evaluations'] == 0


@pytest.mark.parametrize('damage', ['missing', 'negative-zero', 'integer-zero', 'boolean-zero', 'nonzero',
                                  'gradient', 'cost', 'optimality', 'active-mask', 'nfev', 'njev', 'old-cap', 'raw-alias'])
def test_rechained_raw_solver_forgery_is_rejected(damage: str, saved: dict[str, Path], tmp_path: Path) -> None:
    directory = copy_saved(saved, tmp_path)
    def mutate(record: dict[str, Any]) -> None:
        if record['kind'] != 'optimizer-return':
            return
        payload = record['payload']
        raw = payload['optimizer']
        if damage == 'missing':
            raw['fun'].pop()
        elif damage == 'negative-zero':
            raw['fun'][-1] = -0.
        elif damage == 'integer-zero':
            raw['fun'][-1] = 0
        elif damage == 'boolean-zero':
            raw['fun'][-1] = False
        elif damage == 'nonzero':
            raw['fun'][-1] = math.ulp(0.)
        elif damage == 'gradient':
            raw['grad'][0] += 1.
        elif damage == 'cost':
            raw['cost'] = math.nextafter(raw['cost'], math.inf)
        elif damage == 'optimality':
            raw['optimality'] += 1.
        elif damage == 'active-mask':
            raw['active_mask'][0] = 1
        elif damage in ('nfev', 'njev'):
            raw[damage] += 1
        elif damage == 'old-cap':
            raw.update(status=0, success=False)
        else:
            raw['x'][0] = math.nextafter(raw['x'][0], math.inf)
            raw['x_hex'][0] = raw['x'][0].hex()
            payload['raw_z_hex'] = list(raw['x_hex'])
    rewrite(directory, mutate)
    with pytest.raises(ValueError):
        checker.audit(directory)


@pytest.mark.parametrize('damage', ['jacobian', 'probe-span', 'phase', 'observation', 'forward-ref', 'parent'])
def test_rechained_physical_and_derivative_forgery_is_rejected(damage: str, saved: dict[str, Path], tmp_path: Path) -> None:
    directory = copy_saved(saved, tmp_path)
    def mutate(record: dict[str, Any]) -> None:
        payload = record['payload']
        if damage == 'jacobian' and record['kind'] == 'jacobian-completed':
            payload['matrix'][0][0] += 1.
            payload['matrix_hex'][0][0] = payload['matrix'][0][0].hex()
        elif damage == 'probe-span' and record['kind'] == 'jacobian-plan':
            payload['probe_plan'][0]['offset_hex'] = (1.).hex()
        elif damage == 'phase' and record['kind'] == 'native-attempt':
            payload['phase_hex'] = (0.).hex()
        elif damage == 'observation' and record['kind'] == 'native-completed':
            payload['observation']['scaled_residual'][0] += 1.
        elif damage == 'forward-ref' and record['kind'] == 'jacobian-completed':
            payload['center'] = {'path': 'records/999999999999.json', 'sha256': '0'*64}
        elif damage == 'parent' and record['kind'] == 'native-attempt' and payload['point']['role'] == 'probe':
            payload['point']['parent'] = 999
    rewrite(directory, mutate)
    with pytest.raises(ValueError):
        checker.audit(directory)


@pytest.mark.parametrize('damage', ['center', 'bounds', 'span', 'recipe', 'source', 'deadline'])
def test_immutable_plan_geometry_recipe_and_source_forgery_is_rejected(damage: str, saved: dict[str, Path], tmp_path: Path) -> None:
    directory = copy_saved(saved, tmp_path)
    plan = json.loads((directory/'plan.json').read_bytes())
    if damage == 'center':
        plan['center_q_hex'][0] = math.nextafter(float.fromhex(plan['center_q_hex'][0]), math.inf).hex()
    elif damage == 'bounds':
        plan['z_bounds']['lower_hex'][0] = (-100.).hex()
    elif damage == 'span':
        plan['h_hex'][0] = (1.).hex()
    elif damage == 'recipe':
        plan['solver_settings']['max_nfev'] = 18
    elif damage == 'source':
        plan['source_sha256'].pop(next(iter(plan['source_sha256'])))
    else:
        plan['deadline_adapter']['value'] = 120.
    raw = encoded(plan)
    (directory/'plan.json').write_bytes(raw)
    for name in ('result.json', 'checkpoint.json'):
        summary = json.loads((directory/name).read_bytes())
        summary['plan_sha256'] = sha256(raw).hexdigest()
        (directory/name).write_bytes(encoded(summary))
    with pytest.raises(ValueError):
        checker.audit(directory)


def test_truncated_hash_chain_and_global_acceptance_forgery_are_rejected(saved: dict[str, Path], tmp_path: Path) -> None:
    directory = copy_saved(saved, tmp_path)
    raw = json.loads((directory/'result.json').read_bytes())
    raw['scientific_acceptance'] = True
    (directory/'result.json').write_bytes(encoded(raw))
    (directory/'checkpoint.json').write_bytes(encoded(raw))
    with pytest.raises(ValueError, match='global acceptance'):
        checker.audit(directory)
    last = sorted((directory/'records').glob('*.json'))[-1]
    last.unlink()
    with pytest.raises(ValueError):
        checker.audit(directory)


def test_append_only_attempt_without_final_result_is_truthful_incomplete_evidence(saved: dict[str, Path], tmp_path: Path) -> None:
    directory = copy_saved(saved, tmp_path)
    values = records(directory)
    stop = next(value['sequence'] for value in values if value['kind'] == 'native-attempt' and value['payload']['point']['role'] == 'probe')
    for path in sorted((directory/'records').glob('*.json'))[stop+1:]:
        path.unlink()
    (directory/'result.json').unlink()
    (directory/'checkpoint.json').unlink()
    checked = checker.audit(directory)
    assert checked['passed'] and not checked['complete'] and not checked['result_present']


def test_distinct_actual_raw_coordinates_with_same_physical_q_keep_own_return_identity(tmp_path: Path) -> None:
    data = bundle(zero=False)
    def solver(fun: Any, zero: Any, **settings: Any) -> Any:
        z = point(settings, zero)
        fun(z)
        settings['jac'](z)
        alias = list(z)
        alias[0] = math.nextafter(alias[0], math.inf)
        residual = fun(alias)
        matrix = settings['jac'](alias)
        return returned(alias, residual, matrix, settings, nfev=2, njev=2)
    raw = producer.solve(data, tmp_path, factory=Toy(data), solver=solver, clock=lambda: 0.)
    objectives = [item['payload'] for item in records(tmp_path, 'native-completed') if item['payload']['row']['role'] == 'objective']
    assert objectives[0]['observation']['q_hex'] == objectives[1]['observation']['q_hex']
    assert objectives[0]['observation']['raw_z_hex'] != objectives[1]['observation']['raw_z_hex']
    selected = json.loads((tmp_path/raw['selected']['path']).read_bytes())['payload']
    assert selected['row']['id'] == objectives[1]['row']['id']
    assert checker.audit(tmp_path)['complete']


@pytest.mark.parametrize('which', ['unreturned-alias', 'callback-alias', 'negative-zero-tail', 'old-cap', 'nonfinite-request'])
def test_actual_refused_solver_coordinates_and_returns_stay_partial(which: str, tmp_path: Path) -> None:
    data = bundle(zero=False)
    def solver(fun: Any, zero: Any, **settings: Any) -> Any:
        z = point(settings, zero)
        if which == 'nonfinite-request':
            fun([math.inf]+z[1:])
        residual = fun(z)
        matrix = settings['jac'](z)
        alias = list(z)
        alias[0] = math.nextafter(alias[0], math.inf)
        if which == 'callback-alias':
            settings['callback'](alias)
        fit = returned(z, residual, matrix, settings)
        if which == 'unreturned-alias':
            fit.x = alias
        elif which == 'negative-zero-tail':
            fit.fun[-1] = -0.
        elif which == 'old-cap':
            fit.status, fit.success = 0, False
        return fit
    raw = producer.solve(data, tmp_path, factory=Toy(data), solver=solver, clock=lambda: 0.)
    assert raw['status'] == 'partial-failed' and raw['first_error']
    checked = checker.audit(tmp_path)
    assert checked['passed'] and not checked['complete'] and not checked['confirmed_closure']


def test_rechained_callback_cannot_reference_an_earlier_same_z_objective(tmp_path: Path) -> None:
    data = bundle(zero=False)
    def solver(fun: Any, zero: Any, **settings: Any) -> Any:
        z = point(settings, zero)
        for _ in range(2):
            residual = fun(z)
            matrix = settings['jac'](z)
        settings['callback'](z)
        return returned(z, residual, matrix, settings, nfev=2, njev=2)
    raw = producer.solve(data, tmp_path, factory=Toy(data), solver=solver, clock=lambda: 0.)
    assert raw['status'] == 'completed' and checker.audit(tmp_path)['complete']
    earlier = next({'path': f"records/{record['sequence']:012d}.json",
                    'sha256': sha256((tmp_path/f"records/{record['sequence']:012d}.json").read_bytes()).hexdigest()}
                   for record in records(tmp_path, 'native-completed') if record['payload']['row']['role'] == 'objective')
    def mutate(record: dict[str, Any]) -> None:
        if record['kind'] == 'callback':
            record['payload']['objective'] = earlier
    rewrite(tmp_path, mutate)
    with pytest.raises(ValueError, match='latest genuine exact-z objective'):
        checker.audit(tmp_path)


@pytest.mark.parametrize('role', ['returned-repeat', 'returned-tighter'])
def test_failed_confirmation_plan_cannot_change_returned_parent(role: str, tmp_path: Path) -> None:
    if role == 'returned-repeat':
        data = bundle(zero=False)
        base_factory = Toy(data)
        solver = one_batch
    else:
        data, base_factory, _ = near_bound_case()
        data.update(method=old.PADDED_EXACT_EPOCH_SPAN_METHOD,
                    numerical_policy=old.span_policy(old.PADDED_EXACT_EPOCH_SPAN_METHOD))
        data['inputs']['context']['candidate'] = {'departure_epoch_tdb_s': 2.**29, 'arrival_epoch_tdb_s': 2.**30}
        solver = None
    def factory(inputs: Any, deadline: float) -> Any:
        evaluate, verify = base_factory(inputs, deadline)
        def interrupted(row: Any, adapter: float) -> None:
            if row['role'] == role:
                row.update(control_attempts=1, attempted_arcs=2, completed_arcs=1)
                raise KeyboardInterrupt('manufactured confirmation interruption')
            evaluate(row, adapter)
        return interrupted, verify
    raw = producer.solve(data, tmp_path, factory=factory, solver=solver, clock=lambda: 0.)
    assert raw['status'] == 'partial-failed' and not checker.audit(tmp_path)['complete']
    def mutate(record: dict[str, Any]) -> None:
        if record['kind'] == 'native-attempt' and record['payload']['point']['role'] == role:
            record['payload']['point']['parent'] = 999
    rewrite(tmp_path, mutate)
    with pytest.raises(ValueError, match='predispatch .* returned parent'):
        checker.audit(tmp_path)


def test_rechained_genuine_q_alias_return_cannot_replace_stopping_callback_raw_z(tmp_path: Path) -> None:
    import numpy as np
    from scipy.optimize import least_squares
    data, factory, _ = near_bound_case()
    data.update(method=old.PADDED_EXACT_EPOCH_SPAN_METHOD,
                numerical_policy=old.span_policy(old.PADDED_EXACT_EPOCH_SPAN_METHOD))
    data['inputs']['context']['candidate'] = {'departure_epoch_tdb_s': 2.**29, 'arrival_epoch_tdb_s': 2.**30}
    alias_words: list[str] = []
    def solver(fun: Any, zero: Any, **settings: Any) -> Any:
        fit = least_squares(fun, zero, **settings)
        assert fit.status == -2
        original = fit.x.tolist()
        plan = json.loads((tmp_path/'plan.json').read_bytes())
        center = [float.fromhex(value) for value in plan['center_q_hex']]
        q = checker._map(center, original)
        for axis in range(6):
            alias = list(original)
            alias[axis] = math.nextafter(alias[axis], math.inf)
            if checker._map(center, alias) == q:
                break
        else:
            raise AssertionError('manufactured root requires a genuine distinct raw-z alias')
        alias_words.extend(value.hex() for value in alias)
        residual = fun(alias)
        matrix = settings['jac'](alias)
        assert np.array_equal(residual, fit.fun)
        assert np.array_equal(np.asarray(matrix).T.dot(residual), fit.grad)
        fit.nfev += 1
        fit.njev += 1
        return fit
    raw = producer.solve(data, tmp_path, factory=factory, solver=solver, clock=lambda: 0.)
    assert raw['status'] == 'completed' and checker.audit(tmp_path)['confirmed_closure'], raw['first_error']
    alias_record = [record for record in records(tmp_path, 'native-completed') if
                    record['payload']['row']['role'] == 'objective'][-1]
    alias_path = f"records/{alias_record['sequence']:012d}.json"
    alias_ref = {'path': alias_path, 'sha256': sha256((tmp_path/alias_path).read_bytes()).hexdigest()}
    alias_id = alias_record['payload']['row']['id']
    def mutate(record: dict[str, Any]) -> None:
        payload = record['payload']
        if record['kind'] == 'optimizer-return':
            payload['optimizer']['x'] = [float.fromhex(value) for value in alias_words]
            payload['optimizer']['x_hex'] = list(alias_words)
            payload['raw_z_hex'] = list(alias_words)
            payload['selected'] = alias_ref
        elif record['kind'] == 'native-attempt' and payload['point']['role'].startswith('returned-'):
            payload['raw_z_hex'] = list(alias_words)
            if payload['point']['role'] == 'returned-repeat':
                payload['point']['parent'] = alias_id
        elif record['kind'] == 'native-completed' and payload['row']['role'].startswith('returned-'):
            payload['observation']['raw_z_hex'] = list(alias_words)
            if payload['row']['role'] == 'returned-repeat':
                payload['row']['parent'] = alias_id
    rewrite(tmp_path, mutate)
    # The result selection is a separate summary pointer to the same actual row.
    current_alias = {'path': alias_path, 'sha256': sha256((tmp_path/alias_path).read_bytes()).hexdigest()}
    for name in ('result.json', 'checkpoint.json'):
        summary = json.loads((tmp_path/name).read_bytes())
        summary['selected'] = current_alias
        (tmp_path/name).write_bytes(encoded(summary))
    with pytest.raises(ValueError, match='returned actual stopping callback z'):
        checker.audit(tmp_path)
