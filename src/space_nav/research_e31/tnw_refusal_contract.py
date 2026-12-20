"""Cold evidence contract for the artificial-only ADR0425 qualification."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
from typing import cast

CAPTURE_SCHEMA = "ariadna-tnw-refusal-capture-v1"
ADMISSION_SCHEMA = "ariadna-tnw-artificial-admission-v1"
MAX_BYTES = 16_384
_LEGACY_GUIDANCE = "18fa8f16c9783979395596442740bb25c8713826da2516da83dddb8f0c8b4093"
_BODIES = {"departure": "Moon", "arrival": "Mars"}
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def is_sha256(value: object) -> bool:
    """Recognize a canonical lower-case SHA-256 digest."""
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def file_sha256(path: Path) -> str:
    """Hash the actual source bytes without importing the module."""
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def runtime_id() -> str:
    """Identify the pinned CPython and platform used for binary64 replay."""
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 14):
        raise ValueError("TNW refusal evidence requires pinned CPython 3.12.14")
    return f"CPython 3.12.14 ({sys.platform}; {platform.machine()})"


def encode(data: object) -> bytes:
    """Encode canonical ASCII JSON and refuse JSON NaN/Infinity."""
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode(
        "ascii"
    )


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate TNW evidence field: {key}")
        result[key] = value
    return result


def _bad_constant(value: str) -> object:
    raise ValueError(f"nonfinite JSON value: {value}")


def _bad_float(value: str) -> object:
    raise ValueError(f"TNW evidence uses hex words for floating values: {value}")


def decode(raw: bytes) -> object:
    """Parse bounded evidence with no duplicate keys or JSON nonfinite values."""
    if len(raw) > MAX_BYTES:
        raise ValueError("TNW evidence exceeds 16 KiB")
    try:
        return cast(
            object,
            json.loads(
                raw.decode("ascii"),
                object_pairs_hook=_unique,
                parse_constant=_bad_constant,
                parse_float=_bad_float,
            ),
        )
    except (UnicodeError, RecursionError) as error:
        raise ValueError("invalid TNW evidence encoding") from error


def _label(value: object) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value) <= 128
        and value == value.strip()
        and all(32 <= ord(char) <= 126 for char in value)
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class CaptureAdmission:
    """Trusted identity for one artificial SSB/J2000 callback evaluation."""

    admission_id: str
    run_id: str
    evaluation_id: str
    candidate_id: str
    command_sha256: str
    role: str
    profile: str
    burn: str
    integration_origin: str
    state_addback_origin: str | None
    guidance_sha256: str
    recorder_sha256: str
    runtime: str

    def __post_init__(self) -> None:
        for name in (
            "admission_id",
            "run_id",
            "evaluation_id",
            "candidate_id",
            "role",
            "profile",
            "burn",
        ):
            if not _label(getattr(self, name)):
                raise ValueError(f"invalid TNW capture identity: {name}")
        for name in ("command_sha256", "guidance_sha256", "recorder_sha256"):
            if not is_sha256(getattr(self, name)):
                raise ValueError(f"invalid TNW capture digest: {name}")
        if self.guidance_sha256 == _LEGACY_GUIDANCE:
            raise ValueError(
                "instrumented guidance cannot claim the legacy source hash"
            )
        if self.burn not in _BODIES:
            raise ValueError("TNW capture requires a departure or arrival burn")
        if self.integration_origin != "SSB" or self.state_addback_origin is not None:
            raise ValueError("this artificial capture requires SSB and no add-back")
        if self.runtime != runtime_id():
            raise ValueError("TNW capture runtime differs from pinned replay runtime")

    def as_record(self) -> dict[str, object]:
        """Return the canonical trusted admission record."""
        return {
            "schema": ADMISSION_SCHEMA,
            "legacy_guidance_sha256": _LEGACY_GUIDANCE,
            **asdict(self),
        }

    @property
    def sha256(self) -> str:
        """Hash the canonical admission bytes used for external custody."""
        return hashlib.sha256(encode(self.as_record())).hexdigest()

    def frame(self) -> dict[str, str | None]:
        """Distinguish observed state frame from integration and add-back."""
        return {
            "state_origin": "SSB",
            "orientation": "J2000",
            "epoch": "TDB seconds from J2000",
            "position_unit": "m",
            "velocity_unit": "m/s",
            "central_body": _BODIES[self.burn],
            "integration_origin": self.integration_origin,
            "state_addback_origin": self.state_addback_origin,
        }

    @classmethod
    def from_bytes(cls, raw: bytes) -> CaptureAdmission:
        """Parse an externally authenticated artificial admission record."""
        decoded = decode(raw)
        declared = {field.name for field in fields(cls)}
        if not isinstance(decoded, dict) or set(decoded) != declared | {
            "schema",
            "legacy_guidance_sha256",
        }:
            raise ValueError("invalid TNW artificial admission fields")
        admission = cls(**{name: decoded[name] for name in declared})
        if encode(admission.as_record()) != raw:
            raise ValueError(
                "TNW admission must use the exact canonical schema and bytes"
            )
        return admission
