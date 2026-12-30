"""Private first-refusal recorder for artificial TNW callbacks (ADR0425)."""

from __future__ import annotations

import math
import os
from pathlib import Path
import tempfile
from threading import Lock
from typing import Literal

from .tnw_refusal_contract import (
    CAPTURE_SCHEMA,
    MAX_BYTES,
    CaptureAdmission,
    encode,
    file_sha256,
    runtime_id,
)


type _State6 = tuple[float, float, float, float, float, float]
type _Vec3 = tuple[float, float, float]
type _Status = Literal["armed", "captured", "capture-error"]
_BASENAME = "tnw-refusal.json"


def _word(value: float) -> str:
    if type(value) is not float or not math.isfinite(value):
        raise ValueError("capture requires a finite binary64 word")
    return value.hex()


def _stage_value(stage: str, value: float | _Vec3) -> str | list[str] | dict[str, str]:
    if isinstance(value, tuple):
        return [_word(word) for word in value]
    if stage in ("position_norm", "velocity_norm") and value == math.inf:
        return {"nonfinite": "positive-infinity"}
    return _word(value)


def _publish(path: Path, raw: bytes) -> None:
    """Publish only completed bytes; never replace the requested final path."""
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=".tnw-refusal-",
            suffix=".tmp",
            delete=False,
        ) as handle:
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
                # Leftover temporary bytes are never the committed sidecar.
                pass


class RefusalRecorder:
    """Bind one artificial callback and publish its first eligible refusal."""

    def __init__(self, admission: CaptureAdmission, directory: Path) -> None:
        if not isinstance(admission, CaptureAdmission):
            raise TypeError("capture requires a validated admission")
        # Artificial callers declare their SSB frame. There is no verified
        # native arc-origin binding in this entry.
        if (
            admission.integration_origin != "SSB"
            or admission.state_addback_origin is not None
        ):
            raise ValueError("artificial capture requires an SSB arc without add-back")
        source = Path(__file__).resolve()
        if (
            admission.runtime != runtime_id()
            or admission.guidance_sha256
            != file_sha256(source.parent.parent / "trajectory.py")
            or admission.recorder_sha256 != file_sha256(source)
        ):
            raise ValueError(
                "capture admission does not bind the running source and runtime"
            )
        directory = directory.resolve(strict=True)
        if not directory.is_dir():
            raise ValueError("capture requires a run directory")
        self._admission = admission
        self._path = directory / _BASENAME
        self._claimed = False
        self._status: _Status = "armed"
        self._lock = Lock()

    @property
    def status(self) -> _Status:
        """Report publication separately from the original guidance failure."""
        return self._status

    @property
    def active(self) -> bool:
        return self._claimed and self._status == "armed"

    def claim(self, candidate_id: object, burn_id: str) -> bool:
        """Allow one callback matching the artificial admission."""
        with self._lock:
            if (
                self._claimed
                or type(candidate_id) is not str
                or candidate_id != self._admission.candidate_id
                or burn_id != self._admission.burn
            ):
                return False
            self._claimed = True
            return True

    def record_failure(
        self,
        *,
        ordinal: int,
        epoch_tdb_s: float,
        spacecraft: _State6,
        central: _State6,
        relative: _State6,
        replay: list[tuple[str, float | _Vec3]],
        predicate: str,
        error: ValueError,
        separation_limit: float,
        vector_limit: float,
    ) -> None:
        """Attempt one bounded write before the builder's error is propagated."""
        with self._lock:
            if not self.active:
                return
            self._status = "capture-error"  # Consume the slot before encoding or I/O.
        try:
            if type(error) is not ValueError or type(ordinal) is not int or ordinal < 0:
                raise ValueError(
                    "capture requires the builder refusal and a callback ordinal"
                )
            admission = self._admission
            admission_sha256 = admission.sha256
            invocation = {
                "admission_sha256": admission_sha256,
                "callback_ordinal": ordinal,
                "epoch_tdb_s_hex": _word(epoch_tdb_s),
                "native_epoch_key": None,
            }
            trace = [
                {"stage": name, "value": _stage_value(name, value)}
                for name, value in replay
            ]
            trace.append({"stage": "verdict", "value": predicate})
            raw = encode(
                {
                    "schema": CAPTURE_SCHEMA,
                    "kind": "artificial",
                    "admission_sha256": admission_sha256,
                    "admission": admission.as_record(),
                    "frame": admission.frame(),
                    "invocation": invocation,
                    "spacecraft": {
                        "role": "spacecraft",
                        "invocation": invocation,
                        "state_si_hex": [_word(word) for word in spacecraft],
                    },
                    "central": {
                        "role": "central",
                        "invocation": invocation,
                        "state_si_hex": [_word(word) for word in central],
                    },
                    "relative_si_hex": [_word(word) for word in relative],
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
            )
            if len(raw) > MAX_BYTES:
                raise ValueError("capture sidecar exceeds its evidence size limit")
            _publish(self._path, raw)
        except (OSError, TypeError, ValueError):
            return  # Keep the original refusal and the separate failed-capture status.
        self._status = "captured"
