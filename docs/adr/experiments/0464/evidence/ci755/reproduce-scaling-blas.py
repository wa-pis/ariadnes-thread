"""Exact manufactured CI755 inputs; no ephemerides or native engine."""
from pathlib import Path
from importlib.abc import MetaPathFinder
from fractions import Fraction
import contextlib
import ctypes
import hashlib
import io
import json
import math
import os
import platform
import runpy
import sys


class Guard(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'tudatpy', 'spiceypy'}:
            raise AssertionError('native-engine import forbidden:' + fullname)


sys.meta_path.insert(0, Guard())
source = Path(sys.argv[1])
target = Path(sys.argv[2])
sys.path.insert(0, str(source / 'src'))
helpers = runpy.run_path(str(source / 'tests/test_e47_optimization.py'))
from space_nav.research_e47 import optimization as o
import numpy as np
import scipy
import pytest

config = io.StringIO()
with contextlib.redirect_stdout(config):
    np.show_config()
    scipy.show_config()
try:
    from threadpoolctl import threadpool_info
    pools = threadpool_info()
except ImportError:
    pools = None

blas_runtime = {}
try:
    library = ctypes.CDLL('/out/conda-env/lib/libopenblas.so.0')
    for name in ('openblas_get_config', 'openblas_get_corename'):
        call = getattr(library, name)
        call.restype = ctypes.c_char_p
        blas_runtime[name] = call().decode()
    blas_runtime['openblas_get_num_threads'] = library.openblas_get_num_threads()
except (OSError, AttributeError) as error:
    blas_runtime['probe_error'] = str(error)

records = []
for scale in (1 / 256, 1., 256., 4096.):
    for repeat in range(3):
        o.SOLVER_OBJECTIVE_SCALE = scale
        proposal = o.solve(helpers['model'](helpers['diagonal']()),
                           helpers['row']((20., 0., 0., 20., 0., 0.)),
                           helpers['domain'](), 1.)
        z = tuple(float.fromhex(x) for x in proposal['offset_hex'])
        v = tuple(map(Fraction, z))
        d0, d3 = v[0] + 1, v[3] + 1
        delta = ((d0 + d3) / 4
                 + (d0*d0 + v[1]*v[1] + v[2]*v[2]
                    + d3*d3 + v[4]*v[4] + v[5]*v[5]) / 8)
        gap = Fraction(*map(int, proposal['certificate']['gap_fraction']))
        records.append({
            'scale': scale, 'repeat': repeat,
            'original_test_pass': (proposal['admitted']
                and proposal['fine_norms'] == pytest.approx([10., 10.], abs=2e-12)
                and proposal['certificate']['gap'] < 1e-10),
            'norm_abs_error': [abs(x - 10.) for x in proposal['fine_norms']],
            'norm_error_ulps': [abs(x - 10.) / math.ulp(10.) for x in proposal['fine_norms']],
            'delta_objective_exact': [str(delta.numerator), str(delta.denominator)],
            'delta_objective': float(delta), 'delta_le_gap': delta <= gap,
            'analytic_objective_floor': 0.25,
            'objective_gap_bound_norm_error': 40 * float(gap),
            'proposal': proposal})

value = {'schema': 'ariadna-e47-ci755-scaling-reproduction-v1',
    'source_root': str(source), 'module_path': o.__file__,
    'module_sha256': hashlib.sha256(Path(o.__file__).read_bytes()).hexdigest(),
    'test_sha256': hashlib.sha256((source / 'tests/test_e47_optimization.py').read_bytes()).hexdigest(),
    'runtime': {'python': sys.version, 'executable': sys.executable,
        'platform': platform.platform(), 'machine': platform.machine(),
        'numpy': np.__version__, 'scipy': scipy.__version__, 'pytest': pytest.__version__,
        'configuration_stdout': config.getvalue(), 'threadpools': pools, 'openblas_runtime': blas_runtime,
        'environment_threads': {k: os.environ.get(k) for k in (
            'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_CORETYPE')}},
    'records': records,
    'forbidden_imports': [n for n in sys.modules if n.split('.')[0] in {'tudatpy', 'spiceypy'}],
    'native_calls': 0, 'claims_consumed': 0, 'canonical_writes': 0}
with target.open('x') as f:
    json.dump(value, f, sort_keys=True, indent=2, allow_nan=False)
    f.write('\n')
print(json.dumps({'output': str(target),
    'sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'source': str(source),
    'summaries': [{'scale': r['scale'], 'norm_error': r['norm_abs_error'],
        'gap': r['proposal']['certificate']['gap'], 'delta': r['delta_objective'],
        'passed': r['original_test_pass']} for r in records if r['repeat'] == 0]}))
