"""Read-only parser grounding on actual frozen CI758, not sharded CI admission."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
sys.path[:0] = [str(ROOT/'prototype/scripts'), str(REPO/'scripts')]
from ci_shard_evidence import (SOURCE_ENVIRONMENT, environment_guard, validate_environment, validate_junit)

corpus = ROOT.parent/'ci758-portable-analysis-01/artifact'
def pin(path):
    return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
inputs = {name:pin(corpus/name) for name in ('portable.after','junit.xml','pytest/summary.json',
    'conda-explicit.before-install.txt','environment-verified.json')}
nodes = (corpus/'portable.after').read_text().splitlines()
summary = json.loads((corpus/'pytest/summary.json').read_bytes())
assert nodes == summary['selected'] and len(nodes) == len(set(nodes)) == 12898
junit = validate_junit(corpus/'junit.xml', nodes, summary['reports'])
receipt = json.loads((corpus/'environment-verified.json').read_bytes())
context = {'conda_explicit_path':receipt['actual_file'],'lock_path':receipt['lock_file'],
           'measured_source_environment':receipt['source_environments'][0]['path']}
environment = validate_environment(corpus, context)
assert {name:pin(corpus/name) for name in inputs} == inputs
assert not any(name.split('.')[0] in {'space_nav','numpy','scipy','tudatpy','spiceypy'} for name in sys.modules)
print(json.dumps({'schema':'ariadna-ci758-shard-parser-readonly-corpus-replay-v1',
    'scope':'Actual original CI758 saved-data parser grounding only; no new tests or sharded CI pass asserted.',
    'inputs':inputs,'junit':junit,'environment':environment,
    'parser':pin(Path(validate_junit.__code__.co_filename)),
    'environment_guard':pin(Path(environment_guard.__file__)),
    'reference_lock':pin(environment_guard.DEFAULT_LOCK),
    'reference_source':pin(SOURCE_ENVIRONMENT),
    'fixture_bytes_unchanged':True,'project_api_imports':0,'native_or_science_dispatches':0,
    'canonical_writes':0,'new_ci_verdict':None},sort_keys=True,indent=2))
