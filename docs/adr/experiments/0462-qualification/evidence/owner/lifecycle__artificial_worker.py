"""Synthetic lease/claim worker: no scientific imports, inputs or authority."""
import fcntl
import os
from pathlib import Path
import sys
import time
sys.dont_write_bytecode=True
sys.path.insert(0,'/Users/agrudin/dev/my/ariadna/src')
from space_nav.research_e47.one_shot import owner,publish
out,registry=map(Path,sys.argv[1:3]); authority=sys.argv[3]
registry.mkdir(exist_ok=True)
with (registry/'active.lock').open('a+b') as lease:
    try: fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        publish(out/'worker-refusal.json',{'reason':'active-lease','identity':owner.identity(os.getpid())})
        raise SystemExit(41)
    try: publish(registry/(authority+'.claim'),{'consumed':True,'output':str(out)})
    except FileExistsError:
        publish(out/'worker-refusal.json',{'reason':'consumed-authority','identity':owner.identity(os.getpid())})
        raise SystemExit(42)
    publish(out/'worker-ready.json',{'identity':owner.identity(os.getpid()),'synthetic':True})
    index=0
    while not (out/'finish').exists():
        publish(out/('heartbeat-%05d.json'%index),{'index':index,'time_ns':time.time_ns()})
        index+=1; time.sleep(.1)
    publish(out/'worker-complete.json',{'synthetic':True,'heartbeats':index})
