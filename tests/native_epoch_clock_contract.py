"""Predict the first real clock refusal without qualifying another ABI."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

import pytest

from space_nav.research_departure_grid.time import (
    _BUILD as BUILD,
    _CLOCK_FILES as CLOCK_FILES,
    _PACKAGE as PACKAGE,
    TimeContractError,
)
from space_nav.research_native_epoch.capture import (
    _BINDING as BINDING,
    _BINDING_SHA256 as BINDING_SHA256,
    EpochCaptureError,
)


@dataclass(frozen=True, slots=True)
class ClockRuntime:
    """The actual Python scalar ABI, inspected without loading native code."""

    platform: str
    machine: str
    python: tuple[int, int]
    binary64: tuple[int, int, int, int]

    @classmethod
    def installed(cls) -> ClockRuntime:
        info = sys.float_info
        return cls(sys.platform, platform.machine(), sys.version_info[:2],
                   (info.radix, info.mant_dig, info.max_exp, info.rounds))


@dataclass(frozen=True, slots=True)
class Refusal:
    """One exact predicted exception; unrelated errors must still fail."""

    error_type: type[Exception]
    message: str


def installed_clock_refusal(prefix: Path, runtime: ClockRuntime | None = None) -> Refusal | None:
    """Inspect the unchanged qualification guards in their real admission order."""
    observed = ClockRuntime.installed() if runtime is None else runtime
    if observed != ClockRuntime("darwin", "arm64", (3, 12), (2, 53, 1024, 1)):
        return Refusal(TimeContractError,
                       "unresolved-time-contract: unsupported Python or osx-arm64 binary64 ABI")
    try:
        metadata = json.loads((prefix / f"conda-meta/tudatpy-1.0.0-{BUILD}.json").read_bytes())
        expected = {"name": "tudatpy", "version": "1.0.0", "build": BUILD,
                    "subdir": "osx-arm64", "sha256": PACKAGE}
        if not isinstance(metadata, dict) or any(metadata.get(k) != v for k, v in expected.items()):
            return Refusal(TimeContractError,
                           "unresolved-time-contract: unqualified TudatPy package metadata")
        for relative, expected_hash in CLOCK_FILES:
            if sha256((prefix / relative).read_bytes()).hexdigest() != expected_hash:
                return Refusal(TimeContractError,
                               f"unresolved-time-contract: unqualified clock source or binary: {relative}")
    except (OSError, UnicodeError, json.JSONDecodeError):
        return Refusal(TimeContractError,
                       "unresolved-time-contract: clock backend pins could not be verified")
    try:
        binding_hash = sha256((prefix / BINDING).read_bytes()).hexdigest()
    except OSError as error:
        return Refusal(type(error), str(error))
    if binding_hash != BINDING_SHA256:
        return Refusal(EpochCaptureError, "unqualified native Time scalar serialization binding")
    return None


def assert_exact_refusal(invoke: Callable[[], object], expected: Refusal) -> Exception:
    """Demand the predicted actual failure, including its concrete exception type."""
    with pytest.raises(expected.error_type) as caught:
        invoke()
    assert type(caught.value) is expected.error_type
    assert str(caught.value) == expected.message
    return caught.value
