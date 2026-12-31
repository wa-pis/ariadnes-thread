"""External candidate for the one inferred watchdog-test node; never applied."""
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

    def armed_request(*args: Any, **kwargs: Any) -> Any:
        remaining, interval = signal.getitimer(signal.ITIMER_REAL)
        assert 0 < remaining <= trial._CAPS['total'] and interval == 0
        active = signal.getsignal(signal.SIGALRM)
        assert callable(active) and active != handler
        assert signal.SIGALRM not in signal.pthread_sigmask(signal.SIG_BLOCK, set())
        entered.append(True)
        # Deliver to this process only; verify the installed real handler, not host latency.
        signal.raise_signal(signal.SIGALRM)
        raise AssertionError('watchdog signal handler did not interrupt the request')

    monkeypatch.setattr(trial, '_request', armed_request)
    try:
        with pytest.raises(TimeoutError, match='outer derived phase/episode deadline exhausted'):
            trial.run_episode(tmp_path/'absent', tmp_path/'out')
        assert entered == [True]
        assert not (tmp_path/'out').exists()
        assert signal.getitimer(signal.ITIMER_REAL) == timer
        assert signal.getsignal(signal.SIGALRM) == handler
        assert signal.pthread_sigmask(signal.SIG_BLOCK, set()) == mask
    finally:
        # A failing cleanup regression must not leave the rest of the test process armed.
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, handler)
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)
