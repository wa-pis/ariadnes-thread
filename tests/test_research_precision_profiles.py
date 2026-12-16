from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import json
from typing import Any

import pytest

from space_nav import trajectory
from space_nav.research_precision_profiles import (
    EXPLICIT_PROFILE_IDS,
    ExplicitIntegrationProfile,
    get_profile,
)
from test_research_report import _report


# Independent literal recipe oracle from ADR0404; none of these use producer data.
_EXPECTED = (
    (1e-13, (1e-5, 1e-8, 1e-11), (0.25, 7.5), (75.0, 21600.0)),
    (3e-14, (3e-6, 3e-9, 3e-12), (0.125, 3.75), (37.5, 10800.0)),
    (1e-14, (1e-6, 1e-9, 1e-12), (0.0625, 1.875), (18.75, 5400.0)),
    (1e-15, (1e-7, 1e-10, 1e-13), (0.03125, 0.9375), (9.375, 2700.0)),
)
_ARCS = ("departure-burn", "coast", "arrival-burn")


@pytest.mark.parametrize("level", range(4))
def test_exact_registered_si_recipe(level: int) -> None:
    profile_id = f"precision-rkdp87-r{level}-v1"
    profile = get_profile(profile_id)
    assert type(profile) is ExplicitIntegrationProfile
    assert profile.profile_id == profile_id == EXPLICIT_PROFILE_IDS[level]
    relative, (position, velocity, mass), burn, coast = _EXPECTED[level]
    settings = profile.settings()
    assert tuple(settings) == _ARCS
    for arc, values in settings.items():
        initial, maximum = coast if arc == "coast" else burn
        assert values == {
            "coefficient_set": "rkdp_87",
            "relative_tolerance": relative,
            "absolute_tolerances_si": [position] * 3 + [velocity] * 3 + [mass],
            "initial_step_s": initial,
            "minimum_step_s": 1e-5 if arc == "coast" else 1e-8,
            "maximum_step_s": maximum,
            "assess_termination_on_minor_steps": False,
            "minimum_step_handling": "throw_exception_below_minimum",
            "accept_infinity_step": False,
            "accept_nan_step": False,
        }
        assert json.loads(json.dumps(values, allow_nan=False)) == values


@pytest.mark.parametrize("arc", _ARCS)
def test_p0_matches_original_tighter_builder_recipe(arc: str) -> None:
    assert json.dumps(
        get_profile(EXPLICIT_PROFILE_IDS[0]).settings_for(arc), sort_keys=True,
    ) == json.dumps(
        trajectory._arc_integrator_profile("d0001-t0035", arc, tighter=True),
        sort_keys=True,
    )


@pytest.mark.parametrize("profile_id", EXPLICIT_PROFILE_IDS)
def test_profile_and_returned_settings_do_not_share_mutable_state(
    profile_id: str,
) -> None:
    profile = get_profile(profile_id)
    original = profile.settings()
    with pytest.raises(FrozenInstanceError):
        profile.profile_id = EXPLICIT_PROFILE_IDS[0]  # type: ignore[misc]
    assert not hasattr(profile, "__dict__")
    settings = profile.settings()
    settings["departure-burn"]["absolute_tolerances_si"][0] = 100.0
    settings["coast"]["relative_tolerance"] = 1.0
    del settings["arrival-burn"]
    assert profile.settings() == original
    arc_settings = profile.settings_for("arrival-burn")
    arc_settings["absolute_tolerances_si"][6] = 0.0
    assert profile.settings() == original
    assert get_profile(profile_id).settings() == original
    assert original["departure-burn"] is not original["arrival-burn"]
    assert original["departure-burn"]["absolute_tolerances_si"] is not (
        original["arrival-burn"]["absolute_tolerances_si"]
    )


@pytest.mark.parametrize(
    "value",
    [None, True, 0, 1.0, [], {}, "nominal", "tighter", "precision-rkdp87-r4-v1", ""],
)
def test_unregistered_or_untyped_recipe_cannot_be_supplied(value: Any) -> None:
    with pytest.raises(ValueError, match="registered precision profile"):
        get_profile(value)
    with pytest.raises(ValueError, match="registered precision profile"):
        ExplicitIntegrationProfile(value)


@pytest.mark.parametrize("arc", [None, False, 0, [], "departure", "", "Coast"])
def test_unknown_or_untyped_arc_refuses(arc: Any) -> None:
    with pytest.raises(ValueError, match="arc must"):
        get_profile(EXPLICIT_PROFILE_IDS[0]).settings_for(arc)


@pytest.mark.parametrize("profile_id", EXPLICIT_PROFILE_IDS)
def test_result_accepts_explicit_identity_without_legacy_report_alias(
    profile_id: str,
) -> None:
    report = _report()
    explicit = replace(
        report.tighter,
        profile=profile_id,
        integrator_settings_json=json.dumps(get_profile(profile_id).settings()),
    )
    assert explicit.profile == profile_id
    assert json.loads(explicit.integrator_settings_json) == get_profile(profile_id).settings()
    with pytest.raises(ValueError, match="tighter must contain its matching"):
        replace(report, tighter=explicit)
    with pytest.raises(ValueError, match="nominal must contain its matching"):
        replace(report, nominal=explicit)
    assert report.nominal.profile == "nominal" and report.tighter.profile == "tighter"


@pytest.mark.parametrize("profile_id", [None, False, [], "precision-rkdp87-r9-v1"])
def test_result_refuses_unknown_profile_identity(profile_id: Any) -> None:
    with pytest.raises(ValueError, match="profile must"):
        replace(_report().nominal, profile=profile_id)


def test_registered_record_does_not_accept_custom_tolerances() -> None:
    with pytest.raises(TypeError, match="unexpected keyword"):
        ExplicitIntegrationProfile(
            EXPLICIT_PROFILE_IDS[0], relative_tolerance=1.0,
        )  # type: ignore[call-arg]
