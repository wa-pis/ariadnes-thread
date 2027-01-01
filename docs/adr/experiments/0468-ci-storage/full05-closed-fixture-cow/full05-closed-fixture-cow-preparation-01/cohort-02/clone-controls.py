"""Bounded, reviewable CoW replacement of 21 inactive Full05 cohort2 fixture copies."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time
from typing import Any
import uuid


ROOT = Path(
    "/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05/pytest/pytest-of-agrudin/pytest-0"
)
EXPECTED = "9f9a85775b2b074d5daec697b0989c6cef0cfe6a1aa90b4e3a61215b35ce7426"
SIZE = 552317160
WORK = Path(__file__).resolve().parent
PROVENANCE = "com.apple.provenance"


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def write(path: Path, value: Any) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def load_pinned(path: Path, digest: str) -> dict[str, Any]:
    if sha(path) != digest:
        raise ValueError(f"pin mismatch: {path}")
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError("expected JSON object")
    return value


def attributes(path: Path) -> dict[str, str]:
    library = ctypes.CDLL(None, use_errno=True)
    listing = library.listxattr
    listing.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    listing.restype = ctypes.c_ssize_t
    getter = library.getxattr
    getter.argtypes = [
        ctypes.c_char_p,
        ctypes.c_char_p,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.c_uint32,
        ctypes.c_int,
    ]
    getter.restype = ctypes.c_ssize_t
    encoded = os.fsencode(path)
    length = listing(encoded, None, 0, 1)
    if length < 0:
        raise OSError(ctypes.get_errno(), str(path))
    names = ctypes.create_string_buffer(length)
    count = listing(encoded, names, length, 1)
    if count < 0:
        raise OSError(ctypes.get_errno(), str(path))
    result: dict[str, str] = {}
    for name in sorted(item for item in names.raw[:count].split(b"\0") if item):
        size = getter(encoded, name, None, 0, 0, 1)
        if size < 0:
            raise OSError(ctypes.get_errno(), str(path))
        buffer = ctypes.create_string_buffer(size)
        size = getter(encoded, name, buffer, size, 0, 1)
        if size < 0:
            raise OSError(ctypes.get_errno(), str(path))
        result[name.decode()] = buffer.raw[:size].hex()
    return result


def pin(path: Path) -> dict[str, Any]:
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError(f"not an independent regular file: {path}")
    digest = sha(path)
    listing = subprocess.run(
        ["/bin/ls", "-lde", str(path)], check=True, capture_output=True, text=True
    ).stdout.splitlines()
    xattrs = attributes(path)
    after = path.lstat()

    def identity(value: os.stat_result) -> tuple[int, int, int, int, int]:
        return (
            value.st_dev,
            value.st_ino,
            value.st_size,
            value.st_mtime_ns,
            value.st_ctime_ns,
        )

    if identity(before) != identity(after):
        raise RuntimeError(f"changed while reading: {path}")
    return {
        "path": str(path),
        "sha256": digest,
        "size": after.st_size,
        "dev": after.st_dev,
        "ino": after.st_ino,
        "nlink": after.st_nlink,
        "ctime_ns": after.st_ctime_ns,
        "atime_ns": after.st_atime_ns,
        "birthtime_ns": round(after.st_birthtime * 1_000_000_000),
        "blocks": after.st_blocks,
        "preserved": {
            "mode": stat.S_IMODE(after.st_mode),
            "uid": after.st_uid,
            "gid": after.st_gid,
            "mtime_ns": after.st_mtime_ns,
            "flags": after.st_flags,
            "xattrs_hex": xattrs,
            "acl_lines": listing[1:],
        },
    }


def free_bytes() -> int:
    value = os.statvfs(ROOT)
    return value.f_bavail * value.f_frsize


def clone(source: Path, destination: Path) -> None:
    library = ctypes.CDLL(None, use_errno=True)
    function = library.clonefile
    function.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
    function.restype = ctypes.c_int
    # CLONE_NOFOLLOW | CLONE_ACL. Parent components are independently checked.
    if function(os.fsencode(source), os.fsencode(destination), 1 | 4) != 0:
        raise OSError(ctypes.get_errno(), f"clonefile {source} -> {destination}")


def validate_path(path: Path) -> None:
    relative = path.relative_to(ROOT)
    if len(relative.parts) != 3 or relative.parts[1:] != ("repo", "controls.tar.gz"):
        raise ValueError(f"outside exact operand class: {path}")
    if not relative.parts[0].startswith("test_"):
        raise ValueError("not a portable test directory")
    for component in (ROOT, path.parent.parent, path.parent, path):
        if component.is_symlink():
            raise ValueError(f"symlink operand: {component}")
    if ROOT.resolve() != ROOT:
        raise ValueError("root path is indirect")


def verify_payload(value: dict[str, Any]) -> None:
    if value["sha256"] != EXPECTED or value["size"] != SIZE:
        raise ValueError(f"unexpected payload: {value['path']}")


def same_identity(before: dict[str, Any], after: dict[str, Any]) -> bool:
    return all(
        before[key] == after[key]
        for key in (
            "path",
            "dev",
            "ino",
            "ctime_ns",
            "birthtime_ns",
            "size",
            "sha256",
            "preserved",
            "nlink",
            "blocks",
        )
    )


def clone_metadata(value: dict[str, Any]) -> dict[str, Any]:
    """Permit only the observed OS-assigned provenance value of a new inode."""
    preserved = value["preserved"]
    xattrs = preserved["xattrs_hex"]
    return {
        **preserved,
        "xattrs_hex": {
            name: data for name, data in xattrs.items() if name != PROVENANCE
        },
        "provenance_present": PROVENANCE in xattrs,
    }


def provenance_change(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    old = before["preserved"]["xattrs_hex"].get(PROVENANCE)
    new = after["preserved"]["xattrs_hex"].get(PROVENANCE)
    return {
        "name": PROVENANCE,
        "before_hex": old,
        "after_hex": new,
        "value_changed": old != new,
        "allowed_only_for_replaced_new_inode": True,
        "written_or_restored_by_helper": False,
    }


def verify_final_identity(
    before: list[dict[str, Any]], after: list[dict[str, Any]], replaced: set[str]
) -> list[dict[str, Any]]:
    if (
        not before
        or not after
        or before[0]["path"] in replaced
        or not same_identity(before[0], after[0])
    ):
        raise RuntimeError("anchor full identity changed")
    changes: list[dict[str, Any]] = []
    for old, new in zip(before, after, strict=True):
        if old["path"] != new["path"]:
            raise RuntimeError("final operand order or pathname changed")
        if old["path"] in replaced:
            if (
                clone_metadata(old) != clone_metadata(new)
                or old["ino"] == new["ino"]
                or old["dev"] != new["dev"]
                or new["nlink"] != 1
                or old["size"] != new["size"]
                or old["sha256"] != new["sha256"]
            ):
                raise RuntimeError("replaced file exceeded the exact identity contract")
            changes.append({"path": old["path"], **provenance_change(old, new)})
        elif not same_identity(old, new):
            raise RuntimeError("unreplaced file full identity changed")
    if {change["path"] for change in changes} != replaced:
        raise RuntimeError("unaccounted replacement")
    return changes


def replace_one(
    anchor: Path, original: dict[str, Any], output: Path, number: int
) -> dict[str, Any]:
    destination = Path(original["path"])
    validate_path(destination)
    before = pin(destination)
    if not same_identity(original, before):
        raise RuntimeError("destination changed since admitted inspection")
    temporary = destination.with_name(f".controls.tar.gz.cow-{uuid.uuid4().hex}.tmp")
    write(
        output / f"operation-{number:02d}-before.json",
        {"before": before, "temporary": str(temporary), "free_bytes": free_bytes()},
    )
    clone(anchor, temporary)
    os.utime(
        temporary,
        ns=(before["atime_ns"], before["preserved"]["mtime_ns"]),
        follow_symlinks=False,
    )
    copied = pin(temporary)
    verify_payload(copied)
    if (
        clone_metadata(copied) != clone_metadata(before)
        or copied["dev"] != before["dev"]
        or copied["ino"] == before["ino"]
    ):
        raise RuntimeError(
            "cloned metadata or independent inode mismatch; original retained"
        )
    write(output / f"operation-{number:02d}-clone.json", copied)
    current = pin(destination)
    if not same_identity(before, current):
        raise RuntimeError(
            "destination changed before atomic replacement; original retained"
        )
    os.replace(temporary, destination)
    parent_fd = os.open(destination.parent, os.O_RDONLY)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)
    after = pin(destination)
    verify_payload(after)
    if (
        clone_metadata(after) != clone_metadata(before)
        or after["preserved"] != copied["preserved"]
        or after["ino"] != copied["ino"]
    ):
        raise RuntimeError("post-replacement verification failed")
    result = {
        "before": before,
        "after": after,
        "free_bytes": free_bytes(),
        "inode_change_expected": True,
        "ctime_change_expected": True,
        "birth_identity_change_allowed": True,
        "provenance": provenance_change(before, after),
    }
    write(output / f"operation-{number:02d}-after.json", result)
    return after


def tiny_control(output: Path) -> dict[str, Any]:
    source = output / "tiny-anchor.bin"
    destination = output / "tiny-clone.bin"
    source.write_bytes(b"A" * 8192)
    clone(source, destination)
    if (
        source.stat().st_ino == destination.stat().st_ino
        or source.stat().st_dev != ROOT.stat().st_dev
    ):
        raise RuntimeError("not an independent same-volume clone")
    with destination.open("r+b") as stream:
        stream.write(b"B")
        stream.flush()
        os.fsync(stream.fileno())
    if (
        source.read_bytes() != b"A" * 8192
        or destination.read_bytes() != b"B" + b"A" * 8191
    ):
        raise RuntimeError("copy-on-write isolation control failed")
    with source.open("r+b") as stream:
        stream.seek(1)
        stream.write(b"C")
        stream.flush()
        os.fsync(stream.fileno())
    if destination.read_bytes() != b"B" + b"A" * 8191:
        raise RuntimeError("reverse copy-on-write isolation control failed")
    return {
        "source": pin(source),
        "clone": pin(destination),
        "independent_writes_both_directions": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("inspect", "control", "bulk"))
    parser.add_argument("plan", type=Path)
    parser.add_argument("plan_sha256")
    parser.add_argument("output", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--receipt-sha256")
    arguments = parser.parse_args()
    plan = load_pinned(arguments.plan, arguments.plan_sha256)
    if plan["helper_sha256"] != sha(Path(__file__)) or plan["root"] != str(ROOT):
        raise ValueError("helper or root pin mismatch")
    if plan["allowed_new_inode_xattr_value_change"] != PROVENANCE:
        raise ValueError("unexpected metadata exception")
    if arguments.output.parent.resolve() != WORK:
        raise ValueError(
            "output must be a fresh direct child of the reviewed work directory"
        )
    for protected in plan["protected_pins"]:
        if sha(Path(protected["path"])) != protected["sha256"]:
            raise ValueError("protected raw/support pin changed")
    paths = [Path(item) for item in plan["paths"]]
    if len(paths) != 21 or len(set(paths)) != 21:
        raise ValueError("expected exact21 distinct operands")
    for path in paths:
        validate_path(path)
    arguments.output.mkdir(parents=False, exist_ok=False)
    write(
        arguments.output / "started.json",
        {
            "stage": arguments.stage,
            "time_ns": time.time_ns(),
            "plan_sha256": arguments.plan_sha256,
            "helper_sha256": plan["helper_sha256"],
            "free_bytes": free_bytes(),
        },
    )
    before_free = free_bytes()
    values = [pin(path) for path in paths]
    for value in values:
        verify_payload(value)
    if (
        len({json.dumps(clone_metadata(value), sort_keys=True) for value in values})
        != 1
    ):
        raise ValueError("metadata differs; do not normalize historical copies")
    if (
        len({value["dev"] for value in values}) != 1
        or len({value["ino"] for value in values}) != 21
    ):
        raise ValueError("expected same-volume independent files")
    write(arguments.output / "before-pins.json", {"rows": values})
    prior: dict[str, Any] | None = None
    if arguments.stage != "inspect":
        if arguments.receipt is None or arguments.receipt_sha256 is None:
            raise ValueError("pinned prior receipt required")
        prior = load_pinned(arguments.receipt, arguments.receipt_sha256)
        expected_stage = "inspect" if arguments.stage == "control" else "control"
        if (
            prior["stage"] != expected_stage
            or prior["plan_sha256"] != arguments.plan_sha256
            or not prior["success"]
        ):
            raise ValueError("invalid predecessor receipt")
        if not all(
            same_identity(old, new)
            for old, new in zip(prior["after_pins"], values, strict=True)
        ):
            raise ValueError("operands changed since predecessor receipt")
    results: list[dict[str, Any]] = []
    if arguments.stage == "control":
        write(
            arguments.output / "tiny-cow-control.json", tiny_control(arguments.output)
        )
        results.append(replace_one(paths[0], values[1], arguments.output, 1))
    elif arguments.stage == "bulk":
        if (
            prior is None
            or prior["reclaimed_bytes_observed"] < plan["minimum_control_reclaim_bytes"]
        ):
            raise ValueError(
                "one-file control did not establish sufficient actual free-space recovery"
            )
        for number in range(2, 21):
            results.append(
                replace_one(paths[0], values[number], arguments.output, number)
            )
    final = [pin(path) for path in paths]
    for value in final:
        verify_payload(value)
    provenance_changes = verify_final_identity(
        values, final, {item["path"] for item in results}
    )
    for protected in plan["protected_pins"]:
        if sha(Path(protected["path"])) != protected["sha256"]:
            raise RuntimeError("protected raw/support pin changed")
    result = {
        "schema": "ariadna-full05-cohort2-private-portable-cow-v2",
        "stage": arguments.stage,
        "success": True,
        "plan_sha256": arguments.plan_sha256,
        "helper_sha256": plan["helper_sha256"],
        "before_free_bytes": before_free,
        "after_free_bytes": free_bytes(),
        "reclaimed_bytes_observed": free_bytes() - before_free,
        "replacements": len(results),
        "after_pins": final,
        "new_inode_provenance": provenance_changes,
        "all_unreplaced_full_identity_unchanged": True,
        "scope": "only listed old portable archive copies; no raw/live/source/Q mutation",
    }
    write(arguments.output / "result.json", result)
    print(
        json.dumps(
            {key: value for key, value in result.items() if key != "after_pins"},
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
