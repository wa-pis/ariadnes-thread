"""One read-only snapshot of exact Full03 births/logs and shallow test temp metadata."""
from __future__ import annotations
import datetime,json,re,subprocess,sys
from pathlib import Path
W=Path(__file__).resolve().parent;P=W.parent;F=P/'numerical-ci-qualification-20261230-03';PY='/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12';H=P/'qualification-full-launch-preparation-01/full-launch.py'
index=int(sys.argv[1]);stem='monitor-%04d'%index;path=W/(stem+'.json')
result=subprocess.run([PY,'-IB',str(H),'monitor','--output',str(path)],capture_output=True,check=False)
(W/(stem+'.host.stdout')).write_bytes(result.stdout);(W/(stem+'.host.stderr')).write_bytes(result.stderr)
assert result.returncode==0,(result.returncode,result.stderr.decode())
value=json.loads(path.read_bytes());expected={'native_owner':40296,'controller':40297,'observer':40302,'worker':40304,'power':40307,'make':40373}
assert all(row['expected']['pid']==expected[name] for name,row in value['observations'].items())
pids=[str(row['expected']['pid']) for row in value['observations'].values() if row['same_birth_alive']]
ps={'argv':[],'returncode':None}
if pids:
    argv=['/bin/ps','-p',','.join(pids),'-o','pid=,ppid=,%cpu=,time=,etime=,state=']
    try:
        sample=subprocess.run(argv,capture_output=True,check=False);ps={'argv':argv,'returncode':sample.returncode,'stdout':sample.stdout.decode(),'stderr':sample.stderr.decode()}
    except OSError as error:ps={'argv':argv,'error':type(error).__name__+': '+str(error),'optional_probe_unavailable':True}
base=F/'pytest';levels=[]
for _ in range(3):
    if not base.is_dir():break
    candidates=[q for q in base.iterdir() if q.is_dir() and not q.is_symlink()]
    if not candidates:break
    newest=max(candidates,key=lambda q:q.stat().st_mtime_ns)
    levels.append({'parent':str(base),'directory_count':len(candidates),'most_recent_directory':str(newest),'mtime_ns':newest.stat().st_mtime_ns})
    base=newest
percent=re.findall(r'\[\s*(\d+)%\]',value['make_stdout_tail'])
stderr_path=F/'make.stderr';stderr_size=stderr_path.stat().st_size if stderr_path.is_file() else None;stderr_tail=''
if stderr_path.is_file():
    with stderr_path.open('rb') as stream:
        stream.seek(max(0,stderr_path.stat().st_size-4096));stderr_tail=stream.read().decode(errors='replace')
stdout_path=F/'make.stdout';failure_rows=[]
if stdout_path.is_file():
    for line_number,line in enumerate(stdout_path.read_text(errors='replace').splitlines(),1):
        if re.fullmatch(r'[.sfxXEF]+(?:[ \t]*\[[ \t]*\d+%\])?[ \t]*',line) and ('F' in line or 'E' in line):
            failure_rows.append({'line_number':line_number,'text':line,'F_count':line.count('F'),'E_count':line.count('E')})
terminal={}
for name in ('result.json','owner-completion.json','native-owner-terminal.json','supervisor/observer-exit.json'):
    target=F/name
    if target.is_file():
        try:terminal[name]=json.loads(target.read_bytes())
        except json.JSONDecodeError:terminal[name]={'read_pending':'JSON write in progress'}
summary={'utc':datetime.datetime.fromtimestamp(value['time_ns']/1e9,datetime.timezone.utc).isoformat(),'snapshot':str(path),'bytes':value['make_stdout_bytes'],'latest_percent':int(percent[-1]) if percent else None,'births':{name:row['same_birth_alive'] for name,row in value['observations'].items()},'files':value['files_present'],'targeted_ps':ps,'shallow_latest_tmp_directories':levels,'terminal':terminal,'global_process_scan':False,'signals_sent':False}
summary.update({'make_stderr_bytes':stderr_size,'make_stderr_tail':stderr_tail,'pytest_failure_status_rows':failure_rows,'pytest_failure_status_marker_present':bool(failure_rows)})
with (W/(stem+'.details.json')).open('x') as stream:json.dump(summary,stream,sort_keys=True,indent=2);stream.write('\n')
print(json.dumps(summary,sort_keys=True))
