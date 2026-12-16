"""Independent scalar and manufactured endpoint checks for ADR0396; no SPICE."""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
import math
from pathlib import Path
from typing import Any

import pytest
from space_nav import research_central_trial as physical
from space_nav import research_central_trial_native as ledger
from space_nav import research_orbit_closure as producer
from space_nav import research_sensitivity as sensitivity
from test_research_native_closure import Toy
from test_research_orbit_closure import bundle as legacy_bundle, fit
from test_research_orbit_locality_audit import bundle as locality_bundle
from test_research_orbit_span import bundle as span_bundle, near_bound_case


FACTORS = (Fraction(1,64),Fraction(1,16),Fraction(1,256),Fraction(1),Fraction(1),Fraction(1,256))


def bundle(*, zero: bool = True, departure: float = 2.**29, arrival: float = 2.**30) -> dict[str,Any]:
    data = span_bundle(zero=zero)
    data.update(method='native-trf-lsmr-epoch-span-v1',numerical_policy={
        'schema':'ariadna-e29-epoch-span-policy-v1','factors_hex':[float(v).hex() for v in FACTORS],
        'ftol_hex':(1e-12).hex(),'xtol_hex':(1e-12).hex(),'epoch_guard_ulps_hex':(1.).hex()})
    data['inputs']['context']['candidate'] = {
        'departure_epoch_tdb_s':departure,'arrival_epoch_tdb_s':arrival}
    return data


def bounds_oracle(data: dict[str,Any]) -> tuple[list[float],list[float],list[float]]:
    """Independent Decimal200 rounded arithmetic, with explicit physical constants."""
    with localcontext() as context:
        context.prec = 200
        d = Decimal.from_float
        base = [abs(float.fromhex(word)) for word in data['inputs']['model']['h_hex']]
        base[1] = abs(float.fromhex(data['inputs']['model']['u16_hex']))
        spans = [float(d(v)*(Decimal(f.numerator)/Decimal(f.denominator))) for v,f in zip(base,FACTORS)]
        physical_lo = (-math.pi,-math.pi/2,1e-6,-math.pi,-math.pi/2,1e-6)
        physical_hi = (math.pi,math.pi/2,1-1e-6,math.pi,math.pi/2,1-1e-6)
        lo = [math.nextafter(float(d(a)+d(h)),math.inf) for a,h in zip(physical_lo,spans)]
        hi = [math.nextafter(float(d(a)-d(h)),-math.inf) for a,h in zip(physical_hi,spans)]
        candidate = data['inputs']['context']['candidate']
        spacing = max(math.ulp(candidate['departure_epoch_tdb_s']),math.ulp(candidate['arrival_epoch_tdb_s']))
        seconds = d(math.nextafter(spacing,math.inf))
        lower_probe = d(float(d(lo[5])-d(spans[5])))
        upper_probe = d(float(d(hi[5])+d(spans[5])))
        a = min(lower_probe,Decimal(1)-upper_probe)
        b = min(d(lo[5]),Decimal(1)-d(hi[5]))
        maximum = d(data['inputs']['maximum_burn_s'])
        floor = max(d(lo[2]),seconds/(maximum*a),seconds/(maximum*b)+d(spans[2]))
        lo[2] = math.nextafter(float(floor),math.inf)
    return spans,lo,hi


def scalar_guard(values: list[float],data: dict[str,Any]) -> None:
    """Reconstruct rounded commands then exact fuel/mass and ordered epoch tests."""
    inputs = data['inputs']
    total = values[2]*inputs['maximum_burn_s']
    departure_burn = values[5]*total
    arrival_burn = (1-values[5])*total
    duration = Fraction(departure_burn)+Fraction(arrival_burn)
    assert departure_burn > 0 and arrival_burn > 0
    assert duration < Fraction(inputs['flight_time_s'])
    assert Fraction(inputs['initial_mass_kg'])-Fraction(inputs['mass_rate_kg_s'])*duration > Fraction(inputs['dry_mass_kg'])
    epochs = inputs['context']['candidate']
    start,end = epochs['departure_epoch_tdb_s'],epochs['arrival_epoch_tdb_s']
    assert start < start+departure_burn < end-arrival_burn < end


@pytest.mark.parametrize('departure,arrival',[
    (2.**29,2.**30),
    (math.nextafter(2.**29,-math.inf),math.nextafter(2.**30,-math.inf)),
    (math.nextafter(2.**29,math.inf),math.nextafter(2.**30,math.inf)),
    (-2.**30,-2.**29),
    (0.,10000.),
    (2.**40,2.**40+10000.),
])
def test_exact_decimal_floor_all832_actual_commands_and_unequal_epoch_spacing(
        departure: float,arrival: float,monkeypatch: pytest.MonkeyPatch) -> None:
    data = bundle(departure=departure,arrival=arrival)
    original = deepcopy(data)
    spans,lo,hi = bounds_oracle(data)
    called = []
    actual = physical._physical
    def record(values: list[float],inputs: dict[str,Any]) -> list[float]:
        called.append(list(values))
        return actual(values,inputs)
    monkeypatch.setattr(physical,'_physical',record)
    _,seed,got_spans,got_lo,got_hi = producer._validate(data)
    assert (got_spans,got_lo,got_hi) == (spans,lo,hi)
    expected = [seed]
    for corner in product(*zip(lo,hi)):
        expected.append(list(corner))
        for axis in range(6):
            for sign in (1,-1):
                point = list(corner)
                point[axis] = float(Fraction(point[axis])+sign*Fraction(spans[axis]))
                assert sign*(Fraction(point[axis])-Fraction(corner[axis])) > 0
                expected.append(point)
    assert len(called) == 833 and called == expected
    for point in called:
        scalar_guard(point,data)
    assert data == original


def test_epoch_variant_leaves_old_policy_and_all_other_bounds_unchanged() -> None:
    data = bundle()
    spans,lo,hi = bounds_oracle(data)
    assert producer.SPAN_METHODS == (producer.SPAN_METHOD, *producer.EPOCH_SPAN_METHODS)
    assert producer.span_policy() == span_bundle()['numerical_policy']
    assert producer.span_policy(producer.EPOCH_SPAN_METHOD) == data['numerical_policy']
    old_lo = [math.nextafter(float(Fraction(a)+Fraction(b)),math.inf) for a,b in zip(sensitivity.LOWER,spans)]
    assert lo[2] > old_lo[2]
    assert all(lo[i] == old_lo[i] for i in (0,1,3,4,5))
    assert hi == [math.nextafter(float(Fraction(a)-Fraction(b)),-math.inf) for a,b in zip(sensitivity.UPPER,spans)]
    with pytest.raises(ValueError,match='known measured-span method'):
        producer.span_policy('unidentified')


def test_old_measured_domain_refuses_realistic_epoch_collapse_but_new_floor_repairs_it() -> None:
    data = bundle()
    old = deepcopy(data)
    old.update(method=producer.SPAN_METHOD,numerical_policy=producer.span_policy())
    with pytest.raises(ValueError,match='representable burn/coast epochs'):
        producer._validate(old)
    producer._validate(data)


def test_binary64_half_ulp_tie_is_not_accepted_as_distinct_epoch() -> None:
    start = 2.**30
    assert start+math.ulp(start)/2 == start
    assert start+math.nextafter(math.ulp(start),math.inf) > start
    data = bundle(departure=start,arrival=start+10000.)
    spans,lo,hi = bounds_oracle(data)
    with localcontext() as context:
        context.prec = 200
        a = min(Fraction(float(Fraction(lo[5])-Fraction(spans[5]))),
                1-Fraction(float(Fraction(hi[5])+Fraction(spans[5]))))
        required = Fraction(math.nextafter(math.ulp(start),math.inf))/(Fraction(500.)*a)
    assert Fraction(lo[2]) > required


def test_floor_uses_the_actually_rounded_split_probe_not_an_exact_unexecuted_point() -> None:
    data = bundle()
    data['inputs']['model']['h_hex'][5] = (1.2e-7).hex()
    spans,lo,hi = bounds_oracle(data)
    exact_probe = Fraction(hi[5])+Fraction(spans[5])
    assert Fraction(float(exact_probe)) != exact_probe
    _,_,got_spans,got_lo,got_hi = producer._validate(data)
    assert (got_spans,got_lo,got_hi) == (spans,lo,hi)


@pytest.mark.parametrize('damage',['missing-candidate','missing-departure','missing-arrival','boolean',
    'nan','infinity','equal','reversed','empty','collapsed-probe','policy','margin','mass'])
def test_invalid_epoch_domain_refuses_before_initializer_factory_or_solver(damage: str,monkeypatch: pytest.MonkeyPatch) -> None:
    data = bundle()
    candidate = data['inputs']['context']['candidate']
    if damage == 'missing-candidate':
        del data['inputs']['context']['candidate']
    elif damage == 'missing-departure':
        del candidate['departure_epoch_tdb_s']
    elif damage == 'missing-arrival':
        del candidate['arrival_epoch_tdb_s']
    elif damage == 'boolean':
        candidate['departure_epoch_tdb_s'] = True
    elif damage == 'nan':
        candidate['departure_epoch_tdb_s'] = math.nan
    elif damage == 'infinity':
        candidate['arrival_epoch_tdb_s'] = math.inf
    elif damage == 'equal':
        candidate['arrival_epoch_tdb_s'] = candidate['departure_epoch_tdb_s']
    elif damage == 'reversed':
        candidate['arrival_epoch_tdb_s'] = 1.
    elif damage == 'empty':
        candidate.update(departure_epoch_tdb_s=2.**52,arrival_epoch_tdb_s=2.**52+10000.)
    elif damage == 'collapsed-probe':
        data['inputs']['model']['h_hex'][0] = (2.**-1000).hex()
    elif damage == 'policy':
        data['numerical_policy']['schema'] = 'ariadna-e29-anisotropic-policy-v1'
    elif damage == 'margin':
        data['numerical_policy']['epoch_guard_ulps_hex'] = (.5).hex()
    elif damage == 'mass':
        data['seed']['boundary_masses_kg'][2] = data['inputs']['dry_mass_kg']
        data['provenance']['restart_seed_row_sha256'] = ledger._pin(data['seed'])
        data['provenance']['locality_basis']['source_row_sha256'] = ledger._pin(data['seed'])
    called = []
    def forbidden(*args: Any,**kwargs: Any) -> Any:
        called.append(True)
        raise AssertionError('scientific boundary forbidden')
    monkeypatch.setattr(producer.orbit,'initialize',forbidden)
    result = producer.solve(data,factory=forbidden,solver=forbidden,deadline_s=1320.,clock=lambda:0.)
    assert result['status'] == 'preflight-refused' and result['first_error']
    assert result['native_evaluations'] == result['attempted_arcs'] == result['solver_calls'] == 0
    assert result['rows'] == result['observations'] == [] and result['initializer'] == {}
    assert not called and result['closure_candidate'] is False


def test_last_corner_probe_keeps_its_physical_mass_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    data = bundle()
    actual = physical._physical
    calls = []
    def refuse_last(values: list[float],inputs: dict[str,Any]) -> list[float]:
        calls.append(list(values))
        if len(calls) == 833:
            raise ValueError('manufactured per-command mass refusal')
        return actual(values,inputs)
    monkeypatch.setattr(physical,'_physical',refuse_last)
    with pytest.raises(ValueError,match='per-command mass refusal'):
        producer._validate(data)
    assert len(calls) == 833


@pytest.mark.parametrize('mode',['legacy','span','epoch','locality'])
@pytest.mark.parametrize('profile',['retained','synthetic-qualification'])
def test_truthful_declared_profile_and_identity_survive_early_refusal(
        mode: str,profile: str,monkeypatch: pytest.MonkeyPatch) -> None:
    data = {'legacy':legacy_bundle,'span':span_bundle,'epoch':bundle,'locality':locality_bundle}[mode]()
    data['provenance']['data_profile'] = profile
    data['goal']['schema'] = 'unrecognized-goal'
    expected = ledger._pin(data)
    calls = []
    def forbidden(*args: Any,**kwargs: Any) -> Any:
        calls.append(True)
        raise AssertionError('initializer/factory/solver forbidden')
    monkeypatch.setattr(producer.orbit,'initialize',forbidden)
    saved = []
    if mode == 'locality':
        result = producer.collect_locality(data,factory=forbidden,deadline_s=7200.,clock=lambda:0.,persist=saved.append)
    else:
        result = producer.solve(data,factory=forbidden,solver=forbidden,deadline_s=1320.,clock=lambda:0.,persist=saved.append)
    assert result['first_error'] == 'ValueError: E29 orbit goal schema/coordinate labels'
    assert result['status'] == 'preflight-refused' and result['bundle_sha256'] == expected
    assert result['qualification_only'] is (profile == 'synthetic-qualification')
    assert result['rows'] == [] and result['native_evaluations'] == result['solver_calls'] == 0
    assert result.get('initializer',{}) == {} and not calls
    assert saved[-1]['first_error'] == result['first_error'] and saved[-1]['bundle_sha256'] == expected


def test_epoch_full239_by717_keeps_original_words_and_endpoint_secants() -> None:
    data = bundle()
    original = deepcopy(data)
    def full(fun: Any,x: Any,**settings: Any) -> Any:
        for _ in range(18):
            residual = fun(x)
            settings['jac'](x)
        return fit(x,residual,nfev=18,njev=18)
    result = producer.solve(data,factory=Toy(data),solver=full,deadline_s=1320.,clock=lambda:0.)
    assert result['status'] == 'completed',result['first_error']
    assert result['native_evaluations'] == 239 and result['attempted_arcs'] == result['completed_arcs'] == 717
    assert result['numerical_policy'] == data['numerical_policy']
    assert result['original_h_hex'] == data['inputs']['model']['h_hex']
    assert result['solver_settings'] == {**producer.SETTINGS,'ftol':1e-12,'xtol':1e-12}
    _,lo,hi = bounds_oracle(data)
    assert result['bounds'] == {'lower_hex':sensitivity.words(lo)+[(-math.tau).hex()],
                                'upper_hex':sensitivity.words(hi)+[math.tau.hex()]}
    for batch in result['jacobians']:
        for axis in range(6):
            p,m = [result['rows'][identifier] for identifier in batch['probe_ids'][2*axis:2*axis+2]]
            span = Fraction(float.fromhex(p['parameters_hex'][axis]))-Fraction(float.fromhex(m['parameters_hex'][axis]))
            expected = [float((Fraction(a)-Fraction(b))/(span*Fraction(unit))) for a,b,unit in
                        zip(p['final_state_si'],m['final_state_si'],sensitivity.SCALES)]
            assert [row[axis] for row in batch['matrix']] == expected
    assert data == original


def test_actual_pinned_scipy_preserves_near_upper_root_excluded_by_old_inset() -> None:
    data,factory,proof = near_bound_case()
    data.update(method=producer.EPOCH_SPAN_METHOD,numerical_policy=producer.span_policy(producer.EPOCH_SPAN_METHOD))
    data['inputs']['context']['candidate'] = {'departure_epoch_tdb_s':2.**29,'arrival_epoch_tdb_s':2.**30}
    result = producer.solve(data,factory=factory,deadline_s=1320.,clock=lambda:0.)
    destination = Path('/private/tmp/ariadna-e29-epoch-span-near-bound-qualification')
    destination.mkdir(exist_ok=True)
    for name,value in [('bundle.json',data),('result.json',result),('old-inset-proof.json',proof)]:
        (destination/name).write_text(ledger._json(value)+'\n')
    assert result['status'] == 'completed',result['first_error']
    assert proof['old_inset_position_lower_bound_m'] > 1000
    assert result['nominal_closure'] and result['tighter_closure'] and result['numerical_agreement']
    assert result['closure_candidate'] and result['optimizer']['status'] == -2
    returned = result['rows'][result['selected_row_id']]
    assert float.fromhex(returned['parameters_hex'][2]) > float.fromhex(proof['old_upper_hex'])
