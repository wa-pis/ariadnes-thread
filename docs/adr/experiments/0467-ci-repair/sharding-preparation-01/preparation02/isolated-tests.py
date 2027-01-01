"""Only manufactured shard controls and two existing workflow assertions."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).parent
REPO = '/Users/agrudin/dev/my/ariadna/'
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
sys.dont_write_bytecode = True

def guard(event, args):
    if event == 'import' and args[0].split('.')[0] in {'space_nav','numpy','scipy','tudatpy','spiceypy'}:
        raise AssertionError('project/science imports forbidden in manufactured infrastructure controls')
    if event == 'subprocess.Popen':
        raise AssertionError('no pytest/science/CI subprocess dispatch in these controls')
    if event == 'open' and isinstance(args[0], str) and args[0].startswith(REPO):
        mode, flags = args[1], args[2]
        if (isinstance(mode, str) and any(x in mode for x in 'wa+')) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise AssertionError('canonical writes forbidden')
sys.addaudithook(guard)
import pytest
paths = ROOT/'prototype/tests'
base = ROOT/'manufactured-basetemp-01'
assert not base.exists()
code = pytest.main(['-c','/dev/null','-p','no:cacheprovider','--confcutdir',str(ROOT/'prototype'),
    '--basetemp',str(base),'-q','-ra',str(paths/'test_ci_shards.py'),
    str(paths/'test_ci_observability.py')+'::test_workflow_independence_and_event_groups_are_explicit',
    str(paths/'test_ci_performance.py')+'::test_workflow_bootstrap_is_limited_and_environment_shared'])
assert not any(name.split('.')[0] in {'space_nav','numpy','scipy','tudatpy','spiceypy'} for name in sys.modules)
raise SystemExit(code)
