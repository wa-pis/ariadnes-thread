"""Saved-only E45 controlled-evidence custody; no scientific imports or dispatch."""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
from pathlib import Path, PurePosixPath
import tarfile
import tempfile
from collections.abc import Iterator

from . import inputs
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e36.trial import CaseData
from ..research_e37.inputs import read, require


def _relative(name: object) -> str:
    require(type(name) is str and bool(name), "E45 archive path is not a string")
    path = PurePosixPath(name)
    require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name,
            "E45 unsafe controlled archive path")
    return name


@contextmanager
def saved_pack(repo: Path, descriptor: CaseData) -> Iterator[tuple[Path, CaseData]]:
    """Authenticate chunks, then stream only regular exact manifest members to scratch."""
    require(type(descriptor) is dict and set(descriptor) == {"schema", "parts", "manifest_sha256"}
            and descriptor["schema"] == "ariadna-e45-qualified-controls-archive-v1"
            and is_sha256(descriptor["manifest_sha256"]), "E45 invalid controlled pack descriptor")
    parts = descriptor["parts"]
    require(type(parts) is list and bool(parts), "E45 empty controlled archive")
    seen: set[str] = set()
    paths: list[Path] = []
    for item in parts:
        require(type(item) is dict and set(item) == {"path", "sha256", "bytes"}
                and type(item["bytes"]) is int and item["bytes"] > 0
                and is_sha256(item["sha256"]), "E45 invalid controlled archive chunk")
        name = _relative(item["path"])
        require(name not in seen, "E45 duplicate controlled archive chunk")
        seen.add(name)
        path = inputs.safe_file(repo, name)
        require(path.stat().st_size == item["bytes"] and file_sha256(path) == item["sha256"],
                "E45 controlled archive chunk bytes differ")
        paths.append(path)
    with tempfile.TemporaryDirectory(prefix="ariadna-e45-qualification-audit-") as temporary:
        scratch = Path(temporary)
        archive = scratch/"controls.tar.gz"
        with archive.open("xb") as stream:
            for path, item in zip(paths, parts, strict=True):
                copied, digest = 0, hashlib.sha256()
                with path.open("rb") as source:
                    for block in iter(lambda: source.read(1024*1024), b""):
                        copied += len(block)
                        digest.update(block)
                        stream.write(block)
                require(copied == item["bytes"] and digest.hexdigest() == item["sha256"],
                        "E45 controlled archive changed while copying")
        root = scratch/"raw"
        root.mkdir()
        reached: set[str] = set()
        manifest: CaseData | None = None
        with tarfile.open(archive, mode="r|gz") as stream:
            for member in stream:
                name = _relative(member.name)
                require(member.isfile() and name not in reached, "E45 archive has nonregular/duplicate member")
                if manifest is None:
                    require(name == "manifest.json", "E45 controlled manifest is not first")
                else:
                    require(name in manifest["files"], "E45 extra controlled member")
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                source = stream.extractfile(member)
                require(source is not None, "E45 missing controlled member stream")
                count = 0
                digest = hashlib.sha256()
                with source, path.open("xb") as target:
                    for block in iter(lambda: source.read(1024*1024), b""):
                        count += len(block)
                        digest.update(block)
                        target.write(block)
                require(count == member.size, "E45 truncated controlled member")
                if name == "manifest.json":
                    require(digest.hexdigest() == descriptor["manifest_sha256"],
                            "E45 controlled manifest bytes differ")
                    manifest = read(path)
                    require(encode(manifest) == path.read_bytes() and type(manifest.get("files")) is dict,
                            "E45 noncanonical controlled manifest")
                    for file, pin in manifest["files"].items():
                        _relative(file)
                        require(file != "manifest.json" and type(pin) is dict
                                and set(pin) == {"bytes", "sha256"} and type(pin["bytes"]) is int
                                and pin["bytes"] >= 0 and is_sha256(pin["sha256"]),
                                "E45 invalid controlled member pin")
                else:
                    require(manifest is not None and manifest["files"][name] == {
                        "bytes": count, "sha256": digest.hexdigest()}, "E45 controlled member digest differs")
                reached.add(name)
        require(manifest is not None and reached == set(manifest["files"]) | {"manifest.json"},
                "E45 controlled archive missing members")
        yield root, manifest


def audit_qualification(repo: Path, descriptor: CaseData, bundle: CaseData,
                        expected: CaseData, authority: CaseData) -> CaseData:
    """Audit all actual controlled operands; summary flags cannot confer readiness."""
    from .ignition_controls_audit import audit_controls

    with saved_pack(repo, descriptor) as (root, manifest):
        verdict = audit_controls(root, manifest, bundle, expected, authority)
    return verdict
