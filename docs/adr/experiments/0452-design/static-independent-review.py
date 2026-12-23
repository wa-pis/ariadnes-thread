"""Static saved-reference and integer/Fraction schedule review; no science imports."""
import gzip,hashlib,json,math,struct
from fractions import Fraction as F
from pathlib import Path
repo=Path('/Users/agrudin/dev/my/ariadna'); ip=Path('/private/tmp/e45-static-design-inputs.json'); pp=Path('/private/tmp/e45-static-ignition-plan.json.gz')
read=lambda p: json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=read(ip); raw=gzip.decompress(pp.read_bytes()); plan=json.loads(raw)
assert v['schema']=='ariadna-e45-design-inputs-static-v1'
assert v['base_revision']=='684f8f5a97c3ad73d42d0c178634a27d6c39f77e'
authority=repo/v['reference_authority_path']; assert sha(authority)==v['reference_authority_sha256']=='1258c686886de592781d6fc4621d06cf9dd255b07bc9616983b7521b62736c86'
retention=read(authority); assert len(v['pins'])==18
for name,pin in v['pins'].items():
    assert sha(repo/name)==pin
    relative=name.removeprefix('docs/adr/experiments/0445/')
    assert retention['digests'][relative]==pin
    assert 'case-00000030' in name or 'case-00000031' in name
trialpaths=[repo/f'docs/adr/experiments/0445/campaign/observations/case-{i:08}/pair/trial.json' for i in (30,31)]
assert sha(trialpaths[0])==sha(trialpaths[1])=='e8a980c426dc52d546cb2ad65c8777d3a643532020dddd027523a344d9d60f78'
trial=read(trialpaths[0]); assert plan['trial']==trial
for role,n in (('T2',30),('T3',31)):
    r=v['references'][role]; root=repo/f'docs/adr/experiments/0445/campaign/observations/case-{n:08}'
    assert r['case']==n and r['trial']==trial and r['profile']==f'precision-fixed-origin-rkdp87-{role.lower()}-v1'
    context=read(root/'context.json'); assert sha(root/'context.json')==r['original_context_sha256']
    assert r['old_source_pins']==context['manifest']['sources']
    for i,field in ((0,'burn_end7_hex'),(1,'day_end7_hex'),(2,'ignition_end7_hex')):
        a=json.loads(gzip.decompress((root/f'pair/left/arc-{i}.json.gz').read_bytes()))
        assert a['complete'] is True and a['end']==a['history'][-1]['vehicle']==r[field]
    right=json.loads(gzip.decompress((root/'pair/right/arc.json.gz').read_bytes()))
    assert right['status']=='complete' and right['error'] is None
    assert right['entry']==r['reverse_entry7_hex'] and right['end']==right['history'][-1]['vehicle']==r['reverse_ignition7_hex']
assert v['references']['T2']['reverse_entry7_hex']==v['references']['T3']['reverse_entry7_hex']
assert read(repo/'docs/adr/experiments/0445/campaign/observations/case-00000031/case.json')['frozen']==v['references']['T2']['reverse_entry7_hex']
meta=v['plan']; assert meta['path']==pp.name and sha(pp)==meta['sha256']=='1933c97fa912f3f46831abad0c8d7d8de26cd888a133a7f63aa7f40b2e49581d'
assert len(pp.read_bytes())==meta['bytes']==87329 and len(raw)==meta['uncompressed_bytes']==1823904
assert hashlib.sha256(raw).hexdigest()==meta['canonical_uncompressed_sha256']=='dbff439062c31509fc693f2377a61b4736448020b18f11efd1382c0d475da8cb'
assert raw==(json.dumps(plan,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')
E=[F(float.fromhex(w)) for w in trial['epochs']]
assert E[0]<E[1]<E[2]<E[3]<E[4]
def construct(epoch):
    h=epoch//3600
    assert math.floor(float(epoch/3600))==h
    s=epoch-h*3600; f=float(s)
    assert F(f)==s and 0<=s<3600
    return {'full_hours':h,'seconds_into_hour_hex':f.hex()},s
for label,epoch in zip(('start','cutoff','day','ignition','finish'),E):
    d,s=construct(epoch); p=v['native_constructors'][label]
    assert p['full_hours']==d['full_hours'] and p['seconds_into_hour_hex']==d['seconds_into_hour_hex']
    assert F(p['seconds_rational'])==s and F(p['total_rational'])==epoch
    assert p['remainder_even_significand'] is (struct.unpack('>Q',struct.pack('>d',float(s)))[0]%2==0)
expected=[]
def add(logical,name,coast,slot,start,stop,kind):
    target,_=construct(stop)
    expected.append({'index':len(expected),'logical_arc':logical,'name':name,'coast_ordinal':coast,'origin_slot':slot,'start_epoch_tdb_s_hex':float(start).hex(),'end_epoch_tdb_s_hex':float(stop).hex(),'endpoint_kind':kind,'target_native':target})
add('departure-burn','departure-burn',0,0,E[0],E[1],'original-burn')
for logical,slot,start,stop in (('day-coast',1,E[1],E[2]),('transit-coast',3,E[2],E[3])):
    previous=start; ordinal=0
    first=start//3600+1; last=stop//3600
    for h in range(first,last+1):
        boundary=F(h*3600)
        assert previous<boundary<=stop
        ordinal+=1;add(logical,f'{logical}-{ordinal:04}',ordinal,slot,previous,boundary,'exact-hour');previous=boundary
    if previous<stop:
        ordinal+=1;add(logical,f'{logical}-{ordinal:04}',ordinal,slot,previous,stop,'final-same-hour-even')
assert expected==plan['segments'] and len(expected)==plan['segments_per_complete_profile']==4398
assert plan['native_attempts_if_both_profiles_complete']==meta['two_profile_native_attempts_if_complete']==8796
assert plan['execution_authority'] is plan['physical_validation'] is plan['target_closure'] is False
assert plan['profiles']==['precision-fixed-origin-rkdp87-t2-v1','precision-fixed-origin-rkdp87-t3-v1']
assert all(F(float.fromhex(a['end_epoch_tdb_s_hex']))==F(float.fromhex(b['start_epoch_tdb_s_hex'])) for a,b in zip(expected,expected[1:]))
for row in expected[1:]:
    a,b=[F(float.fromhex(row[k])) for k in ('start_epoch_tdb_s_hex','end_epoch_tdb_s_hex')]
    assert 0<b-a<=3600
    if row['endpoint_kind']=='exact-hour': assert b%3600==0 and b//3600==a//3600+1
    else: assert a//3600==b//3600 and row['target_native']['seconds_into_hour_hex']!='0x0.0p+0'
counts={key:sum(row['logical_arc']==key for row in expected) for key in ('departure-burn','day-coast','transit-coast')}
assert counts=={'departure-burn':1,'day-coast':24,'transit-coast':4373}
assert sum(x['endpoint_kind']=='exact-hour' for x in expected)==meta['whole_hour_stops']==4395
assert sum(x['endpoint_kind']=='final-same-hour-even' for x in expected)==meta['final_even_stops']==2
assert expected[24]['end_epoch_tdb_s_hex']==trial['epochs'][2] and expected[25]['start_epoch_tdb_s_hex']==trial['epochs'][2]
assert expected[-1]['end_epoch_tdb_s_hex']==trial['epochs'][3] and expected[-1]['target_native']=={'full_hours':276948,'seconds_into_hour_hex':'0x1.1e53b55300000p+9'}
assert expected[24]['target_native']=={'full_hours':272576,'seconds_into_hour_hex':'0x1.2dabd6ab00000p+11'}
assert struct.unpack('>Q',struct.pack('>d',float(E[3])))[0]%2==1
assert v['runtime_changes'] is v['runtime_tests_run'] is False and v['scientific_imported_modules']==[]
assert v['native_or_spice_calls']==v['optimizer_calls']==v['trajectory_integrations']==0
assert not any(k.split('.')[0] in ('numpy','scipy','tudatpy','spiceypy') for k in __import__('sys').modules)
print(json.dumps({'verdict':'PASS','input_sha256':sha(ip),'plan_gzip_sha256':sha(pp),'plan_raw_sha256':hashlib.sha256(raw).hexdigest(),'reference_pins':18,'identical_trial_sha256':sha(trialpaths[0]),'counts':counts,'per_profile':4398,'two_profiles':8796,'whole_hours':4395,'even_partial_stops':2,'common_frozen_T2_reverse_entry7':True,'ignition_absolute_word_odd':True,'ignition_native_remainder_even':True,'no_native_or_science_imports':True},indent=2,sort_keys=True))
