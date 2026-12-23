import hashlib,json,os,subprocess,sys,time
from pathlib import Path
repo=Path('/Users/agrudin/dev/my/ariadna')
root=Path('/private/tmp/ariadna-e41.G1eTLP')
python='/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python'
qualification=repo/'docs/adr/experiments/0444-adaptive-qualification.json'
pin=hashlib.sha256(qualification.read_bytes()).hexdigest()
head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()
remote=subprocess.check_output(['git','-C',str(repo),'ls-remote','--heads','origin','dev']).decode().split()[0]
assert remote==head
assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain=v1','--untracked-files=all'])
assert pin=='996ede32ff7304693221d2a77272f57b2b06d16d652fa816f2e3eaec62067342'
with (root/'activation.json').open('x') as out:
 json.dump({'stage':'E41.3','pid':os.getpid(),'qualified_head':head,'qualification_sha256':pin,'started_unix':time.time()},out)
commands=[
 ('preflight',[python,'-IB','-m','space_nav.research_e41','preflight',str(root/'preflight.json'),str(repo),str(qualification),pin]),
 ('native',[python,'-IB','-m','space_nav.research_e41','run',str(root/'campaign'),str(repo),str(qualification),pin]),
 ('audit',[python,'-IB','-m','space_nav.research_e41','audit',str(root/'campaign'),str(repo)])]
results=[]
for name,command in commands:
 print('START '+name,flush=True)
 started=time.monotonic()
 with (root/(name+'.out')).open('xb') as out,(root/(name+'.err')).open('xb') as err:
  done=subprocess.run(command,cwd=repo,stdout=out,stderr=err,stdin=subprocess.DEVNULL)
 results.append({'phase':name,'returncode':done.returncode,'elapsed_s':time.monotonic()-started,'command':command,'stdout_sha256':hashlib.sha256((root/(name+'.out')).read_bytes()).hexdigest(),'stderr_sha256':hashlib.sha256((root/(name+'.err')).read_bytes()).hexdigest()})
 (root/'execution-progress.json').write_text(json.dumps({'pid':os.getpid(),'results':results}))
 print('END '+name+' '+str(done.returncode),flush=True)
 if done.returncode:
  sys.exit(done.returncode)
(root/'execution-complete.json').write_text(json.dumps({'results':results,'pid':os.getpid()}))
print('E41.3 RETURNED AND AUDITED',flush=True)
