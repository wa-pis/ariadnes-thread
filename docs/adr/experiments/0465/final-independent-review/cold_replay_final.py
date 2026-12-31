"""Distinct frozen-source cold replay of all saved final proposals; no solves."""
import argparse
import hashlib
import importlib.abc
import json
from pathlib import Path
import resource
import sys
import time

ROOT=Path('/Users/agrudin/ariadna/e47-implementation-20261229')
WORK=ROOT/'pareto-numerical-repair-01'
SNAP=WORK/'snapshot-07'
PIN='16121405c38a08252261e64b740b917ae709fb473b8fea32f505c2aa574c7d61'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(p):return {str(x.relative_to(p)):sha(x)for x in sorted((p/'src/space_nav').rglob('*.py'))}
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();assert not args.output.exists()
    wall,cpu=time.monotonic(),time.process_time();attempts=[]
    class Guard(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            if fullname.split('.')[0]in{'numpy','scipy','tudatpy','spiceypy','moon_to_mars'}or fullname in{
                'space_nav.research_e47.native_entry','space_nav.research_e47.one_shot','space_nav.research_e47.owner'}:
                attempts.append(fullname);raise AssertionError('Forbidden import '+fullname)
    sys.meta_path.insert(0,Guard());sys.path.insert(0,str(SNAP/'src'))
    before=inventory(SNAP);assert before==json.loads((SNAP/'sources.json').read_text())
    assert before['src/space_nav/research_e47/pareto.py']==PIN
    from space_nav.research_e41 import numerics as n
    from space_nav.research_e47 import optimization as current,model as structured
    assert Path(current.__file__).resolve().is_relative_to(SNAP)
    seedp=ROOT/'scoped-numerical-ci-integration-01/actual-seed-assembly-02/accepted-e47-seed.json'
    assert sha(seedp)=='e136e60df326ec6342a4a52335c5e1b837aba7ddd0cd211ca515845cede176e1'
    seed=json.loads(seedp.read_text());d=seed['domain']
    dom=n.Domain(tuple(float.fromhex(x)for x in seed['center_hex']),tuple(float.fromhex(x)for x in d['epochs_tdb_s_hex']),d['initial_mass_kg'],d['dry_mass_kg'],d['mass_rate_kg_s'])
    scopedp=WORK/'final-scoped-proposal-01.json';saved=json.loads(scopedp.read_text());assert saved['source_pins']==before and saved['input_sha256']==sha(seedp)
    replay=current.audit_prediction(seed['model'],seed['baseline'],saved['proposal'],dom);assert replay==saved['proposal']
    cases=[{'method':'current-scoped-new-E47-default','radius':1.5,'admitted':replay['admitted'],'replay_identical':True}]
    hp=WORK/'final-historical-01.json';history=json.loads(hp.read_text());inputp=Path(history['input']['path']);assert sha(inputp)==history['input']['sha256']=='88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63'
    assert history['sources_before']==history['sources_after']==before
    data=json.loads(inputp.read_text());baseline=data['baseline'];legacy=data['model'];model=structured.from_legacy(legacy)
    dom=n.domain(data['center_hex'],data['base'],baseline['trial']['epochs'])
    for r in history['records']:
        q=r['proposal'];assert q['radius']==r['radius']
        replay=n.audit_prediction(legacy,baseline,q,dom)if r['method']=='E46-balance-blocks'else current.audit_prediction(model,baseline,q,dom)
        assert replay==q
        cases.append({'method':r['method'],'radius':r['radius'],'admitted':replay['admitted'],'replay_identical':True})
    assert inventory(SNAP)==before and not attempts
    out={'schema':'independent-final-frozen-cold-replay-v1','source_snapshot':str(SNAP),'source_count':len(before),'source_inventory_sha256':sha(SNAP/'sources.json'),'pareto_sha256':PIN,
         'driver_sha256':sha(Path(__file__)),'inputs':[{'path':str(x),'sha256':sha(x)}for x in(seedp,scopedp,hp,inputp)],'case_count':len(cases),'cases':cases,
         'all_replayed_identically':True,'forbidden_import_attempts':attempts,'sources_unchanged':True,'physical_integrations':0,'claims_consumed':0,'canonical_writes':0,
         'resources':{'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,'maxrss_native':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
    args.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps({k:out[k]for k in('case_count','all_replayed_identically','forbidden_import_attempts','sources_unchanged')}))
if __name__=='__main__':main()
