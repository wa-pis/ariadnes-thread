from pathlib import Path
import hashlib,json,sys
from importlib.abc import MetaPathFinder
attempts=[]
class Forbid(MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy'):
            attempts.append(fullname)
            raise AssertionError('cold audit imported '+fullname)
sys.meta_path.insert(0,Forbid())
r=Path('/Users/agrudin/dev/my/ariadna');o=Path('/private/tmp/ariadna-e43-qualification-z8gk3qg5')
def read_pin(path,pin):
    raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==pin
    return json.loads(raw)
frozen=read_pin(r/'docs/adr/experiments/0448-native-control-inputs-v2.json','561e9e151c1a1d49e5f56b6248545abc42f2ea1f1adc97b9eaf1cb11b85f792e')
design=read_pin(r/'docs/adr/experiments/0448-terminal-time-design.json','ec68455a424f970768b2a9cc07c361f8b9490f59f0ae1a799b9e16d50726729a')
pins=design['installed_source_binary_sha256']|{'lib/python3.12/site-packages/tudatpy/dynamics/propagation_setup/integrator/expose_integrator.cpp':'325bb3952d05c144fe88277b61efe3d93a04e8f123eead99d98c630c44d7dcf6'}|frozen['qualification_backend']['source_sha256']
for p,h in pins.items(): assert hashlib.sha256((Path(sys.prefix)/p).read_bytes()).hexdigest()==h
path=next((o/'controlled-v2-tmp').rglob('bridge-qualification.json'));raw=path.read_bytes()
from space_nav.research_native_epoch.terminal_audit import audit_bridge_qualification
report=audit_bridge_qualification(json.loads(raw),expected_inputs_sha256='561e9e151c1a1d49e5f56b6248545abc42f2ea1f1adc97b9eaf1cb11b85f792e',expected_installed_sha256=pins,expected_inputs=frozen)
assert report['artifact_valid'] and report['qualified'] and len(report['controls'])==27,report
loaded=[k for k in sys.modules if k.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy')]
assert not attempts and not loaded
value={'report':report,'raw_qualification_sha256':hashlib.sha256(raw).hexdigest(),'forbidden_import_attempts':attempts,'forbidden_loaded':loaded,'retained_mission_dispatch':False}
with (o/'cold-controlled-v2-audit.json').open('x') as stream: json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
