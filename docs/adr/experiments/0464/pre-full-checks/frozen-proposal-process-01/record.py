from pathlib import Path
import hashlib,json,os,subprocess,time,sys
root=Path(__file__).resolve().parent
repo=Path('/Users/agrudin/dev/my/ariadna')
python='/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
command=['/usr/bin/caffeinate','-i',python,'-IB','/Users/agrudin/ariadna/e47-implementation-20261229/scoped-successor-preparation-01/revision-04/verify-frozen-proposal.py',str(root.parent/'actual-seed-assembly-02'),str(root.parent/'cold-scoped-proposal-01/proposal/proposal.json'),str(root.parent/'frozen-proposal-verification-01')]
def write(name,value):
    with (root/name).open('x') as stream:json.dump(value,stream,sort_keys=True,indent=2,allow_nan=False);stream.write('\n')
start=time.monotonic(); write('started.json',{'schema':'ariadna-recorded-process-start-v1','argv':command,'unix_s':time.time(),'recorder_pid':os.getpid(),'recorder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
with (root/'stdout').open('xb') as out,(root/'stderr').open('xb') as err:
    child=subprocess.Popen(command,cwd=repo,stdout=out,stderr=err,env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','VECLIB_MAXIMUM_THREADS':'1','MKL_NUM_THREADS':'1'})
    write('spawn.json',{'argv':command,'pid':child.pid})
    _,status,usage=os.wait4(child.pid,0);code=os.waitstatus_to_exitcode(status);child.returncode=code
write('process.json',{'schema':'ariadna-recorded-process-v1','argv':command,'pid':child.pid,'exit_code':code,'raw_wait_status':status,'wall_s':time.monotonic()-start,'cpu_s':usage.ru_utime+usage.ru_stime,'maximum_rss_bytes':usage.ru_maxrss,'user_s':usage.ru_utime,'system_s':usage.ru_stime,'stdout_sha256':hashlib.sha256((root/'stdout').read_bytes()).hexdigest(),'stderr_sha256':hashlib.sha256((root/'stderr').read_bytes()).hexdigest(),'finished_unix_s':time.time()})
print(json.dumps({'process':str(root/'process.json'),'exit_code':code},sort_keys=True));sys.exit(code)
