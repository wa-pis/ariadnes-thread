"""Registered fixed-point SI integration profiles; no dynamics or native imports."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


ExplicitProfileId = Literal[
    "precision-rkdp87-r0-v1",
    "precision-rkdp87-r1-v1",
    "precision-rkdp87-r2-v1",
    "precision-rkdp87-r3-v1",
]
EXPLICIT_PROFILE_IDS: tuple[ExplicitProfileId, ...] = (
    "precision-rkdp87-r0-v1",
    "precision-rkdp87-r1-v1",
    "precision-rkdp87-r2-v1",
    "precision-rkdp87-r3-v1",
)
FixedOriginProfileId = Literal[
    "precision-fixed-origin-rkdp87-t0-v1",
    "precision-fixed-origin-rkdp87-t1-v1",
    "precision-fixed-origin-rkdp87-t2-v1",
]
FIXED_ORIGIN_PROFILE_IDS: tuple[FixedOriginProfileId, ...] = (
    "precision-fixed-origin-rkdp87-t0-v1",
    "precision-fixed-origin-rkdp87-t1-v1",
    "precision-fixed-origin-rkdp87-t2-v1",
)
StepRefinementProfileId = Literal["precision-fixed-origin-rkdp87-t3-v1"]
STEP_REFINEMENT_PROFILE_ID: StepRefinementProfileId = "precision-fixed-origin-rkdp87-t3-v1"
IntegrationProfileId = ExplicitProfileId | FixedOriginProfileId | StepRefinementProfileId
OriginMode = Literal["ssb", "arc-start-constant-inertial"]
_ARCS = ("departure-burn", "coast", "arrival-burn")
# rtol, SI position/velocity/mass atols, burn initial/max and coast initial/max.
_RECIPES: tuple[tuple[float, ...], ...] = (
    (1e-13, 1e-5, 1e-8, 1e-11, 0.25, 7.5, 75.0, 21600.0),
    (3e-14, 3e-6, 3e-9, 3e-12, 0.125, 3.75, 37.5, 10800.0),
    (1e-14, 1e-6, 1e-9, 1e-12, 0.0625, 1.875, 18.75, 5400.0),
    (1e-15, 1e-7, 1e-10, 1e-13, 0.03125, 0.9375, 9.375, 2700.0),
)


def _profile_index(profile_id: str) -> int:
    if not isinstance(profile_id, str):
        raise ValueError("profile_id must name a registered precision profile")
    if profile_id == STEP_REFINEMENT_PROFILE_ID:
        return 2
    if profile_id in EXPLICIT_PROFILE_IDS:
        return EXPLICIT_PROFILE_IDS.index(profile_id)
    if profile_id in FIXED_ORIGIN_PROFILE_IDS:
        return FIXED_ORIGIN_PROFILE_IDS.index(profile_id)
    raise ValueError("profile_id must name a registered precision profile")


@dataclass(frozen=True, slots=True)
class ExplicitIntegrationProfile:
    """Immutable registered recipe in SI, SSB/J2000, TDB seconds since J2000.

    Registration fixes every setting; this record cannot supply custom mappings.
    P3 registration alone does not establish its separate native qualification.
    """

    profile_id: IntegrationProfileId

    def __post_init__(self) -> None:
        _profile_index(self.profile_id)

    @property
    def origin_mode(self) -> OriginMode:
        """Return the coordinate prescription belonging to this complete identity."""
        return ("arc-start-constant-inertial" if self.profile_id in (*FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID)
                else "ssb")

    def settings_for(self, arc: str) -> dict[str, object]:
        """Return a fresh exact arc recipe, including seven SI absolute tolerances."""
        if not isinstance(arc, str) or arc not in _ARCS:
            raise ValueError("arc must be departure-burn, coast or arrival-burn")
        (
            relative, position, velocity, mass, burn_initial, burn_max,
            coast_initial, coast_max,
        ) = _RECIPES[_profile_index(self.profile_id)]
        # T3 keeps T2 tolerances; ordinal 3 would accidentally select old P3.
        if self.profile_id == STEP_REFINEMENT_PROFILE_ID:
            burn_initial, burn_max, coast_initial, coast_max = 0.03125, 0.9375, 9.375, 2700.0
        coast = arc == "coast"
        return {
            "coefficient_set": "rkdp_87",
            "relative_tolerance": relative,
            "absolute_tolerances_si": [position] * 3 + [velocity] * 3 + [mass],
            "initial_step_s": coast_initial if coast else burn_initial,
            "minimum_step_s": 1e-5 if coast else 1e-8,
            "maximum_step_s": coast_max if coast else burn_max,
            "assess_termination_on_minor_steps": False,
            "minimum_step_handling": "throw_exception_below_minimum",
            "accept_infinity_step": False,
            "accept_nan_step": False,
        }

    def settings(self) -> dict[str, dict[str, object]]:
        """Return fresh settings for the ordered departure, coast and arrival arcs."""
        return {arc: self.settings_for(arc) for arc in _ARCS}


def get_profile(profile_id: str) -> ExplicitIntegrationProfile:
    """Resolve one exact registered recipe; unknown or untyped IDs fail closed."""
    _profile_index(profile_id)
    return ExplicitIntegrationProfile(profile_id)
