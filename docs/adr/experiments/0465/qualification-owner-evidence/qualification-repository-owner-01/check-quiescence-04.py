"""Read only exact identities and jobs recorded by this final-path proof."""
import importlib.util,json,sys,time
from pathlib import Path
W=Path(__file__).resolve().parent;REPO=Path('/Users/agrudin/dev/my/ariadna')
spec=importlib.util.spec_from_file_location('quiescence_owner',REPO/'scripts/e47_qualification_owner.py');L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L);L.configure_installation(W.parent/'qualification-owner-installation-01')
D=W/'final-quiescence-04';D.mkdir();identities={};targets=set();power_pids=set()
def add(identity):
    if identity and all(k in identity for k in ('pid','birth','argv','coalitions')):identities[(identity['pid'],tuple(identity['birth']))]=identity
for folder in sorted(W.glob('diagnostic-*')):
    if not folder.is_dir():continue
    intent=folder/'run/intent.json'
    if intent.exists():add(L.read(intent)['requester'])
    for path in (folder/'run/release.json',):
        if path.exists():
            value=L.read(path)
            for key,identity in value['identities'].items():
                add(identity)
                if key=='power':power_pids.add(identity['pid'])
    live=folder/'run/live-admission.json'
    if live.exists():
        for key in ('native_owner','controller'):add(L.read(live)[key])
    for path in (folder/'run/workload-start.json',folder/'control/observer-start.json',folder/'control/worker-ready.json'):
        if path.exists():add(L.read(path)['identity'])
    path=folder/'descendants-before-cancel.json'
    if path.exists():
        for row in L.read(path):add(row['identity'])
    for path in (folder/'run/supervisor/plan.json',folder/'control/plan.json'):
        if path.exists():
            plan=L.read(path);targets.add('gui/'+str(plan['uid'])+'/'+plan['label'])
    path=folder/'run/intent.json'
    if path.exists():
        intent=L.read(path);targets.add('gui/'+str(intent['runtime']['uid'])+'/'+intent['label']+'.power')
core=L.read(W/'component-core-01/run/proof.json');add(core['interactive_app_identity']);add(core['driver_identity'])
for case in core['cases']:
    for key in ('worker','observer','first_client','second_client'):
        if key in case:add(case[key])
for path in sorted((W/'component-core-01/run').glob('*/observer-start.json')):add(L.read(path)['identity'])
for item in core['cleanup']:targets.add(item['target'])
processes=[]
for key,expected in sorted(identities.items()):
    try:observed=L.identity(expected['pid']);error=None
    except (ValueError,OSError) as exc:observed=None;error=type(exc).__name__+': '+str(exc)
    processes.append({'expected':expected,'observed':observed,'same_birth_alive':observed is not None and observed['birth']==expected['birth'],'error':error})
jobs=[]
for index,target in enumerate(sorted(targets)):
    code,_=L.command(D,'job-'+str(index),['/bin/launchctl','print',target]);jobs.append({'target':target,'returncode':code,'receipt':L.filepin(D/('job-'+str(index)+'.process.json'))})
code,assertions=L.command(D,'power-assertions',['/usr/bin/pmset','-g','assertions'])
checks={'all_known_births_gone':not any(row['same_birth_alive'] for row in processes),'all_exact_jobs_absent':all(row['returncode']==113 for row in jobs),'all_known_power_assertions_released':code==0 and all(('pid '+str(pid)+'(').encode() not in assertions for pid in power_pids)}
result={'schema':'ariadna-final-repository-owner-quiescence-v1','scope':'exact final-path proof/failed-attempt identities and job labels only; no global process scan and no signals','time_ns':time.time_ns(),'processes':processes,'jobs':jobs,'power_pids':sorted(power_pids),'checks':checks,'all_checks_true':all(checks.values())}
L.put(W/'final-quiescence-04.json',result);print(json.dumps({'identities':len(processes),'jobs':len(jobs),'checks':checks,'all_checks_true':result['all_checks_true']},sort_keys=True));assert result['all_checks_true']
