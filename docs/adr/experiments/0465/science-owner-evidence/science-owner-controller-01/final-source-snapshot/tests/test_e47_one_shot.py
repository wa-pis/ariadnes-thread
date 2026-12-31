"""Injected observer accounting; actual launchd lifecycle is qualified separately."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import resource
import signal
import subprocess
from types import FrameType

import pytest

from space_nav.research_e47 import one_shot as helper


def _prepare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, parent: int = 1) -> tuple[Path, Path]:
    output = tmp_path / "observer"
    output.mkdir()
    app = {"pid": 10, "ppid": 1, "birth": [100, 0], "executable": "/synthetic/app",
           "argv": ["/synthetic/app"], "coalitions": [10, 11]}
    plan = {"schema": helper.SCHEMA, "label": "org.ariadna.synthetic", "uid": 501,
            "argv": ["/synthetic/python", "/synthetic/worker"], "cwd": str(tmp_path),
            "output": str(output), "qualification_sha256": "0" * 64,
            "proposal_sha256": "1" * 64, "interactive_app_identity": app}
    path = tmp_path / "plan.json"
    helper.publish(path, plan)
    identity = app | {"pid": 123, "ppid": parent, "coalitions": [20, 21]}
    def process_identity(pid: int) -> dict[str, object]:
        return identity

    def launchctl(argv: list[str], *, capture_output: bool) -> subprocess.CompletedProcess[bytes]:
        assert capture_output
        return subprocess.CompletedProcess(argv, 0, b"synthetic launchd raw facts", b"")

    def register(signum: int, handler: Callable[[int, FrameType | None], None]) -> None:
        pass

    monkeypatch.setattr(helper.owner, "identity", process_identity)
    monkeypatch.setattr(helper.subprocess, "run", launchctl)
    monkeypatch.setattr(helper.signal, "signal", register)

    class Child:
        pid: int = 456
        returncode: int | None = None

        def __init__(self, argv: list[str], **kwargs: object) -> None:
            assert argv == plan["argv"]
            assert kwargs["start_new_session"] is False
            assert kwargs["cwd"] == str(tmp_path)

    monkeypatch.setattr(helper.subprocess, "Popen", Child)
    return path, output


@pytest.mark.parametrize("status,returncode", [(0, 0), (7 << 8, 7), (signal.SIGKILL, -signal.SIGKILL)])
def test_observer_preserves_raw_wait_and_durable_exclusive_receipts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, status: int, returncode: int,
) -> None:
    path, output = _prepare(tmp_path, monkeypatch)
    usage = resource.struct_rusage((.125, .03125, 4096, *([0] * 13)))

    def wait4(pid: int, flags: int) -> tuple[int, int, resource.struct_rusage]:
        assert pid == 456 and flags == helper.os.WNOHANG
        return pid, status, usage

    monkeypatch.setattr(helper.os, "wait4", wait4)
    assert helper.observe(path) == (0 if returncode == 0 else 1)
    result = helper.owner.read(output / "observer-exit.json")
    assert result["raw_wait_status"] == status and result["returncode"] == returncode
    assert result["user_cpu_s"] == .125 and result["max_rss_bytes"] == 4096
    assert result["worker_stdout_sha256"] == helper.digest(output / "worker.stdout")
    assert helper.owner.read(output / "observer-start.json")["plan_sha256"] == helper.digest(path)
    before = (output / "observer-exit.json").read_bytes()
    with pytest.raises(FileExistsError):
        helper.publish(output / "observer-exit.json", {"success": True})
    assert (output / "observer-exit.json").read_bytes() == before


def test_observer_refuses_application_parent_before_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path, output = _prepare(tmp_path, monkeypatch, parent=999)
    with pytest.raises(ValueError, match="not launchd-owned"):
        helper.observe(path)
    assert not list(output.iterdir())


def test_observer_cancellation_retains_signal_and_raw_child_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path, output = _prepare(tmp_path, monkeypatch)
    handlers: dict[int, Callable[[int, FrameType | None], None]] = {}
    killed: list[tuple[int, int]] = []
    usage = resource.struct_rusage((.125, .03125, 4096, *([0] * 13)))

    def register(signum: int, handler: Callable[[int, FrameType | None], None]) -> None:
        handlers[signum] = handler

    def kill(pid: int, signum: int) -> None:
        killed.append((pid, signum))

    def wait4(pid: int, flags: int) -> tuple[int, int, resource.struct_rusage]:
        if flags == helper.os.WNOHANG:
            handlers[signal.SIGTERM](signal.SIGTERM, None)
            return 0, 0, usage
        assert flags == 0 and killed == [(456, signal.SIGTERM)]
        return pid, signal.SIGTERM, usage

    monkeypatch.setattr(helper.signal, "signal", register)
    monkeypatch.setattr(helper.os, "kill", kill)
    monkeypatch.setattr(helper.os, "wait4", wait4)
    assert helper.observe(path) == 1
    assert helper.owner.read(output / "cancel-request.json")["signals"] == [signal.SIGTERM]
    receipt = helper.owner.read(output / "observer-exit.json")
    assert receipt["raw_wait_status"] == signal.SIGTERM
    assert receipt["returncode"] == -signal.SIGTERM
