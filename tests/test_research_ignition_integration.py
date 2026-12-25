"""Exact E45-only CI source admission on artificial source maps; no science."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import CaseData, digest
from space_nav.research_native_epoch import ignition_entry as entry

ROOT = Path(__file__).resolve().parents[1]
_LEGACY = frozenset({"src/space_nav/research_propagation.py",
                     "src/space_nav/research_native_epoch/capture.py",
                     "src/space_nav/research_native_epoch/terminal.py",
                     "src/space_nav/research_native_epoch/__main__.py"})
_PROFILE = "ariadna-e45-ci-integration-0e860d8-v1"
_ADDITION = "src/space_nav/research_native_epoch/ignition_entry.py"


def _pairs() -> dict[str, dict[str, str]]:
    """Use prospective documentary pins independently of runtime constants."""
    plan = json.loads((ROOT / "docs/adr/experiments/0453-ci-integration-plan.json").read_bytes())
    assert plan["schema"] == "ariadna-e45-ci-integration-plan-v1"
    assert plan["remote_parent"] == "0e860d850690db991dd342afef86ff899a315836"
    replacements = plan["source_replacements"]
    assert type(replacements) is dict and len(replacements) == 4
    pairs: dict[str, dict[str, str]] = {}
    for name, row in replacements.items():
        assert type(name) is str and type(row) is dict
        assert type(row["qualified_sha256"]) is type(row["remote_sha256"]) is str
        pairs[name] = {"old": row["qualified_sha256"], "new": row["remote_sha256"]}
    return pairs


def _maps() -> tuple[dict[str, str], dict[str, str], CaseData]:
    """Construct only serialized source identities, without retained or native data."""
    previous = {name: pair["old"] for name, pair in _pairs().items()}
    previous.update(dict.fromkeys(_LEGACY, "1" * 64))
    previous["src/space_nav/fixture_unchanged.py"] = "4" * 64
    current = previous | {name: pair["new"] for name, pair in _pairs().items()}
    current[_ADDITION] = "3" * 64
    bundle = {"prior_E44_qualification": {"inputs": {"sources": previous}},
              "original_base": {"manifest": {"sources": previous.copy()}}}
    return previous, current, bundle


def _other(pin: str) -> str:
    return pin[:-1] + ("0" if pin[-1] != "0" else "1")


def test_exact_ci_profile_matches_prospective_plan_and_keeps_legacy_paths() -> None:
    assert entry._ALLOWED == _LEGACY
    assert entry._CI_PROFILE == _PROFILE
    assert entry._CI_REPLACEMENTS == {
        name: (pair["old"], pair["new"]) for name, pair in _pairs().items()}


def test_all_four_ci_replacements_bind_complete_old_new_inventories() -> None:
    previous, current, bundle = _maps()
    result = entry.compatibility(current, bundle)
    assert result == {"old_sources_sha256": digest(previous), "new_sources_sha256": digest(current),
                      "historical_case_sources_sha256": digest(previous), "changed": _pairs(),
                      "new": {_ADDITION: current[_ADDITION]}, "review_required": True,
                      "ci_profile": _PROFILE}
    assert "reviewed" not in result


@pytest.mark.parametrize("name", sorted(_LEGACY))
def test_fixed_ci_profile_preserves_each_original_e45_allowed_change(name: str) -> None:
    previous, current, bundle = _maps()
    current[name] = "2" * 64
    result = entry.compatibility(current, bundle)
    assert result["changed"] == _pairs() | {name: {"old": previous[name], "new": current[name]}}
    assert result["ci_profile"] == _PROFILE and result["review_required"] is True


@pytest.mark.parametrize("name", sorted(_LEGACY))
def test_legacy_e45_only_delta_keeps_original_compatibility_shape(name: str) -> None:
    previous, current, bundle = _maps()
    current.update(previous)
    current[name] = "2" * 64
    result = entry.compatibility(current, bundle)
    assert result["changed"] == {name: {"old": previous[name], "new": current[name]}}
    assert result["new"] == {_ADDITION: current[_ADDITION]}
    assert result["review_required"] is True and "ci_profile" not in result


@pytest.mark.parametrize("name", sorted(_pairs()))
@pytest.mark.parametrize("damage", ["old", "new"])
def test_each_wrong_old_or_new_ci_pin_is_refused(name: str, damage: str) -> None:
    previous, current, bundle = _maps()
    values = previous if damage == "old" else current
    values[name] = _other(values[name])
    with pytest.raises(ValueError, match="E45 unrelated executable source change"):
        entry.compatibility(current, bundle)


@pytest.mark.parametrize("name", sorted(_pairs()))
def test_partial_ci_profile_is_refused(name: str) -> None:
    previous, current, bundle = _maps()
    current[name] = previous[name]
    with pytest.raises(ValueError, match="E45 unrelated executable source change"):
        entry.compatibility(current, bundle)


@pytest.mark.parametrize("damage", ["changed", "added", "removed", "missing-old"])
def test_unknown_source_changes_and_source_removal_are_refused(damage: str) -> None:
    previous, current, bundle = _maps()
    name = "src/space_nav/unreviewed_ci.py"
    if damage == "changed":
        previous[name], current[name] = "5" * 64, "6" * 64
    elif damage == "added":
        current[name] = "6" * 64
    elif damage == "removed":
        del current[next(iter(_pairs()))]
    else:
        del previous[next(iter(_pairs()))]
    with pytest.raises(ValueError, match="E45 (unrelated executable source change|historical executable source removed)"):
        entry.compatibility(current, bundle)


def _review(repo: Path, compatibility: CaseData) -> CaseData:
    value = {"schema": "ariadna-e45-source-api-review-v1", "compatibility": compatibility,
             "reviewed": True, "passed": True, "scientific_helpers_settings_and_gates_unchanged": True}
    path = repo / "source-review.json"
    path.write_bytes(encode(value))
    return {"path": path.name, "sha256": file_sha256(path)}


def test_fresh_review_must_bind_the_complete_ci_profile(tmp_path: Path) -> None:
    _, current, bundle = _maps()
    expected = entry.compatibility(current, bundle)
    descriptor = _review(tmp_path, expected)
    assert entry.reviewed_sources(tmp_path, descriptor, expected) == expected | {
        "reviewed": True, "review_sha256": descriptor["sha256"]}
    changed = deepcopy(expected)
    changed["ci_profile"] = "unreviewed-other-profile"
    with pytest.raises(ValueError, match="E45 fresh source/API compatibility is not independently reviewed"):
        entry.reviewed_sources(tmp_path, descriptor, changed)


def test_old_review_cannot_admit_the_integrated_source_profile(tmp_path: Path) -> None:
    previous, current, bundle = _maps()
    expected = entry.compatibility(current, bundle)
    historical = entry.compatibility(previous | {_ADDITION: current[_ADDITION]}, bundle)
    descriptor = _review(tmp_path, historical)
    with pytest.raises(ValueError, match="E45 fresh source/API compatibility is not independently reviewed"):
        entry.reviewed_sources(tmp_path, descriptor, expected)
