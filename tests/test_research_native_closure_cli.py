"""E26 cold qualification injects only the native evaluator boundary."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import signal
import subprocess
import sys
import time
from typing import Any
import zipfile

import pytest
from space_nav import research_central_trial_native as ledger
from space_nav import research_native_closure_cli as entry
from space_nav import research_sensitivity as sensitivity
from space_nav import research_sensitivity_archive as archive
from space_nav import research_sensitivity_cli as cli
from test_research_central_trial_native import _case

_FACTORY = '''import time
SEED = __SEED__
FAIL = __FAIL__

def prepare_trial(inputs, deadline_s):
    if FAIL == 'import': raise ImportError('manufactured lazy factory import')
    if FAIL == 'prepare': raise RuntimeError('manufactured preparation failure')
    if FAIL == 'stall-prepare': time.sleep(10)
    def evaluate(row, collection_deadline_s):
        if time.monotonic() >= collection_deadline_s: raise TimeoutError('collection')
        row.update(control_attempts=1, attempted_arcs=3, completed_arcs=3)
        if FAIL == 'native' and row['id'] == 2:
            row.update(attempted_arcs=2, completed_arcs=1)
            raise RuntimeError('manufactured second-arc failure')
        if FAIL == 'stall-native' and row['id'] == 2: time.sleep(10)
        if row['parameters_hex'] == SEED['parameters_hex']:
            final = list(SEED['final_state_si'])
        else:
            x = [float.fromhex(v) for v in row['parameters_hex']]
            x0 = [float.fromhex(v) for v in SEED['parameters_hex']]
            scaled = [base+1000*(a-b) for base,a,b in zip(SEED['scaled_residual'],x,x0)]
            final = [target+a*b for target,a,b in zip(inputs['target_state_si'],scaled,[1000.]*3+[.01]*3)]
        if FAIL == 'seed' and row['id'] == 0: final[0] += 1e-8
        residual = [a-b for a,b in zip(final,inputs['target_state_si'])]
        controls = [float.fromhex(v) for v in row['controls_hex']]
        initial,rate = inputs['initial_mass_kg'],inputs['mass_rate_kg_s']
        first = initial-rate*controls[2]
        mass = initial-rate*(controls[2]+controls[5])
        row.update(outcome='completed',reason=None,settings=inputs['settings'][row['profile']],
                   final_state_si=final,residual_si=residual,
                   scaled_residual=[a/b for a,b in zip(residual,[1000.]*3+[.01]*3)],
                   final_mass_kg=mass,boundary_masses_kg=[initial,first,first,mass],
                   boundary_states_si=[[0.]*6,[0.]*6,[0.]*6,final])
    def verify(deadline_s):
        if FAIL == 'finalizer': raise RuntimeError('manufactured final resource failure')
        if time.monotonic() >= deadline_s: raise TimeoutError('final resources')
    return evaluate,verify
'''


def _deadline(start: float, duration: float) -> float:
    return math.nextafter(start+duration, start)


def _put(members: dict[str, bytes], name: str, value: Any) -> None:
    members[name] = cli._bytes(value)


def _pin(value: Any) -> str:
    return sha256(cli._bytes(value)).hexdigest()


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _close(path: Path, members: dict[str, bytes], schema: str, **extra: Any) -> str:
    manifest = {'schema': schema, 'base_revision': 'manufactured-only',
                'member_sha256': {name: sha256(value).hexdigest() for name,value in members.items()}, **extra}
    with zipfile.ZipFile(path, 'w') as stream:
        for name,value in members.items():
            stream.writestr(name,value)
        stream.writestr('evidence-manifest.json',cli._bytes(manifest))
    return cli._digest(path)


def _fill(inputs: dict[str, Any], row: dict[str, Any], final: list[float]) -> None:
    controls = sensitivity.decode(row['controls_hex'])
    initial,rate = inputs['initial_mass_kg'],inputs['mass_rate_kg_s']
    first = initial-rate*controls[2]
    mass = initial-rate*(controls[2]+controls[5])
    residual = [a-b for a,b in zip(final,inputs['target_state_si'])]
    row.update(outcome='completed',reason=None,settings=deepcopy(inputs['settings'][row['profile']]),
               control_attempts=1,attempted_arcs=3,completed_arcs=3,
               final_state_si=list(final),residual_si=residual,
               scaled_residual=[a/b for a,b in zip(residual,sensitivity.SCALES)],
               final_mass_kg=mass,boundary_masses_kg=[initial,first,first,mass],
               boundary_states_si=[[0.]*6,[0.]*6,[0.]*6,list(final)])


def _original(tmp_path: Path, inputs: dict[str, Any]) -> tuple[dict[str, str], dict[str, bytes]]:
    source = b'raise AssertionError("historical source must never execute")\n'
    request = {'schema':'ariadna-e22-request-v1','inputs':inputs,'input_sha256':_pin(inputs),
               'source_sha256':{'/historical/original.py':sha256(source).hexdigest()},
               'evaluator':'/historical/original.py','evaluator_sha256':sha256(source).hexdigest(),
               'campaign_start_s':1.,'limits':cli.LIMITS}
    plan = sensitivity.build_plan(inputs)
    def evaluate(row: dict[str, Any], deadline_s: float) -> None:
        _fill(inputs,row,inputs['nominal_baseline']['final_state_si'])
    raw = sensitivity.collect(inputs,plan,evaluate,lambda _:None,
                              campaign_start_s=1.,collection_start_s=2.,clock=lambda:2.)
    assert raw['status'] == 'complete-comparison-only', raw['first_error']
    prefix = 'episode/episode/'
    members = {'sources/space_nav/original.py':source,prefix+'stdout.log':b'',prefix+'stderr.log':b'',
               prefix+'audit.stderr.log':b'manufactured historical diagnostics failure\n'}
    _put(members,prefix+'request.json',request)
    _put(members,prefix+'raw.json',raw)
    pin = _pin(request)
    _put(members,prefix+'claim.json',{'request_sha256':pin})
    _put(members,prefix+'worker-completion.json',{'schema':'ariadna-e22-worker-completion-v1',
         'status':'complete-comparison-only','request_sha256':pin,'raw_sha256':_pin(raw),
         'campaign_start_s':1.,'collection_start_s':2.,'finished_s':3.})
    _put(members,prefix+'parent.json',{'schema':'ariadna-e22-parent-v1','request_sha256':pin,
         'raw_sha256':_pin(raw),'stdout_sha256':sha256(b'').hexdigest(),'stderr_sha256':sha256(b'').hexdigest(),
         'process_succeeded':True,'first_error':None,'finalization_error':None,'exit_code':0,
         'campaign_start_s':1.,'finished_s':4.})
    _put(members,prefix+'audit-claim.json',{'request_sha256':pin})
    _put(members,prefix+'audit-completion.json',{'schema':'ariadna-e22-audit-completion-v1',
         'passed':False,'first_error':'manufactured historical diagnostics failure','audit_sha256':None})
    path = tmp_path/'original.zip'
    return {'path':str(path),'sha256':_close(path,members,'ariadna-e223-closed-evidence-v1')}, members


def _seed_capsule(tmp_path: Path, bundle: dict[str, Any], proposal: dict[str, Any],
                  original: dict[str, str]) -> tuple[dict[str, str], dict[str, bytes]]:
    method = 'central-slsqp-interior-two-block-v1'
    bundle['generation_method'] = proposal['generation_method'] = method
    bundle['response']['provenance'] = {'original':{'sha256':original['sha256']}}
    proposal['provenance']['response'] = deepcopy(bundle['response']['provenance'])
    def prepare(inputs: dict[str, Any], deadline_s: float) -> tuple[Any, Any]:
        def evaluate(row: dict[str, Any], deadline_s: float) -> None:
            final = [v*(.9 if row['role'] == 'candidate' else 1.)
                     for v in inputs['nominal_baseline']['final_state_si']]
            _fill(inputs,row,final)
        return evaluate,lambda _:None
    result = ledger.collect(bundle,proposal,factory=prepare,deadline_s=time.monotonic()+180)
    assert result['status'] == 'completed', result['first_error']
    request = {'schema':'ariadna-e24-request-v1','generation_method':method,
               'capsules':{'original':original,**{role:{'path':'/manufactured/'+role,'sha256':'1'*64}
                            for role in ('derived','challenge','central')}},
               'output':'/manufactured/episode','start_s':10.,'deadline_s':430.,
               'source_sha256':{'/historical/seed.py':'2'*64}}
    proposal_audit = {'schema':'ariadna-e24-proposal-audit-v1','status':'passed-proposal-evidence-only','passed':True}
    result_audit = {'schema':'ariadna-e24-result-audit-v1','status':'passed-prospective-evidence-only',
                    'passed':True,'progress_passed':True,'proposal_sha256':_pin(proposal),'result_sha256':_pin(result)}
    prefix = 'episode/episode/'
    members: dict[str, bytes] = {}
    for name,value in [('episode/request.json',request),(prefix+'proposal.json',proposal),
                       (prefix+'result.json',result),(prefix+'proposal-audit.json',proposal_audit),
                       (prefix+'result-audit.json',result_audit)]:
        _put(members,name,value)
    parents = []
    for i,(phase,filename,limit) in enumerate((('construct','proposal.json',60),
            ('proposal-audit','proposal-audit.json',60),('native','result.json',180),
            ('result-audit','result-audit.json',60))):
        start = 12.+i
        receipt = {'schema':'ariadna-e24-phase-v1','phase':phase,'passed':True,'first_error':None,
                   'request_sha256':_pin(request),'report_sha256':sha256(members[prefix+filename]).hexdigest(),
                   'start_s':start,'finished_s':start+.25,'deadline_s':start+limit,
                   'source_sha256':request['source_sha256']}
        claim = {'schema':'ariadna-e24-claim-v1','phase':phase,'request_sha256':_pin(request),
                 'start_s':start,'deadline_s':start+limit}
        parent = {'phase':phase,'start_s':start-.1,'finished_s':start+.5,'deadline_s':start+limit,
                  'process':{'exit_code':0},'completion_sha256':_pin(receipt),'report_sha256':receipt['report_sha256']}
        for suffix,value in [('completion.json',receipt),('claim.json',claim),('parent.json',parent),('stdout.log',receipt)]:
            _put(members,prefix+phase+'-'+suffix if suffix != 'stdout.log' else prefix+phase+'.stdout.log',value)
        members[prefix+phase+'.stderr.log'] = b''
        parents.append(parent)
    end = {'schema':'ariadna-e24-episode-v1','passed':True,'first_error':None,'request_sha256':_pin(request),
           'start_s':11.,'finished_s':20.,'deadline_s':430.,'source_sha256':request['source_sha256'],'phases':parents}
    _put(members,prefix+'episode-claim.json',{'schema':'ariadna-e24-episode-claim-v1',
         'request_sha256':_pin(request),'output':request['output'],'start_s':11.,'deadline_s':430.})
    _put(members,prefix+'episode-completion.json',end)
    caller = {'schema':'ariadna-e25-caller-v1','passed':True,'first_error':None,
              'source_and_inputs_unchanged':True,'within_external_limit':True,'request_sha256':_pin(request),
              'episode_sha256':_pin(end),'start_s':10.,'returned_s':21.,'elapsed_s':11.}
    _put(members,'episode/caller-return.json',caller)
    _put(members,'launcher/stdout.log',caller)
    _put(members,'episode/caller-finalized.json',{'schema':'ariadna-e25-finalized-v1','passed':True,
         'within_external_limit':True,'start_s':10.,'finished_s':22.,'elapsed_s':12.,'caller_return_sha256':_pin(caller)})
    _put(members,'launcher/process-observation.json',{'schema':'ariadna-e25-external-process-observation-v1',
         'observed_exit_code':0,'stdout_matches_caller_return':True})
    _put(members,'review/saved-review.json',{'schema':'ariadna-e25-saved-review-v1',
         'status':'consistent-complete-evidence','first_error':None,'originals_unchanged':True,
         'episode_passed':True,'generation_method':method,
         'original_sha256':{name.removeprefix('episode/'):sha256(value).hexdigest()
                            for name,value in members.items() if name.startswith('episode/')}})
    path = tmp_path/'seed.zip'
    pin = _close(path,members,'ariadna-e25-closed-trial-evidence-v1',
                 input_capsule_sha256={role:record['sha256'] for role,record in request['capsules'].items()})
    return {'path':str(path),'sha256':pin},members


def _fixture(tmp_path: Path, fail: str = '') -> tuple[Path, dict[str, bytes]]:
    bundle,proposal = _case()
    original,_ = _original(tmp_path,bundle['inputs'])
    seed,members = _seed_capsule(tmp_path,bundle,proposal,original)
    candidate = json.loads(members['episode/episode/result.json'])['rows'][1]
    factory = tmp_path/'factory.py'
    factory.write_text(_FACTORY.replace('__SEED__',repr(candidate)).replace('__FAIL__',repr(fail)))
    start = time.monotonic()
    request = {'schema':'ariadna-e26-request-v1','method':entry.METHOD,
               'capsules':{'original':original,'seed':seed},'native_factory':{'path':str(factory),'sha256':cli._digest(factory)},
               'source_sha256':archive._sources(),'scipy_source_sha256':entry._scipy_sources(),
               'output':str(tmp_path/'e26'),'start_s':start,'deadline_s':_deadline(start,1500.)}
    path = tmp_path/'request.json'
    path.write_bytes(cli._bytes(request))
    return path,members


def _invoke(path: Path, *, verbose: bool = False) -> subprocess.CompletedProcess[str]:
    request = _read(path)
    return subprocess.run([sys.executable,'-I','-B',*(['-v'] if verbose else []),'-m',entry.MODULE,
                           'run',str(path),request['output']],capture_output=True,text=True,timeout=60)


def test_full_cold_solve_and_independent_audit(tmp_path: Path) -> None:
    path,_ = _fixture(tmp_path)
    request = _read(path)
    before = {role:Path(record['path']).read_bytes() for role,record in request['capsules'].items()}
    actual = _invoke(path)
    assert actual.returncode == 0, actual.stdout+actual.stderr
    episode = json.loads(actual.stdout)
    assert episode['passed'] is True and [p['phase'] for p in episode['phases']] == ['solve','audit']
    output = Path(request['output'])
    raw,checked = _read(output/'result.json'),_read(output/'audit.json')
    assert raw['status'] == 'completed' and raw['solver_calls'] == 1 and len(raw['jacobians']) >= 2
    assert raw['closure_candidate'] is True and raw['final_resources_verified'] is True
    assert raw['native_evaluations'] <= 285 and raw['attempted_arcs'] == raw['completed_arcs'] == 3*len(raw['rows'])
    assert checked['passed'] is True and checked['confirmed_closure'] is True
    assert raw['scientific_acceptance'] is raw['model_adopted'] is False
    snapshots = sorted((output/'snapshots').iterdir())
    assert len(snapshots) > len(raw['rows']) and _read(snapshots[-1]) == raw
    assert any(_read(p)['rows'] and _read(p)['rows'][-1]['outcome'] == 'attempted' for p in snapshots)
    assert all(Path(request['capsules'][role]['path']).read_bytes() == value for role,value in before.items())
    second = _invoke(path)
    assert second.returncode == 2 and 'fresh exclusive' in second.stderr


@pytest.mark.parametrize('fail', ['seed','native','finalizer','prepare','import'])
def test_failed_attempt_is_durable_and_independently_audited(tmp_path: Path, fail: str) -> None:
    path,_ = _fixture(tmp_path,fail)
    actual = _invoke(path)
    assert actual.returncode == 2, actual.stdout+actual.stderr
    output = Path(_read(path)['output'])
    raw = _read(output/'result.json')
    assert raw['status'] != 'completed' and raw['first_error'] is not None
    assert raw['closure_candidate'] is False
    assert _read(output/'solve-completion.json')['passed'] is True
    assert _read(output/'audit.json')['status'] == 'passed-partial-evidence-only'
    episode = _read(output/'episode-completion.json')
    assert episode['passed'] is False and raw['first_error'] in episode['first_error']
    assert _read(sorted((output/'snapshots').iterdir())[-1]) == raw
    if fail == 'seed':
        assert raw['native_evaluations'] == 1 and raw['solver_calls'] == 0
    elif fail == 'native':
        assert raw['native_evaluations'] == 3 and raw['rows'][-1]['attempted_arcs'] == 2
        assert raw['rows'][-1]['completed_arcs'] == 1


@pytest.mark.parametrize('field', ['capsule','factory','source','scipy','method','extra','deadline'])
def test_request_identity_rejected_before_native_import(tmp_path: Path, field: str) -> None:
    path,_ = _fixture(tmp_path)
    request = _read(path)
    if field == 'capsule':
        request['capsules']['original']['sha256'] = '0'*64
    elif field == 'factory':
        request['native_factory']['sha256'] = '0'*64
    elif field == 'source':
        request['source_sha256'][next(iter(request['source_sha256']))] = '0'*64
    elif field == 'scipy':
        request['scipy_source_sha256'][next(iter(request['scipy_source_sha256']))] = '0'*64
    elif field == 'method':
        request['method'] = None
    elif field == 'extra':
        request['numeric_cap'] = 999
    else:
        request['deadline_s'] = request['start_s']+1501
    path.write_bytes(cli._bytes(request))
    actual = _invoke(path,verbose=True)
    assert actual.returncode == 2
    assert 'research_sensitivity_native' not in actual.stderr and 'tudatpy' not in actual.stderr
    assert not (Path(request['output'])/'result.json').exists()


@pytest.mark.parametrize('damage', ['claim','parent','stdout','caller','review','progress','input-context','original'])
def test_closed_seed_receipt_join_rejects_reidentified_corruption(tmp_path: Path, damage: str) -> None:
    path,members = _fixture(tmp_path)
    request = _read(path)
    names = {'claim':'episode/episode/native-claim.json','parent':'episode/episode/native-parent.json',
             'stdout':'episode/episode/native.stdout.log','caller':'episode/caller-finalized.json',
             'review':'review/saved-review.json','progress':'episode/episode/result-audit.json',
             'input-context':'episode/episode/proposal.json','original':'episode/request.json'}
    name = names[damage]
    value = json.loads(members[name])
    if damage == 'claim':
        value['request_sha256'] = '0'*64
    elif damage == 'parent':
        value['process']['exit_code'] = 2
    elif damage == 'stdout':
        value['passed'] = False
    elif damage == 'caller':
        value['within_external_limit'] = False
    elif damage == 'review':
        value['originals_unchanged'] = False
    elif damage == 'progress':
        value['progress_passed'] = False
    elif damage == 'input-context':
        value['context']['origin'] = 'Earth'
    else:
        value['capsules']['original']['sha256'] = '0'*64
    _put(members,name,value)
    request['capsules']['seed']['sha256'] = _close(Path(request['capsules']['seed']['path']),members,
        'ariadna-e25-closed-trial-evidence-v1',input_capsule_sha256={role:record['sha256'] for role,record in
        json.loads(members['episode/request.json'])['capsules'].items()})
    path.write_bytes(cli._bytes(request))
    with pytest.raises((ValueError,KeyError)):
        entry.load_bundle(path)


@pytest.mark.parametrize('fail', ['stall-prepare','stall-native'])
def test_actual_outer_watchdog_preserves_pre_dispatch_snapshot(tmp_path: Path, fail: str) -> None:
    path,_ = _fixture(tmp_path,fail)
    output = Path(_read(path)['output'])
    result = entry.run_episode(path,output,limits={'solve':2.,'total':4.})
    assert result['passed'] is False and result['first_error']
    assert (output/'solve.stderr.log').exists() and (output/'solve-veto.json').exists()
    snapshots = sorted((output/'snapshots').iterdir())
    assert snapshots
    last = _read(snapshots[-1])
    assert not last['final_resources_verified']
    assert not (output/'audit.json').exists()
    if fail == 'stall-native':
        assert last['rows'][-1]['outcome'] == 'attempted'


def test_parent_watchdog_covers_request_read_and_preserves_signal_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    old = signal.getsignal(signal.SIGALRM)
    def stalled(path: Path, *, verify_sources: bool = True) -> dict[str, Any]:
        time.sleep(2)
        raise AssertionError('watchdog did not interrupt request read')
    monkeypatch.setattr(entry,'_request',stalled)
    with pytest.raises(TimeoutError):
        entry.run_episode(tmp_path/'request.json',tmp_path/'output',limits={'total':.1})
    assert signal.getsignal(signal.SIGALRM) == old


@pytest.mark.parametrize('limits', [{'solve':1321.},{'total':1501.},{'unknown':1.},{'audit':True}])
def test_caps_cannot_be_extended(tmp_path: Path, limits: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        entry.run_episode(tmp_path/'unused',tmp_path/'unused-output',limits=limits)


def _claim(path: Path) -> Path:
    request = _read(path)
    output = Path(request['output'])
    output.mkdir()
    cli._write(output/'episode-claim.json',{'schema':'ariadna-e26-episode-claim-v1',
               'request_sha256':cli._digest(path),'output':request['output'],
               'start_s':time.monotonic(),'deadline_s':request['deadline_s']})
    return output


def test_returned_raw_survives_late_source_veto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_native_closure as core
    path,_ = _fixture(tmp_path)
    output = _claim(path)
    original = entry._sources
    done = False
    returned = {'status':'partial-failed','first_error':'manufactured original failure','rows':[{'id':0}]}
    def solve(*args: Any, **kwargs: Any) -> dict[str, Any]:
        nonlocal done
        done = True
        return returned
    def sources(value: dict[str, Any]) -> None:
        if done:
            raise ValueError('manufactured late source veto')
        original(value)
    monkeypatch.setattr(core,'solve',solve)
    monkeypatch.setattr(entry,'_sources',sources)
    with pytest.raises(ValueError,match='late source veto'):
        entry.run_phase('solve',path,output)
    assert _read(output/'result.json') == returned
    assert _read(output/'solve-completion.json')['passed'] is False
    assert (output/'solve-veto.json').exists()


def test_factory_import_occurs_only_inside_preparation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_native_closure as core
    path,_ = _fixture(tmp_path)
    output = _claim(path)
    events: list[str] = []
    def factory(request: dict[str, Any]) -> Any:
        events.append('factory import')
        def prepare(inputs: dict[str, Any], deadline_s: float) -> tuple[Any, Any]:
            events.append('prepare')
            return lambda row,deadline:None,lambda deadline:None
        return prepare
    def solve(bundle: dict[str, Any], *, factory: Any, deadline_s: float, persist: Any) -> dict[str, Any]:
        assert events == []
        events.append('core preparation')
        factory(bundle['inputs'],deadline_s)
        return {'status':'preflight-refused','first_error':'manufactured refusal'}
    monkeypatch.setattr(entry,'_factory',factory)
    monkeypatch.setattr(core,'solve',solve)
    assert entry.run_phase('solve',path,output)['passed'] is True
    assert events == ['core preparation','factory import','prepare']


def test_full_budget_durable_snapshot_volume_stays_below_admission_headroom(tmp_path: Path) -> None:
    from space_nav import research_native_closure as core
    from test_research_native_closure import Toy, bundle, fit
    data = bundle(zero=True)
    data['inputs']['native'] = {
        'prior':{'source_sha256':{f'/manufactured/physics/source_{i:02}.py':'a'*64 for i in range(44)}},
        'preflight':{'resource_sha256':{f'/manufactured/kernels/resource_{i:02}.bsp':'b'*64 for i in range(15)},
                     'conda_record_sha256':{f'/manufactured/conda/package_{i:02}.json':'c'*64 for i in range(4)}}}
    toy = Toy(data)
    sequence = 0
    def persist(value: dict[str, Any]) -> None:
        nonlocal sequence
        entry._snapshot(tmp_path/f'{sequence:06}.json',value)
        sequence += 1
    def solve(fun: Any, x: Any, **kw: Any) -> Any:
        for _ in range(20):
            fun(x)
            kw['jac'](x)
            residual = fun(x)
        return fit(x,residual,nfev=40,njev=20,status=0)
    started = time.monotonic()
    result = core.solve(data,factory=toy,solver=solve,persist=persist,deadline_s=started+60)
    elapsed = time.monotonic()-started
    assert result['status'] == 'completed', result['first_error']
    assert result['native_evaluations'] == 285 and result['completed_arcs'] == 855
    paths = sorted(tmp_path.glob('*.json'))
    volume = sum(path.stat().st_size for path in paths)
    assert len(paths) == sequence and _read(paths[-1]) == result
    assert volume < 512*1024**2
    print(f'E26 artificial full budget: {sequence} snapshots, {volume} bytes, {elapsed:.3f}s including fsync')


def test_interrupted_snapshot_write_does_not_publish_truncated_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = tmp_path/'000000.json'
    entry._snapshot(first,{'rows':[]})
    def interrupted(path: Path, value: Any) -> None:
        path.write_bytes(b'{"rows":[')
        raise OSError('manufactured interrupted fsync')
    monkeypatch.setattr(cli,'_write',interrupted)
    with pytest.raises(OSError,match='interrupted fsync'):
        entry._snapshot(tmp_path/'000001.json',{'rows':[{'id':0}]})
    assert _read(first) == {'rows':[]}
    assert not (tmp_path/'000001.json').exists()
    assert (tmp_path/'000001.pending').read_bytes() == b'{"rows":['

_CONTINUATION_FACTORY = _FACTORY.replace(
    "scaled = [base+1000*(a-b) for base,a,b in zip(SEED['scaled_residual'],x,x0)]",
    "scaled = [10*(x[1]-x[0]**2),1-x[0],3.,4.,5.,6.]")


def _continuation_fixture(tmp_path: Path) -> tuple[Path, dict[str, bytes]]:
    from types import SimpleNamespace
    from space_nav import research_native_closure as core
    from space_nav import research_native_closure_audit as auditor
    path,_ = _fixture(tmp_path)
    old = _read(path)
    bundle = entry.load_bundle(path)
    factory_path = Path(old['native_factory']['path'])
    factory_path.write_text(_CONTINUATION_FACTORY.replace('__SEED__',repr(bundle['seed'])).replace('__FAIL__',repr('')))
    old['native_factory']['sha256'] = cli._digest(factory_path)
    x = [-1.2,1.,.5,-.25,-.125,.5]
    def solver(fun: Any, start: Any, **kw: Any) -> None:
        for i in range(20):
            fun(x)
            kw['jac'](x)
            if i:
                kw['callback'](SimpleNamespace(x=x))
            if i == 0:
                for _ in range(3):
                    fun(x)
        fun(x)
        kw['jac'](x)
        raise AssertionError('central cap was not applied')
    raw = core.solve(bundle,factory=entry._factory(old),solver=solver,deadline_s=time.monotonic()+60)
    assert raw['first_error'] == 'ValueError: E26 twenty central batches'
    assert len(raw['rows']) == 265 and raw['callbacks'][-1]['row_id'] == 251
    checked = auditor.audit(bundle,raw)
    base = raw['started_monotonic_s']-1.
    old.update(start_s=base,deadline_s=_deadline(base,1500.))
    prefix = 'episode/episode/'
    members: dict[str, bytes] = {}
    _put(members,'episode/request.json',old)
    _put(members,prefix+'result.json',raw)
    _put(members,prefix+'audit.json',checked)
    _put(members,prefix+'snapshots/000000.json',raw)
    parents = []
    at = raw['started_monotonic_s']-.2
    for phase,filename,limit in (('solve','result.json',1320.),('audit','audit.json',60.)):
        finished = raw['finished_monotonic_s']+.1 if phase == 'solve' else at+.1
        receipt = {'schema':'ariadna-e26-phase-v1','phase':phase,'passed':True,'first_error':None,
                   'request_sha256':_pin(old),'report_sha256':sha256(members[prefix+filename]).hexdigest(),
                   'start_s':at,'finished_s':finished,'deadline_s':_deadline(at,limit),
                   'episode_deadline_s':old['deadline_s'],'source_sha256':old['source_sha256']}
        claim = {'schema':'ariadna-e26-claim-v1','phase':phase,'request_sha256':_pin(old),
                 'start_s':at,'deadline_s':_deadline(at,limit)}
        parent = {'phase':phase,'start_s':at-.1,'finished_s':finished+.1,'deadline_s':_deadline(at,limit),
                  'process':{'exit_code':0},'completion_sha256':_pin(receipt),'report_sha256':receipt['report_sha256']}
        for suffix,value in (('completion.json',receipt),('claim.json',claim),('parent.json',parent)):
            _put(members,prefix+phase+'-'+suffix,value)
        _put(members,prefix+phase+'.stdout.log',receipt)
        members[prefix+phase+'.stderr.log'] = b''
        parents.append(parent)
        at = finished+.3
    end = {'schema':'ariadna-e26-episode-v1','status':'failed','passed':False,
           'first_error':'ValueError: E26 '+raw['first_error'],'request_sha256':_pin(old),
           'start_s':base+.1,'finished_s':at,'deadline_s':old['deadline_s'],
           'source_sha256':old['source_sha256'],'phases':parents,'scientific_acceptance':False,'model_adopted':False}
    _put(members,prefix+'episode-claim.json',{'schema':'ariadna-e26-episode-claim-v1',
         'request_sha256':_pin(old),'output':old['output'],'start_s':end['start_s'],'deadline_s':end['deadline_s']})
    _put(members,prefix+'episode-completion.json',end)
    _put(members,'episode/launcher.stdout.log',end)
    members['episode/launcher.stderr.log'] = b''
    caller = {'schema':'ariadna-e26-caller-v1','passed':False,'process':{'exit_code':2},'episode':end,
              'actual_stdout_matches_episode':True,'source_and_inputs_unchanged':True,
              'within_external_limit':True,'within_user_window':True,'request_sha256':_pin(old),
              'episode_sha256':_pin(end),'start_s':base,'returned_s':at+.1,'elapsed_s':at+.1-base}
    _put(members,'episode/caller-return.json',caller)
    _put(members,'launcher/caller.stdout.log',caller)
    members['launcher/caller.stderr.log'] = b''
    _put(members,'episode/caller-finalized.json',{'schema':'ariadna-e26-finalized-v1','passed':False,
         'within_external_limit':True,'within_user_window':True,'start_s':base,'finished_s':at+.2,
         'elapsed_s':at+.2-base,'caller_return_sha256':_pin(caller)})
    _put(members,'launcher/process-observation.json',{'schema':'ariadna-e26-external-process-observation-v1',
         'observed_exit_code':2,'stdout_sha256':_pin(caller),'stderr_sha256':sha256(b'').hexdigest(),
         'started_s':base-.1,'finished_s':at+.3,'elapsed_s':at+.3-(base-.1),'command':['manufactured-caller']})
    _put(members,'episode/preflight.json',{'schema':'ariadna-e26-preflight-v1','status':'passed',
         'source_and_inputs_unchanged':True,'no_new_scientific_work':True,'request_sha256':_pin(old),
         'provenance':raw['provenance'],'native_factory_sha256':old['native_factory']['sha256']})
    members['review/saved-review.py'] = b'raise AssertionError("archived reviewer must never execute")\n'
    _put(members,'review/saved-review.json',{'schema':'ariadna-e26-saved-review-v1',
         'status':'consistent-partial-evidence','first_error':None,'originals_unchanged':True,
         'source_and_inputs_unchanged':True,'episode_passed':False,'complete_external_success':False,
         'confirmed_closure':False,'request_sha256':_pin(old),'result_sha256':_pin(raw),
         'audit_sha256':_pin(checked),'bundle_sha256':raw['bundle_sha256'],
         'preflight_sha256':sha256(members['episode/preflight.json']).hexdigest(),
         'review_source_sha256':sha256(members['review/saved-review.py']).hexdigest(),
         'outer_original_sha256':{'/manufactured/e26-0378-'+name:sha256(members['launcher/'+name]).hexdigest()
             for name in ('caller.stdout.log','caller.stderr.log','process-observation.json')},
         'original_sha256':{name.removeprefix('episode/'):sha256(value).hexdigest()
                            for name,value in members.items() if name.startswith('episode/')}})
    seed = tmp_path/'partial-e26.zip'
    seed_pin = _close(seed,members,'ariadna-e26-closed-native-evidence-v1',
                      input_capsule_sha256={role:record['sha256'] for role,record in old['capsules'].items()})
    start = time.monotonic()
    request = deepcopy(old)
    request.update(method=entry.CONTINUATION_METHOD,capsules={'original':old['capsules']['original'],
                   'seed':{'path':str(seed),'sha256':seed_pin}},output=str(tmp_path/'e27'),
                   start_s=start,deadline_s=_deadline(start,1500.),source_sha256=archive._sources())
    path.write_bytes(cli._bytes(request))
    return path,members


def test_continuation_cold_status0_returns_and_replays_new_seed(tmp_path: Path) -> None:
    path,_ = _continuation_fixture(tmp_path)
    request = _read(path)
    before = {role:Path(record['path']).read_bytes() for role,record in request['capsules'].items()}
    bundle = entry.load_bundle(path)
    assert bundle['method'] == entry.CONTINUATION_METHOD and bundle['seed']['id'] == 251
    assert bundle['provenance']['continuation_row_sha256'] == _pin(bundle['seed'])
    actual = _invoke(path)
    assert actual.returncode == 0, actual.stdout+actual.stderr
    output = Path(request['output'])
    raw,checked = _read(output/'result.json'),_read(output/'audit.json')
    assert raw['method'] == entry.CONTINUATION_METHOD and raw['solver_settings']['max_nfev'] == 18
    assert raw['optimizer']['status'] == 0 and raw['optimizer']['nfev'] == raw['objective_requests'] == 18
    assert raw['termination'] == 'solver-limit' and raw['status'] == 'completed'
    assert len(raw['jacobians']) <= 18 and raw['final_resources_verified'] is True
    assert raw['verification']['returned_repeat_id'] is not None
    assert raw['verification']['center_last_id'] is not None and raw['verification']['seed_last_id'] is not None
    assert raw['rows'][0]['parameters_hex'] == bundle['seed']['parameters_hex']
    assert checked['passed'] is True and checked['confirmed_closure'] is False
    assert checked['global_seed'] is not None and checked['completion_status'] == 'completed'
    assert all(Path(request['capsules'][role]['path']).read_bytes() == value for role,value in before.items())


@pytest.mark.parametrize('damage', ['callback','callback-words','probe','best','raw-status','raw-count','audit',
                                    'claim','parent','stdout','caller','outer','review','original','settings','mass','preflight','review-source'])
def test_continuation_refuses_reidentified_partial_or_seed_forgeries(tmp_path: Path, damage: str) -> None:
    path,members = _continuation_fixture(tmp_path)
    request = _read(path)
    rawname = 'episode/episode/result.json'
    names = {'audit':'episode/episode/audit.json','claim':'episode/episode/solve-claim.json',
             'parent':'episode/episode/solve-parent.json','stdout':'episode/episode/solve.stdout.log',
             'caller':'episode/caller-return.json','outer':'launcher/process-observation.json',
             'review':'review/saved-review.json','original':'episode/request.json',
             'preflight':'episode/preflight.json','review-source':'review/saved-review.json'}
    name = names.get(damage,rawname)
    value = json.loads(members[name])
    if damage == 'callback':
        value['callbacks'][-1]['row_id'] = 264
    elif damage == 'callback-words':
        value['callbacks'][-1]['parameters_hex'][0] = 0.0.hex()
    elif damage == 'probe':
        value['rows'][251]['role'] = 'probe'
    elif damage == 'best':
        value['selected_row_id'] = value['best_objective_id']
    elif damage == 'raw-status':
        value['status'] = 'completed'
    elif damage == 'raw-count':
        value['objective_requests'] = 25
    elif damage == 'audit':
        value['passed'] = False
    elif damage == 'claim':
        value['request_sha256'] = '0'*64
    elif damage == 'parent':
        value['process']['exit_code'] = 2
    elif damage == 'stdout':
        value['passed'] = False
    elif damage == 'caller':
        value['passed'] = True
    elif damage == 'outer':
        value['observed_exit_code'] = 0
    elif damage == 'review':
        value['originals_unchanged'] = False
    elif damage == 'preflight':
        value['source_and_inputs_unchanged'] = False
    elif damage == 'review-source':
        value['review_source_sha256'] = '0'*64
    elif damage == 'original':
        value['capsules']['original']['sha256'] = '0'*64
    elif damage == 'settings':
        value['rows'][251]['settings'] = {'wrong':True}
    else:
        value['rows'][251]['boundary_masses_kg'][1] -= .1
    _put(members,name,value)
    old = json.loads(members['episode/request.json'])
    request['capsules']['seed']['sha256'] = _close(Path(request['capsules']['seed']['path']),members,
        'ariadna-e26-closed-native-evidence-v1',input_capsule_sha256={role:record['sha256']
        for role,record in old['capsules'].items()})
    path.write_bytes(cli._bytes(request))
    with pytest.raises((ValueError,KeyError)):
        entry.load_bundle(path)
    assert not Path(request['output']).exists()


def test_scipy_pin_extension_preserves_legacy_three_file_request(tmp_path: Path) -> None:
    path,_ = _fixture(tmp_path)
    request = _read(path)
    request['scipy_source_sha256'] = {name:pin for name,pin in request['scipy_source_sha256'].items()
                                       if Path(name).name != '_differentiable_functions.py'}
    path.write_bytes(cli._bytes(request))
    assert 'method' not in entry.load_bundle(path)
    other = tmp_path/'continuation'
    other.mkdir()
    continuation,_ = _continuation_fixture(other)
    request = _read(continuation)
    request['scipy_source_sha256'] = {name:pin for name,pin in request['scipy_source_sha256'].items()
                                       if Path(name).name != '_differentiable_functions.py'}
    continuation.write_bytes(cli._bytes(request))
    with pytest.raises(ValueError,match='SciPy source inventory'):
        entry.load_bundle(continuation)


def test_continuation_cold_admission_does_not_import_producer_core(tmp_path: Path) -> None:
    path,_ = _continuation_fixture(tmp_path)
    code = """import importlib.abc
import sys
class BlockProducer(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'space_nav.research_native_closure':
            raise ImportError('manufactured unavailable producer core')
sys.meta_path.insert(0,BlockProducer())
from pathlib import Path
from space_nav.research_native_closure_cli import load_bundle
bundle = load_bundle(Path(sys.argv[1]))
assert bundle['method'] == 'native-trf-central-continuation-v1'
assert bundle['seed']['id'] == 251
assert 'space_nav.research_native_closure' not in sys.modules
print('independent admission passed')
"""
    actual = subprocess.run([sys.executable,'-I','-B','-c',code,str(path)],
                            capture_output=True,text=True,timeout=30)
    assert actual.returncode == 0, actual.stdout+actual.stderr
    assert actual.stdout.strip() == 'independent admission passed'


@pytest.mark.parametrize('damage', ['phase-order','episode-order','raw-clock'])
def test_continuation_refuses_rejoined_causal_clock_contradictions(tmp_path: Path, damage: str) -> None:
    path,members = _continuation_fixture(tmp_path)
    request = _read(path)
    prefix = 'episode/episode/'
    end = json.loads(members[prefix+'episode-completion.json'])
    solve = json.loads(members[prefix+'solve-parent.json'])
    audit = json.loads(members[prefix+'audit-parent.json'])
    if damage == 'phase-order':
        audit['start_s'] = solve['finished_s']-.05
        _put(members,prefix+'audit-parent.json',audit)
        end['phases'][1] = audit
    elif damage == 'episode-order':
        end['finished_s'] = audit['finished_s']-.05
    else:
        raw = json.loads(members[prefix+'result.json'])
        receipt = json.loads(members[prefix+'solve-completion.json'])
        claim = json.loads(members[prefix+'solve-claim.json'])
        receipt['start_s'] = claim['start_s'] = raw['started_monotonic_s']+.000001
        _put(members,prefix+'solve-completion.json',receipt)
        _put(members,prefix+'solve.stdout.log',receipt)
        _put(members,prefix+'solve-claim.json',claim)
        solve['completion_sha256'] = _pin(receipt)
        _put(members,prefix+'solve-parent.json',solve)
        end['phases'][0] = solve
    _put(members,prefix+'episode-completion.json',end)
    old = json.loads(members['episode/request.json'])
    request['capsules']['seed']['sha256'] = _close(Path(request['capsules']['seed']['path']),members,
        'ariadna-e26-closed-native-evidence-v1',input_capsule_sha256={role:record['sha256']
        for role,record in old['capsules'].items()})
    path.write_bytes(cli._bytes(request))
    message = 'historical raw within solve child clock' if damage == 'raw-clock' else 'historical causal phase and episode order'
    with pytest.raises(ValueError,match=message):
        entry.load_bundle(path)
