"""Preserve every original member of the official failed CI759 artifact."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

ROOT = Path(__file__).parent
ARCHIVE = ROOT / "artifact-archive-01.stdout"
EXPECTED = "03d274489157f2ad7797b72edc3625d4ba36a0733142590f2ad6cd3141f28f17"


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    assert sha(ARCHIVE) == EXPECTED
    metadata = json.loads((ROOT / "artifacts-metadata-01.stdout").read_bytes())
    rows = [row for row in metadata["artifacts"] if row["id"] == 18360682132]
    assert len(rows) == 1 and rows[0]["digest"] == "sha256:" + EXPECTED
    assert rows[0]["name"] == "validation-portable-52989392437-1"
    assert rows[0]["workflow_run"]["head_sha"] == "0b47656641fd924956f07073c8f34a38424b8657"
    output = ROOT / "members"
    output.mkdir()
    members = []
    with zipfile.ZipFile(ARCHIVE) as archive:
        infos = archive.infolist()
        assert len({info.filename for info in infos}) == len(infos)
        for info in infos:
            path = PurePosixPath(info.filename)
            assert not path.is_absolute() and ".." not in path.parts
            assert not stat.S_ISLNK(info.external_attr >> 16)
            target = output.joinpath(*path.parts)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, target.open("xb") as stream:
                while chunk := source.read(1024 * 1024):
                    stream.write(chunk)
            assert target.stat().st_size == info.file_size
            members.append({"path": info.filename, "bytes": info.file_size,
                            "sha256": sha(target)})
    report = {"schema": "ariadna-ci759-official-failed-artifact-members-v1",
              "archive_sha256": EXPECTED, "members": members,
              "member_count": len(members), "member_bytes": sum(row["bytes"] for row in members),
              "scientific_execution_authorized": False}
    with (ROOT / "artifact-members.json").open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(json.dumps({key: value for key, value in report.items() if key != "members"}))
    print(json.dumps([row["path"] for row in members]))


if __name__ == "__main__":
    main()
