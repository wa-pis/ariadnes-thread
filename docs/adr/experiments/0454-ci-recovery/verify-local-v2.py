import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

repo = Path('/Users/agrudin/dev/my/ariadna')
base = '380fbc5cbfe4c855c91471f5c5b50995cd1336b4'
qpath = repo / 'docs/adr/experiments/0453-integrated-ignition-qualification.json'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
q = json.loads(qpath.read_bytes())
assert sha(qpath.read_bytes()) == 'bee4c0399c2dca8c9d1ee38b062f4ebf01fa22c9d84275beef3352187079271c'
sources = {path.relative_to(repo).as_posix(): sha(path.read_bytes()) for path in sorted((repo/'src/space_nav').rglob('*.py'))}
assert len(sources) == 164 and sources == q['inputs']['sources']
for name, pin in q['collector_source_sha256'].items(): assert sha((repo/name).read_bytes()) == pin
assert len(q['collector_source_sha256']) == 2
changed = subprocess.check_output(['git','diff','--name-only',base],cwd=repo,text=True).splitlines()
non_docs = sorted(name for name in changed if not (name.endswith('.md') or name.startswith('docs/') or name.startswith('openspec/')))
expected = ['.github/workflows/ci.yml','tests/test_ci_observability.py','tests/test_research_ignition_contract.py']
assert non_docs == expected, non_docs
name = 'tests/test_research_ignition_contract.py'
old = ast.parse(subprocess.check_output(['git','show',base+':'+name],cwd=repo,text=True))
new = ast.parse((repo/name).read_text())
def cold_child(tree):
 fn = next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='test_actual_retained_admission_is_cold_and_science_free')
 return next(node.value.value for node in fn.body if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str) and any(isinstance(target,ast.Name) and target.id=='code' for target in node.targets))
assert cold_child(old) == cold_child(new)
assert [node.name for node in old.body if isinstance(node,ast.FunctionDef)] == [node.name for node in new.body if isinstance(node,ast.FunctionDef)]
workflow=(repo/'.github/workflows/ci.yml').read_text()
assert 'pytest_minutes: 300\n            job_minutes: 330' in workflow
assert 'pytest_minutes: 60\n            job_minutes: 90' in workflow
assert 'continue-on-error' not in workflow
assert 'test "$RUFF_RESULT" = success' in workflow and 'test "$REGRESSION_RESULT" = success' in workflow
runner = 'scripts/ci_runner.py'
assert subprocess.check_output(['git','show',base+':'+runner],cwd=repo) == (repo/runner).read_bytes()
assert q['retained_executed'] is q['physical_validation'] is q['target_closure'] is False

markdown = sorted({repo/name for name in changed if name.endswith('.md')} | {repo/'docs/adr/0454-recover-merged-e45-ci.md'})
checked_links=0
for path in markdown:
 for raw in re.findall(r'(?<!!)\[[^\]\n]+\]\(([^)\s]+)\)',path.read_text()):
  target=unquote(raw.strip('<>')); uri=urlsplit(target)
  if uri.scheme or target.startswith('//'): continue
  file=(path.parent/uri.path).resolve() if uri.path else path
  assert file.exists(),(str(path),target)
  if uri.fragment:
   assert file.suffix=='.md',(file,target)
   counts={}; ids=set()
   for heading in re.findall(r'^#{1,6}\s+(.+?)\s*#*$',file.read_text(),re.M):
    slug=re.sub(r'[^\w\- ]','',heading.replace('`','').lower()).replace(' ','-')
    n=counts.get(slug,0); counts[slug]=n+1; ids.add(slug if n==0 else f'{slug}-{n}')
   assert uri.fragment in ids,(str(path),target)
  checked_links+=1
report={'schema':'ariadna-e45-ci-recovery-source-and-doc-review-v1','base_revision':base,
 'production_sources':164,'collectors':2,'production_and_collector_pins_unchanged':True,
 'immutable_Q_sha256':sha(qpath.read_bytes()),'original_cold_child_sha256':sha(cold_child(new).encode()),
 'original_cold_child_and_test_names_unchanged':True,'ci_runner_completion_and_freeze_gates_unchanged':True,
 'changed_non_documentation_paths':non_docs,'changed_sha256':{name:sha((repo/name).read_bytes()) for name in non_docs},
 'checked_markdown_files':len(markdown),'checked_local_links':checked_links,
 'retained_E45_3_executed':False,'physical_validation':False,'target_closure':False,'passed':True}
output=Path('/private/tmp/e45-ci-recovery-verification-v2.json')
with output.open('x') as out: out.write(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
