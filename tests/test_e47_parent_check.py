"""Raw process/data fixtures for a cold-check protocol; no native qualification."""
from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e33.native import qualification_inputs
from space_nav.research_e47 import parent_check as pc

Record = dict[str, Any]
REPO = Path(__file__).resolve().parents[1]


def put(path: Path, value: Record) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pc.encode(value))


def source_fixture(root: Path) -> tuple[Path, Record, Record, Record]:
    """Small real files, explicitly no claim that their package is qualified."""
    repo = root / "artificial-old-repo"
    names = ("trajectory.py", "research_e41/continuation.py", "research_e47/seed.py",
             "research_e47/native_entry.py")
    for name in names:
        path = repo / "src/space_nav" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# manufactured old-generation source/data fixture\n")
    current = pc.sources(repo)
    old = {name: value for name, value in current.items() if "research_e47" not in name}
    return repo, old, current, qualification_inputs(REPO)["runtime"]


def process_fixture(parent: Any, prefix: Record, repo: Path, output: Path) -> Record:
    """Manufacture raw subprocess facts only; production validate is unchanged."""
    output.mkdir()
    before = pc.snapshot(repo, parent.root)
    put(output / "before.json", before)
    put(output / "after.json", before)
    for name in before["inputs"]["sources"]:
        path = output / "old-source" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / name, path)
    shutil.copyfile(parent.root / "qualification.json", output / "qualification.json")
    stdout = {"schema": pc.OUTPUT, "inputs": before["inputs"],
        "entry_path": str(repo / "src/space_nav/research_e47/native_entry.py"),
        "main_argv": ["check", str(parent.root), str(repo)],
        "main_stdout_hex": pc.encode(prefix).hex(), "prefix": prefix}
    put(output / "stdout", stdout)
    (output / "stderr").write_bytes(b"")
    process = {"argv": pc.argv(repo, parent.root), "cwd": str(repo), "returncode": 0,
        "executable": pc.descriptor(Path(sys.executable)),
        "stdout": pc.descriptor(output / "stdout"), "stderr": pc.descriptor(output / "stderr")}
    put(output / "process.json", process)
    receipt = {"schema": pc.SCHEMA, "producer_source": pc.descriptor(Path(pc.__file__).resolve()),
        "driver_sha256": hashlib.sha256(pc.DRIVER.encode("ascii")).hexdigest(),
        "before": pc.descriptor(output / "before.json"), "after": pc.descriptor(output / "after.json"),
        "process": pc.descriptor(output / "process.json"), "source_root": str(output / "old-source"),
        "qualification": pc.descriptor(output / "qualification.json")}
    put(output / "receipt.json", receipt)
    assert pc.validate(receipt, parent=parent.root, prefix=prefix) == prefix
    return receipt


@pytest.mark.parametrize("which", ["event", "process", "candidate", "extra-event"])
def test_checked_parent_mutation_fails_before_alias_or_duplicate_use(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, which: str) -> None:
    from test_e47_continuous_bridge import E47Parent
    from space_nav.research_e47 import native_entry as entry, seed

    f = E47Parent(monkeypatch, tmp_path, rejected=True)
    store = f.open()
    initial = seed.initial(f.value, store)
    paths = {"event": "events/event-00000000.json", "process": "process.json",
             "candidate": "observations/case-00000000/case.json",
             "extra-event": "events/event-00000001.json"}
    path = f.parent.root / paths[which]
    put(path, {"tampered": True})
    calls = len(f.original.physical.events)
    with pytest.raises(ValueError, match="custody changed"):
        store.row("baseline-T2")
    with pytest.raises(ValueError, match="custody changed"):
        entry._reject_duplicate_parent_candidate(
            store, initial, {"offset_hex": [(0.0).hex()] * 7}, f.base)
    assert len(f.original.physical.events) == calls


@pytest.mark.parametrize("which", ["argv", "returncode", "stdout", "source", "runtime", "old-Q"])
def test_raw_old_process_identity_is_validated_not_pass_flags(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, which: str) -> None:
    from test_e47_continuous_bridge import E47Parent

    f = E47Parent(monkeypatch, tmp_path)
    receipt = pc.read(f.check_path)
    process_path = pc.pin(receipt["process"])
    process = pc.read(process_path)
    if which in ("argv", "returncode"):
        if which == "argv":
            process["argv"][1] = "-B"  # Removing isolation is not another accepted entry.
        else:
            process["returncode"] = 9
        put(process_path, process)
        receipt["process"] = pc.descriptor(process_path)
    elif which == "stdout":
        path = pc.pin(process["stdout"])
        output = pc.read(path)
        output["prefix"]["last_state"]["radius_hex"] = (9.0).hex()
        output["prefix"]["last_state_sha256"] = pc.digest(output["prefix"]["last_state"])
        put(path, output)
        process["stdout"] = pc.descriptor(path)
        put(process_path, process)
        receipt["process"] = pc.descriptor(process_path)
    elif which == "source":
        (Path(receipt["source_root"]) / "src/space_nav/research_e47/native_entry.py").write_text("changed")
    elif which == "runtime":
        for role in ("before", "after"):
            path = pc.pin(receipt[role])
            value = pc.read(path)
            value["inputs"]["runtime"]["python_sha256"] = "a" * 64
            put(path, value)
            receipt[role] = pc.descriptor(path)
    else:
        path = pc.pin(receipt["qualification"])
        value = pc.read(path)
        value["invented"] = True
        put(path, value)
        receipt["qualification"] = pc.descriptor(path)
    with pytest.raises(ValueError):
        pc.validate(receipt, parent=f.parent.root, prefix=f.prefix)


@pytest.mark.parametrize("mutate", [False, True])
def test_producer_uses_fixed_subprocess_and_preserves_failed_raw_evidence(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, mutate: bool) -> None:
    from test_e47_continuous_bridge import E47Parent

    f = E47Parent(monkeypatch, tmp_path)
    raw = (f.receipt_root / "stdout").read_bytes()
    calls = []

    def process(args: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        calls.append(args)
        assert args == pc.argv(f.old_repo, f.parent.root)
        assert kwargs == {"cwd": f.old_repo, "capture_output": True, "check": False}
        if mutate:
            (f.old_repo / "src/space_nav/research_e47/native_entry.py").write_text("changed while checking")
        return subprocess.CompletedProcess(args, 0, raw, b"manufactured process boundary\n")

    monkeypatch.setattr(pc.subprocess, "run", process)  # Raw process boundary only.
    output = tmp_path / "produced"
    if mutate:
        with pytest.raises(ValueError, match="generation changed"):
            pc.produce(f.old_repo, f.parent.root, output)
        assert (output / "stdout").read_bytes() == raw and (output / "process.json").is_file()
        assert not (output / "receipt.json").exists()
    else:
        receipt = pc.produce(f.old_repo, f.parent.root, output)
        assert pc.validate(receipt, parent=f.parent.root, prefix=f.prefix) == f.prefix
    assert len(calls) == 1


def test_producer_refuses_changed_generation_and_relocated_logical_repo(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from test_e47_continuous_bridge import E47Parent

    f = E47Parent(monkeypatch, tmp_path)
    monkeypatch.setattr(pc.subprocess, "run", lambda *a, **k: pytest.fail("must fail before launching"))
    clone = tmp_path / "clone"
    shutil.copytree(f.old_repo, clone)
    with pytest.raises(ValueError, match="logical launch identity"):
        pc.produce(clone, f.parent.root, tmp_path / "clone-check")
    (f.old_repo / "src/space_nav/research_e47/native_entry.py").write_text("next generation")
    with pytest.raises(ValueError, match="generation changed"):
        pc.produce(f.old_repo, f.parent.root, tmp_path / "late-check")
    # Later admission verifies the preserved old process/tree; it does not run
    # a relocated clone or pretend current source bytes still belong to old Q.
    assert pc.validate(pc.read(f.check_path), parent=f.parent.root, prefix=f.prefix) == f.prefix


@pytest.mark.parametrize("which", ["event", "candidate"])
def test_second_read_authenticates_exact_bytes_even_after_custody_check(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, which: str) -> None:
    from test_e47_continuous_bridge import E47Parent
    from space_nav.research_e47 import native_entry as entry, seed

    f = E47Parent(monkeypatch, tmp_path, rejected=True)
    store = f.open()
    initial = seed.initial(f.value, store)
    receipt = pc.read(f.check_path)
    if which == "event":
        actual = pc.validate

        def validated(value: Record, **kwargs: Any) -> Record:
            checked = actual(value, **kwargs)
            put(f.parent.root / "events/event-00000000.json", {"changed_after_check": True})
            return checked

        monkeypatch.setattr(pc, "validate", validated)
        with pytest.raises(ValueError, match="changed during read"):
            pc.events(receipt, f.parent.root)
    else:
        original = pc.events

        def checked_events(value: Record, parent: Path) -> list[Record]:
            result = original(value, parent)
            put(parent / "observations/case-00000000/case.json", {"changed_after_check": True})
            return result

        monkeypatch.setattr(pc, "events", checked_events)
        with pytest.raises(ValueError, match="changed during read"):
            entry._reject_duplicate_parent_candidate(
                store, initial, {"offset_hex": [(0.0).hex()] * 7}, f.base)
