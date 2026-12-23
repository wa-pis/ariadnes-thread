"""Pure frozen E44 contract: SI, SSB/J2000, TDB seconds since J2000.

This module authenticates saved bytes and describes a new restart recipe.  It
never imports a scientific backend or treats a consumed receipt as new authority.
"""

from __future__ import annotations

from dataclasses import dataclass
import gzip
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
from typing import Any, Mapping

from .audit import _integer, _json_value, _map, _normalize, _same_json, _word
from ..research_precision_profiles import get_profile


METHOD_ID = "exact-hour-checkpoint-coast-v1"
DESIGN_PATH = "docs/adr/experiments/0450-exact-hour-coast-design.json"
DESIGN_SHA256 = "32c7aee4459b93c9731c890d3f5d3ee12c6adc2aa2d12619b5722ad14ec77d22"
TRIAL_PATH = "docs/adr/experiments/0445/campaign/observations/case-00000039/pair/trial.json"
TRIAL_SHA256 = "8c713f49370164d6a524dc08da0c0c13bd5e468416401b63befe6b62ec319be7"
BASE_REVISION = "c51cfc76d941f368ad1af9dab47bf68b609c5bdc"
ORIGIN_NAME = "AriadnaResearchOrigin1"


class CheckpointContractError(ValueError):
    """The inputs do not describe the one prospectively frozen E44 recipe."""


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise CheckpointContractError(f"E44: {message}")


PROFILE_IDS: tuple[str, str] = (
    'precision-fixed-origin-rkdp87-t2-v1',
    'precision-fixed-origin-rkdp87-t3-v1',
)

_CONTROLS: tuple[str, ...] = (
    '0x1.41b2f769cf0e0p-2',
    '0x1.cc355ad792c75p-3',
    '0x1.4950850577bb1p+11',
    '0x1.8da8124947cdfp+1',
    '-0x1.d0ad62325447ep-3',
    '0x1.89b9d2107f326p+11',
)

_EPOCHS: tuple[str, ...] = (
    '0x1.d3de1f6af5aacp+29',
    '0x1.d3de71bf16ec2p+29',
    '0x1.d3e8ab6af5aacp+29',
    '0x1.db69bbe53b553p+29',
    '0x1.db6a1e53afd95p+29',
)

_PHASE = '0x1.8da7ff24b2942p+1'

_STOPS: tuple[tuple[int, str], ...] = (
    (272554, '0x1.d3deb50000000p+29'),
    (272555, '0x1.d3df258000000p+29'),
    (272556, '0x1.d3df960000000p+29'),
    (272557, '0x1.d3e0068000000p+29'),
    (272558, '0x1.d3e0770000000p+29'),
    (272559, '0x1.d3e0e78000000p+29'),
    (272560, '0x1.d3e1580000000p+29'),
    (272561, '0x1.d3e1c88000000p+29'),
    (272562, '0x1.d3e2390000000p+29'),
    (272563, '0x1.d3e2a98000000p+29'),
    (272564, '0x1.d3e31a0000000p+29'),
    (272565, '0x1.d3e38a8000000p+29'),
    (272566, '0x1.d3e3fb0000000p+29'),
    (272567, '0x1.d3e46b8000000p+29'),
    (272568, '0x1.d3e4dc0000000p+29'),
    (272569, '0x1.d3e54c8000000p+29'),
    (272570, '0x1.d3e5bd0000000p+29'),
    (272571, '0x1.d3e62d8000000p+29'),
    (272572, '0x1.d3e69e0000000p+29'),
    (272573, '0x1.d3e70e8000000p+29'),
    (272574, '0x1.d3e77f0000000p+29'),
    (272575, '0x1.d3e7ef8000000p+29'),
    (272576, '0x1.d3e8600000000p+29'),
    (272576, '0x1.d3e8ab6af5aacp+29'),
)

_BURN_SECONDS = '0x1.69f8b76100000p+10'
_FINAL_SECONDS = '0x1.2dabd6ab00000p+11'


def _profile_words() -> dict[str, Any]:
    profiles = {}
    for role, identity in zip(("T2", "T3"), PROFILE_IDS, strict=True):
        burn = profile_settings(role, coast=False)
        coast = profile_settings(role, coast=True)
        row = {key: burn[key] for key in (
            "coefficient_set", "assess_termination_on_minor_steps", "minimum_step_handling",
            "accept_infinity_step", "accept_nan_step")}
        row.update(id=identity, relative_tolerance_hex=burn["relative_tolerance"].hex(),
                   absolute_tolerances_si_hex=[value.hex() for value in burn["absolute_tolerances_si"]])
        for name, settings in (("departure_burn", burn), ("coast", coast)):
            row[name] = {key + "_hex": settings[key].hex() for key in (
                "initial_step_s", "minimum_step_s", "maximum_step_s")}
        profiles[role] = row
    return profiles


def _frozen() -> dict[str, Any]:
    return {"trial": {"controls_hex": list(_CONTROLS), "epochs": list(_EPOCHS), "phase_hex": _PHASE},
            "profiles": _profile_words(),
            "coast_start_native_constructor": {"full_hours": 272553, "seconds_into_hour_hex": _BURN_SECONDS},
            "coast_stops": [{"ordinal": index, "kind": "final-same-hour-even" if index == 24 else "exact-hour",
                             "scheduled_tdb_s_hex": epoch,
                             "native_constructor": {"full_hours": hour,
                                "seconds_into_hour_hex": _FINAL_SECONDS if index == 24 else "0x0.0p+0"}}
                            for index, (hour, epoch) in enumerate(_STOPS, 1)]}


def _encode(value: Any) -> bytes:
    _json_value(value, "JSON")
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


@dataclass(frozen=True, slots=True)
class CheckpointSegment:
    """One immutable native segment with a constructor-representable endpoint."""

    ordinal: int
    name: str
    logical_arc: str
    origin_slot: int
    coast_ordinal: int
    endpoint_kind: str
    start_epoch_tdb_s_hex: str
    end_epoch_tdb_s_hex: str
    target_full_hours: int
    target_seconds_into_hour_hex: str

    def __post_init__(self) -> None:
        _integer(self.ordinal, "segment.ordinal", minimum=0, maximum=24)
        _integer(self.coast_ordinal, "segment.coast_ordinal", minimum=0, maximum=24)
        _integer(self.origin_slot, "segment.origin_slot", minimum=0, maximum=1)
        _integer(self.target_full_hours, "segment.target.full_hours")
        burn = self.ordinal == 0
        _need(self.coast_ordinal == self.ordinal and self.origin_slot == (0 if burn else 1),
              "segment ordinal/origin topology differs")
        _need(self.name == ("departure-burn" if burn else f"day-coast-{self.ordinal:04d}")
              and self.logical_arc == ("departure-burn" if burn else "day-coast"),
              "segment logical name differs")
        _need(self.endpoint_kind == ("burn" if burn else
              "final-same-hour-even" if self.ordinal == 24 else "exact-hour"),
              "segment endpoint kind differs")
        start = _word(self.start_epoch_tdb_s_hex, "segment.start")
        stop = _word(self.end_epoch_tdb_s_hex, "segment.stop")
        seconds = _word(self.target_seconds_into_hour_hex, "segment.target.seconds")
        _need(abs(start.exact) <= 2**42 and abs(stop.exact) <= 2**42 and stop.exact > start.exact,
              "segment epochs are not ordered qualified words")
        _need(0 <= seconds.exact < 3600, "segment target remainder is not canonical")
        actual = _normalize(0, stop)
        _need(actual.periods == self.target_full_hours and actual.seconds.word == seconds.word,
              "scheduled word does not construct the declared native endpoint")

    def as_record(self) -> dict[str, Any]:
        """Return an independent JSON serialization of the immutable segment."""
        return {"ordinal": self.ordinal, "index": self.ordinal, "name": self.name,
                "logical_arc": self.logical_arc, "origin_slot": self.origin_slot,
                "coast_ordinal": self.coast_ordinal, "endpoint_kind": self.endpoint_kind,
                "start_epoch_tdb_s_hex": self.start_epoch_tdb_s_hex,
                "end_epoch_tdb_s_hex": self.end_epoch_tdb_s_hex,
                "target_native": {"full_hours": self.target_full_hours,
                                  "seconds_into_hour_hex": self.target_seconds_into_hour_hex}}


def _segments(frozen: dict[str, Any]) -> list[dict[str, Any]]:
    trial = frozen["trial"]
    target = frozen["coast_start_native_constructor"]
    rows = [CheckpointSegment(0, "departure-burn", "departure-burn", 0, 0, "burn",
                              trial["epochs"][0], trial["epochs"][1], target["full_hours"],
                              target["seconds_into_hour_hex"]).as_record()]
    start = trial["epochs"][1]
    for stop in frozen["coast_stops"]:
        ordinal, target = stop["ordinal"], stop["native_constructor"]
        rows.append(CheckpointSegment(ordinal, f"day-coast-{ordinal:04d}", "day-coast", 1,
                    ordinal, stop["kind"], start, stop["scheduled_tdb_s_hex"],
                    target["full_hours"], target["seconds_into_hour_hex"]).as_record())
        start = stop["scheduled_tdb_s_hex"]
    _need(len(rows) == 25 and start == trial["epochs"][2], "frozen ladder topology differs")
    return rows


def plan(trial: Mapping[str, Any]) -> dict[str, Any]:
    """Validate the actual case39 core and return the frozen 25-segment recipe.

    The returned JSON is a fresh serialization, not scientific execution
    authority.  Consumers must validate segment records again at their boundary.
    """
    value = _map(trial, "trial")
    _json_value(value, "trial")
    frozen = _frozen()
    core = {key: value.get(key) for key in ("controls_hex", "epochs", "phase_hex")}
    _need(_same_json(core, frozen["trial"]), "actual case39 commands/epochs/phase differ")
    return {"schema": "ariadna-e44-checkpoint-plan-v1", "method_id": METHOD_ID,
            "trial": frozen["trial"], "profiles": frozen["profiles"],
            "origin_name": ORIGIN_NAME, "segments": _segments(frozen),
            "segments_per_complete_profile": 25, "maximum_recipe_attempts_if_all_reached": 50,
            "target_closure": False, "physical_validation": False}


def validate_segment(value: Mapping[str, Any]) -> dict[str, Any]:
    """Reject reordered, altered or partial segment records; return a fresh copy."""
    item = _map(value, "segment")
    _json_value(item, "segment")
    index = _integer(item.get("ordinal"), "segment.ordinal", minimum=0, maximum=24)
    expected = _segments(_frozen())[index]
    _need(_same_json(item, expected), "segment differs from the frozen schedule")
    return expected


def profile_settings(profile: str, *, coast: bool) -> dict[str, Any]:
    """Return exactly the frozen T2/T3 native settings, with no profile import."""
    _need(type(profile) is str and type(coast) is bool, "profile/coast types differ")
    identities = {"T2": PROFILE_IDS[0], "T3": PROFILE_IDS[1]}
    identity = identities.get(profile, profile)
    _need(identity in PROFILE_IDS, "unknown E44 profile")
    return get_profile(identity).settings_for("coast" if coast else "departure-burn")


def _safe_file(root: Path, name: str) -> Path:
    relative = PurePosixPath(name)
    _need(type(name) is str and bool(name) and not relative.is_absolute()
          and ".." not in relative.parts and relative.as_posix() == name,
          "unsafe evidence path")
    _need(not root.is_symlink(), "symbolic evidence root")
    path = root
    for part in relative.parts:
        path = path / part
        _need(not path.is_symlink(), "symbolic evidence component")
    _need(path.is_file(), f"missing saved file: {name}")
    return path


def _file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_json(path: Path, *, compressed: bool = False) -> dict[str, Any]:
    raw = gzip.decompress(path.read_bytes()) if compressed else path.read_bytes()
    value = _map(json.loads(raw), str(path))
    _need(_encode(value) == raw, f"noncanonical JSON: {path.name}")
    return value


def admit_static(repo: Path) -> dict[str, Any]:
    """Authenticate fixed saved/source/binary bytes without scientific imports.

    Historical source identity is checked separately from current execution
    compatibility, which remains the responsibility of fresh E44 admission.
    """
    root = Path(repo)
    design_path = _safe_file(root, DESIGN_PATH)
    _need(_file_sha256(design_path) == DESIGN_SHA256, "frozen design digest differs")
    design = _read_json(design_path)
    _need(design["schema"] == "ariadna-e44-exact-hour-coast-design-v1"
          and design["base_revision"] == BASE_REVISION and design["method_id"] == METHOD_ID,
          "design identity differs")
    _need(design["retained_inputs_sha256"].get(TRIAL_PATH) == TRIAL_SHA256,
          "selected actual-trial pin differs")
    for name, pin in design["retained_inputs_sha256"].items():
        _need(_file_sha256(_safe_file(root, name)) == pin, f"retained input changed: {name}")
    for name, pin in design["source_review_sha256"].items():
        _need(_file_sha256(_safe_file(root / "docs/adr/experiments/0450-design", name)) == pin,
              f"source review changed: {name}")
    for name, pin in design["installed_source_binary_sha256"].items():
        _need(_file_sha256(_safe_file(Path(design["installed_prefix"]), name)) == pin,
              f"installed source/binary changed: {name}")
    for name, pin in design["base_source_sha256"].items():
        raw = subprocess.check_output(["git", "-C", str(root), "show", f"{BASE_REVISION}:{name}"])
        _need(sha256(raw).hexdigest() == pin, f"historical source changed: {name}")
    trial = _read_json(_safe_file(root, TRIAL_PATH))
    recipe = plan(trial)
    _need(_same_json(recipe["profiles"], design["profiles"]), "frozen profile map differs")
    _need(_same_json(_frozen()["coast_stops"], design["schedule"]["coast_stops"]),
          "frozen stop map differs")
    retained = root / "docs/adr/experiments/0449/run"
    base = _read_json(_safe_file(retained, "base.json"))
    burn = _read_json(_safe_file(retained, "flight/arc-0.json.gz"), compressed=True)
    capsule = _read_json(_safe_file(retained, "epoch-capture/terminal-capsule-00000000.json"))
    qualification = _read_json(_safe_file(root, "docs/adr/experiments/0448-native-terminal-qualification.json"))
    _need(burn["complete"] is True and capsule["capture"]["status"] == "complete"
          and capsule["epoch_witness"]["verdict"] == "passed", "saved burn is not accepted")
    _need(_same_json(capsule["clock"], qualification["clock"]), "saved clock authority differs")
    receipts = {DESIGN_PATH: DESIGN_SHA256, **design["retained_inputs_sha256"],
                **{f"docs/adr/experiments/0450-design/{name}": pin
                   for name, pin in design["source_review_sha256"].items()}}
    return {"design": design, "design_sha256": DESIGN_SHA256, "trial": trial, "plan": recipe,
            "original_base": base, "burn": burn, "clock": capsule["clock"],
            "prior_E43_qualification": qualification, "source_receipts": receipts,
            "retained_inputs_sha256": design["retained_inputs_sha256"],
            "base_source_sha256": design["base_source_sha256"],
            "installed_source_binary_sha256": design["installed_source_binary_sha256"],
            "source_review_sha256": design["source_review_sha256"]}
