"""Check observer wiring and its real read-only snapshot without starting Make."""

from __future__ import annotations

import getpass
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path('/Users/agrudin/ariadna/e46-recovery-20261228')
SOURCE = ROOT/'qualification-preparation/observer.py'
OUT = ROOT/'qualification-preparation/observer-review-01'
before_environment = dict(os.environ)
before_tempfile = tempfile.gettempdir()
before_home = Path.home()
observed = runpy.run_path(str(SOURCE), run_name='review_without_main')
parent = ROOT/'qualification-pytest-01'
assert observed['PYTEST_PARENT'] == parent
assert observed['ENV']['PYTEST_DEBUG_TEMPROOT'] == str(parent)
assert parent.is_dir() and not parent.is_symlink() and parent.resolve() == parent
assert not parent.is_relative_to(Path(before_tempfile))
assert Path(observed['ENV']['PYTEST_DEBUG_TEMPROOT'])/f'pytest-of-{getpass.getuser()}' == (
    parent/f'pytest-of-{getpass.getuser()}')
assert dict(os.environ) == before_environment
assert tempfile.gettempdir() == before_tempfile and Path.home() == before_home
assert observed['COMMAND'] == ['make', 'CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda',
                               'ENV=space-nav', 'check']
prefix = '/opt/homebrew/Caskroom/miniforge/base/bin/conda run --no-capture-output -n space-nav python -m pytest -q -ra '
portable = '12329 passed, 53 skipped, 532 deselected in 80.00s'
live = '532 passed, 12382 deselected in 20.00s'
valid = prefix+'--offline\n'+portable+'\n'+prefix+'-m live\n'+live+'\n'
assert observed['complete_summaries'](valid) == ([portable, live], True)
assert observed['complete_summaries'](prefix+'--offline\n'+portable+'\n')[1] is False
assert observed['complete_summaries'](prefix+'-m live\n'+live+'\n'+prefix+'--offline\n'+portable+'\n')[1] is False
assert observed['complete_summaries'](valid.replace(live, '1 failed, 531 passed in 20.00s'))[1] is False

OUT.mkdir()
commands: list[list[str]] = []
original_popen = subprocess.Popen


def only_git(args: list[str], *extra: object, **kwargs: object) -> subprocess.Popen[bytes]:
    assert args[0] == 'git', f'non-read-only observer command during review: {args}'
    commands.append(args)
    return original_popen(args, *extra, **kwargs)


subprocess.Popen = only_git
try:
    snapshot = observed['snapshot'](OUT, 'review')
finally:
    subprocess.Popen = original_popen
assert commands and all(command[0] == 'git' for command in commands)
assert snapshot['branch'] == 'dev' and snapshot['merge_head'] is None
assert (OUT/'snapshot-review.json').is_file()
assert dict(os.environ) == before_environment and tempfile.gettempdir() == before_tempfile
assert not list(parent.glob('pytest-of-*'))
result = {'passed': True, 'observer_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
          'persistent_pytest_parent': str(parent), 'tempfile_claim_domain_unchanged': True,
          'home_and_process_environment_unchanged': True,
          'complete_summaries_positive_and_failure_cases_passed': True,
          'actual_snapshot_files': len(snapshot['files']), 'actual_snapshot_head': snapshot['head'],
          'snapshot_scope': snapshot['snapshot_scope'], 'read_only_git_commands': commands,
          'make_started': False, 'pytest_started': False, 'native_collection_started': False}
(OUT/'result.json').write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
print(json.dumps(result, sort_keys=True))
