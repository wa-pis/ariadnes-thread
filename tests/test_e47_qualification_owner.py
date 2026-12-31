"""Cold path and admission boundaries for the explicit native-owner entry."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType

import pytest


@pytest.fixture
def lifecycle() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "scripts/e47_qualification_owner.py"
    spec = importlib.util.spec_from_file_location(
        "qualification_owner_under_test", path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_stale_intent_refused_before_runtime_admission(
    lifecycle: ModuleType, tmp_path: Path
) -> None:
    intent = tmp_path / "intent.json"
    intent.write_text("{}\n")
    with pytest.raises(ValueError, match="intent pin changed"):
        lifecycle.load_intent(intent, "0" * 64)


def test_symlink_input_refused(lifecycle: ModuleType, tmp_path: Path) -> None:
    payload = tmp_path / "payload.json"
    payload.write_text("{}\n")
    link = tmp_path / "linked.json"
    link.symlink_to(payload)
    descriptor = {"path": str(link), "sha256": lifecycle.filepin(payload)["sha256"]}
    with pytest.raises(ValueError, match="symlink or relative pinned input"):
        lifecycle.verify(descriptor)


def test_invalid_source_selection_leaves_no_output(
    lifecycle: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def selected_sources() -> dict[str, str]:
        return {"src/space_nav/example.py": "a" * 64}

    monkeypatch.setattr(lifecycle, "sources", selected_sources)
    output = tmp_path / "new-qualification"
    args = argparse.Namespace(
        output=str(output), mode="full", source_count=0, source_sha256="0" * 64
    )
    with pytest.raises(ValueError, match="root-selected final source pin differs"):
        lifecycle.freeze(args)
    assert not output.exists()


def test_prepare_requires_explicit_installation(
    lifecycle: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "new-qualification"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "e47_qualification_owner.py",
            "freeze",
            "--mode",
            "diagnostic",
            "--output",
            str(output),
            "--label",
            "org.ariadna.e47.test",
            "--requester-pid",
            "123",
        ],
    )
    with pytest.raises(ValueError, match="--installation is required"):
        lifecycle.main()
    assert not output.exists()


def test_component_proof_for_other_app_is_refused(
    lifecycle: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proof = tmp_path / "proof.json"
    proof.write_text("{}\n")

    def another_owner(*_args: object) -> dict[str, object]:
        return {
            "scope": {
                "interactive_app_identity": {"executable": "/another/owner"},
                "interactive_app_executable_sha256": "0" * 64,
            }
        }

    monkeypatch.setattr(lifecycle.owner, "qualification", another_owner)
    with pytest.raises(ValueError, match="another registration owner executable"):
        lifecycle.component_proof(proof, {})


def test_snapshot_keeps_git_index_path_with_component_operands(
    lifecycle: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "run"
    output.mkdir()
    for name in (
        "intent.json",
        "supervisor/plan.json",
        "supervisor/job.plist",
        "power/job.plist",
        "release.json",
        "live-admission.json",
    ):
        path = output / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("{}\n")
    index = tmp_path / "index"
    index.write_bytes(b"actual index bytes")
    artifact = tmp_path / "artifact.json"
    artifact.write_text("{}\n")
    operand = tmp_path / "operand.json"
    operand.write_text(json.dumps({"artifacts": [lifecycle.filepin(artifact)]}))
    proof = tmp_path / "proof.json"
    proof.write_text(
        json.dumps(
            {
                "template_descriptor": lifecycle.filepin(operand),
                "runtime_descriptor": lifecycle.filepin(operand),
                "cases": {"synthetic": lifecycle.filepin(operand)},
            }
        )
    )

    def fake_git(*args: str) -> bytes:
        if args == ("rev-parse", "--git-path", "index"):
            return str(index).encode()
        if args == ("rev-parse", "HEAD"):
            return b"synthetic-head"
        return b""

    monkeypatch.setattr(lifecycle, "git", fake_git)
    monkeypatch.setattr(lifecycle, "sources", lambda: {})
    monkeypatch.setattr(lifecycle, "scientific_runtime", lambda: {})
    monkeypatch.setattr(lifecycle.owner, "runtime", lambda: {})
    monkeypatch.setattr(lifecycle, "CLAIMS", tmp_path / "empty-claims")
    result = lifecycle.snapshot(
        {
            "output": str(output),
            "pins": {},
            "diagnostic_evidence": None,
            "component_proof": lifecycle.filepin(proof),
        }
    )
    assert result["index_sha256"] == lifecycle.filepin(index)["sha256"]
    assert result["external_pins"]["core_operand_5"] == lifecycle.filepin(artifact)


def test_owned_child_exec_keeps_birth_and_rejects_reuse(
    lifecycle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected = {
        "pid": 123,
        "ppid": lifecycle.os.getpid(),
        "birth": [10, 20],
        "coalitions": [30, 40],
        "executable": "/usr/bin/make",
        "argv": ["make", "check"],
    }
    current = {
        **expected,
        "executable": "/developer/gnumake",
        "argv": ["gnumake", "check"],
    }
    monkeypatch.setattr(lifecycle, "identity", lambda _pid: current)
    assert lifecycle.owned_child_after_exec(expected) == current
    current["birth"] = [10, 21]
    with pytest.raises(ValueError, match="direct-child birth or ownership changed"):
        lifecycle.owned_child_after_exec(expected)
