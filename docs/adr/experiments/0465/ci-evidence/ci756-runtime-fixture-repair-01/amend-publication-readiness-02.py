"""Clarify pending qualification wording without changing prior sealed evidence."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

r = Path(__file__).resolve().parent

def descriptor(p):
    raw = p.read_bytes()
    return {'path': str(p), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def write_new(p, value):
    with p.open('x') as f:
        f.write(json.dumps(value, indent=2, sort_keys=True) + '\n')

old = r / 'publication-readiness-01.json'
assert descriptor(old)['sha256'] == 'd6ce4764f11ff3d1e36b906af95ff9b586e51463f11b9a33a5592f8269cd6533'
value = json.loads(old.read_text())
value['schema'] = 'ariadna-ci756-test-fixture-publication-readiness-v2'
value['created_utc'] = datetime.now(timezone.utc).isoformat()
value['supersedes'] = descriptor(old)
value['sole_amendment'] = 'Clarify qualification inheritance as conditional future admission; no new source or test result.'
value['readiness']['Q_inheritance'] = 'Parent has independently accepted the source-level unchanged183 production and3collectors inheritance argument. Application to a new qualification requires actual successful current full exit, cleanup and Q retention. Current full/Q completion is NOT asserted by this report.'
value['readiness']['current_full_Q_retention_claim'] = False
write_new(r / 'publication-readiness-02.json', value)
manifest = json.loads((r / 'safe-evidence-members-01.json').read_text())
manifest['schema'] = 'ariadna-ci756-curated-completed-evidence-v2'
manifest['supersedes'] = descriptor(r / 'safe-evidence-members-01.json')
manifest['amendment'] = 'Original113 members unchanged; add explicit conditional qualification wording and completed original report producer evidence.'
added = [r / 'publication-readiness-02.json', Path(__file__).resolve(), r / 'safe-evidence-members-01.json']
prefix = r / 'publication-readiness-build-01'
process = json.loads(Path(str(prefix) + '.process.json').read_text())
assert process['returncode'] == process['raw_wait_status'] == 0
for name in ('stdout', 'stderr'):
    p = Path(str(prefix) + '.' + name)
    assert descriptor(p)['sha256'] == process[name + '_sha256']
    added.append(p)
added.append(Path(str(prefix) + '.process.json'))
for p in added:
    row = descriptor(p)
    row['path'] = p.relative_to(r).as_posix()
    manifest['members'].append(row)
manifest['members'].sort(key=lambda v: v['path'])
write_new(r / 'safe-evidence-members-02.json', manifest)
print(json.dumps({'report': descriptor(r / 'publication-readiness-02.json'), 'manifest': descriptor(r / 'safe-evidence-members-02.json'), 'members': len(manifest['members']), 'bytes': sum(v['bytes'] for v in manifest['members'])}, sort_keys=True))
