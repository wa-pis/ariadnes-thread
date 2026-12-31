from pathlib import Path
import json,os,resource,subprocess,sys,time
w=Path(__file__).resolve().parent;c=w/'candidate-fixed-interior-01';mode=sys.argv[1];out=w/('focused-'+mode+'-01');out.mkdir()
argv=[sys.executable,'-IB','-m','pytest','-c',str(c/'pyproject.toml'),'-p','no:cacheprovider','-q']
if mode=='red':argv+=['-o','pythonpath='+str(w/'source-snapshot/src'),str(c/'tests/test_e47_numerical_interior.py')]
else:argv +=[str(c/'tests/test_e47_numerical_interior.py'),str(c/'tests/test_e47_optimization.py'),str(c/'tests/test_e47_optimization_scope.py')]
start=time.monotonic()
with (out/'stdout').open('xb') as stdout,(out/'stderr').open('xb') as stderr:
 p=subprocess.Popen(argv,cwd=c,stdout=stdout,stderr=stderr,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1'))
 _,status,usage=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
value={'argv':argv,'returncode':p.returncode,'raw_wait_status':status,'elapsed_s':time.monotonic()-start,'wait4_user_cpu_s':usage.ru_utime,'wait4_system_cpu_s':usage.ru_stime,'wait4_max_rss_bytes':usage.ru_maxrss,'stdout':str(out/'stdout'),'stderr':str(out/'stderr')};(out/'process.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');print(json.dumps(value));print((out/'stdout').read_text()[-7500:]);print((out/'stderr').read_text()[-1000:])
