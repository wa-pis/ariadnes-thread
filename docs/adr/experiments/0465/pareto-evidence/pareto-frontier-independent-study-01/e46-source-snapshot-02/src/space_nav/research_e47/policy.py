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
    recipe: str = optimization.PARETO_RECIPE
    first_experiment: bool = False

    audit_model = staticmethod(model.audit)
    observed = staticmethod(model.observed)
    accepted_update = staticmethod(model.accepted_update)
    prediction = staticmethod(optimization.audit_prediction)
    step_result = staticmethod(trust.step_result)
    transition = staticmethod(trust.transition)

    def __init__(self, starting_plan: continuation.Record | None = None, *,
                 terminal_confirmation: bool = False) -> None:
        continuation.n.need(type(terminal_confirmation) is bool
                            and (not terminal_confirmation or starting_plan is None),
                            "E47 terminal action cannot select response validation")
        self.starting_plan = starting_plan
        self.validation_plans = starting_plan is not None
        self.terminal_confirmation = terminal_confirmation

    def initial_anchor_exemption(self, initial: continuation.Record, store: Observations) -> bool:
        """A closed imported pair never uses its retained previous predictor."""
        if not self.terminal_confirmation:
            return False
        from . import seed
        from ..research_e31.tnw_refusal_contract import encode

        continuation.n.need(isinstance(store, seed.SeededObservations)
                            and store.seed_review.get("parent_kind") == "E47",
                            "E47 terminal initialization requires a checked E47 parent")
        store._validate_seed()
        continuation.n.need((initial["t2"], initial["t3"]) == seed.ALIASES
                            and initial["center_hex"] == store.seed_record["center_hex"]
                            and initial["radius_hex"] == store.seed_record["radius_hex"]
                            and encode(initial["model"]) == encode(store.seed_record["model"]),
                            "E47 terminal initialization changes the checked seed")
        t2, t3, profile = continuation._checked_pair(store, initial)
        continuation.n.need(continuation._pair_failure(t2, t3, profile) is None
                            and continuation.campaign.closed(t2) and continuation.campaign.closed(t3),
                            "E47 terminal initialization requires both physically closed profiles")
        return True

    def initial_validation(self, initial: continuation.Record, bundle: continuation.Record,
                           base: continuation.Record, store: Observations) -> None:
        if self.starting_plan is not None:
            validation.audit_starting_plan(self.starting_plan, initial, bundle, base, store)

    def initial_refresh(self, initial: continuation.Record) -> bool:
        """Expand coverage once without relabeling an admitted scoped response."""
        if self.starting_plan is None or self.starting_plan.get("purpose") != "coverage-expansion":
            return False
        continuation.n.need(digest(initial) == self.starting_plan["state_sha256"]
                            and initial["model"]["admitted"] is True,
                            "E47 initial coverage state differs")
        return True

    def initial_current_response(self, initial: continuation.Record) -> bool:
        """Imported measured scopes retain their actual current-response label."""
        return model.audit(initial["model"])["observed_current_response"] is True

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
        if value.get("scope") is not None:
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
