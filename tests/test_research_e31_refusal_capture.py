"""Exercise first-refusal capture through the real callback with fake body getters."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Literal

import pytest

from space_nav import trajectory
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_e31 import tnw_refusal_capture
from space_nav.research_e31.tnw_refusal_audit import audit_capture
from space_nav.research_e31.tnw_refusal_capture import RefusalRecorder
from space_nav.research_e31.tnw_refusal_contract import (
    MAX_BYTES,
    CaptureAdmission,
    encode,
    runtime_id,
)

_ZERO = (0.0,) * 6
_SIGNED = (-2.0, -0.0, 0.0, 0.0, 3.0, -0.0)
_RADIAL = (-2.0, -0.0, 0.0, 1.0, 0.0, -0.0)
_CONSTRUCTION = (
    -0.3539639388996121,
    0.08038912173994439,
    0.5289583320153723,
    -0.3539639380589369,
    0.08038912215623277,
    0.5289583328793,
)
_EVALUATION = (
    0.06882219737769257,
    0.6068982110666061,
    0.8742061796392937,
    0.06882769144627919,
    0.6069032813169585,
    0.8742107312399411,
)
_MAX = sys.float_info.max
_EPOCH = 100.0
_CAPTURE = "tnw-refusal.json"

# Block imports in a fresh interpreter, not merely during a direct function call.
_COLD_AUDIT = """
import importlib.abc
import runpy
import sys

class NoProducer(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        banned = (
            'tudatpy', 'spiceypy', 'space_nav.trajectory',
            'space_nav.research_e31.tnw_refusal_capture',
            'space_nav.research_e31.tnw_diagnostic',
            'space_nav.research_e31.native', 'space_nav.research_e31.campaign',
        )
        if any(fullname == item or fullname.startswith(item + '.') for item in banned):
            raise AssertionError(f'cold refusal audit imported {fullname}')

sys.meta_path.insert(0, NoProducer())
runpy.run_module('space_nav.research_e31.tnw_refusal_audit', run_name='__main__')
"""


class _Body:
    def __init__(self, value: tuple[float, ...] | BaseException) -> None:
        self.value = value
        self.reads = 0

    @property
    def state(self) -> tuple[float, ...]:
        self.reads += 1
        if isinstance(self.value, BaseException):
            raise self.value
        return self.value


class _Bodies:
    def __init__(
        self,
        spacecraft: tuple[float, ...] | BaseException,
        central: tuple[float, ...] = _ZERO,
        *,
        central_body: str = "Mars",
    ) -> None:
        self.spacecraft = _Body(spacecraft)
        self.central = _Body(central)
        self.gets: list[str] = []
        self.central_body = central_body

    def global_frame_origin(self) -> str:
        return "SSB"

    def global_frame_orientation(self) -> str:
        return "J2000"

    def get(self, name: str) -> _Body:
        self.gets.append(name)
        if name == trajectory.SPACECRAFT_BODY_NAME:
            return self.spacecraft
        assert name == self.central_body
        return self.central

    def assert_reads(self, count: int) -> None:
        assert self.spacecraft.reads == self.central.reads == count
        assert self.gets == [trajectory.SPACECRAFT_BODY_NAME, self.central_body] * count


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _digest(path: Path) -> str:
    return _sha(path.read_bytes())


def _hex(words: tuple[float, ...]) -> list[str]:
    return [word.hex() for word in words]


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


@pytest.fixture
def admission() -> CaptureAdmission:
    assert trajectory.__file__ is not None
    assert tnw_refusal_capture.__file__ is not None
    return CaptureAdmission(
        admission_id="artificial-admission",
        run_id="artificial-run",
        evaluation_id="artificial-evaluation",
        candidate_id="candidate-artificial",
        command_sha256=_sha(b"artificial command"),
        role="artificial",
        profile="artificial",
        burn="arrival",
        integration_origin="SSB",
        state_addback_origin=None,
        guidance_sha256=_digest(Path(trajectory.__file__)),
        recorder_sha256=_digest(Path(tnw_refusal_capture.__file__)),
        runtime=runtime_id(),
    )


def _write_admission(path: Path, admission: CaptureAdmission) -> Path:
    path.write_bytes(encode(admission.as_record()))
    return path


def _error_signature(
    callback: Callable[[float], trajectory.Vector3],
) -> tuple[type[BaseException], str, type[BaseException], str]:
    with pytest.raises(TrajectoryRefinementError) as caught:
        callback(_EPOCH)
    outer = caught.value
    cause = outer.__cause__
    assert cause is not None
    return type(outer), str(outer), type(cause), str(cause)


def _callback(
    bodies: _Bodies,
    recorder: RefusalRecorder | None = None,
    *,
    candidate: str = "candidate-artificial",
    burn: Literal["departure", "arrival"] = "arrival",
) -> Callable[[float], trajectory.Vector3]:
    return trajectory._build_tnw_direction_callback(
        candidate,
        bodies,
        burn,
        -0.17,
        0.31,
        refusal_recorder=recorder,
    )


def _audit(path: Path, admission: CaptureAdmission) -> dict[str, Any]:
    raw = path.read_bytes()
    return audit_capture(raw, admission=admission, expected_sha256=_sha(raw))


def _report(
    directory: Path,
    admission: CaptureAdmission,
    craft: tuple[float, ...],
    *,
    central: tuple[float, ...] = _ZERO,
) -> Path:
    recorder = RefusalRecorder(admission, directory)
    bodies = _Bodies(craft, central)
    _error_signature(_callback(bodies, recorder))
    bodies.assert_reads(1)
    assert recorder.status == "captured"
    return directory / _CAPTURE


def _audit_command(
    path: Path,
    admission_file: Path,
    receipt: Path,
    *,
    capture_digest: str | None = None,
    admission_digest: str | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            _COLD_AUDIT,
            "--capture",
            str(path),
            "--capture-sha256",
            capture_digest or _digest(path),
            "--admission",
            str(admission_file),
            "--admission-sha256",
            admission_digest or _digest(admission_file),
            "--receipt",
            str(receipt),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_armed_success_and_same_epoch_first_refusal_preserve_original_callback(
    tmp_path: Path,
    admission: CaptureAdmission,
) -> None:
    recorder = RefusalRecorder(admission, tmp_path)
    armed_bodies, baseline_bodies = _Bodies(_SIGNED), _Bodies(_SIGNED)
    armed, baseline = _callback(armed_bodies, recorder), _callback(baseline_bodies)
    assert _hex(armed(_EPOCH)) == _hex(baseline(_EPOCH))
    armed_bodies.assert_reads(1)
    baseline_bodies.assert_reads(1)
    assert recorder.status == "armed"
    assert not list(tmp_path.iterdir())

    armed_bodies.spacecraft.value = baseline_bodies.spacecraft.value = _RADIAL
    assert _error_signature(armed) == _error_signature(baseline)
    path = tmp_path / _CAPTURE
    raw = path.read_bytes()
    record = _json(path)
    assert record["invocation"] == {
        "admission_sha256": admission.sha256,
        "callback_ordinal": 1,
        "epoch_tdb_s_hex": _EPOCH.hex(),
        "native_epoch_key": None,
    }
    assert record["relative_si_hex"] == _hex(_RADIAL)
    assert _audit(path, admission)["status"] == "reproduced"

    # A different refusal at the same projected epoch cannot overwrite the first.
    armed_bodies.spacecraft.value = baseline_bodies.spacecraft.value = _EVALUATION
    assert _error_signature(armed) == _error_signature(baseline)
    armed_bodies.assert_reads(3)
    baseline_bodies.assert_reads(3)
    assert path.read_bytes() == raw
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize(
    ("craft", "finding"),
    [
        (_CONSTRUCTION, "axis-construction-defect"),
        (_EVALUATION, "guard-evaluation-rounding"),
    ],
)
def test_actual_first_pair_refusal_is_distinguished_by_independent_arithmetic(
    tmp_path: Path,
    admission: CaptureAdmission,
    craft: tuple[float, ...],
    finding: str,
) -> None:
    recorder = RefusalRecorder(admission, tmp_path)
    bodies = _Bodies(craft)
    assert _error_signature(_callback(bodies, recorder)) == _error_signature(
        _callback(_Bodies(craft))
    )
    bodies.assert_reads(1)
    path = tmp_path / _CAPTURE
    record = _json(path)
    assert record["replay"][-1] == {"stage": "verdict", "value": "dot_TW"}
    assert [entry["stage"] for entry in record["replay"][-3:]] == [
        "dot_TN",
        "dot_TW",
        "verdict",
    ]
    assert abs(float.fromhex(record["replay"][-2]["value"])) > 1e-12
    assert record["spacecraft"]["state_si_hex"] == _hex(craft)
    assert record["central"]["state_si_hex"] == _hex(_ZERO)
    assert record["thresholds_hex"] == dict.fromkeys(
        ("separation", "vector"), (1e-12).hex()
    )
    assert path.stat().st_size <= MAX_BYTES

    # Retain exact artificial artifacts and the cold verifier receipt together.
    admission_file = _write_admission(tmp_path / "admission.json", admission)
    receipt = tmp_path / "audit.json"
    command = _audit_command(path, admission_file, receipt)
    assert command.returncode == 0, command.stderr
    result = _json(receipt)
    assert result["status"] == "reproduced"
    assert result["reference"]["findings"] == [finding]


@pytest.mark.parametrize(
    ("craft", "verdict", "typed_norm"),
    [
        ((1.0, 2.0, 3.0, -0.0, 0.0, -0.0), "invalid-velocity-norm", False),
        ((_MAX, _MAX, 0.0, 1.0, 2.0, 3.0), "invalid-position-norm", True),
    ],
)
def test_both_measured_norms_are_retained_before_first_refusal(
    tmp_path: Path,
    admission: CaptureAdmission,
    craft: tuple[float, ...],
    verdict: str,
    typed_norm: bool,
) -> None:
    path = _report(tmp_path, admission, craft)
    measured = _json(path)["replay"]
    assert [row["stage"] for row in measured] == [
        "position_norm",
        "velocity_norm",
        "verdict",
    ]
    assert measured[-1]["value"] == verdict
    assert isinstance(measured[0]["value"], dict) is typed_norm
    assert _audit(path, admission)["status"] == "reproduced"


@pytest.mark.parametrize("stage", ["unit_T", "handedness"])
def test_other_basis_guards_retain_first_refusal_and_never_admit_injected_arithmetic(
    tmp_path: Path,
    admission: CaptureAdmission,
    monkeypatch: pytest.MonkeyPatch,
    stage: str,
) -> None:
    # Fault injection exercises otherwise-unreachable defensive guard branches.
    # Our cold verifier must reject the fabricated numerical result on these vectors.
    count = 0
    hypot = trajectory.math.hypot

    def bad_hypot(*parts: float) -> float:
        nonlocal count
        count += 1
        return 2.0 if count == 5 else hypot(*parts)

    def bad_dist(left: object, right: object) -> float:
        return 1.0

    with monkeypatch.context() as patch:
        if stage == "unit_T":
            patch.setattr(trajectory.math, "hypot", bad_hypot)
        else:
            patch.setattr(trajectory.math, "dist", bad_dist)
        path = _report(tmp_path, admission, _SIGNED)
    measured = _json(path)["replay"]
    assert measured[-2]["stage"] == measured[-1]["value"] == stage
    result = _audit(path, admission)
    assert result["status"] == "replay-mismatch"
    assert "reference" not in result


def test_failed_publication_consumes_slot_and_preserves_original_refusal(
    tmp_path: Path,
    admission: CaptureAdmission,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = RefusalRecorder(admission, tmp_path)
    target = tmp_path / _CAPTURE
    observed: list[bytes] = []

    def no_link(
        source: str | Path,
        destination: str | Path,
        *,
        follow_symlinks: bool,
    ) -> None:
        assert not follow_symlinks
        assert not target.exists()
        assert Path(destination) == target
        observed.append(Path(source).read_bytes())
        raise OSError("artificial link failure")

    armed = _callback(_Bodies(_CONSTRUCTION), recorder)
    expected = _error_signature(_callback(_Bodies(_CONSTRUCTION)))
    with monkeypatch.context() as patch:
        patch.setattr(tnw_refusal_capture.os, "link", no_link)
        assert _error_signature(armed) == expected
        assert _error_signature(armed) == expected
    assert recorder.status == "capture-error"
    assert (
        len(observed) == 1
        and json.loads(observed[0])["replay"][-1]["value"] == "dot_TW"
    )
    assert not list(tmp_path.iterdir())


def test_publication_refuses_occupied_path_without_overwriting(
    tmp_path: Path,
    admission: CaptureAdmission,
) -> None:
    recorder = RefusalRecorder(admission, tmp_path)
    target = tmp_path / _CAPTURE
    target.write_bytes(b"not ours")
    expected = _error_signature(_callback(_Bodies(_CONSTRUCTION)))
    assert _error_signature(_callback(_Bodies(_CONSTRUCTION), recorder)) == expected
    assert recorder.status == "capture-error"
    assert target.read_bytes() == b"not ours"
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize(
    ("craft", "central"),
    [
        (_SIGNED[:5], _ZERO),
        ((_MAX, 0.0, 0.0, 1.0, 2.0, 3.0), (-_MAX, 0.0, 0.0, 0.0, 0.0, 0.0)),
        (RuntimeError("artificial missing getter"), _ZERO),
    ],
)
def test_non_basis_errors_have_no_complete_sidecar(
    tmp_path: Path,
    admission: CaptureAdmission,
    craft: tuple[float, ...] | BaseException,
    central: tuple[float, ...],
) -> None:
    recorder = RefusalRecorder(admission, tmp_path)
    expected = _error_signature(_callback(_Bodies(craft, central)))
    assert _error_signature(_callback(_Bodies(craft, central), recorder)) == expected
    assert not list(tmp_path.iterdir())


def test_later_thrust_mapping_refusal_is_outside_basis_capture(
    tmp_path: Path,
    admission: CaptureAdmission,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def later_failure(basis: object, direction: object) -> trajectory.Vector3:
        raise ValueError("artificial mapper refusal")

    recorder = RefusalRecorder(admission, tmp_path)
    monkeypatch.setattr(trajectory, "_map_tnw_direction_to_inertial", later_failure)
    assert _error_signature(_callback(_Bodies(_SIGNED), recorder)) == _error_signature(
        _callback(_Bodies(_SIGNED)),
    )
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "defect", ["truncated-trace", "missing-words", "forged-dot", "signed-zero"]
)
def test_offline_classification_withholds_attribution_for_modified_capture(
    tmp_path: Path,
    admission: CaptureAdmission,
    defect: str,
) -> None:
    path = _report(
        tmp_path, admission, _RADIAL if defect == "signed-zero" else _CONSTRUCTION
    )
    record = _json(path)
    if defect == "truncated-trace":
        del record["replay"][-2:]
        expected = "insufficient-evidence"
    elif defect == "missing-words":
        record["relative_si_hex"] = None
        expected = "insufficient-evidence"
    elif defect == "forged-dot":
        record["replay"][-2]["value"] = (0.0).hex()
        expected = "replay-mismatch"
    else:
        record["relative_si_hex"][1] = (0.0).hex()
        expected = "replay-mismatch"
    raw = encode(record)
    result = audit_capture(raw, admission=admission, expected_sha256=_sha(raw))
    assert result["status"] == expected
    assert "reference" not in result


def test_recorder_is_scoped_to_one_admitted_callback_and_frame(
    tmp_path: Path,
    admission: CaptureAdmission,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = RefusalRecorder(admission, tmp_path)
    wrong_candidate = _callback(
        _Bodies(_CONSTRUCTION), recorder, candidate="other-candidate"
    )
    _error_signature(wrong_candidate)
    wrong_frame = _Bodies(_CONSTRUCTION)
    monkeypatch.setattr(wrong_frame, "global_frame_origin", lambda: "Mars")
    _error_signature(_callback(wrong_frame, recorder))
    assert not list(tmp_path.iterdir())

    accepted = _callback(_Bodies(_CONSTRUCTION), recorder)
    other = _callback(_Bodies(_EVALUATION), recorder)
    _error_signature(other)
    assert not list(tmp_path.iterdir())
    _error_signature(accepted)
    assert _audit(tmp_path / _CAPTURE, admission)["reference"]["findings"] == [
        "axis-construction-defect"
    ]


@pytest.mark.parametrize(
    "defect",
    ["partial", "capture-sha", "admission-sha", "other-evaluation", "swapped-getter"],
)
def test_cold_audit_refuses_corrupt_or_untrusted_artifacts(
    tmp_path: Path,
    admission: CaptureAdmission,
    defect: str,
) -> None:
    path = _report(tmp_path, admission, _CONSTRUCTION)
    capture_digest = admission_digest = None
    if defect == "partial":
        partial = tmp_path / ".tnw-refusal-qualifier.tmp"
        partial.write_bytes(path.read_bytes()[:64])
        path = partial
    elif defect == "capture-sha":
        capture_digest = _sha(b"different capture")
    elif defect == "admission-sha":
        admission_digest = _sha(b"different admission")
    elif defect == "other-evaluation":
        admission = replace(admission, evaluation_id="different-evaluation")
    elif defect == "swapped-getter":
        mixed = _json(path)
        other_run = tmp_path / "other-run"
        other_run.mkdir()
        other = _json(
            _report(
                other_run,
                replace(admission, evaluation_id="different-evaluation"),
                _CONSTRUCTION,
            )
        )
        for field in ("callback_ordinal", "epoch_tdb_s_hex", "native_epoch_key"):
            assert mixed["invocation"][field] == other["invocation"][field]
        mixed["central"] = other["central"]
        path = tmp_path / "mixed.json"
        path.write_bytes(encode(mixed))
    receipt = tmp_path / "audit.json"
    command = _audit_command(
        path,
        _write_admission(tmp_path / "admission.json", admission),
        receipt,
        capture_digest=capture_digest,
        admission_digest=admission_digest,
    )
    assert command.returncode == 2, command.stderr
    assert not receipt.exists()


_EXIT_AFTER_REFUSAL = """
import importlib.abc
import json
import os
from pathlib import Path
import sys

class NoNative(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.', 1)[0] in ('tudatpy', 'spiceypy'):
            raise AssertionError(f'artificial callback imported {fullname}')

sys.meta_path.insert(0, NoNative())
from space_nav import trajectory
from space_nav.errors import TrajectoryRefinementError
from space_nav.research_e31.tnw_refusal_capture import RefusalRecorder
from space_nav.research_e31.tnw_refusal_contract import CaptureAdmission

class Body:
    def __init__(self, value):
        self.state = value

class Bodies:
    def get(self, name):
        if name == trajectory.SPACECRAFT_BODY_NAME:
            return Body(tuple(json.loads(sys.argv[3])))
        if name == 'Mars':
            return Body((0.0,) * 6)
        raise AssertionError(f'unexpected body {name}')
    def global_frame_origin(self):
        return 'SSB'
    def global_frame_orientation(self):
        return 'J2000'

admission = CaptureAdmission.from_bytes(Path(sys.argv[1]).read_bytes())
recorder = RefusalRecorder(admission, Path(sys.argv[2]))
callback = trajectory._build_tnw_direction_callback(
    admission.candidate_id, Bodies(), 'arrival', -0.17, 0.31,
    refusal_recorder=recorder,
)
try:
    callback(100.0)
except TrajectoryRefinementError:
    os._exit(73)
raise AssertionError('artificial callback unexpectedly accepted')
"""


def test_committed_sidecar_survives_abrupt_child_exit_and_cold_audit(
    tmp_path: Path,
    admission: CaptureAdmission,
) -> None:
    run = tmp_path / "run"
    run.mkdir()
    authority = _write_admission(tmp_path / "admission.json", admission)
    child = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            _EXIT_AFTER_REFUSAL,
            str(authority),
            str(run),
            json.dumps(_EVALUATION),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert child.returncode == 73, child.stderr
    path, receipt = run / _CAPTURE, tmp_path / "audit.json"
    assert list(run.iterdir()) == [path]
    result = _audit_command(path, authority, receipt)
    assert result.returncode == 0, result.stderr
    saved = _json(receipt)
    assert saved["status"] == "reproduced"
    assert saved["reference"]["findings"] == ["guard-evaluation-rounding"]
