"""Manufactured closed archives qualify derived E22 evidence, never real data."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import signal
from pathlib import Path
import sys
import time
from typing import Any
import zipfile

import pytest
from artificial_clock import bounded_deadline
from space_nav import research_sensitivity_archive as archive
from space_nav import research_sensitivity_cli as cli
from test_research_sensitivity_archive import EPISODE, _capsule, _json_member, _pin_request
from test_research_sensitivity_cli import FACTORY, invoke, manufactured, packet


def _second_capsule(path: Path, members: dict[str, bytes], first_pin: str) -> str:
    manifest = {"schema": "ariadna-e224-closed-audit-evidence-v1",
                "base_revision": "manufactured-only", "source_capsule_sha256": first_pin,
                "member_sha256": {name: sha256(value).hexdigest() for name, value in members.items()}}
    with zipfile.ZipFile(path, "w") as stream:
        for name, value in members.items():
            stream.writestr(name, value)
        stream.writestr("evidence-manifest.json", cli._bytes(manifest))
    return sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def manufactured_pair(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, bytes], dict[str, bytes], Path]:
    root = tmp_path_factory.mktemp("derived-manufactured-only")
    evaluator, trace = root / "evaluator.py", root / "native-trace.jsonl"
    evaluator.write_bytes(FACTORY.read_bytes())
    inputs, output = root / "input.json", root / "episode"
    inputs.write_bytes(cli._bytes(manufactured(variant="cancellation", trace_path=str(trace))))
    response = invoke("run", inputs, output, "--evaluator", evaluator)
    assert response.returncode == 0, response.stderr
    raw = packet(output / "raw.json")
    assert (raw["objective_calls"], raw["attempted_arcs"], raw["completed_arcs"]) == (52, 156, 156)
    assert len(raw["inputs"]["historical_nominal"]) == 3
    members = {EPISODE + path.name: path.read_bytes() for path in output.iterdir()}
    # Model retained premature rounding, not a new physical observation.
    raw["diagnostics"]["span_contrasts"][0]["delta_si"][0] += 1.0
    raw["diagnostics"]["columns"][0]["relative_to_B_velocity"]["value"] = 0.0
    raw["diagnostics"]["columns"][0]["relative_to_B_velocity"]["reason"] = None
    members[EPISODE + "raw.json"] = cli._bytes(raw)
    raw_pin = sha256(members[EPISODE + "raw.json"]).hexdigest()
    for name in ("worker-completion.json", "parent.json"):
        record = _json_member(members, name)
        record["raw_sha256"] = raw_pin
        members[EPISODE + name] = cli._bytes(record)
    request = _json_member(members, "request.json")
    for source in request["source_sha256"]:
        members["sources/space_nav/" + Path(source).name] = Path(source).read_bytes()
    members["sources/space_nav/" + evaluator.name] = evaluator.read_bytes()
    started = packet(output / "parent.json")["finished_s"]
    first_deadline = bounded_deadline(started, 60.)
    old_failure = {"schema": "ariadna-e22-audit-completion-v1", "exit_code": 2,
                   "start_s": started, "finished_s": started + 0.01, "deadline_s": first_deadline,
                   "first_error": "manufactured original metadata refusal", "passed": False,
                   "audit_sha256": None}
    members[EPISODE + "audit-completion.json"] = cli._bytes(old_failure)
    members[EPISODE + "audit-claim.json"] = cli._bytes(
        {"request_sha256": "", "start_s": started, "deadline_s": first_deadline})
    members[EPISODE + "audit.stderr.log"] = b"manufactured original metadata refusal\n"
    # Archived sources are authenticated bytes and must never be imported.
    old_auditor = next(p for p in request["source_sha256"]
                       if Path(p).name == "research_sensitivity_audit.py")
    source_name = "sources/space_nav/" + Path(old_auditor).name
    members[source_name] = b'raise AssertionError("archived arithmetic executed")\n' + members[source_name]
    request["source_sha256"][old_auditor] = sha256(members[source_name]).hexdigest()
    _pin_request(members, request)
    evaluator.write_text('raise AssertionError("evaluator executed again")\n')
    # The first hash is filled per test; all other historical fields are fixed.
    second_started = started + 1
    second_deadline = bounded_deadline(second_started, 60.)
    second_request = {"schema": "ariadna-e22-archive-audit-request-v1", "capsule": "/obsolete/first.zip",
                      "capsule_sha256": "FIRST_PIN", "start_s": second_started,
                      "deadline_s": second_deadline, "source_sha256": archive._sources()}
    second_failure = {**old_failure, "start_s": second_started, "finished_s": started + 1.01,
                      "deadline_s": second_deadline, "first_error": "manufactured contrast refusal"}
    second = {"episode/audit/archive-request.json": cli._bytes(second_request),
              "episode/audit/audit-claim.json": cli._bytes(
                  {"request_sha256": "REQUEST_PIN", "start_s": second_started, "deadline_s": second_deadline}),
              "episode/audit/audit-completion.json": cli._bytes(second_failure),
              "episode/audit/audit.stderr.log": b"manufactured contrast refusal\n",
              "episode/stdout.log": cli._bytes(second_failure), "episode/stderr.log": b"",
              "episode/return.json": cli._bytes(
                  {"exit_code": 2, "elapsed_s": 0.02, "limit_s": 60,
                   "first_error": None, "capsule_unchanged": True, "within_external_limit": True}),
              "episode/dispatch.json": cli._bytes(
                  {"base_revision": "manufactured-only", "capsule_sha256": "FIRST_PIN",
                   "dispatches": 1, "new_native_calls": 0, "new_spice_queries": 0,
                   "command": [sys.executable, "-I", "-B", "-m", cli.MODULE,
                               "audit-archive", "/obsolete/first.zip", "FIRST_PIN", "/obsolete/output"]})}
    for source in second_request["source_sha256"]:
        second["sources/space_nav/" + Path(source).name] = Path(source).read_bytes()
    return members, second, trace


@pytest.mark.parametrize("started", [8185.385673828, 8186.385673828])
def test_manufactured_failed_audit_clock_retains_strict_original_cap(
        tmp_path: Path, started: float) -> None:
    from space_nav.research_sensitivity_lineage import _failure

    overflowing = started + 60.
    assert overflowing - started == 60.00000000000091
    for label, deadline in (("overflowing", overflowing),
                            ("inward", bounded_deadline(started, 60.))):
        claim = {"start_s": started, "deadline_s": deadline}
        completion = {"schema": "ariadna-e22-audit-completion-v1", "exit_code": 2,
                      **claim, "finished_s": started + 0.01,
                      "first_error": "manufactured original metadata refusal",
                      "passed": False, "audit_sha256": None}
        with zipfile.ZipFile(tmp_path / (label + ".zip"), "w") as stream:
            stream.writestr("audit-claim.json", cli._bytes(claim))
            stream.writestr("audit-completion.json", cli._bytes(completion))
        with zipfile.ZipFile(tmp_path / (label + ".zip")) as stream:
            if label == "overflowing":
                with pytest.raises(ValueError, match="^original failed audit evidence required$"):
                    _failure(zipfile.Path(stream))
            else:
                assert 0 < deadline - started <= 60
                assert Fraction(deadline) - Fraction(started) <= 60
                assert _failure(zipfile.Path(stream)) == (claim, completion)


def _pair(tmp_path: Path, fixture: tuple[dict[str, bytes], dict[str, bytes], Path],
          *, damage: str | None = None) -> tuple[Path, str, Path, str, Path]:
    first_members, second_members, trace = fixture
    first_members, second_members = dict(first_members), dict(second_members)
    if damage == "row":
        raw = _json_member(first_members, "raw.json")
        raw["rows"][2]["final_mass_kg"] += 1
        first_members[EPISODE + "raw.json"] = cli._bytes(raw)
        raw_pin = sha256(first_members[EPISODE + "raw.json"]).hexdigest()
        for name in ("worker-completion.json", "parent.json"):
            record = _json_member(first_members, name)
            record["raw_sha256"] = raw_pin
            first_members[EPISODE + name] = cli._bytes(record)
    if damage == "first-source":
        first_members["sources/space_nav/research_sensitivity.py"] += b"\n# corruption\n"
    if damage == "first-failure":
        value = _json_member(first_members, "audit-completion.json")
        value["exit_code"] = 0
        first_members[EPISODE + "audit-completion.json"] = cli._bytes(value)
    first, second = tmp_path / "first.zip", tmp_path / "failed.zip"
    first_pin = _capsule(first, first_members)
    second_request = json.loads(second_members["episode/audit/archive-request.json"])
    second_request["capsule_sha256"] = "0" * 64 if damage == "join" else first_pin
    second_members["episode/audit/archive-request.json"] = cli._bytes(second_request)
    claim = json.loads(second_members["episode/audit/audit-claim.json"])
    claim["request_sha256"] = sha256(second_members["episode/audit/archive-request.json"]).hexdigest()
    second_members["episode/audit/audit-claim.json"] = cli._bytes(claim)
    dispatch = json.loads(second_members["episode/dispatch.json"])
    dispatch["capsule_sha256"] = dispatch["command"][-2] = first_pin
    second_members["episode/dispatch.json"] = cli._bytes(dispatch)
    if damage == "second-source":
        second_members["sources/space_nav/research_sensitivity_audit.py"] += b"\n# corruption\n"
    if damage == "second-stdout":
        value = json.loads(second_members["episode/stdout.log"])
        value["passed"] = True
        second_members["episode/stdout.log"] = cli._bytes(value)
    if damage == "second-report":
        second_members["episode/audit/audit.json"] = b"{}\n"
    second_pin = _second_capsule(second, second_members, first_pin)
    return first, first_pin, second, second_pin, trace


def _grant(tmp_path: Path, pair: tuple[Path, str, Path, str, Path], output: Path,
           *, source_damage: bool = False) -> tuple[Path, str]:
    first, first_pin, second, second_pin, _ = pair
    sources = archive._sources()
    if source_damage:
        sources[next(iter(sources))] = "0" * 64
    path = tmp_path / "grant.json"
    cli._write(path, {"schema": "ariadna-e22-derived-grant-v1", "output": str(output.resolve()),
                      "capsule": str(first.resolve()), "capsule_sha256": first_pin,
                      "failed_capsule": str(second.resolve()), "failed_capsule_sha256": second_pin,
                      "source_sha256": sources})
    return path, cli._digest(path)


def _exact_span_x(raw: dict[str, Any]) -> float:
    def central(index: int) -> Fraction:
        plus, minus = raw["rows"][index:index + 2]
        x_plus, x_minus = (float.fromhex(row["parameters_hex"][0]) for row in (plus, minus))
        q = x_plus - x_minus
        return (Fraction(plus["scaled_residual"][0]) - Fraction(minus["scaled_residual"][0])) / Fraction(q)
    return float((central(3) - central(1)) * 1000)


def test_actual_cold_derived_pair_is_distinct_and_independently_verified(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path]) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    first, first_pin, second, second_pin, trace = pair
    output = tmp_path / "derived"
    grant, grant_pin = _grant(tmp_path, pair, output)
    capsule_before, failed_before, trace_before = first.read_bytes(), second.read_bytes(), trace.read_bytes()
    old_raw = _json_member(manufactured_pair[0], "raw.json")
    result = derived.run_episode(grant, grant_pin, output)
    assert result["passed"] is True, result
    assert result["status"] == "passed-derived-comparison-only"
    report, audit = packet(output / "derived-report.json"), packet(output / "audit.json")
    assert report["schema"] == "ariadna-e22-derived-diagnostics-v1"
    assert report["status"] == "derived-comparison-only"
    assert report["scientific_acceptance"] is report["model_adopted"] is False
    assert report["old_diagnostics_sha256"] == sha256(cli._bytes(old_raw["diagnostics"])).hexdigest()
    assert report["diagnostics"]["span_contrasts"][0]["delta_si"][0] == _exact_span_x(old_raw)
    assert len(report["diagnostics"]["columns"]) == 24
    assert len(report["diagnostics"]["span_contrasts"]) == 12
    assert len(report["diagnostics"]["profile_contrasts"]) == 12
    assert set(report["diagnostics"]["replay"]) == {"nominal", "tighter"}
    assert report["diagnostics"]["columns"][0]["relative_to_B_velocity"] == {
        "value": None, "denominator": 0.0, "reason": "zero-reference-norm"}
    assert report["changed_leaves"]
    assert "rows" not in report and "inputs" not in report and not (output / "raw.json").exists()
    assert audit["evidence_kind"] == "derived-e22-comparison"
    assert audit["derived_diagnostics_verified"] is True
    assert audit["old_diagnostics_accepted"] is False
    assert (audit["rows_checked"], audit["columns_checked"], audit["attempted_arcs_checked"]) == (52, 24, 156)
    assert audit["scientific_acceptance"] is audit["model_adopted"] is False
    assert packet(output / "derive-completion.json")["passed"] is True
    assert packet(output / "audit-completion.json")["passed"] is True
    assert first.read_bytes() == capsule_before and second.read_bytes() == failed_before
    assert trace.read_bytes() == trace_before and len(trace_before.splitlines()) == 52
    assert cli._digest(first) == first_pin and cli._digest(second) == second_pin
    snapshot = {p.name: p.read_bytes() for p in output.iterdir()}
    with pytest.raises((ValueError, FileExistsError)):
        derived.run_episode(grant, grant_pin, output)
    assert invoke("audit-derived", output).returncode == 2
    assert invoke("derive-archive", first, first_pin, second, second_pin, output).returncode == 2
    assert {p.name: p.read_bytes() for p in output.iterdir()} == snapshot


@pytest.mark.parametrize("damage", ["first-source", "first-failure", "join", "second-source",
                                    "second-stdout", "second-report"])
def test_cold_pair_blocks_invalid_lineage_before_audit(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path], damage: str) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair, damage=damage)
    output = tmp_path / "rejected"
    grant, pin = _grant(tmp_path, pair, output)
    before = [pair[i].read_bytes() for i in (0, 2, 4)]
    result = derived.run_episode(grant, pin, output)
    assert result["passed"] is False and result["first_error"]
    assert not (output / "audit-claim.json").exists()
    assert not (output / "audit.json").exists()
    assert [pair[i].read_bytes() for i in (0, 2, 4)] == before


def test_original_row_corruption_fails_independent_math_without_repair(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path]) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair, damage="row")
    output = tmp_path / "rejected-row"
    grant, pin = _grant(tmp_path, pair, output)
    result = derived.run_episode(grant, pin, output)
    assert result["passed"] is False
    assert not (output / "audit.json").exists()
    assert (output / "audit.stderr.log").exists()
    assert "mass" in (output / "audit.stderr.log").read_text()


@pytest.mark.parametrize("damage", ["grant-hash", "canonical", "source"])
def test_pinned_grant_cannot_be_relocated_or_reidentified(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path], damage: str) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "canonical"
    grant, pin = _grant(tmp_path, pair, output, source_damage=damage == "source")
    if damage == "canonical":
        output = tmp_path / "another-name"
    if damage == "grant-hash":
        pin = "0" * 64
    if damage in {"grant-hash", "canonical"}:
        with pytest.raises((ValueError, OSError)):
            derived.run_episode(grant, pin, output)
        assert not output.exists()
    else:
        result = derived.run_episode(grant, pin, output)
        assert result["passed"] is False
        assert not (output / "audit-claim.json").exists()


def test_limits_only_shorten_and_actual_outer_watchdog_prevents_audit(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path]) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "expired"
    grant, pin = _grant(tmp_path, pair, output)
    with pytest.raises(ValueError):
        derived.run_episode(grant, pin, output, limits={"derive": 61})
    assert not output.exists()
    result = derived.run_episode(grant, pin, output, limits={"derive": 0.000001})
    assert result["passed"] is False and result["first_error"]
    assert not (output / "audit-claim.json").exists()


@pytest.mark.parametrize("damage", ["numeric", "classification", "inventory", "lineage",
                                    "descriptor", "old-hash", "context", "row-identities"])
def test_independent_cold_audit_rejects_reidentified_report_corruption(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch, damage: str) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "corrupt-report"
    grant, pin = _grant(tmp_path, pair, output)
    watch = cli._watch_worker

    def corrupt_after_child(command: list[str], stdout: Path, stderr: Path,
                            deadline: float, logs: Any) -> dict[str, Any]:
        observation = watch(command, stdout, stderr, deadline, logs)
        if command[5] == "derive-archive" and observation["exit_code"] == 0:
            report = packet(output / "derived-report.json")
            if damage == "numeric":
                report["diagnostics"]["span_contrasts"][0]["delta_si"][0] += 2
            elif damage == "classification":
                value = report["diagnostics"]["columns"][0]["relative_to_B_velocity"]
                value.update(value=0.0, reason=None)
            elif damage == "inventory":
                report["changed_leaves"].pop()
            elif damage == "lineage":
                report["lineage"]["raw_sha256"] = "0" * 64
            elif damage == "descriptor":
                report["diagnostics"]["columns"][0]["profile"] = "tighter"
            elif damage == "old-hash":
                report["old_diagnostics_sha256"] = "0" * 64
            elif damage == "context":
                report["context"]["origin"] = "EARTH"
            else:
                report["row_ids"].pop()
            if damage in {"numeric", "classification"}:
                original = _json_member(manufactured_pair[0], "raw.json")["diagnostics"]
                report["changed_leaves"] = derived.changed_leaves(original, report["diagnostics"])
            (output / "derived-report.json").write_bytes(cli._bytes(report))
        return observation

    monkeypatch.setattr(cli, "_watch_worker", corrupt_after_child)
    result = derived.run_episode(grant, pin, output)
    assert result["passed"] is False
    assert packet(output / "derive-completion.json")["passed"] is True
    assert packet(output / "audit-completion.json")["passed"] is False
    assert not (output / "audit.json").exists()
    assert (output / "audit.stderr.log").read_bytes()


def test_saved_report_cannot_promote_failed_derivation_child(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "failed-child"
    grant, pin = _grant(tmp_path, pair, output)
    watch = cli._watch_worker

    def fail_after_saved_report(command: list[str], stdout: Path, stderr: Path,
                                deadline: float, logs: Any) -> dict[str, Any]:
        observation = watch(command, stdout, stderr, deadline, logs)
        assert command[5] == "derive-archive"
        assert (output / "derived-report.json").exists()
        return {**observation, "exit_code": 2}

    monkeypatch.setattr(cli, "_watch_worker", fail_after_saved_report)
    result = derived.run_episode(grant, pin, output)
    assert result["passed"] is False
    completion = packet(output / "derive-completion.json")
    assert completion["exit_code"] == 2 and completion["passed"] is False
    assert not (output / "audit-claim.json").exists()
    assert not (output / "audit.json").exists()


def test_changed_leaf_inventory_has_exact_numeric_and_null_semantics() -> None:
    from space_nav import research_sensitivity_derived as derived

    old = {"columns": [{"axis": 0, "profile": "nominal", "parameter_unit": "rad",
                        "central_si": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                        "relative_to_B_velocity": {"value": 0.0, "denominator": 0.0, "reason": None}}]}
    new = deepcopy(old)
    new["columns"][0]["central_si"][0] = 2.0
    new["columns"][0]["relative_to_B_velocity"].update(value=None, reason="zero-reference-norm")
    changes = derived.changed_leaves(old, new)
    numeric = next(row for row in changes if row["classification"] == "numeric-change")
    assert numeric == {"path": ["columns", 0, "central_si", 0], "unit": "m/rad",
                       "original": 1.0, "derived": 2.0, "classification": "numeric-change",
                       "absolute_difference": 1.0, "within_display_tolerance": False}
    nulls = [row for row in changes if row["classification"] == "classification-change"]
    assert len(nulls) == 2 and all("absolute_difference" not in row for row in nulls)
    assert all(row["unit"] == "1" for row in nulls)
    derived._verify_changes(old, new, changes)
    with pytest.raises(ValueError, match="inventory"):
        derived._verify_changes(old, new, changes[:-1])
    with pytest.raises(ValueError, match="shape"):
        derived.changed_leaves(old, {"columns": []})


def test_outer_watchdog_covers_blocking_grant_read_and_restores_timer(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "not-created"
    grant, pin = _grant(tmp_path, pair, output)
    read = cli._read
    handler, timer = signal.getsignal(signal.SIGALRM), signal.getitimer(signal.ITIMER_REAL)

    def block_grant_read(path: Path) -> dict[str, Any]:
        if path == grant:
            time.sleep(1)
        return read(path)

    monkeypatch.setattr(cli, "_read", block_grant_read)
    began = time.monotonic()
    with pytest.raises(TimeoutError, match="outer"):
        derived.run_episode(grant, pin, output, limits={"total": 0.02})
    assert time.monotonic() - began < 0.5
    assert not output.exists()
    assert signal.getsignal(signal.SIGALRM) == handler
    assert signal.getitimer(signal.ITIMER_REAL) == timer


def test_outer_watchdog_retains_claimed_source_read_timeout(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "source-timeout"
    grant, pin = _grant(tmp_path, pair, output)
    sources = archive._sources
    handler = signal.getsignal(signal.SIGALRM)

    def block_source_read() -> dict[str, str]:
        time.sleep(1)
        return sources()

    monkeypatch.setattr(archive, "_sources", block_source_read)
    with pytest.raises(TimeoutError):
        derived.run_episode(grant, pin, output, limits={"total": 0.02})
    assert (output / "episode-claim.json").exists()
    completion = packet(output / "episode-completion.json")
    assert completion["passed"] is False and "outer" in completion["first_error"]
    assert (output / "episode-late.json").exists()
    assert not (output / "audit-claim.json").exists()
    assert signal.getsignal(signal.SIGALRM) == handler
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)


def test_expired_phase_cannot_start_again_even_without_started_marker(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path]) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "prestart-failed"
    grant, pin = _grant(tmp_path, pair, output)
    result = derived.run_episode(grant, pin, output, limits={"derive": 0.000001})
    assert result["passed"] is False and not (output / "derive-started.json").exists()
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    first, first_pin, second, second_pin, _ = pair
    response = invoke("derive-archive", first, first_pin, second, second_pin, output)
    assert response.returncode == 2
    assert {p.name: p.read_bytes() for p in output.iterdir()} == before


def test_actual_cold_import_trace_keeps_auditor_independent_of_producer_and_native(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "import-trace"
    grant, pin = _grant(tmp_path, pair, output)
    watch = cli._watch_worker

    def trace_cold_imports(command: list[str], stdout: Path, stderr: Path,
                           deadline: float, logs: Any) -> dict[str, Any]:
        return watch([command[0], "-X", "importtime", *command[1:]], stdout, stderr, deadline, logs)

    monkeypatch.setattr(cli, "_watch_worker", trace_cold_imports)
    result = derived.run_episode(grant, pin, output)
    assert result["passed"] is True, result
    imports = {}
    for phase in ("derive", "audit"):
        imports[phase] = {line.rsplit("|", 1)[-1].strip() for line in
                          (output / (phase + ".stderr.log")).read_text().splitlines()
                          if line.startswith("import time:")}
        assert not any(name.split(".")[0] in {"tudatpy", "spiceypy"} for name in imports[phase])
        assert "space_nav.research_sensitivity_native" not in imports[phase]
    assert "space_nav.research_sensitivity" in imports["derive"]
    assert "space_nav.research_sensitivity" not in imports["audit"]
    assert "space_nav.research_sensitivity_audit" in imports["audit"]


def test_actual_late_child_readback_prevents_audit(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / "late-readback"
    grant, pin = _grant(tmp_path, pair, output)
    watch = cli._watch_worker

    def delay_readback(command: list[str], stdout: Path, stderr: Path,
                       deadline: float, logs: Any) -> dict[str, Any]:
        observation = watch(command, stdout, stderr, deadline, logs)
        time.sleep(max(0.0, deadline - time.monotonic()) + 0.01)
        return observation

    monkeypatch.setattr(cli, "_watch_worker", delay_readback)
    result = derived.run_episode(grant, pin, output, limits={"derive": 0.2})
    assert result["passed"] is False
    assert (output / "derive-late.json").exists()
    assert not (output / "audit-claim.json").exists()


def test_phase_watchdog_interrupts_blocking_report_readback(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / 'blocked-report-readback'
    grant, pin = _grant(tmp_path, pair, output)
    read = cli._read

    def block_report(path: Path) -> dict[str, Any]:
        if path.name == 'derived-report.json':
            time.sleep(2)
        return read(path)

    monkeypatch.setattr(cli, '_read', block_report)
    began = time.monotonic()
    result = derived.run_episode(grant, pin, output, limits={'derive': 0.3, 'total': 3})
    assert time.monotonic() - began < 1
    assert result['passed'] is False
    assert (output / 'derived-report.json').exists()
    assert (output / 'derive-late.json').exists()
    assert not (output / 'audit-claim.json').exists()
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)


@pytest.mark.parametrize('damage', ['bool-exit', 'extended-clock', 'before-episode',
                                    'after-audit-start', 'bool-clock', 'claim-pin'])
def test_independent_audit_rejects_reidentified_derivation_receipts(
        tmp_path: Path, manufactured_pair: tuple[dict[str, bytes], dict[str, bytes], Path],
        monkeypatch: pytest.MonkeyPatch, damage: str) -> None:
    from space_nav import research_sensitivity_derived as derived

    pair = _pair(tmp_path, manufactured_pair)
    output = tmp_path / 'receipt-tamper'
    grant, pin = _grant(tmp_path, pair, output)
    watch = cli._watch_worker

    def corrupt_before_independent_read(command: list[str], stdout: Path, stderr: Path,
                                        deadline: float, logs: Any) -> dict[str, Any]:
        if command[5] == 'audit-derived':
            completion = packet(output / 'derive-completion.json')
            claim = packet(output / 'derive-claim.json')
            request = packet(output / 'episode-request.json')
            if damage == 'bool-exit':
                completion['exit_code'] = False
            elif damage == 'extended-clock':
                claim['deadline_s'] = completion['deadline_s'] = request['deadline_s']
            elif damage == 'before-episode':
                claim['start_s'] = completion['start_s'] = request['start_s'] - 0.01
                claim['deadline_s'] = completion['deadline_s'] = claim['start_s'] + 60
            elif damage == 'after-audit-start':
                completion['finished_s'] = packet(output / 'audit-claim.json')['start_s'] + 1
            elif damage == 'bool-clock':
                claim['start_s'] = completion['start_s'] = False
            else:
                claim['request_sha256'] = '0' * 64
            (output / 'derive-completion.json').write_bytes(cli._bytes(completion))
            (output / 'derive-claim.json').write_bytes(cli._bytes(claim))
        return watch(command, stdout, stderr, deadline, logs)

    monkeypatch.setattr(cli, '_watch_worker', corrupt_before_independent_read)
    result = derived.run_episode(grant, pin, output)
    assert result['passed'] is False
    assert packet(output / 'audit-completion.json')['passed'] is False
    assert 'derivation receipt' in (output / 'audit.stderr.log').read_text()
    assert not (output / 'audit.json').exists()
