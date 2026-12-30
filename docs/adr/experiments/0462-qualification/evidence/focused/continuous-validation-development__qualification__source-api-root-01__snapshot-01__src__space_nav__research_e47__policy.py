"""E47 numerical policy on the single retained E41/E46 physical controller."""
from __future__ import annotations

from pathlib import Path

from . import model, optimization, trust, validation
from ..research_e41 import continuation
from ..research_e41.storage import Observations
from ..research_e36.trial import digest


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

    def __init__(self, starting_plan: continuation.Record | None = None) -> None:
        self.starting_plan = starting_plan
        self.validation_plans = starting_plan is not None

    def initial_validation(self, initial: continuation.Record, bundle: continuation.Record,
                           base: continuation.Record, store: Observations) -> None:
        if self.starting_plan is not None:
            validation.audit_starting_plan(self.starting_plan, initial, bundle, base, store)

    def refresh_refusal(self, value: continuation.Record) -> str | None:
        """Require the recorded minimal validation before buying a full refresh."""
        if self.starting_plan is not None:
            start = self.starting_plan
            if digest(value) == start["model_sha256"]:
                return None
            scope = value.get("scope")
            if start["scope"] is not None and scope is not None and all(
                    scope[key] == start["scope"][key] for key in ("kind", "axes", "unmeasured_columns")):
                return None
            return "explicit-new-validation-selection-required"
        return "targeted-model-validation-required" if value.get("validation_required") else None

    def refresh_plan(self, state: continuation.Record, domain: continuation.n.Domain) -> continuation.Record:
        if self.starting_plan is None:
            return continuation.n.plan(domain)
        return validation.refresh_plan(state, domain, self.starting_plan)

    def refresh_observed(self, anchor: continuation.Record, rows: list[continuation.Record],
                         plan: continuation.Record, **kwargs: object) -> continuation.Record:
        if "validation_record" in plan:
            kwargs["provenance"] = dict(kwargs["provenance"]) | {
                "validation_plan_sha256": digest(plan["validation_record"])}
        if self.starting_plan is None or len(plan["axes"]) == 7:
            return model.observed(anchor, rows, plan["widths"], **kwargs)
        return model.scoped_observed(anchor, rows, plan["widths"], axes=plan["axes"],
            center_hex=plan["validation_record"]["center_hex"],
            represented_offsets=plan["represented_offsets"], **kwargs)


def drive(root: Path, bundle: continuation.Record, base: continuation.Record,
          store: Observations, initial: continuation.Record, *,
          starting_plan: continuation.Record | None = None) -> continuation.Record:
    """Run the maintained durable controller with the prospective E47 recipe."""
    return continuation.drive(root, bundle, base, store, initial,
                              solver=optimization.solve, policy=Policy(starting_plan))


def audit(root: Path, bundle: continuation.Record, base: continuation.Record,
          store: Observations, *, expected_initial: continuation.Record | None = None,
          prefix: bool = False, starting_plan: continuation.Record | None = None) -> continuation.Record:
    """Cold replay of the same event chain without a numerical or native solver."""
    return continuation.audit(root, bundle, base, store, expected_initial=expected_initial,
                              prefix=prefix, policy=Policy(starting_plan))
