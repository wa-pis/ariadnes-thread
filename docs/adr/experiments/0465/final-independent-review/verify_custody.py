"""Read-only evidence/source rehash for the independent final conic review."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
ROOT=Path('/Users/agrudin/ariadna/e47-implementation-20261229');WORK=ROOT/'refined-conic-independent-review-01';REPAIR=ROOT/'pareto-numerical-repair-01';REPO=Path('/Users/agrudin/dev/my/ariadna')
PIN='16121405c38a08252261e64b740b917ae709fb473b8fea32f505c2aa574c7d61'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inv(p):return {str(x.relative_to(p)):sha(x)for x in sorted((p/'src/space_nav').rglob('*.py'))}
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();assert not args.output.exists();wall=time.monotonic()
    snapshot=REPAIR/'snapshot-07';pins=json.loads((snapshot/'sources.json').read_text());actual=inv(snapshot);assert actual==pins and len(pins)==184
    canonical=inv(REPO);assert canonical==pins and pins['src/space_nav/research_e47/pareto.py']==PIN
    manifestp=REPAIR/'delivery-manifest.json';members=json.loads(manifestp.read_text())['members'];total=0
    for m in members:
        f=REPAIR/m['path'];assert f.resolve().is_relative_to(REPAIR)and f.stat().st_size==m['size']and sha(f)==m['sha256'];total+=m['size']
    proposalp=REPAIR/'final-scoped-proposal-01.json';q=json.loads(proposalp.read_text());assert q['source_pins']==pins
    histp=REPAIR/'final-historical-01.json';h=json.loads(histp.read_text());assert h['sources_before']==h['sources_after']==pins
    assert len(h['records'])==27 and all(r['replay_identical']for r in h['records'])
    files=[snapshot/'sources.json',manifestp,proposalp,histp,ROOT/'pareto-frontier-independent-study-01/audit_new_conic.py',ROOT/'pareto-frontier-independent-study-01/audit_saved_input_binding.py',ROOT/'hosted-ci-status-20261230-01/record-command.py']
    for key in ('final-all-focused-01','final-ruff-01','final-scoped-propose-01','final-scoped-check-01','final-historical-01'):
        pp=REPAIR/(key+'.process.json');v=json.loads(pp.read_text());assert v['raw_wait_status']==v['returncode']==0
        for suffix in ('stdout','stderr'):assert sha(REPAIR/(key+'.'+suffix))==v[suffix+'_sha256']
        files.append(pp)
    for name in ('exact-01','binding-01','cold-01','negative-01'):
        pp=WORK/(name+'.process.json');v=json.loads(pp.read_text());assert v['raw_wait_status']==v['returncode']==0
        assert (WORK/(name+'.stderr')).stat().st_size==0
        for suffix in ('stdout','stderr'):assert sha(WORK/(name+'.'+suffix))==v[suffix+'_sha256']
        files.extend((pp,WORK/(name+'.json')))
    out={'schema':'independent-final-conic-custody-v1','canonical_repository':str(REPO),'canonical_source_equals_snapshot':True,'source_count':184,'pareto_sha256':PIN,
         'repair_manifest':{'path':str(manifestp),'sha256':sha(manifestp),'verified_member_count':len(members),'verified_bytes':total},
         'inputs_and_processes':[{'path':str(f),'sha256':sha(f),'size':f.stat().st_size}for f in files],
         'all_final_historical_calls_bound_to_snapshot':27,'all_own_processes_actual_raw0_exit0_empty_stderr':True,
         'driver_sha256':sha(Path(__file__)),'python':sys.version,'executable':sys.executable,'wall_s':time.monotonic()-wall}
    args.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps({k:out[k]for k in('source_count','pareto_sha256','canonical_source_equals_snapshot')}));print(json.dumps(out['repair_manifest']))
if __name__=='__main__':main()
