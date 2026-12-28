"""Saved-only E46 prefix replay after abrupt process termination."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e37.inputs import read
from space_nav.research_e41 import continuation as c, continuation_store as storage
from test_e46_continuation_controller import analytic_solver, setup
from test_e46_store import StoreBoundary


@pytest.mark.parametrize("phase", ["t2", "refresh", "accepted-event"])
def test_hard_exit_retains_only_independently_replayed_committed_state(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, phase: str) -> None:
    """Exit bypasses every finally block, as a killed worker would."""
    root = tmp_path/"run"
    tests = Path(__file__).resolve().parent
    child = tmp_path/"killed.py"
    child.write_text(
        "import os,sys\nfrom pathlib import Path\n"
        f"sys.path.insert(0,{str(tests)!r})\n"
        "from test_e46_continuation_controller import setup,analytic_solver\n"
        "from space_nav.research_e41 import continuation as c\n"
        f"root=Path({str(root)!r})\nphase={phase!r}\n"
        "bundle,base,initial,store=setup()\n"
        "publish=c.write\n"
        "def saved_store():\n publish(root/'artificial-store.json',store.records)\n"
        "def committed(path,value):\n"
        " publish(path,value)\n"
        " if phase=='accepted-event' and path.name=='event-00000000.json':\n"
        "  saved_store()\n  os._exit(91)\n"
        "c.write=committed\n"
        "observe=store.observe\n"
        "def observed(*args,**kwargs):\n"
        " ref=observe(*args,**kwargs)\n"
        " if phase!='accepted-event':\n  saved_store()\n  os._exit(91)\n"
        " return ref\n"
        "store.observe=observed\n"
        "def solve(model,baseline,domain,radius):\n"
        " return analytic_solver(model,baseline,domain,radius,zero=phase=='refresh')\n"
        "c.drive(root,bundle,base,store,initial,solver=solve)\n")
    process = subprocess.run([sys.executable, "-IB", str(child)], capture_output=True, check=False)
    assert process.returncode == 91, process.stderr.decode()
    assert not (root/"result.json").exists()
    bundle, base, initial, store = setup()
    store.records = read(root/"artificial-store.json")
    monkeypatch.setattr(store, "observe", lambda *a, **k: pytest.fail("prefix dispatched physics"))
    monkeypatch.setattr(store, "confirm", lambda *a, **k: pytest.fail("prefix dispatched confirmation"))
    monkeypatch.setattr(c, "_solve", lambda *a, **k: pytest.fail("prefix dispatched solver"))
    progress = c.audit(root, bundle, base, store, expected_initial=initial, prefix=True)
    assert progress["prefix_valid"] is True
    assert progress["complete"] is progress["resume_authorized"] is False
    assert progress["physical_validation"] is False
    if phase == "accepted-event":
        assert progress["committed_events"] == progress["summary"]["accepted_steps"] == 1
        assert progress["last_state"]["t2"] == "case-00000000"
        assert progress["last_state"]["t3"] == "case-00000001"
        assert progress["last_state"]["center_hex"] != initial["center_hex"]
        assert progress["unconsumed_observations"] == []
    else:
        assert progress["summary"]["accepted_steps"] == 0
        expected = dict(initial)
        if phase == "refresh":
            expected["radius_hex"] = read(root/"events/event-00000000.json")["transition"]["radius_hex"]
        assert progress["last_state"] == expected
        assert progress["unconsumed_observations"] == ["case-00000000"]
        assert progress["committed_events"] == int(phase == "refresh")
        assert progress["unconsumed_solver_directories"] == (
            ["attempt-00000000"] if phase == "t2" else [])
    with pytest.raises(ValueError, match="(incomplete event ledger|unconsumed or missing)"):
        c.audit(root, bundle, base, store, expected_initial=initial)
    with pytest.raises(ValueError, match="cannot be resumed"):
        c.drive(root, bundle, base, store, initial, solver=analytic_solver)


def test_prefix_rejects_tampered_committed_event_without_adopting_orphans(tmp_path: Path) -> None:
    bundle, base, initial, store = setup()
    c.drive(tmp_path, bundle, base, store, initial, solver=analytic_solver)
    event_path = tmp_path/"events/event-00000000.json"
    event = read(event_path)
    event["result"]["confirmed"] = False
    event_path.write_bytes(c.encode(event))
    store.records["case-00000002"] = {"unverified_orphan": True}
    with pytest.raises(ValueError, match="actual decision/model differs"):
        c.audit(tmp_path, bundle, base, store, prefix=True)


@pytest.mark.parametrize("namespace", ["events", "observations", "confirmation",
                                      "initial.json", "cancel.request", "result.json"])
def test_prefix_rejects_linked_campaign_namespace(tmp_path: Path, namespace: str) -> None:
    bundle, base, initial, store = setup()
    c.drive(tmp_path, bundle, base, store, initial, solver=analytic_solver)
    folder = tmp_path/namespace
    if not folder.exists():
        if folder.suffix:
            folder.write_text("manufactured cancellation")
        else:
            folder.mkdir()
    external = tmp_path.parent/(tmp_path.name+"-"+namespace)
    folder.rename(external)
    folder.symlink_to(external, target_is_directory=external.is_dir())
    with pytest.raises(ValueError, match="symbolic campaign evidence namespace"):
        c.audit(tmp_path, bundle, base, store, prefix=True)


def test_read_only_store_rejects_linked_observation_namespace(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fixture = StoreBoundary(monkeypatch, tmp_path)
    folder = tmp_path/"observations"
    external = tmp_path.parent/(tmp_path.name+"-observations")
    folder.rename(external)
    folder.symlink_to(external, target_is_directory=True)
    with pytest.raises(ValueError, match="symbolic observation namespace"):
        _cold_store(fixture, partial=True)


def test_prefix_reports_uncommitted_publication_without_reading_it(tmp_path: Path) -> None:
    bundle, base, initial, store = setup()

    def failed(model: dict[str, Any], baseline: dict[str, Any], domain: Any,
               radius: float, *, record_return: Any) -> dict[str, Any]:
        record_return({"partial_solver_return": True})
        raise ValueError("manufactured solver crash")

    with pytest.raises(ValueError, match="manufactured solver crash"):
        c.drive(tmp_path, bundle, base, store, initial, solver=failed)
    temporary = tmp_path/"events/.tnw-refusal-incomplete.tmp"
    temporary.write_bytes(b'{"incomplete":')
    progress = c.audit(tmp_path, bundle, base, store, prefix=True)
    assert progress["last_state"] == initial
    assert progress["uncommitted_event_files"] == [temporary.name]
    assert progress["unconsumed_solver_directories"] == ["attempt-00000000"]
    assert progress["committed_events"] == 0
    with pytest.raises(ValueError, match="unexpected event"):
        c.audit(tmp_path, bundle, base, store)


def _cold_store(fixture: StoreBoundary, *, partial: bool) -> storage.FullObservations:
    return storage.FullObservations(fixture.store.root, fixture.bundle, fixture.base,
        fixture.store.archive, None, repo=fixture.store.repo, invocation=fixture.store.invocation,
        bridge=fixture.store.bridge, baseline_rows={}, baseline_report={}, allow_incomplete_tail=partial)


def test_only_read_only_prefix_inventory_accepts_unpublished_final_case(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fixture = StoreBoundary(monkeypatch, tmp_path)
    (tmp_path/"observations/case-00000000").mkdir()
    (tmp_path/"observations/case-00000000/.tnw-refusal-incomplete.tmp").write_bytes(b'{')
    with pytest.raises(FileNotFoundError):
        _cold_store(fixture, partial=False)
    cold = _cold_store(fixture, partial=True)
    assert cold.references() == {"case-00000000"}
    assert cold.cache == {}
    with pytest.raises(FileNotFoundError):
        cold.row("case-00000000")
    with pytest.raises(ValueError, match="read-only"):
        storage.FullObservations(tmp_path, fixture.bundle, fixture.base, fixture.store.archive, {},
            repo=tmp_path, invocation=fixture.store.invocation, bridge=fixture.store.bridge,
            baseline_rows={}, baseline_report={}, allow_incomplete_tail=True)
    (tmp_path/"observations/case-00000001").mkdir()
    with pytest.raises(FileNotFoundError):
        _cold_store(fixture, partial=True)


@pytest.mark.parametrize("endpoint_failure", [False, True])
def test_endpoint_directory_sync_precedes_next_dispatch_and_preserves_first_error(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, endpoint_failure: bool) -> None:
    from space_nav.research_native_epoch import ignition_flight

    flight = tmp_path/"flight"
    paths = (flight, tmp_path/"epoch-capture", tmp_path/"indices", tmp_path)
    calls: list[object] = []
    original = ValueError("original endpoint refusal")

    def endpoint(index: int, arc: dict[str, Any]) -> None:
        calls.append("sealed")
        if endpoint_failure:
            raise original

    def sync(path: Path) -> None:
        calls.append(path)
        if endpoint_failure:
            raise OSError("secondary sync failure")

    def evaluated(*args: Any, endpoint_check: Any, **kwargs: Any) -> dict[str, Any]:
        endpoint_check(0, {})
        calls.append("next-native-dispatch")
        return {"manufactured": True}

    monkeypatch.setattr(storage, "sync_directory", sync)
    monkeypatch.setattr(ignition_flight, "evaluate_trial", evaluated)
    if endpoint_failure:
        with pytest.raises(ValueError, match="original endpoint refusal") as captured:
            storage.FlightBoundary.evaluate(None, {}, "T2", flight, lambda *a: None,
                prefix_check=None, endpoint_check=endpoint, cancelled=lambda: None)
        assert captured.value is original
        assert any("secondary sync failure" in note for note in original.__notes__)
        assert calls == ["sealed", flight]
    else:
        assert storage.FlightBoundary.evaluate(None, {}, "T2", flight, lambda *a: None,
            prefix_check=None, endpoint_check=endpoint, cancelled=lambda: None) == {"manufactured": True}
        assert calls == ["sealed", *paths, "next-native-dispatch"]


def test_observation_raw_tree_is_synced_before_complete_marker(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fixture = StoreBoundary(monkeypatch, tmp_path)
    synced: list[Path] = []
    publish = storage.write

    def sync(path: Path) -> None:
        assert (path/"right/arc.json.gz").is_file()
        assert not (path/"observation.json").exists()
        synced.append(path)

    def written(path: Path, value: dict[str, Any]) -> None:
        if path.name == "observation.json":
            assert synced == [path.parent]
        publish(path, value)

    monkeypatch.setattr(storage, "sync_tree", sync)
    monkeypatch.setattr(storage, "write", written)
    ref = fixture.store.observe(fixture.raw, "T2")
    assert synced == [fixture.store.path(ref)]
    assert (fixture.store.path(ref)/"observation.json").is_file()


def test_observation_directory_ancestry_is_committed_before_native_work(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    synced: list[Path] = []
    monkeypatch.setattr(storage, "sync_directory", synced.append)
    fixture = StoreBoundary(monkeypatch, tmp_path)
    assert synced == [tmp_path]
    collect = storage.ignition_workflow.collect_trial_profile
    evaluate = storage.arrival.evaluate
    case = tmp_path/"observations/case-00000000"

    def collected(*args: Any, **kwargs: Any) -> dict[str, Any]:
        assert synced == [tmp_path, case.parent, case]
        assert (case/"left/base.json").is_file()
        return collect(*args, **kwargs)

    def evaluated(*args: Any, **kwargs: Any) -> dict[str, Any]:
        assert synced == [tmp_path, case.parent, case, case]
        assert (case/"right").is_dir()
        return evaluate(*args, **kwargs)

    monkeypatch.setattr(storage.ignition_workflow, "collect_trial_profile", collected)
    monkeypatch.setattr(storage.arrival, "evaluate", evaluated)
    assert fixture.store.observe(fixture.raw, "T2") == case.name


def test_solver_directory_ancestry_is_committed_before_solver_call(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    synced: list[Path] = []
    monkeypatch.setattr(c, "sync_directory", synced.append)
    bundle, base, initial, store = setup()

    def stopped(*args: Any, **kwargs: Any) -> dict[str, Any]:
        assert synced == [tmp_path.parent, tmp_path/"solver", tmp_path]
        raise ValueError("manufactured pre-physics stop")

    with pytest.raises(ValueError, match="pre-physics stop"):
        c.drive(tmp_path, bundle, base, store, initial, solver=stopped)
    assert store.calls == []


def test_confirmation_directory_ancestry_is_committed_before_native_work(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fixture = StoreBoundary(monkeypatch, tmp_path)
    t2, t3 = fixture.pair()
    synced: list[Path] = []
    monkeypatch.setattr(storage, "sync_directory", synced.append)
    evaluate = storage.arrival.evaluate
    destination = tmp_path/"confirmation"

    def evaluated(*args: Any, **kwargs: Any) -> dict[str, Any]:
        assert synced[0] == tmp_path
        assert synced[1:] == [destination]*(len(synced)-1)
        assert args[3] == "forward"
        assert (destination/args[2]/"reuse.json").is_file()
        return evaluate(*args, **kwargs)

    monkeypatch.setattr(storage.arrival, "evaluate", evaluated)
    fixture.store.confirm(t2, t3)
    assert synced == [tmp_path, destination, destination]
