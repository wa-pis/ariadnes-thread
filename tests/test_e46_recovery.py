"""Durable authority and genuine process-death controls, without native work."""

from __future__ import annotations

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from types import SimpleNamespace

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e41 import continuation_recovery as recovery
from space_nav.research_e41 import continuation_entry as entry


def test_permanent_claim_is_shared_across_checkouts_and_never_reissued(tmp_path: Path) -> None:
    registry = tmp_path / "state"
    recovery.claim(tmp_path / "first", "a" * 64, "run", tmp_path / "output", registry=registry)
    claim = registry / "claims" / ("a" * 64 + "-run.claim")
    original = claim.read_bytes()
    assert json.loads(original)["consumed"] is True
    with pytest.raises(FileExistsError):
        recovery.claim(tmp_path / "second", "a" * 64, "run", tmp_path / "other", registry=registry)
    assert claim.read_bytes() == original
    recovery.claim(tmp_path / "second", "a" * 64, "audit", tmp_path / "output", registry=registry)


def test_visible_legacy_claim_is_preserved_and_blocks_any_checkout(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    name = "ariadna-e46-old-domain-" + "b" * 64 + "-run.claim"
    raw = b"preserve malformed consumption evidence\n"
    (legacy / name).write_bytes(raw)
    monkeypatch.setattr(recovery.tempfile, "gettempdir", lambda: str(legacy))
    registry = tmp_path / "state"
    with pytest.raises(ValueError, match="legacy exclusive claim is already consumed"):
        recovery.claim(tmp_path / "another", "b" * 64, "run", tmp_path / "output", registry=registry)
    assert (legacy / name).read_bytes() == raw
    assert (registry / "claims" / ("legacy-" + name)).read_bytes() == raw
    assert not (registry / "claims" / ("b" * 64 + "-run.claim")).exists()


def test_consumed_parent_requires_exact_preserved_evidence(tmp_path: Path) -> None:
    registry, evidence = tmp_path / "state", tmp_path / "inventory.json"
    evidence.write_bytes(encode({"old_execution": "interrupted", "new_execution": False}))
    path = recovery.mark_consumed("c" * 64, evidence, registry=registry)
    original = path.read_bytes()
    assert recovery.consumed("c" * 64, registry=registry)["evidence"]["bytes"] == evidence.stat().st_size
    assert recovery.mark_consumed("c" * 64, evidence, registry=registry) == path
    with pytest.raises(FileExistsError):
        recovery.claim(tmp_path / "repo", "c" * 64, "run", tmp_path / "output", registry=registry)
    evidence.write_bytes(b"changed evidence")
    with pytest.raises(ValueError, match="parent consumption evidence differs"):
        recovery.consumed("c" * 64, registry=registry)
    assert path.read_bytes() == original


@pytest.mark.parametrize("path", ["/private/tmp/e46", "/private/var/folders/e46"])
def test_native_output_cannot_use_mac_volatile_storage(path: str) -> None:
    with pytest.raises(ValueError, match="permanent storage"):
        recovery.require_persistent(Path(path))


def test_durable_publication_is_exclusive_and_tree_refuses_symlinks(tmp_path: Path) -> None:
    tree = tmp_path / "tree"
    tree.mkdir()
    path = tree / "state.json"
    recovery.durable_write(path, {"complete": True})
    recovery.sync_tree(tree)
    assert path.read_bytes() == encode({"complete": True})
    with pytest.raises(FileExistsError):
        recovery.durable_write(path, {"complete": False})
    alias = tree / "alias"
    alias.symlink_to(path)
    with pytest.raises(ValueError, match="symbolic durable path"):
        recovery.sync_tree(tree)
    with pytest.raises(ValueError, match="symbolic durable path"):
        recovery.durable_write(alias, {})


def test_inspection_is_bounded_and_ignores_uncommitted_publication(tmp_path: Path) -> None:
    events = tmp_path / "events"
    events.mkdir()
    # A large/sparse committed event is deliberately invalid JSON: inspection
    # must report metadata without reading or interpreting its scientific row.
    event = events / "event-00000000.json"
    with event.open("wb") as stream:
        stream.truncate(200_000_000)
    (events / ".tnw-refusal-pending.tmp").write_bytes(b"{partial")
    report = entry.inspect(tmp_path)
    assert report["scientifically_verified"] is False
    assert report["committed_events"] == 1
    assert report["last_event"] == {"name": event.name, "bytes": 200_000_000}
    assert report["uncommitted_event_files"] == [".tnw-refusal-pending.tmp"]
    assert len(encode(report)) < 2000


def test_refused_preliminary_audit_never_consumes_claim(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root, repo = tmp_path / "run", tmp_path / "repo"
    root.mkdir()
    repo.mkdir()

    def refused(*args: object, **kwargs: object) -> dict[str, object]:
        raise ValueError("manufactured incomplete package")

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("incomplete audit consumed its one-shot claim")

    monkeypatch.setattr(entry, "audit", refused)
    monkeypatch.setattr(entry, "claim", forbidden)
    monkeypatch.setattr(entry, "sys", SimpleNamespace(flags=SimpleNamespace(isolated=True)))
    with pytest.raises(ValueError, match="manufactured incomplete package"):
        entry.main(["audit", str(root), str(repo)], boundary=SimpleNamespace())
    assert not (tmp_path / "run-audit.json").exists()


def test_successful_preliminary_audit_is_evaluated_once_before_claim(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root, repo, registry = tmp_path / "run", tmp_path / "repo", tmp_path / "state"
    root.mkdir()
    repo.mkdir()
    recovery.durable_write(root / "request.json", {"qualification_sha256": "f" * 64})
    recovery.durable_write(root / "process.json", {"status": "returned"})
    calls: list[str] = []
    verdict = {"artifact_valid": True, "native_arcs": 0, "manufactured": True}

    def checked(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append("audit")
        return verdict

    def sealed(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append("seal")
        return {"status": "returned"}

    def claimed(*args: object, **kwargs: object) -> None:
        calls.append("claim")
        assert kwargs["registry"] == registry

    monkeypatch.setattr(entry, "audit", checked)
    monkeypatch.setattr(entry, "_process_seal", sealed)
    monkeypatch.setattr(entry, "claim", claimed)
    monkeypatch.setattr(entry, "sys", SimpleNamespace(flags=SimpleNamespace(isolated=True)))
    entry.main(["audit", str(root), str(repo)],
               boundary=SimpleNamespace(recovery_registry=lambda path: registry))
    assert calls == ["audit", "seal", "claim"]
    assert (tmp_path / "run-audit.json").read_bytes() == encode(verdict)


def _child(code: str, *arguments: Path | str) -> subprocess.Popen[bytes]:
    return subprocess.Popen([sys.executable, "-IB", "-c", code, *map(str, arguments)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def test_sigkill_releases_global_lease_but_preserves_consumed_claim_and_evidence(tmp_path: Path) -> None:
    registry, output = tmp_path / "state", tmp_path / "completed.json"
    code = ("import signal,sys\nfrom pathlib import Path\n"
            "from space_nav.research_e41 import continuation_recovery as r\n"
            "registry,output=map(Path,sys.argv[1:])\n"
            "with r.active_run(registry=registry):\n"
            " r.claim(Path('/manufactured/first'),'d'*64,'run',output,registry=registry)\n"
            " r.durable_write(output,{'complete':True,'native_arcs':0})\n"
            " print('committed',flush=True)\n"
            " signal.pause()\n")
    child = _child(code, registry, output)
    try:
        assert child.stdout is not None
        assert child.stdout.readline() == b"committed\n"
        contender = subprocess.run([sys.executable, "-IB", "-c",
            "from pathlib import Path\nfrom space_nav.research_e41 import continuation_recovery as r\n"
            "import sys\nregistry=Path(sys.argv[1])\nwith r.active_run(registry=registry):\n"
            " r.claim(Path('/manufactured/second'),'e'*64,'run',Path('/unused'),registry=registry)\n",
            str(registry)], stdin=subprocess.DEVNULL, capture_output=True, timeout=30, check=False)
        assert contender.returncode != 0 and b"BlockingIOError" in contender.stderr
        assert not (registry / "claims" / ("e" * 64 + "-run.claim")).exists()
        os.kill(child.pid, signal.SIGKILL)
        assert child.wait(timeout=30) == -signal.SIGKILL
        assert output.read_bytes() == encode({"complete": True, "native_arcs": 0})
        with recovery.active_run(registry=registry):
            with pytest.raises(FileExistsError):
                recovery.claim(tmp_path / "repo", "d" * 64, "run", output, registry=registry)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=30)
        if child.stdout is not None:
            child.stdout.close()
        if child.stderr is not None:
            child.stderr.close()


@pytest.mark.parametrize("after", [False, True])
def test_sigkill_never_exposes_partial_final_json(tmp_path: Path, after: bool) -> None:
    output = tmp_path / "state.json"
    code = ("import os,signal,sys\nfrom pathlib import Path\n"
            "from space_nav.research_e41 import continuation_recovery as r\n"
            "output=Path(sys.argv[1])\n"
            "if sys.argv[2]=='before':\n"
            " def stopped_link(*args,**kwargs):\n"
            "  print('uncommitted',flush=True)\n"
            "  signal.pause()\n"
            " os.link=stopped_link\n"
            "r.durable_write(output,{'completed':True,'native_arcs':0})\n"
            "print('committed',flush=True)\n"
            "signal.pause()\n")
    child = _child(code, output, "after" if after else "before")
    try:
        assert child.stdout is not None
        assert child.stdout.readline() == (b"committed\n" if after else b"uncommitted\n")
        os.kill(child.pid, signal.SIGKILL)
        assert child.wait(timeout=30) == -signal.SIGKILL
        if after:
            assert output.read_bytes() == encode({"completed": True, "native_arcs": 0})
        else:
            assert not output.exists()
            assert len(list(tmp_path.glob(".tnw-refusal-*.tmp"))) == 1
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=30)
        if child.stdout is not None:
            child.stdout.close()
        if child.stderr is not None:
            child.stderr.close()
