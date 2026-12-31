"""Full-volume artificial E45 entry, fresh authority and independent cold audit."""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from hashlib import sha256
import io
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
from types import SimpleNamespace
from typing import Any, cast

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import CaseData, digest
from space_nav.research_e37.inputs import read
from space_nav.research_native_epoch import ignition_entry
from space_nav.research_native_epoch.capture import EpochCaptureError
from space_nav.research_native_epoch.ignition_audit import compact
from space_nav.research_native_epoch.ignition_budget import IgnitionBudget
from space_nav.research_native_epoch.ignition_contract import PROFILE_IDS
from space_nav.research_native_epoch.ignition_qualification import audit_qualification
from space_nav.research_native_epoch.ladder_entry import bridge
from ignition_entry_data import COLLECTORS, build_pack, put, synthetic_bundle
from immutable_test_template import copy_template
from test_native_checkpoint_entry import emit
from test_native_epoch_entry import Entry, EntryBoundary, qualified, replace, tnw_admission
from test_research_ignition_workflow import artificial_arc

REPO = Path(__file__).resolve().parents[1]


class IgnitionBoundary(EntryBoundary):
    """Inject saved operands, Git data and evaluator; never admission or audit."""

    @staticmethod
    def inputs(repo: Path) -> CaseData:
        data = read(repo/"fixture.json")
        return {"runtime": data["runtime"], "sources": {name: file_sha256(repo/name) for name in data["source_paths"]}}

    def prepare(self, manifest: CaseData, archive: Any, bundle: CaseData) -> tuple[Any, CaseData]:
        print(f"ignition-prepare-pid:{os.getpid()}", flush=True)
        setup, base = super().prepare(manifest, archive, bundle)
        # Real dataclass.asdict retains tuples until JSON publication. Exercise
        # that boundary in every cold entry, including both complete profiles.
        collision = base["manifest"]["forces"]["collision"]
        collision["surfaces"] = tuple(collision["surfaces"])
        if bundle["fixture"] == "physical-resource-mismatch":
            collision["surfaces"][0]["guard_radius_m"] += 1.0
        return setup, base

    def evaluate(self, setup: Any, saved: CaseData, profile: str, directory: Path,
                 retain: Callable[[int, CaseData], None], *, prefix_check: Any,
                 endpoint_check: Callable[[int, CaseData], None], cancelled: Callable[[], None]) -> CaseData:
        assert self.mode == "run", "cold audit invoked evaluator"
        assert prefix_check is None
        data = cast(SimpleNamespace, setup)
        base, bundle = data.base, data.bundle
        assert saved == bundle["trial"]
        print(f"ignition-evaluator-pid:{os.getpid()}:{profile}", flush=True)
        budget = IgnitionBudget(base["seed"]["candidate_id"], plan=bundle["plan"], profile=profile, cancelled=cancelled)
        budget.begin_control()
        mode = bundle["fixture"]
        previous, error, count = None, None, 0
        for segment in bundle["plan"]["segments"]:
            index = segment["index"]
            record = artificial_arc(base, bundle, profile, segment, previous)
            try:
                cancelled()
                budget.prepare_segment(segment)
                budget.begin_arc(first_in_evaluation=index == 0)
                count += 1
                try:
                    emit(record, refusal=mode == "epoch-refusal" and index == 3,
                         incomplete=mode == "missing-proof" and index == 3)
                except (ValueError, EpochCaptureError):
                    record.update(complete=False, native_epochs=None, end=None, local_end_si_hex=None)
                    retain(index, record)
                    raise
                if mode == "prefix-mismatch" and index == 0:
                    record["checks"] += 1
                retain(index, record)
                if mode == "cancel-after-four" and index == 3:
                    (directory.parent.parent/"cancel.request").write_bytes(b"")
                endpoint_check(index, record)
                budget.accept_segment(segment)
                previous = compact(record)
                if mode == "stop-after-100" and index == 99:
                    raise ValueError("manufactured evaluator refusal after 100 accepted endpoints")
            except BaseException as fault:
                budget.stop()
                if not isinstance(fault, Exception):
                    raise
                error = {"type": type(fault).__name__, "message": str(fault), "stage": segment["name"]}
                break
        admission = tnw_admission(base, saved)
        admission.update(profile=profile, evaluation_ordinal=PROFILE_IDS.index(profile))
        first = None if error is None else {"causes": [{k: error[k] for k in ("type", "message")}],
            "arc": error["stage"], "profile": profile, "native_arc_started": True}
        return {"profile": profile, "status": "complete" if error is None else "blocked",
            "attempted_arcs": budget.native_arc_propagations, "arc_records": count, "error": error,
            "publication_errors": [], "capture": {"admissions": [admission], "first_error": first,
                "status": "armed", "sidecar_sha256": None}, "budget": budget.as_record()}


def cold_wrapper(path: Path, *, fake: bool = True) -> None:
    body = (f"sys.path.insert(0,{str(REPO/'tests')!r})\n"
            "from test_native_ignition_entry import IgnitionBoundary\n"
            "boundary=IgnitionBoundary(Path(sys.argv[3]),Path(sys.argv[2]),sys.argv[1])\n") if fake else "boundary=None\n"
    path.write_text("import sys\nfrom pathlib import Path\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self,fullname,path=None,target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy'):\n"
        "   raise AssertionError('cold ignition imported scientific runtime: '+fullname)\n"
        "sys.meta_path.insert(0,ForbidScience())\n"+body+
        "from space_nav.research_native_epoch.__main__ import main\ntry:\n main(boundary=boundary)\nfinally:\n"
        " assert not any(k.split('.')[0] in ('tudatpy','spiceypy','numpy','scipy') for k in sys.modules)\n"
        " print('science-imports:0',flush=True)\n")


def entry_at(repo: Path, temporary: Path) -> Entry:
    temporary.mkdir(parents=True, exist_ok=True)
    wrapper = temporary/"cold_ignition.py"
    cold_wrapper(wrapper)

    def invoke(mode: str, output: Path, *args: str, isolated: bool = True) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, "-IB" if isolated else "-B", str(wrapper), mode,
            str(output), str(repo), *args, "--ignition-rebaseline"], stdin=subprocess.DEVNULL,
            capture_output=True, check=False)

    return Entry(repo, temporary, invoke)


def build_ignition_template(tmp_path_factory: pytest.TempPathFactory, *,
                            runtime: CaseData | None = None) -> Path:
    """Construct and independently audit the full immutable artificial parent."""
    temporary = tmp_path_factory.mktemp("ignition-qualified-template")
    repo = temporary/"repo"
    shutil.copytree(REPO/"src", repo/"src", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in COLLECTORS:
        destination = repo/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO/name, destination)
    bundle, raw_bridge = synthetic_bundle(temporary, runtime=runtime)
    source_paths = sorted(str(path.relative_to(repo)) for path in (repo/"src").rglob("*.py"))
    sources = {name: file_sha256(repo/name) for name in source_paths}
    previous = {name: pin for name, pin in sources.items() if not Path(name).name.startswith("ignition_")}
    base = bundle["original_base"]
    base["manifest"]["sources"] = previous
    base["seed"]["resources"]["source_sha256"] = digest(previous)
    base["seed"]["resources_sha256"] = digest(base["seed"]["resources"])
    base["saved"]["original"] = deepcopy(base["seed"])
    bundle["prior_E44_qualification"] = {"inputs": {"sources": previous}, "terminal_bridge": raw_bridge}
    bundle["fixture"] = "success"
    put(repo/"fixture.json", {"bundle": bundle, "runtime": base["manifest"]["runtime"],
        "archive_sha256": base["seed"]["archive_sha256"], "source_paths": source_paths})
    entry = entry_at(repo, temporary/"entry")
    path = temporary/"inventory.json"
    process = entry.invoke("inventory", path)
    assert process.returncode == 0, process.stderr.decode()
    expected = read(path)
    review = {"schema": "ariadna-e45-source-api-review-v1", "compatibility": expected["source_compatibility"],
        "reviewed": True, "passed": True, "scientific_helpers_settings_and_gates_unchanged": True}
    put(repo/"source-review.json", review)
    authority = bridge(raw_bridge, bundle)
    pack = build_pack(temporary/"raw-controls", repo, bundle, expected, authority)
    verdict = audit_qualification(repo, pack, bundle, expected, authority)
    assert verdict["artifact_valid"] is verdict["qualified"] is True, verdict
    q = {"schema": ignition_entry.SCHEMA, **expected, **dict.fromkeys(ignition_entry.FLAGS, True),
        "source_review": {"path": "source-review.json", "sha256": file_sha256(repo/"source-review.json")},
        "terminal_bridge": raw_bridge, "controlled_evidence": pack, "controlled_audit": verdict,
        "retained_executed": False}
    put(repo/"qualification.json", q)
    put(repo/"committed-qualification.json", q)
    return repo


@pytest.fixture
def ignition_entry_case(ignition_template: Path, tmp_path: Path) -> Entry:
    repo = tmp_path/"repo"
    copy_template(ignition_template, repo)
    return entry_at(repo, tmp_path)


def select(entry: Entry, mode: str) -> None:
    data = read(entry.repo/"fixture.json")
    data["bundle"]["fixture"] = mode
    replace(entry.repo/"fixture.json", data)


def execute(entry: Entry) -> tuple[Path, subprocess.CompletedProcess[bytes]]:
    root = entry.tmp/"run"
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode == 0, process.stderr.decode()
    assert read(root/"process.json")["status"] == "returned"
    return root, process


@pytest.fixture(scope="module")
def full_ignition(ignition_template: Path, tmp_path_factory: pytest.TempPathFactory) -> tuple[Entry, Path]:
    temporary = tmp_path_factory.mktemp("ignition-complete-cold")
    repo = temporary/"repo"
    copy_template(ignition_template, repo)
    entry = entry_at(repo, temporary)
    root, process = execute(entry)
    assert process.stdout.count(b"ignition-evaluator-pid:") == 2
    return entry, root


def test_full4398_per_profile_actual_cold_entry_and_independent_audit(full_ignition: tuple[Entry, Path]) -> None:
    entry, root = full_ignition
    assert read(root/"request.json")["stage"] == "E45.3"
    summary = read(root/"result.json")
    assert summary["complete"] is True and summary["attempted_arcs"] == 8796
    assert summary["ephemeris_query_count"] is None and summary["ephemeris_query_count_status"] == "unavailable"
    for role in ("T2", "T3"):
        capture = read(root/role/"capture.json")
        assert capture["checks_count"] == 3*4398 and capture["terminal"]["capsules_count"] == 4398
        assert "checks" not in capture and "capsules" not in capture["terminal"]
        index = read(root/role/"index.json")["entries"]
        assert len(index) == 4398 and [r["index"] for r in index] == list(range(4398))
        assert index[99]["path"] == "indices/segment-00000099.json"
        assert index[100]["path"] == "indices/segment-00000100.json"
        assert not any("history" in item["endpoint"] for item in index)
        result = read(root/role/"result.json")
        assert result["row"]["budget"]["native_arc_propagations"] == 4398 > 228 > 32
        assert result["row"]["budget"]["propagation_evaluations"] == 1
        assert result["accepted_endpoints"] == 4398
    process = entry.invoke("audit", root)
    assert process.returncode == 0, process.stderr.decode()
    report = read(root.parent/f"{root.name}-audit.json")
    assert report["artifact_valid"] is report["capture_complete"] is report["complete"] is True
    assert report["outcome"] == "ignition-baseline-confirmed" and report["attempted_arcs"] == 8796
    assert report["physical_validation"] is report["target_closure"] is report["direct_internal_observation"] is False
    assert b"science-imports:0" in process.stdout and b"ignition-evaluator-pid:" not in process.stdout
    assert b"ignition-prepare-pid:" not in process.stdout


@pytest.mark.parametrize(("mode", "attempted"), [("prefix-mismatch", 1), ("epoch-refusal", 4),
                                                ("missing-proof", 4), ("stop-after-100", 100)])
def test_first_failure_has_exact_prefix_and_no_conditional_t3(ignition_entry_case: Entry,
                                                            mode: str, attempted: int) -> None:
    entry = ignition_entry_case
    select(entry, mode)
    root, process = execute(entry)
    result = read(root/"result.json")
    assert result["complete"] is False and result["attempted_arcs"] == attempted
    assert len(result["profiles"]) == 1 and not (root/"T3").exists()
    assert len(list((root/"T2/flight").glob("arc-*.json.gz"))) == attempted
    assert process.stdout.count(b"ignition-evaluator-pid:") == 1
    audit = entry.invoke("audit", root)
    assert audit.returncode == 0, audit.stderr.decode()
    report = read(root.parent/f"{root.name}-audit.json")
    assert report["artifact_valid"] is True and report["complete"] is False
    assert report["attempted_arcs"] == attempted
    assert b"ignition-prepare-pid:" not in audit.stdout and b"ignition-evaluator-pid:" not in audit.stdout


@pytest.mark.parametrize("mode,attempted", [("cancel-before-first", 0), ("cancel-after-four", 4)])
def test_original_cancellation_is_persisted_without_later_profile(ignition_entry_case: Entry,
                                                                 mode: str, attempted: int) -> None:
    entry = ignition_entry_case
    select(entry, mode)
    root = entry.tmp/"run"
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode != 0 and b"science-imports:0" in process.stdout
    assert read(root/"first-error.json")["type"] == "KeyboardInterrupt"
    assert read(root/"process.json")["status"] == "interrupted"
    assert len(list(root.glob("T*/flight/arc-*.json.gz"))) == attempted
    assert not (root/"T3").exists()
    audit = entry.invoke("audit", root)
    assert audit.returncode != 0 and not (root.parent/f"{root.name}-audit.json").exists()
    assert b"ignition-evaluator-pid:" not in audit.stdout


def update_q(entry: Entry, mutate: Callable[[CaseData], None]) -> None:
    q = read(entry.repo/"qualification.json")
    mutate(q)
    for name in ("qualification.json", "committed-qualification.json"):
        replace(entry.repo/name, q)


@pytest.mark.parametrize("damage", ["dirty", "unpushed", "branch", "unqualified", "consumed", "old-schema",
    "source", "collector-source", "review", "bridge", "pack-bytes", "uncommitted", "missing"])
def test_authority_refusal_precedes_preparation_and_native(ignition_entry_case: Entry, damage: str) -> None:
    entry = ignition_entry_case
    data = read(entry.repo/"fixture.json")
    if damage in ("dirty", "unpushed", "branch"):
        data[damage] = "feature" if damage == "branch" else True
        replace(entry.repo/"fixture.json", data)
    elif damage == "source":
        (entry.repo/"src/space_nav/trajectory.py").write_bytes(b"changed source\n")
    elif damage == "collector-source":
        (entry.repo/COLLECTORS[0]).write_bytes(b"changed collector\n")
    elif damage == "review":
        (entry.repo/"source-review.json").write_bytes(b"{}\n")
    elif damage == "pack-bytes":
        (entry.repo/"controls.tar.gz").write_bytes(b"not the pinned archive")
    elif damage == "uncommitted":
        (entry.repo/"committed-qualification.json").write_bytes(b"{}\n")
    elif damage == "unqualified":
        update_q(entry, lambda q: q.update(bounded_evidence_passed=False))
    elif damage == "consumed":
        update_q(entry, lambda q: q.update(retained_executed=True))
    elif damage == "old-schema":
        update_q(entry, lambda q: q.update(schema="ariadna-e44-checkpoint-ladder-qualification-v1"))
    elif damage == "bridge":
        update_q(entry, lambda q: q["terminal_bridge"].update(direct_internal_observation=True))
    root = entry.tmp/"refused"
    process = entry.invoke("run", root, *(() if damage == "missing" else qualified(entry.repo)))
    assert process.returncode != 0 and not root.exists()
    assert b"ignition-prepare-pid:" not in process.stdout and b"ignition-evaluator-pid:" not in process.stdout
    assert b"science-imports:0" in process.stdout


@pytest.mark.parametrize("changed", [False, True])
def test_preflight_applies_dispatch_resource_admission_before_any_arc(
    ignition_entry_case: Entry, changed: bool,
) -> None:
    entry = ignition_entry_case
    if changed:
        select(entry, "physical-resource-mismatch")
    output = entry.tmp/"preflight.json"
    process = entry.invoke("preflight", output, *qualified(entry.repo))
    assert b"ignition-prepare-pid:" in process.stdout
    assert b"ignition-evaluator-pid:" not in process.stdout
    assert b"science-imports:0" in process.stdout
    assert not (entry.tmp/"run").exists()
    if changed:
        assert process.returncode != 0 and not output.exists()
        assert b"physical resources or environment drift" in process.stderr
    else:
        assert process.returncode == 0, process.stderr.decode()
        assert read(output)["attempted_arcs"] == 0


def repack_manifest(entry: Entry, mutate: Callable[[CaseData], None]) -> None:
    archive = entry.repo/"controls.tar.gz"
    temporary = entry.repo/"rewritten.tar.gz"
    with tarfile.open(archive, "r|gz") as source, tarfile.open(temporary, "w:gz") as target:
        for member in source:
            stream = source.extractfile(member)
            assert stream is not None
            raw = stream.read()
            if member.name == "manifest.json":
                import json
                manifest = json.loads(raw)
                mutate(manifest)
                raw = encode(manifest)
                manifest_pin = sha256(raw).hexdigest()
            copied = tarfile.TarInfo(member.name)
            copied.size = len(raw)
            target.addfile(copied, io.BytesIO(raw))
    temporary.replace(archive)

    def update(q: CaseData) -> None:
        q["controlled_evidence"]["parts"][0].update(bytes=archive.stat().st_size, sha256=file_sha256(archive))
        q["controlled_evidence"]["manifest_sha256"] = manifest_pin

    update_q(entry, update)


@pytest.mark.parametrize("damage", ["order99-100", "N-plus-one"])
def test_repinned_pack_still_requires_exact_full_plan(ignition_entry_case: Entry, damage: str) -> None:
    entry = ignition_entry_case

    def mutate(manifest: CaseData) -> None:
        values = manifest["profiles"][0]["observations"]
        if damage == "order99-100":
            values[99:101] = values[99:101][::-1]
        else:
            values.append(deepcopy(values[-1]))

    repack_manifest(entry, mutate)
    root = entry.tmp/"refused"
    process = entry.invoke("run", root, *qualified(entry.repo))
    assert process.returncode != 0 and not root.exists()
    assert b"controlled qualification is incomplete or changed" in process.stderr
    assert b"ignition-prepare-pid:" not in process.stdout


def test_authenticated_saved_right_mismatch_cannot_be_joined_after_success(
    full_ignition: tuple[Entry, Path], ignition_entry_case: Entry,
) -> None:
    _, root = full_ignition
    entry = ignition_entry_case
    data = read(entry.repo/"fixture.json")
    data["bundle"]["archived_rights"]["T3"]["entry"][-1] = 1001.0.hex()
    replace(entry.repo/"fixture.json", data)
    report_path = root.parent/f"{root.name}-audit.json"
    report = report_path.read_bytes() if report_path.exists() else None
    report_path.unlink(missing_ok=True)
    try:
        process = entry.invoke("audit", root)
        assert process.returncode != 0 and b"saved-right" in process.stderr
        assert b"ignition-evaluator-pid:" not in process.stdout and not report_path.exists()
    finally:
        if report is not None:
            report_path.write_bytes(report)


def assert_saved_ignition_plan(value: CaseData) -> None:
    """Keep all original positive plan assertions on saved and actual output."""
    assert value["schema"] == "ariadna-e45-ignition-rebaseline-plan-design-v1"
    assert value["segments_per_complete_profile"] == 4398 and len(value["segments"]) == 4398
    assert value["native_attempts_if_both_profiles_complete"] == 8796
    assert value["execution_authority"] is value["physical_validation"] is value["target_closure"] is False
    assert value["compatibility"]["review_required"] is True


def test_current_actual_saved_entry_is_isolated_and_science_free(tmp_path: Path) -> None:
    from checkpoint_ci_admission import exception_line
    from ignition_ci_admission import (
        continuation_source_refusal, installed_ignition_refusal, static_ignition_operands,
    )

    wrapper, output = tmp_path/"current_saved.py", tmp_path/"saved.json"
    cold_wrapper(wrapper, fake=False)
    process = subprocess.run([sys.executable, "-IB", str(wrapper), "saved", str(output), str(REPO),
        "--ignition-rebaseline"], stdin=subprocess.DEVNULL, capture_output=True, check=False)
    assert process.stdout == b"science-imports:0\n"
    saved, installed = static_ignition_operands(REPO)
    assert_saved_ignition_plan(saved)
    refusal = installed_ignition_refusal(Path(sys.prefix), installed)
    if sys.platform == "darwin" and platform.machine() == "arm64":
        assert refusal is None, "the pinned current Mac must retain genuine positive saved admission"
    if refusal is not None:
        assert process.returncode != 0
        assert process.stderr.decode().splitlines()[-1] == exception_line(refusal)
        assert not output.exists()
        assert {p.name for p in tmp_path.iterdir()} == {"current_saved.py"}
        return
    # E46 introduces a distinct executable policy. The frozen E45 mission
    # entry must reject it; saved contract positives above remain mandatory.
    refusal = continuation_source_refusal(REPO)
    assert process.returncode != 0
    assert process.stderr.decode().splitlines()[-1] == exception_line(refusal)
    assert not output.exists()
    assert {p.name for p in tmp_path.iterdir()} == {"current_saved.py"}


@pytest.mark.parametrize("damage", ["matching", "changed", "missing", "linked"])
def test_installed_ignition_refusal_predicts_exact_original_guard(tmp_path: Path, damage: str) -> None:
    from ignition_ci_admission import installed_ignition_refusal
    from space_nav.research_native_epoch import ignition_contract as contract

    name = "artificial-header"
    path = tmp_path/name
    raw = b"explicit artificial installed source\n"
    installed = {name: sha256(raw).hexdigest()}
    if damage == "matching":
        path.write_bytes(raw)
    elif damage == "changed":
        path.write_bytes(raw+b"changed")
    elif damage == "linked":
        target = tmp_path/"target"
        target.write_bytes(raw)
        path.symlink_to(target)
    refusal = installed_ignition_refusal(tmp_path, installed)
    if refusal is None:
        assert damage == "matching"
        assert contract._pin(tmp_path, name, installed[name]) == path
    else:
        assert damage != "matching"
        with pytest.raises(refusal.error_type) as caught:
            contract._pin(tmp_path, name, installed[name])
        assert type(caught.value) is refusal.error_type
        assert str(caught.value) == refusal.message
