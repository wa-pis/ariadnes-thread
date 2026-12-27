"""Compact genuine checkouts for cold, purely artificial precision campaigns.

The maintained producer and auditor run unchanged. Their complete Git/content
freeze covers this fixture, while the CI lane separately freezes the full tree.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def create_checkout(destination: Path, source_repository: Path) -> Path:
    """Copy the complete package bytes into a fresh, committed test repository."""
    source = source_repository.resolve(strict=True) / "src/space_nav"
    if source.is_symlink() or not source.is_dir():
        raise ValueError("regular source package required")
    destination.mkdir(parents=True, exist_ok=False)
    inventory: dict[str, str] = {}
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if "__pycache__" in relative.parts or path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_symlink():
            raise ValueError("source package symlink refused: " + str(relative))
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError("regular source package member required: " + str(relative))
        raw = path.read_bytes()
        target = destination / "src/space_nav" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        inventory["src/space_nav/" + relative.as_posix()] = sha256(raw).hexdigest()
    if "src/space_nav/__init__.py" not in inventory:
        raise ValueError("source package initialization required")
    (destination / ".gitignore").write_text("__pycache__/\n*.pyc\n*.pyo\n")
    (destination / "fixture-source.json").write_text(json.dumps({
        "artificial_only": True, "source_files": inventory,
        "historical_qualification_claimed": False,
    }, sort_keys=True) + "\n")
    subprocess.run(["git", "init", "-q", str(destination)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(destination), "add", "-f", ".gitignore", "fixture-source.json", "src"],
                   check=True, capture_output=True)
    subprocess.run([
        "git", "-C", str(destination), "-c", "core.hooksPath=/dev/null",
        "-c", "commit.gpgsign=false", "-c", "user.name=Precision test fixture",
        "-c", "user.email=precision-fixture@example.invalid",
        "commit", "-qm", "artificial precision source checkout",
    ], check=True, capture_output=True)
    return destination.resolve(strict=True)


def cold_command(repository: Path, request: Path, output: Path) -> list[str]:
    """Load the real package from the declared trusted checkout in a cold child.

    Keep the execution root separate from the request operand: a wrong request
    repository must still reach and fail the original production identity gate.
    """
    launcher = """
import importlib.util
import json
from pathlib import Path
import runpy
import sys
repository = Path(sys.argv[1]).resolve(strict=True)
request, output = sys.argv[2:]
assert json.loads(Path(request).read_bytes())['data_profile'] == 'synthetic-qualification'
assert not any(name == 'space_nav' or name.startswith('space_nav.') for name in sys.modules)
sys.path.insert(0, str(repository / 'src'))
spec = importlib.util.find_spec('space_nav')
assert spec is not None and Path(spec.origin).resolve() == repository / 'src/space_nav/__init__.py'
sys.argv = ['space_nav.research_precision_campaign', request, '--output', output]
try:
    runpy.run_module('space_nav.research_precision_campaign', run_name='__main__')
finally:
    assert not any(name.split('.')[0] in ('numpy', 'scipy', 'tudatpy', 'spiceypy')
                   for name in sys.modules)
"""
    return [sys.executable, "-I", "-B", "-c", launcher, str(repository), str(request), str(output)]
