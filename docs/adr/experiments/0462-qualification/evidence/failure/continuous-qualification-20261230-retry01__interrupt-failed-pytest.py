"""Request one graceful interrupt of the already-failed qualification pytest."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import signal
import subprocess
import time

from space_nav.research_e47 import owner

root = Path(__file__).resolve().parent
sample_path = root / 'monitor/68311708436500.json'
sample = json.loads(sample_path.read_bytes())
expected = next(row['identity'] for row in sample['processes'] if row['identity']['pid'] == 33817)
assert owner.identity(33817) == expected and expected['ppid'] == 33797
assert owner.identity(33757) == sample['root_identity']
assert not (root / 'result.json').exists()
command = subprocess.run(['/bin/ps', '-p', '33817', '-o', 'command='], capture_output=True, check=True)
assert command.stdout.strip() == b'python -m pytest -q -ra --offline'
output = root / 'fixture-interrupt-01'
output.mkdir()
request = {'schema': 'ariadna-e47-failed-qualification-pytest-interrupt-v1',
    'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'monotonic_ns': time.monotonic_ns(), 'target': expected,
    'observed_process_tree': sample, 'sample_path': str(sample_path),
    'sample_sha256': hashlib.sha256(sample_path.read_bytes()).hexdigest(),
    'command_stdout_hex': command.stdout.hex(), 'signal': int(signal.SIGINT),
    'reason': 'Cold inventory test reused the same external output across qualification generations; preserve the original file, correct only test output isolation, then rerun full Make without relaxing checks.',
    'completed_full_qualification': False, 'scientific_campaign_interrupted': False,
    'checkout_writes': 0, 'claims_consumed': 0,
    'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
with (output / 'request.json').open('x') as stream:
    json.dump(request, stream, sort_keys=True, indent=2)
    stream.write('\n')
    stream.flush()
    os.fsync(stream.fileno())
assert owner.identity(33817) == expected
os.kill(33817, signal.SIGINT)
with (output / 'signal-sent.json').open('x') as stream:
    json.dump({'target': expected, 'signal': int(signal.SIGINT),
        'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}, stream, sort_keys=True, indent=2)
    stream.write('\n')
    stream.flush()
    os.fsync(stream.fileno())
print(str(output / 'request.json'))
