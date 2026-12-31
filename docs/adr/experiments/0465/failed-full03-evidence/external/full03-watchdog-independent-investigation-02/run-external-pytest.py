"""Run only the external candidate node with the actual repository offline guard."""
from pathlib import Path
import importlib.util
import sys
import pytest
path=Path('/Users/agrudin/dev/my/ariadna/tests/conftest.py')
spec=importlib.util.spec_from_file_location('watchdog_review_offline_guard',path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
raise SystemExit(pytest.main(sys.argv[1:],plugins=[module]))
