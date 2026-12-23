from pathlib import Path
import hashlib,json,re,subprocess
repo=Path('/Users/agrudin/dev/my/ariadna')
root=repo/'docs/adr/experiments/0448-qualification'
out=Path('/private/tmp/ariadna-e43-qualification-z8gk3qg5')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):
    with path.open('x') as stream:json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
docs=['CURRENT_STATE.md','docs/adr/0448-design-native-terminal-time-roundtrip.md','openspec/ROADMAP.md',
      'openspec/changes/refine-physical-trajectory/tasks.md','openspec/changes/refine-physical-trajectory/proposal.md',
      'openspec/changes/refine-physical-trajectory/design.md','openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md']
links=0
for name in docs:
    p=repo/name
    for raw in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',p.read_text()):
        target=raw.strip('<>').split('#')[0]
        if not target or '://' in target or target.startswith(('mailto:','app:')):continue
        assert (p.parent/target).resolve().exists(),(name,target)
        links+=1
jsons=[p for p in (repo/'docs/adr/experiments').rglob('0448*.json') if p.is_file()]
jsons+=list(root.rglob('*.json'))
for path in jsons:
    json.loads(path.read_bytes(),parse_constant=lambda value:(_ for _ in ()).throw(ValueError(value)))
baseline=json.loads((out/'snapshot-final.json').read_bytes())
verified=[]
for name,pin in baseline['files'].items():
    if name.startswith(('src/','tests/')) or name in ('moon_to_mars.py','environment.yml','pyproject.toml','AGENTS.md'):
        assert sha(repo/name)==pin,name
        verified.append(name)
assert len((repo/'CURRENT_STATE.md').read_text().splitlines())<60
assert subprocess.check_output(['git','show','HEAD:moon_to_mars.py'],cwd=repo)==(repo/'moon_to_mars.py').read_bytes()
write(root/'verification'/'final-document-checks.json',{'local_file_links_checked':links,'json_files_parsed':len(jsons),
      'tested_runtime_test_config_rules_unchanged':len(verified),'current_state_lines':len((repo/'CURRENT_STATE.md').read_text().splitlines()),
      'moon_to_mars_unchanged':True,'native_dispatch':False,'new_runtime_tests':False})
for source in (Path('/private/tmp/e43-create-qualification.py'),Path('/private/tmp/e43-package-qualification.py'),Path('/private/tmp/e43-finalize-docs.py'),Path(__file__)):
    dest=root/'verification'/source.name
    with dest.open('xb') as stream:stream.write(source.read_bytes())
print(json.dumps({'links':links,'jsons':len(jsons),'tested_files':len(verified)},sort_keys=True))
