"""Saved-only new-default production comparison and separate cold replay."""
from __future__ import annotations

import argparse
import hashlib
import importlib.abc
import json
from pathlib import Path
import resource
import sys
import time


def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=('propose','check'))
    parser.add_argument('--snapshot',type=Path,required=True);parser.add_argument('--proposal',type=Path,required=True)
    parser.add_argument('--receipt',type=Path,required=True);args=parser.parse_args()
    assert not args.receipt.exists()
    attempts=[]
    class Guard(importlib.abc.MetaPathFinder):
        def find_spec(self,fullname,path=None,target=None):
            forbidden={'tudatpy','spiceypy','moon_to_mars'}|({'numpy','scipy'} if args.mode=='check' else set())
            if fullname.split('.')[0] in forbidden or fullname in {'space_nav.research_e47.native_entry','space_nav.research_e47.one_shot','space_nav.research_e47.owner'}:
                attempts.append(fullname);raise AssertionError('Forbidden physical/scientific import: '+fullname)
    sys.meta_path.insert(0,Guard());sys.path.insert(0,str(args.snapshot/'src'))
    from space_nav.research_e41 import numerics as n
    from space_nav.research_e47 import optimization as current
    seed_path=Path('/Users/agrudin/ariadna/e47-implementation-20261229/scoped-numerical-ci-integration-01/actual-seed-assembly-02/accepted-e47-seed.json')
    raw=seed_path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    assert sha=='e136e60df326ec6342a4a52335c5e1b837aba7ddd0cd211ca515845cede176e1'
    seed=json.loads(raw);d=seed['domain']
    dom=n.Domain(tuple(float.fromhex(x) for x in seed['center_hex']),tuple(float.fromhex(x) for x in d['epochs_tdb_s_hex']),
                 d['initial_mass_kg'],d['dry_mass_kg'],d['mass_rate_kg_s'])
    before={str(p.relative_to(args.snapshot)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((args.snapshot/'src/space_nav').rglob('*.py'))}
    wall,cpu=time.monotonic(),time.process_time()
    if args.mode=='propose':
        assert not args.proposal.exists()
        result=current.solve(seed['model'],seed['baseline'],dom,1.5)
        args.proposal.write_text(json.dumps({'input_sha256':sha,'proposal':result,'source_pins':before},indent=2,sort_keys=True)+'\n')
    else:result=json.loads(args.proposal.read_text())['proposal']
    replay=current.audit_prediction(seed['model'],seed['baseline'],result,dom)
    assert replay==result
    after={str(p.relative_to(args.snapshot)):hashlib.sha256(p.read_bytes()).hexdigest()
           for p in sorted((args.snapshot/'src/space_nav').rglob('*.py'))}
    receipt={'mode':args.mode,'input_sha256':sha,'snapshot':str(args.snapshot),'sources_unchanged':before==after,
        'proposal_sha256':hashlib.sha256(args.proposal.read_bytes()).hexdigest(),'replay_identical':True,
        'forbidden_import_attempts':attempts,'physical_integrations':0,'claims_consumed':0,
        'canonical_writes':0,'admitted':result['admitted'],'reason':result['reason'],
        'stage_count':len(result['selection']['stages']),'objective_kind':result['objective_kind'],
        'resources':{'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,
                     'maximum_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
    args.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,indent=2))


if __name__=='__main__':main()
