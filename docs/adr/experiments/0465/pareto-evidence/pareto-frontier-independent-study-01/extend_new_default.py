"""Independent saved-only comparison of the landed five-stage selector.

No production imports: mathematical checks use the authenticated source operands
and the separately generated cold proposal. The production proposal's exact conic
proofs are audited by audit_new_conic.py, not by this discovery extension.
"""
from __future__ import annotations

from fractions import Fraction as F
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import resource
import time

OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('independent_frontier_study',OUT/'study.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
h=s.h


def main():
    wall,cpu=time.monotonic(),time.process_time()
    saved=json.loads((OUT/'report.json').read_text())
    packet=json.loads((OUT/'new-default-scoped-proposal-03.json').read_text())
    proposal=packet['proposal'];assert proposal['admitted']
    model,data,event,initial,reconstruction=s.load();problem=s.Problem(model,data)
    problem.anchor=saved['frontier']['speed_ideal_witness_z']
    z=[float.fromhex(proposal['offset_hex'][j]) for j in h.AXES]
    exact=problem.exact(z)
    gains={k:[float(sum(v)/2) for v in rows] for k,rows in exact.items()}
    p=min(rows[0][0] for rows in exact.values());v=min(rows[1][0] for rows in exact.values())
    feasible,_=problem.exact_feasible(z,problem.vfloor)
    cap=problem.source_caps_pass(z);assert feasible and cap
    base=h.read(s.REPO/s.REL/'run/base.json',True)
    center=h.decode(initial['center_hex']);epochs=h.decode(event['proposal']['domain_margins']['epochs_tdb_s_hex'])
    domain=h.evaluate_point('new-five-stage-selector',z,model,data,center,epochs,
        float.fromhex(base['seed']['initial_mass_kg_hex']),float.fromhex(base['seed']['dry_mass_kg_hex']),
        float.fromhex(base['mass_rate']))
    assert domain['all_domain_and_gate_checks_passed']
    sc=saved['selection_comparison']['attainable_scales']
    up=(float(p)-sc['position_nadir_m'])/sc['position_range_m']
    uv=(float(v)-sc['speed_nadir_m_s'])/sc['speed_range_m_s']
    metrics={'position_utility':up,'speed_utility':uv,'minmax_regret':max(1-up,1-uv),
        'ideal_distance':math.hypot(1-up,1-uv),'knee_chord_distance':(up+uv-1)/math.sqrt(2)}
    record={'z':z,'z_hex':[x.hex() for x in z],'fine_coarse_gains_SI':gains,
        'worst_position_gain_m':float(p),'worst_speed_gain_m_s':float(v),
        'original_gate_caps_pass':cap,'attainable_range_metrics':metrics,
        'uncertainty':h.uncertainty(model,z),'diagonal_even_proxy':h.even_proxy(model,z)}
    # Quantify epsilon efficiency against the original finite-model frontier,
    # without identifying the stricter empirical-box policy with that frontier.
    beta=math.nextafter(float(v),-math.inf)
    frontier_point=s.solve_point(problem,beta,starts=[z,problem.anchor])
    nominal_efficiency={
        'beta_m_s':beta,'certified_frontier_point':frontier_point,
        'frontier_position_minus_selector_m':frontier_point['worst_position_gain_m']-float(p),
        'dominance_improvement_upper_m':float(s.unpack_fraction(frontier_point['certificate']['upper_bound_fraction'])-p),
        'interpretation':'Independent nominal epsilon-frontier at selector worst speed. A positive gap can reflect the stricter empirical-box policy and finite certificate/tie tolerances; it is not a physical defect.'}
    # These are absolute percentages of certified attainable speed gain, rather
    # than percentages of the interval between the two progress endpoints.
    diagnostics={}
    vmax=F(saved['frontier']['speed_ideal_lower_m_s'])
    for fraction in (F(99,100),F(98,100),F(95,100),F(90,100)):
        beta=float(fraction*vmax)
        near=min(saved['frontier']['points'],key=lambda x:abs(x['beta_m_s']-beta))
        diagnostics[str(float(fraction))]=s.solve_point(problem,beta,starts=[near['z'],problem.anchor])
    # Reconstruct the NEW constant envelope exactly from original column words.
    envelope=[sum((F(.125)*F(model['reference']['column_uncertainty']['right'][j][b])
        for j in h.AXES),F()) for b in range(2)]
    selection=proposal['selection']
    stored=[s.unpack_fraction(x) for x in selection['empirical_box_envelope']]
    assert stored==envelope
    conservative=[float(p)-float(envelope[0])*10,float(v)-float(envelope[1])*1e-4]
    endpoints=selection['endpoints']
    robust_scales=[float(s.unpack_fraction(e['gain']))*h.GATES[b] for b,e in enumerate(endpoints)]
    # Source objective treats endpoint attainable gains, not residual magnitudes,
    # as the two utility scales. Constant empirical envelopes remain diagnostics.
    fixed_box={'exact_gate_unit_envelope':list(map(s.pack_fraction,envelope)),
        'SI_envelope':[float(envelope[b])*h.GATES[b] for b in range(2)],
        'selector_penalized_worst_gains_SI':conservative,
        'conservative_endpoint_gain_scales_SI':robust_scales,
        'selector_robust_ideal_gain_utilities':[x/y for x,y in zip(conservative,robust_scales)],
        'physical_or_nonlinear_bound':False,
        'same_as_pointwise_penalty_oracle':False,
        'normalization':'Worst fine/coarse gain minus a fixed measured-box empirical column envelope, divided by independently certified attainable endpoint gain under those stronger affine caps.'}
    # Explicit source linkage binds this result to a frozen snapshot, not an
    # assertion that a concurrently edited canonical tree has been qualified.
    snapshot=OUT/'e46-source-snapshot-03'
    manifest=json.loads((snapshot/'snapshot-pins.json').read_text())
    output={'schema':'ariadna-independent-new-default-frontier-extension-v1',
        'production_source_sha256':manifest['sources']['src/space_nav/research_e47/pareto.py'],
        'cold_proposal_sha256':hashlib.sha256((OUT/'new-default-scoped-proposal-03.json').read_bytes()).hexdigest(),
        'source_snapshot':str(snapshot),'new_selector':record,'domain_and_represented_controls':domain,
        'nominal_frontier_efficiency':nominal_efficiency,'absolute_speed_retention_diagnostics':diagnostics,
        'fixed_box_empirical_policy':fixed_box,
        'provenance':'Independent source operands reconstructed from authenticated original observations; external production snapshots used only by separate guarded cold comparisons.',
        'physical_integrations':0,'claims_consumed':0,'canonical_writes':0,'production_imports':0,
        'all_numerical_returns':s.ATTEMPTS,'all_dual_returns':s.DUAL_ATTEMPTS,
        'resources':{'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,
            'maximum_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'input_pins':h.PINS}
    (OUT/'new-default-independent-extension.json').write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'new_selector':record,'fixed_box_policy':fixed_box,
        'frontier_efficiency':{k:v for k,v in nominal_efficiency.items() if k!='certified_frontier_point'},
        'diagnostics':{k:{j:v for j,v in x.items() if j in ('beta_m_s','worst_position_gain_m','worst_speed_gain_lower_m_s','position_dual_gap_m_up')} for k,x in diagnostics.items()},
        'resources':output['resources']},indent=2))


if __name__=='__main__':
    try:main()
    finally:
        (OUT/'extension-attempt-02-all-returns.json').write_text(json.dumps({'numerical_returns':s.ATTEMPTS,'dual_returns':s.DUAL_ATTEMPTS},indent=2,sort_keys=True)+'\n')
