"""Verify preserved scientific/source bytes and the local integrated evidence."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import urllib.parse

R = Path('/Users/agrudin/dev/my/ariadna')
E = R/'docs/adr/experiments/0453-qualification'
Q = R/'docs/adr/experiments/0453-integrated-ignition-qualification.json'
OUT = R/'docs/adr/experiments/0453-integrated-verification.json'
EDITED = {'CURRENT_STATE.md','openspec/ROADMAP.md',
          'openspec/changes/refine-physical-trajectory/tasks.md',
          'openspec/changes/refine-physical-trajectory/proposal.md',
          'openspec/changes/refine-physical-trajectory/design.md',
          'docs/adr/0453-integrate-ci-with-ignition-qualification.md'}


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def read(path):
    def reject(value):raise ValueError('nonfinite JSON: '+value)
    return json.loads(path.read_bytes(),parse_constant=reject)


def finite(value):
    if isinstance(value,float):assert math.isfinite(value)
    elif isinstance(value,dict):
        for item in value.values():finite(item)
    elif isinstance(value,list):
        for item in value:finite(item)


def put(path,value):
    with path.open('x') as out:json.dump(value,out,indent=2,sort_keys=True,allow_nan=False);out.write('\n')


def git(*args):return subprocess.check_output(['git',*args],cwd=R,text=True).strip()


b=read(E/'full/snapshot-before.json')
assert b==read(E/'full/snapshot-after.json')
names=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode().split('\0'))-{''}
for name in names-set(b['files']):
    assert name.startswith('docs/adr/experiments/0453-') or name in ('docs/adr/experiments/0453-integrated-ignition-qualification.json','docs/adr/experiments/0453-integrated-verification.json'),name
assert git('rev-parse','HEAD')==b['head']=='dff8d3d5e5ce3d30b54fb3cf3a27b97cbdc87ab8'
assert git('rev-parse','MERGE_HEAD')==b['merge_head']=='0e860d850690db991dd342afef86ff899a315836'
assert git('branch','--show-current')=='dev' and not git('ls-files','-u')
for name,pin in b['files'].items():
    if name not in EDITED:assert sha(R/name)==pin,name
assert len((R/'CURRENT_STATE.md').read_text().splitlines())<60
assert '- [ ] E45.3:' in (R/'openspec/changes/refine-physical-trajectory/tasks.md').read_text()
assert sha(R/'docs/adr/experiments/0452-ignition-qualification.json')=='b82cbb04bd5ccf5b3a34462bfb2d1546f881f7b765f27a65a7907f535390410b'
assert sha(Q)=='bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
q=read(Q); inventory=read(E/'inventory.json')
assert all(q[k]==v for k,v in inventory.items())
for name,pin in q['inputs']['sources'].items():assert sha(R/name)==pin,name
for name,pin in q['collector_source_sha256'].items():assert sha(R/name)==pin,name
assert len(q['inputs']['sources'])==164
assert q['source_compatibility']['ci_profile']=='ariadna-e45-ci-integration-0e860d8-v1'
assert q['retained_executed'] is q['physical_validation'] is q['target_closure'] is False
review=q['source_review'];assert sha(R/review['path'])==review['sha256']
assert read(R/review['path'])['compatibility']==q['source_compatibility']
resolution=read(E/'full/completion-resolution.json');result=read(E/'full/result.json')
assert result['exit_code']==0 and result['checkout_and_index_identical']
assert resolution['make_exit_code']==0 and resolution['portable_and_live_passed']
assert resolution['observer_exit_code']==1 and resolution['observer_process_success'] is False
assert resolution['physical_native_fixture_count']==1 and resolution['raw_result_rewritten'] is False
assert not (E/'full/complete.json').exists()
for name in ('result.json','started.json','snapshot-before.json','snapshot-after.json','observer.py',
             'make.stdout','make.stderr','observer-exit.json','observer.stderr'):
    pin=resolution['raw_inputs'][name]
    assert sha(E/'full'/name)==pin['sha256'] and (E/'full'/name).stat().st_size==pin['bytes'],name
retention=read(E/'retention.json')
for name,item in retention['files'].items():
    assert sha(E/name)==item['sha256'] and (E/name).stat().st_size==item['bytes'],name
replay=read(E/'replay/e45-integration-qualification-replay-result.json')
assert replay['qualified'] and replay['artifact_valid'] and replay['science_imports']==0
assert replay['claims_unchanged'] and replay['qualification_sha256']==sha(Q)
assert replay['controlled_audit']==q['controlled_audit']
independent=read(E/'reviews/e45-integration-final-evidence-review.json')
assert independent['passed'] is True and independent['reviewed'] is True
summary=read(E/'suite-summary.json')
assert summary['portable']['passed']==12101 and summary['portable']['skipped']==53
assert summary['live']['passed']==531 and summary['live']['skipped']==0
assert q['controlled_audit']['controller_arcs']==8796
assert q['controlled_audit']['primitive_controls']==17590 and q['controlled_audit']['origin_controls']==9
assert q['controlled_audit']['first_error'] is None
joined=hashlib.sha256();size=0
for item in q['controlled_evidence']['parts']:
    p=R/item['path'];assert sha(p)==item['sha256'] and p.stat().st_size==item['bytes']
    with p.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):joined.update(block);size+=len(block)
assert size==863601262 and joined.hexdigest()=='44c695f1b7069abae3c2c8441b2d90c13d41d3faf90111d9bf69878369ee8a18'
assert len(q['controlled_evidence']['parts'])==13
json_count=0
for p in list(E.rglob('*.json'))+[Q]:finite(read(p));json_count+=1
links=anchors=0
for name in sorted(EDITED):
    p=R/name
    for raw in re.findall(r'(?<!!)\[[^\]]+\]\(([^\n)]+)\)',p.read_text()):
        raw=raw.split(' "',1)[0].strip('<>');uri=urllib.parse.urlsplit(raw)
        if uri.scheme or raw.startswith('//'):continue
        target=(p.parent/urllib.parse.unquote(uri.path)).resolve() if uri.path else p
        assert target.exists(),(name,raw);links+=1
        if uri.fragment and target.is_file() and target.suffix=='.md':
            slugs=[];seen={}
            for h in re.findall(r'^#{1,6}\s+(.+?)\s*#*$',target.read_text(),re.M):
                slug=re.sub(r'[^\w\- ]','',h.lower()).replace(' ','-')
                n=seen.get(slug,0);seen[slug]=n+1;slugs.append(slug+('-'+str(n) if n else ''))
            assert urllib.parse.unquote(uri.fragment) in slugs,(name,raw,'anchor');anchors+=1
for name in ('docs/adr/experiments/0453-integrated-verification.json',):assert not (R/name).exists()
index={}
for p in sorted(E.rglob('*')):
    if p.is_file():
        assert not p.is_symlink();index[p.relative_to(R).as_posix()]={'bytes':p.stat().st_size,'sha256':sha(p)}
put(E/'evidence-index.json',{'schema':'ariadna-e45-integrated-evidence-index-v1','files':index})
put(OUT,{'schema':'ariadna-e45-integrated-local-verification-v1',
         'local_parent':b['head'],'remote_parent':b['merge_head'],'frozen_file_count':len(b['files']),
         'source_test_and_prior_evidence_unchanged':True,'allowed_post_full_edits':sorted(EDITED),
         'post_full_documents_sha256':{name:sha(R/name) for name in sorted(EDITED)},
         'verifier_sha256':sha(Path(__file__)),
         'qualified_sources':164,'qualification_sha256':sha(Q),'retained_archive_bytes':size,
         'retained_archive_sha256':joined.hexdigest(),'evidence_files':len(index),
         'finite_json_files':json_count,'local_links':links,'anchors':anchors,
         'make_exit_code':0,'passive_observer_exit_code':1,'separate_alias_resolution_verified':True,
         'full_suites_rerun_after_documentation':False,'publication_and_merged_ci_pending':True,
         'retained_mission_dispatch':False,'physical_validation':False,'target_closure':False})
print(json.dumps({'local_verification_passed':True,'evidence_files':len(index),'json_files':json_count,'links':links,'anchors':anchors}))
