"""Cold ADR0416 entry, saved-only artificial audit and archive refusal tests."""

from collections.abc import Callable
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import Any
from zipfile import ZipFile

import pytest

from space_nav.research_departure_grid.entry import GridAdmissionError, admit

_METHOD = 'fixed-command-common-entry-departure-v1'
_PROFILES = ('precision-fixed-origin-rkdp87-t2-v1','precision-fixed-origin-rkdp87-t3-v1')
_ROLES = ('departure-t2','departure-t3')
_COUNTERS = {'attempted_arcs':2,'completed_arcs':2,'control_attempts':0,'evaluations_attempted':2}
_ZERO = {'equal':True,'delta_s_hex':(0.).hex()}
_UNITS = {'mass':'kg','orientation':'J2000','origin':'SSB','position':'m','velocity':'m/s',
          'time_scale':'TDB seconds since J2000'}
_FLAGS = dict.fromkeys(('scientific_acceptance','model_adopted','continuous_safety_verified'),False)
_PARENT = 'ariadna-0415-powered-departure-'


def _json(value: object) -> bytes:
    return json.dumps(value,sort_keys=True,allow_nan=False).encode()


def _sha(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def _clock(value_s: Fraction | int) -> str:
    return float(978000000+value_s).hex()


def _state(t: Fraction, axis: int) -> list[str]:
    speed = 30000+axis*Fraction(3,100000)
    return [float(v).hex() for v in (speed*t, 3*t*t, 0, speed, 6*t, 0, 2000-t)]


def _fixture(root: Path, mutate: Callable[[list[dict[str,Any]],dict[str,Any]],None] | None = None
             ) -> tuple[Path,Path,tuple[str,str]]:
    span = 8
    timelines = tuple([Fraction(0)]+[Fraction(j,8) for j in range(1+2*axis,64,4)]+[Fraction(span)]
                      for axis in (0,1))
    entry = {'initial_epoch_tdb_s_hex':_clock(0),'scheduled_end_epoch_tdb_s_hex':_clock(span),
             'origin_name':'AriadnaResearchOrigin0','origin_position_m_hex':[float(1e8).hex(),(0.).hex(),(0.).hex()],
             'initial_local_state_si_hex':_state(Fraction(0),0)}
    # Match all seven ignition words; the small separation starts after ignition.
    def state(t: Fraction, axis: int) -> list[str]:
        values = _state(t,0)
        values[0] = float(Fraction.from_float(float.fromhex(values[0]))+axis*Fraction(1,150000)*t*t).hex()
        values[3] = float(Fraction.from_float(float.fromhex(values[3]))+axis*Fraction(2,150000)*t).hex()
        return values

    assert state(Fraction(0),1) == entry['initial_local_state_si_hex']
    identity = {'method':_METHOD,'origin_mode':'fixed-origin'}
    controls = [(0.).hex(),(0.).hex(),float(span).hex()]
    plan = {**identity,'departure_entry':entry,'profile_ids':list(_PROFILES),'controls_hex':controls,'units':_UNITS}
    request = {**identity,'data_profile':'synthetic-qualification'}
    rows = []
    inputs: dict[str,Any] = {'request':request,'departure_entry':entry,'departure_baselines':{}}
    for i,ts in enumerate(timelines):
        samples = [{'epoch_tdb_s_hex':_clock(t),'local_si_hex':state(t,i)} for t in ts]
        cutoff = state(ts[-1],i)
        trace = {'intervals_s_hex':[float(b-a).hex() for a,b in zip(ts,ts[1:])],
                 'terminal_epoch_tdb_s_hex':_clock(span)}
        row = dict(id=i,index=i,role=_ROLES[i],profile=_PROFILES[i],actual_profile=_PROFILES[i],
                   outcome='completed',entry=entry,controls_hex=controls,thrust_enabled=True,
                   control_attempts=0,attempted_arcs=1,completed_arcs=1,scheduled_cutoff_time=dict(_ZERO),
                   local_end_si_hex=cutoff,end_si_hex=cutoff,history=samples,step_trace=trace)
        rows.append(row)
        inputs['departure_baselines'][_PROFILES[i]] = dict(local_end_si_hex=cutoff,end_si_hex=cutoff,
                                                         terminal_epoch_tdb_s_hex=_clock(span))
    if mutate is not None:
        mutate(rows,inputs)
    by_epoch = [{t:i for i,t in enumerate(ts)} for ts in timelines]
    merge = []
    for t in sorted(set(timelines[0]+timelines[1])):
        a,b = (axis.get(t) for axis in by_epoch)
        merge.append([a,b,_ZERO['delta_s_hex'] if a is not None and b is not None else None])
    members = {'run/'+name+'.json':_json(value) for name,value in
               (('plan',plan),('request',request),('input',inputs))}
    all_refs: list[dict[str,str]] = []

    def record(kind: str,payload: dict[str,Any]) -> dict[str,str]:
        i = len(all_refs)
        name = f'records/{i:012d}.json'
        raw = _json({'schema':'ariadna-precision-campaign-record-v1','sequence':i,'kind':kind,
                     'previous_sha256':all_refs[-1]['sha256'] if all_refs else None,'payload':payload})
        members['run/'+name] = raw
        ref = {'path':name,'sha256':_sha(raw)}
        all_refs.append(ref)
        return ref

    for i,row in enumerate(rows):
        point = {'id':i,'index':i,'role':_ROLES[i],'profile':_PROFILES[i],'controls_hex':controls}
        r = record('attempt',{'profile_id':_PROFILES[i],'repeat_index':0,'point':point})
        record('row',{'attempt':r,'row':row,'error':None})
    decision = record('decision',{'time':{'start':_ZERO,'end':_ZERO,'merge':merge}})
    result = {**identity,**_FLAGS,'qualification_only':True,'records':5,'counters':_COUNTERS,
              'status':'completed','termination':'departure-compared','first_error':None,'repeats_exact':{},
              'rows':all_refs[1:4:2],'decisions':[decision],'last_record_sha256':decision['sha256'],
              'plan_sha256':_sha(members['run/plan.json']),'input_sha256':_sha(members['run/input.json'])}
    members['run/result.json'] = _json(result)
    audit = {**identity,**_FLAGS,'complete':True,'passed':True,'coeval':True,'records':5,'first_error':None,
             'historical_cutoff_reproduced':True,'archive_replay':dict.fromkeys(_ROLES,True),
             'result_sha256':_sha(members['run/result.json']), 'plan_sha256':result['plan_sha256'],
             'input_sha256':result['input_sha256']}
    members['run/audit.json'] = _json(audit)
    members['run/completion.json'] = _json({**identity,**_FLAGS,'passed':True,'first_error':None,
                                           'result_sha256':audit['result_sha256'],
                                           'audit_sha256':_sha(members['run/audit.json'])})
    members['cold-audit.json'] = _json({'audit':audit,'agrees_with_original':True,'scientific_calls':0})
    members['independent.json'] = _json({'counters':_COUNTERS,'review_passed':True,'verification_error':None,
                                         'historical_cutoff_reproduced':True,'scientific_calls':0})
    manifest = {'schema':_PARENT+'evidence-v1','members':{
        key:{'sha256':_sha(raw),'bytes':len(raw)} for key,raw in members.items()}}
    archive,outcome = root/'capsule.zip',root/'outcome.json'
    with ZipFile(archive,'x') as z:
        for name,raw in members.items():
            z.writestr(name,raw)
        z.writestr('manifest.json',_json(manifest))
    archive_raw = archive.read_bytes()
    q = {**identity,**_FLAGS,'schema':_PARENT+'outcome-v1','experiment':'E29.47','process_passed':True,
         'audit_complete':True,'artifact_audit_passed':True,'coeval':True,'historical_cutoff_reproduced':True,
         'first_error':None,'entry':entry,'records':5,'status':'completed','termination':'departure-compared',
         'counters':_COUNTERS,'archive_replay':audit['archive_replay'],'native_time_comparison':dict.fromkeys(('start','end'),_ZERO),
         'evidence':{'sha256':_sha(archive_raw),'bytes':len(archive_raw),'members':len(members)+1},
         'receipt_sha256':{k:_sha(members[k]) for k in ('run/result.json','run/audit.json','run/completion.json',
                                                      'cold-audit.json','independent.json')}}
    outcome.write_bytes(_json(q))
    return outcome,archive,(_sha(outcome.read_bytes()),_sha(archive_raw))


_COLD = '''
import importlib.abc, runpy, sys
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):
            raise AssertionError('forbidden import: '+name)
        if sys.argv[1] == 'audit' and name == 'space_nav.research_departure_grid.math':
            raise AssertionError('audit imported producer')
sys.meta_path.insert(0, Guard())
runpy.run_module('space_nav.research_departure_grid',run_name='__main__')
'''


def _cold(operation: str, fixture: tuple[Path,Path,tuple[str,str]], destination: Path, *args: str,
          retained: bool = False) -> subprocess.CompletedProcess[str]:
    outcome,archive,pins = fixture
    return subprocess.run([sys.executable,'-I','-B','-c',_COLD,operation,
                           '--outcome',str(outcome),'--capsule',str(archive),'--output',str(destination),
                           *(() if retained else ('--artificial-pins',*pins)),*args],
                          capture_output=True,text=True,check=False)


def test_departure_grid_artificial_cold_compare_and_independent_audit(tmp_path: Path) -> None:
    inputs = _fixture(tmp_path)
    check, witness, report = (tmp_path/name for name in ('check.json','witness.json','audit.json'))
    before = tuple(p.read_bytes() for p in inputs[:2])
    for cmd,out,*args in (('check',check),('compare',witness),('audit',report,'--witness',str(witness))):
        call = _cold(cmd,inputs,out,*args)
        assert call.returncode == 0,call.stderr
    w = json.loads(witness.read_bytes())
    assert json.loads(check.read_bytes())['evaluated_grid'] is False
    assert w['scientific_calls'] == w['integrations'] == w['spice_queries'] == 0
    assert [row['elapsed_s'] for row in w['witness']['samples']] == list(range(1,8))
    assert w['witness']['localization']['bracket_elapsed_s'] == ['3','4']
    assert json.loads(report.read_bytes())['audit']['checked_samples'] == 7
    assert tuple(p.read_bytes() for p in inputs[:2]) == before
    again = _cold('compare',inputs,witness)
    assert again.returncode == 2 and witness.read_bytes() == _json_file(w)


def _json_file(value: object) -> bytes:
    return _json(value)+b'\n'


def test_departure_grid_cold_audit_rejects_modified_witness(tmp_path: Path) -> None:
    inputs = _fixture(tmp_path)
    witness, report = (tmp_path/key for key in ('witness.json','audit.json'))
    run = _cold('compare',inputs,witness)
    assert run.returncode == 0,run.stderr
    w = json.loads(witness.read_bytes())
    w['witness']['localization']['bracket_elapsed_s'] = ['1','2']
    witness.write_bytes(_json(w))
    check = _cold('audit',inputs,report,'--witness',str(witness))
    assert check.returncode == 2 and not report.exists()


def test_departure_grid_retained_route_requires_separate_authorization(tmp_path: Path) -> None:
    fake = _fixture(tmp_path)
    dst = tmp_path/'unsent.json'
    for command, args in (
        ('compare', ()), ('audit', ('--witness', str(tmp_path/'not-authorized.json'))),
    ):
        check = _cold(command,fake,dst,*args,retained=True)
        assert check.returncode == 2, check.stderr
        assert 'separate E29.50 authorization' in check.stderr and not dst.exists()
    check = _cold('check',fake,dst,retained=True)
    assert check.returncode == 2 and 'immutable parent pins' in check.stderr and not dst.exists()


def test_departure_grid_capsule_tamper_fails_before_grid(tmp_path: Path) -> None:
    o,z,pins = _fixture(tmp_path)
    z.write_bytes(z.read_bytes()+b'integrity error')
    with pytest.raises(GridAdmissionError,match='immutable parent pins'):
        admit(o,z,pins,retained=False)


def test_departure_grid_rehashed_bad_replay_still_rejected(tmp_path: Path) -> None:
    def mutate(rows: list[dict[str,Any]], inputs: dict[str,Any]) -> None:
        inputs['departure_baselines'][rows[0]['profile']]['end_si_hex'] = [(1.).hex()]*7

    o,z,pins = _fixture(tmp_path,mutate)
    with pytest.raises(GridAdmissionError,match='exact archival replay'):
        admit(o,z,pins,retained=False)


def test_departure_grid_contradictory_time_stops_before_interpolation(tmp_path: Path) -> None:
    def mutate(rows: list[dict[str,Any]], inputs: dict[str,Any]) -> None:
        rows[0]['step_trace']['intervals_s_hex'][0] = (0.25).hex()

    inputs = _fixture(tmp_path,mutate)
    witness, report = (tmp_path/key for key in ('refusal.json','audit.json'))
    run = _cold('compare',inputs,witness)
    assert run.returncode == 0,run.stderr
    assert json.loads(witness.read_bytes())['witness']['status'] == 'unresolved-time-contract'
    review = _cold('audit',inputs,report,'--witness',str(witness))
    assert review.returncode == 0,review.stderr
    assert json.loads(report.read_bytes())['audit']['time_axes_admitted'] is False
