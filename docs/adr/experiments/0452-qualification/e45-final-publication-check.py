"""Final saved-byte/documentation integrity checks; no test/native replay."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import urllib.parse

R = Path('/Users/agrudin/dev/my/ariadna')
E = R/'docs/adr/experiments/0452-qualification'
CHECKS = Path('/private/tmp/e45-final-check-results.json')


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            result.update(block)
    return result.hexdigest()


def read(path):
    def reject(value):
        raise ValueError('nonfinite JSON: '+value)
    return json.loads(path.read_bytes(), parse_constant=reject)


def finite(value):
    if isinstance(value, float):
        assert math.isfinite(value)
    elif isinstance(value, dict):
        for item in value.values(): finite(item)
    elif isinstance(value, list):
        for item in value: finite(item)


def put(path, value):
    with path.open('xb') as stream:
        stream.write((json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode('ascii'))


baseline = read(E/'full/snapshot-before-live.json')
edited_docs = {
    'CURRENT_STATE.md', 'openspec/ROADMAP.md', 'docs/adr/README.md',
    'docs/adr/0452-design-accepted-ignition-rebaseline.md',
    'openspec/changes/refine-physical-trajectory/tasks.md'}
for name,pin in baseline['files'].items():
    if name not in edited_docs:
        assert sha(R/name) == pin, name
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip() == baseline['head']
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True) == 'dev\n'
for name in ('snapshot-after-live.json','snapshot-after-portable.json','snapshot-final.json'):
    assert read(E/'full'/name) == baseline
for name in ('live','portable'):
    result = read(E/'full'/f'{name}-result.json')
    assert result['exit_code'] == 0 and result['checkout_identical'] and result['interruption'] is None
assert read(E/'full/full-complete.json')['complete'] is True
assert len((R/'CURRENT_STATE.md').read_text().splitlines()) < 60
assert '- [x] E45.2:' in (R/'openspec/changes/refine-physical-trajectory/tasks.md').read_text()
assert '- [ ] E45.3:' in (R/'openspec/changes/refine-physical-trajectory/tasks.md').read_text()
assert sha(R/'moon_to_mars.py') == baseline['files']['moon_to_mars.py']
qpath = R/'docs/adr/experiments/0452-ignition-qualification.json'
q = read(qpath)
assert q['retained_executed'] is False and q['physical_validation'] is False and q['target_closure'] is False
assert q['inputs'] == read(E/'inventory.json')['inputs']
assert sha(R/q['source_review']['path']) == q['source_review']['sha256']
for path,pin in q['inputs']['sources'].items(): assert sha(R/path) == pin
replay = read(E/'e45-final-qualification-replay-result.json')
assert replay['qualified'] and replay['artifact_valid'] and replay['science_imports'] == 0 and replay['claims_unchanged']
assert replay['qualification_sha256'] == sha(qpath)
assert replay['controlled_audit'] == q['controlled_audit']
joined = hashlib.sha256(); archive_bytes = 0
for item in q['controlled_evidence']['parts']:
    path = R/item['path']
    assert path.stat().st_size == item['bytes'] and sha(path) == item['sha256']
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):joined.update(block)
    archive_bytes += item['bytes']
assert archive_bytes == 884274695
assert joined.hexdigest() == '9fafe125159d44e61a9352cb1f11f9b437c04f075af921d76a6db09eb34c35ec'
json_count = 0
for path in list(E.rglob('*.json')) + [qpath]:
    finite(read(path)); json_count += 1

links, anchors = 0,0
for name in sorted(edited_docs):
    path = R/name
    text = path.read_text()
    if name == 'docs/adr/README.md':text = text.splitlines()[0]
    for raw in re.findall(r'(?<!!)\[[^\]]+\]\(([^\n)]+)\)',text):
        raw=raw.split(' "',1)[0].strip('<>'); uri=urllib.parse.urlsplit(raw)
        if uri.scheme or raw.startswith('//'):continue
        target=(path.parent/urllib.parse.unquote(uri.path)).resolve() if uri.path else path
        assert target.exists() or target == R/'docs/adr/experiments/0452-qualification-verification.json', (name,raw)
        links += 1
        if uri.fragment and target.is_file() and target.suffix == '.md':
            slugs=[];seen={}
            for h in re.findall(r'^#{1,6}\s+(.+?)\s*#*$',target.read_text(),re.M):
                slug=re.sub(r'[^\w\- ]','',h.lower()).replace(' ','-')
                n=seen.get(slug,0);seen[slug]=n+1;slugs.append(slug+('-'+str(n) if n else ''))
            assert urllib.parse.unquote(uri.fragment) in slugs,(name,raw,'anchor')
            anchors += 1

checks = read(CHECKS)
assert all(item['exit_code'] == 0 for item in checks['checks'])
source_status = {line[3:] for line in baseline['status'].splitlines()}
new_status = subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=all'],cwd=R,text=True)
for line in new_status.splitlines():
    name=line[3:]
    assert (name in source_status or name in edited_docs or name.startswith('docs/adr/experiments/0452-qualification/')
            or name in ('docs/adr/experiments/0452-ignition-qualification.json','docs/adr/experiments/0452-qualification-verification.json')),name
index={}
for path in sorted(E.rglob('*')):
    if path.is_file() and path.name != 'evidence-index.json':
        assert not path.is_symlink()
        index[path.relative_to(R).as_posix()]={'bytes':path.stat().st_size,'sha256':sha(path)}
put(E/'evidence-index.json',{'schema':'ariadna-e45-qualification-evidence-index-v1','files':index})
result={
    'schema':'ariadna-e45-qualification-publication-verification-v1',
    'measured_base_revision':baseline['head'],'frozen_file_count':3884,'source_count':164,
    'source_test_and_prior_evidence_unchanged':True,'allowed_post_full_edits':sorted(edited_docs),
    'full_suites_rerun_after_documentation':False,'checks':checks,
    'qualification':{'path':qpath.relative_to(R).as_posix(),'sha256':sha(qpath)},
    'guarded_replay':{'path':(E/'e45-final-qualification-replay-result.json').relative_to(R).as_posix(),
                      'sha256':sha(E/'e45-final-qualification-replay-result.json')},
    'evidence_index':{'path':(E/'evidence-index.json').relative_to(R).as_posix(),'sha256':sha(E/'evidence-index.json')},
    'local_markdown_links_verified':links,'anchors_verified':anchors,'finite_json_files_verified':json_count,
    'current_state_lines':len((R/'CURRENT_STATE.md').read_text().splitlines()),
    'archive_bytes':archive_bytes,'archive_sha256':joined.hexdigest(),
    'retained_mission_dispatch':False,'physical_accuracy_proven':False,'target_closed':False,'m3_complete':False,
    'commit_push_remote_verification':'Required after commit; actual remote receipt retained outside checkout to avoid self-reference.',
}
put(R/'docs/adr/experiments/0452-qualification-verification.json',result)
print(json.dumps({'verification_passed':True,'evidence_files':len(index),'local_links':links,'anchors':anchors,
                  'finite_json_files':json_count,'qualified_source_count':164}))
