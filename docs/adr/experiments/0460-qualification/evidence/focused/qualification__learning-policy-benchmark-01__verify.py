"""Standard-library consistency/resource review of the retained benchmark."""
from pathlib import Path
import hashlib,json,math,re
O=Path(__file__).parent;P=O/'run-02';a=json.loads((O/'results.json').read_bytes());b=json.loads((P/'results.json').read_bytes())
def desc(p):return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
checks=[]
for row in b['policies']:
 for source,levels in row['metrics'].items():
  for level,metric in levels.items():
   for block,actual in enumerate(metric['all_columns_error_SI']):
    by_columns=math.hypot(*(x['error_SI'][block] for x in metric['column_errors']))
    by_groups=math.hypot(*(x[block] for x in metric['group_errors_SI'].values()))
    tolerance=4096*math.ulp(max(1.,actual))
    checks.append(abs(by_columns-actual)<=tolerance and abs(by_groups-actual)<=tolerance)
assert all(checks) and len(b['policies'])==12
assert a['policies']==b['policies'] and a['root_envelope']==b['root_envelope']
assert b['runtime']['nice']==19 and set(b['runtime']['blas_thread_env'].values())=={'1'}
assert all(all(row.values()) for row in b['legacy_four_updates_exact'])
text=(P/'stderr').read_text();match=re.search(r'([\d.]+) real\s+([\d.]+) user\s+([\d.]+) sys',text);assert match
rss=re.search(r'(\d+)\s+maximum resident set size',text);assert rss
resources={'wall_s_rounded':float(match[1]),'user_cpu_s_rounded':float(match[2]),'system_cpu_s_rounded':float(match[3]),'maximum_resident_set_size_bytes':int(rss[1]),'source':desc(P/'stderr'),'rounding':'Darwin time -l wall/CPU printed to0.01s; RSS integer bytes'}
checks={'schema':'ariadna-e47-retrospective-learning-verification-v1','run01_math_valid_but_runtime_protocol_passed':False,'run01_priority_denial_stderr':desc(O/'replay.stderr'),'run02_runtime_protocol_passed':True,'identical_scores_after_priority_fix':True,'all_group_column_frobenius_checks_passed':all(checks),'group_column_checks':len(checks),'canonical_accepted_updates_exact':True,'policy_rows':12,'source181_unchanged':b['source181_unchanged'],'first_proposal_unchanged':b['first_proposal_unchanged'],'resources':resources,'results':desc(P/'results.json'),'protocol':desc(O/'protocol.json'),'addendum':desc(O/'protocol-addendum.json'),'inputs':desc(O/'inputs.json'),'script':desc(P/'replay.py'),'new_physical_integrations':0,'claims':0,'qualified_production_change':False,'scope':'retrospective diagnostic; no source or physical claim'}
with (O/'verification.json').open('x') as s:json.dump(checks,s,indent=2,sort_keys=True);s.write('\n')
rows=[]
for row in b['policies']:
 metrics=row['metrics']['residual']['fine'];p,v=row['fixed_direction_scores']['1.5']['fine']['affine_direction_error_SI'];rows.append('| '+row['method']+' | '+format(metrics['all_columns_error_SI'][0],'.12g')+' | '+format(metrics['all_columns_error_SI'][1],'.12g')+' | '+format(p,'.12g')+' | '+format(v,'.12g')+' |')
summary='# Retrospective E47 learning-policy benchmark\n\nProtocol/addendum fixed before replay; four authentic accepted H-to-H secants, common saved E45 L-to-L bridge. All four canonical aggregate updates match saved matrices exactly. This is a known-data retrospective benchmark, not blinded prospective validation.\n\n| Method | Fine all-column p error, m/normalized axis | Fine v error, m/s/axis | Fixed rho1.5 p directional error, m | Fixed rho1.5 v directional error, m/s |\n| --- | --- | --- | --- | --- |\n'+'\n'.join(rows)+'\n\nStructured learning improves this benchmark modestly but leaves large errors. Old-root guard/damping mostly freezes a stale matrix; it must request validation rather than claim accuracy. Partial0–4 leaves5/6 stale. Directional/full comparators consume target information: exact fitted-direction/full-reference agreement is by construction, not independent success. Nearby other-direction errors remain substantial. No physical rank or nonlinear propagation guarantee follows.\n\nThe sandbox first run denied nice19 and remains retained. Identical run02 used verified nice19/single-thread BLAS and reproduced every score. Wall3.34s, user3.30s, system0.02s, RSS36,634,624bytes, from retained Darwin time-l output. No physical integrations, claims, checkout/proposal changes or328-sweep restart.\n\n[Results]('+str(P/'results.json')+'), [verification]('+str(O/'verification.json')+'), [protocol]('+str(O/'protocol.json')+'), [addendum]('+str(O/'protocol-addendum.json')+'), [raw resources]('+str(P/'stderr')+').\n'
with (O/'summary.md').open('x') as s:s.write(summary)
files=[desc(path) for path in sorted(O.rglob('*')) if path.is_file() and path.name!='members.json']
with (O/'members.json').open('x') as s:json.dump({'schema':'ariadna-e47-retrospective-learning-members-v1','files':files,'checkout_writes':False,'new_physical_integrations':0,'claims':0},s,indent=2,sort_keys=True);s.write('\n')
print(json.dumps(checks,sort_keys=True))
