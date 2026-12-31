"""Finite artificial diagnostics of the exact science controller; no science/full."""
from pathlib import Path
import datetime
import importlib.util
import json
import os
import plistlib
import re
import subprocess
import sys
import time

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
CONTROLLER=Path('/Users/agrudin/dev/my/ariadna/scripts/e47_science_owner.py')
INSTALL=PARENT_INSTALL=Path('/Users/agrudin/ariadna/e47-implementation-20261229/qualification-owner-installation-01')
spec=importlib.util.spec_from_file_location('production_lifecycle',CONTROLLER)
L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
P=ROOT.parent
REQUESTER=P/'qualification-lifecycle-recovery-proof-01/Requester.app'
PYTHON=str(Path(sys.executable).resolve())
WORKER=P/'lifecycle/artificial_worker.py'

def command(out,name,argv):return L.helpers().command(out,name,argv)
def wait(predicate,message,seconds=20):return L.helpers().wait(predicate,message,seconds)
def birth_probe(expected):
    try:observed=L.identity(expected['pid'])
    except (ValueError,OSError):observed=None
    return {'expected':expected,'observed':observed,'same_birth_alive':observed is not None and observed['birth']==expected['birth'],'time_ns':time.time_ns()}

def birth_alive(expected):return birth_probe(expected)['same_birth_alive']

def finish_app(directory,expected):
    if L.same(expected):
        if not (directory/'quit').exists():(directory/'quit').touch()
        wait(lambda:not L.same(expected),'synthetic requester normal exit',8)

def case(name,suffix):
    out=ROOT/('diagnostic-'+name+'-'+suffix);out.mkdir()
    client=out/'requester';client.mkdir()
    began=time.time_ns();requester=None;control=None;identities=None
    result={'case':name,'scope':'finite artificial reusable-wrapper diagnostic only'}
    try:
        assert command(out,'open-requester',['/usr/bin/open','-n',str(REQUESTER),'--args',str(client)])[0]==0
        ready=wait(lambda:L.read(client/'origin-ready.json') if (client/'origin-ready.json').exists() else None,'requester ready')
        requester=L.identity(ready['pid'])
        assert ready['responsible_pid']==requester['pid']
        run=out/'run';label='org.ariadna.e47.scienceproof.'+name.replace('_','')+suffix
        freeze=['--mode','artificial','--installation',str(INSTALL),'--output',str(run),'--label',label,'--requester-pid',str(requester['pid'])]
        assert command(out,'freeze',[PYTHON,'-IB',str(CONTROLLER),'freeze',*freeze])[0]==0
        intent=L.filepin(run/'intent.json');result['intent']=intent
        assert command(out,'launch',[PYTHON,'-IB',str(CONTROLLER),'launch',intent['path'],intent['sha256']])[0]==0
        release=wait(lambda:L.read(run/'work-release.json') if (run/'work-release.json').exists() else None,'production release',25)
        live=L.read(run/'live-admission.json');identities={'native_owner':live['native_owner'],'controller':live['controller'],**release['known']}
        wait(lambda:(run/'worker-admission.json').exists() and len(list(run.glob('heartbeat-*.json')))>=2,'artificial worker admission/progress',20)
        if name=='boundary':
            control=out/'control';control.mkdir()
            plan={'schema':L.owner.PLAN,'label':label+'.control','uid':os.getuid(),
                'argv':[PYTHON,'-IB',str(WORKER),str(control),str(out/'control-synthetic-registry'),'synthetic-only'],
                'cwd':str(ROOT),'output':str(control),'qualification_sha256':'0'*64,'proposal_sha256':'0'*64,
                'interactive_app_identity':requester}
            L.put(control/'plan.json',plan)
            with (control/'job.plist').open('xb') as h:h.write(plistlib.dumps(L.owner.plist(plan,L.HELPER,control/'plan.json')))
            target='gui/'+str(os.getuid())+'/'+plan['label']
            commands=[{'argv':['/bin/launchctl','bootstrap','gui/'+str(os.getuid()),str(control/'job.plist')],'log':str(client/'control-bootstrap.log')},
                {'argv':['/bin/launchctl','kickstart',target],'log':str(client/'control-kickstart.log')}]
            L.put(client/'commands.json',commands);(client/'register').touch()
            wait(lambda:(control/'worker-ready.json').exists(),'requester control ready')
            control_observer=L.read(control/'observer-start.json')['identity']
            code,raw=command(out,'requester-asn',['/usr/bin/lsappinfo','find','pid='+str(requester['pid'])])
            asns=re.findall(rb'ASN:[0-9a-fxA-FX:\-]+',raw);assert code==0 and len(asns)==1
            asn=asns[0].decode()
            finish_app(client,requester)
            code,raw=command(out,'requester-retained-info',['/usr/bin/lsappinfo','info',asn])
            assert code==0 and b'org.ariadna.e47.recoveryproof04.requester' in raw
            assert command(out,'attribution-cleanup',['/usr/bin/lsappinfo','kill','-launchdjobs',asn])[0]==0
            wait(lambda:(control/'observer-exit.json').exists(),'actual attribution control cancellation')
            assert L.read(control/'observer-exit.json')['raw_wait_status']==15
            samples=[]
            for index in range(8):
                if index:time.sleep(5)
                frame=L.sample(Path(intent['path']),intent['sha256'])
                L.put(out/('sample-%02d.json'%index),frame);samples.append(L.filepin(out/('sample-%02d.json'%index)))
            result.update({'samples':samples,'cleanup_process':L.filepin(out/'attribution-cleanup.process.json'),
                'control':{'label':plan['label'],'target':target,'observer':control_observer,'exit_receipt':L.filepin(control/'observer-exit.json')}})
        else:
            assert command(out,'cancel',[PYTHON,'-IB',str(CONTROLLER),'cancel',intent['path'],intent['sha256']])[0]==0
        wait(lambda:(run/'owner-completion.json').exists(),'native owner terminal cleanup',25)
        wait(lambda:(run/'native-owner-terminal.json').exists() and not L.same(identities['native_owner']),'native owner normal exit',10)
        finish_app(client,requester)
        result['final_owner_same_identity_alive']=L.same(identities['native_owner'])
        assert command(out,'cold-completion-audit',[PYTHON,'-IB',str(CONTROLLER),'audit',intent['path'],intent['sha256']])[0]==0
        if name=='boundary':
            utc=datetime.timezone.utc
            start=datetime.datetime.fromtimestamp(began/1e9-1,utc).strftime('%Y-%m-%d %H:%M:%S+0000')
            end=datetime.datetime.now(utc).strftime('%Y-%m-%d %H:%M:%S+0000')
            predicate='process == "launchd" AND (eventMessage CONTAINS "'+label+'" OR subsystem CONTAINS "'+label+'" OR eventMessage CONTAINS "coalition='+str(requester['coalitions'][1])+'")'
            assert command(out,'bounded-os',['/usr/bin/log','show','--style','json','--info','--debug','--timezone','UTC','--start',start,'--end',end,'--predicate',predicate])[0]==0
            result['os_log']=L.filepin(out/'bounded-os.stdout')
        checked=L.audit(Path(intent['path']),intent['sha256'])
        assert checked['raw_wait_status']==(0 if name=='boundary' else 15) and checked['returncode']==(0 if name=='boundary' else -15)
        result['all_checks_true']=True
    finally:
        if control and (control/'worker-ready.json').exists():
            worker=L.read(control/'worker-ready.json')['identity']
            if L.same(worker):
                (control/'finish').touch();wait(lambda:not L.same(worker),'control worker cleanup',8)
            command(out,'control-final-print',['/bin/launchctl','print','gui/'+str(os.getuid())+'/'+L.read(control/'plan.json')['label']])
        if requester:finish_app(client,requester)
    result['artifacts']=[L.filepin(path) for path in sorted(out.rglob('*')) if path.is_file() and not path.name.startswith('heartbeat-')]
    result['implementation']=L.pins(INSTALL)
    L.put(out/'case.json',result)
    print(json.dumps({'case':name,'all_checks_true':result['all_checks_true'],'report':L.filepin(out/'case.json')},sort_keys=True),flush=True)
    return L.filepin(out/'case.json')

def custody():
    return {'sources':L.sources(),
        'permanent_claims':{str(path):L.filepin(path) for path in sorted(L.helpers().CLAIMS.rglob('*')) if path.is_file()},
        'implementation':L.pins(INSTALL)}

suffix=sys.argv[1]
before=custody();L.put(ROOT/('custody-before-'+suffix+'.json'),before)
boundary=case('boundary',suffix)
cancel=case('explicit_cancel',suffix)
evidence={'schema':L.EVIDENCE,'implementation':L.pins(INSTALL),
    'cases':{'boundary':boundary,'explicit_cancel':cancel},'scope':'Exact final science controller; same final native installation; artificial attribution/cancel/progress/power only; no scientific entry, Make, or campaign claims'}
path=ROOT/('diagnostic-evidence-'+suffix+'.json');L.put(path,evidence)
L.diagnostics(L.filepin(path),L.pins(INSTALL))
after=custody();L.put(ROOT/('custody-after-'+suffix+'.json'),after)
assert before==after, 'source184, permanent claims or final implementation changed during artificial diagnostics'
print(json.dumps({'evidence':L.filepin(path),'cold_replay':True,'custody_equal':True,'physical_integrations':0,'scientific_claims':0},sort_keys=True),flush=True)
