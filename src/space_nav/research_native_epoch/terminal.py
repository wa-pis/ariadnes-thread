"""Post-gate saved-native-tail diagnostics; no scientific endpoint is changed."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any, TYPE_CHECKING

from .capture import EpochCaptureError, _error, _json_copy, _scalar, _snapshot, _type_name

if TYPE_CHECKING:
    from .capture import CaptureSession, EpochCheck, JsonData

SCHEMA = "ariadna-native-terminal-capsule-v1"
_BUILDER_SOURCE = "src/space_nav/trajectory.py"


def _digest(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _exact_components(snapshot: JsonData) -> tuple[int, float]:
    if snapshot["status"] != "exact":
        raise EpochCaptureError("native terminal replay requires exact scalar snapshots")
    return snapshot["full_periods"], float.fromhex(snapshot["seconds_into_period_hex"])


def replay_native(
    scheduled: float, predecessor: Any, *, protected: Sequence[Any] = (),
) -> tuple[JsonData, Any]:
    """Exercise a fresh native clone, never a saved key; return data and clone.

    Component subtraction constructs the source-modeled internal interval.
    Its native projection and bound in-place operation are observations of
    fresh objects, not observations of the integrator's internal operands.
    """
    if type(scheduled) is not float or not math.isfinite(scheduled):
        raise EpochCaptureError("native terminal replay requires a finite binary64 scheduled word")
    native_type = type(predecessor)
    before = _snapshot(predecessor)
    periods, seconds = _exact_components(before)
    scheduled_native = native_type(scheduled)
    scheduled_snapshot = _snapshot(scheduled_native)
    scheduled_periods, scheduled_seconds = _exact_components(scheduled_snapshot)
    difference = native_type(scheduled_periods - periods, scheduled_seconds - seconds)
    difference_snapshot = _snapshot(difference)
    scalar = difference.to_float()
    if type(scalar) is not float or not math.isfinite(scalar):
        raise EpochCaptureError("native terminal replay produced an invalid scalar step")
    step_time = native_type(scalar)
    step_snapshot = _snapshot(step_time)
    clone = native_type(periods, seconds)
    if (clone is predecessor or clone is scheduled_native or clone is difference or clone is step_time
            or any(clone is key for key in protected)):
        raise EpochCaptureError("native terminal replay did not construct a fresh clone")
    clone_before = _snapshot(clone)
    returned = clone.__iadd__(scalar)
    replay = {
        "kind": "fresh-clone-bound-inplace",
        "subtraction_kind": "component-constructed-internal-model",
        "scheduled": scheduled_snapshot, "subtraction": difference_snapshot,
        "scalar_step": _scalar(scalar), "step_time": step_snapshot,
        "clone_before": clone_before, "returned": _scalar(returned),
        "returned_native": _snapshot(returned) if type(returned) is native_type else None,
        "return_is_clone": _scalar(returned is clone), "clone_after": _snapshot(clone),
        "saved_predecessor_after": _snapshot(predecessor),
    }
    return replay, clone


def _row_words(row: Any) -> list[str]:
    flatten = getattr(row, "reshape", None)
    values = tuple(flatten(-1) if callable(flatten) else row)
    if len(values) != 7:
        raise EpochCaptureError("terminal history requires seven local SI state/mass components")
    result = []
    for value in values:
        if isinstance(value, bool):
            raise EpochCaptureError("terminal history cannot contain boolean state components")
        number = float(value)
        if not math.isfinite(number):
            raise EpochCaptureError("terminal history requires finite local SI state/mass components")
        result.append(number.hex())
    return result


def _ssb_words(local: list[str], origin: list[str] | None) -> list[str]:
    if origin is None:
        return list(local)
    values = [float.fromhex(word) for word in local]
    for index in range(3):
        values[index] += float.fromhex(origin[index])
    if not all(math.isfinite(value) for value in values):
        raise EpochCaptureError("terminal history origin restoration is nonfinite")
    return [value.hex() for value in values]


class TerminalCapture:
    """Keep staged references inert until a sealed original end witness exists."""

    def __init__(self, session: CaptureSession) -> None:
        self.session = session
        self.pending: dict[int, dict[str, Any]] = {}
        self.capsules: list[JsonData] = []
        self._capsules_by_arc: dict[int, JsonData] = {}
        self.errors: list[JsonData] = []
        self.consumed: set[int] = set()

    def admit_arc(self) -> None:
        if self.pending:
            fault = EpochCaptureError("terminal capture cannot enter another arc before the prior end witness is sealed")
            self._fail("arc-before-seal", fault, stop=True)
            raise fault

    def _entry(self) -> dict[str, Any]:
        self.session._require_active()
        scope = self.session._scope
        if scope is None:
            raise EpochCaptureError("terminal staging requires an authenticated arc scope")
        ordinal = scope["arc_ordinal"]
        if ordinal in self.consumed:
            raise EpochCaptureError("terminal staging already sealed this arc")
        return self.pending.setdefault(ordinal, {})

    def _fail(self, stage: str, fault: BaseException, *, stop: bool) -> None:
        ordinal = None if self.session._scope is None else self.session._scope["arc_ordinal"]
        failure = {"arc_ordinal": ordinal, "stage": stage, **_error(fault)}
        self.errors.append(failure)
        if stop:
            self.session._capture_errors.append({"stage": "terminal", **failure})
            self.session._stopped = True

    def constructor(self, settings: Mapping[str, object], integrator: Any) -> None:
        try:
            entry = self._entry()
            if "constructor" in entry:
                raise EpochCaptureError("terminal constructor argument was staged more than once")
            original = _json_copy(dict(settings))
            if original.get("assess_termination_on_minor_steps") is not False:
                raise EpochCaptureError("terminal capture requires the literal false minor-step builder argument")
            builder = Path(__file__).resolve().parents[1] / "trajectory.py"
            entry["constructor"] = {
                "origin": "source-pinned-builder-argument", "native_readback": "unavailable",
                "builder_source": _BUILDER_SOURCE, "builder_sha256": sha256(builder.read_bytes()).hexdigest(),
                "settings": original, "assess_termination_on_minor_steps": _scalar(False),
            }
            entry["integrator"] = integrator
        except BaseException as fault:
            self._fail("constructor", fault, stop=True)
            raise

    def settings(self, coupled: Any, integrator: Any, *, phase: str) -> None:
        try:
            entry = self._entry()
            if phase not in ("before", "after") or phase in entry:
                raise EpochCaptureError("terminal settings phase must be unique before/after")
            if "constructor" not in entry:
                raise EpochCaptureError("terminal settings lack a source-pinned constructor receipt")
            if integrator is not entry["integrator"]:
                raise EpochCaptureError("terminal settings integrator differs from the returned builder object")
            processing = coupled.processing_settings
            steps = processing.results_save_frequency_in_steps
            seconds = processing.results_save_frequency_in_seconds
            receipt = {
                "coupled_type": _type_name(coupled), "processing_type": _type_name(processing),
                "integrator_type": _type_name(integrator),
                "results_save_frequency_in_steps": _scalar(steps),
                "results_save_frequency_in_seconds": _scalar(seconds),
                "constructor": {**deepcopy(entry["constructor"]), "integrator_matches_argument": _scalar(True)},
            }
            entry[phase] = receipt
            if type(steps) is not int or steps != 1:
                raise EpochCaptureError("terminal capture requires literal integer save frequency one")
            if type(seconds) is not float or not math.isnan(seconds):
                raise EpochCaptureError("terminal capture requires typed NaN seconds-based saving disablement")
            if phase == "after" and receipt != entry.get("before"):
                raise EpochCaptureError("terminal processing settings changed during native dispatch")
        except BaseException as fault:
            self._fail(f"settings:{phase}", fault, stop=phase != "after")
            if phase != "after" or isinstance(fault, (KeyboardInterrupt, SystemExit)):
                if isinstance(fault, (KeyboardInterrupt, SystemExit)):
                    self.session._stopped = True
                raise

    def history(self, native_times: Sequence[Any], native_history: Mapping[Any, Any], *, backward: bool) -> None:
        try:
            entry = self._entry()
            if "history" in entry:
                raise EpochCaptureError("terminal history was staged more than once")
            # Keep actual key/row references only. No native scalar extraction,
            # comparison, clone, key hashing, or replay occurs before the gate.
            entries = tuple(native_history.items())
            by_identity = {id(key): (key, row) for key, row in entries}
            rows = tuple(by_identity[id(key)][1] for key in native_times)
            entry["history"] = {
                "times": native_times, "mapping": native_history, "keys": tuple(native_times),
                "rows": rows, "mapping_entries": entries, "backward": backward,
            }
        except BaseException as fault:
            # A staging fault is deferred so the original start/guard/end gate
            # remains the first scientific decision.
            self._fail("history", fault, stop=False)
            if isinstance(fault, (KeyboardInterrupt, SystemExit)):
                self.session._stopped = True
                raise

    def evidence(self) -> JsonData:
        return {
            "status": ("capture-incomplete" if self.errors or self.pending else
                       "complete" if self.capsules else "armed"),
            "capsules": deepcopy(self.capsules), "pending": sorted(self.pending),
            "capture_errors": deepcopy(self.errors),
        }

    def sealed_arc(self, ordinal: int) -> list[JsonData]:
        """Copy the one published capsule summary without scanning old arcs."""
        receipt = self._capsules_by_arc.get(ordinal)
        return [] if receipt is None else [deepcopy(receipt)]

    def _saved(self, staged: dict[str, Any], check: EpochCheck) -> JsonData:
        keys, rows = staged["keys"], staged["rows"]
        if len(keys) < 2 or len(keys) != len(staged["times"]) or len(keys) != len(staged["mapping"]):
            raise EpochCaptureError("terminal history requires at least two unambiguous adjacent actual keys")
        if any(left is not right for left, right in zip(keys, staged["times"], strict=True)):
            raise EpochCaptureError("terminal native key sequence changed after staging")
        current = tuple(staged["mapping"].items())
        if len(current) != len(staged["mapping_entries"]) or any(
            old_key is not new_key or old_row is not new_row
            for (old_key, old_row), (new_key, new_row) in zip(staged["mapping_entries"], current, strict=True)
        ):
            raise EpochCaptureError("terminal native mapping references changed after staging")
        if keys[-1] is not check.operands["actual"]:
            raise EpochCaptureError("terminal saved key is not the original end gate operand")
        backward = staged["backward"]
        if type(backward) is not bool:
            raise EpochCaptureError("terminal history direction must be a literal boolean")
        for left, right in zip(keys, keys[1:]):
            ordered = right < left if backward else left < right
            if ordered is not True:
                raise EpochCaptureError("terminal native history is not strictly ordered in integration direction")
        local_rows: list[JsonData] = []
        ssb_rows: list[JsonData] = []
        tails: list[JsonData] = []
        origin = check.scope["origin"]
        for ordinal, (key, row) in enumerate(zip(keys, rows, strict=True)):
            projected = key.to_float()
            if type(projected) is not float or not math.isfinite(projected):
                raise EpochCaptureError("terminal native key projection must be finite binary64")
            local = _row_words(row)
            ssb = _ssb_words(local, origin)
            local_rows.append({"epoch_tdb_s_hex": projected.hex(), "local_si_hex": local})
            ssb_rows.append({"epoch_tdb_s_hex": projected.hex(), "vehicle": ssb})
            if ordinal >= len(keys) - 2:
                tails.append({"ordinal": ordinal, "native": _snapshot(key), "projected": _scalar(projected),
                              "local_si_hex": local, "ssb_si_hex": ssb})
        return {
            "count": len(keys), "direction": -1 if backward else 1, "order": "integration-native",
            "ordinals": [len(keys) - 2, len(keys) - 1], "adjacent": True,
            "terminal_is_epoch_actual": _scalar(True), "predecessor": tails[0], "terminal": tails[1],
            "ordered_local_rows": local_rows, "ordered_local_rows_sha256": _digest(local_rows),
            "ordered_ssb_rows_sha256": _digest(ssb_rows),
        }

    def finalize(self, check: EpochCheck, epoch: JsonData, epoch_receipt: JsonData) -> None:
        ordinal = check.scope["arc_ordinal"]
        failures: list[JsonData] = []
        entry = self.pending.get(ordinal, {})
        capsule: JsonData = {
            "schema": SCHEMA, "identity": deepcopy(self.session._identity), "clock": deepcopy(self.session._clock),
            "scope": deepcopy(check.scope), "ordinal": ordinal,
            "epoch_witness": {key: deepcopy(epoch_receipt[key]) for key in ("ordinal", "path", "sha256", "verdict")},
            "settings": {"before": entry.get("before"), "after": entry.get("after")},
            "saved": None, "replay": None,
            "bridge": {"status": "unqualified-saved-predecessor", "qualification": None},
        }
        capsule["epoch_witness"]["original_error"] = deepcopy(epoch["original_error"])
        if ordinal in self.consumed:
            raise EpochCaptureError("terminal capsule ordinal was already consumed")
        self.consumed.add(ordinal)
        try:
            if epoch_receipt["sha256"] is None or epoch["capture"]["status"] != "complete":
                raise EpochCaptureError("terminal capture requires a sealed complete original end witness")
            if any(failure["arc_ordinal"] == ordinal for failure in self.errors):
                raise EpochCaptureError("terminal staging was incomplete")
            if any(entry.get(phase) is None for phase in ("before", "after")):
                raise EpochCaptureError("terminal capture lacks both actual settings receipts")
            capsule["saved"] = self._saved(entry["history"], check)
            replay, _ = replay_native(check.scheduled, entry["history"]["keys"][-2],
                                      protected=entry["history"]["keys"])
            replay["saved_terminal_after"] = _snapshot(entry["history"]["keys"][-1])
            capsule["replay"] = replay
            for label, snapshot in [
                ("saved:predecessor", capsule["saved"]["predecessor"]["native"]),
                ("saved:terminal", capsule["saved"]["terminal"]["native"]),
                *((f"replay:{key}", value) for key, value in replay.items()
                  if type(value) is dict and ("roundtrip" in value or value.get("status") == "unavailable")),
            ]:
                if snapshot["status"] != "exact":
                    failures.append({"stage": label, **snapshot["error"]})
            if replay["saved_predecessor_after"] != capsule["saved"]["predecessor"]["native"]:
                raise EpochCaptureError("terminal native replay changed the saved predecessor")
            if replay["saved_terminal_after"] != capsule["saved"]["terminal"]["native"]:
                raise EpochCaptureError("terminal native replay changed the saved terminal key")
            if replay["scheduled"] != epoch["operands"]["expected"]:
                raise EpochCaptureError("terminal replay scheduled constructor differs from the original end witness")
        except BaseException as fault:
            failures.append({"stage": "terminal", **_error(fault)})
            interrupted = fault if isinstance(fault, (KeyboardInterrupt, SystemExit)) else None
        else:
            interrupted = None
        capsule["capture"] = {"status": "incomplete" if failures else "complete", "errors": failures}
        path = self.session.directory / f"terminal-capsule-{ordinal:08d}.json"
        receipt: JsonData = {"ordinal": ordinal, "path": path.name, "sha256": None,
                             "capture_status": capsule["capture"]["status"], "epoch_ordinal": check.ordinal}
        self.capsules.append(receipt)
        self._capsules_by_arc[ordinal] = receipt
        try:
            raw = (json.dumps(capsule, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
            self.session._writer(path, raw)
            if path.is_symlink() or path.read_bytes() != raw:
                raise EpochCaptureError("terminal writer did not preserve the exact capsule bytes")
            receipt["sha256"] = sha256(raw).hexdigest()
        except BaseException as fault:
            failures.append({"stage": "terminal-publication", **_error(fault)})
            receipt["capture_status"] = "incomplete"
            if isinstance(fault, (KeyboardInterrupt, SystemExit)):
                interrupted = fault
        self.pending.pop(ordinal, None)
        if failures:
            for failure in failures:
                failure = {"arc_ordinal": ordinal, **failure}
                self.errors.append(failure)
                self.session._capture_errors.append({"stage": "terminal", **failure})
            self.session._stopped = True
            if interrupted is not None:
                raise interrupted
            raise EpochCaptureError("native terminal capture incomplete; no further native work is permitted")


def stage_terminal_constructor_argument(settings: Mapping[str, object], integrator: Any) -> None:
    """Delegate the optional constructor receipt without importing native code."""
    from .capture import stage_terminal_constructor_argument as stage

    stage(settings, integrator)


def stage_terminal_settings(coupled: Any, integrator: Any, *, phase: str = "before") -> None:
    """Delegate optional actual processing-settings capture."""
    from .capture import stage_terminal_settings as stage

    stage(coupled, integrator, phase=phase)


def stage_terminal_history(
    native_times: Sequence[Any], native_history: Mapping[Any, Any], *, backward: bool = False,
) -> None:
    """Delegate inert actual history-reference staging."""
    from .capture import stage_terminal_history as stage

    stage(native_times, native_history, backward=backward)
