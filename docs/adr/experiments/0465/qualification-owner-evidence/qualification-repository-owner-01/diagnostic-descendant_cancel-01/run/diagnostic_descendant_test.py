import runpy
import sys

def test_owned_descendant_chain() -> None:
    sys.argv = ['/Users/agrudin/ariadna/e47-implementation-20261229/qualification-owner-installation-01/synthetic-work.py', '/Users/agrudin/ariadna/e47-implementation-20261229/qualification-repository-owner-01/diagnostic-descendant_cancel-01/run', '--chain-child']
    runpy.run_path('/Users/agrudin/ariadna/e47-implementation-20261229/qualification-owner-installation-01/synthetic-work.py', run_name='__main__')
