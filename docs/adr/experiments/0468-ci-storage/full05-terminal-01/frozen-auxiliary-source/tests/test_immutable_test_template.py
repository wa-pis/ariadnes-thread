"""Tiny artificial parents exercise real session reuse and mutation refusal."""
from __future__ import annotations

import gzip
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from immutable_test_template import copy_template, immutable_template

TESTS = Path(__file__).resolve().parent


def _parent(root: Path) -> Path:
    (root / "nested").mkdir(parents=True)
    (root / "nested/source.py").write_bytes(b"VALUE = 1\n")
    (root / "controls.tar.gz").write_bytes(gzip.compress(b"artificial fixed controls", mtime=0))
    return root


def test_mutable_consumer_copies_cannot_contaminate_the_parent_or_each_other(tmp_path: Path) -> None:
    with immutable_template(_parent(tmp_path / "parent")) as parent:
        first = copy_template(parent, tmp_path / "first")
        second = copy_template(parent, tmp_path / "second")
        for name in ("nested/source.py", "controls.tar.gz"):
            assert len({(root / name).stat().st_ino for root in (parent, first, second)}) == 3
            assert (first / name).read_bytes() == (second / name).read_bytes() == (parent / name).read_bytes()
        (first / "nested/source.py").write_bytes(b"VALUE = 2\n")
        (first / "controls.tar.gz").unlink()
        (first / "extra.txt").write_bytes(b"independent consumer input")
        assert (second / "nested/source.py").read_bytes() == (parent / "nested/source.py").read_bytes() == b"VALUE = 1\n"
        assert (second / "controls.tar.gz").read_bytes() == (parent / "controls.tar.gz").read_bytes()
        assert not (second / "extra.txt").exists() and not (parent / "extra.txt").exists()


@pytest.mark.parametrize("damage", ["stat-preserving-bytes", "addition", "deletion", "directory", "link"])
def test_shared_parent_guard_rejects_all_member_changes(tmp_path: Path, damage: str) -> None:
    parent = _parent(tmp_path / "parent")
    with pytest.raises(AssertionError, match="immutable template"):
        with immutable_template(parent):
            path = parent / "nested/source.py"
            if damage == "stat-preserving-bytes":
                original = path.stat()
                path.write_bytes(b"VALUE = 2\n")
                os.utime(path, ns=(original.st_atime_ns, original.st_mtime_ns))
                assert path.stat().st_size == original.st_size
                assert path.stat().st_mtime_ns == original.st_mtime_ns
            elif damage == "addition":
                (parent / "extra.txt").write_bytes(b"unexpected")
            elif damage == "deletion":
                path.unlink()
            elif damage == "directory":
                (parent / "empty-directory").mkdir()
            else:
                path.unlink()
                path.symlink_to(parent / "controls.tar.gz")


def test_copy_refuses_overlap_and_linked_parent(tmp_path: Path) -> None:
    parent = _parent(tmp_path / "parent")
    for destination in (parent, parent / "child", tmp_path):
        with pytest.raises(ValueError, match="disjoint"):
            copy_template(parent, destination)
    linked = tmp_path / "linked"
    linked.symlink_to(parent, target_is_directory=True)
    with pytest.raises(AssertionError, match="linked"):
        copy_template(linked, tmp_path / "consumer")
    with pytest.raises(AssertionError, match="linked"):
        with immutable_template(linked):
            pytest.fail("linked template must not be yielded")


@pytest.mark.parametrize("fixture_name", ["ignition_template", "e47_ignition_template"])
@pytest.mark.parametrize("tamper", [False, True])
def test_actual_session_fixture_is_lazy_shared_across_modules_and_guards_teardown(
    tmp_path: Path, tamper: bool, fixture_name: str,
) -> None:
    # Exercise the actual conftest fixture in a fresh pytest process. Its delayed
    # builder import resolves to tiny explicit artificial data in this sandbox.
    for name in ("conftest.py", "immutable_test_template.py"):
        shutil.copyfile(TESTS / name, tmp_path / name)
    runtime_module = tmp_path / "space_nav/research_e33"
    runtime_module.mkdir(parents=True)
    for directory in (runtime_module.parent, runtime_module):
        (directory / "__init__.py").write_text("")
    (runtime_module / "native.py").write_text('''
def qualification_inputs(repo):
    return {"runtime": {"manufactured_runtime_provider": True}}
''')
    (tmp_path / "test_native_ignition_entry.py").write_text('''
import sys
from pathlib import Path

def build_ignition_template(tmp_path_factory, *, runtime=None):
    assert not any(name.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy')
                   for name in sys.modules)
    assert runtime is None or runtime == {"manufactured_runtime_provider": True}
    marker = Path(__file__).with_name('builder-calls.txt')
    with marker.open('a') as stream:
        stream.write('built\\n')
    parent = tmp_path_factory.mktemp('tiny-parent')
    (parent / 'controls.bin').write_bytes(b'immutable artificial controls')
    return parent
''')
    (tmp_path / "test_a.py").write_text('''
import sys
from pathlib import Path
from immutable_test_template import copy_template

def test_00_builder_is_delayed():
    assert 'test_native_ignition_entry' not in sys.modules
    assert not Path(__file__).with_name('builder-calls.txt').exists()

def test_first_consumer(ignition_template, tmp_path):
    copy = copy_template(ignition_template, tmp_path / 'copy')
    (copy / 'controls.bin').write_bytes(b'changed first consumer')
    assert (ignition_template / 'controls.bin').read_bytes() == b'immutable artificial controls'
    Path(__file__).with_name('first-parent.txt').write_text(str(ignition_template))
'''.replace("ignition_template", fixture_name))
    (tmp_path / "test_b.py").write_text(('''
from pathlib import Path
from immutable_test_template import copy_template

def test_second_consumer(ignition_template, tmp_path):
    assert Path(__file__).with_name('builder-calls.txt').read_text() == 'built\\n'
    assert Path(__file__).with_name('first-parent.txt').read_text() == str(ignition_template)
    copy = copy_template(ignition_template, tmp_path / 'copy')
    assert (copy / 'controls.bin').read_bytes() == b'immutable artificial controls'
    (copy / 'controls.bin').write_bytes(b'changed second consumer')
    if ''' + repr(tamper) + ''':
        (ignition_template / 'controls.bin').write_bytes(b'corrupted shared parent')
''').replace("ignition_template", fixture_name))
    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="",
               PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTEST_PLUGINS", None)
    process = subprocess.run([sys.executable, "-I", "-B", "-m", "pytest", "-q", "--offline",
                              "--confcutdir", str(tmp_path), "test_a.py", "test_b.py"],
                             cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30.)
    assert process.returncode == int(tamper), process.stdout + process.stderr
    assert "3 passed" in process.stdout
    assert (tmp_path / "builder-calls.txt").read_text() == "built\n"
    assert ("immutable template changed: controls.bin" in process.stdout) is tamper
