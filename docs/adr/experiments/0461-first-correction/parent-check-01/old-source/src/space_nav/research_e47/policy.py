"""E47 numerical policy on the single retained E41/E46 physical controller."""
from __future__ import annotations

from pathlib import Path

from . import model, optimization, trust
from ..research_e41 import continuation
from ..research_e41.storage import Observations


class Policy:
    """Explicit recipe hooks; historical controller defaults remain untouched."""

    schema: str = "ariadna-e47-continuation-v1"
    recipe: str = optimization.RECIPE
    first_experiment: bool = False

    audit_model = staticmethod(model.audit)
    observed = staticmethod(model.observed)
    accepted_update = staticmethod(model.accepted_update)
    prediction = staticmethod(optimization.audit_prediction)
    step_result = staticmethod(trust.step_result)
    transition = staticmethod(trust.transition)

    @staticmethod
    def refresh_refusal(value: continuation.Record) -> str | None:
        """Require the recorded minimal validation before buying a full refresh."""
        return "targeted-model-validation-required" if value.get("validation_required") else None


def drive(root: Path, bundle: continuation.Record, base: continuation.Record,
          store: Observations, initial: continuation.Record) -> continuation.Record:
    """Run the maintained durable controller with the prospective E47 recipe."""
    return continuation.drive(root, bundle, base, store, initial,
                              solver=optimization.solve, policy=Policy())


def audit(root: Path, bundle: continuation.Record, base: continuation.Record,
          store: Observations, *, expected_initial: continuation.Record | None = None,
          prefix: bool = False) -> continuation.Record:
    """Cold replay of the same event chain without a numerical or native solver."""
    return continuation.audit(root, bundle, base, store, expected_initial=expected_initial,
                              prefix=prefix, policy=Policy())
