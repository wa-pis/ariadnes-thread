"""Measured E47 prediction quality; SI gate units, without native imports."""
from __future__ import annotations

import math
from typing import Any

from ..research_e41 import numerics as n

Record = dict[str, Any]


def step_result(initial: Record, actual: Record, model: Record, proposal: Record) -> Record:
    """Keep all historical physical gates and retain signed forecast defects."""
    result = n.step_result(initial, actual, model, proposal)
    if actual["status"] != "complete":
        return result
    before, after = n.scaled(initial), n.scaled(actual)
    offset = n.decode(proposal["offset_hex"], 7)
    forecasts = {
        key: tuple(b + n._dot(row, offset) for b, row in zip(before, model[key], strict=True))
        for key in ("fine", "coarse")
    }
    error = n.delta(after, forecasts["fine"])
    movement = n.norms(n.delta(forecasts["fine"], before))
    defects = n.norms(error)
    spread = n.norms(n.delta(forecasts["fine"], forecasts["coarse"]))
    uncertainty = tuple(a + 2.0 * b for a, b in zip(spread, model["noise"], strict=True))
    ratios = [e / p if p > 0.0 else None for e, p in zip(defects, movement, strict=True)]
    return result | {
        "signed_prediction_error_hex": n.words(error),
        "prediction_error_norms": list(defects),
        "predicted_movement_norms": list(movement),
        "relative_prediction_errors": ratios,
        "empirical_directional_uncertainty": list(uncertainty),
        "current_observed_model": model.get("observed_current_response") is True,
        "uncertainty_is_rigorous_bound": False,
    }


def transition(radius: float, proposal: Record, actual: Record, domain: n.Domain) -> Record:
    """Change radius only from a complete physical forecast-quality measurement."""
    radius = n._number(radius, "E47 trust radius")
    n.need(radius > 0.0 and type(actual["confirmed"]) is bool, "invalid E47 transition")
    next_radius, action, reason = radius, "continue", None
    classification = proposal.get("classification", "optimization-direction")
    if not proposal["admitted"]:
        action, reason = "stop", proposal["reason"]
    elif "prediction_error_norms" not in actual:
        classification, action, reason = "native-refusal", "stop", actual.get("refusal")
    elif not actual["local_capture_eligible"] or not actual["mass_gate_pass"] or actual["cutoff_reserve_kg"] <= 0:
        classification, action, reason = "physical-inadmissibility", "stop", actual["refusal"]
    else:
        closed = actual["initial_block_closed"]
        ratios = actual["relative_prediction_errors"]
        errors = actual["prediction_error_norms"]
        envelope = actual["empirical_directional_uncertainty"]
        open_ratios = [ratios[i] for i in range(2) if not closed[i] and ratios[i] is not None]
        quality = max(open_ratios, default=0.0)
        if actual["confirmed"]:
            classification = "measured-useful-progress"
            fractions = actual["fraction_of_prediction"]
            offset = n.decode(proposal["offset_hex"], 7)
            # Retained strong agreement is 0.75, hence a 0.25 defect fraction.
            if (quality <= 0.25 and max(map(abs, offset)) >= 0.9 * radius
                    and all(fractions[i] is not None and fractions[i] >= 0.75
                            for i in range(2) if not closed[i])):
                next_radius = 2.0 * radius
        elif actual["current_observed_model"] and any(
                errors[i] > envelope[i] for i in range(2)) and quality > 0.25:
            classification = "observed-model-nonlinearity-evidence"
            next_radius = radius * math.sqrt(0.25 / quality)
            action, reason = "stop", "directional-validation-required"
        else:
            classification, action, reason = "untrusted-linear-model", "stop", "directional-validation-required"
    if not math.isfinite(next_radius) or next_radius <= 0.0 or not n._distinct(domain, next_radius):
        next_radius, action, reason = radius, "stop", "represented-radius-collapse"
    return {"radius": next_radius, "radius_hex": next_radius.hex(),
            "changed": next_radius != radius, "action": action, "reason": reason,
            "classification": classification, "nonlinearity_attribution_is_conditional": True}
