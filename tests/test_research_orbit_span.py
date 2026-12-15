"""Manufactured ADR0394 endpoint qualification; no retained mission/SPICE work."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from itertools import product
import math
from pathlib import Path
from typing import Any

import pytest
from space_nav import research_central_trial as physical
from space_nav import research_central_trial_native as ledger
from space_nav import research_orbit_closure as producer
from space_nav import research_orbit_goal as orbit
from space_nav import research_sensitivity as sensitivity
from test_research_native_closure import Toy
from test_research_native_closure_cli import _fill
from test_research_orbit_closure import bundle as orbit_bundle, fit, one_batch


def repin(data: dict[str, Any]) -> None:
    data['provenance']['restart_seed_row_sha256'] = ledger._pin(data['seed'])
    data['provenance']['locality_basis']['source_row_sha256'] = ledger._pin(data['seed'])


def bundle(*, zero: bool = True) -> dict[str, Any]:
    data = orbit_bundle(zero=zero)
    data['seed']['id'] = 0
    data.update(schema='ariadna-e29-span-input-v1', method=producer.SPAN_METHOD,
                numerical_policy=producer.span_policy())
    data['provenance'].update(restart_capsule_sha256='1'*64, restart_result_sha256='2'*64,
        restart_audit_sha256='3'*64, restart_seed_row_sha256=ledger._pin(data['seed']),
        restart_seed_row_id=0, restart_process_passed=True, restart_phase_hex=(.7).hex(),
        locality_basis={'capsule_sha256':'4'*64,'result_sha256':'5'*64,'bundle_sha256':'6'*64,
            'source_capsule_sha256':'1'*64,'source_row_id':0,
            'source_row_sha256':ledger._pin(data['seed']),'phase_hex':(.7).hex(),
            'complete':True,'profile_agreement_passed':False})
    return data


def run(data: dict[str, Any], factory: Any = None, solver: Any = one_batch, **kwargs: Any) -> dict[str, Any]:
    return producer.solve(data,factory=factory or Toy(data),solver=solver,
                          deadline_s=1320.,clock=lambda:0.,**kwargs)


def test_original_base_effective_words_and_direct_physical_inset_remain_distinct() -> None:
    data = bundle()
    data['inputs']['model']['h_hex'][0] = (-.0009765625).hex()
    data['inputs']['model']['h_hex'][1] = (.00390625).hex()
    data['inputs']['model']['u16_hex'] = (-.0009765625).hex()
    original = deepcopy(data)
    result = run(data)
    assert result['status'] == 'completed', result['first_error']
    assert result['schema'] == 'ariadna-e29-span-result-v1'
    assert result['method'] == producer.SPAN_METHOD
    assert result['original_h_hex'] == data['inputs']['model']['h_hex']
    assert result['base_h_hex'] == [(.0009765625).hex()]*6
    base = sensitivity.decode(result['base_h_hex'])
    effective = [float(Fraction(a)*Fraction(b)) for a,b in zip(base,producer.SPAN_FACTORS)]
    assert result['h_hex'] == [value.hex() for value in effective]
    for key,limits,direction in [('lower_hex',sensitivity.LOWER,math.inf),('upper_hex',sensitivity.UPPER,-math.inf)]:
        sign = 1 if direction == math.inf else -1
        expected = [math.nextafter(float(Fraction(a)+sign*Fraction(h)),direction).hex() for a,h in zip(limits,effective)]
        assert result['bounds'][key][:6] == expected
    assert result['numerical_policy'] == producer.span_policy()
    assert result['solver_settings'] == {**producer.SETTINGS,'ftol':1e-12,'xtol':1e-12}
    assert result['coordinate_units'] == ['rad','rad','dimensionless','rad','rad','dimensionless']
    assert data == original


def test_all64_new_inset_corners_are_physically_validated_before_initializer(monkeypatch: pytest.MonkeyPatch) -> None:
    data = bundle()
    points = []
    original = physical._physical
    def record(values: list[float], inputs: dict[str,Any]) -> list[float]:
        points.append(tuple(values))
        return original(values,inputs)
    monkeypatch.setattr(physical,'_physical',record)
    _,_,_,lo,hi = producer._validate(data)
    corners = set(product(*zip(lo,hi)))
    assert len(corners) == 64 and corners <= set(points)


@pytest.mark.parametrize('nonlinear',[False,True])
def test_fresh_matrices_use_final_state_operands_and_actual_scaled_chord_once(nonlinear: bool) -> None:
    data = bundle(zero=False)
    # Deliberately unequal actual offsets after binary64 point rounding.
    data['inputs']['model']['h_hex'][0] = (1.2e-7).hex()
    data['inputs']['model']['h_hex'][5] = (1.4e-7).hex()
    result = run(data,Toy(data,nonlinear=nonlinear))
    assert result['status'] == 'completed',result['first_error']
    batch = result['jacobians'][0]
    for axis in range(6):
        p,m = [result['rows'][identifier] for identifier in batch['probe_ids'][2*axis:2*axis+2]]
        center = result['rows'][batch['center_id']]
        xp,xm,x0 = [Fraction(float.fromhex(row['parameters_hex'][axis])) for row in (p,m,center)]
        assert batch['plus_offset_hex'][axis] == float(xp-x0).hex()
        assert batch['minus_offset_hex'][axis] == float(xm-x0).hex()
        oracle = [float((Fraction(a)-Fraction(b))/((xp-xm)*Fraction(scale))) for a,b,scale in
                  zip(p['final_state_si'],m['final_state_si'],sensitivity.SCALES)]
        assert [row[axis] for row in batch['matrix']] == oracle
    goal = orbit.from_record(data['goal'])
    center = result['observations'][batch['center_id']]
    _,derivative = orbit.target(goal,center['phase_rad'])
    assert [row[-1] for row in batch['matrix']] == [-a/b for a,b in zip(derivative,sensitivity.SCALES)]
    assert batch['probe_plan'][0]['parameters_hex'] != data['seed']['parameters_hex']


def near_bound_case() -> tuple[dict[str,Any],Any,dict[str,Any]]:
    data = bundle()
    base_h = sensitivity.decode(data['inputs']['model']['h_hex'])
    effective = float(Fraction(base_h[2])*Fraction(1,256))
    old_upper = math.nextafter(float(Fraction(sensitivity.UPPER[2])-Fraction(base_h[2])),-math.inf)
    new_upper = math.nextafter(float(Fraction(sensitivity.UPPER[2])-Fraction(effective)),-math.inf)
    xstar = sensitivity.decode(data['seed']['parameters_hex'])
    xstar[2] = new_upper-2*effective
    xseed = list(xstar)
    xseed[2] = old_upper-base_h[2]/4
    gain = [1e6,1e6,1e8,100.,100.,100.]
    def endpoint(point: list[float]) -> list[float]:
        return [float(Fraction(a-b)*Fraction(scale)) for a,b,scale in zip(point,xstar,gain)]
    data['seed'].update(parameters=xseed,parameters_hex=sensitivity.words(xseed),
        controls_hex=sensitivity.words(sensitivity.controls(xseed,data['inputs']['maximum_burn_s'])))
    _fill(data['inputs'],data['seed'],endpoint(xseed))
    repin(data)
    class Affine:
        def __call__(self,inputs: Any,deadline: float) -> Any:
            def evaluate(row: dict[str,Any],end: float) -> None:
                _fill(inputs,row,endpoint(sensitivity.decode(row['parameters_hex'])))
            return evaluate,lambda _:None
    goal = orbit.from_record(data['goal'])
    assert goal.inclination_rad == 0 and goal.body_state_si[2] == 0
    # For every phase, this equatorial orbit has target z=0. On the entire
    # old inset x2<=old_upper, |z|>=gain2*(xstar2-old_upper)>1000m.
    lower_bound = Fraction(gain[2])*(Fraction(xstar[2])-Fraction(old_upper))
    assert lower_bound > 1000
    proof = {'old_upper_hex':old_upper.hex(),'new_upper_hex':new_upper.hex(),
        'known_solution_hex':sensitivity.words(xstar),'z_gain_m_per_fraction':gain[2],
        'old_inset_position_lower_bound_m':float(lower_bound),
        'phase_invariant_component':'z','goal_inclination_rad':0.,'goal_body_z_m':0.}
    return data,Affine(),proof


def test_actual_pinned_scipy_closes_at_point_excluded_by_old_numerical_inset() -> None:
    data,factory,proof = near_bound_case()
    original = deepcopy(data)
    # This executes real pinned SciPy; no fabricated result or callback wrapper.
    result = producer.solve(data,factory=factory,deadline_s=1320.,clock=lambda:0.)
    destination = Path('/private/tmp/ariadna-e29-span-near-bound-qualification')
    destination.mkdir(exist_ok=True)
    for name,value in [('bundle.json',data),('result.json',result),('old-inset-proof.json',proof)]:
        (destination/name).write_text(ledger._json(value)+'\n')
    assert result['status'] == 'completed',result['first_error']
    assert result['nominal_closure'] and result['tighter_closure'] and result['numerical_agreement']
    assert result['closure_candidate'] is True and result['scientific_acceptance'] is False
    assert result['optimizer']['status'] == -2 and result['termination'] == 'callback-stop'
    assert result['optimizer']['nfev'] <= 18
    selected = result['rows'][result['selected_row_id']]
    repeated = result['rows'][result['verification']['returned_repeat_id']]
    tighter = result['rows'][result['verification']['returned_tighter_id']]
    assert selected['parameters_hex'] == repeated['parameters_hex'] == tighter['parameters_hex']
    assert selected['final_state_si'] == repeated['final_state_si'] == tighter['final_state_si']
    assert float.fromhex(selected['parameters_hex'][2]) > float.fromhex(proof['old_upper_hex'])
    assert data == original


@pytest.mark.parametrize('damage',['policy','factor','stop','basis-extra','incomplete','agreement-hidden',
    'basis-hash','source-capsule','source-id','source-row','phase','process','retained-pin',
    'zero-span','collapsed-span','seed-outside','seed-mass'])
def test_invalid_policy_evidence_domain_or_mass_refuses_before_factory(damage: str) -> None:
    data = bundle()
    basis = data['provenance']['locality_basis']
    if damage == 'policy':
        data['numerical_policy']['schema'] += '-changed'
    elif damage == 'factor':
        data['numerical_policy']['factors_hex'][0] = (1.).hex()
    elif damage == 'stop':
        data['numerical_policy']['xtol_hex'] = (1e-8).hex()
    elif damage == 'basis-extra':
        basis['hidden'] = 1
    elif damage == 'incomplete':
        basis['complete'] = False
    elif damage == 'agreement-hidden':
        basis['profile_agreement_passed'] = True
    elif damage == 'basis-hash':
        basis['capsule_sha256'] = 'invalid'
    elif damage == 'source-capsule':
        basis['source_capsule_sha256'] = 'f'*64
    elif damage == 'source-id':
        basis['source_row_id'] += 1
    elif damage == 'source-row':
        basis['source_row_sha256'] = 'f'*64
    elif damage == 'phase':
        basis['phase_hex'] = (.8).hex()
    elif damage == 'process':
        data['provenance']['restart_process_passed'] = False
    elif damage == 'retained-pin':
        data['provenance']['data_profile'] = 'retained'
    elif damage == 'zero-span':
        data['inputs']['model']['h_hex'][0] = 0.0.hex()
    elif damage == 'collapsed-span':
        data['inputs']['model']['h_hex'][0] = math.ulp(0.).hex()
    elif damage == 'seed-outside':
        data['seed']['parameters_hex'][0] = (10.).hex()
        repin(data)
    elif damage == 'seed-mass':
        data['seed']['final_mass_kg'] = data['inputs']['dry_mass_kg']
        repin(data)
    def forbidden(*args: Any,**kw: Any) -> Any:
        raise AssertionError('factory forbidden')
    result = run(data,forbidden)
    assert result['status'] == 'preflight-refused' and result['first_error']
    assert result['rows'] == []


def test_full239_by717_and_all_confirmation_reserves_preserve_source_and_seed() -> None:
    data = bundle()
    def full(fun: Any,x: Any,**kw: Any) -> Any:
        for _ in range(18):
            residual = fun(x)
            kw['jac'](x)
        return fit(x,residual,nfev=18,njev=18)
    result = run(data,solver=full)
    assert result['status'] == 'completed',result['first_error']
    assert result['native_evaluations'] == 239
    assert result['attempted_arcs'] == result['completed_arcs'] == 717
    assert len(result['jacobians']) == 18
    assert result['verification']['returned_tighter_id'] is not None
    assert result['baseline_comparisons']['returned_vs_selected']['position_m'] == 0


def test_nominal_root_with_profile_disagreement_never_claims_verified_closure() -> None:
    data = bundle()
    toy = Toy(data)
    original = toy.evaluate
    def evaluate(row: dict[str,Any],deadline: float) -> None:
        original(row,deadline)
        if row['profile'] == 'tighter':
            final = list(row['final_state_si'])
            final[3] += .001
            _fill(data['inputs'],row,final)
    def factory(inputs: Any,deadline: float) -> Any:
        return evaluate,lambda _:None
    result = run(data,factory)
    assert result['status'] == 'completed',result['first_error']
    assert result['nominal_closure'] and result['tighter_closure']
    assert result['numerical_agreement'] is False and result['closure_candidate'] is False


@pytest.mark.parametrize('failure',['native','settings','mass','plan','repeat','final'])
def test_partial_native_or_resource_failure_is_retained_without_retry(failure: str) -> None:
    data = bundle()
    result = run(data,Toy(data,failure=failure))
    assert result['status'] == 'partial-failed' and result['first_error']
    assert result['closure_candidate'] is False and result['final_resources_verified'] is False
    assert result['rows']
    assert result['method'] == producer.SPAN_METHOD
