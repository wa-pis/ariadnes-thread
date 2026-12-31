"""Package only the fresh actual final-path component operands."""
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
REPO=Path('/Users/agrudin/dev/my/ariadna');sys.path.insert(0,str(REPO/'src'))
from space_nav.research_e47 import owner
W=Path(__file__).resolve().parent;P=W.parent
I=P/'qualification-owner-installation-01';B=P/'lifecycle';R=W/'component-core-01/run'
raw=owner.read(R/'proof.json');assert raw['passed'] and raw['sources_unchanged'] and raw['interactive_app_unchanged']
Q=W/'core-qualified-01';Q.mkdir()
def pin(path):return {'path':str(path),'sha256':owner.file_sha256(path)}
def put(path,value):
    with path.open('xb') as h:h.write(owner.encode(value))
common=[W/'component-controller.py',I/'ProductionOwner.m',I/'ProductionOwner.app/Contents/MacOS/ProductionOwner',I/'ProductionOwner.app/Contents/Info.plist',I/'ProductionOwner.app/Contents/_CodeSignature/CodeResources',W/'component-core-01/intent.json',B/'artificial_worker.py',B/'ArtificialClient.m',B/'ArtificialClient.app/Contents/MacOS/ArtificialClient',B/'ArtificialClient.app/Contents/Info.plist']
byname={case['name']:case for case in raw['cases']}
mapping={'app_quit_relaunch':['app-quit-relaunch'],'explicit_cancel':['explicit-cancel'],'worker_death':['worker-death'],'observer_death':['observer-death'],'duplicates':['duplicate-active','duplicate-consumed']}
cases={}
for name,folders in mapping.items():
    files=list(common)
    for folder in folders:
        files += [path for path in sorted((R/folder).rglob('*')) if path.is_file()]
        if folder.startswith('duplicate') or folder=='app-quit-relaunch':registry=R/'shared-synthetic-registry'
        else:registry=R/(folder+'-synthetic-registry')
        files += sorted(registry.glob('*.claim'))
    artifacts=[pin(path) for path in sorted(set(files))]
    facts=byname[folders[0]] if name!='duplicates' else {'active':byname['duplicate-active'],'consumed':byname['duplicate-consumed']}
    cleanup=[row for row in raw['cleanup'] if row['target'].split('.')[-1] in folders]
    report={'schema':'ariadna-manual-one-shot-lifecycle-case-v1','name':name,'artifacts':artifacts,'facts':facts,'cleanup':cleanup}
    path=Q/(name+'.json');put(path,report);cases[name]=pin(path)
put(Q/'launchd-template.json',owner.TEMPLATE);put(Q/'runtime.json',raw['runtime'])
proof={'schema':owner.PROOF,'reviewed':True,'review_note':'Delegated raw review and cold replay of fresh final repository installation. Final root review remains pending; no previous-path proof carried forward.','helper_descriptor':raw['helper'],'owner_sha256':raw['owner_source']['sha256'],'template_descriptor':pin(Q/'launchd-template.json'),'runtime_descriptor':pin(Q/'runtime.json'),'cases':cases,'cleanup':{'jobs':raw['cleanup'],'operations':pin(R/'operations.json')},'scope':{'artificial':True,'science':False,'no_restart':True,'no_schedule':True,'interactive_app_identity':raw['interactive_app_identity'],'interactive_app_executable_sha256':owner.file_sha256(I/'ProductionOwner.app/Contents/MacOS/ProductionOwner'),'app_quit_relaunch_target':'synthetic-launchservices-client'}}
put(Q/'proof.json',proof)
print(json.dumps({'proof':pin(Q/'proof.json')},sort_keys=True))
