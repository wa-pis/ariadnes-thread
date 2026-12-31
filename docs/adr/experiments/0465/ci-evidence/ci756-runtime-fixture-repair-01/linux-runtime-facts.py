"""Read installed Conda metadata; do not import any scientific package."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

root = Path('/out/conda-env')
lock = Path('/out/ci-linux-64.explicit')
expected = {line.strip().split('#', 1)[0] for line in lock.read_text().splitlines()
            if line.startswith('https://')}
records = [json.loads(path.read_bytes()) for path in sorted((root / 'conda-meta').glob('*.json'))]
actual = {value['url'].split('#', 1)[0] for value in records}
assert len(records) == len(expected) == 389 and actual == expected
selected = {value['name']: {key: value[key] for key in ('version', 'build', 'url')}
            for value in records if value['name'] in
            {'python', 'numpy', 'scipy', 'spiceypy', 'tudatpy', 'tudat-resources', 'pytest'}}
value = {'schema': 'ariadna-e47-ci756-actual-linux-conda-facts-v1',
         'installed_packages': len(records), 'exact_lock_url_set': True,
         'lock_sha256': sha256(lock.read_bytes()).hexdigest(),
         'platform': platform.platform(), 'machine': platform.machine(),
         'python': sys.version, 'python_executable': sys.executable,
         'python_executable_sha256': sha256(Path(sys.executable).read_bytes()).hexdigest(),
         'packages': selected, 'scientific_imports': [],
         'scope': 'actual installed package metadata; no native propagation or replay'}
assert all(name.split('.')[0] not in {'numpy', 'scipy', 'tudatpy', 'spiceypy'} for name in sys.modules)
print(json.dumps(value, sort_keys=True, indent=2))
