from __future__ import annotations
import datetime, hashlib, json, os, pathlib, subprocess, sys, time
repo=pathlib.Path('/Users/agrudin/dev/my/ariadna')
root=pathlib.Path('/private/tmp/ariadna-e42.geWhVx/qualification-final')
root.mkdir(exist_ok=True)
python='/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python'

def git(*args):
    return subprocess.check_output(['git','-C',str(repo),*args])
def frozen():
    names=sorted(set(git('ls-files','-z','--cached','--others','--exclude-standard').decode().split('\0'))-{''})
    return {'head':git('rev-parse','HEAD').decode().strip(), 'status':git('status','--porcelain=v1','--untracked-files=all').decode(),
            'files':{name:hashlib.sha256((repo/name).read_bytes()).hexdigest() for name in names if (repo/name).is_file()}}
def write(name,value):
    (root/name).write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
lanes=[('portable',[python,'-IB','-m','pytest','-q','-ra','--offline','--junitxml='+str(root/'portable.xml')]),
       ('live',[python,'-IB','-m','pytest','-q','-ra','-m','live','--junitxml='+str(root/'live.xml')]),
       ('ruff',['/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/ruff','check','--no-cache','src','tests']),
       ('strict',['/opt/homebrew/bin/openspec','validate','refine-physical-trajectory','--strict'])]
start=frozen(); write('frozen-start.json',start)
results=[]
for name,command in lanes:
    assert frozen()==start, 'checkout mutated before '+name
    begin=time.monotonic()
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    print('START '+name+' '+stamp,flush=True)
    with (root/(name+'.log')).open('xb') as output:
        code=subprocess.call(command,cwd=repo,stdout=output,stderr=subprocess.STDOUT,env={**os.environ,'OPENSPEC_TELEMETRY':'0','DO_NOT_TRACK':'1','PYTHONDONTWRITEBYTECODE':'1'})
    end=frozen(); write('frozen-after-'+name+'.json',end)
    result={'lane':name,'command':command,'started_at':stamp,'elapsed_s':time.monotonic()-begin,'exit_code':code,'checkout_unchanged':end==start}
    results.append(result);write('results.json',results)
    print('END '+name+' '+json.dumps(result),flush=True)
    if code or end!=start:
        sys.exit(code or 2)
print('QUALIFICATION COMPLETE',flush=True)
