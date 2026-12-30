"""Prepare one explicitly kicked qualification job, without retained authority."""
from pathlib import Path
import os
import plistlib
import sys

from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import require
from space_nav.research_e41.continuation_recovery import durable_write, sync_directory
from space_nav.research_e47 import owner
from space_nav.research_e47.__main__ import sources

repo = Path('/Users/agrudin/dev/my/ariadna')
root = Path(__file__).resolve().parent
require(len(sys.argv) == 3, 'requires lifecycle proof and explicitly observed current client PID')
proof_path = Path(sys.argv[1]).resolve(strict=True)
current_sources = sources(repo)
require(len(current_sources) == 183
        and digest(current_sources) == '9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c',
        'full qualification requires the reviewed183 source fingerprint')
proof = owner.qualification(repo, {'path': str(proof_path), 'sha256': file_sha256(proof_path)}, current_sources)
current_runtime = owner.runtime()
app = owner.identity(int(sys.argv[2]))
require(app['executable'] == proof['scope']['interactive_app_identity']['executable']
        and file_sha256(Path(app['executable'])) == proof['scope']['interactive_app_executable_sha256'],
        'current interactive client executable differs from qualified proof')
output = root/'supervisor'
output.mkdir()
plan_path = output/'plan.json'
helper = Path(proof['helper_descriptor']['path'])
value = owner.plan({'schema': owner.PLAN, 'label': 'org.ariadna.e47.continuous.fullqualification.20261230.02',
    'uid': os.getuid(), 'argv': [current_runtime['executable'], '-IB', str(root/'run-full.py'), str(proof_path)],
    'cwd': str(repo), 'output': str(output), 'interactive_app_identity': app,
    'qualification_sha256': digest({'purpose': 'full Make qualification only', 'sources': current_sources}),
    'proposal_sha256': file_sha256(root/'run-full.py')})
durable_write(plan_path, value)
with (output/'job.plist').open('xb') as stream:
    plistlib.dump(owner.plist(value, helper, plan_path), stream)
    stream.flush()
    os.fsync(stream.fileno())
sync_directory(output)
durable_write(root/'owner-preparation.json', {'scope': 'manually initiated full Make qualification',
    'scientific_authority': False, 'retained_execution_authorized': False,
    'source_count': len(current_sources), 'source_sha256': digest(current_sources),
    'runtime': current_runtime, 'observed_interactive_app': app,
    'proof': {'path': str(proof_path), 'sha256': file_sha256(proof_path)},
    'plan': {'path': str(plan_path), 'sha256': file_sha256(plan_path)},
    'job': {'path': str(output/'job.plist'), 'sha256': file_sha256(output/'job.plist')},
    'helper': proof['helper_descriptor'], 'launchctl_target': f"gui/{os.getuid()}/{value['label']}"})
print(str(output/'job.plist'))
