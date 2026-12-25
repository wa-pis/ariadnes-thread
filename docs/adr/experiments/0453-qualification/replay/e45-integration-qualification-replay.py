"""One cold receipt-only replay; never invoke retained audit/run/preflight claims."""
from __future__ import annotations

import hashlib
from importlib.abc import MetaPathFinder
import json
from pathlib import Path
import resource
import sys
import tempfile
import time


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):
            raise AssertionError('receipt replay imported science: '+fullname)


sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode
from space_nav.research_native_epoch import ignition_entry, ignition_workflow
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256

repo = Path('/Users/agrudin/dev/my/ariadna')
evidence = repo/'docs/adr/experiments/0453-qualification'
qualification = repo/'docs/adr/experiments/0453-integrated-ignition-qualification.json'
out = Path(sys.argv[1])
start, cpu = time.monotonic(), time.process_time()
before = sorted(str(p) for p in Path(tempfile.gettempdir()).glob('ariadna-e45-*.claim'))
boundary = ignition_workflow.NativeBoundary()
bundle = boundary.saved(repo)
expected = ignition_entry.inventory(repo, boundary, bundle)
assert expected == json.loads((evidence/'inventory.json').read_bytes())
raw = qualification.read_bytes()
pin = hashlib.sha256(raw).hexdigest()
value, authority, reviewed = ignition_entry.receipt(raw, pin, expected, bundle, repo)
assert expected == ignition_entry.inventory(repo, boundary, boundary.saved(repo))
after = sorted(str(p) for p in Path(tempfile.gettempdir()).glob('ariadna-e45-*.claim'))
assert before == after
assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)
result = {
    'schema':'ariadna-e45-guarded-qualification-replay-v1',
    'artifact_valid':True,'qualified':True,'qualification_sha256':pin,
    'controlled_audit':value['controlled_audit'], 'source_review_sha256':reviewed['review_sha256'],
    'terminal_bridge_sha256':authority['canonical_record_sha256'],
    'science_imports':0,'scientific_import_guard_roots':['tudatpy','spiceypy','numpy','scipy'],
    'isolated_process':True,'bytecode_writes':False,'claims_unchanged':True,
    'retained_mission_dispatch':False,'retained_audit_claim_consumed':False,
    'physical_validation':False,'target_closure':False,
    'replay_script_sha256':file_sha256(Path(__file__)),
    'elapsed_s':time.monotonic()-start,'cpu_s':time.process_time()-cpu,
    'maximum_resident_set_size_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    'rss_definition':'RUSAGE_SELF on Darwin, bytes',
}
with out.open('xb') as stream:
    stream.write(encode(result))
print(json.dumps({'qualified':True,'qualification_sha256':pin,'elapsed_s':result['elapsed_s'],
                  'science_imports':0,'claims_unchanged':True}))
