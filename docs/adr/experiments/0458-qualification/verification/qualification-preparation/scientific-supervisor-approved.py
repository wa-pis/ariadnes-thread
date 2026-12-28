"""One-off detached E46 command observer; never schedules or restarts work."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

PYTHON = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python'
REPO = Path('/Users/agrudin/dev/my/ariadna')
ENV = os.environ | {'GIT_OPTIONAL_LOCKS':'0', 'PYTHONDONTWRITEBYTECODE':'1'}

def git(*args):
    return subprocess.check_output(['git',*args],cwd=REPO,env=ENV).decode().strip()

def main():
    if len(sys.argv)!=7:
        raise SystemExit('usage: supervisor MODE OUTPUT QUALIFICATION SHA EXPECTED_HEAD LOG_PREFIX')
    mode, raw_output, raw_q, pin, head, raw_prefix = sys.argv[1:]
    assert mode in ('preflight','run','audit')
    output, q, prefix = Path(raw_output), Path(raw_q), Path(raw_prefix)
    assert output.is_absolute() and q.is_absolute() and prefix.is_absolute()
    from space_nav.research_e41.continuation_recovery import require_persistent
    require_persistent(output); require_persistent(prefix)
    output, q, prefix = output.resolve(), q.resolve(strict=True), prefix.resolve()
    assert not output.is_relative_to(REPO) and not prefix.is_relative_to(REPO)
    guard = None
    assert hashlib.sha256(q.read_bytes()).hexdigest()==pin
    if mode!='audit':
        assert git('rev-parse','HEAD')==head
        assert git('branch','--show-current')=='dev'
        assert git('status','--porcelain=v1','--untracked-files=all')==''
        assert git('ls-remote','origin','refs/heads/dev')==head+'\trefs/heads/dev'
        command=[PYTHON,'-IB','-m','space_nav.research_e41.continuation_entry',mode,str(output),str(REPO),str(q),pin]
    else:
        request=json.loads((output/'request.json').read_bytes())
        assert request['qualified_head']==head and request['qualification_sha256']==pin
        assert hashlib.sha256((output/'qualification.json').read_bytes()).hexdigest()==pin
        guard=Path(__file__).with_name('audit-guard-final.py')
        command=[PYTHON,'-IB',str(guard),'audit',str(output),str(REPO)]
    from space_nav.research_e41.continuation_recovery import durable_write, sync_ancestors
    assert prefix.parent.is_dir()
    sync_ancestors(prefix.parent)
    started=time.monotonic()
    record={'mode':mode,'command':command,'utc':datetime.now(timezone.utc).isoformat(),'observer_pid':os.getpid(),'qualified_head':head,'qualification_sha256':pin,'observer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'automatic_restart':False,'periodic_schedule':False,'audit_guard_sha256':None if guard is None else hashlib.sha256(guard.read_bytes()).hexdigest()}
    with Path(str(prefix)+'.stdout').open('xb') as out,Path(str(prefix)+'.stderr').open('xb') as err:
        child=subprocess.Popen(command,cwd=REPO,env=ENV,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        durable_write(Path(str(prefix)+'-started.json'),record|{'child_pid':child.pid})
        _,status,usage=os.wait4(child.pid,0)
        child.returncode=os.waitstatus_to_exitcode(status)
        out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
    durable_write(Path(str(prefix)+'-result.json'),record|{'child_pid':child.pid,'exit_code':child.returncode,'elapsed_s':time.monotonic()-started,'cpu_s':usage.ru_utime+usage.ru_stime,'maximum_resident_set_size_bytes':usage.ru_maxrss,'resource_scope':'wait4 directly awaited scientific entry; Darwin RSS bytes','retained_science_dispatch':mode=='run'})
    raise SystemExit(child.returncode)

if __name__=='__main__':
    main()
