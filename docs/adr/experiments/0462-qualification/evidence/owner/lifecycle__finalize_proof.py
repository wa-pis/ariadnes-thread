"""Package immutable raw artificial lifecycle evidence for common static audit."""
import json
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,'/Users/agrudin/dev/my/ariadna/src')
from space_nav.research_e47 import owner,one_shot
BASE=Path(__file__).parent; RUN=BASE/('run-'+sys.argv[1]); OUT=BASE/('qualified-'+sys.argv[1]); OUT.mkdir()
raw=owner.read(RUN/'proof.json')
assert raw['passed'] and raw['sources_unchanged'] and raw['interactive_app_unchanged']
assert raw['owner_sha256_before']==owner.file_sha256(Path(owner.__file__))
assert raw['helper_sha256_before']==owner.file_sha256(Path(one_shot.__file__))

def descriptor(path):return {'path':str(path),'sha256':owner.file_sha256(path)}
def save(path,value):one_shot.publish(path,value);return descriptor(path)
byname={r['name']:r for r in raw['cases']}; cases={}
for name,names in {'app_quit_relaunch':['app-quit-relaunch'],'explicit_cancel':['explicit-cancel'],'worker_death':['worker-death'],'observer_death':['observer-death'],'duplicates':['duplicate-active','duplicate-consumed']}.items():
    artifacts=[descriptor(p) for p in [BASE/'qualify.py',BASE/'artificial_worker.py',BASE/'ArtificialClient.m',BASE/'ArtificialClient.app/Contents/MacOS/ArtificialClient',BASE/'ArtificialClient.app/Contents/Info.plist',BASE/'primary-documentation.json',BASE/'local-documentation.json',BASE/'apple-proc_info_private.h',BASE/'libproc.h',BASE/'proc_info.h',BASE/'launchctl.1',BASE/'launchd.plist.5']]
    for oldname in names:
        artifacts += [descriptor(p) for p in sorted((RUN/oldname).rglob('*')) if p.is_file()]
    registries=[p for p in sorted(RUN.glob('*synthetic-registry/*.claim')) if any(str(p.parent) in json.dumps(owner.read(RUN/oldname/'plan.json')) for oldname in names)]
    artifacts += [descriptor(p) for p in registries]
    facts=byname[names[0]] if name!='duplicates' else {'active':byname['duplicate-active'],'consumed':byname['duplicate-consumed']}
    report={'schema':'ariadna-manual-one-shot-lifecycle-case-v1','name':name,'facts':facts,'artifacts':artifacts,'cleanup':[r for r in raw['cleanup'] if any(r['target'].endswith('.'+oldname) for oldname in names)]}
    cases[name]=save(OUT/(name+'.json'),report)
helper=descriptor(Path(one_shot.__file__))
template=save(OUT/'launchd-template.json',owner.TEMPLATE)
runtime=save(OUT/'runtime.json',raw['runtime'])
proof={'schema':owner.PROOF,'helper_descriptor':helper,'template_descriptor':template,'runtime_descriptor':runtime,'owner_sha256':raw['owner_sha256_before'],'cases':cases,'cleanup':{'jobs':raw['cleanup'],'operations':descriptor(RUN/'operations.json')},'scope':{'artificial':True,'science':False,'no_restart':True,'no_schedule':True,'interactive_app_identity':raw['interactive_app_identity'],'interactive_app_executable_sha256':owner.file_sha256(Path(raw['interactive_app_identity']['executable'])),'app_quit_relaunch_target':'synthetic-launchservices-client'},'reviewed':True}
save(OUT/'proof.json',proof)
print(json.dumps(descriptor(OUT/'proof.json'),sort_keys=True))
