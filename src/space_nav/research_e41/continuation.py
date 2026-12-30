"""E46 verified continuation using the existing E41 solver and physical gates.

Public observations are SI/SSB/J2000, TDB seconds since J2000. The injected
store alone dispatches native work. Cold audit calls neither it nor a solver.
"""
from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
import inspect
from pathlib import Path
from typing import Any, Protocol

from . import campaign, continuation_model as models, numerics as n
from .continuation_recovery import durable_write as write, sync_directory
from .storage import Observations, trial_at
from ..research_e31.tnw_refusal_contract import encode
from ..research_e36.trial import digest
from ..research_e37.inputs import read

Record = dict[str, Any]
Solver = Callable[[Record, Record, n.Domain, float], Record]
SCHEMA = "ariadna-e46-continuation-v1"



class Policy(Protocol):
    """Prospective numerical recipe; native store and physical gates are shared."""

    schema: str
    recipe: str
    first_experiment: bool

    def audit_model(self, model: Record) -> Record: ...
    def observed(self, *args: Any, **kwargs: Any) -> Record: ...
    def accepted_update(self, *args: Any, **kwargs: Any) -> Record: ...
    def prediction(self, model: Record, baseline: Record, proposed: Record,
                   domain: n.Domain) -> Record: ...
    def step_result(self, initial: Record, actual: Record, model: Record,
                    proposed: Record) -> Record: ...
    def transition(self, radius: float, proposed: Record, actual: Record,
                   domain: n.Domain) -> Record: ...
    def refresh_refusal(self, model: Record) -> str | None: ...


def _initial(value: Record, store: Observations, policy: Policy | None = None) -> None:
    n.need(set(value) == {"center_hex", "t2", "t3", "model", "radius_hex"}, "E46 initial fields differ")
    (models.audit if policy is None else policy.audit_model)(value["model"])
    if policy is None:
        n.need(value["radius_hex"] == (2.0).hex(), "E46 initial radius differs")
    else:
        n.need(n.decode([value["radius_hex"]], 1)[0] > 0.0, "E47 initial radius must be positive")
    current = store.checked(value["t2"], value["center_hex"], "T2")
    anchor_hook = None if policy is None else getattr(policy, "initial_anchor_exemption", None)
    anchor_exempt = False if anchor_hook is None else anchor_hook(value, store)
    n.need(type(anchor_exempt) is bool, "E47 initial anchor selection differs")
    if not anchor_exempt:
        n.need(value["model"]["baseline_scaled"] == list(n.scaled(current)), "E46 initial H anchor differs")
        if "center_hex" in value["model"]["inputs"]:
            n.need(value["model"]["inputs"]["center_hex"] == value["center_hex"], "E46 model center differs")


def _domain(center: list[str], bundle: Record, base: Record) -> n.Domain:
    trial = trial_at(center, bundle["anchor"], base)
    n.need(trial is not None, "E46 accepted center inadmissible")
    return n.domain(center, base, n.words(trial.epochs))


def _checked_pair(store: Observations, state: Record) -> tuple[Record, Record, Record]:
    t2 = store.checked(state["t2"], state["center_hex"], "T2")
    t3 = store.checked(state["t3"], state["center_hex"], "T3", t2["cutoff"])
    review = store.profiles(state["t2"], state["t3"])
    return t2, t3, review


def _pair_failure(t2: Record, t3: Record, profile: Record) -> str | None:
    if t2["status"] != "complete" or t3["status"] != "complete":
        return "native-refused"
    if profile["admitted"] is not True:
        return "profile-refused"
    if not all(campaign.physically_admitted(row) for row in (t2, t3)):
        return "physical-center-refused"
    return None


def _summary(state: Record, outcome: str, accepted: int, policy: Policy | None = None) -> Record:
    return {"schema": SCHEMA if policy is None else policy.schema, "outcome": outcome, "last_center_hex": state["center_hex"],
            "last_t2": state["t2"], "last_t3": state["t3"], "accepted_steps": accepted,
            "orbit_closure": outcome == "numerical-orbit-closed", "physical_validation": False,
            "current_physical_rank": None}


def _transition(radius: float, proposal: Record, actual: Record, domain: n.Domain) -> Record:
    return n.update_radius(radius, proposal, actual, domain)


def _controls(state: Record, proposal: Record, bundle: Record, base: Record) -> list[str]:
    return campaign.selected(state["center_hex"], proposal, bundle, base)


def _solve(solver: Solver, root: Path, index: int, model: Record, baseline: Record,
           domain: n.Domain, radius: float) -> tuple[Record, str]:
    """Publish each actual solver return before any next batch or exception."""
    relative = f"solver/attempt-{index:08d}"
    directory = root/relative
    directory.mkdir(parents=True)
    sync_directory(directory.parent)
    sync_directory(root)
    count = 0

    def returned(value: Record) -> None:
        nonlocal count
        write(directory/f"return-{count:08d}.json", value)
        count += 1

    parameters = inspect.signature(solver).parameters
    callback = ("record_return" in parameters or any(
        parameter.kind is inspect.Parameter.VAR_KEYWORD for parameter in parameters.values()))
    if callback:
        proposal = solver(model, baseline, domain, radius, record_return=returned)
    else:
        # Narrow four-argument artificial evaluators remain injectable. The
        # maintained solver takes the per-return callback above.
        proposal = solver(model, baseline, domain, radius)
        for value in proposal.get("solver_returns", []):
            returned(value)
    _solver_returns(root, relative, index, proposal)
    return proposal, relative


def _solver_returns(root: Path, relative: str, index: int, proposal: Record) -> None:
    n.need(relative == f"solver/attempt-{index:08d}", "E46 solver receipt path differs")
    directory = root/relative
    ledger = proposal.get("solver_returns", [])
    n.need(type(ledger) is list and directory.is_dir() and not directory.is_symlink(),
           "E46 solver returns missing")
    expected = {f"return-{i:08d}.json" for i in range(len(ledger))}
    n.need({path.name for path in directory.iterdir()} == expected, "E46 unaccounted solver return")
    for i, value in enumerate(ledger):
        path = directory/f"return-{i:08d}.json"
        n.need(not path.is_symlink() and path.read_bytes() == encode(value), "E46 raw solver return differs")


def _balanced_solve(model: Record, baseline: Record, domain: n.Domain, radius: float,
                    *, record_return: Callable[[Record], None] | None = None) -> Record:
    """Use relative block weights only for the existing solver's objective."""
    return n.solve(model, baseline, domain, radius, balance_blocks=True,
                   record_return=record_return)


def _prediction(model: Record, baseline: Record, proposed: Record, domain: n.Domain) -> Record:
    n.need(proposed.get("objective_kind") == "relative-block-v1",
           "E46 proposal objective differs")
    return n.audit_prediction(model, baseline, proposed, domain)


def _refresh_plan(state: Record, domain: n.Domain, policy: Policy | None) -> Record:
    hook = None if policy is None else getattr(policy, "refresh_plan", None)
    return n.plan(domain) if hook is None else hook(state, domain)


def _refresh_observed(policy: Policy | None, anchor: Record, rows: list[Record],
                      plan: Record, **kwargs: Any) -> Record:
    hook = None if policy is None else getattr(policy, "refresh_observed", None)
    if hook is not None:
        return hook(anchor, rows, plan, **kwargs)
    return (models.observed if policy is None else policy.observed)(
        anchor, rows, plan["widths"], **kwargs)


def _validation_plan(root: Path, index: int, plan: Record, *, publish: bool) -> Record | None:
    if "validation_record" not in plan:
        return None
    directory = root / "validation-plans"
    n.need(not directory.is_symlink(), "E47 symbolic validation plan namespace")
    relative = f"validation-plans/refresh-{index:08d}.json"
    path = root / relative
    if publish:
        directory.mkdir(exist_ok=True)
        sync_directory(root)
        write(path, plan["validation_record"])
    n.need(path.is_file() and not path.is_symlink()
           and path.read_bytes() == encode(plan["validation_record"]),
           "E47 validation plan was not retained before observations")
    return {"path": relative, "sha256": digest(plan["validation_record"])}


def drive(root: Path, bundle: Record, base: Record, store: Observations, initial: Record,
          *, solver: Solver = _balanced_solve, policy: Policy | None = None) -> Record:
    """Progress to strict confirmation or a retained measured stop, without quotas."""
    n.need(not (root/"initial.json").exists(), "E46 campaign cannot be resumed")
    _initial(initial, store, policy)
    initial_hook = None if policy is None else getattr(policy, "initial_validation", None)
    if initial_hook is not None:
        initial_hook(initial, bundle, base, store)
    state = deepcopy(initial)
    root.mkdir(exist_ok=True)
    sync_directory(root.parent)
    (root/"events").mkdir()
    write(root/"initial.json", state)
    count = accepted = 0
    refresh_hook = None if policy is None else getattr(policy, "initial_refresh", None)
    selected_refresh = False if refresh_hook is None else refresh_hook(state)
    n.need(type(selected_refresh) is bool, "E47 initial refresh selection differs")
    refresh = not state["model"]["admitted"] or selected_refresh
    response_hook = None if policy is None else getattr(policy, "initial_current_response", None)
    current_response = (state["model"]["kind"] == "observed" if response_hook is None
                        else response_hook(state))
    n.need(type(current_response) is bool, "E47 initial current-response selection differs")
    outcome = "not-started"

    def retain(event: Record) -> None:
        nonlocal count
        write(root/"events"/f"event-{count:08d}.json", event)
        count += 1

    while True:
        if (root/"cancel.request").exists():
            retain({"kind": "cancel", "state_sha256": digest(state)})
            outcome = "cancelled"
            break
        current, t3, profile = _checked_pair(store, state)
        failure = _pair_failure(current, t3, profile)
        if failure is not None:
            retain({"kind": "center-stop", "state_sha256": digest(state), "reason": failure})
            outcome = failure
            break
        if campaign.closed(current):
            if not campaign.closed(t3):
                outcome = "profile-dependent-seam-refused"
            else:
                store.confirm(state["t2"], state["t3"])
                confirmation = store.confirmation(state["t2"], state["t3"])
                outcome = "numerical-orbit-closed" if confirmation["confirmed"] else "forward-confirmation-refused"
            retain({"kind": "confirmation", "state_sha256": digest(state), "outcome": outcome,
                    "confirmation": None if not campaign.closed(t3) else confirmation})
            break
        domain = _domain(state["center_hex"], bundle, base)
        radius = float.fromhex(state["radius_hex"])
        if refresh:
            refusal = None if policy is None else policy.refresh_refusal(state["model"])
            if refusal is not None:
                retain({"kind": "refresh-stop", "state_sha256": digest(state), "reason": refusal})
                outcome = refusal
                break
            plan = _refresh_plan(state, domain, policy)
            if not plan["admitted"]:
                retain({"kind": "refresh-stop", "state_sha256": digest(state), "reason": plan["reason"]})
                outcome = plan["reason"]
                break
            validation_pin = _validation_plan(root, count, plan, publish=True)
            refs, rows = [state["t2"]], [current]
            for probe in plan["trials"][1:]:
                if (root/"cancel.request").exists():
                    break
                raw = n.words(probe.controls(state["center_hex"]))
                ref = store.observe(raw, "T2")
                refs.append(ref)
                row = store.checked(ref, raw, "T2")
                rows.append(row)
                if row["status"] != "complete":
                    break
            event: Record = {"kind": "refresh", "state_sha256": digest(state), "refs": refs,
                             "evidence": store.evidence(refs), "model": None}
            if validation_pin is not None:
                event["validation_plan"] = validation_pin
            if len(rows) != len(plan["trials"]) or any(row["status"] != "complete" for row in rows):
                outcome = "cancelled" if (root/"cancel.request").exists() else "native-refused"
            else:
                event["model"] = _refresh_observed(policy, profile["profile_anchor"], rows, plan,
                    provenance={"evidence": event["evidence"]}, noise_floor=state["model"]["noise"])
                outcome = "not-started" if event["model"]["admitted"] else "unresolved-current-response"
            event["outcome"] = outcome
            retain(event)
            if outcome != "not-started":
                break
            state["model"] = event["model"]
            current_response, refresh = True, False
            continue
        frozen_prediction = digest({"model": state["model"], "baseline": current})
        proposed, solver_directory = _solve(solver, root, count, state["model"], current, domain, radius)
        n.need(digest({"model": state["model"], "baseline": current}) == frozen_prediction,
               "E46 solver changed frozen predictor operands")
        prediction = (_prediction if policy is None else policy.prediction)(state["model"], current, proposed, domain)
        n.need(encode(prediction) == encode(proposed), "E46 independent prediction audit differs")
        event = {"kind": "attempt", "state_sha256": digest(state), "proposal": proposed,
                 "candidate": None, "t3": None, "profile": None, "result": {"confirmed": False},
                 "next_model": None, "deferred_update_reason": None, "evidence": {}, "transition": None,
                 "cancelled_before_t2": (root/"cancel.request").exists(), "cancelled_before_t3": False,
                 "solver_directory": solver_directory}
        accepted_pair = False
        if event["cancelled_before_t2"]:
            outcome = "cancelled"
        if proposed["admitted"] and outcome != "cancelled":
            raw = _controls(state, proposed, bundle, base)
            candidate = store.observe(raw, "T2")
            event["candidate"] = candidate
            actual = store.checked(candidate, raw, "T2")
            result = (n.step_result if policy is None else policy.step_result)(current, actual, state["model"], proposed)
            event["result"] = result
            refs = [candidate]
            if actual["status"] != "complete":
                outcome = "native-refused"
            elif result["confirmed"] and (root/"cancel.request").exists():
                event["cancelled_before_t3"] = True
                outcome = "cancelled"
            elif result["confirmed"]:
                ref3 = store.observe(raw, "T3", actual["cutoff"])
                refs.append(ref3)
                actual3 = store.checked(ref3, raw, "T3", actual["cutoff"])
                paired = store.profiles(candidate, ref3)
                event["t3"], event["profile"] = ref3, paired
                outcome = _pair_failure(actual, actual3, paired) or "not-started"
                if outcome == "not-started":
                    accepted_pair = True
                    if campaign.closed(actual) and campaign.closed(actual3):
                        event["deferred_update_reason"] = "closed-actual-pair"
                    elif policy is None and not models.secant_resolution(state["center_hex"], raw)["resolved"]:
                        event["deferred_update_reason"] = "unresolved-H-secant"
                    else:
                        event["next_model"] = (models.accepted_update if policy is None else policy.accepted_update)(state["model"], current, actual,
                            state["center_hex"], raw, paired["profile_anchor"])
            event["evidence"] = store.evidence(refs)
        transition = (_transition if policy is None else policy.transition)(radius, proposed, event["result"], domain)
        event["transition"] = transition
        surrogate_stop = proposed["action"] == "stop" and not current_response and policy is None
        if outcome == "not-started" and proposed["action"] == "stop" and not surrogate_stop:
            outcome = proposed["reason"]
        if (outcome == "not-started" and transition["action"] == "stop" and not surrogate_stop
                and event["deferred_update_reason"] is None):
            outcome = transition["reason"]
        event["outcome"] = outcome
        retain(event)
        if outcome != "not-started":
            break
        state["radius_hex"] = transition["radius_hex"]
        if accepted_pair:
            state.update(center_hex=raw, t2=event["candidate"], t3=event["t3"])
            accepted += 1
            current_response = False
            if event["next_model"] is not None:
                state["model"] = event["next_model"]
                refresh = not state["model"]["admitted"]
            else:
                # The retained old predictor remains labeled by its old operands.
                # It is unused until closed-pair confirmation or mandatory refresh.
                refresh = event["deferred_update_reason"] == "unresolved-H-secant"
        elif not current_response:
            refresh = True
        if policy is not None and policy.first_experiment:
            outcome = "first-experiment-complete"
            retain({"kind": "experiment-stop", "state_sha256": digest(state), "reason": outcome})
            break
    final = _summary(state, outcome, accepted, policy)
    write(root/"result.json", final)
    return final


def audit(root: Path, bundle: Record, base: Record, store: Observations,
          *, expected_initial: Record | None = None, prefix: bool = False,
          policy: Policy | None = None) -> Record:
    """Replay committed transitions without dispatch, optionally checking a prefix.

    A prefix verdict authenticates only the committed event chain. Trailing
    observations and solver returns stay unconsumed and cannot advance its last
    accepted state. It grants no resume or complete-process authority.
    """
    n.need(type(prefix) is bool, "E46 prefix mode is not boolean")
    n.need(not any(path.is_symlink() for path in (root, *root.parents))
           and not any((root/name).is_symlink()
                       for name in ("events", "observations", "solver", "confirmation",
                                    "initial.json", "cancel.request", "result.json")),
           "E46 symbolic campaign evidence namespace")
    state = read(root/"initial.json")
    if expected_initial is not None:
        n.need(encode(state) == encode(expected_initial), "E46 authenticated initial model differs")
    _initial(state, store, policy)
    initial_hook = None if policy is None else getattr(policy, "initial_validation", None)
    if initial_hook is not None:
        initial_hook(state, bundle, base, store)
    accepted, outcome = 0, "not-started"
    consumed: set[str] = set()
    consumed_validation: set[str] = set()
    baseline = {"baseline-T2", "baseline-T3"}

    def consume(refs: list[str]) -> None:
        for ref in refs:
            if ref in consumed:
                continue
            n.need(ref in baseline or ref == f"case-{len(consumed-baseline):08d}",
                   "E46 physical observation first-consumption order differs")
            consumed.add(ref)

    consume([state["t2"], state["t3"]])
    confirmation_consumed = False
    event_entries = sorted((root/"events").iterdir())
    uncommitted_events = []
    if prefix:
        uncommitted_events = [path for path in event_entries
                              if path.name.startswith(".tnw-refusal-") and path.name.endswith(".tmp")]
        n.need(all(path.is_file() and not path.is_symlink() for path in uncommitted_events),
               "E46 unsafe uncommitted event publication")
    events = [path for path in event_entries if path not in uncommitted_events]
    refresh_hook = None if policy is None else getattr(policy, "initial_refresh", None)
    selected_refresh = False if refresh_hook is None else refresh_hook(state)
    n.need(type(selected_refresh) is bool, "E47 initial refresh selection differs")
    refresh = not state["model"]["admitted"] or selected_refresh
    response_hook = None if policy is None else getattr(policy, "initial_current_response", None)
    current_response = (state["model"]["kind"] == "observed" if response_hook is None
                        else response_hook(state))
    n.need(type(current_response) is bool, "E47 initial current-response selection differs")
    for index, path in enumerate(events):
        n.need(path.name == f"event-{index:08d}.json" and outcome == "not-started" and not path.is_symlink(),
               "E46 unexpected event or dispatch after stop")
        event = read(path)
        fields = {
            "cancel": {"kind", "state_sha256"},
            "center-stop": {"kind", "state_sha256", "reason"},
            "experiment-stop": {"kind", "state_sha256", "reason"},
            "confirmation": {"kind", "state_sha256", "outcome", "confirmation"},
            "refresh-stop": {"kind", "state_sha256", "reason"},
            "refresh": {"kind", "state_sha256", "refs", "evidence", "model", "outcome"},
            "attempt": {"kind", "state_sha256", "proposal", "candidate", "t3", "profile", "result",
                        "next_model", "deferred_update_reason", "evidence", "transition", "cancelled_before_t2", "cancelled_before_t3", "outcome",
                        "solver_directory"},
        }
        if event.get("kind") == "refresh" and policy is not None and getattr(policy, "validation_plans", False):
            fields["refresh"] = fields["refresh"] | {"validation_plan"}
        n.need(event.get("kind") in fields and set(event) == fields[event["kind"]], "E46 event fields differ")
        n.need(event["state_sha256"] == digest(state), "E46 event accepted state differs")
        current, t3, profile = _checked_pair(store, state)
        kind = event["kind"]
        if kind == "cancel":
            n.need((root/"cancel.request").exists(), "E46 missing cancellation")
            outcome = "cancelled"
            continue
        if kind == "experiment-stop":
            n.need(policy is not None and policy.first_experiment and index > 0
                   and read(events[index - 1])["kind"] == "attempt"
                   and event["reason"] == "first-experiment-complete",
                   "E47 first experiment stop differs")
            outcome = event["reason"]
            continue
        if policy is not None and policy.first_experiment:
            n.need(not any(read(prior)["kind"] == "attempt" for prior in events[:index]),
                   "E47 dispatch after first experiment")
        if kind == "center-stop":
            n.need(event["reason"] == _pair_failure(current, t3, profile), "E46 center refusal differs")
            outcome = event["reason"]
            continue
        n.need(_pair_failure(current, t3, profile) is None, "E46 dispatch after center refusal")
        if kind == "confirmation":
            n.need(campaign.closed(current), "E46 confirmation before seam closure")
            confirmation = None if not campaign.closed(t3) else store.confirmation(state["t2"], state["t3"])
            confirmation_consumed = confirmation is not None
            expected = ("profile-dependent-seam-refused" if confirmation is None else
                        "numerical-orbit-closed" if confirmation["confirmed"] else "forward-confirmation-refused")
            n.need(event["confirmation"] == confirmation and event["outcome"] == expected,
                   "E46 confirmation differs")
            outcome = expected
            continue
        n.need(not campaign.closed(current), "E46 dispatch after seam closure")
        domain = _domain(state["center_hex"], bundle, base)
        if kind in ("refresh", "refresh-stop"):
            n.need(refresh, "E46 untriggered response refresh")
            refusal = None if policy is None else policy.refresh_refusal(state["model"])
            plan = (_refresh_plan(state, domain, policy) if refusal is None else
                    {"admitted": False, "reason": refusal})
            if kind == "refresh-stop":
                n.need((refusal is not None and event["reason"] == refusal)
                       or (refusal is None and not plan["admitted"] and event["reason"] == plan["reason"]),
                       "E46 refresh stop differs")
                outcome = event["reason"]
                continue
            n.need(refusal is None, "response refresh before targeted model validation")
            expected_validation = _validation_plan(root, index, plan, publish=False)
            n.need(event.get("validation_plan") == expected_validation, "E47 refreshed validation plan differs")
            if expected_validation is not None:
                consumed_validation.add(expected_validation["path"])
            refs = event["refs"]
            n.need(plan["admitted"] and refs and refs[0] == state["t2"] and len(refs) <= len(plan["trials"]),
                   "E46 refreshed baseline/plan differs")
            consume(refs)
            rows = [current]
            for ref, probe in zip(refs[1:], plan["trials"][1:], strict=False):
                rows.append(store.checked(ref, n.words(probe.controls(state["center_hex"])), "T2"))
                n.need(rows[-1]["status"] == "complete" or len(rows) == len(refs), "E46 refresh after refusal")
            n.need(event["evidence"] == store.evidence(refs), "E46 refreshed evidence differs")
            if len(rows) != len(plan["trials"]) or any(row["status"] != "complete" for row in rows):
                expected = "cancelled" if (root/"cancel.request").exists() else "native-refused"
                n.need(event["model"] is None, "E46 fabricated refreshed model")
            else:
                actual_model = _refresh_observed(policy, profile["profile_anchor"], rows, plan,
                    provenance={"evidence": event["evidence"]}, spectra=event["model"]["spectra"],
                    noise_floor=state["model"]["noise"])
                n.need(encode(actual_model) == encode(event["model"]), "E46 observed response differs")
                expected = "not-started" if actual_model["admitted"] else "unresolved-current-response"
                state["model"] = actual_model
                current_response, refresh = True, False
            n.need(event["outcome"] == expected, "E46 response outcome differs")
            outcome = expected
            continue
        n.need(kind == "attempt" and not refresh, "E46 proposal before required refresh")
        _solver_returns(root, event["solver_directory"], index, event["proposal"])
        n.need(type(event["cancelled_before_t2"]) is type(event["cancelled_before_t3"]) is bool,
               "E46 cancellation flags differ")
        if event["cancelled_before_t2"] or event["cancelled_before_t3"]:
            n.need(event["t3"] is event["profile"] is event["next_model"] is None,
                   "E46 T3 evidence after cancellation")
        proposal = (_prediction if policy is None else policy.prediction)(state["model"], current, event["proposal"], domain)
        n.need(encode(proposal) == encode(event["proposal"]), "E46 frozen prediction differs")
        result: Record = {"confirmed": False}
        refs = []
        next_model = None
        deferred_update_reason = None
        accepted_pair = False
        expected = "not-started"
        if event["cancelled_before_t2"]:
            n.need((root/"cancel.request").exists() and event["candidate"] is None,
                   "E46 missing pre-T2 cancellation")
            expected = "cancelled"
        if proposal["admitted"] and not event["cancelled_before_t2"]:
            raw = _controls(state, proposal, bundle, base)
            refs.append(event["candidate"])
            actual = store.checked(event["candidate"], raw, "T2")
            result = (n.step_result if policy is None else policy.step_result)(current, actual, state["model"], proposal)
            if actual["status"] != "complete":
                expected = "native-refused"
            elif result["confirmed"] and event["cancelled_before_t3"]:
                n.need((root/"cancel.request").exists() and event["t3"] is None,
                       "E46 missing pre-T3 cancellation")
                expected = "cancelled"
            elif result["confirmed"]:
                n.need(event["t3"] is not None, "E46 accepted T2 missing T3")
                refs.append(event["t3"])
                actual3 = store.checked(event["t3"], raw, "T3", actual["cutoff"])
                paired = store.profiles(event["candidate"], event["t3"])
                n.need(encode(paired) == encode(event["profile"]), "E46 profile audit differs")
                expected = _pair_failure(actual, actual3, paired) or "not-started"
                if expected == "not-started":
                    accepted_pair = True
                    if campaign.closed(actual) and campaign.closed(actual3):
                        deferred_update_reason = "closed-actual-pair"
                    elif policy is None and not models.secant_resolution(state["center_hex"], raw)["resolved"]:
                        deferred_update_reason = "unresolved-H-secant"
                    else:
                        next_model = (models.accepted_update if policy is None else policy.accepted_update)(state["model"], current, actual,
                            state["center_hex"], raw, paired["profile_anchor"], spectra=event["next_model"]["spectra"])
        consume(refs)
        n.need(event["evidence"] == store.evidence(refs) and encode(event["result"]) == encode(result)
               and encode(event["next_model"]) == encode(next_model)
               and event["deferred_update_reason"] == deferred_update_reason, "E46 actual decision/model differs")
        if not proposal["admitted"]:
            n.need(event["candidate"] is None, "E46 dispatch after declined prediction")
        if not result["confirmed"]:
            n.need(event["t3"] is None and event["profile"] is None, "E46 T3 after rejected T2")
        transition = (_transition if policy is None else policy.transition)(float.fromhex(state["radius_hex"]), proposal, result, domain)
        n.need(encode(transition) == encode(event["transition"]), "E46 radius transition differs")
        surrogate_stop = proposal["action"] == "stop" and not current_response and policy is None
        if expected == "not-started" and proposal["action"] == "stop" and not surrogate_stop:
            expected = proposal["reason"]
        if (expected == "not-started" and transition["action"] == "stop" and not surrogate_stop
                and deferred_update_reason is None):
            expected = transition["reason"]
        n.need(event["outcome"] == expected, "E46 attempt outcome differs")
        outcome = expected
        if outcome == "not-started":
            state["radius_hex"] = transition["radius_hex"]
            if accepted_pair:
                state.update(center_hex=raw, t2=event["candidate"], t3=event["t3"])
                accepted += 1
                current_response = False
                if next_model is not None:
                    state["model"] = next_model
                    refresh = not next_model["admitted"]
                else:
                    refresh = deferred_update_reason == "unresolved-H-secant"
            elif not current_response:
                refresh = True
    validation_root = root / "validation-plans"
    if validation_root.exists():
        n.need(not validation_root.is_symlink() and all(path.is_file() and not path.is_symlink()
            for path in validation_root.iterdir()), "E47 symbolic validation plan evidence")
        if not prefix:
            n.need({str(path.relative_to(root)) for path in validation_root.iterdir()} == consumed_validation,
                   "E47 unconsumed validation plans")
    references = store.references()
    n.need(type(references) is set and all(type(ref) is str for ref in references),
           "E46 invalid observation reference inventory")
    if prefix:
        n.need(consumed-baseline <= references-baseline,
               "E46 missing committed physical observation")
        solver_root = root/"solver"
        expected_solver_dirs = {read(path)["solver_directory"].split('/')[-1] for path in events
                                if read(path)["kind"] == "attempt"}
        n.need(not solver_root.is_symlink() and (not solver_root.exists() or solver_root.is_dir()),
               "E46 unsafe solver inventory")
        solver_entries = {path.name for path in solver_root.iterdir()} if solver_root.exists() else set()
        n.need(expected_solver_dirs <= solver_entries, "E46 missing committed solver evidence")
        return {"schema": "ariadna-e46-progress-v1" if policy is None else "ariadna-e47-progress-v1",
                "prefix_valid": True, "complete": False,
                "committed_events": len(events), "last_state": state,
                "last_state_sha256": digest(state), "summary": _summary(state, outcome, accepted, policy),
                "unconsumed_observations": sorted(references-consumed-baseline),
                "unconsumed_solver_directories": sorted(solver_entries-expected_solver_dirs),
                "uncommitted_event_files": [path.name for path in uncommitted_events],
                "unconsumed_confirmation": not confirmation_consumed
                    and ((root/"confirmation").exists() or (root/"confirmation").is_symlink()),
                "physical_validation": False, "resume_authorized": False}
    n.need(references-baseline == consumed-baseline,
           "E46 unconsumed or missing physical observation")
    confirmation_root = root/"confirmation"
    n.need(confirmation_consumed or not (confirmation_root.exists() or confirmation_root.is_symlink()),
           "E46 unconsumed confirmation evidence")
    final = _summary(state, outcome, accepted, policy)
    expected_solver_dirs = {read(path)["solver_directory"].split('/')[-1] for path in events
                            if read(path)["kind"] == "attempt"}
    solver_root = root/"solver"
    n.need((not expected_solver_dirs and not solver_root.exists()) or
           solver_root.is_dir() and not solver_root.is_symlink()
           and {path.name for path in solver_root.iterdir()} == expected_solver_dirs,
           "E46 solver attempt without retained event")
    n.need(outcome != "not-started" and encode(final) == encode(read(root/"result.json")),
           "E46 final decision differs or incomplete event ledger")
    return final
