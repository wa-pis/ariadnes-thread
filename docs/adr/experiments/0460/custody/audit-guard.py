from importlib.abc import MetaPathFinder
import sys
class ForbidScience(MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):
            raise AssertionError('cold audit imported science: '+fullname)
sys.meta_path.insert(0,ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert not any(n.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for n in sys.modules)
sys.path.insert(0, '/Users/agrudin/ariadna/e47-implementation-20261229/custody/frozen-source/src')
from space_nav.research_e41.continuation_entry import main
try:
    main()
finally:
    assert not any(n.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for n in sys.modules)
    print('scientific-imports:0',flush=True)
