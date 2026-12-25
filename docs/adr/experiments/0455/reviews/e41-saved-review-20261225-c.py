import collections,hashlib,json,math,pathlib,sys
from fractions import Fraction
ROOT=pathlib.Path('/Users/agrudin/dev/my/ariadna')
D=pathlib.Path('/private/tmp/ariadna-practical-m3-20261225')
P=D/'e41-saved-review-20261225-b.json'
j=json.loads(P.read_text())
C=ROOT/'docs/adr/experiments/0445/campaign'
all_rows=[]
for p in sorted((C/'observations').glob('*/observation.json')):
 all_rows.append((p.parent.name,json.loads(p.read_text())))
counts={}
for label,rows in [('all',all_rows),('first_stencil_T2',[(n,r) for n,r in all_rows if 2<=int(n[-8:])<=29])]:
 hashes=collections.defaultdict(list)
 for name,r in rows:
  for rel,h in r.get('raw_pair_sha256',{}).items():
   if rel.endswith('.json.gz'):hashes[h].append(name+'/'+rel)
 counts[label]={'compressed_arc_files':sum(map(len,hashes.values())),'distinct_compressed_arc_hashes':len(hashes),'duplicate_file_occurrences':sum(map(len,hashes.values()))-len(hashes),'repeated_groups':{h:group for h,group in hashes.items() if len(group)>1}}
j['reuse_options'][1]={'status':'existing whole-observation cache and final-confirmation prefix reuse only','item':'NativeObservations caches the whole trial/profile/frozen cutoff and reuses the archived original anchor. New-trial branch.fly always recomputes left and right branches. Confirmation separately reuses the exact forward prefix. No derivative branch cache exists in the current E41 dispatcher.'}
j['reuse_options'][2]['item']='For Mars azimuth/elevation/cutoff-phase changes with unchanged lunar controls and Mars duration, the entire forward lunar/coast branch is mathematically identical. Saved first-stencil raw files independently confirm all 12 such left branches equal the anchor byte-for-byte. Four Mars-duration probes share the exact burn/day prefix but shift the ignition endpoint. A branch cache bound to actual commands, epochs, source/resources, native state and mass can therefore avoid these duplicates. Lunar angle probes can share a reverse branch only if actual cutoff mass and complete right context match exactly; that must be verified, not assumed from the analytic mass law.'
j['reuse_observations']=counts
j['reuse_observations']['first_stencil_potential_prefix_reuse_with_available_anchor']={'naive_arcs':112,'already_identical_left_arcs':44,'fraction_avoided_if_correctly_reused':44/112,'remaining_arcs':68,'limitation':'Historical E41 original 3-left/1-right topology only. Reusing these authenticated byte-identical physical prefixes prospectively requires a new adapter/custody design. This does not supply E45 per-hour cost or prove a corresponding wall-time reduction.'}
j['norm_reconstruction_note']='Scientific seam norms use exact represented binary64 LEFT minus RIGHT endpoint operands before squaring. Using the stored already-rounded signed velocity differences shifts each accepted speed norm by one ULP. Version a external reviewer initially asserted equality to rounded-vector hypot and stopped; version b replaced only the reviewer oracle with Fraction endpoint subtraction plus Decimal square root. No project source/artifact changed or native calculation was invoked.'
j['scientific_interpretation']['unknown']+=' Cost of one accepted correction is not isolated: E41 aggregate includes its initial response, accepted point/profile check and partial next response. Peak RSS and per-observation durations are not present in the E41 process ledger.'
j['prior_external_verification']={'numerical_report':str(P),'sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'first_refused_script':str(D/'e41-saved-review-20261225-a.py'),'failure':'Incorrect external norm oracle applied math.hypot after rounded subtraction; corrected to the project scientific contract, with failed script preserved.'}
j['verifier_path']=str(pathlib.Path(__file__));j['verifier_sha256']=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
OUT=D/'e41-saved-review-20261225-c.json'
with OUT.open('x') as f:json.dump(j,f,indent=2,sort_keys=True);f.write('\n')
print(json.dumps({'report':str(OUT),'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'duplicate_arc_summary':{k:{kk:vv for kk,vv in v.items() if kk!='repeated_groups'} for k,v in counts.items()},'reusable_prefixes':j['reuse_observations']['first_stencil_potential_prefix_reuse_with_available_anchor']},indent=2))
