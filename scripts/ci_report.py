"""Passive pytest reporting: flush first failures without changing test selection."""

from __future__ import annotations

from collections.abc import Iterator
import json
import os
from pathlib import Path
import sys
from typing import Any

import pytest

from ci_common import redact, redact_value
from ci_resources import capture_usage, usage_interval

_output: Path | None = None
_selected: list[str] = []
_reports: dict[str, dict[str, str]] = {}
_collection_errors: list[str] = []
_phase_resources: dict[tuple[str, str], dict[str, Any]] = {}


def emit(event: dict[str, Any]) -> None:
    """Append one redacted event and immediately publish failed tracebacks."""
    assert _output is not None
    raw = json.dumps(redact_value(event), sort_keys=True)
    with (_output / "events.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(raw + "\n")
        stream.flush()
    if event.get("event") == "start" or event.get("outcome") == "failed":
        label = f"CI {event['event']}: {event.get('nodeid', '')} {event.get('phase', '')}"
        sys.__stdout__.write(redact(label) + "\n")
        if event.get("traceback"):
            sys.__stdout__.write(redact(str(event["traceback"])) + "\n")
        sys.__stdout__.flush()


def pytest_configure(config: pytest.Config) -> None:
    """Create only external diagnostic state, leaving pytest options unchanged."""
    global _output, _selected, _reports, _collection_errors, _phase_resources
    _output = Path(os.environ["ARIADNA_CI_REPORT_DIR"])
    _output.mkdir(parents=True, exist_ok=True)
    _selected, _reports, _collection_errors = [], {}, []
    _phase_resources = {}
    (_output / "events.jsonl").write_text("", encoding="utf-8")


def pytest_collection_finish(session: pytest.Session) -> None:
    """Observe the final selected order after all selection hooks."""
    global _selected
    _selected = [item.nodeid for item in session.items]
    assert _output is not None
    (_output / "nodeids.txt").write_text("".join(redact(node) + "\n" for node in _selected), encoding="utf-8")
    emit({"event": "collection", "nodeids": _selected})


def pytest_runtest_logstart(nodeid: str, location: tuple[str, int | None, str]) -> None:
    """Publish the actual nodeid before its setup can fail or hang."""
    emit({"event": "start", "nodeid": nodeid})


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> Iterator[None]:
    """Observe setup CPU including completed fixture children without tuning it."""
    before = capture_usage()
    try:
        yield
    finally:
        _phase_resources[item.nodeid, "setup"] = usage_interval(before, capture_usage())


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_call(item: pytest.Item) -> Iterator[None]:
    """Observe actual call CPU, including failures and handled interruptions."""
    before = capture_usage()
    try:
        yield
    finally:
        _phase_resources[item.nodeid, "call"] = usage_interval(before, capture_usage())


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_teardown(item: pytest.Item) -> Iterator[None]:
    """Keep teardown CPU separate from setup and call."""
    before = capture_usage()
    try:
        yield
    finally:
        _phase_resources[item.nodeid, "teardown"] = usage_interval(before, capture_usage())


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Retain setup, call and teardown independently as soon as reported."""
    _reports.setdefault(report.nodeid, {})[report.when] = report.outcome
    event: dict[str, Any] = {
        "event": "report", "nodeid": report.nodeid, "phase": report.when,
        "outcome": report.outcome, "duration_s": report.duration,
        "resources": _phase_resources.pop((report.nodeid, report.when), None),
    }
    if report.failed:
        event["traceback"] = str(report.longrepr)
    if report.skipped:
        event["skip_reason"] = str(report.longrepr)
    emit(event)


def pytest_collectreport(report: pytest.CollectReport) -> None:
    """Preserve collection failures even when no test item starts."""
    if report.failed:
        _collection_errors.append(report.nodeid)
        emit({"event": "collect", "nodeid": report.nodeid, "phase": "collection",
              "outcome": "failed", "traceback": str(report.longrepr)})


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Record completion without modifying pytest's exit status."""
    assert _output is not None
    incomplete = []
    for node in _selected:
        phases = _reports.get(node, {})
        if (not {"setup", "teardown"} <= phases.keys()
                or phases.get("setup") == "passed" and "call" not in phases):
            incomplete.append(node)
    summary = {
        "exitstatus": int(exitstatus), "selected": _selected, "reports": _reports,
        "collection_errors": _collection_errors, "incomplete": incomplete,
        "complete": bool(_selected) and not incomplete and not _collection_errors,
    }
    (_output / "summary.json").write_text(
        json.dumps(redact_value(summary), indent=2, sort_keys=True) + "\n", encoding="utf-8")
