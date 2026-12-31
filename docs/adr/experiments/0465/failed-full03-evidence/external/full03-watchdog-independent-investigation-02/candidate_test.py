"""Held02 external candidate; actual full traceback is still prerequisite."""
from pathlib import Path
import signal
from typing import Any
import pytest
from space_nav import research_central_trial_cli as trial

def test_watchdog_is_active_before_first_request_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    handler = signal.getsignal(signal.SIGALRM)
    timer = signal.getitimer(signal.ITIMER_REAL)
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    entered: list[bool] = []
    assert timer == (0.0, 0.0)
    assert signal.SIGALRM not in signal.sigpending()

    def sentinel(signum: int, frame: Any) -> None:
        raise AssertionError('the caller sentinel must not handle the watchdog signal')

    def armed_request(*args: Any, **kwargs: Any) -> Any:
        remaining, interval = signal.getitimer(signal.ITIMER_REAL)
        assert 0 < remaining <= trial._CAPS['total'] and interval == 0
        active = signal.getsignal(signal.SIGALRM)
        assert callable(active) and active is not sentinel
        assert signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK, set())
        entered.append(True)
        # Deliver only to this process; host scheduling latency is not the oracle.
        signal.raise_signal(signal.SIGALRM)
        raise AssertionError('watchdog signal handler did not interrupt the request')

    monkeypatch.setattr(trial, '_request', armed_request)
    try:
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
        signal.signal(signal.SIGALRM, sentinel)
        with pytest.raises(TimeoutError, match='outer derived phase/episode deadline exhausted'):
            trial.run_episode(tmp_path/'absent', tmp_path/'out')
        assert entered == [True]
        assert not (tmp_path/'out').exists()
        assert signal.getitimer(signal.ITIMER_REAL) == timer
        assert signal.getsignal(signal.SIGALRM) is sentinel
        assert signal.pthread_sigmask(signal.SIG_BLOCK, set()) == mask | {signal.SIGALRM}
        assert signal.SIGALRM not in signal.sigpending()
    finally:
        # Restore the test-owned state safely even after a broken watchdog assertion.
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
        signal.setitimer(signal.ITIMER_REAL, 0)
        if signal.SIGALRM in signal.sigpending():
            signal.sigwait({signal.SIGALRM})
        signal.signal(signal.SIGALRM, handler)
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)
