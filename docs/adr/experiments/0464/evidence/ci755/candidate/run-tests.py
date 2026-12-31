"""Run only the external optimizer oracle tests, without native propagation."""
from importlib.abc import MetaPathFinder
from pathlib import Path
import sys


class Guard(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'tudatpy', 'spiceypy'}:
            raise ImportError('numerical-only diagnosis: ' + fullname)


sys.meta_path.insert(0, Guard())
sys.dont_write_bytecode = True
source, test_path, cache = map(Path, sys.argv[1:4])
sys.path.insert(0, str(source / 'src'))
import pytest

arguments = ['-q', '-o', 'cache_dir=' + str(cache), '-p', 'no:cacheprovider',
             str(test_path)]
if len(sys.argv) > 4:
    arguments.extend(['-k', sys.argv[4]])
raise SystemExit(pytest.main(arguments))
