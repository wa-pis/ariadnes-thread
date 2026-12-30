"""Prepare one explicitly kicked qualification job, without retained authority."""
from pathlib import Path
import os
import plistlib
import sys

from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e41.continuation_recovery import durable_write, sync_directory
from space_nav.research_e47 import owner
from space_nav.research_e47.__main__ import sources

repo = Path('/Users/agrudin/dev/my/ariadna')
root = Path(__file__).resolve().parent
proof_path = Path(sys.argv[1]).resolve(strict=True)
proof = owner.qualification(repo, {'path': str(proof_path), 'sha256': file_sha256(proof_path)}, sources(repo))
output = root/'supervisor'
output.mkdir()
plan_path = output/'plan.json'
helper = Path(proof['helper_descriptor']['path'])
app = owner.identity(proof['scope']['interactive_app_identity']['pid'])
value = owner.plan({'schema': owner.PLAN, 'label': 'org.ariadna.e47.continuous.fullqualification.20261230.01',
    'uid': os.getuid(), 'argv': [owner.runtime()['executable'], '-IB', str(root/'run-full.py'), str(proof_path)],
    'cwd': str(repo), 'output': str(output), 'interactive_app_identity': app,
    'qualification_sha256': digest({'purpose': 'full Make qualification only', 'sources': sources(repo)}),
    'proposal_sha256': file_sha256(root/'run-full.py')})
durable_write(plan_path, value)
with (output/'job.plist').open('xb') as stream:
    plistlib.dump(owner.plist(value, helper, plan_path), stream)
    stream.flush()
    os.fsync(stream.fileno())
sync_directory(output)
durable_write(root/'owner-preparation.json', {'scope': 'manually initiated full Make qualification',
    'scientific_authority': False, 'retained_execution_authorized': False,
    'proof': {'path': str(proof_path), 'sha256': file_sha256(proof_path)},
    'plan': {'path': str(plan_path), 'sha256': file_sha256(plan_path)},
    'job': {'path': str(output/'job.plist'), 'sha256': file_sha256(output/'job.plist')},
    'helper': proof['helper_descriptor'], 'launchctl_target': f"gui/{os.getuid()}/{value['label']}"})
print(str(output/'job.plist'))
