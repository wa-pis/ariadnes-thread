from pathlib import Path
import hashlib,json,re,subprocess
repo=Path('/Users/agrudin/dev/my/ariadna')
base=repo/'docs/adr/experiments/0449'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes(),parse_constant=lambda value:(_ for _ in ()).throw(ValueError(value)))
manifest=read(base/'retention.json')
actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}-{'retention.json'}
assert actual==set(manifest['files'])
for name,value in manifest['files'].items():
    path=base/name;assert not path.is_symlink()
    assert sha(path)==value['sha256'] and path.stat().st_size==value['bytes'],name
assert sum((base/name).stat().st_size for name in actual)==manifest['bytes']==13504718
assert len(actual)==manifest['file_count']==39
q=read(repo/'docs/adr/experiments/0448-native-terminal-qualification.json')
assert sha(repo/'docs/adr/experiments/0448-native-terminal-qualification.json')=='8661907e2be42a7f32758950031bdb632f001299f07af66accc7d66a534712f4'
assert all(sha(repo/name)==pin for name,pin in q['inputs']['sources'].items())
snapshot=read(repo/'docs/adr/experiments/0448-qualification/verification/snapshot-final.json')
tested={name:pin for name,pin in snapshot['files'].items() if name.startswith(('src/','tests/')) or name in ('moon_to_mars.py','AGENTS.md','environment.yml','pyproject.toml')}
assert all(sha(repo/name)==pin for name,pin in tested.items())
assert subprocess.check_output(['git','show','HEAD:moon_to_mars.py'],cwd=repo)==(repo/'moon_to_mars.py').read_bytes()
docs=['CURRENT_STATE.md','docs/adr/0448-design-native-terminal-time-roundtrip.md','docs/adr/0449-retain-native-terminal-time-roundtrip.md','docs/adr/README.md',
      'openspec/ROADMAP.md','openspec/changes/refine-physical-trajectory/tasks.md','openspec/changes/refine-physical-trajectory/design.md','openspec/changes/refine-physical-trajectory/proposal.md']
links=0
for name in docs:
    p=repo/name
    for raw in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',p.read_text()):
        target=raw.strip('<>').split('#')[0]
        if not target or '://' in target or target.startswith(('mailto:','app:')):continue
        assert (p.parent/target).resolve().exists(),(name,target)
        links+=1
jsons=[p for p in base.rglob('*.json')]+[repo/'docs/adr/experiments/0449-native-terminal-outcome.json']
for path in jsons:read(path)
assert len((repo/'CURRENT_STATE.md').read_text().splitlines())<60
assert Path('/private/tmp/e43-result-strict.stdout').read_text()=="Change 'refine-physical-trajectory' is valid\n"
assert not Path('/private/tmp/e43-result-strict.stderr').read_bytes()
diff=subprocess.run(['git','diff','--check'],cwd=repo,text=True,capture_output=True)
assert diff.returncode==0 and not diff.stdout and not diff.stderr
dest=repo/'docs/adr/experiments/0449-verification';dest.mkdir()
for source in (Path('/private/tmp/e43-result-strict.stdout'),Path('/private/tmp/e43-result-strict.stderr'),Path('/private/tmp/e43-update-result-docs.py'),Path(__file__)):
    with (dest/source.name).open('xb') as stream:stream.write(source.read_bytes())
value={'schema':'ariadna-e43-result-document-checks-v1','retention_files':len(actual),'retention_bytes':manifest['bytes'],
       'json_files_parsed':len(jsons),'local_file_links_checked':links,'qualified_runtime_sources_unchanged':len(q['inputs']['sources']),
       'tested_runtime_test_rules_config_files_unchanged':len(tested),'current_state_lines':len((repo/'CURRENT_STATE.md').read_text().splitlines()),
       'strict_openspec_passed':True,'diff_check_passed':True,'runtime_tests_repeated':False,'native_or_audit_repeated':False,
       'outcome_sha256':sha(repo/'docs/adr/experiments/0449-native-terminal-outcome.json')}
with (dest/'checks.json').open('x') as stream:json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
print(json.dumps(value,sort_keys=True))
