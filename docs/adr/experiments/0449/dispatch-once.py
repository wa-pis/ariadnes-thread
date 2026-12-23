"""Resource-accounted invocation of the qualified maintained E43 entry."""
import datetime,json,os,signal,subprocess,sys,time
from pathlib import Path
parent=Path(__file__).resolve().parent
repo=Path('/Users/agrudin/dev/my/ariadna')
python='/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python'
head='32c1d17e474ff6bd83830e2828f4ffd509510036'
pin='8661907e2be42a7f32758950031bdb632f001299f07af66accc7d66a534712f4'
mode=sys.argv[1]
assert mode in ('preflight','run')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()==head
assert subprocess.check_output(['git','rev-parse','origin/dev'],cwd=repo,text=True).strip()==head
assert not subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=all'],cwd=repo)
if mode=='run':
    preflight=json.loads((parent/'preflight.json').read_bytes())
    assert preflight['head']==head and preflight['qualification_sha256']==pin
    assert json.loads((parent/'preflight-invocation.json').read_bytes())['exit_code']==0
command=[python,'-IB','-m','space_nav.research_native_epoch',mode,
         str(parent/('preflight.json' if mode=='preflight' else 'run')),str(repo),
         str(repo/'docs/adr/experiments/0448-native-terminal-qualification.json'),pin,'--terminal']
started=datetime.datetime.now(datetime.timezone.utc).isoformat()
with (parent/(mode+'-dispatch.claim')).open('x') as stream:
    json.dump({'started_utc':started,'command':command,'retry':False,'qualified_remote_verified_head':head},stream,indent=2);stream.write('\n')
wall=time.monotonic()
interruption=None
with (parent/(mode+'.stdout')).open('xb') as stdout,(parent/(mode+'.stderr')).open('xb') as stderr:
    child=subprocess.Popen(command,cwd=repo,stdout=stdout,stderr=stderr,start_new_session=True)
    try:
        _,status,usage=os.wait4(child.pid,0)
    except BaseException as fault:
        interruption={'type':type(fault).__name__,'message':str(fault)}
        os.killpg(child.pid,signal.SIGINT)
        _,status,usage=os.wait4(child.pid,0)
    child.returncode=os.waitstatus_to_exitcode(status)
value={'command':command,'cwd':str(repo),'started_utc':started,
       'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
       'exit_code':child.returncode,'elapsed_s':time.monotonic()-wall,
       'child_user_cpu_s':usage.ru_utime,'child_system_cpu_s':usage.ru_stime,
       'maximum_child_resident_set_size_darwin_bytes':usage.ru_maxrss,
       'ephemeris_query_count':None,'ephemeris_query_count_status':'not instrumented; arc count is not query count',
       'automatic_retry':False,'interruption':interruption}
with (parent/(mode+'-invocation.json')).open('x') as stream:
    json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
print(json.dumps(value,sort_keys=True),flush=True)
raise SystemExit(child.returncode)
