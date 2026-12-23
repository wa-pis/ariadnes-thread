"""Saved-only E41 custody with an injected, independently manufactured native row."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import CaseData, digest, words
from space_nav.research_e37.inputs import read
from space_nav.research_e40.branch import make_trial
from space_nav.research_e40.response import Probe
from space_nav.research_e41 import anchor

REPO = Path(__file__).resolve().parents[1]


def write(path: Path, record: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encode(record))


@pytest.fixture
def manufactured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, CaseData, Callable[[], None]]:
    """Inject data/auditor boundaries; production custody and chart code remain real."""
    repo = tmp_path / "repo"
    root = repo / anchor.ROOT
    original = read(REPO / anchor.BASE)
    old_base = read(REPO / "docs/adr/experiments/0441/inputs.json")["base"]
    base = deepcopy(read(REPO / anchor.ROOT / "base.json")["base"])
    source = repo / "src/space_nav/artificial.py"
    source.parent.mkdir(parents=True)
    source.write_text('"""Manufactured engine boundary."""\n')
    base["manifest"]["sources"] = {
        source.relative_to(repo).as_posix(): file_sha256(source)
    }
    base["seed"]["resources"]["source_sha256"] = digest(base["manifest"]["sources"])
    qualification = read(REPO / anchor.QUALIFICATION)
    qualification["inputs"] = {k: base["manifest"][k] for k in ("runtime", "sources")}
    write(repo / anchor.BASE, original)
    write(repo / anchor.QUALIFICATION, qualification)
    qualification_pin = file_sha256(repo / anchor.QUALIFICATION)
    base["manifest"]["qualification_sha256"] = qualification_pin
    base["seed"]["resources"]["qualification_sha256"] = qualification_pin
    base["seed"]["resources_sha256"] = digest(base["seed"]["resources"])
    monkeypatch.setattr(anchor, "QUALIFICATION_SHA256", qualification_pin)
    offset = (0.0, 0.0, 0.0, -0.5, 0.0, 0.0, 0.25)
    probe = Probe("correction", offset)
    trial = make_trial(probe, original, base)
    assert trial is not None
    left = words((2.0, 3.0, 4.0, 0.1, 0.2, 0.3, 1000.0))
    right = words((1.0, 2.0, 3.0, 0.01, 0.02, 0.03, 1000.0))
    row = {
        "status": "complete",
        "eligible": True,
        "attempted_arcs": 4,
        "epoch": trial.epochs[3].hex(),
        "trial": trial.record(),
        "left_state_hex": left,
        "right_state_hex": right,
        "residual": anchor.seam(left, right),
        "cutoff_reserve_kg": 50.0,
    }
    for name in ("request.json", "base.json", "gate.json", "gate.err", "gate.out"):
        write(root / name, {})
    for i in range(30):
        name = "correction" if i == 29 else f"manufactured-{i}"
        directory = root / "rows" / name
        for rel in (
            "trial.json",
            "left/profile.json",
            "left/arc-0.json.gz",
            "left/arc-1.json.gz",
            "left/arc-2.json.gz",
            "right/arc.json.gz",
        ):
            write(directory / rel, trial.record() if rel == "trial.json" else {})
    write(
        root / "request.json",
        {"stage": "E40.3", "qualification_sha256": qualification_pin},
    )
    write(
        root / "base.json",
        {"base": base, "baseline_sha256": file_sha256(repo / anchor.BASE)},
    )
    for name in anchor.ANCILLARY:
        write(root / name, {})
    write(
        root / "audit.json",
        {
            "outcome": "first-step-confirmed",
            "physical_validation": False,
            "orbit_closure": False,
            "elapsed_s": 1.0,
            "proposal": {"admitted": True, "offset_hex": words(offset)},
            "step": {
                "confirmed": True,
                "local_capture_eligible": True,
                "physical_trial": row,
            },
        },
    )
    raw_names = (
        set(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
        - set(anchor.ANCILLARY)
        - {"audit.json"}
    )
    assert len(raw_names) == 185
    write(
        root / "process.json", {"status": "returned", "elapsed_s": 1.0, "digests": {}}
    )

    def seal() -> None:
        process = read(root / "process.json")
        process["digests"] = {
            name: file_sha256(root / name) for name in sorted(raw_names)
        }
        write(root / "process.json", process)
        monkeypatch.setattr(
            anchor, "E40", {name: file_sha256(root / name) for name in anchor.E40}
        )
        monkeypatch.setattr(
            anchor,
            "ANCILLARY",
            {name: file_sha256(root / name) for name in anchor.ANCILLARY},
        )

    seal()
    archive = SimpleNamespace(
        as_record=lambda: base["seed"]["archive"],
        sha256=base["seed"]["archive_sha256"],
        candidate=SimpleNamespace(arrival_v_infinity_m_s=(1.0, 2.0, 3.0)),
    )
    monkeypatch.setattr(
        anchor, "admit_saved", lambda repo: (deepcopy(original), deepcopy(old_base), [])
    )
    monkeypatch.setattr(anchor, "load_archive", lambda repo: archive)
    monkeypatch.setattr(anchor, "audit_trial", lambda *args: deepcopy(row))
    return repo, row, seal


def test_admits_exact_continuous_center_and_reuses_one_raw_row(
    manufactured: tuple[Path, CaseData, Callable[[], None]],
) -> None:
    repo, expected, _ = manufactured
    result = anchor.admit(repo)
    assert result["retained_t2"] == expected == result["anchor"]["states"]["T2"]
    assert result["anchor"]["science_dispatches"] == 0
    assert float.fromhex(result["center_hex"][3]) < -3.14159
    assert float.fromhex(result["trial"]["controls_hex"][3]) > 3.0
    assert result["anchor"]["epochs_tdb_s_hex"] == result["trial"]["epochs"]
    assert len(result["source_receipts"]["native_artifacts"]) == 185
    assert result["resource_lineage"]["shared_source_bytes_match"] is True
    assert (
        result["resource_lineage"]["current_complete_source_inventory_claimed"] is False
    )
    assert "left_profile_spread" not in result["anchor"]


@pytest.mark.parametrize(
    "field,value", [("status", "process-error"), ("elapsed_s", -1.0)]
)
def test_refuses_false_process_status(
    manufactured: tuple[Path, CaseData, Callable[[], None]],
    field: str,
    value: object,
) -> None:
    repo, _, seal = manufactured
    path = repo / anchor.ROOT / "process.json"
    write(path, read(path) | {field: value})
    seal()
    with pytest.raises(ValueError, match="process or accepted outcome"):
        anchor.admit(repo)


@pytest.mark.parametrize(
    "change", ["outcome", "confirmed", "proposal", "word", "raw-row"]
)
def test_refuses_unaccepted_or_inconsistent_frozen_command(
    manufactured: tuple[Path, CaseData, Callable[[], None]],
    change: str,
) -> None:
    repo, row, seal = manufactured
    path = repo / anchor.ROOT / "audit.json"
    audit = read(path)
    if change == "outcome":
        audit["outcome"] = "first-step-refused"
    elif change == "confirmed":
        audit["step"]["confirmed"] = False
    elif change == "proposal":
        audit["proposal"]["offset_hex"][3] = (-0.25).hex()
    elif change == "word":
        trial_path = repo / anchor.ROOT / "rows/correction/trial.json"
        trial = read(trial_path)
        trial["controls_hex"][0] = (1.0).hex()
        write(trial_path, trial)
    else:
        row["left_state_hex"][0] = (20.0).hex()
    write(path, audit)
    seal()
    with pytest.raises(ValueError):
        anchor.admit(repo)


@pytest.mark.parametrize("change", ["raw", "file", "directory", "symlink", "source"])
def test_refuses_changed_or_unaccounted_evidence(
    manufactured: tuple[Path, CaseData, Callable[[], None]],
    change: str,
) -> None:
    repo, _, _ = manufactured
    root = repo / anchor.ROOT
    if change == "raw":
        (root / "rows/manufactured-0/left/arc-0.json.gz").write_bytes(b"changed")
    elif change == "file":
        (root / "extra.json").write_bytes(b"extra")
    elif change == "directory":
        (root / "rows/extra").mkdir()
    elif change == "symlink":
        (root / "rows/linked").symlink_to(
            root / "rows/correction", target_is_directory=True
        )
    else:
        (repo / "src/space_nav/artificial.py").write_bytes(b"changed source")
    with pytest.raises(ValueError):
        anchor.admit(repo)


def test_refuses_traversing_process_path(
    manufactured: tuple[Path, CaseData, Callable[[], None]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo, _, _ = manufactured
    root = repo / anchor.ROOT
    process = read(root / "process.json")
    process["digests"]["../escape"] = process["digests"].pop("gate.err")
    write(root / "process.json", process)
    monkeypatch.setitem(anchor.E40, "process.json", file_sha256(root / "process.json"))
    with pytest.raises(ValueError, match="unsafe retained path"):
        anchor.admit(repo)


def test_refuses_qualification_bytes_and_archive_mismatch(
    manufactured: tuple[Path, CaseData, Callable[[], None]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo, _, _ = manufactured
    original = anchor.load_archive(repo)
    monkeypatch.setattr(
        anchor,
        "load_archive",
        lambda repo: SimpleNamespace(
            as_record=original.as_record,
            sha256="0" * 64,
            candidate=original.candidate,
        ),
    )
    with pytest.raises(ValueError, match="qualification or underlying archive"):
        anchor.admit(repo)
    monkeypatch.setattr(anchor, "load_archive", lambda repo: original)
    path = repo / anchor.QUALIFICATION
    write(path, read(path) | {"portable_passed": False})
    with pytest.raises(ValueError, match="retained digest differs"):
        anchor.admit(repo)


def test_refuses_a_rebound_but_unqualified_receipt(
    manufactured: tuple[Path, CaseData, Callable[[], None]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo, _, seal = manufactured
    root = repo / anchor.ROOT
    path = repo / anchor.QUALIFICATION
    write(path, read(path) | {"armed_cold_passed": False})
    pin = file_sha256(path)
    monkeypatch.setattr(anchor, "QUALIFICATION_SHA256", pin)
    write(root / "request.json", {"stage": "E40.3", "qualification_sha256": pin})
    bundle = read(root / "base.json")
    base = bundle["base"]
    base["manifest"]["qualification_sha256"] = pin
    base["seed"]["resources"]["qualification_sha256"] = pin
    base["seed"]["resources_sha256"] = digest(base["seed"]["resources"])
    write(root / "base.json", bundle)
    seal()
    with pytest.raises(ValueError, match="qualification or underlying archive"):
        anchor.admit(repo)
