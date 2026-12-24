"""Bounded receipt lookup over actually published artificial epoch sidecars."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from test_native_terminal_capture import Time, clock, stage
from space_nav import research_propagation as propagation
from space_nav.research_native_epoch.capture import CaptureSession, EpochCaptureError


class NoScan(list[Any]):
    def __iter__(self) -> Any:
        raise AssertionError("bounded lookup scanned a cumulative ledger")


def _checks(session: CaptureSession, ordinal: int) -> None:
    start, end = 100.0 + ordinal, 101.0 + ordinal
    with session.bind_arc(f"arc-{ordinal}", incoming=[0.0.hex()] * 6 + [2000.0.hex()],
                          origin=[0.0.hex()] * 3, metadata={
                              "start_epoch_tdb_s_hex": start.hex(), "end_epoch_tdb_s_hex": end.hex(),
                          }):
        keys = [Time(start), Time(end)]
        stage(keys)
        propagation._exact_native_start_receipt(keys, start, Time, "coast")
        propagation._exact_native_epoch_receipt(keys[0], start)
        propagation._exact_native_epoch_receipt(keys[-1], end)


def test_indexed_lookup_copies_only_current_published_receipts_and_is_detached(tmp_path: Path) -> None:
    with CaptureSession(tmp_path, {"fixture": "bounded artificial receipts"}, qualifier=clock,
                        terminal=True) as session:
        for ordinal in range(3):
            _checks(session, ordinal)
        assert session._terminal is not None
        original = session.evidence()
        session._checks = NoScan(session._checks)
        session._terminal.capsules = NoScan(session._terminal.capsules)
        for ordinal in range(3):
            view = session.sealed_arc(ordinal)
            assert view == {"arc_ordinal": ordinal, "checks": original["checks"][3 * ordinal:3 * ordinal + 3],
                            "terminal": {"capsules": [original["terminal"]["capsules"][ordinal]]}}
            assert len(view["checks"]) == 3 and len(view["terminal"]["capsules"]) == 1
            view["checks"][0]["sha256"] = "tampered"
            view["terminal"]["capsules"][0]["sha256"] = "tampered"
            assert session.sealed_arc(ordinal)["checks"][0]["sha256"] != "tampered"
            assert session.sealed_arc(ordinal)["terminal"]["capsules"][0]["sha256"] != "tampered"


@pytest.mark.parametrize("ordinal", [True, -1, 0, "0", 1.0])
def test_lookup_rejects_unreached_or_untyped_ordinal(tmp_path: Path, ordinal: Any) -> None:
    with CaptureSession(tmp_path, {"fixture": "bounded ordinal"}, qualifier=clock) as session:
        with pytest.raises(EpochCaptureError, match="not a reached capture scope"):
            session.sealed_arc(ordinal)


def test_empty_reached_scope_and_default_evidence_schema_are_honest(tmp_path: Path) -> None:
    with CaptureSession(tmp_path, {"fixture": "default remains unchanged"}, qualifier=clock) as session:
        with session.bind_arc("not-dispatched", incoming=[0.0.hex()] * 6 + [2000.0.hex()],
                              origin=[0.0.hex()] * 3, metadata={
                                  "start_epoch_tdb_s_hex": 100.0.hex(), "end_epoch_tdb_s_hex": 101.0.hex(),
                              }):
            assert session.sealed_arc(0) == {"arc_ordinal": 0, "checks": [], "terminal": {"capsules": []}}
        evidence = session.evidence()
    assert set(evidence) == {"status", "identity", "clock", "checks", "first_failure", "capture_errors"}
    assert list(tmp_path.iterdir()) == []


def test_publication_failure_keeps_null_receipt_in_bounded_view_and_stops(tmp_path: Path) -> None:
    def writer(path: Path, data: bytes) -> None:
        if path.name == "epoch-check-00000002.json":
            raise OSError("original end witness publication failed")
        path.write_bytes(data)

    with CaptureSession(tmp_path, {"fixture": "bounded failed publication"}, qualifier=clock,
                        writer=writer, terminal=True) as session:
        with pytest.raises(EpochCaptureError):
            _checks(session, 0)
        view = session.sealed_arc(0)
        assert len(view["checks"]) == 3
        assert view["checks"][-1]["sha256"] is None
        assert view["checks"][-1]["capture_status"] == "incomplete"
        with pytest.raises(EpochCaptureError, match="already stopped"):
            _checks(session, 1)
    assert session.sealed_arc(0) == view
