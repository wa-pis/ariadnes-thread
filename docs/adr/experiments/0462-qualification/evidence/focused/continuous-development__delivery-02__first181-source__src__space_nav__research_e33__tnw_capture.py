"""Private first TNW refusal observation for fixed-origin T2/T3 research."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
from threading import Lock
from typing import Any, Literal, cast

from ..research_e31.tnw_refusal_capture import _publish, _stage_value, _word
from ..research_e31.tnw_refusal_contract import (
    MAX_BYTES,
    encode,
    file_sha256,
    is_sha256,
    runtime_id,
)
from ..research_precision_profiles import FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID

type State6 = tuple[float, float, float, float, float, float]
type Vector3 = tuple[float, float, float]
type Status = Literal["not-reached", "armed", "captured", "capture-error"]
_PROFILES = (FIXED_ORIGIN_PROFILE_IDS[2], STEP_REFINEMENT_PROFILE_ID)
_ARCS = {
    "departure": ("departure-burn", "Moon", "AriadnaResearchOrigin0"),
    "arrival": ("arrival-burn", "Mars", "AriadnaResearchOrigin2"),
}
_CAPTURE_SCHEMA = "ariadna-e33-tnw-refusal-v1"
_ADMISSION_SCHEMA = "ariadna-e33-tnw-admission-v1"
_NATIVE_ADMISSION_SCHEMA = "ariadna-e33-tnw-admission-v2"
_NATIVE_CAPTURE_SCHEMA = "ariadna-e33-tnw-refusal-v2"


@dataclass(frozen=True, slots=True)
class BindingEvidence:
    """Independent data boundary for actual origin and both callback getter frames."""

    qualification_sha256: str
    origin_name: str
    origin_state_si: State6
    spacecraft_getter_state_si: State6
    central_getter_state_si: State6
    central_reference_state_si: State6


@dataclass(frozen=True, slots=True)
class StartupBindingEvidence:
    """Pre-dispatch facts; actual getter words are not available here."""

    qualification_sha256: str
    origin_name: str
    origin_state_si: State6
    coupled_local_state_si: State6
    central_reference_state_si: State6


type BindingProbe = Callable[
    [object, object, str, str, float], BindingEvidence | StartupBindingEvidence,
]


def native_binding_probe(qualification_sha256: str) -> BindingProbe:
    """Read the actual native settings and named ephemeris, never Body.state."""
    if not is_sha256(qualification_sha256):
        raise ValueError("invalid E33 startup qualification digest")

    def read(bodies: object, coupled: object, name: str, center: str, epoch: float) -> StartupBindingEvidence:
        from ..trajectory import _finite_cartesian_values

        system = cast(Any, bodies)
        origin = system.get(name).ephemeris
        central = system.get(center).ephemeris
        if any((e.frame_origin, e.frame_orientation) != ("SSB", "J2000") for e in (origin, central)):
            raise ValueError("E33 origin and central ephemerides must be SSB/J2000")
        local = cast(Any, coupled).initial_states
        if local.size != 7:
            raise ValueError("E33 coupled startup must contain translation and mass")
        return StartupBindingEvidence(
            qualification_sha256, name,
            _finite_cartesian_values(origin.cartesian_state(epoch), "stationary E33 origin"),
            _finite_cartesian_values(local.reshape(-1)[:6], "coupled E33 translation"),
            _finite_cartesian_values(central.cartesian_state(epoch), "independent E33 central ephemeris"),
        )

    return read


def _words(values: tuple[float, ...], count: int) -> list[str]:
    if not isinstance(values, tuple) or len(values) != count:
        raise ValueError(f"capture requires {count} binary64 words")
    return [_word(value) for value in values]


def _digest(value: object) -> str:
    return hashlib.sha256(encode(value)).hexdigest()


def command_digest(controls: tuple[float, ...]) -> str:
    """Identify the exact six canonical control words without rounding."""
    return _digest(_words(controls, 6))


class CaptureCampaign:
    """Own only one bounded publication attempt over the declared powered arcs."""

    def __init__(
        self,
        directory: Path,
        *,
        candidate_id: str,
        inputs_sha256: str,
        command_sha256: str,
        qualification_sha256: str,
        binding_probe: BindingProbe,
    ) -> None:
        if (
            candidate_id != "d0004-t0001"
            or not is_sha256(inputs_sha256)
            or not is_sha256(command_sha256)
            or not is_sha256(qualification_sha256)
            or not callable(binding_probe)
        ):
            raise ValueError("invalid E33 capture identity or independent binding probe")
        directory = directory.resolve(strict=True)
        if not directory.is_dir():
            raise ValueError("TNW capture requires a run directory")
        self.candidate_id = candidate_id
        self.inputs_sha256 = inputs_sha256
        self.command_sha256 = command_sha256
        self.qualification_sha256 = qualification_sha256
        self._binding_probe = binding_probe
        self.sidecar_path = directory / "tnw-refusal.json"
        self._status: Status = "not-reached"
        self._sidecar_sha256: str | None = None
        self._admissions: list[dict[str, object]] = []
        self._first_error: dict[str, object] | None = None
        self._basis_refusal: dict[str, object] | None = None
        self._startup_refusal: dict[str, object] | None = None
        self._opened: set[tuple[str, str]] = set()
        self._trial_claimed = False
        self._lock = Lock()
        self._runtime = runtime_id()
        source = Path(__file__).resolve()
        self._guidance_sha256 = file_sha256(source.parent.parent / "trajectory.py")
        self._recorder_sha256 = file_sha256(source)

    @property
    def status(self) -> Status:
        """Distinguish no binding, no witness, publication and capture failure."""
        return self._status

    @property
    def admissions(self) -> tuple[dict[str, object], ...]:
        """Return copies of admissions from events before native dispatch."""
        return tuple(deepcopy(self._admissions))

    def evidence(self) -> dict[str, object]:
        """Provide capture custody separately from the simulator outcome."""
        return {
            "status": self._status,
            "admissions": list(self.admissions),
            "sidecar_sha256": self._sidecar_sha256,
            "first_error": deepcopy(self._first_error),
        }

    def remember_error(
        self,
        *,
        profile: str,
        arc: str,
        native_arc_started: bool,
        error: Exception,
        partial_boundaries: list[dict[str, object]],
    ) -> None:
        """Retain the first original refusal independently of capture publication."""
        if self._first_error is not None:
            return
        seen: set[int] = set()
        chain: list[dict[str, str]] = []
        cause: BaseException | None = error
        while cause is not None and id(cause) not in seen:
            seen.add(id(cause))
            chain.append({"type": type(cause).__name__, "message": str(cause)})
            cause = cause.__cause__ or (
                None if cause.__suppress_context__ else cause.__context__
            )
        self._first_error = {
            "profile": profile,
            "arc": arc,
            "native_arc_started": native_arc_started,
            "causes": chain,
            "partial_boundaries": partial_boundaries,
            **({"basis_refusal": self._basis_refusal} if self._basis_refusal is not None else {}),
            **({"startup_refusal": self._startup_refusal} if self._startup_refusal is not None else {}),
        }

    def begin_trial(self) -> None:
        """Consume this trial identity even if the first preflight cannot start an arc."""
        with self._lock:
            if self._trial_claimed or self._opened or self._admissions:
                raise ValueError("E33 capture trial identity is consumed")
            self._trial_claimed = True

    def for_arc(self, profile: str, burn: str) -> ArcCapture:
        """Create one inert handle for the declared profile and powered arc."""
        if profile not in _PROFILES or burn not in _ARCS:
            raise ValueError("E33 capture requires T2/T3 and a powered arc")
        role = (profile, burn)
        with self._lock:
            if role in self._opened or self._first_error is not None:
                raise ValueError("E33 capture scope is consumed")
            self._opened.add(role)
        return ArcCapture(self, profile, burn)

    def _bind(self, admission: dict[str, object]) -> None:
        with self._lock:
            if self._status not in ("not-reached", "armed"):
                raise ValueError("E33 capture campaign already consumed its witness")
            self._admissions.append(admission)
            self._status = "armed"

    def _publish_first(
        self, receipt: Callable[[], dict[str, object]], basis_refusal: dict[str, object],
    ) -> None:
        with self._lock:
            if self._status != "armed":
                return
            self._status = "capture-error"
            self._basis_refusal = basis_refusal
        try:
            raw = encode(receipt())
            if len(raw) > MAX_BYTES:
                raise ValueError("TNW refusal evidence exceeds 16 KiB")
            _publish(self.sidecar_path, raw)
        except (OSError, TypeError, ValueError):
            return
        self._sidecar_sha256 = hashlib.sha256(raw).hexdigest()
        self._status = "captured"


class ArcCapture:
    """Observation capability activated only after the actual coupled arc has bound."""

    def __init__(self, campaign: CaptureCampaign, profile: str, burn: str) -> None:
        self._campaign = campaign
        self._profile = profile
        self._burn = burn
        self._claimed = False
        self._closed = False
        self._admission: dict[str, object] | None = None
        self._pending: dict[str, object] | None = None
        self._startup_error: str | None = None

    @property
    def active(self) -> bool:
        """The builder may trace only inside the dispatch for this armed arc."""
        return (
            self._claimed and self._admission is not None and not self._closed
            and self._campaign.status == "armed"
        )

    def claim(self, candidate_id: object, burn_id: str) -> bool:
        """Link the installed callback before creating the fixed origin."""
        if (
            self._claimed or self._closed
            or candidate_id != self._campaign.candidate_id or burn_id != self._burn
        ):
            return False
        self._claimed = True
        return True

    def arm(
        self,
        *,
        bodies: object,
        coupled: object,
        origin_name: str,
        origin_position_m: tuple[float, ...],
        initial_state: tuple[float, ...],
        local_state: tuple[float, ...],
        epoch_tdb_s: float,
    ) -> None:
        """Validate installed settings and prepare the runtime binding when needed."""
        arc, central, expected_origin = _ARCS[self._burn]
        if (
            not self._claimed or self._closed or self._admission is not None or self._pending is not None
            or origin_name != expected_origin or not any(origin_position_m)
        ):
            raise ValueError("E33 TNW callback or actual fixed origin is not bound")
        proof = self._campaign._binding_probe(
            bodies, coupled, origin_name, central, epoch_tdb_s,
        )
        if (
            not isinstance(proof, (BindingEvidence, StartupBindingEvidence))
            or proof.qualification_sha256 != self._campaign.qualification_sha256
            or proof.origin_name != origin_name
        ):
            raise ValueError("E33 TNW proof does not identify the actual coupled origin")
        expected_origin_words = _words((*origin_position_m, 0.0, 0.0, 0.0), 6)
        origin_words = _words(proof.origin_state_si, 6)
        initial_words = _words(initial_state, 6)
        local_words = _words(local_state, 6)
        startup = isinstance(proof, StartupBindingEvidence)
        central_reference_words = _words(proof.central_reference_state_si, 6)
        if (
            origin_words != expected_origin_words
            or initial_words[:3] != origin_words[:3]
            or local_words != _words((0.0, 0.0, 0.0, *initial_state[3:]), 6)
            or (startup and _words(proof.coupled_local_state_si, 6) != local_words)
        ):
            raise ValueError("E33 TNW origin/getter proof differs from SSB/J2000 in SI")
        binding: dict[str, object] = {
            "qualification_sha256": proof.qualification_sha256,
            "origin_name": origin_name,
            "origin_si_hex": origin_words,
            "epoch_tdb_s_hex": _word(epoch_tdb_s),
            "initial_ssb_si_hex": initial_words,
            "initial_local_si_hex": local_words,
            "central_reference_si_hex": central_reference_words,
        }
        admission: dict[str, object] = {
            "schema": _NATIVE_ADMISSION_SCHEMA if startup else _ADMISSION_SCHEMA,
            "candidate_id": self._campaign.candidate_id,
            "inputs_sha256": self._campaign.inputs_sha256,
            "command_sha256": self._campaign.command_sha256,
            "profile": self._profile,
            "arc": arc,
            "evaluation_ordinal": _PROFILES.index(self._profile),
            "guidance_sha256": self._campaign._guidance_sha256,
            "recorder_sha256": self._campaign._recorder_sha256,
            "runtime": self._campaign._runtime,
            "binding": binding,
        }
        if isinstance(proof, StartupBindingEvidence):
            self._pending = admission
            return
        spacecraft_words = _words(proof.spacecraft_getter_state_si, 6)
        central_words = _words(proof.central_getter_state_si, 6)
        if spacecraft_words != initial_words or central_words != central_reference_words:
            raise ValueError("E33 TNW origin/getter proof differs from SSB/J2000 in SI")
        binding.update(spacecraft_getter_si_hex=spacecraft_words, central_getter_si_hex=central_words)
        self._campaign._bind(admission)
        self._admission = admission

    def reject_startup(self, ordinal: int, epoch_tdb_s: float, error: Exception) -> None:
        """Latch invalid finite getter input without replacing its original exception."""
        self._fail_startup(ordinal, epoch_tdb_s, str(error), {"type": type(error).__name__})

    def _fail_startup(
        self, ordinal: int, epoch_tdb_s: float, detail: str, readback: dict[str, object],
    ) -> None:
        if (
            self._pending is None or self._closed or self._startup_error is not None
            or not math.isfinite(epoch_tdb_s)
        ):
            return
        self._startup_error = detail
        self._campaign._startup_refusal = {
            "profile": self._profile, "arc": _ARCS[self._burn][0],
            "ordinal": ordinal, "epoch_tdb_s_hex": _word(epoch_tdb_s),
            "message": detail, "readback": readback, "preflight": self._pending,
        }

    def attest_startup(
        self, ordinal: int, epoch_tdb_s: float, spacecraft: State6, center: State6,
    ) -> None:
        """Bind the first finite runtime getter pair before using TNW."""
        if self._pending is None or self._closed or not math.isfinite(epoch_tdb_s):
            return
        if self._startup_error is not None:
            raise ValueError(self._startup_error)
        binding = cast(dict[str, object], self._pending["binding"])
        observed: dict[str, object] = {
            "spacecraft_getter_si_hex": _words(spacecraft, 6),
            "central_getter_si_hex": _words(center, 6),
        }
        epoch_word = _word(epoch_tdb_s)
        if (
            epoch_word != binding["epoch_tdb_s_hex"]
            or observed["spacecraft_getter_si_hex"] != binding["initial_ssb_si_hex"]
            or observed["central_getter_si_hex"] != binding["central_reference_si_hex"]
        ):
            detail = "E33 TNW first finite callback differs from frozen ignition state"
            self._fail_startup(ordinal, epoch_tdb_s, detail, observed)
            raise ValueError(detail)
        binding.update(observed, startup_ordinal=ordinal, startup_epoch_tdb_s_hex=epoch_word)
        self._campaign._bind(self._pending)
        self._admission, self._pending = self._pending, None

    def require_attestation(self) -> None:
        """Reject a successful native return that never proved its getter frame."""
        if self._pending is not None:
            raise ValueError(self._startup_error or "E33 TNW runtime ignition attestation missing")

    def close(self) -> None:
        """Expire the callback capability after native dispatch."""
        self._closed = True

    def record_failure(
        self,
        *,
        ordinal: int,
        epoch_tdb_s: float,
        spacecraft: State6,
        central: State6,
        relative: State6,
        replay: list[tuple[str, float | Vector3]],
        predicate: str,
        error: ValueError,
        separation_limit: float,
        vector_limit: float,
    ) -> None:
        """Capture the existing builder refusal before invocation unwinds."""
        admission = self._admission
        if admission is None or not self.active:
            return

        def receipt() -> dict[str, object]:
            if type(ordinal) is not int or ordinal < 0 or type(error) is not ValueError:
                raise ValueError("capture requires the actual builder refusal")
            _, central_body, origin = _ARCS[self._burn]
            admission_digest = _digest(admission)
            invocation = {
                "admission_sha256": admission_digest,
                "callback_ordinal": ordinal,
                "epoch_tdb_s_hex": _word(epoch_tdb_s),
                "native_epoch_key": None,
            }
            trace = [
                {"stage": name, "value": _stage_value(name, value)} for name, value in replay
            ]
            trace.append({"stage": "verdict", "value": predicate})
            return {
                "schema": (
                    _NATIVE_CAPTURE_SCHEMA if admission["schema"] == _NATIVE_ADMISSION_SCHEMA else _CAPTURE_SCHEMA
                ),
                "kind": "fixed-origin",
                "admission": admission,
                "admission_sha256": admission_digest,
                "frame": {
                    "state_origin": "SSB",
                    "orientation": "J2000",
                    "epoch": "TDB seconds from J2000",
                    "position_unit": "m",
                    "velocity_unit": "m/s",
                    "central_body": central_body,
                    "integration_origin": origin,
                    "state_addback_origin": origin,
                    "callback_state_addback": None,
                },
                "invocation": invocation,
                "spacecraft": {
                    "role": "spacecraft",
                    "invocation": invocation,
                    "state_si_hex": _words(spacecraft, 6),
                },
                "central": {
                    "role": "central",
                    "invocation": invocation,
                    "state_si_hex": _words(central, 6),
                },
                "relative_si_hex": _words(relative, 6),
                "thresholds_hex": {
                    "separation": _word(separation_limit),
                    "vector": _word(vector_limit),
                },
                "replay": trace,
                "exception": {
                    "predicate": predicate,
                    "type": "ValueError",
                    "message": str(error),
                },
            }

        self._campaign._publish_first(
            receipt,
            {
                "profile": self._profile,
                "arc": _ARCS[self._burn][0],
                "callback_ordinal": ordinal,
                "predicate": predicate,
                "type": type(error).__name__,
                "message": str(error),
            },
        )
