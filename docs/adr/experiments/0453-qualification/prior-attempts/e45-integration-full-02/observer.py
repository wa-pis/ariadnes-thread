"""One exact Make check, frozen files/index/HEAD, passive resources; no mission."""
from __future__ import annotations

import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from threading import Thread
import time

ROOT=Path('/Users/agrudin/dev/my/ariadna')
OUT=Path(sys.argv[1])
ENV=os.environ | {'GIT_OPTIONAL_LOCKS':'0','PYTHONDONTWRITEBYTECODE':'1',
                      'PYTEST_ADDOPTS':'-p no:cacheprovider -x'}
ENV.pop('CONDA',None)


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def put(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,env=ENV)


def snapshot(label):
    names=sorted(set(n for n in git('ls-files','--cached','--others','--exclude-standard','-z').split(b'\0') if n))
    files={os.fsdecode(n):sha(ROOT/os.fsdecode(n)) for n in names}
    index=Path(os.fsdecode(git('rev-parse','--git-path','index')).strip())
    if not index.is_absolute():index=ROOT/index
    result={'head':git('rev-parse','HEAD').decode().strip(),
            'merge_head':git('rev-parse','MERGE_HEAD').decode().strip(),
            'status':git('status','--porcelain=v1','--untracked-files=all').decode(),
            'files':files,'raw_index_sha256':sha(index),
            'semantic_index_sha256':hashlib.sha256(git('ls-files','--stage','-z')).hexdigest()}
    put(OUT/f'snapshot-{label}.json',result)
    return result


OUT.mkdir()
(OUT/'observer.py').write_bytes(Path(__file__).read_bytes())
remote=git('ls-remote','--heads','origin','refs/heads/dev').decode().split()[0]
assert remote=='0e860d850690db991dd342afef86ff899a315836',remote
assert not git('ls-files','-u')
before=snapshot('before')
command=['make','CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda','ENV=space-nav','check']
pytest_root=Path(tempfile.gettempdir())/f'pytest-of-{getpass.getuser()}'
prior={p.name for p in pytest_root.glob('pytest-*') if p.is_dir() and not p.is_symlink()}
started=time.monotonic()
with (OUT/'make.stdout').open('xb') as stdout,(OUT/'make.stderr').open('xb') as stderr:
    child=subprocess.Popen(command,cwd=ROOT,env=ENV,stdout=stdout,stderr=stderr,start_new_session=True)
    put(OUT/'started.json',{'observer_sha256':sha(Path(__file__)),'runner_pid':os.getpid(),'make_pid':child.pid,'command':command,
                          'actual_remote_head':remote,'prior_pytest_directories':sorted(prior),
                          'pytest_temporary_root':str(pytest_root),'retained_mission_dispatch':False,
                          'artificial_resource_quota':None,
                          'environment_adjustments':{'GIT_OPTIONAL_LOCKS':'0','PYTHONDONTWRITEBYTECODE':'1',
                                                     'PYTEST_ADDOPTS':'-p no:cacheprovider -x','CONDA_env_removed':True}})
    interruption=None
    try:
        _,status,usage=os.wait4(child.pid,0)
    except BaseException as error:
        interruption={'type':type(error).__name__,'message':str(error)}
        os.killpg(child.pid,signal.SIGINT)
        _,status,usage=os.wait4(child.pid,0)
    child.returncode=os.waitstatus_to_exitcode(status)
after=snapshot('after')
summaries=re.findall(r'(?m)^\d+ passed[^\n]*$',(OUT/'make.stdout').read_text(errors='replace'))
native=[]
for path in pytest_root.glob('pytest-*'):
    if path.name not in prior and path.is_dir() and not path.is_symlink():
        for candidate in path.glob('test_frozen_ignition_clock_ori*/native-controls-pack.json'):
            native.append(str(candidate.parent))
result={'command':command,'exit_code':child.returncode,'interruption':interruption,
        'checkout_and_index_identical':before==after,'frozen_files':len(before['files']),
        'elapsed_s':time.monotonic()-started,'cpu_s':usage.ru_utime+usage.ru_stime,
        'maximum_resident_set_size_bytes':usage.ru_maxrss,
        'rss_definition':'Darwin wait4 rusage of directly awaited make process; per-lane CPU/RSS not separately measured',
        'suite_summaries':summaries,'native_fixture_directories':native,
        'retained_mission_dispatch':False,'physical_validation':False,'target_closure':False}
put(OUT/'result.json',result)
assert child.returncode==0 and interruption is None,result
assert before==after,'checkout/index changed during Make check'
assert len(summaries)==2 and len(native)==1,result
put(OUT/'complete.json',{'complete':True,'exact_make_check_passed':True,
                        'portable_and_live_passed':True,'checkout_and_index_identical':True,
                        'retained_mission_dispatch':False})
print(json.dumps(result),flush=True)
