"""Exercise actual clone cleanup through complete fresh pytest sessions."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

TESTS = Path(__file__).resolve().parent


def _session(root: Path, source: str) -> subprocess.CompletedProcess[str]:
    for name in ("conftest.py", "immutable_test_template.py"):
        shutil.copyfile(TESTS / name, root / name)
    (root / "pytest.ini").write_text("[pytest]\n")
    (root / "test_cases.py").write_text(source)
    environment = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="",
                       PYTHONDONTWRITEBYTECODE="1")
    environment.pop("PYTEST_PLUGINS", None)
    return subprocess.run([sys.executable, "-IB", "-m", "pytest", "-q", "--offline",
                           "--confcutdir", str(root), "--basetemp", str(root / "temporary"),
                           "test_cases.py"], cwd=root, env=environment,
                          capture_output=True, text=True, timeout=30.)


def test_actual_session_releases_only_successful_function_copies_after_all_phases(tmp_path: Path) -> None:
    process = _session(tmp_path, '''
import json
from pathlib import Path
import pytest
from immutable_test_template import copy_template

@pytest.fixture(scope="session")
def parent(tmp_path_factory):
    root = tmp_path_factory.mktemp("parent")
    (root / "controls.tar.gz").write_bytes(b"original artificial package")
    # A module/session consumer is not owned by any function tmp_path.
    copy = copy_template(root, tmp_path_factory.mktemp("module") / "copy")
    Path("shared.json").write_text(json.dumps([str(root), str(copy)]))
    return copy

@pytest.fixture
def consumer(request, parent, tmp_path):
    first = copy_template(parent, tmp_path / "first")
    second = copy_template(parent, tmp_path / "second")
    (first / "controls.tar.gz").write_bytes(b"private mutation")
    assert (second / "controls.tar.gz").read_bytes() == b"original artificial package"
    assert (parent / "controls.tar.gz").read_bytes() == b"original artificial package"
    # These represent passed native collector inputs and ordinary diagnostics:
    # neither is a registered artificial consumer, so both survive this session.
    (tmp_path / "native-controls.tar.gz").write_bytes(b"retained fixed inputs")
    (tmp_path / "dynamic-native-controls.tar.gz").write_bytes(b"retained dynamic inputs")
    (tmp_path / "diagnostic.log").write_text("keep independently created diagnostics")
    Path(request.param + ".json").write_text(json.dumps(str(tmp_path)))
    if request.param == "xpass":
        request.node.add_marker(pytest.mark.xfail(reason="deliberate unexpected pass"))
    if request.param == "setup":
        pytest.fail("deliberate setup failure")
    yield request.param
    assert (first / "controls.tar.gz").read_bytes() == b"private mutation"
    if request.param == "teardown":
        pytest.fail("deliberate teardown failure")

@pytest.mark.parametrize("consumer", ["success", "setup", "call", "teardown", "skipped", "xfail", "xpass"], indirect=True)
def test_case(consumer):
    if consumer == "call":
        pytest.fail("deliberate call failure")
    if consumer == "xfail":
        pytest.xfail("deliberate expected failure keeps its diagnostics")
    if consumer == "skipped":
        pytest.skip("deliberate skip preserves its diagnostics")

def test_no_tmp_path_request(request):
    assert "tmp_path" not in request.fixturenames
''')
    assert process.returncode == 1, process.stdout + process.stderr
    assert "1 failed, 3 passed, 1 skipped, 1 xfailed, 1 xpassed, 2 errors" in process.stdout
    for mode in ("success", "setup", "call", "teardown", "skipped", "xfail", "xpass"):
        root = Path(json.loads((tmp_path / (mode + ".json")).read_text()))
        if mode == "success":
            assert list((root / "first").iterdir()) == []
            assert list((root / "second").iterdir()) == []
        else:
            assert (root / "first/controls.tar.gz").read_bytes() == b"private mutation"
            assert (root / "second/controls.tar.gz").read_bytes() == b"original artificial package"
        assert (root / "native-controls.tar.gz").read_bytes() == b"retained fixed inputs"
        assert (root / "dynamic-native-controls.tar.gz").read_bytes() == b"retained dynamic inputs"
        assert (root / "diagnostic.log").is_file()
    for root in json.loads((tmp_path / "shared.json").read_text()):
        assert (Path(root) / "controls.tar.gz").read_bytes() == b"original artificial package"


@pytest.mark.parametrize("substitution", ["root", "root-link", "ancestor-link", "root-open-race"])
def test_actual_session_refuses_substituted_clone_roots(tmp_path: Path, substitution: str) -> None:
    process = _session(tmp_path, '''
import json
from pathlib import Path
import pytest
from immutable_test_template import copy_template

def test_case(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "controls.tar.gz").write_bytes(b"artificial package")
    ancestor = tmp_path / "nested"
    ancestor.mkdir()
    copy = copy_template(source, ancestor / "copy")
    foreign = Path("foreign").resolve()
    foreign.mkdir()
    (foreign / "keep.txt").write_text("unregistered contents")
    mode = ''' + repr(substitution) + '''
    if mode == "root-open-race":
        import immutable_test_template as templates
        original_open = templates.os.open
        def swap_before_open(path, flags, *args, **kwargs):
            if Path(path) == copy:
                templates.os.open = original_open
                copy.rename(tmp_path / "moved")
                copy.mkdir()
                (copy / "keep.txt").write_text("replacement root contents")
            return original_open(path, flags, *args, **kwargs)
        templates.os.open = swap_before_open
    elif mode == "ancestor-link":
        ancestor.rename(tmp_path / "moved")
        ancestor.symlink_to(foreign, target_is_directory=True)
    else:
        copy.rename(tmp_path / "moved")
        if mode == "root-link":
            copy.symlink_to(foreign, target_is_directory=True)
        else:
            copy.mkdir()
            (copy / "keep.txt").write_text("replacement root contents")
    Path("paths.json").write_text(json.dumps({"tmp": str(tmp_path), "copy": str(copy)}))
''')
    assert process.returncode == 1, process.stdout + process.stderr
    assert "mutable template cleanup failed:" in process.stdout
    assert "1 passed, 1 error" in process.stdout
    paths = json.loads((tmp_path / "paths.json").read_text())
    assert (tmp_path / "foreign/keep.txt").read_text() == "unregistered contents"
    assert (Path(paths["tmp"]) / "moved").is_dir()
    if substitution in ("root", "root-open-race"):
        assert (Path(paths["copy"]) / "keep.txt").read_text() == "replacement root contents"


def test_actual_session_keeps_partial_enospc_copy_and_propagates_the_error(tmp_path: Path) -> None:
    process = _session(tmp_path, '''
import errno
import json
from pathlib import Path
import shutil
import pytest
import immutable_test_template as templates

def test_case(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    (source / "controls.tar.gz").write_bytes(b"artificial package")
    def full(original, destination):
        Path(destination).write_bytes(b"retained partial bytes")
        raise OSError(errno.ENOSPC, "deliberate space exhaustion")
    monkeypatch.setattr(templates, "_copy_template_file", full)
    with pytest.raises(shutil.Error, match="deliberate space exhaustion"):
        templates.copy_template(source, tmp_path / "partial")
    Path("partial.json").write_text(json.dumps(str(tmp_path / "partial")))
''')
    assert process.returncode == 0, process.stdout + process.stderr
    partial = Path(json.loads((tmp_path / "partial.json").read_text()))
    assert (partial / "controls.tar.gz").read_bytes() == b"retained partial bytes"


def test_actual_session_keeps_copies_outside_function_temp_including_dot_dot(tmp_path: Path) -> None:
    process = _session(tmp_path, '''
import json
from pathlib import Path
from immutable_test_template import copy_template

def test_case(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "controls.tar.gz").write_bytes(b"outside consumer inputs")
    ordinary = copy_template(source, tmp_path.parent / "outside-ordinary")
    escaped = copy_template(source, tmp_path / ".." / "outside-dot-dot")
    own = copy_template(source, tmp_path / "owned")
    (own / "outside-link").symlink_to(ordinary, target_is_directory=True)
    Path("outside.json").write_text(json.dumps([str(ordinary), str(escaped), str(own)]))
''')
    assert process.returncode == 0, process.stdout + process.stderr
    ordinary, escaped, own = map(Path, json.loads((tmp_path / "outside.json").read_text()))
    assert (ordinary / "controls.tar.gz").read_bytes() == b"outside consumer inputs"
    assert (escaped / "controls.tar.gz").read_bytes() == b"outside consumer inputs"
    assert own.is_dir() and list(own.iterdir()) == []
