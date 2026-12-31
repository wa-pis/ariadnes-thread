from pathlib import Path
import json,os,subprocess,sys,time
w=Path(__file__).resolve().parent
for generation,label in [('candidate-fixed-interior-01','candidate'),('source-snapshot','original-auditor')]:
 out=w/('cold-'+label+'-01');out.mkdir();argv=[sys.executable,'-IB',str(w/'cold-audit.py'),generation];start=time.monotonic()
 with (out/'stdout').open('xb') as stdout,(out/'stderr').open('xb') as stderr:
  p=subprocess.Popen(argv,stdout=stdout,stderr=stderr,cwd=w);_,status,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
 value={'argv':argv,'returncode':p.returncode,'raw_wait_status':status,'elapsed_s':time.monotonic()-start,'wait4_user_cpu_s':u.ru_utime,'wait4_system_cpu_s':u.ru_stime,'wait4_max_rss_bytes':u.ru_maxrss};(out/'process.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');assert p.returncode==0,(out/'stderr').read_text();v=json.loads((out/'stdout').read_bytes());print(json.dumps(dict(value,admitted=v['admitted'],gap=v['exact_certificate']['gap'],scientific_imports=v['scientific_imports'])))
