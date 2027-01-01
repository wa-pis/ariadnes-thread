"""Tiny artificial parents exercise real session reuse and mutation refusal."""
from __future__ import annotations

import gzip
import errno
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

import immutable_test_template as templates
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


def test_large_archive_copy_selects_clone_and_preserves_stat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = _parent(tmp_path / "parent") / "controls.tar.gz"
    source.chmod(0o640)
    os.utime(source, ns=(1_700_000_000_000_000_000, 1_700_000_001_000_000_000))
    destination = tmp_path / "controls-copy.tar.gz"
    calls = []

    def manufactured_clone(original: Path, copied: Path) -> None:
        calls.append((original, copied))
        shutil.copyfile(original, copied)

    def unexpected_copy(*args: object, **kwargs: object) -> str:
        raise AssertionError("successful clone must not allocate an ordinary copy")

    monkeypatch.setattr(templates.sys, "platform", "darwin")
    monkeypatch.setattr(templates, "_CLONE_MIN_BYTES", 1)
    monkeypatch.setattr(templates, "_clone_file", manufactured_clone)
    monkeypatch.setattr(templates.shutil, "copy2", unexpected_copy)
    assert templates._copy_template_file(str(source), str(destination)) == str(destination)
    assert calls == [(source, destination)]
    assert destination.read_bytes() == source.read_bytes()
    assert destination.stat().st_ino != source.stat().st_ino
    assert destination.stat().st_nlink == source.stat().st_nlink == 1
    assert destination.stat().st_mode == source.stat().st_mode
    assert destination.stat().st_mtime_ns == source.stat().st_mtime_ns


@pytest.mark.parametrize(
    "code", [errno.EXDEV, errno.ENOTSUP, errno.ENOSYS, errno.EINVAL],
    ids=["exdev", "enotsup", "enosys", "einval"],
)
def test_archive_clone_fallback_uses_ordinary_independent_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int,
) -> None:
    source = _parent(tmp_path / "parent") / "controls.tar.gz"
    destination = tmp_path / "copy.tar.gz"
    original_copy = shutil.copy2
    calls = []

    def unavailable(original: Path, copied: Path) -> None:
        assert (original, copied) == (source, destination)
        raise OSError(code, "explicitly manufactured unsupported clone")

    def observed_copy(original: str, copied: str) -> str:
        calls.append((original, copied))
        return original_copy(original, copied)

    monkeypatch.setattr(templates.sys, "platform", "darwin")
    monkeypatch.setattr(templates, "_CLONE_MIN_BYTES", 1)
    monkeypatch.setattr(templates, "_clone_file", unavailable)
    monkeypatch.setattr(templates.shutil, "copy2", observed_copy)
    templates._copy_template_file(str(source), str(destination))
    assert calls == [(str(source), str(destination))]
    assert destination.read_bytes() == source.read_bytes()
    assert destination.stat().st_ino != source.stat().st_ino
    assert destination.stat().st_mtime_ns == source.stat().st_mtime_ns


@pytest.mark.parametrize("code", [errno.ENOSPC, errno.EACCES, errno.EIO, errno.EEXIST])
def test_archive_clone_operational_failure_is_not_hidden_by_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int,
) -> None:
    source = _parent(tmp_path / "parent") / "controls.tar.gz"
    destination = tmp_path / "copy.tar.gz"

    def failed(original: Path, copied: Path) -> None:
        raise OSError(code, "explicitly manufactured operational failure")

    def forbidden(*args: object, **kwargs: object) -> str:
        raise AssertionError("operational failure must not trigger ordinary allocation")

    monkeypatch.setattr(templates.sys, "platform", "darwin")
    monkeypatch.setattr(templates, "_CLONE_MIN_BYTES", 1)
    monkeypatch.setattr(templates, "_clone_file", failed)
    monkeypatch.setattr(templates.shutil, "copy2", forbidden)
    with pytest.raises(OSError) as caught:
        templates._copy_template_file(str(source), str(destination))
    assert caught.value.errno == code
    assert not destination.exists()


@pytest.mark.parametrize("case", ["linux", "small", "other-name", "linked"])
def test_nonselected_files_keep_ordinary_copy_semantics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str,
) -> None:
    parent = _parent(tmp_path / "parent")
    source = parent / "controls.tar.gz"
    threshold = 1
    if case == "other-name":
        source = parent / "nested/source.py"
    elif case == "small":
        threshold = source.stat().st_size + 1
    elif case == "linked":
        source.rename(parent / "target.bin")
        source.symlink_to(parent / "target.bin")
    destination = tmp_path / "copy.bin"
    original_copy = shutil.copy2
    calls = []

    def forbidden(original: Path, copied: Path) -> None:
        raise AssertionError("file/platform is outside the clone selection")

    def observed_copy(original: str, copied: str) -> str:
        calls.append((original, copied))
        return original_copy(original, copied)

    monkeypatch.setattr(templates.sys, "platform", "linux" if case == "linux" else "darwin")
    monkeypatch.setattr(templates, "_CLONE_MIN_BYTES", threshold)
    monkeypatch.setattr(templates, "_clone_file", forbidden)
    monkeypatch.setattr(templates.shutil, "copy2", observed_copy)
    templates._copy_template_file(str(source), str(destination))
    assert calls == [(str(source), str(destination))]
    assert destination.read_bytes() == source.read_bytes()
    assert not destination.is_symlink()
    assert destination.stat().st_ino != source.stat().st_ino


def test_clone_abi_and_unavailable_symbol_are_explicit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import ctypes
    from types import SimpleNamespace

    calls = []

    class ManufacturedClone:
        def __call__(self, source: bytes, destination: bytes, flags: int) -> int:
            calls.append((source, destination, flags))
            ctypes.set_errno(errno.EIO)
            return -1

    clone = ManufacturedClone()
    monkeypatch.setattr(ctypes, "CDLL", lambda *args, **kwargs: SimpleNamespace(clonefile=clone))
    source, destination = tmp_path / "source", tmp_path / "copy"
    with pytest.raises(OSError) as caught:
        templates._clone_file(source, destination)
    assert caught.value.errno == errno.EIO
    assert caught.value.filename == str(source) and caught.value.filename2 == str(destination)
    assert calls == [(os.fsencode(source), os.fsencode(destination), 1 | 4)]
    assert clone.argtypes == [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
    assert clone.restype is ctypes.c_int
    monkeypatch.setattr(ctypes, "CDLL", lambda *args, **kwargs: SimpleNamespace())
    with pytest.raises(OSError) as missing:
        templates._clone_file(source, destination)
    assert missing.value.errno == errno.ENOSYS


def test_actual_large_archive_copies_preserve_metadata_and_private_writes(tmp_path: Path) -> None:
    parent = _parent(tmp_path / "parent")
    source = parent / "controls.tar.gz"
    source.write_bytes(b"A" * templates._CLONE_MIN_BYTES)
    source.chmod(0o640)
    os.utime(source, ns=(1_700_000_000_000_000_000, 1_700_000_001_000_000_000))
    first = copy_template(parent, tmp_path / "first") / source.name
    second = copy_template(parent, tmp_path / "second") / source.name
    assert len({path.stat().st_ino for path in (source, first, second)}) == 3
    assert all(path.stat().st_nlink == 1 for path in (source, first, second))
    assert all(path.read_bytes() == b"A" * templates._CLONE_MIN_BYTES for path in (first, second))
    assert all(path.stat().st_mode == source.stat().st_mode for path in (first, second))
    assert all(path.stat().st_mtime_ns == source.stat().st_mtime_ns for path in (first, second))
    with first.open("r+b") as stream:
        stream.write(b"B")
    assert source.read_bytes() == second.read_bytes() == b"A" * templates._CLONE_MIN_BYTES
    with source.open("r+b") as stream:
        stream.seek(1)
        stream.write(b"C")
    assert first.read_bytes() == b"B" + b"A" * (templates._CLONE_MIN_BYTES - 1)
    assert second.read_bytes() == b"A" * templates._CLONE_MIN_BYTES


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


def test_fallback_collection_ids_are_stable_across_platform_errno_values(tmp_path: Path) -> None:
    """Collect the real four cases with different platform constants, without running them."""
    import json

    target = str(Path(__file__).resolve()) + "::test_archive_clone_fallback_uses_ordinary_independent_copy"
    config = tmp_path / "pytest.ini"
    config.write_text("[pytest]\n")
    launcher = """
import errno, json, sys
from pathlib import Path
import pytest
errno.ENOTSUP, errno.ENOSYS = int(sys.argv[1]), int(sys.argv[2])
class Inventory:
    def pytest_collection_finish(self, session):
        Path(sys.argv[4]).write_text(json.dumps({
            "nodeids": [item.nodeid for item in session.items],
            "codes": [item.callspec.params["code"] for item in session.items]}))
raise SystemExit(pytest.main(["--noconftest", "--collect-only", "-q", "-c", sys.argv[3], sys.argv[5]],
                            plugins=[Inventory()]))
"""
    environment = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="",
                       PYTHONDONTWRITEBYTECODE="1")
    environment.pop("PYTEST_PLUGINS", None)
    inventories = []
    for enotsup, enosys in ((45, 78), (95, 38)):
        output = tmp_path / f"inventory-{enotsup}-{enosys}.json"
        process = subprocess.run([sys.executable, "-IB", "-c", launcher, str(enotsup), str(enosys),
                                  str(config), str(output), target], cwd=tmp_path, env=environment,
                                 capture_output=True, text=True, timeout=30.)
        assert process.returncode == 0, process.stdout + process.stderr
        inventory = json.loads(output.read_text())
        assert len(inventory["nodeids"]) == len(set(inventory["nodeids"])) == 4
        assert inventory["codes"][1:3] == [enotsup, enosys]
        inventories.append(inventory["nodeids"])
    assert inventories[0] == inventories[1]
