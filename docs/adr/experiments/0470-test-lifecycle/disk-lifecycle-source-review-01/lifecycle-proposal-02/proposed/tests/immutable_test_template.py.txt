"""Share only immutable artificial parents; every mutable consumer gets a copy."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import errno
from hashlib import file_digest
import os
from pathlib import Path
import shutil
import stat
import sys

_CLONE_MIN_BYTES = 8 * 1024 * 1024
_mutable_consumers: dict[Path, tuple[int, int]] = {}


def _clone_file(source: Path, destination: Path) -> None:
    """Use independent APFS extents; never hardlink or replace an existing file."""
    import ctypes

    library = ctypes.CDLL(None, use_errno=True)
    try:
        clone = library.clonefile
    except AttributeError as error:
        raise OSError(errno.ENOSYS, "clonefile is unavailable") from error
    clone.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
    clone.restype = ctypes.c_int
    # CLONE_NOFOLLOW | CLONE_ACL, matching the qualified private-copy control.
    if clone(os.fsencode(source), os.fsencode(destination), 1 | 4) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(source), None, str(destination))


def _copy_template_file(source: str, destination: str) -> str:
    """Avoid repeated large archive allocation while retaining copy2 semantics."""
    original, copied = Path(source), Path(destination)
    if sys.platform == "darwin" and original.name == "controls.tar.gz":
        metadata = original.lstat()
        if stat.S_ISREG(metadata.st_mode) and metadata.st_size >= _CLONE_MIN_BYTES:
            try:
                _clone_file(original, copied)
            except OSError as error:
                if error.errno not in (errno.EXDEV, errno.ENOTSUP, errno.ENOSYS, errno.EINVAL):
                    raise
            else:
                shutil.copystat(original, copied)
                return str(copied)
    return shutil.copy2(source, destination)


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
    copied = Path(shutil.copytree(source, destination, copy_function=_copy_template_file))
    metadata = copied.lstat()
    _mutable_consumers[copied.resolve(strict=True)] = (metadata.st_dev, metadata.st_ino)
    return copied


def finish_template_consumers(root: Path, *, successful: bool) -> None:
    """Release only registered function-temp copies after every test phase passes."""
    root = Path(os.path.abspath(root))
    consumers = {path: identity for path, identity in _mutable_consumers.items()
                 if path.is_relative_to(root)}
    for path in consumers:
        del _mutable_consumers[path]
    if not successful:
        return
    for path, identity in consumers.items():
        if any(parent.is_symlink() for parent in (path, *path.parents)):
            raise AssertionError("mutable template cleanup refused linked path: " + str(path))
        if not shutil.rmtree.avoids_symlink_attacks:
            raise AssertionError("mutable template cleanup needs fd-safe rmtree")
        try:
            directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except FileNotFoundError:
            continue  # The test already removed its own copy.
        try:
            metadata = os.fstat(directory)
            if not stat.S_ISDIR(metadata.st_mode) or (metadata.st_dev, metadata.st_ino) != identity:
                raise AssertionError("mutable template cleanup refused replaced root: " + str(path))
            # Anchor every removal to the authenticated owned inode. Keep its tiny
            # empty directory: unlinking the top path could race a replacement.
            with os.scandir(directory) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        shutil.rmtree(entry.name, dir_fd=directory)
                    else:
                        os.unlink(entry.name, dir_fd=directory)
        finally:
            os.close(directory)
