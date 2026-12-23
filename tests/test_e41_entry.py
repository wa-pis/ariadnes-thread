"""Cold E41 entry qualification at the injected data/evaluator boundary."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import cast

import pytest

from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e33.admission import ArchiveAdmission
from space_nav.research_e36.trial import CaseData, digest
from space_nav.research_e37.inputs import read
from space_nav.research_e38.__main__ import write
from space_nav.research_e41.__main__ import FLAGS, SCHEMA
from space_nav.research_e41.storage import trial_at

from test_e41_campaign import ArtificialObservations

REPO = Path(__file__).resolve().parents[1]
HEAD = "1" * 40


class PersistedArtificialObservations(ArtificialObservations):
    """Retain independent analytic operands for replay by a fresh interpreter."""

    def __init__(self, root: Path, bundle: CaseData, base: CaseData) -> None:
        super().__init__(root, bundle, base)
        self.folder = root / "artificial-observations"
        self.folder.mkdir(exist_ok=True)
        self.settings = bundle["fixture"]
        self.configure(self)
        for path in sorted(self.folder.glob("case-*.json")):
            record = read(path)
            self.records[path.stem] = record
            trial = trial_at(record["raw"], bundle["anchor"], base)
            assert trial is not None
            self.keys[digest({"trial": trial.record(), "role": record["role"],
                              "frozen": record["frozen"]})] = path.stem
        self.on_observe = self.retain
        self.confirmations = int((root / "confirmation").exists())

    def configure(self, target: ArtificialObservations) -> None:
        target.intercepts = (3.0, 0.0, 0.0, 3.0, 0.0, 0.0)
        target.profile_admitted = self.settings["case"] != "profile-refusal"

    def retain(self, ref: str, raw: list[str], role: str) -> None:
        write(self.folder / f"{ref}.json", self.records[ref])

    def row(self, ref: str) -> CaseData:
        stored = read(self.folder / f"{ref}.json")
        oracle = ArtificialObservations(self.root, self.bundle, self.base)
        self.configure(oracle)
        expected = oracle.observe(stored["raw"], stored["role"], stored["frozen"])
        assert oracle.records[expected] == stored, "artificial physical operands were changed"
        assert self.records[ref] == stored, "artificial cached receipt was changed"
        return deepcopy(stored["row"])

    def profiles(self, t2: str, t3: str) -> CaseData:
        if self.settings["case"] == "worker-error":
            raise ValueError("manufactured first profile evaluator fault")
        return super().profiles(t2, t3)


class EntryBoundary:
    """Manufactured inputs use the production receipt, context and command admission."""

    def __init__(self, wrapper: Path) -> None:
        self.wrapper = wrapper

    @staticmethod
    def saved(repo: Path) -> CaseData:
        return read(repo / "fixture.json")["bundle"]

    @staticmethod
    def archive(repo: Path) -> ArchiveAdmission:
        fixture = read(repo / "fixture.json")
        return cast(ArchiveAdmission, SimpleNamespace(sha256=fixture["archive_sha256"]))

    @staticmethod
    def inputs(repo: Path) -> CaseData:
        fixture = read(repo / "fixture.json")
        return {"runtime": fixture["runtime"],
                "sources": {"src/space_nav/artificial.py": file_sha256(repo / "src/space_nav/artificial.py")}}

    @staticmethod
    def git(repo: Path, *args: str) -> bytes:
        fixture = read(repo / "fixture.json")
        match args:
            case ("rev-parse", "HEAD") | ("rev-parse", "origin/dev"):
                return (HEAD + "\n").encode()
            case ("rev-parse", "--show-toplevel"):
                return (str(repo) + "\n").encode()
            case ("branch", "--show-current"):
                return b"dev\n"
            case ("status", "--porcelain=v1", "--untracked-files=all"):
                return b" M source.py\n" if fixture.get("dirty") else b""
            case ("show", revision):
                assert revision == f"{HEAD}:qualification.json"
                return (repo / "committed-qualification.json").read_bytes()
            case _:
                raise AssertionError(f"unexpected admission Git operation: {args}")

    @staticmethod
    def prepare(repo: Path, manifest: CaseData, archive: ArchiveAdmission) -> CaseData:
        base = deepcopy(EntryBoundary.saved(repo)["original_base"])
        base["manifest"] = manifest | {"forces": base["manifest"]["forces"]}
        resources = base["seed"]["resources"]
        resources["source_sha256"] = digest(manifest["sources"])
        resources["qualification_sha256"] = manifest["qualification_sha256"]
        base["seed"]["resources_sha256"] = digest(resources)
        return base

    @staticmethod
    def observations(
        root: Path, bundle: CaseData, base: CaseData, archive: ArchiveAdmission,
        manifest: CaseData | None = None,
    ) -> PersistedArtificialObservations:
        print(f"cold-evaluator-pid:{os.getpid()}", flush=True)
        if sys.argv[1] != "_gate":
            from scipy import optimize

            def forbidden(*args: object, **kwargs: object) -> None:
                raise AssertionError("offline entry called an optimizer")

            optimize.minimize = forbidden
        return PersistedArtificialObservations(root, bundle, base)

    def command(
        self, mode: str, root: Path, repo: Path, node: Path | None, attempt: Path | None,
    ) -> list[str]:
        command = [sys.executable, "-IB", str(self.wrapper), mode, str(root), str(repo)]
        if node is not None:
            command.extend(("--node", node.relative_to(root).as_posix()))
        if attempt is not None:
            command.extend(("--attempt", attempt.relative_to(root).as_posix()))
        return command


@pytest.fixture
def entry(tmp_path: Path) -> tuple[Path, Path, Callable[..., subprocess.CompletedProcess[bytes]]]:
    """Provide independent analytic observations with unchanged real context checks."""
    repo = tmp_path / "repo"
    source = repo / "src/space_nav/artificial.py"
    source.parent.mkdir(parents=True)
    source.write_text('"""Independent analytic evaluator fixture."""\n')
    old = read(REPO / "docs/adr/experiments/0443/base.json")["base"]
    retained = read(REPO / "docs/adr/experiments/0443/rows/correction/trial.json")
    center = [*retained["controls_hex"], retained["phase_hex"]]
    anchor = {"controls_and_phase_hex": center, "epochs_tdb_s_hex": retained["epochs"]}
    bundle = {"center_hex": center, "anchor": anchor, "trial": retained,
              "original_base": old, "source_receipts": {"fixture": "independent-linear-six-axis-v1", "case": "adaptive"},
              "fixture": {"case": "adaptive"}}
    write(repo / "fixture.json", {"bundle": bundle,
                                  "archive_sha256": old["seed"]["archive_sha256"],
                                  "runtime": old["manifest"]["runtime"]})
    wrapper = tmp_path / "cold_entry.py"
    wrapper.write_text(
        "import sys\nfrom pathlib import Path\n"
        f"sys.path.insert(0, {str(Path(__file__).resolve().parent)!r})\n"
        "from test_e41_entry import EntryBoundary\n"
        "from space_nav.research_e41.__main__ import main\n"
        "main(boundary=EntryBoundary(Path(__file__)))\n"
        "assert not any(k.split('.')[0] in ('tudatpy', 'spiceypy') for k in sys.modules), 'native scientific module imported'\n"
    )

    def invoke(mode: str, root: Path, *args: str, isolated: bool = True) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, "-IB" if isolated else "-B", str(wrapper),
                               mode, str(root), str(repo), *args],
                              stdin=subprocess.DEVNULL, capture_output=True, check=False)

    inventory = tmp_path / "inventory.json"
    completed = invoke("inventory", inventory)
    assert completed.returncode == 0, completed.stderr.decode()
    qualification = {"schema": SCHEMA, **read(inventory), **dict.fromkeys(FLAGS, True),
                     "retained_executed": False}
    write(repo / "qualification.json", qualification)
    write(repo / "committed-qualification.json", qualification)
    return repo, tmp_path, invoke


def set_case(repo: Path, case: str) -> None:
    path = repo / "fixture.json"
    fixture = read(path)
    fixture["bundle"]["fixture"]["case"] = case
    fixture["bundle"]["source_receipts"]["case"] = case
    path.unlink()
    write(path, fixture)
    qualification = read(repo / "qualification.json")
    qualification["source_receipts"] = fixture["bundle"]["source_receipts"]
    for name in ("qualification.json", "committed-qualification.json"):
        target = repo / name
        target.unlink()
        write(target, qualification)


def qualified(repo: Path) -> tuple[str, str]:
    path = repo / "qualification.json"
    return str(path), file_sha256(path)


def test_cold_adaptive_entry_separate_gates_and_final_audit(entry: tuple) -> None:
    repo, tmp, invoke = entry
    saved = tmp / "saved.json"
    result = invoke("saved", saved)
    assert result.returncode == 0, result.stderr.decode()
    plan = read(saved)["static_plan"]
    assert plan["widths"] == [.25, .125] and len(plan["physical_trials"]) == 29
    assert all(m["feasible"] for m in plan["margins"])
    assert plan["physical_trials"][0] == read(repo / "fixture.json")["bundle"]["trial"]
    preflight = tmp / "preflight.json"
    result = invoke("preflight", preflight, *qualified(repo))
    assert result.returncode == 0, result.stderr.decode()
    assert read(preflight)["attempted_arcs"] == 0
    root = tmp / "campaign"
    result = invoke("run", root, *qualified(repo))
    assert result.returncode == 0, result.stderr.decode()
    assert read(root / "result.json")["outcome"] == "numerical-orbit-closed"
    assert read(root / "result.json")["accepted_steps"] >= 1
    assert read(root / "process.json")["status"] == "returned"
    parent = result.stdout.decode().split("cold-evaluator-pid:", 1)[1].splitlines()[0]
    profile = (root / "nodes/node-00000000/_profile.out").read_text()
    assert "cold-evaluator-pid:" in profile and f"cold-evaluator-pid:{parent}\n" not in profile
    gates = list(root.glob("nodes/*/attempts/*/gate.json"))
    assert gates
    for gate in gates:
        proposal = read(gate)["proposal"]
        assert proposal["solver_returns"]
        solver_pid = (gate.parent / "_gate.out").read_text().split("cold-evaluator-pid:", 1)[1].splitlines()[0]
        prediction_pid = (gate.parent / "_prediction.out").read_text().split("cold-evaluator-pid:", 1)[1].splitlines()[0]
        assert prediction_pid not in (parent, solver_pid)
        assert read(gate.parent / "prediction-audit.json") == read(gate)
        assert (gate.parent / "_prediction.err").read_bytes() == b""
    result = invoke("audit", root)
    assert result.returncode == 0, result.stderr.decode()
    audit = read(root / "audit.json")
    assert audit["orbit_closure"] and not audit["physical_validation"]
    assert audit["new_confirmation_native_arcs"] == 2
    assert audit["reused_confirmation_native_arcs"] == 6


def test_cold_profile_refusal_prevents_optimizer_and_replays(entry: tuple) -> None:
    repo, tmp, invoke = entry
    set_case(repo, "profile-refusal")
    root = tmp / "refused"
    result = invoke("run", root, *qualified(repo))
    assert result.returncode == 0, result.stderr.decode()
    assert read(root / "result.json")["outcome"] == "profile-refused"
    assert not list(root.glob("nodes/*/attempts"))
    result = invoke("audit", root)
    assert result.returncode == 0, result.stderr.decode()
    assert read(root / "audit.json")["accepted_steps"] == 0


@pytest.mark.parametrize("reason", ["unqualified", "dirty", "uncommitted", "incomplete", "source"])
def test_cold_admission_refuses_before_creating_output(entry: tuple, reason: str) -> None:
    repo, tmp, invoke = entry
    arguments = qualified(repo)
    if reason == "unqualified":
        arguments = ()
    elif reason == "dirty":
        path = repo / "fixture.json"
        fixture = read(path) | {"dirty": True}
        path.unlink()
        write(path, fixture)
    elif reason in ("uncommitted", "incomplete"):
        path = repo / "qualification.json"
        changed = read(path) | {"adaptive_cold_passed": False}
        path.unlink()
        write(path, changed)
        if reason == "incomplete":
            committed = repo / "committed-qualification.json"
            committed.unlink()
            write(committed, changed)
        arguments = qualified(repo)
    else:
        (repo / "src/space_nav/artificial.py").write_text('"""Altered evaluator source."""\n')
    root = tmp / "denied"
    result = invoke("run", root, *arguments)
    assert result.returncode != 0 and not root.exists()
    expected = {"unqualified": "explicit qualified receipt", "dirty": "clean, pushed",
                "uncommitted": "not committed", "incomplete": "incomplete",
                "source": "inputs differ"}[reason]
    assert expected in result.stderr.decode()


def test_cold_worker_first_stderr_and_failed_process_cannot_pass_audit(entry: tuple) -> None:
    repo, tmp, invoke = entry
    set_case(repo, "worker-error")
    root = tmp / "worker-refused"
    result = invoke("run", root, *qualified(repo))
    assert result.returncode != 0
    assert read(root / "process.json")["status"] == "process-error"
    assert read(root / "first-error.json")["type"] == "CalledProcessError"
    witness = root / "nodes/node-00000000/_profile.err"
    original = witness.read_bytes()
    assert b"manufactured first profile evaluator fault" in original
    refused = invoke("audit", root)
    assert refused.returncode != 0 and not (root / "audit.json").exists()
    assert witness.read_bytes() == original


def test_cold_evidence_tamper_and_nonisolated_audit_are_refused(entry: tuple) -> None:
    repo, tmp, invoke = entry
    set_case(repo, "profile-refusal")
    root = tmp / "tamper"
    result = invoke("run", root, *qualified(repo))
    assert result.returncode == 0, result.stderr.decode()
    refused = invoke("audit", root, isolated=False)
    assert refused.returncode != 0 and b"isolated Python" in refused.stderr
    target = root / "result.json"
    target.write_bytes(target.read_bytes() + b" ")
    refused = invoke("audit", root)
    assert refused.returncode != 0 and b"altered campaign evidence" in refused.stderr
    assert not (root / "audit.json").exists()
