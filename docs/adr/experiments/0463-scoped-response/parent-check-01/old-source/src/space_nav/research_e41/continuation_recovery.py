"""Durable E46 evidence and consumed authority, without a resume route."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e37.inputs import require

PROTOCOL = "ariadna-e46-durable-recovery-v1"
PARENT_Q = "0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d"
CLAIM_SCHEMA = "ariadna-e46-permanent-claim-v1"


def state_root() -> Path:
    """Return the canonical retained registry shared by all local checkouts."""
    return Path.home() / "ariadna" / "e46-state"


def _unlinked(path: Path) -> None:
    require(not any(item.is_symlink() for item in (path, *path.parents)),
            "E46 symbolic durable path")


def require_persistent(path: Path) -> None:
    """Refuse macOS volatile storage and linked retained-output ancestors."""
    path = path.absolute()
    _unlinked(path)
    resolved = path.resolve()
    volatile = (Path("/tmp"), Path("/private/tmp"), Path("/var/folders"),
                Path("/private/var/folders"), Path(tempfile.gettempdir()).resolve())
    require(not any(resolved == item or resolved.is_relative_to(item) for item in volatile),
            "E46 retained output and claims require permanent storage")


def sync_directory(path: Path) -> None:
    """Commit directory entries without following symbolic links."""
    _unlinked(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def sync_ancestors(path: Path) -> None:
    """Commit a newly created output's reachability through all parent entries."""
    for directory in (path, *path.parents):
        sync_directory(directory)


def durable_write(path: Path, payload: object) -> None:
    """Publish complete JSON exclusively, then commit its directory entry."""
    _unlinked(path)
    _publish(path, encode(payload))
    sync_directory(path.parent)


def sync_tree(root: Path) -> None:
    """Commit one completed evidence subtree, including its creation entry."""
    _unlinked(root)
    require(root.is_dir(), "E46 missing durable evidence tree")
    paths = sorted(root.rglob("*"))
    for path in paths:
        _unlinked(path)
        require(path.is_file() or path.is_dir(), "E46 nonregular durable evidence")
        if path.is_file():
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    directories = [path for path in paths if path.is_dir()]
    for path in sorted(directories, key=lambda item: len(item.parts), reverse=True):
        sync_directory(path)
    sync_directory(root)
    sync_directory(root.parent)


def _registry(root: Path | None) -> Path:
    selected = state_root() if root is None else root
    _unlinked(selected)
    missing = [item for item in (selected, *selected.parents) if not item.exists()]
    selected.mkdir(parents=True, exist_ok=True)
    for item in reversed(missing):
        sync_directory(item.parent)
    claims = selected / "claims"
    claims.mkdir(exist_ok=True)
    sync_directory(claims)
    sync_ancestors(selected)
    return selected


def _path(root: Path, pin: str, kind: str) -> Path:
    require(kind in ("run", "audit") and is_sha256(pin), "E46 invalid exclusive claim")
    return root / "claims" / f"{pin}-{kind}.claim"


def _descriptor(path: Path) -> dict[str, Any]:
    path = path.absolute()
    _unlinked(path)
    require(path.is_file(), "E46 missing consumption evidence")
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": file_sha256(path)}


def mark_consumed(pin: str, evidence: Path, *, registry: Path | None = None) -> Path:
    """Preserve independently inventoried prior consumption; never clear a claim."""
    root = _registry(registry)
    path = _path(root, pin, "run")
    value = {"schema": CLAIM_SCHEMA, "kind": "run", "qualification_sha256": pin,
             "consumed": True, "reason": "preserved-interrupted-episode",
             "evidence": _descriptor(evidence)}
    if path.exists():
        _unlinked(path)
        require(path.read_bytes() == encode(value), "E46 prior consumed authority differs")
    else:
        durable_write(path, value)
    return path


def consumed(pin: str, *, registry: Path | None = None) -> dict[str, Any]:
    """Authenticate a permanent parent-consumption receipt and its evidence."""
    root = state_root() if registry is None else registry
    path = _path(root, pin, "run")
    _unlinked(path)
    raw = path.read_bytes()
    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw
            and value.get("schema") == CLAIM_SCHEMA and value.get("kind") == "run"
            and value.get("qualification_sha256") == pin and value.get("consumed") is True,
            "E46 parent consumption is not preserved")
    descriptor = value.get("evidence")
    require(type(descriptor) is dict and set(descriptor) == {"path", "bytes", "sha256"}
            and type(descriptor["path"]) is str and Path(descriptor["path"]).is_absolute()
            and descriptor == _descriptor(Path(descriptor["path"])),
            "E46 parent consumption evidence differs")
    return value


def claim(repo: Path, pin: str, kind: str, output: Path, *, registry: Path | None = None) -> None:
    """Consume a canonical permanent right; any legacy checkout claim also blocks."""
    root = _registry(registry)
    path = _path(root, pin, kind)
    legacy = sorted(Path(tempfile.gettempdir()).glob(f"ariadna-e46-*-{pin}-{kind}.claim"))
    if legacy:
        # Preserve even malformed legacy bytes as evidence, without interpreting
        # an absent or invalid receipt as an unused right.
        for item in legacy:
            _unlinked(item)
            target = root / "claims" / ("legacy-" + item.name)
            if not target.exists():
                _publish(target, item.read_bytes())
                sync_directory(target.parent)
        require(False, "E46 legacy exclusive claim is already consumed")
    value = {"schema": CLAIM_SCHEMA, "kind": kind, "qualification_sha256": pin,
             "consumed": True, "output": str(output), "repository": str(repo)}
    durable_write(path, value)


@contextmanager
def active_run(*, registry: Path | None = None) -> Iterator[None]:
    """Hold one kernel-managed local E46 lease across all qualifications."""
    root = _registry(registry)
    path = root / "active-run.lock"
    _unlinked(path)
    descriptor = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as stream:
        sync_directory(root)
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
