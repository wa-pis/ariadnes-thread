"""Frozen full qualification lanes; no retained mission dispatch or quotas.

Run live first so the new controlled fixture is qualified once in the full
lane. Source/status/HEAD stay identical through both sequential lanes.
"""
from pathlib import Path
import hashlib
import json
import os
import resource
import signal
import subprocess
import time

ROOT = Path('/Users/agrudin/dev/my/ariadna')
OUT = Path('/private/tmp/ariadna-e45-qualification-i_xq67m_')
PYTHON = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python'


def write(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')


def snapshot(label):
    paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT).split(b'\0')
    pins = {}
    for raw in sorted(set(p for p in paths if p)):
        path = ROOT / os.fsdecode(raw)
        assert path.is_file() and not path.is_symlink(), str(path)
        pins[os.fsdecode(raw)] = hashlib.sha256(path.read_bytes()).hexdigest()
    record = {'head': subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'status': subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=all'],cwd=ROOT,text=True),
              'files':pins}
    write(OUT / ('snapshot-' + label + '.json'), record)
    return record


def run_lane(label, arguments, previous):
    command = [PYTHON, '-IB', '-m', 'pytest', '-q', '-ra', '-p', 'no:cacheprovider', *arguments,
               '--basetemp', str(OUT / (label + '-tmp'))]
    start = time.monotonic()
    with (OUT / (label+'.stdout')).open('xb') as stdout, (OUT / (label+'.stderr')).open('xb') as stderr:
        child = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr, start_new_session=True)
        write(OUT / (label+'-started.json'), {'command':command,'pid':child.pid,'runner_pid':os.getpid()})
        interrupted = None
        try:
            _, status, usage = os.wait4(child.pid,0)
        except BaseException as fault:
            interrupted = {'type':type(fault).__name__,'message':str(fault)}
            os.killpg(child.pid, signal.SIGINT)
            _, status, usage = os.wait4(child.pid,0)
        child.returncode = os.waitstatus_to_exitcode(status)
    elapsed = time.monotonic()-start
    current = snapshot('after-'+label)
    result = {'command':command,'exit_code':child.returncode,'elapsed_s':elapsed,
              'cpu_s':usage.ru_utime+usage.ru_stime,'maximum_resident_set_size_bytes':usage.ru_maxrss,
              'rss_definition':'wait4 rusage for the directly awaited pytest process, Darwin bytes',
              'checkout_identical':current==previous,'nonignored_files':len(current['files']),
              'interruption':interrupted}
    write(OUT / (label+'-result.json'),result)
    assert current == previous, 'checkout mutation during '+label
    assert child.returncode == 0, label+' failed; retain original logs'
    assert interrupted is None, label+' interrupted'
    return current


baseline=snapshot('before-live')
write(OUT/'full-started.json',{'runner_pid':os.getpid(),'baseline_files':len(baseline['files']),
                             'native_retained_mission_dispatch':False,'artificial_resource_quota':None})
previous=run_lane('live',['-m','live'],baseline)
previous=run_lane('portable',['--offline'],previous)
assert snapshot('final') == baseline
write(OUT/'full-complete.json',{'complete':True,'checkout_identical':True,
                              'nonignored_files':len(baseline['files']),
                              'retained_mission_dispatch':False})
