from pathlib import Path
import hashlib,json,sys
from importlib.abc import MetaPathFinder
attempts=[]
class Cold(MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy'):
            attempts.append(fullname)
            raise AssertionError('qualification imported '+fullname)
sys.meta_path.insert(0,Cold())
from space_nav.research_native_epoch.__main__ import inventory,receipt,TERMINAL_SCHEMA,TERMINAL_FLAGS
from space_nav.research_native_epoch.workflow import NativeBoundary
from space_nav.research_e31.tnw_refusal_contract import encode
repo=Path('/Users/agrudin/dev/my/ariadna')
out=Path('/private/tmp/ariadna-e43-qualification-z8gk3qg5')
dest=repo/'docs/adr/experiments/0448-qualification'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_bytes())
def exclusive(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream: stream.write(raw)
for name in ('final-ruff.stdout','final-ruff.stderr','final-strict.stdout','final-strict.stderr'):
    exclusive(dest/'verification'/name,(out/name).read_bytes())
assert (out/'final-ruff.stdout').read_text()=='All checks passed!\n'
assert (out/'final-strict.stdout').read_text()=="Change 'refine-physical-trajectory' is valid\n"
for name in ('final-ruff.stderr','final-strict.stderr'): assert (out/name).stat().st_size==0
full=read(out/'full-complete.json'); assert full['complete'] and full['checkout_identical']
baseline=read(out/'snapshot-final.json')
for name,pin in baseline['files'].items():
    if name.startswith(('src/','tests/')) or name in ('moon_to_mars.py','environment.yml','pyproject.toml','AGENTS.md'):
        assert sha(repo/name)==pin,name
boundary=NativeBoundary(); bundle=boundary.saved_terminal(repo)
actual=inventory(repo,boundary,bundle,terminal=True)
assert actual==read(out/'static-v2-inventory.json')
bridge_path=next(p for p in (out/'live-tmp').rglob('bridge-qualification.json') if not any(x.is_symlink() for x in p.parents))
bridge=read(bridge_path)
cold=read(out/'cold-full-v2-audit.json')
assert cold['report']['qualified'] is True and cold['report']['artifact_valid'] is True
assert cold['forbidden_import_attempts']==[] and cold['forbidden_loaded']==[]
assert cold['raw_qualification_sha256']==sha(bridge_path)
portable=read(out/'portable-result.json');live=read(out/'live-result.json')
assert all(x['exit_code']==0 and x['checkout_identical'] and x['interruption'] is None for x in (portable,live))
assert '11241 passed, 42 skipped, 530 deselected' in (out/'portable.stdout').read_text()
assert '530 passed, 11283 deselected' in (out/'live.stdout').read_text()
refs=[dest/'verification'/name for name in ('snapshot-before-portable.json','snapshot-after-portable.json','snapshot-after-live.json','snapshot-final.json','portable-result.json','live-result.json','portable.stdout','live.stdout','full-complete.json','cold-full-v2-audit.json','final-ruff.stdout','final-strict.stdout')]
value={'schema':TERMINAL_SCHEMA,**actual,**dict.fromkeys(TERMINAL_FLAGS,True),
       'retained_executed':False,'terminal_bridge':bridge,
       'verification':{'base_head':baseline['head'],'checkout_frozen':True,'nonignored_files':3486,
                       'portable':{'passed':11241,'historical_skipped':42,'deselected':530,**portable},
                       'live':{'passed':530,'skipped':0,'deselected':11283,**live},
                       'focused_final_passed':155,
                       'controlled_runs':{'custom_state_attempted':1,'custom_state_returned':0,'custom_state_completed_ode':0,
                                          'supported_focused_simulator_attempted':9,'supported_focused_simulator_returned':9,
                                          'supported_full_live_simulator_attempted':9,'supported_full_live_simulator_returned':9,
                                          'successful_simulator_total':18,'retained_mission_attempted':0},
                       'evidence_sha256':{p.relative_to(repo).as_posix():sha(p) for p in refs},
                       'identity_bridge':'conditional-lossless-saved-domain','direct_internal_observation':False,
                       'native_query_count':'unavailable; source reachability is not runtime telemetry'}}
raw=encode(value);pin=hashlib.sha256(raw).hexdigest()
assert receipt(raw,pin,actual,terminal=True)==value
path=repo/'docs/adr/experiments/0448-native-terminal-qualification.json'
exclusive(path,raw)
loaded=[name for name in sys.modules if name.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy')]
assert not loaded and not attempts
proof={'schema':'ariadna-e43-actual-cold-receipt-admission-v1','qualified':True,'receipt_sha256':pin,
       'runtime_sources':len(actual['inputs']['sources']),'installed_pins':len(actual['terminal_installed_sha256']),
       'raw_bridge_sha256':sha(bridge_path),'controls':len(cold['report']['controls']),
       'forbidden_import_attempts':attempts,'forbidden_loaded':loaded,'retained_mission_dispatched':False}
exclusive(dest/'verification'/'actual-receipt-admission.json',encode(proof))
print(json.dumps(proof,sort_keys=True))
