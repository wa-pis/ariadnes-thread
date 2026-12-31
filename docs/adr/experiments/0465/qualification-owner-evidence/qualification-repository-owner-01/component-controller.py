"""Manually invoked, finite artificial qualification; cleans every transient job."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import signal
import subprocess
import sys
import time
sys.dont_write_bytecode=True
sys.path.insert(0,'/Users/agrudin/dev/my/ariadna/src')
from space_nav.research_e47.one_shot import SCHEMA,owner,encode,publish,digest
import space_nav.research_e47.one_shot as maintained_helper
BASE=Path('/Users/agrudin/ariadna/e47-implementation-20261229/lifecycle')
INTENT=json.loads(Path(sys.argv[2]).read_bytes())
NATIVE_OWNER=owner.identity(os.getppid())
assert owner.file_sha256(Path(sys.argv[2]))==sys.argv[3] and NATIVE_OWNER['executable']==INTENT['pins']['native_binary']['path']
import ctypes
_responsible=ctypes.CDLL(None).responsibility_get_pid_responsible_for_pid
_responsible.argtypes=[ctypes.c_int];_responsible.restype=ctypes.c_int
assert _responsible(NATIVE_OWNER['pid'])==NATIVE_OWNER['pid'] and _responsible(os.getpid())==NATIVE_OWNER['pid']
PYTHON=Path(sys.executable).resolve()
RUN=Path(INTENT['output'])/'run'; RUN.mkdir()
JOBS=[]; CLIENTS=[]; EVENTS=[]

def command(argv):
    begin=time.time_ns(); child=subprocess.Popen(list(map(str,argv)),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    registration=None
    if list(map(str,argv))[:2] in [['/bin/launchctl','bootstrap'],['/bin/launchctl','kickstart']]:
        registration={'identity':owner.identity(child.pid),'responsible_pid':int(_responsible(child.pid))}
        assert registration['responsible_pid']==NATIVE_OWNER['pid'] and registration['identity']['coalitions']==NATIVE_OWNER['coalitions']
    stdout,stderr=child.communicate();p=subprocess.CompletedProcess(list(map(str,argv)),child.returncode,stdout,stderr)
    EVENTS.append({'argv':list(map(str,argv)),'returncode':p.returncode,'stdout':p.stdout.decode(errors='replace'),'stderr':p.stderr.decode(errors='replace'),'time_ns':begin,'registration':registration})
    (RUN/'operations.json').write_bytes(encode({'operations':EVENTS}))
    return p

def wait(predicate,why,seconds=15):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=predicate()
        if value:return value
        time.sleep(.05)
    raise TimeoutError(why)

def read(path):return json.loads(Path(path).read_bytes())
def alive(pid):
    try: return owner.identity(pid)
    except (OSError,ValueError):return None

def newjob(name,registry,authority,app=False):
    out=RUN/name; out.mkdir()
    label='org.ariadna.e47.repositorycore01.'+name
    plan={'schema':SCHEMA,'label':label,'uid':os.getuid(),'argv':[str(PYTHON),'-IB',str(BASE/'artificial_worker.py'),str(out),str(registry),authority],'cwd':str(BASE),'output':str(out),'qualification_sha256':'0'*64,'proposal_sha256':'0'*64,'interactive_app_identity':NATIVE_OWNER}
    path=out/'plan.json'; publish(path,plan)
    config=owner.plist(plan,Path(maintained_helper.__file__),path)
    (out/'job.plist').write_bytes(plistlib.dumps(config,sort_keys=True))
    target='gui/'+str(os.getuid())+'/'+label; JOBS.append(target)
    p=command(['/bin/launchctl','bootstrap','gui/'+str(os.getuid()),out/'job.plist'])
    assert p.returncode==0,p.stderr
    initial=command(['/bin/launchctl','print',target]); assert initial.returncode==0
    publish(out/'loaded-idle.json',{'print':initial.stdout.decode(),'worker_started':(out/'observer-start.json').exists()})
    assert not (out/'observer-start.json').exists(),'RunAtLoad unexpectedly started observer'
    if not app:
        p=command(['/bin/launchctl','kickstart','-p',target]); assert p.returncode==0,p.stderr
    return out,target

def client(out,target):
    before=set(out.glob('client-*.ready'))
    p=command(['/usr/bin/open','-n',BASE/'ArtificialClient.app','--args',out,target]); assert p.returncode==0
    path=wait(lambda:next(iter(set(out.glob('client-*.ready'))-before),None),'artificial client ready')
    pid=int(path.read_text()); CLIENTS.append((out,pid))
    return owner.identity(pid)

def quitclient(out,identity):
    (out/('client-'+str(identity['pid'])+'.quit')).touch()
    wait(lambda:(out/('client-'+str(identity['pid'])+'.terminating')).exists(),'client normal quit')
    wait(lambda:not alive(identity['pid']),'client exited')

def lease_free(registry):
    with (registry/'active.lock').open('a+b') as stream:
        try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return False
        fcntl.flock(stream,fcntl.LOCK_UN); return True

def ready(out):return wait(lambda:read(out/'worker-ready.json') if (out/'worker-ready.json').exists() else None,'worker ready')['identity']
def exited(out):return wait(lambda:read(out/'observer-exit.json') if (out/'observer-exit.json').exists() else None,'observer exit')
def complete(out):
    (out/'finish').touch(); receipt=exited(out); assert receipt['returncode']==0; return receipt

result={'schema':'ariadna-manual-one-shot-lifecycle-proof-v1','synthetic':True,'cases':[],'owner_sha256_before':digest(owner.__file__),'helper_sha256_before':digest(maintained_helper.__file__),'interactive_app_identity':NATIVE_OWNER}
try:
    result['driver_identity']=owner.identity(os.getpid())
    reg=RUN/'shared-synthetic-registry'
    out,target=newjob('app-quit-relaunch',reg,'authority-A',app=True)
    first=client(out,target); worker=ready(out); observer=read(out/'observer-start.json')['identity']
    assert observer['ppid']==1 and worker['ppid']==observer['pid']
    assert observer['coalitions']==worker['coalitions']
    assert all(a!=b for a,b in zip(first['coalitions'],observer['coalitions']))
    assert all(a!=b for a,b in zip(result['driver_identity']['coalitions'],observer['coalitions']))
    count0=len(list(out.glob('heartbeat-*.json')))
    quitclient(out,first)
    wait(lambda:len(list(out.glob('heartbeat-*.json')))>count0+2,'worker survives app quit')
    assert owner.identity(worker['pid'])==worker and owner.identity(observer['pid'])==observer
    publish(out/('survival-%d.json'%len(list(out.glob('survival-*.json')))),{'worker':owner.identity(worker['pid']),'observer':owner.identity(observer['pid']),'time_ns':time.time_ns(),'heartbeats':len(list(out.glob('heartbeat-*.json')))})
    second=client(out,'-'); assert second['pid']!=first['pid']
    count1=len(list(out.glob('heartbeat-*.json')))
    wait(lambda:len(list(out.glob('heartbeat-*.json')))>count1+2,'worker survives app relaunch')
    assert owner.identity(worker['pid'])==worker and owner.identity(observer['pid'])==observer
    publish(out/('survival-%d.json'%len(list(out.glob('survival-*.json')))),{'worker':owner.identity(worker['pid']),'observer':owner.identity(observer['pid']),'time_ns':time.time_ns(),'heartbeats':len(list(out.glob('heartbeat-*.json')))})
    quitclient(out,second)
    dup,duptarget=newjob('duplicate-active',reg,'authority-B')
    d=exited(dup); assert d['returncode']==41 and read(dup/'worker-refusal.json')['reason']=='active-lease'
    assert not (reg/'authority-B.claim').exists()
    end=complete(out); assert lease_free(reg)
    result['cases'].append({'name':'app-quit-relaunch','first_client':first,'second_client':second,'observer':observer,'worker':worker,'heartbeats_before_quit':count0,'heartbeats_at_relaunch':count1,'receipt':end,'passed':True})
    result['cases'].append({'name':'duplicate-active','receipt':d,'passed':True})
    dup,duptarget=newjob('duplicate-consumed',reg,'authority-A')
    d=exited(dup); assert d['returncode']==42 and read(dup/'worker-refusal.json')['reason']=='consumed-authority'
    result['cases'].append({'name':'duplicate-consumed','receipt':d,'passed':True})
    for name in ('explicit-cancel','worker-death','observer-death'):
        reg=RUN/(name+'-synthetic-registry'); out,target=newjob(name,reg,'authority-'+name)
        worker=ready(out); observer=read(out/'observer-start.json')['identity']
        before=digest(reg/('authority-'+name+'.claim'))
        if name in ('worker-death','observer-death'):
            publish(out/'kill-request.json',{'pid':worker['pid'] if name=='worker-death' else observer['pid'],'signal':int(signal.SIGKILL),'time_ns':time.time_ns()})
        if name=='explicit-cancel':
            p=command(['/bin/launchctl','kill','SIGTERM',target]); assert p.returncode==0
            receipt=exited(out); assert receipt['returncode']==-signal.SIGTERM
            assert (out/'cancel-request.json').exists()
        elif name=='worker-death':
            assert owner.identity(worker['pid'])==worker
            os.kill(worker['pid'],signal.SIGKILL)
            receipt=exited(out); assert receipt['returncode']==-signal.SIGKILL
        else:
            p=command(['/bin/launchctl','kill','SIGKILL',target]); assert p.returncode==0
            wait(lambda:not alive(observer['pid']),'observer killed')
            wait(lambda:not alive(worker['pid']),'launchd group cleanup killed worker')
            assert not (out/'observer-exit.json').exists()
            receipt={'observer_exit_receipt_present':False,'reason':'observer-killed','no_success_claim':True}
        wait(lambda:lease_free(reg),'kernel lease released')
        assert digest(reg/('authority-'+name+'.claim'))==before
        assert not (out/'worker-complete.json').exists()
        status=command(['/bin/launchctl','print',target]); time.sleep(.2)
        assert not alive(observer['pid']),'observer automatically restarted'
        result['cases'].append({'name':name,'worker':worker,'observer':observer,'receipt':receipt,'claim_sha256':before,'lease_released':True,'status_after':status.stdout.decode(),'passed':True})
    result['passed']=True
except BaseException as exc:
    result['passed']=False; result['failure']={'type':type(exc).__name__,'message':str(exc)}
    raise
finally:
    cleanup=[]
    for out,pid in CLIENTS:
        if alive(pid):
            (out/('client-'+str(pid)+'.quit')).touch()
            try:wait(lambda:not alive(pid),'cleanup client',5)
            except TimeoutError:os.kill(pid,signal.SIGTERM)
    for target in reversed(JOBS):
        bootout=command(['/bin/launchctl','bootout',target])
        wait(lambda:command(['/bin/launchctl','print',target]).returncode!=0,'job removed',5)
        cleanup.append({'target':target,'bootout_returncode':bootout.returncode,'absent':True})
    result['cleanup']=cleanup
    result['helper']={'path':str(Path(maintained_helper.__file__)),'sha256':digest(Path(maintained_helper.__file__))}
    result['owner_source']={'path':str(Path(owner.__file__)),'sha256':digest(owner.__file__)}
    result['runtime']=owner.runtime()
    result['sources_unchanged']=(digest(owner.__file__)==result['owner_sha256_before'] and digest(maintained_helper.__file__)==result['helper_sha256_before'])
    result['interactive_app_unchanged']=(owner.identity(NATIVE_OWNER['pid'])==result['interactive_app_identity'])
    if not result['sources_unchanged'] or not result['interactive_app_unchanged']:result['passed']=False
    publish(RUN/'proof.json',result)
    print(json.dumps({'passed':result.get('passed'),'cases':len(result['cases']),'output':str(RUN),'failure':result.get('failure')},sort_keys=True))
