"""Invoke the maintained E45 auditor once under an isolated scientific import guard."""
from importlib.abc import MetaPathFinder
import json
from pathlib import Path
import runpy
import sys

forbidden = frozenset(('tudatpy', 'spiceypy', 'numpy', 'scipy'))
attempts = []

def scientific_modules():
    return sorted(name for name in sys.modules if name.split('.')[0] in forbidden)

class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in forbidden:
            attempts.append(fullname)
            raise AssertionError('E45 cold audit attempted scientific import: ' + fullname)

assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert len(sys.argv) == 4
root, repo, observation = sys.argv[1:]
assert not scientific_modules()
sys.meta_path.insert(0, ForbidScience())
returned = False
primary = None
try:
    sys.argv = ['space_nav.research_native_epoch', 'audit', root, repo, '--ignition-rebaseline']
    runpy.run_module('space_nav.research_native_epoch', run_name='__main__')
    assert not attempts and not scientific_modules()
    returned = True
except BaseException as fault:
    primary = fault
    raise
finally:
    record = {'schema': 'ariadna-e45-retained-cold-import-guard-v1',
              'maintained_entry': 'space_nav.research_native_epoch',
              'selector': '--ignition-rebaseline', 'mode': 'audit',
              'isolated_process': bool(sys.flags.isolated),
              'bytecode_writes': not bool(sys.flags.dont_write_bytecode),
              'forbidden_roots': sorted(forbidden),
              'blocked_import_attempts': attempts,
              'loaded_scientific_modules': scientific_modules(),
              'maintained_entry_returned': returned}
    try:
        with Path(observation).open('x') as stream:
            stream.write(json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + '\n')
    except BaseException as publication:
        if primary is None:
            raise
        primary.add_note('E45 guard observation publication failed: '
                         + type(publication).__name__ + ': ' + str(publication))
if returned:
    print('science-imports:0')
