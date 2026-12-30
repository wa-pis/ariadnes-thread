"""Opt-in native Time operand capture; scientific epoch gates stay authoritative."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar, Token
from copy import deepcopy
from hashlib import file_digest, sha256
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from threading import get_ident
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .terminal import TerminalCapture

from ..research_departure_grid.time import clock_qualification

SCHEMA = "ariadna-native-epoch-check-v1"
_BINDING = "lib/python3.12/site-packages/tudatpy/astro/time_representation/expose_time_representation.cpp"
_BINDING_SHA256 = "a70324509ecaec7359de2db3b9c888859a5230ee6aa0fb7c2b54495abb5287a3"
_ACTIVE: ContextVar[CaptureSession | None] = ContextVar("native_epoch_capture", default=None)
type JsonData = dict[str, Any]
type Writer = Callable[[Path, bytes], None]
type Qualifier = Callable[[], Mapping[str, object]]


class EpochCaptureError(RuntimeError):
    """The diagnostic cannot establish or preserve its exact native operands."""


def _type_name(value: object) -> str:
    cls = type(value)
    return f"{cls.__module__}.{cls.__qualname__}"


def _error(error: BaseException) -> dict[str, str]:
    return {"type": _type_name(error), "message": str(error)}


def _json_copy(value: object) -> Any:
    def validate(item: object) -> None:
        if item is None or type(item) in (str, bool, int):
            return
        if type(item) is float and math.isfinite(item):
            return
        if type(item) is list:
            for child in item:
                validate(child)
            return
        if type(item) is dict and all(type(key) is str for key in item):
            for child in item.values():
                validate(child)
            return
        raise EpochCaptureError("capture identity and metadata require finite JSON scalars and string keys")

    validate(value)
    return json.loads(json.dumps(value, sort_keys=True, allow_nan=False))


def _word(value: object) -> str:
    if type(value) is not str:
        raise EpochCaptureError("scope epoch/state requires a canonical binary64 hex word")
    number = float.fromhex(value)
    if not math.isfinite(number) or number.hex() != value:
        raise EpochCaptureError("scope epoch/state requires a finite canonical binary64 hex word")
    return value


def _words(values: Sequence[str], size: int) -> list[str]:
    if isinstance(values, (str, bytes)) or len(values) != size:
        raise EpochCaptureError(f"scope requires {size} binary64 words")
    return [_word(value) for value in values]


def _scalar(value: Any) -> JsonData:
    """Describe an untyped native result without coercing its original type."""
    kind = _type_name(value)
    if type(value) is float:
        if math.isfinite(value):
            return {"type": kind, "status": "finite", "hex": value.hex()}
        label = "nan" if math.isnan(value) else ("+inf" if value > 0 else "-inf")
        return {"type": kind, "status": "nonfinite", "value": label}
    if type(value) in (bool, int, str, type(None)):
        return {"type": kind, "status": "value", "value": value}
    return {"type": kind, "status": "unsupported"}


def qualified_clock() -> Mapping[str, object]:
    """Verify the pinned binary64 clock and its scalar serialization binding."""
    result = dict(clock_qualification())
    with (Path(sys.prefix) / _BINDING).open("rb") as source:
        observed = file_digest(source, "sha256").hexdigest()
    if observed != _BINDING_SHA256:
        raise EpochCaptureError("unqualified native Time scalar serialization binding")
    result["binding_source_sha256"] = observed
    return result


def _publish(path: Path, raw: bytes) -> None:
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".native-epoch-", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path, follow_symlinks=False)
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                # A temporary file never constitutes the published witness.
                pass


def _owner() -> tuple[int, object]:
    import asyncio

    try:
        task = asyncio.current_task()
    except RuntimeError:
        task = None
    return get_ident(), task


def _snapshot(original: Any) -> JsonData:
    state: list[JsonData] | None = None
    try:
        raw = original.__getstate__()
        if type(raw) is not tuple or len(raw) != 2:
            raise EpochCaptureError("native Time state must be a two-component tuple")
        state = [_scalar(value) for value in raw]
        hours, remainder = raw
        if type(hours) is not int or not -(2**31) <= hours < 2**31:
            raise EpochCaptureError("native Time full periods must be a signed 32-bit integer")
        if type(remainder) is not float or not math.isfinite(remainder) or not 0 <= remainder < 3600:
            raise EpochCaptureError("native Time remainder must be finite normalized binary64 seconds")
        reconstructed = type(original)(hours, remainder)
        equal = reconstructed == original
        if equal is not True:
            raise EpochCaptureError("native Time scalar round trip is not exactly equal")
        difference = reconstructed - original
        zero_equal = difference == type(original)(0.0)
        if zero_equal is not True:
            raise EpochCaptureError("native Time scalar round trip has a nonzero native difference")
        projected = difference.to_float()
        if type(projected) is not float or not math.isfinite(projected) or projected != 0.0:
            raise EpochCaptureError("native Time scalar round trip has an invalid zero projection")
        return {
            "type": _type_name(original), "status": "exact",
            "full_periods": hours, "seconds_into_period_hex": remainder.hex(),
            "roundtrip": {"equal": _scalar(equal), "zero_native_equal": _scalar(zero_equal),
                          "zero_projected": _scalar(projected)},
        }
    except Exception as fault:
        # Component extraction/proof crosses the untyped native boundary.
        return {"type": _type_name(original), "status": "unavailable",
                "state": state, "error": _error(fault)}


class CaptureSession:
    """Collect scoped immutable boundary witnesses outside the repository.

    Identity is authenticated by the calling entry. The default qualifier
    checks installed bytes without importing TudatPy or loading kernels.
    """

    def __init__(
        self, directory: Path, identity: Mapping[str, object], *,
        qualifier: Qualifier = qualified_clock, writer: Writer | None = None,
        terminal: bool = False,
    ) -> None:
        self.directory = directory.resolve(strict=True)
        repository = Path(__file__).resolve().parents[3]
        if not self.directory.is_dir() or self.directory.is_relative_to(repository):
            raise EpochCaptureError("native epoch sidecars require a directory outside the checkout")
        if not isinstance(identity, Mapping) or not identity:
            raise EpochCaptureError("native epoch capture requires an explicit identity")
        self._identity: JsonData = _json_copy(dict(identity))
        self._qualifier = qualifier
        self._writer = _publish if writer is None else writer
        self._clock: JsonData | None = None
        self._scope: JsonData | None = None
        self._boundary: str | None = None
        self._checks: list[JsonData] = []
        self._checks_by_arc: dict[int, list[JsonData]] = {}
        self._capture_errors: list[JsonData] = []
        self._first_failure: JsonData | None = None
        self._token: Token[CaptureSession | None] | None = None
        self._owner_id: tuple[int, object] | None = None
        self._arc_ordinal = 0
        self._entered = False
        self._stopped = False
        if type(terminal) is not bool:
            raise EpochCaptureError("terminal capture option requires a literal boolean")
        self._terminal: TerminalCapture | None = None
        if terminal:
            from .terminal import TerminalCapture

            self._terminal = TerminalCapture(self)

    def __enter__(self) -> CaptureSession:
        if self._entered or self._stopped or _ACTIVE.get() is not None:
            raise EpochCaptureError("native epoch capture sessions cannot be reused or nested")
        try:
            self._clock = _json_copy(dict(self._qualifier()))
            if any(type(self._clock.get(key)) is not int or self._clock.get(key) != expected for key, expected in (
                ("long_double_mantissa_bits", 53), ("long_double_max_exponent", 1024), ("period_s", 3600),
            )):
                raise EpochCaptureError("native epoch capture requires the qualified 53-bit clock")
        except Exception as fault:
            self._capture_errors.append({"stage": "qualification", **_error(fault)})
            self._stopped = True
            raise EpochCaptureError("native epoch capture clock qualification failed") from fault
        self._owner_id = _owner()
        self._entered = True
        self._token = _ACTIVE.set(self)
        return self

    def __exit__(self, kind: Any, error: Any, traceback: Any) -> bool:
        if self._token is not None:
            _ACTIVE.reset(self._token)
            self._token = None
        return False

    def _require_active(self) -> None:
        if _ACTIVE.get() is not self or self._owner_id != _owner():
            raise EpochCaptureError("native epoch capture belongs to another execution context")
        if self._stopped:
            raise EpochCaptureError("native epoch capture already stopped at its first failure")

    @contextmanager
    def bind_arc(
        self, name: str, *, incoming: Sequence[str], origin: Sequence[str] | None,
        metadata: Mapping[str, object] | None = None,
    ) -> Iterator[None]:
        """Bind actual incoming SI state/mass and constant SSB origin to checks."""
        self._require_active()
        try:
            if self._terminal is not None:
                self._terminal.admit_arc()
            if type(name) is not str or not name:
                raise EpochCaptureError("native epoch capture requires an arc name")
            details: JsonData = {} if metadata is None else _json_copy(dict(metadata))
            for key in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex"):
                if key not in details:
                    raise EpochCaptureError("native epoch capture requires both scheduled arc epochs")
                _word(details[key])
            scope = {
                "arc": name, "arc_ordinal": self._arc_ordinal,
                "incoming": _words(incoming, 7), "origin": None if origin is None else _words(origin, 3),
                "metadata": details,
            }
        except Exception as fault:
            self._capture_errors.append({"stage": "scope", **_error(fault)})
            self._stopped = True
            raise
        self._arc_ordinal += 1
        previous = self._scope
        self._scope = scope
        try:
            yield
        finally:
            self._scope = previous

    @contextmanager
    def bind_boundary(self, role: str) -> Iterator[None]:
        """Override start/end inference for one explicitly scoped call."""
        self._require_active()
        if role not in ("start", "end"):
            raise EpochCaptureError("native epoch boundary role must be start or end")
        previous = self._boundary
        self._boundary = role
        try:
            yield
        finally:
            self._boundary = previous

    def evidence(self) -> JsonData:
        """Return current custody data without writing another artifact."""
        result = {
            "status": ("capture-incomplete" if self._capture_errors else
                       "captured" if self._first_failure is not None else "armed"),
            "identity": self._identity, "clock": self._clock, "checks": self._checks,
            "first_failure": self._first_failure, "capture_errors": self._capture_errors,
        }
        if self._terminal is not None:
            result["terminal"] = self._terminal.evidence()
        return deepcopy(result)

    def sealed_arc(self, ordinal: int) -> JsonData:
        """Copy only one reached arc's receipt summaries, without reading files.

        Publication updates these indexed receipts at the original boundary.
        A null digest or incomplete receipt remains visible; callers must
        authenticate the referenced bytes before admitting another dispatch.
        This view does not certify the arc, and never copies prior ledgers.
        """
        if type(ordinal) is not int or not 0 <= ordinal < self._arc_ordinal:
            raise EpochCaptureError("sealed arc ordinal is not a reached capture scope")
        capsules = [] if self._terminal is None else self._terminal.sealed_arc(ordinal)
        return {"arc_ordinal": ordinal, "checks": deepcopy(self._checks_by_arc.get(ordinal, [])),
                "terminal": {"capsules": capsules}}

    def finish(self) -> JsonData:
        """Return evidence without publishing a summary."""
        return self.evidence()

    def _begin(self, kind: str, scheduled: float, actual: Any, boundary: str | None) -> EpochCheck:
        self._require_active()
        if self._scope is None:
            self._stopped = True
            fault = EpochCaptureError("native epoch check has no authenticated arc scope")
            self._capture_errors.append({"stage": "scope", **_error(fault)})
            raise fault
        role = boundary or self._boundary
        if role is None and type(scheduled) is float:
            metadata = self._scope["metadata"]
            matches = [name for name, key in (
                ("start", "start_epoch_tdb_s_hex"), ("end", "end_epoch_tdb_s_hex"),
            ) if scheduled.hex() == metadata[key]]
            role = matches[0] if len(matches) == 1 else "unspecified"
        scope = {**deepcopy(self._scope), "boundary": role or "unspecified"}
        return EpochCheck(self, len(self._checks), kind, scheduled, actual, scope)

    def _record(self, check: EpochCheck, original: BaseException | None) -> None:
        if original is not None and self._first_failure is None:
            self._first_failure = {
                "ordinal": check.ordinal, "kind": check.kind, "verdict": check.verdict,
                "original_error": _error(original),
            }
        failures: list[JsonData] = []
        operands: JsonData = {}
        for name, value in check.operands.items():
            snapshot = None if value is _MISSING else _snapshot(value)
            operands[name] = snapshot
            if snapshot is not None and snapshot["status"] != "exact":
                failures.append({"stage": f"snapshot:{name}", **snapshot["error"]})
        results = {name: None if value is _MISSING else _scalar(value) for name, value in check.results.items()}
        scheduled = _scalar(check.scheduled)
        predicates = {name: _scalar(value) for name, value in check.predicates.items()}
        for name, value in [("scheduled", scheduled), *results.items(), *predicates.items()]:
            if value is not None and value["status"] in ("unsupported", "nonfinite"):
                failures.append({"stage": f"scalar:{name}", "type": "capture.scalar",
                                 "message": f"original result has {value['status']} representation"})
        if operands["actual"] is None:
            failures.append({"stage": "snapshot:actual", "type": "capture.missing",
                             "message": "no actual native history key was available"})
        if check.scope["boundary"] == "unspecified":
            failures.append({"stage": "scope", "type": "capture.scope",
                             "message": "scheduled word does not identify a unique arc boundary"})
        record = {
            "schema": SCHEMA, "identity": self._identity, "clock": self._clock,
            "ordinal": check.ordinal, "scope": check.scope, "kind": check.kind,
            "scheduled": scheduled, "stages": check.stages, "operation_stage": check.operation_stage,
            "operands": operands, "results": results, "predicates": predicates,
            "verdict": check.verdict, "original_error": None if original is None else _error(original),
            "capture": {"status": "incomplete" if failures else "complete", "errors": failures},
        }
        path = self.directory / f"epoch-check-{check.ordinal:08d}.json"
        receipt: JsonData = {
            "ordinal": check.ordinal, "path": path.name, "sha256": None,
            "verdict": check.verdict, "capture_status": record["capture"]["status"],
        }
        self._checks.append(receipt)
        self._checks_by_arc.setdefault(check.scope["arc_ordinal"], []).append(receipt)
        publication_fault: BaseException | None = None
        try:
            raw = (json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
            self._writer(path, raw)
            if path.is_symlink() or path.read_bytes() != raw:
                raise EpochCaptureError("native epoch writer did not preserve the exact sidecar bytes")
            receipt["sha256"] = sha256(raw).hexdigest()
        except BaseException as fault:
            # Publication is an injected untyped boundary. A cancellation here
            # cannot conceal a prior original gate exception.
            publication_fault = fault
            failures.append({"stage": "publication", **_error(fault)})
            receipt["capture_status"] = "incomplete"
        self._capture_errors.extend({"ordinal": check.ordinal, **failure} for failure in failures)
        if original is not None or failures:
            self._stopped = True
        terminal_fault: BaseException | None = None
        if self._terminal is not None and check.kind == "exact-receipt" and check.scope["boundary"] == "end":
            try:
                self._terminal.finalize(check, record, receipt)
            except BaseException as fault:
                terminal_fault = fault
        if original is None and failures:
            if isinstance(publication_fault, (KeyboardInterrupt, SystemExit)):
                raise publication_fault
            raise EpochCaptureError("native epoch capture incomplete; no further native work is permitted") from publication_fault
        if terminal_fault is not None:
            raise terminal_fault


_MISSING = object()


class EpochCheck:
    """Hold only original gate references until its operations finish or throw."""

    def __init__(
        self, session: CaptureSession, ordinal: int, kind: str,
        scheduled: float, actual: Any, scope: JsonData,
    ) -> None:
        self.session = session
        self.ordinal = ordinal
        self.kind = kind
        self.scheduled = scheduled
        self.scope = scope
        self.operands: JsonData = {"actual": _MISSING if actual is None else actual,
                                   "expected": _MISSING, "difference": _MISSING}
        self.results: JsonData = {key: _MISSING for key in ("equal", "not_equal", "offset", "projected")}
        self.predicates: JsonData = {}
        self.stages: list[str] = []
        self.operation_stage = "not-started"
        self.verdict = "operation-error"

    def attempt(self, stage: str) -> None:
        self.operation_stage = stage

    def operand(self, name: str, value: Any) -> None:
        self.operands[name] = value
        self.stages.append(self.operation_stage)

    def result(self, name: str, value: Any) -> None:
        self.results[name] = value
        self.stages.append(self.operation_stage)

    def predicate(self, name: str, value: Any) -> Any:
        self.predicates[name] = value
        return value

    def complete(self, *, refused: bool = False) -> None:
        self.stages.append("predicates")
        self.verdict = "refused" if refused else "passed"


@contextmanager
def observe_check(
    kind: str, scheduled: float, actual: Any, *, boundary: str | None = None,
) -> Iterator[EpochCheck | None]:
    """Observe only when explicitly armed in this execution context."""
    session = _ACTIVE.get()
    if session is None:
        yield None
        return
    check = session._begin(kind, scheduled, actual, boundary)
    try:
        yield check
    except BaseException as original:
        try:
            session._record(check, original)
        except BaseException as fault:
            # The original gate exception remains authoritative even if an
            # unexpected native extraction or custody operation also fails.
            session._capture_errors.append({"ordinal": check.ordinal, "stage": "capture", **_error(fault)})
            session._stopped = True
        raise
    else:
        try:
            session._record(check, None)
        except BaseException as fault:
            if not session._stopped:
                session._capture_errors.append({"ordinal": check.ordinal, "stage": "capture", **_error(fault)})
                session._stopped = True
            raise


def predicate(check: EpochCheck | None, name: str, value: Any) -> Any:
    """Retain a reached raw predicate without another truth conversion."""
    return value if check is None else check.predicate(name, value)


def stage_terminal_constructor_argument(settings: Mapping[str, object], integrator: Any) -> None:
    """Retain the source-bound builder argument only in an armed terminal scope."""
    session = _ACTIVE.get()
    if session is not None and session._terminal is not None:
        session._terminal.constructor(settings, integrator)


def stage_terminal_settings(coupled: Any, integrator: Any, *, phase: str = "before") -> None:
    """Read actual saving settings; unarmed calls do not inspect native objects."""
    session = _ACTIVE.get()
    if session is not None and session._terminal is not None:
        session._terminal.settings(coupled, integrator, phase=phase)


def stage_terminal_history(
    native_times: Sequence[Any], native_history: Mapping[Any, Any], *, backward: bool = False,
) -> None:
    """Stage actual adjacent key/row references without native proofs or clones."""
    session = _ACTIVE.get()
    if session is not None and session._terminal is not None:
        session._terminal.history(native_times, native_history, backward=backward)
