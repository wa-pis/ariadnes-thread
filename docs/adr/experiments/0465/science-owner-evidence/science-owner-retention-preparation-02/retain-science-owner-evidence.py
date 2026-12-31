"""Copy reviewed text evidence only after the actual retainer has exited raw0."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
from typing import Any

type Record = dict[str, Any]
BASE = Path("/Users/agrudin/ariadna/e47-implementation-20261229")
REPO = Path("/Users/agrudin/dev/my/ariadna")
ROOT = BASE / "science-owner-retention-preparation-02"
PROPOSAL = ROOT / "retention-proposal.json"
DESTINATION = REPO / "docs/adr/experiments/0465/science-owner-evidence"
Q_PATH = REPO / "docs/adr/experiments/0465-qualification.json"
READY = BASE / "postfull-retention-readiness-02"
RETAINER = BASE / "numerical-ci-qualification-20261230-04/retain-e47.py"
RETAINER_SHA = "f26a8eebc55970af302a2fa00912e9ca4be3f310ca27e2bcbeeb63e634f9ee24"
PYTHON = Path("/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12")
SOURCE_DIGEST = "a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de"
CURRENT = {
    "scripts/e47_science_owner.py": "8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334",
    "tests/test_e47_science_owner.py": "6985e4d023a0bbd7263e452cd37ae8ad422e2810cada2a425fdba3e37015e0c3",
    "scripts/e47_qualification_owner.py": "960573efd7b1d7c08c2bdede10da694b61424e96998826272c8f964b575d19cc",
}
MANIFESTS = (
    (
        "science-owner-controller-01",
        "81432368be868cf75b7a0906f25a9b8503e475b66d5d101d689c4ccbceae3dbc",
        469,
    ),
    (
        "science-owner-controller-supplement-01",
        "f5fd0b633d5c1cb49e823fd0cc4dd68c3ea8b27046dcca19299546a6d37541dc",
        960,
    ),
)
REPLAY = {
    "replay-science-owner-final.py": "81f9f237b3572472792f85d9b2191ba09d687f2c9b0c8346487a8fcf588873c3",
    "science-owner-final-replay-01.process.json": "b38f3b5a1a4ff83d6ace18c89c0f4ceec917be238f77947bfaf0e5b57a023a3f",
    "science-owner-final-replay-01.stdout": "c512db17b1e11d8842feeeae69c4f45eb94426144f26f4f6d413a0d286837c38",
    "science-owner-final-replay-01.stderr": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
}
CACHES = {"__pycache__", ".pytest_cache", ".ruff_cache", "pytest-cache", ".git"}
SECRET_NAMES = {
    ".env",
    ".netrc",
    "id_rsa",
    "id_ed25519",
    "credentials",
    "credentials.json",
}
SECRET_PATTERNS = (
    rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    rb"\bAKIA[0-9A-Z]{16}\b",
    rb"\bgh[pousr]_[A-Za-z0-9]{20,}\b",
    rb"\bgithub_pat_[A-Za-z0-9_]{20,}\b",
    rb"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b",
    rb"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{20,}=*",
    rb"[A-Za-z][A-Za-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@",
)


def require(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode(
        "ascii"
    )


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def unlinked(path: Path) -> None:
    require(
        path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)),
        "relative or symlink path refused: " + str(path),
    )


def raw_file(path: Path) -> bytes:
    unlinked(path)
    require(
        path.is_file() and stat.S_ISREG(path.stat().st_mode),
        "regular file missing: " + str(path),
    )
    return path.read_bytes()


def pin(path: Path) -> Record:
    return {"path": str(path), "sha256": digest(raw_file(path))}


def read(path: Path) -> Record:
    value = json.loads(raw_file(path))
    require(type(value) is dict, "JSON object required: " + str(path))
    return value


def clean(path: Path, raw: bytes) -> None:
    require(
        not any(
            p in CACHES
            or p.endswith(".app")
            or p in SECRET_NAMES
            or p.startswith(".env.")
            for p in path.parts
        )
        and path.suffix
        not in (".pyc", ".pyo", ".so", ".dylib", ".o", ".a", ".exe", ".bin"),
        "excluded path category: " + str(path),
    )
    require(
        b"\x00" not in raw
        and not raw.startswith(
            (
                b"\x7fELF",
                b"MZ",
                b"\x1f\x8b",
                b"PK\x03\x04",
                b"%PDF-",
                b"bplist00",
                b"\xcf\xfa\xed\xfe",
                b"\xfe\xed\xfa\xcf",
                b"\xca\xfe\xba\xbe",
            )
        ),
        "binary content refused: " + str(path),
    )
    raw.decode("utf-8", errors="strict")
    require(
        not any(re.search(pattern, raw) for pattern in SECRET_PATTERNS),
        "restricted credential marker detected: " + str(path),
    )
    for name, value in os.environ.items():
        if len(value) >= 12 and re.search(
            r"TOKEN|SECRET|PASSWORD|CREDENTIAL|PRIVATE_KEY", name, re.I
        ):
            variants = (value.encode(), json.dumps(value)[1:-1].encode())
            require(
                not any(item in raw for item in variants),
                "environment credential match detected: " + str(path),
            )


def relative(value: str) -> str:
    p = PurePosixPath(value)
    require(
        type(value) is str
        and not p.is_absolute()
        and bool(p.parts)
        and all(part not in (".", "..") for part in p.parts)
        and str(p) == value,
        "unsafe retention path",
    )
    return value


def catalog() -> Record:
    """Rebuild the exact selected packet; this function writes nothing."""
    for name, expected in CURRENT.items():
        require(
            pin(REPO / name)["sha256"] == expected,
            "held canonical input changed: " + name,
        )
    rows: dict[str, Record] = {}
    duplicate_rows: list[Record] = []

    def add(path: Path, expected: str, size: int | None, provenance: str) -> None:
        raw = raw_file(path)
        require(
            digest(raw) == expected and (size is None or len(raw) == size),
            "selected bytes changed: " + str(path),
        )
        clean(path, raw)
        rel = relative(str(path.relative_to(BASE)))
        row = {
            "source_path": str(path),
            "retention_relative_path": rel,
            "bytes": len(raw),
            "sha256": expected,
            "provenance": [provenance],
        }
        if rel in rows:
            original = rows[rel]
            require(
                original["sha256"] == expected and original["bytes"] == len(raw),
                "conflicting duplicate retention path",
            )
            duplicate_rows.append(
                {
                    "retention_relative_path": rel,
                    "sha256": expected,
                    "provenance": provenance,
                }
            )
            original["provenance"].append(provenance)
        else:
            rows[rel] = row

    for name, expected, count in MANIFESTS:
        path = BASE / name / "curation-manifest.json"
        require(pin(path)["sha256"] == expected, "original curation changed: " + name)
        value = read(path)
        require(
            value["member_count"] == len(value["members"]) == count
            and value["member_bytes"] == sum(row["bytes"] for row in value["members"]),
            "curation totals differ",
        )
        add(path, expected, None, name + ":original-curation-manifest")
        for row in value["members"]:
            require(
                str(Path(row["source_path"]).relative_to(BASE))
                == relative(row["retention_relative_path"]),
                "curation source/destination mapping differs",
            )
            add(Path(row["source_path"]), row["sha256"], row["bytes"], name)
    for name, expected in REPLAY.items():
        add(
            BASE / "pareto-integration-01" / name,
            expected,
            None,
            "root-final-cold-replay",
        )
    replay = read(
        BASE / "pareto-integration-01/science-owner-final-replay-01.process.json"
    )
    require(
        type(replay["raw_wait_status"]) is int
        and replay["raw_wait_status"] == 0
        and type(replay["returncode"]) is int
        and replay["returncode"] == 0,
        "root cold replay failed",
    )
    for side in ("stdout", "stderr"):
        require(
            replay[side + "_sha256"] == REPLAY["science-owner-final-replay-01." + side],
            "root replay stream binding differs",
        )
    verdict = read(BASE / "pareto-integration-01/science-owner-final-replay-01.stdout")
    require(
        verdict["passed"] is True
        and verdict["claims_consumed"] == verdict["physical_integrations"] == 0
        and verdict["controller_sha256"] == CURRENT["scripts/e47_science_owner.py"],
        "root replay verdict differs",
    )
    add(
        Path(__file__).absolute(),
        pin(Path(__file__).absolute())["sha256"],
        None,
        "retention-helper-reviewed-source",
    )
    return {
        "files": [rows[k] for k in sorted(rows)],
        "deduplicated_rows": duplicate_rows,
        "source_manifests": [
            {"path": str(BASE / name / "curation-manifest.json"), "sha256": expected}
            for name, expected, _ in MANIFESTS
        ],
    }


def retention_guard() -> Record:
    """Require the actual terminal retainer and its exact canonical Q receipt."""
    process_path = READY / "retainer-process.process.json"
    require(
        process_path.is_file(),
        "actual retainer terminal receipt is absent; checkout remains frozen",
    )
    process = read(process_path)
    require(
        type(process["raw_wait_status"]) is int
        and process["raw_wait_status"] == 0
        and type(process["returncode"]) is int
        and process["returncode"] == 0,
        "actual retainer did not finish raw0/return0; checkout remains frozen",
    )
    config_path = READY / "retention-config.final.json"
    require(
        process["argv"] == [str(PYTHON), "-IB", str(RETAINER), str(config_path)],
        "actual retainer argv differs",
    )
    require(pin(RETAINER)["sha256"] == RETAINER_SHA, "actual retainer source differs")
    config = read(config_path)
    require(
        config["repo"] == str(REPO)
        and config["ready_for_retention"] is True
        and config["root_make_exit_and_frozen_verdict_confirmed"] is True
        and config["pending_external_inputs"] == []
        and config["qualification_relative"] == str(Q_PATH.relative_to(REPO))
        and config["retainer"] == pin(RETAINER),
        "actual retainer configuration differs",
    )
    streams = {}
    for side in ("stdout", "stderr"):
        path = READY / ("retainer-process." + side)
        raw = raw_file(path)
        clean(path, raw)
        require(
            digest(raw) == process[side + "_sha256"],
            "actual retainer stream binding differs",
        )
        streams[side] = pin(path)
    require(
        raw_file(READY / "retainer-process.stderr") == b"",
        "actual retainer stderr is not empty",
    )
    require(Q_PATH.is_file(), "canonical0465 Q is absent; checkout remains frozen")
    q = read(Q_PATH)
    sources = {
        str(p.relative_to(REPO)): digest(raw_file(p))
        for p in sorted((REPO / "src/space_nav").rglob("*.py"))
    }
    require(
        q["schema"] == "ariadna-e47-continuous-qualification-v1"
        and q["inputs"]["sources"] == sources
        and len(sources) == 184
        and digest(encode(sources)) == SOURCE_DIGEST
        and q["qualification_only"] is True
        and q["retained_executed"] is False,
        "canonical0465 Q source/scope differs",
    )
    verdict = read(READY / "retainer-process.stdout")
    require(
        verdict["qualification"] == str(Q_PATH)
        and verdict["sha256"] == pin(Q_PATH)["sha256"]
        and verdict["source_count"] == 184
        and verdict["saved_receipt_replayed"] is True
        and verdict["claims_consumed"] == verdict["scientific_imports"] == 0
        and verdict["retained_mission_dispatch"] is False,
        "actual terminal retainer does not bind canonical0465 Q",
    )
    return {
        "retainer_process": pin(process_path),
        "stdout": streams["stdout"],
        "stderr": streams["stderr"],
        "retainer": pin(RETAINER),
        "configuration": pin(config_path),
        "qualification": pin(Q_PATH),
        "retainer_raw_wait_status": 0,
        "retainer_returncode": 0,
        "source184_sha256": SOURCE_DIGEST,
    }


def put(path: Path, raw: bytes) -> None:
    """Write one new regular file, never replacing an existing entry."""
    unlinked(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    unlinked(path.parent)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(raw_file(path) == raw, "copied bytes differ: " + str(path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal-sha256", required=True)
    parser.add_argument(
        "--copy",
        action="store_true",
        help="create the fixed new canonical evidence directory",
    )
    args = parser.parse_args(argv)
    # This gate precedes every prospective canonical mutation, including mkdir.
    gate = retention_guard()
    proposal_raw = raw_file(PROPOSAL)
    require(
        digest(proposal_raw) == args.proposal_sha256, "reviewed proposal bytes differ"
    )
    proposal = read(PROPOSAL)
    require(
        proposal["schema"] == "ariadna-science-owner-retention-proposal-v1"
        and proposal["destination"] == str(DESTINATION)
        and proposal["helper"] == pin(Path(__file__).absolute()),
        "reviewed retention scope differs",
    )
    selected = catalog()
    require(
        all(
            proposal[k] == selected[k]
            for k in ("files", "source_manifests", "deduplicated_rows")
        ),
        "reviewed selection differs from original pinned packets",
    )
    unlinked(DESTINATION)
    require(
        not DESTINATION.exists(),
        "destination already exists; no merge or overwrite permitted",
    )
    if not args.copy:
        print(
            json.dumps(
                {
                    "ready_for_copy": True,
                    "files": len(selected["files"]),
                    "gate": gate,
                    "canonical_writes": 0,
                },
                sort_keys=True,
            )
        )
        return 0
    prepared = {}
    for row in selected["files"]:
        raw = raw_file(Path(row["source_path"]))
        require(
            digest(raw) == row["sha256"] and len(raw) == row["bytes"],
            "selected bytes changed before copy",
        )
        prepared[row["retention_relative_path"]] = raw
    sources = {
        row["retention_relative_path"]: row["source_path"] for row in selected["files"]
    }
    prepared[str(PROPOSAL.relative_to(BASE))] = proposal_raw
    sources[str(PROPOSAL.relative_to(BASE))] = str(PROPOSAL)
    for descriptor in (gate["retainer_process"], gate["stdout"], gate["stderr"]):
        source = Path(descriptor["path"])
        rel = relative(str(source.relative_to(BASE)))
        require(
            rel not in prepared,
            "dynamic prerequisite unexpectedly duplicates selected evidence",
        )
        prepared[rel], sources[rel] = raw_file(source), str(source)
    for rel, raw in prepared.items():
        clean(Path(rel), raw)
    require(retention_guard() == gate, "retainer/Q operands changed before copy")
    DESTINATION.mkdir()
    files = {}
    for rel, raw in sorted(prepared.items()):
        put(DESTINATION / rel, raw)
        files[rel] = {
            "sha256": digest(raw),
            "bytes": len(raw),
            "original_path": sources[rel],
        }
    admission = {
        "schema": "ariadna-science-owner-retention-admission-v1",
        "gate": gate,
        "proposal": pin(PROPOSAL),
        "helper": proposal["helper"],
        "current_source_pins": CURRENT,
        "physical_integrations": 0,
        "scientific_claims": 0,
        "scope": "Exact text evidence retained after actual successful retainer; no scientific authority.",
    }
    admission_raw = encode(admission)
    put(DESTINATION / "retention-admission.json", admission_raw)
    files["retention-admission.json"] = {
        "sha256": digest(admission_raw),
        "bytes": len(admission_raw),
        "original_path": None,
    }
    require(
        retention_guard() == gate and catalog() == selected,
        "original admission/source operands changed during copy",
    )
    members = {
        "schema": "ariadna-science-owner-retained-members-v1",
        "files": files,
        "file_count": len(files),
        "bytes": sum(value["bytes"] for value in files.values()),
        "source_manifests": selected["source_manifests"],
        "deduplicated_rows": selected["deduplicated_rows"],
        "member_manifest_self_excluded": True,
        "original_external_dependencies_required": True,
        "native_bundles_caches_symlinks_excluded": True,
        "credential_marker_scan_passed": True,
        "scope": "Verbatim process-mechanism evidence only; original absolute descriptors are unchanged.",
    }
    put(DESTINATION / "members.json", encode(members))
    print(
        json.dumps(
            {
                "retained_at": str(DESTINATION),
                "members": pin(DESTINATION / "members.json"),
                "file_count": len(files),
                "physical_integrations": 0,
                "scientific_claims": 0,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print("retention refused: " + str(error), file=sys.stderr)
        raise SystemExit(2) from error
