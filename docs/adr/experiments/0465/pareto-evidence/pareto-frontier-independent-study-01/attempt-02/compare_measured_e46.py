"""Cold offline production-method comparison on the authenticated E46 matrix.

Run only against an explicit external source snapshot. It blocks physical/native
entry imports and retains every proposal/solver ledger and error. Historical
comparison receipts remain separate and immutable.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.abc
import json
from pathlib import Path
import resource
import sys
import time
import traceback

NATIVE_ATTEMPTS=[]


class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'tudatpy','spiceypy','moon_to_mars'} or fullname in {
            'space_nav.research_e47.native_entry','space_nav.research_e47.one_shot','space_nav.research_e47.owner'}:
            NATIVE_ATTEMPTS.append(fullname)
            raise AssertionError('Physical/native entry import blocked: '+fullname)


def inventory(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((root/'src/space_nav').rglob('*.py'))}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--snapshot',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--include-new',action='store_true')
    args=parser.parse_args()
    assert not args.output.exists()
    sys.meta_path.insert(0,Guard())
    sys.path.insert(0,str(args.snapshot/'src'))
    from space_nav.research_e41 import numerics as n
    from space_nav.research_e47 import optimization as current,model as structured
    path=Path('/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460/observed-e46.json')
    raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    assert sha=='88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63'
    data=json.loads(raw);baseline=data['baseline'];legacy=data['model']
    model=structured.from_legacy(legacy)
    assert all(model[k]==legacy[k] for k in ('fine','coarse','noise'))
    dom=n.domain(data['center_hex'],data['base'],baseline['trial']['epochs'])
    before=inventory(args.snapshot)
    records=[]
    methods=['E46-balance-blocks','repaired-E47-legacy']+(['new-E47-default'] if args.include_new else [])
    start_wall,start_cpu=time.monotonic(),time.process_time()
    for radius in (8.,4.,2.,1.5,1.,.5,.03125,.0009765625,.00048828125):
        for method in methods:
            wall,cpu=time.monotonic(),time.process_time()
            try:
                if method=='E46-balance-blocks':
                    result=n.solve(legacy,baseline,dom,radius,balance_blocks=True)
                    replay=n.audit_prediction(legacy,baseline,result,dom)
                elif method=='repaired-E47-legacy':
                    result=current.solve_legacy(model,baseline,dom,radius)
                    replay=current.audit_prediction(model,baseline,result,dom)
                else:
                    result=current.solve(model,baseline,dom,radius)
                    replay=current.audit_prediction(model,baseline,result,dom)
                assert result==replay
                row={'method':method,'radius':radius,'proposal':result,'replay_identical':True,
                    'forecast_only':True,'physical_progress':None,
                    'fine_forecast_position_gain_m':result['fine_reductions'][0]*10.,
                    'coarse_forecast_position_gain_m':result['coarse_reductions'][0]*10.,
                    'fine_forecast_speed_gain_m_s':result['fine_reductions'][1]*1e-4,
                    'coarse_forecast_speed_gain_m_s':result['coarse_reductions'][1]*1e-4,
                    'baseline_closed_blocks':list(n._closed_blocks(baseline))}
            except Exception as error:
                row={'method':method,'radius':radius,'error_type':type(error).__name__,
                    'error':str(error),'traceback':traceback.format_exc(),'forecast_only':True}
            row.update({'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu})
            records.append(row)
    after=inventory(args.snapshot)
    output={'schema':'ariadna-independent-measured-e46-production-comparison-v1',
        'input':{'path':str(path),'sha256':sha},'snapshot':str(args.snapshot),
        'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'matrices_and_noise_identical':True,'physical_integrations':0,'claims_consumed':0,
        'native_import_attempts':NATIVE_ATTEMPTS,'sources_before':before,'sources_after':after,
        'sources_unchanged':before==after,'records':records,
        'actual_baseline_position_m':baseline['residual']['position_m'],
        'actual_baseline_speed_m_s':baseline['residual']['speed_m_s'],
        'comparison_scope':'All methods use this exact historical measured full-seven-control E46 center. This is different from the current three-axis scoped center; no derivatives are transferred.',
        'resources':{'wall_s':time.monotonic()-start_wall,'cpu_s':time.process_time()-start_cpu,
            'maximum_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        'all_calls_replayed':all(r.get('replay_identical',False) for r in records)}
    args.output.write_text(json.dumps(output,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'records':len(records),'all_calls_replayed':output['all_calls_replayed'],
        'errors':[{'method':r['method'],'radius':r['radius'],'error':r.get('error')} for r in records if 'error' in r],
        'resources':output['resources']},indent=2))


if __name__=='__main__':main()
