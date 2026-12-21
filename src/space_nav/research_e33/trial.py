"""E33 fixed-seed collector. The evaluator is an explicit, injected boundary."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import json
from typing import TYPE_CHECKING, Any

from .. import research_orbit_goal as orbit
from .. import research_propagation as propagation
from ..errors import EphemerisError, TrajectoryRefinementError
from ..models import TrajectoryBoundaryState
from ..research import ResearchRun, _ResearchBudget
from ..research_e31.tnw_refusal_contract import MAX_BYTES, encode
from ..research_precision_profiles import IntegrationProfileId, get_profile
from ..trajectory import _PhysicalEnvironment
from .audit import SCHEMA, T2, T3, _check_capture, checked_boundaries
from .tnw_capture import CaptureCampaign

if TYPE_CHECKING:
    from .admission import FrozenSeed


def _record_profile(run: ResearchRun, epochs: list[dict[str, str]]) -> dict[str, Any]:
    """Preserve native receipts and the local origin ledger without a target reset."""
    return {
        "profile": run.profile, "outcome": run.outcome, "reason": run.reason,
        "attempted_arcs": run.progress.attempted_arcs,
        "completed_arcs": run.progress.completed_arcs,
        "checked_state_count": run.checked_state_count,
        "settings": json.loads(run.integrator_settings_json or "null"),
        "origin_ledger": json.loads(run.origin_ledger_json or "null"),
        "native_epochs": epochs,
    }


def compose_profile(
    seed: FrozenSeed, profile: IntegrationProfileId, capture: CaptureCampaign,
    *, budget: _ResearchBudget, environment: _PhysicalEnvironment,
) -> dict[str, Any]:
    """Use the shared engine after external resource/binding qualification.

    Deliberately does not prepare an environment, load ephemerides, or offer
    a retained-run command. The collector has no implicit evaluator.
    """
    if profile not in (T2, T3) or budget.candidate_id != seed.admission.candidate.candidate_id:
        raise ValueError("unexpected E33 profile or budget candidate")
    index = 0 if profile == T2 else 1
    if budget.snapshot().completed_arcs != 3 * index:
        raise ValueError("E33 profile dispatch is out of order")
    initial_epoch, _, _, final_epoch = seed.epochs_tdb_s
    candidate = seed.admission.candidate

    def boundary(label: str, words: tuple[float, ...], utc: str, epoch: float) -> TrajectoryBoundaryState:
        return TrajectoryBoundaryState(
            label=label, epoch_utc=utc, epoch_tdb_s=epoch, origin="SSB", orientation="J2000",
            position_m=words[:3], velocity_m_s=words[3:],
        )

    epochs: list[dict[str, str]] = []
    explicit = get_profile(profile)
    result = propagation._compose_research_run(
        budget, seed.admission.scenario, environment,
        boundary("departure-ignition", seed.initial_state_si, candidate.departure_epoch_utc, initial_epoch),
        boundary("arrival-cutoff", seed.target_state_si, candidate.arrival_epoch_utc, final_epoch),
        seed.controls, tighter=False, register_control=index == 0,
        explicit_profile=explicit, origin_mode=explicit.origin_mode, native_epoch_receipts=epochs,
        tnw_capture=capture,
    )
    return _record_profile(result, epochs)


type Evaluator = Callable[["FrozenSeed", IntegrationProfileId, CaptureCampaign], dict[str, Any]]


@dataclass(frozen=True, slots=True)
class TrialEvidence:
    """JSON proof and original optional witness; consumers verify digests separately."""

    raw: bytes
    witness: bytes | None

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.raw).hexdigest()


def run_trial(seed: FrozenSeed, capture: CaptureCampaign, *, evaluate: Evaluator) -> TrialEvidence:
    """Collect at most two ordered observations, with no numerical retry."""
    # The same frozen object is passed to both profiles. The phase is only a
    # scoring operand and is never substituted for either run's seed target.
    if (
        seed.kind != "artificial"
        or (capture.candidate_id, capture.inputs_sha256, capture.command_sha256, capture.qualification_sha256)
        != (seed.candidate.candidate_id, seed.sha256, seed.controls_sha256, seed.resources.qualification_sha256)
    ):
        raise ValueError("capture must bind this frozen artificial E33 seed")
    capture.begin_trial()
    seed_record = seed.as_record()
    profiles: list[dict[str, Any]] = []
    trace: dict[str, Any] | None = None
    target: list[float] | None = None
    first_error: dict[str, Any] | None = None
    for profile in (T2, T3):
        try:
            row = evaluate(seed, profile, capture)
            profiles.append(row)
            states = checked_boundaries(seed_record, row, profile)
            if states is None:
                first_error = capture.evidence()["first_error"]
                if first_error is None:
                    first_error = {
                        "profile": profile, "stage": "profile",
                        "type": "ProfileRefusal", "message": row["reason"],
                    }
                break
            _check_capture(
                seed_record, seed.sha256, profiles,
                capture.evidence() | {"custody_error": None}, None, None,
            )
            if profile == T2:
                trace = {}
                orbit.initialize(seed.goal, states[-1][:6], trace=trace)
                target, _ = orbit.target(seed.goal, trace["selected_phase_rad"])
        except (EphemerisError, TrajectoryRefinementError, OSError, TypeError, ValueError,
                ArithmeticError, RuntimeError, ImportError) as error:
            first_error = capture.evidence()["first_error"] or {
                "profile": profile, "stage": "phase" if trace is not None and target is None else "profile",
                "type": type(error).__name__, "message": str(error),
            }
            break

    witness = None
    custody_error = None
    capture_record = capture.evidence()
    if capture.status == "captured":
        try:
            with capture.sidecar_path.open("rb") as stream:
                witness = stream.read(MAX_BYTES + 1)
            if len(witness) > MAX_BYTES or hashlib.sha256(witness).hexdigest() != capture_record["sidecar_sha256"]:
                raise ValueError("published E33 witness bytes changed")
        except (OSError, ValueError) as error:
            custody_error = f"{type(error).__name__}: {error}"
            witness = None
    return TrialEvidence(encode({
        "schema": SCHEMA, "seed_sha256": seed.sha256,
        "profiles": profiles, "initializer": trace, "common_target_si": target,
        "first_error": first_error,
        "capture": capture_record | {"custody_error": custody_error},
    }), witness)
