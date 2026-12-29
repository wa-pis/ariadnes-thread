"""Pin exact retained operands before retrospective update replay."""
from pathlib import Path
import hashlib,json
O=Path(__file__).parent;C=Path('/Users/agrudin/ariadna/e46-convergence-analysis-20261229');R=Path('/Users/agrudin/dev/my/ariadna');B=O.parent.parent
seen={}
def read(p):
 raw=p.read_bytes();seen[str(p)]={'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()};return json.loads(raw)
def small(row):return {k:row[k] for k in ('left_state_hex','right_state_hex','residual')}
manifest=read(C/'MANIFEST.json');pins={x['path']:x for x in manifest['files']}
def retained(name):
 p=C/name;v=read(p);assert seen[str(p)]['sha256']==pins[name]['sha256'];return v
initial=retained('snapshots/recovery/initial.json');events=[]
for i in range(4):
 event=retained(f'snapshots/recovery/events/event-{i:08d}.json');assert event['result']['confirmed'] is True
 model=event['next_model'];assert model['inputs']['secant_fidelity']=='H-to-H'
 events.append({'event':i,'candidate':event['candidate'],'t3':event['t3'],'inputs':model['inputs'],'expected_matrices':{k:model[k] for k in ('fine','coarse')}})
gate=retained('snapshots/0445/campaign/nodes/node-00000000/attempts/attempt-00000000/gate.json')
rows=[small(retained(f'snapshots/0445/campaign/observations/case-{i:08d}/observation.json')) for i in [0,*range(2,30)]]
current=read(R/'docs/adr/experiments/0460/observed-e46.json');proposal=read(B/'optimization/cold-final-03/proposal/proposal.json');study=read(B/'optimization/cold-final-03/first-study-verification.json');protocol=read(O/'protocol.json')
assert len(proposal['sources'])==181
for path,pin in proposal['sources'].items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==pin
value={'protocol_descriptor':seen[str(O/'protocol.json')],'initial':initial,'E41_rows':rows,'E41_model':gate['model'],'accepted_secants':events,'heldout_observed':current['model'],'baseline':current['baseline'],'fixed_directions':{str(row['radius']):row['proposal']['offset_hex'] for row in study['records'] if row['radius'] in (1.5,2.)},'source_map':proposal['sources'],'selected_proposal_descriptor':seen[str(B/'optimization/cold-final-03/proposal/proposal.json')],'descriptors':list(seen.values()),'scope':protocol['scope'],'new_physical_integrations':0,'claims':0}
with (O/'inputs.json').open('x') as stream:json.dump(value,stream,sort_keys=True,indent=2);stream.write('\n')
p=O/'inputs.json';print(json.dumps({'input':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'retained_files':len(seen),'accepted_H_to_H':len(events)},sort_keys=True))
