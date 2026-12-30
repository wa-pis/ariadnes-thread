"""Admit ADR0420's fixed archived rows, without evaluating their margins."""

from dataclasses import dataclass
from fractions import Fraction
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from space_nav.research_departure_refinement.evidence import (
    EMPIRICAL_LIMIT_M as EMPIRICAL_LIMIT_M,
)
from space_nav.research_departure_refinement.evidence import (
    FRAME,
    OLD,
    SCHEMA,
    TIME,
    WINDOW,
    Box,
    _array,
    _box,
    _hex_word,
    _labels,
    _members,
    _profile,
    _rational,
    digest,
    equal,
    read,
    regular,
    require,
)
from space_nav.research_departure_refinement.evidence import (
    LEVEL_M as LEVEL_M,
)
from space_nav.research_departure_refinement.evidence import (
    TIMING_LIMIT_M as TIMING_LIMIT_M,
)

ROLES = ("wider-left", "wider-right", "withheld-left", "withheld-right")
TARGETS = (2694, 2695, 2696, 2697)
RETAINED_PINS = (
    "e1f142eb990484df32c8a86da4c39f373fcdc324c9c5a8a7ce12789edee5c475",
    "cab3e86991665745abd4b6430ba7e233af9248e7790745d5c0bcce14e74ca11f",
    "acbdb0525dedc7864f52c84facee658e83315ab7e30094b43f505fa9ccdbee69",
    "0759056d3ea8e999797116a568a797a102d43b47f1940afeb4107c9a6314ae96",
)
_PREVIOUS = "docs/adr/experiments/0417-powered-departure-grid-"
_QUERIES = 4594
_NO_SCIENCE = {
    "scientific_calls": 0, "spice_queries": 0, "integrations": 0,
    "native_interior_equality_claimed": False, "physical_acceptance": False,
}
_CONVENTIONS = {"state_frame": FRAME, "query_time": TIME, "position": "m", **_NO_SCIENCE}
_ORIGINAL_LIMITS = {
    "threshold_m": str(LEVEL_M),
    "timing_upper_limit_m": str(TIMING_LIMIT_M),
    "empirical_upper_limit_m": str(EMPIRICAL_LIMIT_M),
}


@dataclass(frozen=True, slots=True)
class Profile:
    """Ordered wider-left/right then withheld-left/right bounds in metres."""

    operands_m: tuple[Fraction, Fraction, Fraction, Fraction]

    def __post_init__(self) -> None:
        require(len(self.operands_m) == 4 and all(type(x) is Fraction and x >= 0 for x in self.operands_m),
                "four nonnegative empirical operands required")


@dataclass(frozen=True, slots=True)
class Row:
    """One old and refined screen in local J2000 metres, at elapsed TDB seconds."""

    elapsed_s: int
    directional_m: Box
    timing_m: Fraction
    empirical_m: Fraction
    old_screen_m: Box
    refined_screen_m: Box
    profiles: tuple[Profile, Profile]
    status: str
    reason: str | None


@dataclass(frozen=True, slots=True)
class Evidence:
    """Authenticated exact operands for the ADR0420 four-row diagnostic."""

    rows: tuple[Row, ...]


def _match(received: dict[str, Any], expected: dict[str, Any], name: str) -> None:
    for key, value in expected.items():
        require(key in received and equal(received[key], value), f"{name}: {key}")


def _overlay_members(data: bytes) -> dict[str, bytes]:
    """Authenticate all ZIP members before supplying the overlay and its audit."""
    with ZipFile(BytesIO(data)) as archive:
        infos = archive.infolist()
        names = {info.filename for info in infos}
        required = {"manifest.json", "refinement.json", "audit.json"}
        require(required <= names and len(names) == len(infos) and 3 <= len(infos) <= 64
                and all(not info.is_dir() for info in infos) and sum(info.file_size for info in infos) <= 64*2**20,
                "invalid ADR0419 capsule inventory")
        manifest = read(archive.read("manifest.json"))
        members = manifest["members"]
        require(manifest["schema"] == SCHEMA+"retained-evidence-v1"
                and type(members) is dict and set(members) == names - {"manifest.json"},
                "invalid ADR0419 manifest")
        authenticated = {}
        for name, metadata in members.items():
            raw = archive.read(name)
            require(equal(metadata, {"sha256": digest(raw), "bytes": len(raw)}), f"ADR0419 member pin: {name}")
            authenticated[name] = raw
        return authenticated


def _pair(outcome: dict[str, Any], members: dict[str, bytes], content: str) -> tuple[dict[str, Any], dict[str, Any]]:
    raw, audit = members[content+".json"], members["audit.json"]
    _match(outcome, {content+"_sha256": digest(raw), "audit_sha256": digest(audit)}, f"bound {content} members")
    return read(raw), read(audit)


def _outcome(raw: bytes, archive: bytes, pin: str, member_count: int,
             schema: str, experiment: str) -> dict[str, Any]:
    value = read(raw)
    _match(value, {"schema": schema, "experiment": experiment, "model_or_tolerance_changes": False,
                   "rerun": False, **_ORIGINAL_LIMITS}, f"{experiment} outcome")
    _match(value["evidence"], {"bytes": len(archive), "sha256": pin, "members": member_count+1},
           f"{experiment} evidence inventory")
    return value


def _residuals(row: dict[str, Any], elapsed: int) -> Profile:
    saved = _profile(row, elapsed)
    return Profile((*saved.wider_m, *saved.hidden_m))


def _selected(old: dict[str, Any], refined: dict[str, Any], elapsed: int) -> Row:
    _match(old, {"elapsed_s": elapsed, "status": "unresolved", "reason": "overlaps-level"}, "ADR0417 target")
    _match(refined, {"elapsed_s": elapsed, "old_screen_m": old["norm_interval_m"],
                     "timing_bound_m": old["timing_bound_m"], "empirical_bound_m": old["empirical_bound_m"]},
           "joined ADR0419 target")
    old_box = _box(old["norm_interval_m"])
    new_box = _box(refined["refined_screen_m"])
    directional = _box(refined["directional_norm_m"])
    timing, empirical = _rational(old["timing_bound_m"]), _rational(old["empirical_bound_m"])
    require(0 <= old_box[0] <= LEVEL_M <= old_box[1] and old_box[0] <= new_box[0] <= new_box[1] <= old_box[1]
            and 0 <= directional[0] and 0 <= timing <= TIMING_LIMIT_M and 0 <= empirical <= EMPIRICAL_LIMIT_M,
            f"invalid saved bounds or eligibility at {elapsed} s")
    status, reason = refined["status"], refined["reason"]
    require(type(status) is str and ((status in ("below", "above") and reason is None)
                                    or (status == "unresolved" and reason == "overlaps-level")),
            f"invalid saved refined label at {elapsed} s")
    t2, t3 = _array(old["profiles"], 2, "ordered T2/T3 pair")
    return Row(elapsed, directional, timing, empirical, old_box, new_box,
               (_residuals(t2, elapsed), _residuals(t3, elapsed)), status, reason)


def admit(paths: tuple[Path, Path, Path, Path], pins: tuple[str, str, str, str], *,
          retained: bool) -> tuple[Evidence, dict[str, Any]]:
    """Bind both audits and join only the declared rows; do not form new signs or margins."""
    data = tuple(regular(path) for path in paths)
    require(tuple(map(digest, data)) == pins
            and (pins == RETAINED_PINS if retained else set(pins).isdisjoint(RETAINED_PINS)),
            "immutable ADR0417/ADR0419 input pins or artificial profile")
    old_raw, old_zip, refined_raw, refined_zip = data
    profile = "retained" if retained else "synthetic-qualification"
    old_members, refined_members = _members(old_zip), _overlay_members(refined_zip)
    old_outcome = _outcome(old_raw, old_zip, pins[1], len(old_members), OLD+"retained-outcome-v1", "E29.50")
    refined_outcome = _outcome(refined_raw, refined_zip, pins[3], len(refined_members),
                               SCHEMA+"retained-outcome-v1", "E29.53")
    old, old_audit = _pair(old_outcome, old_members, "comparison")
    refined, refined_audit = _pair(refined_outcome, refined_members, "refinement")
    _match(old_outcome, {"process_status": "completed-and-independently-audited", "time_axes_admitted": True,
                         "grid_epochs": _QUERIES+2, "interior_query_count": _QUERIES,
                         "state_frame": FRAME, "query_time": TIME, **_NO_SCIENCE}, "ADR0417 audited outcome")
    if not retained:
        _match(old_outcome, {"data_profile": profile}, "ADR0417 artificial outcome")
    _match(old, {"schema": OLD+"comparison-v1", "data_profile": profile, **_CONVENTIONS}, "ADR0417 comparison")
    words = _array(old["native_endpoint_words"], 2, "native endpoint words")
    begin, end = map(_hex_word, words)
    span = end - begin
    require(_QUERIES < span <= _QUERIES+1, "saved native endpoint span")
    _match(old_outcome, {"native_endpoint_words_tdb_s_hex": words}, "ADR0417 endpoint identity")
    old_review = {"passed": True, "time_axes_admitted": True, "checked_samples": _QUERIES,
                  "localization_status": "unresolved", "scientific_calls": 0}
    _match(old_audit, {"schema": OLD+"audit-v1", "comparison_sha256": old_outcome["comparison_sha256"],
                       "audit": old_review, "data_profile": profile, "native_endpoint_words": words,
                       "parent_sha256": old["parent_sha256"], **_CONVENTIONS}, "ADR0417 audit")
    _match(old_outcome, {"independent_audit": old_review}, "ADR0417 audit outcome")
    overlay_admission = {
        "data_profile": profile, "native_endpoint_words": words, "span_elapsed_s": str(span),
        "parent_sha256": list(pins[:2]), "comparison_sha256": old_outcome["comparison_sha256"],
        "prior_audit_sha256": old_outcome["audit_sha256"], "grid_labels": _QUERIES,
        "target_count": len(WINDOW), "target_elapsed_s": [WINDOW.start, WINDOW.stop-1], **_CONVENTIONS,
    }
    overlay_review = {"passed": True, "checked_samples": len(WINDOW), "checked_labels": _QUERIES,
                      "localization_status": "unresolved"}
    _match(refined_outcome, {"status": "audited-unresolved", "offline_admission": overlay_admission,
                             "independent_audit": overlay_review}, "ADR0419 audited outcome")
    _match(refined_outcome["pinned_inputs_sha256"], {_PREVIOUS+"outcome.json": pins[0],
                                                    _PREVIOUS+"evidence.zip": pins[1]}, "ADR0417 parent pins")
    _match(refined, {"schema": SCHEMA+"refinement-v1", "admission": overlay_admission}, "ADR0419 witness")
    _match(refined_audit, {"schema": SCHEMA+"audit-v1", "admission": overlay_admission,
                           "audit": overlay_review, "witness_sha256": refined_outcome["refinement_sha256"]},
           "ADR0419 independent audit")
    witness, overlay = old["witness"], refined["refinement"]
    old_location, new_location = witness["localization"], overlay["localization"]
    localization = {"bracket_elapsed_s": ["0", str(span)], "status": "unresolved",
                    "reason": "no-recent-interior-below", "first_grid_crossing_claim": False,
                    "first_above_run_elapsed_s": [2698, 2699, 2700]}
    _match(old_location, localization, "ADR0417 endpoint bracket")
    _match(new_location, localization, "ADR0419 endpoint bracket")
    _match(old_outcome["localization"], old_location, "ADR0417 localization outcome")
    _match(refined_outcome, {"localization": new_location}, "ADR0419 localization outcome")
    if retained:
        require(equal(old_location, new_location), "retained localization changed")
    old_labels = _labels(witness["samples"])
    refined_labels = _array(overlay["labels"], _QUERIES, "overlay grid labels")
    entries = _array(overlay["samples"], len(WINDOW), "ordered ADR0419 rows")
    for sec, entry in zip(WINDOW, entries, strict=True):
        require(equal(entry["elapsed_s"], sec) and equal(refined_labels[sec-1], [entry["status"], entry["reason"]]),
                "missing, reordered or mislabelled ADR0419 row")
    for sec, label in enumerate(old_labels, 1):
        if retained or sec not in TARGETS:
            require(equal(refined_labels[sec-1], list(label)), "changed protected grid label")
    rows = tuple(_selected(witness["samples"][sec-1], entries[sec-WINDOW.start], sec) for sec in TARGETS)
    return Evidence(rows), {
        "data_profile": profile, "input_sha256": list(pins),
        "comparison_sha256": old_outcome["comparison_sha256"], "comparison_audit_sha256": old_outcome["audit_sha256"],
        "refinement_sha256": refined_outcome["refinement_sha256"], "refinement_audit_sha256": refined_outcome["audit_sha256"],
        "native_endpoint_words": words, "bracket_elapsed_s": localization["bracket_elapsed_s"],
        "target_elapsed_s": list(TARGETS), "target_count": len(TARGETS), "operand_count": 32, **_CONVENTIONS,
    }
