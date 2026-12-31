from pathlib import Path
import hashlib,json,subprocess,time
w=Path(__file__).resolve().parent
intent=w/'component-core-01/intent.json'
pin=hashlib.sha256(intent.read_bytes()).hexdigest()
argv=['/usr/bin/open','-n',str(w.parent/'qualification-owner-installation-01/ProductionOwner.app'),'--args',str(intent),pin]
result=subprocess.run(argv,capture_output=True)
(w/'component-core-01/open.json').write_text(json.dumps({'argv':argv,'returncode':result.returncode,'stdout':result.stdout.decode(),'stderr':result.stderr.decode()},sort_keys=True,indent=2)+'\n')
assert result.returncode==0
end=time.monotonic()+40
while not (w/'component-core-01/native-owner-terminal.json').exists():
    if time.monotonic()>end:raise TimeoutError('finite five-case component proof')
    time.sleep(.1)
raw=json.loads((w/'component-core-01/run/proof.json').read_bytes())
assert raw['passed'],raw
print(json.dumps({'passed':True,'raw_cases':len(raw['cases']),'native_owner':raw['interactive_app_identity']},sort_keys=True))
