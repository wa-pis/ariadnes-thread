import sys
import json
from pathlib import Path
from importlib.abc import MetaPathFinder
attempts = []
class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'scipy'):
            attempts.append(fullname)
            raise AssertionError('static admission imported science: '+fullname)
sys.meta_path.insert(0, ForbidScience())
from space_nav.research_native_epoch.__main__ import main
main()
loaded = [k for k in sys.modules if k.split('.')[0] in ('tudatpy','spiceypy','scipy')]
assert not attempts and not loaded
Path('/private/tmp/ariadna-e43-qualification-z8gk3qg5/static-v2-import-guard.json').write_text(json.dumps({'attempts':attempts,'loaded':loaded,'retained_dispatch':False},indent=2,sort_keys=True)+'\n')
