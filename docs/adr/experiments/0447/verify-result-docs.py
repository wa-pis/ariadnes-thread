import hashlib,json,re,subprocess
from pathlib import Path
repo=Path('/Users/agrudin/dev/my/ariadna')
head='19e3b38064edebe98212d762228ae1949981de66'
def git(*args): return subprocess.check_output(['git',*args],cwd=repo)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_bytes(),parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
assert git('rev-parse','HEAD').decode().strip()==head
changed=git('diff','--name-only','HEAD').decode().splitlines()
untracked=git('ls-files','--others','--exclude-standard').decode().splitlines()
assert all(p.startswith(('docs/adr/','openspec/')) or p=='CURRENT_STATE.md' for p in changed+untracked),changed+untracked
# Verify every pre-existing tracked non-document file, not just paths named in the diff.
count=0
for name in git('ls-files','-z').decode().split('\0'):
 if not name or name.startswith(('docs/','openspec/')) or name.endswith('.md'):
  continue
 p=repo/name
 if p.is_file():
  assert p.read_bytes()==git('show',f'{head}:{name}'),name
  count+=1
folder=repo/'docs/adr/experiments/0447'
r=read(folder/'retention.json')
assert r['file_count']==len(r['files'])
assert r['retained_bytes']==sum(x['bytes'] for x in r['files'].values())
actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
assert actual==set(r['files'])|{'retention.json'},(actual-set(r['files']))
for name,v in r['files'].items():
 p=folder/name
 assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],name
outcome=read(repo/'docs/adr/experiments/0447-native-epoch-outcome.json')
assert outcome['retention_sha256']==sha(folder/'retention.json')
assert outcome['failed_epoch_check']['mathematical_actual_minus_expected_s']=='1/2199023255552'
assert outcome['resources']['native_ephemeris_query_count'] is None
jsons=[]
for name in changed+untracked:
 p=repo/name
 if p.suffix=='.json': read(p);jsons.append(name)
mds=[repo/name for name in set(changed+untracked) if name.endswith('.md')]
links=0
for p in mds:
 for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',p.read_text()):
  target=target.strip().strip('<>')
  if re.match(r'[A-Za-z][A-Za-z0-9+.-]*:',target) or target.startswith('#'):continue
  path=target.split('#',1)[0]
  if not path:continue
  assert (p.parent/path).resolve().exists(),(p,target)
  links+=1
assert len((repo/'CURRENT_STATE.md').read_text().splitlines())<60
assert not git('diff','--check')
record={
 'schema':'ariadna-e42-result-document-verification-v1','measured_revision':head,
 'non_document_tracked_files_unchanged':count,'runtime_or_test_source_changes':False,
 'retained_file_count':r['file_count'],'retained_bytes':r['retained_bytes'],
 'retained_pins_verified':True,'strict_json_files_checked':len(jsons),
 'changed_markdown_files_checked':len(mds),'local_file_links_checked':links,
 'current_state_lines':len((repo/'CURRENT_STATE.md').read_text().splitlines()),
 'diff_check_passed':True,'runtime_tests_rerun':False,
 'reason':'evidence/documentation only; qualified runtime/test bytes unchanged',
 'outcome_sha256':sha(repo/'docs/adr/experiments/0447-native-epoch-outcome.json'),
}
path=Path('/private/tmp/e42-result-document-verification.json')
with path.open('x') as stream:json.dump(record,stream,indent=2,sort_keys=True);stream.write('\n')
print(json.dumps(record,indent=2))
