"""Retain the consumed E43 observation; no native imports or audit invocation."""
from pathlib import Path
from fractions import Fraction
import hashlib,json,subprocess
repo=Path('/Users/agrudin/dev/my/ariadna')
parent=Path(__file__).resolve().parent
dest=repo/'docs/adr/experiments/0449'
head='32c1d17e474ff6bd83830e2828f4ffd509510036'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def exclusive(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(raw)
def encode(value):return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()==head
assert not subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=all'],cwd=repo)
assert not dest.exists()
audit=read(parent/'run/audit.json')
assert audit['artifact_valid'] and audit['capture_complete'] and audit['terminal']['capture_complete']
assert audit['attempted_arcs']==2 and audit['prefix_match'] and not audit['target_closure']
assert len(audit['checks'])==6 and sum(x['epoch_gate_passed'] for x in audit['checks'])==5
assert audit['capture_first_failure']['ordinal']==5
capsules=audit['terminal']['capsules']
assert len(capsules)==2
for capsule in capsules:
    assert capsule['classification']=='source-consistent' and capsule['source_sequence_consistent']
    assert capsule['conditional_internal_attribution'] and not capsule['direct_internal_observation']
    assert capsule['witnesses']['original_saved_keys_unchanged']
day=capsules[1]['witnesses']['source_sequence']
delta=Fraction(1,2**41)
assert Fraction(day['scalar_rounding_error_s_rational'])==delta
assert Fraction(day['inplace_minus_scheduled_s_rational'])==delta
assert capsules[1]['witnesses']['observed_minus_modeled_s_rational']=='0'
assert Fraction.from_float(float.fromhex(day['scalar_step_hex']))-Fraction(day['mathematical_step_s_rational'])==delta
assert (Fraction.from_float(float.fromhex('0x1.040781ac501d5p+12'))+Fraction.from_float(float.fromhex(day['scalar_step_hex'])))/2==Fraction(day['mathematical_step_s_rational'])
assert audit['checks'][-1]['witnesses']['native_rounding_error_s']=='0'
for index in (0,1):
    assert (parent/f'run/flight/arc-{index}.json.gz').read_bytes()==(repo/f'docs/adr/experiments/0447/run/flight/arc-{index}.json.gz').read_bytes()
inv=read(parent/'run-invocation.json'); cold=read(parent/'audit-invocation.json')
assert inv['exit_code']==0 and inv['interruption'] is None and cold['first_error'] is None
assert not cold['forbidden_import_attempts'] and not cold['forbidden_imported_modules']
for source,name in ((Path('/private/tmp/e43-retained-numerical-review.txt'),'independent-numerical-review.txt'),
                    (Path('/private/tmp/e43-retained-custody-review.txt'),'independent-custody-review.txt'),
                    (Path('/private/tmp/e43-final-qualification-review.txt'),'qualification-final-review.txt')):
    assert source.is_file() and ('PASS' in source.read_text() or 'no material custody' in source.read_text()),source
    exclusive(parent/name,source.read_bytes())
exclusive(parent/'non-scientific-display-event.json',encode({
    'stage':'saved-only compact result preview before retention',
    'error_type':'TypeError','message':'Object of type dict_keys is not JSON serializable',
    'effect':'no files or scientific evidence changed; preview rendered after converting keys to a list',
    'native_or_audit_retry':False}))
raw_paths=sorted(p for p in parent.rglob('*') if p.is_file())
for source in raw_paths:
    assert not source.is_symlink()
    exclusive(dest/source.relative_to(parent),source.read_bytes())
manifest={'schema':'ariadna-e43-terminal-observation-retention-v1','qualified_head':head,
          'file_count':len(raw_paths),'bytes':sum(p.stat().st_size for p in raw_paths),
          'files':{p.relative_to(parent).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size} for p in raw_paths},
          'run_and_audit_consumed':True,'automatic_retry':False}
exclusive(dest/'retention.json',encode(manifest))
summary={'schema':'ariadna-e43-native-terminal-outcome-v1','stage':'E43.3','qualified_head':head,
 'qualification_sha256':sha(repo/'docs/adr/experiments/0448-native-terminal-qualification.json'),
 'design_sha256':sha(repo/'docs/adr/experiments/0448-terminal-time-design.json'),
 'retention_sha256':sha(dest/'retention.json'),'artifact_valid':True,'process_success':True,
 'capture_complete':True,'source_sequence_consistent':[True,True],
 'conditional_internal_attribution':[True,True],'direct_internal_observation':False,
 'native_gate_acceptance':[True,False],'strict_closure':False,'physical_validation':False,
 'prior_history_cause_proven':False,'epoch_repaired':False,'harmlessness_established':False,
 'original_first_refusal':audit['capture_first_failure'],'epoch_witnesses':6,'epoch_gate_passes':5,
 'fresh_burn_prefix_exact':True,'both_raw_scientific_arcs_equal_e42':True,
 'attempted_mission_arcs':2,'returned_complete_scientific_arcs':1,
 'terminal_history_counts':[16999,1228],'terminal_tail_ordinals':[[16997,16998],[1226,1227]],
 'source_sequences':[c['witnesses']['source_sequence'] for c in capsules],
 'mathematical_and_scalar_rounding_delta_s_rational':str(delta),
 'scalar_rounding_is_exact_midpoint_ties_to_even':True,
 'lower_scalar_neighbor_hex':'0x1.040781ac501d5p+12',
 'preflight':read(parent/'preflight-invocation.json'),'native_invocation':inv,'cold_audit':cold,
 'inner_process':{k:v for k,v in read(parent/'run/process.json').items() if k!='digests'},
 'retained_file_count_excluding_manifest':manifest['file_count'],'retained_bytes_excluding_manifest':manifest['bytes'],
 'ephemeris_query_count':None,'ephemeris_query_count_status':'not instrumented; arc count is not query count',
 'native_runs':1,'independent_cold_audits':1,'automatic_retry':False,
 'runtime_tests_repeated':False,'runtime_unchanged_since_qualified_commit':True,
 'independent_reviews_sha256':{name:sha(dest/name) for name in ('independent-numerical-review.txt','independent-custody-review.txt','qualification-final-review.txt')},
 'scientific_limits':'Source-consistent scalar-step mechanism under the qualified saved/internal copy bridge; modeled intermediates are not observed C++ internals. Original endpoint refuses; no repair, fit or M3 closure.',
 'next_step':'Prospective source-supported exact-endpoint construction design; no new native run, repair or optimizer is queued by this result.'}
outcome=repo/'docs/adr/experiments/0449-native-terminal-outcome.json'
exclusive(outcome,encode(summary))
print(json.dumps({'outcome_sha256':sha(outcome),'raw_file_count':manifest['file_count'],'raw_bytes':manifest['bytes'],'retention_sha256':sha(dest/'retention.json')},sort_keys=True))
