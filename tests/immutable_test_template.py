"""Share only immutable artificial parents; every mutable consumer gets a copy."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import file_digest
from pathlib import Path
import shutil


def _inventory(root: Path) -> dict[str, tuple[str, str]]:
    """Hash every regular file and inventory directories without following links."""
    if root.is_symlink() or not root.is_dir():
        raise AssertionError("immutable template root is missing or linked")
    result: dict[str, tuple[str, str]] = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise AssertionError("immutable template has linked member: " + name)
        if path.is_dir():
            result[name] = ("directory", "")
        elif path.is_file():
            with path.open("rb") as stream:
                result[name] = ("file", file_digest(stream, "sha256").hexdigest())
        else:
            raise AssertionError("immutable template has nonregular member: " + name)
    return result


@contextmanager
def immutable_template(root: Path) -> Iterator[Path]:
    """Fail teardown if any shared parent bytes or member identities changed."""
    before = _inventory(root)
    try:
        yield root
    finally:
        after = _inventory(root)
        if before != after:
            changed = sorted(name for name in before.keys() | after.keys()
                             if before.get(name) != after.get(name))
            raise AssertionError("immutable template changed: " + ", ".join(changed))


def copy_template(source: Path, destination: Path) -> Path:
    """Create an independent mutable tree with the original copytree semantics."""
    if source.is_symlink() or not source.is_dir():
        raise AssertionError("immutable template root is missing or linked")
    parent, target = source.resolve(strict=True), destination.resolve()
    if parent == target or target.is_relative_to(parent) or parent.is_relative_to(target):
        raise ValueError("template and consumer must be disjoint")
    return Path(shutil.copytree(source, destination))
