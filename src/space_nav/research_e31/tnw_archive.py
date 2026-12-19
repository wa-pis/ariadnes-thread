"""Read the two ADR0422 cutoff controls without reconstructing the failed callback."""

from __future__ import annotations

import hashlib
import io
import json
import math
import stat
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile

_ARCHIVE_DIR = Path("docs/adr/experiments")
_CAPSULE = "0422-e31-450-kg-evidence.zip"
_OUTCOME = "0422-e31-450-kg-outcome.json"
_CAPSULE_HASH = "14a335a85baad7097e1988d0161583049bf466234c4c73bb7c6d8efe27ab3b7e"
_OUTCOME_HASH = "15ffa7a238537a6395da679b3791529486678078ff26a0130288c8e94d380f59"
_CAPSULE_BYTES = 201900
_OUTCOME_BYTES = 2504
_RUN_INPUT = "run/input.json"
_STDERR = "run.stderr.log"
_RECORDS = tuple(f"run/records/{i:012d}.json" for i in range(7))
_MEMBER_COUNT = 24
_CANDIDATE = "d0001-t0035"
_SCENARIO = "e31-dry450-fixed-geometry-v1"
_CUTOFF = "0x1.ded341cb4c44bp+29"
_PROBE_IGNITION = "0x1.ded302754a509p+29"
_CALLBACK_LABEL = "1004169094.6318852"
_TERMINATION_LABEL = "1004169094.631877"
_LABELS = [
    "departure-ignition",
    "departure-cutoff",
    "arrival-ignition",
    "arrival-cutoff",
]
_GUARD_LINE = (
    f"TrajectoryRefinementError: Candidate '{_CANDIDATE}' failed during finite-burn-guidance: "
    f"arrival burn relative to Mars at TDB epoch {_CALLBACK_LABEL}: "
    "TNW basis axes must be mutually orthogonal"
)
_TERMINATION_LINE = (
    f"Error, propagation terminated at t={_TERMINATION_LABEL}, "
    "returning propagation data up to current time."
)


def _require(condition: bool, subject: str) -> None:
    if not condition:
        raise ValueError(f"TNW archive: {subject}")


def _receipt(path: str, data: bytes) -> dict[str, Any]:
    return {
        "path": path,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }


def _pinned(repository: Path, name: str, length: int, sha256: str) -> bytes:
    root = repository.absolute()
    path = root / _ARCHIVE_DIR / name
    _require(
        root.resolve(strict=True) == root and root.is_dir(), "ambiguous repository path"
    )
    _require(
        path.resolve(strict=True) == path and stat.S_ISREG(path.lstat().st_mode),
        f"not a regular in-repository artifact: {name}",
    )
    with path.open("rb") as stream:
        raw = stream.read(length + 1)
    _require(
        _receipt(name, raw) == {"path": name, "bytes": length, "sha256": sha256},
        f"pinned digest/size changed: {name}",
    )
    return raw


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        _require(key not in result, f"repeated JSON key: {key}")
        result[key] = value
    return result


def _json(raw: bytes) -> Any:
    return json.loads(raw, object_pairs_hook=_unique_pairs)


def _members(raw: bytes) -> dict[str, bytes]:
    with ZipFile(io.BytesIO(raw)) as archive:
        manifest = _json(archive.read("manifest.json"))
        entries = archive.infolist()
        names = {entry.filename for entry in entries}
        receipts = manifest["members"]
        _require(
            manifest["schema"] == "ariadna-e31-retained-evidence-v1"
            and len(entries) == len(names) == _MEMBER_COUNT
            and names - {"manifest.json"} == set(receipts)
            and all(
                not entry.is_dir() and not stat.S_ISLNK(entry.external_attr >> 16)
                for entry in entries
            ),
            "capsule manifest inventory",
        )
        members = {}
        for name, receipt in receipts.items():
            _require(
                archive.getinfo(name).file_size == receipt["bytes"],
                f"member size: {name}",
            )
            member = archive.read(name)
            actual = _receipt(name, member)
            _require(actual == {"path": name, **receipt}, f"member receipt: {name}")
            members[name] = member
        return members


def _word(value: Any) -> str:
    _require(
        type(value) is float and math.isfinite(value), "expected finite binary64 value"
    )
    return value.hex()


def _state(values: Any) -> list[str]:
    _require(isinstance(values, list) and len(values) == 6, "unexpected state width")
    return [_word(value) for value in values]


def _mars_state(data: dict[str, bytes]) -> list[str]:
    run = _json(data[_RUN_INPUT])
    bundle = run["bundle"]
    context = bundle["inputs"]["context"]
    goal = bundle["goal"]
    target, candidate = context["target_state"], context["candidate"]
    _require(
        run["scenario_id"] == bundle["scenario_id"] == _SCENARIO
        and candidate["candidate_id"] == _CANDIDATE
        and context["time_scale"] == "TDB seconds since J2000"
        and goal["boundary"] == "f0-free-mars-phase-v1"
        and (goal["time_scale"], goal["position_unit"], goal["velocity_unit"])
        == ("TDB", "m", "m/s")
        and context["origin"] == target["origin"] == goal["origin"] == "SSB"
        and context["orientation"]
        == target["orientation"]
        == goal["orientation"]
        == "J2000"
        and target["label"] == "arrival-cutoff"
        and _word(candidate["arrival_epoch_tdb_s"])
        == _word(target["epoch_tdb_s"])
        == _word(goal["epoch_tdb_s"])
        == _CUTOFF,
        "Mars goal candidate, frame, units or cutoff binding",
    )
    return _state(goal["body_state_si"])


def _payload(data: dict[str, bytes], index: int, kind: str) -> dict[str, Any]:
    record = _json(data[_RECORDS[index]])
    _require(
        record["kind"] == kind and record["sequence"] == index, "wrong journal record"
    )
    return record["payload"]


def _control(
    data: dict[str, bytes],
    index: int,
    tier: str,
    mars: list[str],
) -> dict[str, Any]:
    payload = _payload(data, index, "native-completed")
    row = payload["row"]
    role = f"seed-{tier}"
    native = f"precision-fixed-origin-rkdp87-{tier}-v1"
    ledger = row["origin_ledger"]
    arrival = ledger["arcs"][-1]
    epochs = [_word(value) for value in row["boundary_epochs_tdb_s"]]
    state = _state(row["final_state_si"])
    _require(
        row["role"] == role
        and row["outcome"] == "completed"
        and row["e31_profile"] == row["e31_actual_profile"] == native
        and ledger["global_origin"] == row["environment_inventory"]["origin"] == "SSB"
        and ledger["orientation"]
        == row["environment_inventory"]["orientation"]
        == "J2000"
        and arrival["arc"] == "arrival-burn"
        and row["boundary_labels"] == _LABELS
        and len(epochs) == len(row["boundary_states_si"]) == len(_LABELS)
        and arrival["terminal_epoch_tdb_s_hex"] == epochs[-1] == _CUTOFF
        and row["e31_native_epochs"]
        == [{"actual": word, "scheduled": word} for word in epochs]
        and _state(row["boundary_states_si"][-1]) == state,
        f"unproven arrival cutoff: {role}",
    )
    return {
        "role": f"{role}-cutoff",
        "evidence_role": "archived-cutoff-control",
        "candidate_id": _CANDIDATE,
        "profile": native,
        "burn": "arrival",
        "central_body": "Mars",
        "epoch_tdb_s_hex": _CUTOFF,
        "origin": "SSB",
        "orientation": "J2000",
        "time_scale": "TDB",
        "position_unit": "m",
        "velocity_unit": "m/s",
        "spacecraft_si_hex": state,
        "central_si_hex": mars.copy(),
        "record": _receipt(_RECORDS[index], data[_RECORDS[index]]),
        "central_record": _receipt(_RUN_INPUT, data[_RUN_INPUT]),
    }


def _failure(data: dict[str, bytes], first_error: str) -> dict[str, Any]:
    index = 5
    payload = _payload(data, index, "native-failed")
    row = payload["row"]
    arrival = row["origin_ledger"]["arcs"][-1]
    lines = data[_STDERR].decode("utf-8").splitlines()
    native = "precision-fixed-origin-rkdp87-t2-v1"
    _require(
        row["role"] == "probe-t2"
        and row["outcome"] == "aborted"
        and row["e31_profile"] == row["e31_actual_profile"] == native
        and row["boundary_labels"]
        == row["boundary_states_si"]
        == row["boundary_epochs_tdb_s"]
        == []
        and "final_state_si" not in row
        and "accepted_step_trace" not in row
        and payload["observation"] is None
        and payload["error"] == first_error
        and arrival["arc"] == "arrival-burn"
        and len(row["e31_native_epochs"]) == 3
        and row["e31_native_epochs"][-1]
        == {"actual": _PROBE_IGNITION, "scheduled": _PROBE_IGNITION}
        and arrival["initial_epoch_tdb_s_hex"] == _PROBE_IGNITION
        and arrival["terminal_local_state_si_hex"] is None
        and "terminal_epoch_tdb_s_hex" not in arrival
        and lines.count(_GUARD_LINE) == lines.count(_TERMINATION_LINE) == 1,
        "unproven retained TNW failure",
    )
    return {
        "status": "insufficient-evidence",
        "reason": "same-callback-operands-absent",
        "candidate_id": _CANDIDATE,
        "role": "probe-t2",
        "profile": native,
        "burn": "arrival",
        "central_body": "Mars",
        "callback_epoch_tdb_s_hex": float(_CALLBACK_LABEL).hex(),
        "termination_epoch_tdb_s_hex": float(_TERMINATION_LABEL).hex(),
        "epoch_provenance": "printed-labels-only",
        "guard_error": _GUARD_LINE,
        "first_error": first_error,
        "record": _receipt(_RECORDS[index], data[_RECORDS[index]]),
        "stderr": _receipt(_STDERR, data[_STDERR]),
        "missing_operands": [
            "callback-ordinal",
            "callback-native-epoch-key",
            "spacecraft-getter-state",
            "mars-getter-state",
            "relative-state",
            "constructed-axes",
            "failing-axis-pair-and-dot",
        ],
    }


def read_controls(repository: Path) -> dict[str, Any]:
    """Bind the two saved cutoff pairs and retain the historical evidence gap."""
    try:
        raw = _pinned(repository, _OUTCOME, _OUTCOME_BYTES, _OUTCOME_HASH)
        capsule = _pinned(repository, _CAPSULE, _CAPSULE_BYTES, _CAPSULE_HASH)
        outcome = _json(raw)
        _require(
            outcome["stage"] == "E31.3"
            and outcome["scenario"] == _SCENARIO
            and outcome["status"] == "partial-failed"
            and outcome["evidence"]
            == {**_receipt(_CAPSULE, capsule), "members": _MEMBER_COUNT},
            "retained outcome and capsule disagree",
        )
        data = _members(capsule)
        mars = _mars_state(data)
        return {
            "source": {
                "capsule": {
                    **outcome["evidence"],
                    "path": (_ARCHIVE_DIR / _CAPSULE).as_posix(),
                },
                "outcome": _receipt((_ARCHIVE_DIR / _OUTCOME).as_posix(), raw),
            },
            "controls": [_control(data, 1, "t2", mars), _control(data, 3, "t3", mars)],
            "historical_failure": _failure(data, outcome["first_error"]),
        }
    except (OSError, KeyError, TypeError, IndexError, RuntimeError, BadZipFile) as exc:
        raise ValueError(
            "TNW archive: unreadable or unverifiable retained evidence"
        ) from exc
