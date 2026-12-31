"""Negative controls for independent arithmetic/ledger/semantic oracles."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys
import time
ROOT=Path('/Users/agrudin/ariadna/e47-implementation-20261229');WORK=ROOT/'refined-conic-independent-review-01';SAVED=ROOT/'pareto-numerical-repair-01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    pa=argparse.ArgumentParser();pa.add_argument('--output',type=Path,required=True);args=pa.parse_args();assert not args.output.exists();wall=time.monotonic()
    exact=runpy.run_path(str(WORK/'audit_refined_conic.py'));semantic=runpy.run_path(str(WORK/'audit_refined_saved_binding.py'))
    scoped=json.loads((SAVED/'final-scoped-proposal-01.json').read_text())['proposal'];historical=json.loads((SAVED/'final-historical-01.json').read_text())
    radius4=next(r['proposal']for r in historical['records']if r['method']=='new-E47-default'and r['radius']==4.)
    inputp=semantic['SAVED'][0][0];data=json.loads(inputp.read_text());uncertainty=semantic['reference'](data);results=[]
    def rejection(label,q,change,mode='exact'):
        q=copy.deepcopy(q);change(q)
        try:
            if mode=='exact':exact['audit']('$negative.'+label,q)
            elif mode=='semantic':semantic['check'](data,uncertainty,q)
            else:semantic['reference'](q)
        except (AssertionError,ValueError,TypeError,KeyError,IndexError)as e:results.append({'case':label,'rejected':True,'exception_type':type(e).__name__})
        else:results.append({'case':label,'rejected':False})
    rejection('alter-exact-gap-receipt',scoped,lambda q:q['selection']['stages'][0]['attempts'][0]['certificate'].__setitem__('gap_fraction',['1','1']))
    rejection('negative-dual-multiplier',scoped,lambda q:q['selection']['stages'][0]['attempts'][0]['candidate_proofs'][0]['dual_multipliers'].__setitem__(0,['-1','1']))
    rejection('support-outside-unit-ball',scoped,lambda q:q['selection']['stages'][0]['attempts'][0]['candidate_proofs'][0]['certificate']['norm_supports'][0].__setitem__(0,['2','1']))
    rejection('delete-stage-raw-return',scoped,lambda q:q['selection']['stages'][0]['solver_returns'].clear())
    rejection('reorder-top-raw-ledger',scoped,lambda q:q['solver_returns'].reverse())
    rejection('alter-interior-guard',scoped,lambda q:q['selection']['stages'][0]['attempts'][0]['solver_returns'][0]['interior_hex'].__setitem__(0,'0x0.0p+0'))
    rejection('delete-first-failed-refinement',radius4,lambda q:q['selection']['stages'][1]['attempts'].pop(0))
    rejection('flip-failed-certificate-pass',radius4,lambda q:q['selection']['stages'][1]['attempts'][0]['candidate_proofs'][0]['certificate'].__setitem__('passed',True))
    rejection('detach-raw-coordinate-from-proof',scoped,lambda q:q['selection']['stages'][0]['attempts'][0]['candidate_proofs'][0]['point'][3].__setitem__(0,'0'))
    rejection('alter-raw-objective',scoped,lambda q:q['selection']['stages'][0]['attempts'][0]['solver_returns'][0].__setitem__('raw_fun_hex','0x0.0p+0'))
    rejection('remove-implied-cap-row',scoped,lambda q:q['selection']['stages'][0]['problem']['rows'].pop(),mode='semantic')
    rejection('swap-ordered-polishes',scoped,lambda q:q['selection']['stages'].__setitem__(slice(3,5),q['selection']['stages'][3:5][::-1]),mode='semantic')
    rejection('alter-saved-secant-matrix',data,lambda q:q['model']['fine'][0].__setitem__(3,q['model']['fine'][0][3]+1.),mode='reference')
    assert all(r['rejected']for r in results)
    assert not any(k.split('.')[0]in{'space_nav','numpy','scipy','tudatpy','spiceypy','moon_to_mars'}for k in sys.modules)
    out={'schema':'independent-refined-auditor-negative-controls-v1','driver_sha256':sha(Path(__file__)),'auditors':[{'path':str(p),'sha256':sha(p)}for p in(WORK/'audit_refined_conic.py',WORK/'audit_refined_saved_binding.py')],
         'case_count':len(results),'all_rejected':True,'cases':results,'no_project_or_third_party_imports':True,'wall_s':time.monotonic()-wall}
    args.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps({'case_count':len(results),'all_rejected':True}))
if __name__=='__main__':main()
