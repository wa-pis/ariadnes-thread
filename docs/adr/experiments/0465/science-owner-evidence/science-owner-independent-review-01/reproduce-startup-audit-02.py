"""Read-only injected reproduction of superseded409cb startup audit finding."""
from pathlib import Path
from importlib.abc import MetaPathFinder
import hashlib,importlib.util,json,sys
OUT=Path(__file__).resolve().parent;REPO=Path('/Users/agrudin/dev/my/ariadna')
blocked={'numpy','scipy','tudatpy','spiceypy'}
class Guard(MetaPathFinder):
 def find_spec(self,name,path=None,target=None):
  if name.split('.')[0] in blocked:raise AssertionError('no-science review forbids '+name)
sys.meta_path.insert(0,Guard());sys.path[:0]=[str(REPO/'src'),str(REPO/'tests')]
import pytest
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
science=load(OUT/'e47_science_owner.py','review_science409cb');science.REPO=REPO;science.HELPER=REPO/'src/space_nav/research_e47/one_shot.py'
tests=load(OUT/'test_e47_science_owner.py','review_tests409cb');tests.REPO=REPO
mp=pytest.MonkeyPatch()
def forbidden(*args,**kwargs):raise AssertionError('review attempted OS control')
mp.setattr(science.os,'kill',forbidden)
for name in ('Popen','run','call'):mp.setattr(science.helpers().subprocess,name,forbidden)
manufactured=OUT/'manufactured-startup-cancel-02';manufactured.mkdir()
path,intent=tests.artificial.__wrapped__(science,manufactured,mp)
tests.test_bound_startup_cancel_prevents_kick_and_cleans_idle_jobs(science,(path,intent),mp,'power')
completion=science.read(path.parent/'owner-completion.json')
assert completion['cancelled'] and not completion['worker_started'] and not completion['success']
assert completion['cleanup']['print_after']==completion['power_cleanup']['print_after']==113
try:science.audit(path,science.filepin(path)['sha256'])
except FileNotFoundError as e:
 assert e.filename==str(path.parent/'work-bootstrap.process.json')
 failure={'type':type(e).__name__,'missing':e.filename}
else:raise AssertionError('expected superseded startup audit finding not reproduced')
mp.undo()
assert not any(k.split('.')[0] in blocked for k in sys.modules)
result={'schema':'ariadna-science-owner-independent-startup-audit-reproduction-v1','reproduced':True,'candidate_source_sha256':hashlib.sha256((OUT/'e47_science_owner.py').read_bytes()).hexdigest(),'candidate_tests_sha256':hashlib.sha256((OUT/'test_e47_science_owner.py').read_bytes()).hexdigest(),'scope':'explicitly manufactured injected no-launch startup cancellation; source snapshot REPO rebound to real checkout; no genuine authority','arrival':'power','worker_started':completion['worker_started'],'cancelled':completion['cancelled'],'success':completion['success'],'cleanup_absent':True,'audit_failure':failure,'OS_commands':0,'signals':0,'launches':0,'physical_integrations':0,'claims_consumed':0,'scientific_imports':[],'finding_status':'author confirmed and fixing;409cb superseded'}
with (OUT/'startup-audit-reproduction-02.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps(result,sort_keys=True))
