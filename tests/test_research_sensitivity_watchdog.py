"""Actual artificial subprocesses exercise E22 deadlines and group cleanup."""

from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
from typing import Any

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


@pytest.mark.parametrize("delivery", ["process", "worker"])
def test_alarm_during_process_creation_reaps_child_before_return(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, delivery: str,
) -> None:
    from space_nav.research_sensitivity_derived import _episode_watchdog

    original_popen = subprocess.Popen
    processes: list[subprocess.Popen[bytes]] = []
    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    ready, stop = threading.Event(), threading.Event()
    worker: threading.Thread | None = None

    def wait_for_signal() -> None:
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})
        ready.set()
        stop.wait(10.)

    if delivery == "worker":
        worker = threading.Thread(target=wait_for_signal, daemon=True)
        worker.start()
        assert ready.wait(2.)

    def interrupted_creation(*args: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
        process = original_popen(*args, **kwargs)
        processes.append(process)
        if delivery == "worker":
            assert worker is not None and worker.ident is not None
            signal.pthread_kill(worker.ident, signal.SIGALRM)
            time.sleep(.02)
        else:
            os.kill(os.getpid(), signal.SIGALRM)
        return process

    monkeypatch.setattr(subprocess, "Popen", interrupted_creation)
    try:
        deadline = time.monotonic()+5.
        with pytest.raises(TimeoutError, match="deadline"):
            with _episode_watchdog(deadline):
                runner._watch_worker(
                    [sys.executable, "-I", "-B", "-c", "import time; time.sleep(30)"],
                    tmp_path/"stdout", tmp_path/"stderr", deadline, runner._Logs(),
                )
        assert len(processes) == 1
        process = processes[0]
        # Do not call poll here: the assertion must not reap a leaked child.
        assert process.returncode is not None
        assert process.stdout is not None and process.stdout.closed
        assert process.stderr is not None and process.stderr.closed
        assert signal.getsignal(signal.SIGALRM) == previous_handler
        assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)
        assert signal.pthread_sigmask(signal.SIG_BLOCK, set()) == previous_mask
    finally:
        stop.set()
        if worker is not None:
            worker.join(1.)
        # Keep a regression failure from leaving the deliberately stalled child.
        for process in processes:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            finally:
                process.wait(timeout=1.)
                if process.stdout is not None:
                    process.stdout.close()
                if process.stderr is not None:
                    process.stderr.close()


def test_child_watchdog_unblocks_inherited_alarm_and_restores_its_mask(
    tmp_path: Path,
) -> None:
    code = (
        "import signal,time\n"
        "from space_nav.research_sensitivity_derived import _episode_watchdog\n"
        "inherited=signal.pthread_sigmask(signal.SIG_BLOCK,set())\n"
        "assert signal.SIGALRM in inherited\n"
        "try:\n"
        " with _episode_watchdog(time.monotonic()+.1):\n"
        "  assert signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK,set())\n"
        "  time.sleep(2)\n"
        "except TimeoutError:\n"
        " print('watchdog-fired',flush=True)\n"
        "else:\n"
        " raise AssertionError('child watchdog did not fire')\n"
        "assert signal.pthread_sigmask(signal.SIG_BLOCK,set())==inherited\n"
        "assert signal.getitimer(signal.ITIMER_REAL)==(0.,0.)\n"
    )
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
    try:
        report = runner._watch_worker(
            [sys.executable, "-I", "-B", "-c", code], tmp_path/"stdout", tmp_path/"stderr",
            time.monotonic()+5., runner._Logs(),
        )
        assert report["exit_code"] == 0
        assert (tmp_path/"stdout").read_bytes() == b"watchdog-fired\n"
        assert signal.SIGALRM in signal.pthread_sigmask(signal.SIG_BLOCK, set())
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)


def test_pending_alarm_during_watchdog_entry_restores_handler_mask_and_timer() -> None:
    # Keep the deliberately pending signal isolated from pytest's worker threads.
    code = """import signal,threading,time
from space_nav.research_sensitivity_derived import _episode_watchdog
ready=threading.Event()
stop=threading.Event()
def worker() -> None:
    signal.pthread_sigmask(signal.SIG_UNBLOCK,{signal.SIGALRM})
    ready.set()
    stop.wait(5)
thread=threading.Thread(target=worker,daemon=True)
thread.start()
assert ready.wait(2)
previous_handler=signal.getsignal(signal.SIGALRM)
assert previous_handler==signal.SIG_DFL
assert signal.getitimer(signal.ITIMER_REAL)==(0.,0.)
previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
try:
    signal.pthread_kill(threading.get_ident(),signal.SIGALRM)
    assert signal.SIGALRM in signal.sigpending()
    try:
        with _episode_watchdog(time.monotonic()+5):
            raise AssertionError('pending alarm did not interrupt entry')
    except TimeoutError:
        pass
    assert signal.getsignal(signal.SIGALRM)==previous_handler
    assert signal.getitimer(signal.ITIMER_REAL)==(0.,0.)
    assert signal.pthread_sigmask(signal.SIG_BLOCK,set())==previous_mask|{signal.SIGALRM}
    assert signal.SIGALRM not in signal.sigpending()
    print('pending cleanup passed',flush=True)
finally:
    signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
    signal.setitimer(signal.ITIMER_REAL,0.)
    if signal.SIGALRM in signal.sigpending():
        signal.sigwait({signal.SIGALRM})
    signal.signal(signal.SIGALRM,previous_handler)
    signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
    stop.set()
    thread.join(1)
"""
    actual = subprocess.run([sys.executable, "-I", "-B", "-c", code],
                            capture_output=True, timeout=10.)
    assert actual.returncode == 0, actual.stdout.decode()+actual.stderr.decode()
    assert actual.stdout == b"pending cleanup passed\n"


def test_alarm_during_cleanup_preserves_the_original_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from space_nav.research_sensitivity_derived import _episode_watchdog

    original_popen = subprocess.Popen
    processes: list[subprocess.Popen[bytes]] = []
    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    cleanup_alarms: list[int] = []

    def interrupted_cleanup(*args: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
        process = original_popen(*args, **kwargs)
        processes.append(process)
        original_wait = process.wait

        def wait_with_alarm(timeout: float | None = None) -> int:
            cleanup_alarms.append(process.pid)
            signal.raise_signal(signal.SIGALRM)
            return original_wait(timeout=timeout)

        process.wait = wait_with_alarm
        return process

    class FailingLogs(runner._Logs):
        def write(self, path: Path, data: bytes) -> None:
            raise ValueError("first log failure")

    monkeypatch.setattr(subprocess, "Popen", interrupted_cleanup)
    try:
        deadline = time.monotonic()+5.
        with pytest.raises(ValueError, match="first log failure"):
            with _episode_watchdog(deadline):
                runner._watch_worker(
                    [sys.executable, "-I", "-B", "-c",
                     "import time; print('ready',flush=True); time.sleep(30)"],
                    tmp_path/"stdout", tmp_path/"stderr", deadline, FailingLogs(),
                )
        assert len(processes) == 1 and cleanup_alarms == [processes[0].pid]
        process = processes[0]
        assert process.returncode is not None
        assert process.stdout is not None and process.stdout.closed
        assert process.stderr is not None and process.stderr.closed
        assert signal.getsignal(signal.SIGALRM) == previous_handler
        assert signal.getitimer(signal.ITIMER_REAL) == (0., 0.)
        assert signal.pthread_sigmask(signal.SIG_BLOCK, set()) == previous_mask
    finally:
        for process in processes:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            finally:
                original_popen.wait(process, timeout=1.)
                if process.stdout is not None:
                    process.stdout.close()
                if process.stderr is not None:
                    process.stderr.close()
