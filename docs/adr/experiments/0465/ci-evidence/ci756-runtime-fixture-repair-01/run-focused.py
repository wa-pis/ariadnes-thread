"""Isolated manufactured fixture checks; all physical imports are forbidden."""
from importlib.abc import MetaPathFinder
from pathlib import Path
from typing import Any
import json
import os
import sys


class Guard(MetaPathFinder):
    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> None:
        if fullname.split('.')[0] in {'tudatpy', 'spiceypy'}:
            raise ImportError('manufactured fixture test forbids native import: ' + fullname)


source, output = map(Path, sys.argv[1:3])
output.mkdir(parents=True)
sys.dont_write_bytecode = True
sys.meta_path.insert(0, Guard())
sys.path[:0] = [str(source / 'src'), str(source / 'tests')]
os.chdir(source)
import pytest

arguments = ['-q', '-p', 'no:cacheprovider', '--basetemp', str(output / 'pytest'),
             '--junitxml', str(output / 'junit.xml'), *sys.argv[3:]]
code = pytest.main(arguments)
forbidden = sorted(name for name in sys.modules if name.split('.')[0] in {'tudatpy', 'spiceypy'})
assert forbidden == []
print(json.dumps({'manufactured_only': True, 'native_imports': forbidden,
                  'project_source': str(source), 'pytest_returncode': code}), flush=True)
raise SystemExit(code)
