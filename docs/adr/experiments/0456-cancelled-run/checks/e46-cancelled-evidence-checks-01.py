from pathlib import Path
import hashlib,json,re,subprocess
repo=Path('/Users/agrudin/dev/my/ariadna')
out=repo/'docs/adr/experiments/0456-cancelled-run'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
qpath=repo/'docs/adr/experiments/0456-recovery-qualification.json'
assert sha(qpath)=='4b22f2858f25d5efdcd1bf4c4f630eef1b17df38b0f969721bac8c32c533a43d'
q=json.loads(qpath.read_bytes());sources=q['inputs']['sources']
assert all(sha(repo/name)==pin for name,pin in sources.items())
report=json.loads((out/'result.json').read_bytes())
assert all((out/name).stat().st_size==item['bytes'] and sha(out/name)==item['sha256'] for name,item in report['files'].items())
assert report['accepted_control_changes']==0 and report['artifact_valid'] and report['native_arcs']==13197
mds=[repo/'CURRENT_STATE.md',repo/'docs/adr/0456-continue-accepted-seam-with-verified-surrogate.md',repo/'openspec/ROADMAP.md']+[repo/'openspec/changes/refine-physical-trajectory'/n for n in ('proposal.md','design.md','tasks.md')]
links=0
for p in mds:
 for match in re.finditer(r'\]\(([^)]+)\)',p.read_text()):
  target=match.group(1).split('#',1)[0]
  if not target or '://' in target or target.startswith('mailto:'):continue
  assert (p.parent/target).exists(),(p,target)
  links+=1
assert len((repo/'CURRENT_STATE.md').read_text().splitlines())<60
old=subprocess.check_output(['git','-C',str(repo),'show','HEAD:moon_to_mars.py'],env={'PATH':'/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0'})
assert old==(repo/'moon_to_mars.py').read_bytes()
assert 'is valid' in Path('/private/tmp/e46-cancelled-strict-01.stdout').read_text()
assert not Path('/private/tmp/e46-cancelled-strict-01.stderr').read_bytes()
result={'schema':'ariadna-e46-cancelled-evidence-checks-v1','qualified_source_files_unchanged':len(sources),'copied_file_pins_verified':len(report['files']),'local_links_checked':links,'protected_moon_model_unchanged':True,'strict_openspec_passed':True,'runtime_tests_repeated':False,'scope':'evidence and current documentation only; original code qualification remains unchanged','result_sha256':sha(out/'result.json')}
Path('/private/tmp/e46-cancelled-evidence-checks-01.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result))
