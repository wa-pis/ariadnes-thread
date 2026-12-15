"""Independent ADR0396 epoch-domain/endpoint oracles; synthetic evidence only."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
import math
from typing import Any

import pytest
from space_nav import research_orbit_audit as audit
from space_nav import research_orbit_closure as producer
from test_research_native_closure import Toy
from test_research_native_closure_cli import _fill
from test_research_orbit_closure import fit
from test_research_orbit_span import bundle as span_bundle, run, near_bound_case

_METHOD = 'native-trf-lsmr-epoch-span-v1'
_FACTORS = (1/64, 1/16, 1/256, 1., 1., 1/256)
_LOWER = (-math.pi, -math.pi/2, 1e-6, -math.pi, -math.pi/2, 1e-6)
_UPPER = (math.pi, math.pi/2, 1-1e-6, math.pi, math.pi/2, 1-1e-6)


def bundle(*, zero: bool = True, departure: float = 2.**29,
           arrival: float = 2.**30) -> dict[str, Any]:
    data = span_bundle(zero=zero)
    data['method'] = _METHOD
    data['numerical_policy'] = {'schema':'ariadna-e29-epoch-span-policy-v1',
        'factors_hex':[v.hex() for v in _FACTORS], 'ftol_hex':(1e-12).hex(),
        'xtol_hex':(1e-12).hex(), 'epoch_guard_ulps_hex':(1.).hex()}
    data['inputs']['context']['candidate'] = {
        'departure_epoch_tdb_s':departure,'arrival_epoch_tdb_s':arrival}
    return data


def oracle(data: dict[str, Any]) -> tuple[list[float], list[float], list[float], list[float]]:
    """Decimal110 floor oracle, separate from the checker's Fraction arithmetic."""
    with localcontext() as context:
        context.prec = 110
        d = Decimal.from_float
        base = [abs(float.fromhex(v)) for v in data['inputs']['model']['h_hex']]
        base[1] = abs(float.fromhex(data['inputs']['model']['u16_hex']))
        h = [float(d(v)*d(f)) for v,f in zip(base,_FACTORS)]
        lo = [math.nextafter(float(d(v)+d(q)),math.inf) for v,q in zip(_LOWER,h)]
        hi = [math.nextafter(float(d(v)-d(q)),-math.inf) for v,q in zip(_UPPER,h)]
        ordinary = list(lo)
        candidates = data['inputs']['context']['candidate']
        epochs = [float(candidates[k]) for k in ('departure_epoch_tdb_s','arrival_epoch_tdb_s')]
        # For finite test epochs, upward absolute-word spacing independently
        # obtains the local ULP, including the point immediately below a power.
        ulps = [math.nextafter(abs(v),math.inf)-abs(v) for v in epochs]
        safe = d(math.nextafter(max(ulps),math.inf))
        split_low = d(float(d(lo[5])-d(h[5])))
        split_high = d(float(d(hi[5])+d(h[5])))
        a = min(split_low,Decimal(1)-split_high)
        b = min(d(lo[5]),Decimal(1)-d(hi[5]))
        maximum = d(data['inputs']['maximum_burn_s'])
        floor = max(d(lo[2]),safe/(maximum*a),safe/(maximum*b)+d(h[2]))
        lo[2] = math.nextafter(float(floor),math.inf)
        return h,lo,hi,ordinary


def check(data: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    return audit.audit(data,result,deadline_s=60.,clock=lambda:0.)


@pytest.fixture(scope='module')
def complete() -> tuple[dict[str, Any], dict[str, Any]]:
    data = bundle(zero=False)
    data['inputs']['model']['h_hex'][0] = (-1.2e-7).hex()
    result = run(data,Toy(data,nonlinear=True))
    assert result['status'] == 'completed',result['first_error']
    return data,result


def test_new_method_policy_floor_source_phase_and_recipe(complete: tuple[Any, Any]) -> None:
    data,result = complete
    original = deepcopy(data),deepcopy(result)
    h,lo,hi,ordinary = oracle(data)
    report = check(data,result)
    assert report['passed'] and report['complete'] and report['qualification_only']
    assert report['schema'] == 'ariadna-e29-span-audit-v1' and report['method'] == _METHOD
    assert not report['scientific_acceptance'] and not report['model_adopted']
    assert result['numerical_policy'] == data['numerical_policy']
    assert result['h_hex'] == [v.hex() for v in h]
    assert result['bounds'] == {'lower_hex':[v.hex() for v in lo]+[(-math.tau).hex()],
                               'upper_hex':[v.hex() for v in hi]+[math.tau.hex()]}
    assert lo[2] > ordinary[2] and lo[:2]+lo[3:] == ordinary[:2]+ordinary[3:]
    assert result['solver_settings'] == {**producer.SETTINGS,'ftol':1e-12,'xtol':1e-12}
    assert result['phase0_hex'] != data['provenance']['locality_basis']['phase_hex']
    assert (data,result) == original


@pytest.mark.parametrize('departure,arrival',[
    (2.**29,2.**30),
    (math.nextafter(2.**29,-math.inf),2.**30),
    (math.nextafter(2.**30,-math.inf),2.**30+1000.),
    (2.**29,math.nextafter(2.**30,-math.inf)),
    (-2.**30,-2.**29),
    (0.,1000.),
])
def test_decimal_floor_oracle_handles_unequal_power_boundary_and_small_epoch_spacings(
        departure: float,arrival: float) -> None:
    data = bundle(departure=departure,arrival=arrival)
    original = deepcopy(data)
    wanted_h,wanted_lo,wanted_hi,_ = oracle(data)
    _,h,lo,hi = audit._span_input(data)
    assert [v.hex() for v in h] == [v.hex() for v in wanted_h]
    assert [v.hex() for v in lo] == [v.hex() for v in wanted_lo]
    assert [v.hex() for v in hi] == [v.hex() for v in wanted_hi]
    assert data == original


def test_checker_checks_exactly64_centers_and768_fresh_signed_probes(
        monkeypatch: pytest.MonkeyPatch) -> None:
    data = bundle()
    h,lo,hi,_ = oracle(data)
    observed = []
    physical = audit.physical._physical
    def record(values: list[Decimal],inputs: dict[str, Any]) -> list[Decimal]:
        observed.append(tuple(float(v).hex() for v in values))
        return physical(values,inputs)
    monkeypatch.setattr(audit.physical,'_physical',record)
    audit._span_input(data)
    expected = []
    for corner in product(*zip(lo,hi)):
        expected.append(tuple(v.hex() for v in corner))
        for axis in range(6):
            for sign in (-1,1):
                point = list(corner)
                with localcontext() as context:
                    context.prec = 110
                    point[axis] = float(Decimal.from_float(corner[axis])+sign*Decimal.from_float(h[axis]))
                assert sign*(point[axis]-corner[axis]) > 0
                expected.append(tuple(v.hex() for v in point))
    assert len(expected) == 832 and len(observed) == 833  # Also authenticate the saved seed.
    assert observed[0] == tuple(data['seed']['parameters_hex'])
    assert Counter(observed[1:]) == Counter(expected)


def test_actual_unchanged_probe_guard_failure_refuses_whole_box(monkeypatch: pytest.MonkeyPatch) -> None:
    data = bundle()
    original = audit.physical._physical
    count = 0
    def guard(values: list[Decimal],inputs: dict[str, Any]) -> list[Decimal]:
        nonlocal count
        count += 1
        if count == 3:
            raise ValueError('manufactured unchanged physical probe guard')
        return original(values,inputs)
    monkeypatch.setattr(audit.physical,'_physical',guard)
    with pytest.raises(ValueError,match='unchanged physical probe guard'):
        audit._span_input(data)
    assert count == 3


@pytest.mark.parametrize('damage',['policy-missing','policy-extra','old-policy','guard-missing','half-ulp',
    'guard-bool','guard-noncanonical','factor','ftol','xtol','missing-candidate','missing-departure',
    'missing-arrival','departure-bool','arrival-infinite','departure-nan','reversed','equal','empty-box',
    'collapsed-probe','zero-split','source-id','source-phase','hidden-empirical-disagreement'])
def test_invalid_policy_epoch_probe_and_source_refuse(complete: tuple[Any, Any],damage: str) -> None:
    original,result = complete
    data = deepcopy(original)
    policy = data['numerical_policy']
    candidate = data['inputs']['context']['candidate']
    if damage == 'policy-missing':
        data.pop('numerical_policy')
    elif damage == 'policy-extra':
        policy['unqualified'] = True
    elif damage == 'old-policy':
        policy['schema'] = 'ariadna-e29-anisotropic-policy-v1'
    elif damage == 'guard-missing':
        policy.pop('epoch_guard_ulps_hex')
    elif damage == 'half-ulp':
        policy['epoch_guard_ulps_hex'] = (.5).hex()
    elif damage == 'guard-bool':
        policy['epoch_guard_ulps_hex'] = True
    elif damage == 'guard-noncanonical':
        policy['epoch_guard_ulps_hex'] = '0x1p+0'
    elif damage == 'factor':
        policy['factors_hex'][2] = (1/64).hex()
    elif damage in ('ftol','xtol'):
        policy[damage+'_hex'] = (1e-8).hex()
    elif damage == 'missing-candidate':
        data['inputs']['context'].pop('candidate')
    elif damage in ('missing-departure','missing-arrival'):
        candidate.pop(damage.split('-')[1]+'_epoch_tdb_s')
    elif damage == 'departure-bool':
        candidate['departure_epoch_tdb_s'] = True
    elif damage == 'arrival-infinite':
        candidate['arrival_epoch_tdb_s'] = math.inf
    elif damage == 'departure-nan':
        candidate['departure_epoch_tdb_s'] = math.nan
    elif damage == 'reversed':
        candidate['arrival_epoch_tdb_s'] = candidate['departure_epoch_tdb_s']-1000
    elif damage == 'equal':
        candidate['arrival_epoch_tdb_s'] = candidate['departure_epoch_tdb_s']
    elif damage == 'empty-box':
        candidate.update(departure_epoch_tdb_s=2.**52,arrival_epoch_tdb_s=2.**52+1000.)
    elif damage == 'collapsed-probe':
        data['inputs']['model']['h_hex'][0] = math.ulp(1.).hex()
    elif damage == 'zero-split':
        data['inputs']['model']['h_hex'][5] = (.75*256).hex()
    elif damage == 'source-id':
        data['provenance']['locality_basis']['source_row_id'] += 1
    elif damage == 'source-phase':
        data['provenance']['locality_basis']['phase_hex'] = (.8).hex()
    else:
        data['provenance']['locality_basis']['profile_agreement_passed'] = True
    with pytest.raises(ValueError):
        check(data,result)


@pytest.mark.parametrize('damage',['ordinary-floor','floor-one-up','floor-one-down','other-lower','upper',
    'policy','result-method','raw-h','effective-h','profile','probe-plan','endpoint-matrix'])
def test_valid_trace_cannot_change_exact_floor_probe_or_profile(complete: tuple[Any, Any],damage: str) -> None:
    data,original = complete
    result = deepcopy(original)
    if damage == 'ordinary-floor':
        result['bounds']['lower_hex'][2] = oracle(data)[3][2].hex()
    elif damage in ('floor-one-up','floor-one-down'):
        value = float.fromhex(result['bounds']['lower_hex'][2])
        result['bounds']['lower_hex'][2] = math.nextafter(value,math.inf if damage.endswith('up') else -math.inf).hex()
    elif damage == 'other-lower':
        result['bounds']['lower_hex'][5] = math.nextafter(float.fromhex(result['bounds']['lower_hex'][5]),math.inf).hex()
    elif damage == 'upper':
        result['bounds']['upper_hex'][2] = math.nextafter(float.fromhex(result['bounds']['upper_hex'][2]),-math.inf).hex()
    elif damage == 'policy':
        result['numerical_policy']['epoch_guard_ulps_hex'] = (2.).hex()
    elif damage == 'result-method':
        result['method'] = 'native-trf-lsmr-locality-span-v1'
    elif damage == 'raw-h':
        result['original_h_hex'][0] = result['base_h_hex'][0]
    elif damage == 'effective-h':
        result['h_hex'][2] = result['base_h_hex'][2]
    elif damage == 'profile':
        result['qualification_only'] = False
    elif damage == 'probe-plan':
        result['jacobians'][0]['probe_plan'][0]['parameters_hex'][0] = data['seed']['parameters_hex'][0]
    else:
        result['jacobians'][0]['matrix_hex'][0][0] = math.nextafter(result['jacobians'][0]['matrix'][0][0],math.inf).hex()
    with pytest.raises(ValueError):
        check(data,result)


def test_new_mode_keeps_exact_saved_endpoint_chords(complete: tuple[Any, Any]) -> None:
    data,result = complete
    batch = result['jacobians'][0]
    different = False
    for axis in range(6):
        plus,minus = [result['rows'][identifier] for identifier in batch['probe_ids'][2*axis:2*axis+2]]
        op,om = [result['observations'][identifier] for identifier in batch['probe_ids'][2*axis:2*axis+2]]
        span = Fraction(float.fromhex(plus['parameters_hex'][axis]))-Fraction(float.fromhex(minus['parameters_hex'][axis]))
        for component,scale in enumerate((1000.,1000.,1000.,.01,.01,.01)):
            expected = float((Fraction(plus['final_state_si'][component])-Fraction(minus['final_state_si'][component]))/
                             (span*Fraction(scale)))
            assert batch['matrix'][component][axis].hex() == expected.hex()
            old = float((Fraction(op['scaled_residual'][component])-Fraction(om['scaled_residual'][component]))/span)
            different |= old.hex() != expected.hex()
    assert different
    assert check(data,result)['passed']


def test_known_tighter_disagreement_is_retained_and_cannot_be_promoted() -> None:
    data = bundle()
    toy = Toy(data)
    def factory(inputs: Any,deadline: float) -> Any:
        def evaluate(row: dict[str, Any],end: float) -> None:
            toy.evaluate(row,end)
            if row['profile'] == 'tighter':
                final = list(row['final_state_si'])
                final[3] += .001
                _fill(inputs,row,final)
        return evaluate,lambda _:None
    result = run(data,factory)
    assert result['status'] == 'completed',result['first_error']
    report = check(data,result)
    assert report['passed'] and report['complete'] and not report['confirmed_closure']
    assert result['nominal_closure'] and result['tighter_closure'] and not result['numerical_agreement']
    changed = deepcopy(result)
    changed['numerical_agreement'] = True
    with pytest.raises(ValueError,match='four-boundary numerical gates'):
        check(data,changed)


@pytest.mark.parametrize('failure',['native','settings','mass','final'])
def test_new_mode_valid_partial_evidence_stays_failed(failure: str) -> None:
    data = bundle()
    result = run(data,Toy(data,failure=failure))
    checked = check(data,result)
    assert checked['passed'] and not checked['complete'] and not checked['confirmed_closure']
    assert not checked['scientific_acceptance'] and not result['closure_candidate']


def test_new_mode_full239_by717_retains_confirmation_and_genuine_return() -> None:
    data = bundle()
    def full(fun: Any,x: Any,**settings: Any) -> Any:
        for _ in range(18):
            residual = fun(x)
            settings['jac'](x)
        return fit(x,residual,nfev=18,njev=18)
    result = run(data,solver=full)
    checked = check(data,result)
    assert checked['native_evaluations'] == 239 and checked['attempted_arcs'] == 717
    assert checked['jacobian_batches'] == 18 and checked['confirmed_closure']


def test_actual_scipy_known_near_upper_root_still_audits_under_new_floor() -> None:
    data,factory,proof = near_bound_case()
    new = bundle()
    data.update(method=_METHOD,numerical_policy=new['numerical_policy'])
    data['inputs']['context']['candidate'] = new['inputs']['context']['candidate']
    result = producer.solve(data,factory=factory,deadline_s=1320.,clock=lambda:0.)
    assert result['status'] == 'completed',result['first_error']
    checked = check(data,result)
    assert checked['confirmed_closure']
    selected = result['rows'][result['selected_row_id']]
    assert float.fromhex(selected['parameters_hex'][2]) > float.fromhex(proof['old_upper_hex'])
    assert result['selected_row_id'] not in [i for batch in result['jacobians'] for i in batch['probe_ids']]


def test_old_span_policy_and64_corner_arithmetic_are_preserved(monkeypatch: pytest.MonkeyPatch) -> None:
    data = span_bundle()
    original = audit.physical._physical
    count = 0
    def record(values: list[Decimal],inputs: dict[str, Any]) -> list[Decimal]:
        nonlocal count
        count += 1
        return original(values,inputs)
    monkeypatch.setattr(audit.physical,'_physical',record)
    _,_,lo,_ = audit._span_input(data)
    assert count == 65  # Saved seed + historical64-corner policy, not832 probes.
    data['numerical_policy'] = bundle()['numerical_policy']
    with pytest.raises(ValueError,match='fixed numerical policy'):
        audit._span_input(data)
    assert lo[2] < .001
