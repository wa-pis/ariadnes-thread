"""Actual artificial subprocesses exercise E22 deadlines and group cleanup."""

from __future__ import annotations

import os
from pathlib import Path
import signal
import sys
import time

import pytest

from space_nav import research_sensitivity_cli as runner

pytestmark = pytest.mark.skipif(
    not hasattr(os, "killpg"), reason="E22 process-group watchdog requires POSIX"
)


def test_success_preserves_complete_binary_stdout_and_first_last_stderr(
    tmp_path: Path,
) -> None:
    output, errors = tmp_path / "stdout", tmp_path / "stderr"
    code = (
        "import sys\n"
        "sys.stdout.buffer.write(bytes(range(256))*257)\n"
        "sys.stderr.buffer.write(b'first failure\\n'+b'x'*20000+b'\\nlast detail')\n"
    )
    report = runner._watch_worker(
        [sys.executable, "-I", "-B", "-c", code], output, errors,
        time.monotonic() + 5.0, runner._Logs(),
    )
    assert report["exit_code"] == 0
    assert output.read_bytes() == bytes(range(256)) * 257
    assert errors.read_bytes() == b"first failure\n" + b"x" * 20000 + b"\nlast detail"


@pytest.mark.parametrize("closed_pipes", [False, True])
def test_stalled_process_honours_original_deadline_after_pipe_closure(
    tmp_path: Path, closed_pipes: bool,
) -> None:
    code = "import os,time;"
    if closed_pipes:
        code += "os.close(1);os.close(2);"
    code += "time.sleep(30)"
    before = time.monotonic()
    with pytest.raises(TimeoutError, match="deadline"):
        runner._watch_worker(
            [sys.executable, "-I", "-B", "-c", code], tmp_path / "stdout",
            tmp_path / "stderr", before + 0.3, runner._Logs(),
        )
    assert time.monotonic() - before < 3.0


@pytest.mark.parametrize("inherit_pipes", [False, True])
def test_exited_leader_cannot_leave_live_descendant(
    tmp_path: Path, inherit_pipes: bool,
) -> None:
    heartbeat, identity = tmp_path / "heartbeat", tmp_path / "descendant.pid"
    child = (
        "from pathlib import Path;import os,time\n"
        f"Path({str(identity)!r}).write_text(str(os.getpid()))\n"
        f"p=Path({str(heartbeat)!r})\n"
        "while True:\n"
        " with p.open('ab') as stream:stream.write(b'.')\n"
        " time.sleep(.005)\n"
    )
    redirection = "" if inherit_pipes else ",stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL"
    leader = (
        "import subprocess,sys,time;from pathlib import Path\n"
        f"subprocess.Popen([sys.executable,'-I','-B','-c',{child!r}]{redirection})\n"
        f"p=Path({str(heartbeat)!r});cutoff=time.monotonic()+2\n"
        "while not p.exists():\n"
        " assert time.monotonic()<cutoff\n"
        " time.sleep(.005)\n"
        "print('leader finished',flush=True)\n"
    )
    try:
        arguments = (
            [sys.executable, "-I", "-B", "-c", leader], tmp_path / "stdout",
            tmp_path / "stderr", time.monotonic() + 0.5, runner._Logs(),
        )
        if inherit_pipes:
            with pytest.raises(TimeoutError, match="deadline"):
                runner._watch_worker(*arguments)
        else:
            assert runner._watch_worker(*arguments)["exit_code"] == 0
        assert (tmp_path / "stdout").read_bytes() == b"leader finished\n"
        assert heartbeat.stat().st_size > 0
        count = heartbeat.stat().st_size
        time.sleep(0.06)
        assert heartbeat.stat().st_size == count
    finally:
        if identity.exists():
            try:
                os.kill(int(identity.read_text()), signal.SIGKILL)
            except ProcessLookupError:
                pass


def test_dynamic_phase_deadline_still_applies_with_closed_pipes(
    tmp_path: Path,
) -> None:
    ready = tmp_path / "ready"
    code = (
        "import os,time;from pathlib import Path\n"
        "os.close(1);os.close(2)\n"
        f"Path({str(ready)!r}).touch()\n"
        "time.sleep(30)\n"
    )
    began = time.monotonic()
    phase_deadline = began + 5.0

    def deadline() -> float:
        nonlocal phase_deadline
        if ready.exists() and phase_deadline == began + 5.0:
            phase_deadline = time.monotonic() + 0.15
        return phase_deadline

    with pytest.raises(TimeoutError, match="deadline"):
        runner._watch_worker(
            [sys.executable, "-I", "-B", "-c", code], tmp_path / "stdout",
            tmp_path / "stderr", began + 5.0, runner._Logs(),
            deadline_provider=deadline,
        )
    assert ready.exists()
    assert phase_deadline < began + 5.0
    assert phase_deadline <= time.monotonic() < began + 3.0
