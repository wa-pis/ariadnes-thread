"""Saved-only E45 ignition contract: SI, SSB/J2000, TDB seconds since J2000.

This module authenticates the accepted historical point and independently
serializes its fixed schedule.  It imports no scientific backend.  Prior
qualification bytes are numerical oracles, never fresh dispatch authority.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from fractions import Fraction
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path, PurePosixPath
import struct
import sys
from typing import Any

from ..research_precision_profiles import get_profile

CaseData = dict[str, Any]
METHOD_ID = "hour-checkpoint-ignition-rebaseline-v1"
DESIGN_PATH = "docs/adr/experiments/0452-ignition-rebaseline-design.json"
DESIGN_SHA256 = "a3ac08c957550a191c1ad9b9cb6e36f52594644f78f1d10a31e3659f5ba3e905"
PLAN_PATH = "docs/adr/experiments/0452-ignition-plan.json.gz"
PLAN_SHA256 = "1933c97fa912f3f46831abad0c8d7d8de26cd888a133a7f63aa7f40b2e49581d"
PLAN_RAW_SHA256 = "dbff439062c31509fc693f2377a61b4736448020b18f11efd1382c0d475da8cb"
TRIAL_PATH = "docs/adr/experiments/0445/campaign/observations/case-00000030/pair/trial.json"
TRIAL_SHA256 = "e8a980c426dc52d546cb2ad65c8777d3a643532020dddd027523a344d9d60f78"
RETENTION_PATH = "docs/adr/experiments/0445/retention.json"
RETENTION_SHA256 = "1258c686886de592781d6fc4621d06cf9dd255b07bc9616983b7521b62736c86"
BASE_REVISION = "684f8f5a97c3ad73d42d0c178634a27d6c39f77e"
PRIOR_E43_PATH = "docs/adr/experiments/0448-native-terminal-qualification.json"
PRIOR_E43_SHA256 = "8661907e2be42a7f32758950031bdb632f001299f07af66accc7d66a534712f4"
PRIOR_E44_PATH = "docs/adr/experiments/0450-checkpoint-qualification.json"
PRIOR_E44_SHA256 = "c33a1904efc14dbe060de83678040a8ad159400986cd932ea01d9fdd9f3fba21"
PROFILE_IDS = (
    "precision-fixed-origin-rkdp87-t2-v1", "precision-fixed-origin-rkdp87-t3-v1",
)
SEGMENTS_PER_PROFILE = 4398
CONTROL_INPUTS_PATH = "docs/adr/experiments/0452-ignition-controlled-inputs.json"
CONTROL_INPUTS_SHA256 = "a00b662a38fd43d11917c1a3075a6c871a38859949383ba620ed55984578c8b1"

_TRIAL: CaseData = {
    "analytic_reserve_kg": 189.25153836297994,
    "controls_hex": ["0x1.41b2f769cf0e0p-2", "0x1.d0ad2c80276eap-3",
                     "0x1.4950850577bb1p+11", "0x1.8da8124947cdfp+1",
                     "-0x1.d0ad62325447ep-3", "0x1.89b9d2107f326p+11"],
    "elevation_margins_rad": [1.3439035239261006, 1.3439031238597483],
    "epochs": ["0x1.d3de1f6af5aacp+29", "0x1.d3de71bf16ec2p+29",
               "0x1.d3e8ab6af5aacp+29", "0x1.db69bbe53b553p+29",
               "0x1.db6a1e53afd95p+29"],
    "phase_hex": "0x1.8da7ff24b2942p+1",
    "time_margins_s": [2634.516237974167, 83765.48376202583,
                       15737359.28401649, 3149.806892633438],
}


class IgnitionContractError(ValueError):
    """Saved inputs do not describe the prospectively frozen accepted recipe."""


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise IgnitionContractError(f"E45: {message}")


def encode(value: object) -> bytes:
    """Canonical design JSON, including the original indented newline form."""
    try:
        return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True,
                           allow_nan=False) + "\n").encode("ascii")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise IgnitionContractError("E45: expected finite JSON data") from exc


def digest(value: object) -> str:
    return sha256(encode(value)).hexdigest()


def _same(left: object, right: object) -> bool:
    return encode(left) == encode(right)


def _map(value: object, label: str) -> CaseData:
    _need(type(value) is dict and all(type(k) is str for k in value), f"{label} must be an object")
    return value  # type: ignore[return-value]


def _word(value: object) -> float:
    _need(type(value) is str, "expected canonical binary64 word")
    try:
        result = float.fromhex(value)  # type: ignore[arg-type]
    except ValueError as exc:
        raise IgnitionContractError("E45: invalid binary64 word") from exc
    _need(math.isfinite(result) and result.hex() == value, "noncanonical binary64 word")
    return result


def _words(value: object, size: int) -> list[str]:
    _need(type(value) is list and len(value) == size, "state/command word count differs")
    for item in value:
        _word(item)
    return value  # type: ignore[return-value]


def _constructor(word: str) -> CaseData:
    exact = Fraction(_word(word))
    _need(abs(exact) <= 2**42, "epoch outside qualified constructor range")
    hours = exact // 3600
    _need(math.floor(float(exact) / 3600.0) == hours, "constructor division floor differs")
    seconds = exact - hours * 3600
    scalar = float(seconds)
    _need(Fraction(scalar) == seconds and 0 <= seconds < 3600,
          "constructor remainder is not lossless")
    return {"full_hours": hours, "seconds_into_hour_hex": scalar.hex()}


def _segment(index: int) -> CaseData:
    _need(type(index) is int and 0 <= index < SEGMENTS_PER_PROFILE, "segment index differs")
    epochs = _TRIAL["epochs"]
    if index == 0:
        logical, coast, slot, kind = "departure-burn", 0, 0, "original-burn"
        start, stop = epochs[:2]
    else:
        day = index <= 24
        coast = index if day else index - 24
        logical, slot = ("day-coast", 1) if day else ("transit-coast", 3)
        last = 24 if day else 4373
        first_hour = 272554 if day else 272577
        start = (epochs[1] if day else epochs[2]) if coast == 1 else float(
            (first_hour + coast - 2) * 3600).hex()
        stop = (epochs[2] if day else epochs[3]) if coast == last else float(
            (first_hour + coast - 1) * 3600).hex()
        kind = "final-same-hour-even" if coast == last else "exact-hour"
    _need(Fraction(_word(stop)) > Fraction(_word(start)), "nonpositive segment")
    native = _constructor(stop)
    if kind == "final-same-hour-even":
        remainder = _word(native["seconds_into_hour_hex"])
        _need(struct.unpack(">Q", struct.pack(">d", remainder))[0] % 2 == 0,
              "partial native remainder is not even")
        _need(_constructor(start)["full_hours"] == native["full_hours"],
              "partial segment crosses native hours")
    return {"index": index, "logical_arc": logical,
            "name": logical if index == 0 else f"{logical}-{coast:04d}",
            "coast_ordinal": coast, "origin_slot": slot,
            "start_epoch_tdb_s_hex": start, "end_epoch_tdb_s_hex": stop,
            "endpoint_kind": kind, "target_native": native}


def plan(trial: Mapping[str, Any]) -> CaseData:
    """Return the exact immutable design serialization, never execution authority."""
    _need(_same(_map(trial, "trial"), _TRIAL), "accepted case30/31 trial differs")
    return {"execution_authority": False, "method_id": METHOD_ID,
            "native_attempts_if_both_profiles_complete": 8796,
            "physical_validation": False, "profiles": list(PROFILE_IDS),
            "schema": "ariadna-e45-ignition-rebaseline-plan-design-v1",
            "segments": [_segment(i) for i in range(SEGMENTS_PER_PROFILE)],
            "segments_per_complete_profile": SEGMENTS_PER_PROFILE,
            "target_closure": False, "trial": deepcopy(_TRIAL)}


def validate_segment(value: Mapping[str, Any]) -> CaseData:
    """Validate one exact row in constant work, without rebuilding the plan."""
    item = _map(value, "segment")
    expected = _segment(item.get("index"))
    _need(_same(item, expected), "segment differs from the frozen schedule")
    return expected


def validate_plan(value: Mapping[str, Any]) -> CaseData:
    """Reject omitted/reordered/extra rows, typed aliases and metadata changes."""
    item = _map(value, "plan")
    expected = plan(item.get("trial"))
    _need(_same(item, expected), "plan differs from the frozen design")
    return expected


CONTINUATION_METHOD_ID = "verified-control-hour-checkpoint-continuation-v1"


def trial_plan(trial: Mapping[str, Any]) -> CaseData:
    """Construct an exact variable-control hour plan within the fixed mission.

    This is static clock/topology admission, not physical source authority or
    a substitute for the actual native predecessor-domain and force guards.
    Epochs are canonical binary64 TDB seconds since J2000; controls use SI.
    """
    item = _map(trial, "continuation trial")
    _need(set(item) == set(_TRIAL), "continuation trial fields differ")
    epoch_words = _words(item["epochs"], 5)
    controls = tuple(_word(w) for w in _words(item["controls_hex"], 6))
    epochs = tuple(_word(w) for w in epoch_words)
    start, cutoff, day, ignition, finish = epochs
    _need(all(a < b for a, b in zip(epochs, epochs[1:], strict=False)),
          "continuation mission epochs are not strictly ordered")
    _need([epoch_words[k] for k in (0, 2, 4)] == [_TRIAL["epochs"][k] for k in (0, 2, 4)],
          "continuation fixed mission dates differ")
    _need(start + controls[2] == cutoff and finish - controls[5] == ignition
          and controls[2] > 0 and controls[5] > 0,
          "continuation represented burn boundaries differ")
    _need(all(-math.pi <= controls[k] < math.pi for k in (0, 3))
          and all(abs(controls[k]) <= math.pi/2 for k in (1, 4))
          and 0 <= _word(item["phase_hex"]) < math.tau,
          "continuation angle domain differs")
    for key, size in (("time_margins_s", 4), ("elevation_margins_rad", 2)):
        value = item[key]
        _need(type(value) is list and len(value) == size
              and all(type(x) in (int, float) and math.isfinite(x) for x in value),
              f"continuation {key} must contain finite values")
    _need(_same(item["time_margins_s"], [b-a for a, b in zip(epochs, epochs[1:], strict=False)])
          and _same(item["elevation_margins_rad"], [math.pi/2-abs(controls[k]) for k in (1, 4)]),
          "continuation represented margins differ")
    reserve = item["analytic_reserve_kg"]
    _need(type(reserve) in (int, float) and math.isfinite(reserve) and reserve > 0,
          "continuation analytic reserve is not positive finite")
    for word in epoch_words:
        _constructor(word)
    segments: list[CaseData] = []

    def append(logical: str, ordinal: int, slot: int, at: float, end: float, kind: str) -> None:
        native = _constructor(end.hex())
        if kind == "final-same-hour-even":
            remainder = _word(native["seconds_into_hour_hex"])
            _need(0 < remainder < 3600 and struct.unpack(">Q", struct.pack(">d", remainder))[0] % 2 == 0
                  and _constructor(at.hex())["full_hours"] == native["full_hours"],
                  "continuation partial native endpoint is outside same-hour even domain")
        elif kind == "exact-hour":
            _need(native["seconds_into_hour_hex"] == 0.0.hex(), "continuation hour endpoint differs")
        _need(at < end, "continuation nonpositive segment")
        segments.append({"index": len(segments), "logical_arc": logical,
            "name": logical if ordinal == 0 else f"{logical}-{ordinal:04d}",
            "coast_ordinal": ordinal, "origin_slot": slot,
            "start_epoch_tdb_s_hex": at.hex(), "end_epoch_tdb_s_hex": end.hex(),
            "endpoint_kind": kind, "target_native": native})

    append("departure-burn", 0, 0, start, cutoff, "original-burn")
    for logical, slot, at, end in (("day-coast", 1, cutoff, day), ("transit-coast", 3, day, ignition)):
        cursor = at
        next_hour = Fraction(at)//3600+1
        ordinal = 1
        while Fraction(next_hour*3600) < Fraction(end):
            stop = float(next_hour*3600)
            _need(Fraction(stop) == next_hour*3600, "continuation hour endpoint is not representable")
            append(logical, ordinal, slot, cursor, stop, "exact-hour")
            cursor, next_hour, ordinal = stop, next_hour+1, ordinal+1
        kind = "exact-hour" if Fraction(end) % 3600 == 0 else "final-same-hour-even"
        append(logical, ordinal, slot, cursor, end, kind)
    size = len(segments)
    return {"execution_authority": False, "method_id": CONTINUATION_METHOD_ID,
            "native_attempts_if_both_profiles_complete": 2*size,
            "physical_validation": False, "profiles": list(PROFILE_IDS),
            "schema": "ariadna-e46-control-hour-plan-v1", "segments": segments,
            "segments_per_complete_profile": size, "target_closure": False,
            "trial": deepcopy(item)}


def validate_trial_plan(value: Mapping[str, Any]) -> CaseData:
    """Independently rebuild the variable-control clock plan before dispatch."""
    item = _map(value, "continuation plan")
    expected = trial_plan(item.get("trial"))
    _need(_same(item, expected), "continuation plan differs from its trial")
    return expected


def validate_trial_segment(value: Mapping[str, Any], admitted_plan: Mapping[str, Any]) -> CaseData:
    """Compare one row in constant work to an already admitted immutable plan.

    The caller must bind the full plan with ``validate_trial_plan`` once before
    iterating, retain it privately, and never mutate its admitted row inventory.
    """
    item = _map(value, "continuation segment")
    index = item.get("index")
    _need(type(index) is int and 0 <= index < len(admitted_plan["segments"]),
          "continuation segment index differs")
    expected = admitted_plan["segments"][index]
    _need(_same(item, expected), "continuation segment differs from admitted plan")
    return deepcopy(expected)


def profile_settings(profile: str, *, coast: bool) -> CaseData:
    """Return the exact original profile words for burn or either logical coast."""
    roles = {"T2": PROFILE_IDS[0], "T3": PROFILE_IDS[1]}
    _need(type(profile) is str and type(coast) is bool, "profile/coast types differ")
    identity = roles.get(profile, profile)
    _need(identity in PROFILE_IDS, "unknown ignition profile")
    return get_profile(identity).settings_for("coast" if coast else "departure-burn")


def _safe_file(root: Path, name: str) -> Path:
    _need(type(name) is str and bool(name) and "\\" not in name, "unsafe retained path")
    relative = PurePosixPath(name)
    _need(not relative.is_absolute() and relative.as_posix() == name
          and all(p not in (".", "..") for p in relative.parts), "unsafe retained path")
    _need(root.is_dir() and not root.is_symlink(), "linked or missing evidence root")
    current = root
    for part in relative.parts:
        current /= part
        _need(not current.is_symlink(), "linked retained component")
    _need(current.is_file(), f"missing saved file: {name}")
    return current


def _file_sha256(path: Path) -> str:
    result = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def _pin(repo: Path, name: str, pin: str) -> Path:
    path = _safe_file(repo, name)
    _need(_file_sha256(path) == pin, f"saved digest differs: {name}")
    return path


def _read(path: Path, *, compressed: bool = False) -> CaseData:
    raw = gzip.decompress(path.read_bytes()) if compressed else path.read_bytes()
    try:
        value = _map(json.loads(raw), str(path))
    except (ValueError, UnicodeError) as exc:
        raise IgnitionContractError(f"E45: invalid saved JSON: {path.name}") from exc
    _need(encode(value) == raw, f"noncanonical saved JSON: {path.name}")
    return value


def _float_words(value: object) -> object:
    if type(value) is float:
        _need(math.isfinite(value), "nonfinite historical settings")
        return value.hex()
    if type(value) is dict:
        return {key: _float_words(item) for key, item in value.items()}
    if type(value) is list:
        return [_float_words(item) for item in value]
    return value


def _reference(
    repo: Path, role: str, design: CaseData, trial: CaseData,
) -> CaseData:
    reference = design["references"][role]
    case = 30 if role == "T2" else 31
    root = f"docs/adr/experiments/0445/campaign/observations/case-{case:08d}"
    context = _read(_safe_file(repo, f"{root}/context.json"))
    record = _read(_safe_file(repo, f"{root}/case.json"))
    observation = _read(_safe_file(repo, f"{root}/observation.json"))
    profile = _read(_safe_file(repo, f"{root}/pair/left/profile.json"))
    identity = PROFILE_IDS[0 if role == "T2" else 1]
    _need(reference["case"] == case and reference["profile"] == identity
          and _same(reference["trial"], trial) and _same(record["trial"], trial)
          and _same(observation["trial"], trial), "historical role/trial differs")
    _need(record["context_sha256"] == reference["original_context_sha256"]
          == digest(context) and _same(reference["old_source_pins"], context["manifest"]["sources"]),
          "historical context/source lineage differs")
    _need(profile["profile"] == observation["profile"] == identity
          and profile["status"] == observation["status"] == "complete"
          and profile["error"] is None and observation["eligible"] is True,
          "historical profile is not complete and eligible")
    seed = context["seed"]
    resources = seed["resources"]
    _need(seed["candidate_id"] == "d0004-t0001"
          and seed["initial_mass_kg_hex"] == float(2000).hex()
          and seed["dry_mass_kg_hex"] == float(500).hex()
          and resources["position_unit"] == "m" and resources["velocity_unit"] == "m/s"
          and resources["time_scale"] == "TDB seconds since J2000"
          and resources["aberration"] == "NONE"
          and digest(resources) == seed["resources_sha256"], "historical scientific conventions differ")
    burn = None
    endpoints = {}
    for index, (logical, field) in enumerate((
        ("departure-burn", "burn_end7_hex"), ("day-coast", "day_end7_hex"),
        ("transit-coast", "ignition_end7_hex"),
    )):
        arc = _read(_safe_file(repo, f"{root}/pair/left/arc-{index}.json.gz"), compressed=True)
        _need(arc["name"] == logical and arc["complete"] is True and arc["attempted"] is True
              and arc["first_rejected"] is None
              and _same(arc["end"], _words(reference[field], 7))
              and _same(arc["end"], arc["history"][-1]["vehicle"]),
              "historical left endpoint differs")
        endpoints[logical] = arc["end"]
        settings = design["integrator_settings_by_profile_and_logical_arc"][role][logical]
        _need(settings["source_path"] == f"{root}/pair/left/arc-{index}.json.gz"
              and settings["sha256"] == design["pins"][settings["source_path"]]
              and _same(arc["settings"], settings["settings"])
              and _same(_float_words(arc["settings"]), settings["settings_float_words"])
              and _same(arc["settings"], profile_settings(role, coast=index != 0)),
              "historical/native profile settings differ")
        begin, end = trial["epochs"][index:index + 2]
        _need(_same(arc["native_epochs"], [
            {"actual": begin, "scheduled": begin}, {"actual": end, "scheduled": end}]),
            "historical native epoch words differ")
        if index == 0:
            burn = arc
    right = _read(_safe_file(repo, f"{root}/pair/right/arc.json.gz"), compressed=True)
    reverse_settings = profile_settings(role, coast=False)
    reverse_settings["initial_step_s"] = -reverse_settings["initial_step_s"]
    _need(right["profile"] == identity and right["status"] == "complete"
          and right["attempted"] is True and right["error"] is None
          and _same(right["entry"], _words(reference["reverse_entry7_hex"], 7))
          and _same(right["end"], _words(reference["reverse_ignition7_hex"], 7))
          and _same(right["end"], right["history"][-1]["vehicle"])
          and _same(right["settings"], reverse_settings)
          and _same(right["epochs"], [
              {"actual": trial["epochs"][4], "scheduled": trial["epochs"][4]},
              {"actual": trial["epochs"][3], "scheduled": trial["epochs"][3]}]),
          "historical saved-right endpoint differs")
    return {"context": context, "case": record, "observation": observation,
            "burn": burn, "right": right, "endpoints": endpoints,
            "burn_path": f"{root}/pair/left/arc-0.json.gz",
            "right_path": f"{root}/pair/right/arc.json.gz"}


def admit_static(repo: Path) -> CaseData:
    """Authenticate fixed saved bytes/settings/contexts without retained science.

    This is not a current-source compatibility or dispatch admission.  The new
    maintained E45 entry must bind current inventories and reviewed differences.
    """
    root = Path(repo)
    design = _read(_pin(root, DESIGN_PATH, DESIGN_SHA256))
    _need(design["schema"] == "ariadna-e45-ignition-rebaseline-design-v1"
          and design["base_revision"] == BASE_REVISION
          and design["execution_authority"] is False
          and design["runtime_changes"] is False, "frozen design identity differs")
    for name, pin in design["evidence_files"].items():
        _pin(root, name, pin)
    retention = _read(_pin(root, RETENTION_PATH, RETENTION_SHA256))
    _need(design["reference_authority_path"] == RETENTION_PATH
          and design["reference_authority_sha256"] == RETENTION_SHA256
          and len(design["pins"]) == 18, "historical authority differs")
    for name, pin in design["pins"].items():
        _need(name.startswith("docs/adr/experiments/0445/")
              and retention["digests"].get(name.removeprefix("docs/adr/experiments/0445/")) == pin,
              "reference is not pinned by original retention")
        _pin(root, name, pin)
    trial = _read(_pin(root, TRIAL_PATH, TRIAL_SHA256))
    recipe = plan(trial)
    plan_path = _pin(root, PLAN_PATH, PLAN_SHA256)
    raw = gzip.decompress(plan_path.read_bytes())
    _need(len(raw) == design["plan"]["uncompressed_bytes"]
          and sha256(raw).hexdigest() == PLAN_RAW_SHA256
          and encode(recipe) == raw, "frozen full plan serialization differs")
    metadata = design["plan"]
    _need(_same(metadata, {
        "burn_segments": 1, "bytes": len(plan_path.read_bytes()),
        "canonical_uncompressed_sha256": PLAN_RAW_SHA256, "day_coast_segments": 24,
        "final_even_stops": 2, "path": PLAN_PATH, "segments_per_profile": 4398,
        "sha256": PLAN_SHA256, "transit_coast_segments": 4373,
        "two_profile_native_attempts_if_complete": 8796,
        "uncompressed_bytes": len(raw), "whole_hour_stops": 4395,
    }), "frozen plan metadata differs")
    for label, word in zip(("start", "cutoff", "day", "ignition", "finish"), trial["epochs"], strict=True):
        native = _constructor(word)
        copied = design["native_constructors"][label]
        exact = Fraction(_word(word))
        seconds = Fraction(_word(native["seconds_into_hour_hex"]))
        even = struct.unpack(">Q", struct.pack(">d", float(seconds)))[0] % 2 == 0
        _need(_same(copied, {**native, "seconds_rational": str(seconds),
                            "total_rational": str(exact),
                            "remainder_even_significand": even}),
              "frozen constructor words differ")
    refs = {role: _reference(root, role, design, trial) for role in ("T2", "T3")}
    common = design["frozen_reverse_oracle"]["common_T2_cutoff7_hex"]
    _need(_same(refs["T2"]["right"]["entry"], common)
          and _same(refs["T3"]["right"]["entry"], common)
          and _same(refs["T3"]["case"]["frozen"], common)
          and _same(refs["T2"]["context"], refs["T3"]["context"]),
          "common frozen T2 target/context differs")
    prior43 = _read(_pin(root, PRIOR_E43_PATH, PRIOR_E43_SHA256))
    prior44 = _read(_pin(root, PRIOR_E44_PATH, PRIOR_E44_SHA256))
    _need(prior43["schema"] == "ariadna-e43-terminal-time-qualification-v1"
          and prior44["schema"] == "ariadna-e44-checkpoint-ladder-qualification-v1"
          and _same(prior43["terminal_bridge"], prior44["terminal_bridge"])
          and prior43["terminal_bridge_passed"] is True
          and all(prior44.get(key) is True for key in (
              "portable_passed", "live_passed", "armed_cold_passed", "static_domain_passed",
              "origin_reuse_passed", "controlled_ladder_passed"))
          and prior43["retained_executed"] is False and prior44["retained_executed"] is False,
          "pinned prior oracle qualification differs")
    controls = _read(_pin(root, CONTROL_INPUTS_PATH, CONTROL_INPUTS_SHA256))
    _need(controls["schema"] == "ariadna-e45-frozen-ignition-controls-v1"
          and controls["design_sha256"] == DESIGN_SHA256
          and controls["plan_sha256"] == PLAN_RAW_SHA256
          and controls["trial_sha256"] == TRIAL_SHA256
          and controls["qualification_only"] is True
          and controls["retained_executed"] is False
          and controls["physical_validation"] is False and controls["target_closure"] is False
          and type(controls["logical_day_transition_index"]) is int
          and controls["logical_day_transition_index"] == 25
          and _same(controls["logical_origin_slots"], [0, 1, 3])
          and _same(controls["constant_control_scope"], {
              "coast_segments_per_profile": 4397, "full_controller_segments_per_profile": 4398,
              "profiles": ["T2", "T3"],
              "source": "exact frozen E45 plan segments, excluding departure burn"}),
          "fresh controlled-input identity differs")
    prior_fixture = controls["prior_fixture"]
    _pin(root, prior_fixture["path"], prior_fixture["sha256"])
    installed: dict[str, str] = {}
    for inventory in (prior43["terminal_installed_sha256"],
                      prior44["installed_source_binary_sha256"],
                      prior44["native_control_installed_sha256"],
                      controls["qualification_backend"]["source_sha256"],
                      controls["installed_dependency_sha256"]):
        for name, pin in inventory.items():
            _need(name not in installed or installed[name] == pin,
                  "installed prior/control source pins conflict")
            installed[name] = pin
    for name, pin in installed.items():
        _pin(Path(sys.prefix), name, pin)
    receipts = {DESIGN_PATH: DESIGN_SHA256, PLAN_PATH: PLAN_SHA256,
                CONTROL_INPUTS_PATH: CONTROL_INPUTS_SHA256,
                prior_fixture["path"]: prior_fixture["sha256"],
                RETENTION_PATH: RETENTION_SHA256, PRIOR_E43_PATH: PRIOR_E43_SHA256,
                PRIOR_E44_PATH: PRIOR_E44_SHA256, **design["pins"], **design["evidence_files"]}
    return {"design": design, "design_sha256": DESIGN_SHA256, "trial": trial, "plan": recipe,
            "references": deepcopy(design["references"]),
            "original_base": refs["T2"]["context"],
            "reference_contexts": {role: row["context"] for role, row in refs.items()},
            "archived_burns": {role: row["burn"] for role, row in refs.items()},
            "archived_rights": {role: row["right"] for role, row in refs.items()},
            "archived_observations": {role: row["observation"] for role, row in refs.items()},
            "archived_burn_paths": {role: row["burn_path"] for role, row in refs.items()},
            "archived_right_paths": {role: row["right_path"] for role, row in refs.items()},
            "clock": deepcopy(prior43["clock"]), "prior_E43_qualification": prior43,
            "prior_E44_qualification": prior44, "source_receipts": receipts,
            "retained_inputs_sha256": deepcopy(design["pins"]),
            "base_source_sha256": deepcopy(refs["T2"]["context"]["manifest"]["sources"]),
            "installed_source_binary_sha256": deepcopy(prior44["installed_source_binary_sha256"]),
            "native_control_installed_sha256": installed,
            "native_control_inputs": controls, "native_control_inputs_sha256": CONTROL_INPUTS_SHA256,
            "terminal_installed_sha256": deepcopy(prior43["terminal_installed_sha256"]),
            "terminal_control_inputs": deepcopy(prior43["terminal_control_inputs"]),
            "terminal_control_inputs_sha256": prior43["terminal_control_inputs_sha256"]}
