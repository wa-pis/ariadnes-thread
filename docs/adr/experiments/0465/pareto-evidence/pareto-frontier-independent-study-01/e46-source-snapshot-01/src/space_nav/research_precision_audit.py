"""Independent standard-library saved-evidence checker for fixed-point precision.

This module imports no producer, profile registry, optimizer, native library,
or project scientific helper. Agreement is numerical consistency, never truth.
"""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
import math
import zipfile
from pathlib import Path
from typing import Any

_IDS = tuple(f"precision-rkdp87-r{i}-v1" for i in range(4))
_TIDS = tuple(f"precision-fixed-origin-rkdp87-t{i}-v1" for i in range(3))
_TMETHOD = "fixed-command-constant-inertial-origin-precision-v1"
_STEP_METHOD = "fixed-command-constant-inertial-step-refinement-v1"
_STEP_ID = "precision-fixed-origin-rkdp87-t3-v1"
_MODE = "arc-start-constant-inertial"
_COAST_METHOD = "fixed-command-common-entry-coast-v1"
_COAST_IDS = (_TIDS[2], _STEP_ID)
_CUTOFF_METHOD = "fixed-profile-cutoff-state-coast-v1"
_CUTOFF_ROLES = ("replay-control", "switched-cutoff")
_DEPARTURE_METHOD = "fixed-command-common-entry-departure-v1"
_DEPARTURE_ROLES = ("departure-t2", "departure-t3")
_DEPARTURE_ANCHORS = {
    "cutoff_source": "e189d97f566a4a8cfbe8cbcb0d70dc931d6479bfcaee06aed2f6b116a6d74707",
    "cutoff_outcome": "14cd6e817a1cac35404e07356265324ab921c8658b367f148dc537411f29716c",
}
_COAST_CHANGES = {"research_propagation.py", "research_sensitivity_native.py",
                  "research_precision_campaign.py", "research_precision_audit.py"}
_CUTOFF_ANCHORS = {
    "common_entry_source": "84241362d4472b6bd9157ac2df1627c2eff582483acedda68fefb4918e69193a",
    "common_entry_outcome": "166c070086ba6739bcfc2786337752170245ee74d0de61f655c54a8173677cef",
}
_CUTOFF_ARCHIVE_ROWS = {
    1: "0fdc8b48257baedd298cec001d641e1c3961f13f6d61f156efd691139bcd3ce2",
    3: "6d0e9bd1d2ec69a7d968cd00fb89d2ec4615bf1347e52fa7f0799036d31b7bd9",
    4: "0aa1b336ef42f48086be5af3d8f07cc653625fa62367b88c56119cf7db906954",
}
_ARCHIVE_CLIP = "run/science/"
_COAST_ANCHORS = {
    "baseline_source": "b92641831f6c3a41e946eb291786c5cf31f6ea5f2f6cfd0ba25eb9cad5cec28f",
    "baseline_outcome": "27ad69f3d8769a7df2fd2f99dc7dba3515ab55b5cad9355bd3cc28ab502fd1da",
    "t3_source": "4c708d711c0d161a4547536a0a3b30fcdc1b996e62011695f31d59e82791c6dc",
    "t3_outcome": "1b538ac02c9bc814d53c6298e1650ca412f7109b90cad5b58aac911e41a33aee",
}
_COAST_ARCHIVE_ROWS = {
    9: "c9c958172e101140c75083bd04008ef104006e5b8ee0c2e37a9360114d8fbac9",
    11: "6d155fc3040fb56defb8d3d82fa8fe2b0f562245261de8045ddedcba2425961a",
    1: "5ee434f1ade03f4e2a6e44562c800132eec736e27ff8d46b622bff365d2186c6",
    3: "09a4246ec21ebe67cf1f80f21b67d69222596cccf88bd60ea8ba60419c408e0c",
}

_ARCS = ("departure-burn", "coast", "arrival-burn")
_GATES = (Fraction(10)**2, Fraction(0.0001)**2, Fraction(1e-6)**2)
_LABELS = ("departure-ignition", "departure-cutoff", "arrival-ignition", "arrival-cutoff")
_COVERAGE = (
    "Checks count repeated evaluations, not unique epochs: pre-arc states, "
    "custom full-step termination evaluations within the arc, and saved native "
    "history including endpoints. No RK minor-stage or continuous-interval "
    "guarantee; between-check impacts, small bodies and debris are not excluded."
)


class PrecisionAuditError(ValueError):
    """Saved precision evidence is malformed or internally inconsistent."""


def _require(condition: bool, label: str) -> None:
    if not condition:
        raise PrecisionAuditError(label)


def _unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        _require(key not in result, "duplicate JSON key "+key)
        result[key] = value
    return result


def _finite(value: Any) -> None:
    if type(value) is float:
        _require(math.isfinite(value), "nonfinite JSON value")
    elif type(value) is list:
        for item in value:
            _finite(item)
    elif type(value) is dict:
        for item in value.values():
            _finite(item)


def _read(path: Path) -> dict[str, Any]:
    _require(path.is_file() and not path.is_symlink(), "regular saved file "+str(path))
    value = json.loads(path.read_bytes(), object_pairs_hook=_unique,
                       parse_constant=lambda value: (_ for _ in ()).throw(
                           PrecisionAuditError("nonfinite JSON "+value)))
    _require(type(value) is dict, "saved JSON object")
    _finite(value)
    return value


def _pin(path: Path) -> str:
    _require(path.is_file() and not path.is_symlink(), "regular pinned file "+str(path))
    before = path.stat()
    digest = sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024*1024):
            digest.update(block)
    after = path.stat()
    _require((before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
             (after.st_size, after.st_mtime_ns, after.st_ctime_ns), "file changed during hash")
    return digest.hexdigest()


def _ref(directory: Path, item: dict[str, Any]) -> Path:
    path = directory/item["path"]
    _require(not Path(item["path"]).is_absolute() and path.resolve().is_relative_to(directory.resolve()),
             "reference escapes evidence directory")
    _require(_pin(path) == item["sha256"], "saved reference SHA256")
    return path


def _words(value: Any) -> Any:
    if type(value) is float:
        return value.hex()
    if type(value) is list:
        return [_words(item) for item in value]
    if type(value) is dict:
        return {key: _words(item) for key, item in value.items()}
    return value


def _same(first: Any, second: Any) -> bool:
    return _words(first) == _words(second)


def _vector(value: Any, size: int) -> list[float]:
    _require(type(value) is list and len(value) == size, "vector dimension")
    _require(all(type(v) in (int, float) and math.isfinite(v) for v in value), "finite numeric vector")
    return [float(v) for v in value]


def _decode(words: Any, size: int) -> list[float]:
    _require(type(words) is list and len(words) == size and all(type(v) is str for v in words),
             "hex vector dimension")
    values = [float.fromhex(v) for v in words]
    _require(all(math.isfinite(v) and v.hex() == word for v, word in zip(values, words)),
             "canonical binary64 words")
    return values


def _settings(index: int) -> dict[str, Any]:
    """Literal independent ADR0404 recipe, deliberately no registry import."""
    relative = (1e-13, 3e-14, 1e-14, 1e-15)[index]
    absolute = ((1e-5, 1e-8, 1e-11), (3e-6, 3e-9, 3e-12),
                (1e-6, 1e-9, 1e-12), (1e-7, 1e-10, 1e-13))[index]
    result: dict[str, Any] = {}
    for arc in _ARCS:
        coast = arc == "coast"
        result[arc] = {
            "coefficient_set": "rkdp_87", "relative_tolerance": relative,
            "absolute_tolerances_si": [absolute[0]]*3+[absolute[1]]*3+[absolute[2]],
            "initial_step_s": (75.0 if coast else .25)/2**index,
            "maximum_step_s": (21600.0 if coast else 7.5)/2**index,
            "minimum_step_s": 1e-5 if coast else 1e-8,
            "minimum_step_handling": "throw_exception_below_minimum",
            "accept_infinity_step": False, "accept_nan_step": False,
            "assess_termination_on_minor_steps": False,
        }
    return result


def _step_settings() -> dict[str, Any]:
    """Literal ADR0408 recipe: smaller steps without tighter T2 tolerances."""
    settings = _settings(2)
    for value in settings.values():
        value["initial_step_s"] /= 2
        value["maximum_step_s"] /= 2
    return settings


def _differences(first: dict[str, Any], second: dict[str, Any]) -> tuple[list[dict[str, Any]], list[list[Fraction]]]:
    shown: list[dict[str, Any]] = []
    exact: list[list[Fraction]] = []
    for boundary in range(4):
        delta = [Fraction(a)-Fraction(b) for a, b in zip(
            first["boundary_states_si"][boundary], second["boundary_states_si"][boundary])]
        mass = Fraction(first["boundary_masses_kg"][boundary])-Fraction(second["boundary_masses_kg"][boundary])
        squared = [sum((v*v for v in delta[:3]), Fraction()),
                   sum((v*v for v in delta[3:]), Fraction()), mass*mass]
        exact.append(squared)
        shown.append({"boundary_index": boundary, "position_m": math.sqrt(float(squared[0])),
                      "velocity_m_s": math.sqrt(float(squared[1])), "mass_kg": float(abs(mass)),
                      "position_squared_fraction": str(squared[0]),
                      "velocity_squared_fraction": str(squared[1]), "mass_fraction": str(abs(mass)),
                      "passed": all(v <= gate for v, gate in zip(squared, _GATES))})
    return shown, exact


def _contracts(previous: list[list[Fraction]], current: list[list[Fraction]]) -> bool:
    return all(new < old if old > gate else new <= gate
               for before, after in zip(previous, current)
               for old, new, gate in zip(before, after, _GATES))


def _external(item: dict[str, Any]) -> Path:
    path = Path(item["path"])
    _require(path.is_absolute() and _pin(path) == item["sha256"], "external pinned reference")
    return path


def _json_bytes(raw: bytes) -> dict[str, Any]:
    value = json.loads(raw, object_pairs_hook=_unique)
    _require(type(value) is dict, "archive JSON object")
    _finite(value)
    return value


def _capsule(item: dict[str, Any]) -> dict[str, bytes]:
    with zipfile.ZipFile(_external(item)) as archive:
        names = archive.namelist()
        _require(len(set(names)) == len(names) and all(not Path(n).is_absolute()
                 and ".." not in Path(n).parts for n in names), "safe unique archive names")
        members = {name: archive.read(name) for name in names}
    document = _json_bytes(members["manifest.json"])
    keys = [key for key in ("member_manifest", "members") if key in document]
    _require(len(keys) == 1 and type(document[keys[0]]) is dict,
             "exactly one archive manifest mapping")
    manifest = document[keys[0]]
    _require(set(manifest) == set(members)-{"manifest.json"}, "complete archive manifest")
    for name, metadata in manifest.items():
        _require(type(metadata) is dict and set(metadata) == {"bytes", "sha256"}
                 and type(metadata["bytes"]) is int and metadata["bytes"] >= 0
                 and type(metadata["sha256"]) is str, "archive member metadata")
        _require(len(members[name]) == metadata["bytes"] and
                 sha256(members[name]).hexdigest() == metadata["sha256"], "archive member hash")
    return members


def _archived(members: dict[str, bytes], prefix: str, ref: dict[str, Any]) -> dict[str, Any]:
    raw = members[prefix+ref["path"]]
    _require(sha256(raw).hexdigest() == ref["sha256"], "archived referenced hash")
    return _json_bytes(raw)


def _anchors(data: dict[str, Any]) -> None:
    request, sources = data["request"], data["sources"]
    step = request.get("method") == _STEP_METHOD
    translated = request.get("method") in (_TMETHOD, _STEP_METHOD)
    retained = request["data_profile"] == "retained"
    _require(retained or request["data_profile"] == "synthetic-qualification", "explicit data profile")
    if retained:
        _require(request["continuous_source"]["sha256"] ==
                 "8f4cb7467eab4c9773c6cd3d2974beacbca9706375437e8300102cf6d0421df3"
                 and request["paired_source"]["sha256"] ==
                 "fca46087d2af1b003c9e34146b16cc89a2330257fa7d3bdf03ad718f3d46afa2",
                 "published retained source capsule identities")
    continuous, paired = [_capsule(request[name]) for name in ("continuous_source", "paired_source")]
    qualification = _read(_external(request["qualification"]))
    _require(_same(qualification, data["qualification"]), "literal pinned qualification metadata")
    _require(qualification["schema"] == "ariadna-precision-campaign-qualification-v1"
             and qualification["status"] == "qualified-for-retained-calculation"
             and qualification["qualification_only"] is True
             and qualification["retained_campaign_executed"] is False, "qualified metadata identity")
    full = qualification["required_full"]
    _require(full["exit_code"] == 0 and full["first_error"] is None and full["checkout_frozen"] is True
             and full["runtime_source_sha256"] == sources["current_runtime_source_sha256"], "full qualification evidence")
    _require(qualification["lane_counts"]["portable"] >= 10218
             and qualification["lane_counts"]["live"] >= 434
             and all(qualification["checks"][k] is True for k in
                     ("ruff", "strict", "cold", "native_oracles", "retained_static")), "required qualification lanes")
    evidence = qualification["evidence"]
    evidence_path = Path(evidence["path"])
    if not evidence_path.is_absolute():
        evidence_path = _external(request["qualification"]).parent/evidence_path
    evidence_path = _external({**evidence, "path": str(evidence_path)})
    with zipfile.ZipFile(evidence_path) as archive:
        _require(len(archive.namelist()) == evidence["members"]
                 and evidence_path.stat().st_size == evidence["bytes"], "full qualification archive identity")
    _require(qualification["runtime_source_sha256"] == sources["current_runtime_source_sha256"]
             and qualification["qualified_scipy_source_sha256"] == sources["current_scipy_source_sha256"]
             and qualification["ancestral_runtime_source_sha256"] == sources["original_runtime_source_sha256"]
             and qualification["numerical_source_sha256"] == sources["qualified_numerical_extensions"],
             "independent qualification/source joins")
    if translated:
        _require(qualification["engineering_source_sha256"] == sources["qualified_engineering_extensions"],
                 "independent qualification/engineering source join")
    else:
        _require("engineering_source_sha256" not in qualification, "engineering extension is translated-only")
    _require(set(qualification["new_runtime_modules"]) == {
        "research_precision_profiles.py", "research_precision_campaign.py", "research_precision_audit.py"},
        "qualified new runtime inventory")
    ids = [_STEP_ID] if step else list(_TIDS if translated else _IDS if qualification["p3_qualified"] else _IDS[:3])
    _require(qualification.get("method", "fixed-command-explicit-integration-precision-v1") == request.get("method", "fixed-command-explicit-integration-precision-v1")
             and qualification.get("origin_mode", "ssb") == request.get("origin_mode", "ssb"), "qualified method/origin identity")
    if step:
        _step_anchors(data, qualification)
    elif translated:
        _translated_anchors(data, qualification)
    _require(type(qualification["p3_qualified"]) is bool and qualification["qualified_profile_ids"] == ids
             and qualification["native_qualification"] == {
                 "qualified_profile_ids": ids, "p3_qualified": qualification["p3_qualified"],
                 **({"step_refinement_qualified": True} if step else {})}, "native qualification floor")
    cresult = _json_bytes(continuous["run/science/result.json"])
    bundle = _json_bytes(continuous["run/science/input.json"])
    cplan = _json_bytes(continuous["run/science/plan.json"])
    selected = _archived(continuous, "run/science/", cresult["selected"])["payload"]
    returned = _archived(continuous, "run/science/", cresult["optimizer"])["payload"]
    _require(_same(bundle, data["bundle"]) and _same(selected, data["selected"]), "literal archived bundle and selected objective")
    _require(returned["selected"] == cresult["selected"] and returned["q_hex"] == selected["observation"]["q_hex"]
             and returned["raw_z_hex"] == selected["observation"]["raw_z_hex"] == returned["optimizer"]["x_hex"],
             "genuine archived returned point")
    mapped = [float(Fraction(float.fromhex(c))+Fraction(float.fromhex(z)))
              for c, z in zip(cplan["center_q_hex"], returned["raw_z_hex"])]
    _require([v.hex() for v in mapped] == returned["q_hex"], "exact archived centered mapping")
    admission = _json_bytes(continuous["run/admission-request.json"])
    _require(admission["source_sha256"] == sources["original_runtime_source_sha256"]
             and admission["scipy_source_sha256"] == sources["current_scipy_source_sha256"], "literal archived69/seven ancestry")
    repo = Path(request["repository"])
    prior = bundle["inputs"]["native"]["prior"]["source_sha256"]
    physical = {str(repo/"src/space_nav"/name): digest for name, digest in prior.items()}
    preflight = bundle["inputs"]["native"]["preflight"]
    _require(physical == sources["original_physical_source_sha256"]
             and preflight["physical_source_sha256"] == physical
             and preflight["resource_sha256"] == sources["resource_sha256"]
             and preflight["conda_record_sha256"] == sources["conda_record_sha256"], "literal archived44/15/four protection")
    pair = _json_bytes(paired["run/result.json"])
    archived_rows = [_archived(paired, "run/", item) for item in pair["rows"]]
    _require(pair["process_passed"] is True and pair["tighter_repeat_exact"] is True
             and pair["first_error"] is None and pair["qualification_only"] is (not retained), "complete archived existing pair")
    _require(_same(archived_rows[0], data["saved_p0"]) and all(_same(archived_rows[0][k], archived_rows[1][k])
             for k in ("boundary_states_si", "boundary_masses_kg", "final_state_si", "final_mass_kg", "settings")),
             "literal archived existing tighter and exact repeat")
    for row in archived_rows:
        _require(row["controls_hex"] == selected["row"]["controls_hex"]
                 and row["parameters_hex"] == selected["row"]["parameters_hex"]
                 and row["phase_hex"] == selected["observation"]["phase_hex"], "archived paired same delivered point")



def _translated_anchors(data: dict[str, Any], qualification: dict[str, Any]) -> None:
    request = data['request']
    _require(request['origin_mode'] == _MODE and qualification['p3_qualified'] is False, 'translated prescription without P3')
    prior_ref = qualification['prior_qualification']
    if request['data_profile'] == 'retained':
        _require(prior_ref['sha256'] == 'd4ed8c06bffa1aa11fbe86bac3885b5aeeddb774a9a8839db7218f29476efcc4'
            and request['ssb_source']['sha256'] == '7402727780d0418cca58881a3927a5f394f8b336d32170fce4223a33e25e8a4b', 'published prior72 and completed SSB anchors')
    prior = _read(_external(prior_ref))
    old = qualification['prior_qualified_runtime_source_sha256']
    current = qualification['runtime_source_sha256']
    _require(prior['runtime_source_sha256'] == old and len(old) == 72 and set(old) == set(current)
        and prior['status'] == 'qualified-for-retained-calculation'
        and prior['ancestral_runtime_source_sha256'] == qualification['ancestral_runtime_source_sha256']
        and prior['qualified_scipy_source_sha256'] == qualification['qualified_scipy_source_sha256'], 'literal prior qualified72 source/ancestry identity')
    allowed = {'trajectory.py', 'research.py', 'research_propagation.py', 'research_sensitivity_native.py', '_owner_endpoint_run.py',
               'research_precision_profiles.py', 'research_precision_campaign.py', 'research_precision_audit.py'}
    _require(all(old[name] == digest or Path(name).name in allowed for name, digest in current.items()), 'only eight declared qualified runtime changes')
    members = _capsule(request['ssb_source'])
    owner, result, audit, completion, plan = [_json_bytes(members[name]) for name in (
        'run/owner-completion.json', 'run/science/result.json', 'run/science/audit.json', 'run/science/completion.json', 'run/science/plan.json')]
    _require(owner['passed'] is True and owner['child_exit_code'] == 0 and owner['first_error'] is None
        and owner['completion_sha256'] == sha256(members['run/science/completion.json']).hexdigest()
        and completion['passed'] is True and completion['first_error'] is None
        and completion['result_sha256'] == audit['result_sha256'] == sha256(members['run/science/result.json']).hexdigest()
        and completion['audit_sha256'] == sha256(members['run/science/audit.json']).hexdigest()
        and result['status'] == 'completed' and result['first_error'] is None
        and audit['passed'] is True and audit['complete'] is True, 'completed authenticated SSB source')
    selected = data['selected']
    _require(plan['q_hex'] == selected['observation']['q_hex'] and plan['phase_hex'] == selected['observation']['phase_hex']
        and plan['controls_hex'] == selected['row']['controls_hex'], 'same delivered SSB comparison point')
    rows = [_archived(members, 'run/science/', item)['payload']['row'] for item in result['rows']]
    _require(len(rows) == 4, 'four archived higher SSB observations')
    values = [plan['imported_p0_fields'], rows[0], rows[2]]
    for i, row in enumerate(values):
        _require(_same(row['settings'], _settings(i)) and row['controls_hex'] == selected['row']['controls_hex']
            and row['parameters_hex'] == selected['row']['parameters_hex'] and row['phase_hex'] == selected['observation']['phase_hex'], 'literal SSB integrator/physical point')
    _require(all(_same(values[0][key], data['saved_p0'][key]) for key in ('boundary_states_si', 'boundary_masses_kg', 'final_state_si', 'final_mass_kg', 'settings')),
        'saved SSB P0 archive parity')
    for first, second in ((rows[0], rows[1]), (rows[2], rows[3])):
        _require(all(_same(first[key], second[key]) for key in ('boundary_states_si', 'boundary_masses_kg', 'boundary_epochs_tdb_s', 'boundary_labels', 'settings')), 'saved exact SSB repeats')
    _require(_same(data['ssb_profiles'], dict(zip(_TIDS, values))), 'literal archived SSB diagnostic operands')


def _step_anchors(data: dict[str, Any], qualification: dict[str, Any]) -> None:
    """Authenticate the four imported rows against the entire saved 0407 source."""
    request = data["request"]
    _require(request["origin_mode"] == _MODE and qualification["p3_qualified"] is False
             and qualification["step_refinement_qualified"] is True, "step-only eligibility")
    if request["data_profile"] == "retained":
        for key, digest in (("baseline_source", "b92641831f6c3a41e946eb291786c5cf31f6ea5f2f6cfd0ba25eb9cad5cec28f"),
                            ("baseline_outcome", "27ad69f3d8769a7df2fd2f99dc7dba3515ab55b5cad9355bd3cc28ab502fd1da")):
            _require(request[key]["sha256"] == digest, "published 0407 baseline identity")
        _require(qualification["baseline_qualification"]["sha256"] ==
                 "ea15062424bf4548547e8c7c34fda1d40405abd0e504f8628a36fc28f1310c93", "published qualification02")
    members = _capsule(request["baseline_source"])
    _require(_json_bytes(members["manifest.json"])["schema"] ==
             "ariadna-0407-fixed-origin-precision-evidence-v1", "0407 capsule schema")
    baseline_qualification = _read(_external(qualification["baseline_qualification"]))
    raw_qualification = members["qualification/0406-fixed-origin-qualification-02.json"]
    _require(sha256(raw_qualification).hexdigest() == qualification["baseline_qualification"]["sha256"]
             and _same(_json_bytes(raw_qualification), baseline_qualification), "literal archived qualification02")
    _require(baseline_qualification["schema"] == "ariadna-precision-campaign-qualification-v1"
             and baseline_qualification["status"] == "qualified-for-retained-calculation"
             and baseline_qualification["method"] == _TMETHOD and baseline_qualification["origin_mode"] == _MODE
             and baseline_qualification["p3_qualified"] is False
             and baseline_qualification["qualified_profile_ids"] == list(_TIDS), "baseline qualified T0/T1/T2 identity")
    old = baseline_qualification["runtime_source_sha256"]
    current = qualification["runtime_source_sha256"]
    _require(qualification["baseline_qualified_runtime_source_sha256"] == old
             and len(old) == 72 and set(old) == set(current), "exact baseline/current72 inventories")
    allowed = {"trajectory.py", "research.py", "research_propagation.py", "research_sensitivity_native.py",
               "research_precision_profiles.py", "research_precision_campaign.py", "research_precision_audit.py"}
    _require(all(old[name] == value or Path(name).name in allowed for name, value in current.items()),
             "only named step-only source changes")
    for name, value in old.items():
        _require(sha256(members["runtime/"+Path(name).name]).hexdigest() == value,
                 "archived baseline runtime bytes")
    _require(qualification["prior_qualification"] == baseline_qualification["prior_qualification"]
             and qualification["prior_qualified_runtime_source_sha256"] == baseline_qualification["prior_qualified_runtime_source_sha256"]
             and qualification["engineering_source_sha256"] == baseline_qualification["engineering_source_sha256"],
             "literal historical prior and unchanged engineering pin")
    for key in ("ancestral_runtime_source_sha256", "qualified_scipy_source_sha256"):
        _require(qualification[key] == baseline_qualification[key], "unchanged baseline ancestry "+key)
    owner, completion, result, audit, plan, baseline = [_json_bytes(members[name]) for name in (
        "run/owner-completion.json", "run/science/completion.json", "run/science/result.json",
        "run/science/audit.json", "run/science/plan.json", "run/science/input.json")]
    _require(owner["passed"] is True and owner["child_exit_code"] == 0 and owner["first_error"] is None
             and owner["completion_sha256"] == sha256(members["run/science/completion.json"]).hexdigest()
             and completion["passed"] is True and completion["first_error"] is None
             and completion["result_sha256"] == audit["result_sha256"] == sha256(members["run/science/result.json"]).hexdigest()
             and completion["audit_sha256"] == sha256(members["run/science/audit.json"]).hexdigest()
             and audit["passed"] is True and audit["complete"] is True
             and result["status"] == "completed" and result["first_error"] is None
             and result["checkout_unchanged"] is True and result["final_resources_verified"] is True,
             "complete authenticated baseline lifecycle")
    _require(result["method"] == _TMETHOD and result["origin_mode"] == _MODE
             and result["p3_qualified"] is False and result["records"] == 13
             and result["counters"] == {"evaluations_attempted": 6, "control_attempts": 6,
                                       "attempted_arcs": 18, "completed_arcs": 18}, "baseline six-call identity")
    _require(_same(baseline["bundle"], data["bundle"]) and _same(baseline["selected"], data["selected"])
             and _same(baseline["qualification"], baseline_qualification)
             and baseline["sources"]["current_runtime_source_sha256"] == old, "literal baseline physical point/source")
    for key in ("resource_sha256", "conda_record_sha256", "original_physical_source_sha256",
                "unchanged_original_source_sha256", "qualified_engineering_extensions"):
        _require(baseline["sources"][key] == data["sources"][key], "baseline unchanged protection "+key)
    _require(plan["profile_ids"] == list(_TIDS) and plan["method"] == _TMETHOD
             and all(_same(plan["settings"][name], _settings(i)) for i, name in enumerate(_TIDS)),
             "literal baseline T0/T1/T2 profiles")
    selected = data["selected"]
    _require(plan["q_hex"] == selected["observation"]["q_hex"]
             and plan["raw_z_hex"] == selected["observation"]["raw_z_hex"]
             and plan["controls_hex"] == selected["row"]["controls_hex"]
             and plan["phase_hex"] == selected["observation"]["phase_hex"]
             and _same(plan["target_state_si"], selected["observation"]["target_state_si"]),
             "baseline exactly joins selected commands and delivered target")
    _require(result["input_sha256"] == sha256(members["run/science/input.json"]).hexdigest()
             and result["plan_sha256"] == sha256(members["run/science/plan.json"]).hexdigest(), "baseline input/plan joins")
    before = _archived(members, "run/science/", result["frozen_before"])
    after = _archived(members, "run/science/", result["frozen_after"])
    _require(_same(before, after), "baseline checkout was frozen")
    previous: str | None = None
    record_names = sorted(name for name in members if name.startswith("run/science/records/"))
    _require(len(record_names) == 13, "complete baseline record inventory")
    for sequence, name in enumerate(record_names):
        record = _json_bytes(members[name])
        _require(name == f"run/science/records/{sequence:012d}.json"
                 and record["schema"] == "ariadna-precision-campaign-record-v1"
                 and record["sequence"] == sequence and record["previous_sha256"] == previous,
                 "baseline immutable record chain")
        previous = sha256(members[name]).hexdigest()
    _require(previous == result["last_record_sha256"] and len(result["rows"]) == 6, "baseline chain tip/rows")
    _require([item["path"] for item in result["rows"]] ==
             [f"records/{i:012d}.json" for i in (1, 3, 5, 7, 9, 11)], "original baseline row roles")
    rows = [_archived(members, "run/science/", item)["payload"]["row"] for item in result["rows"]]
    _require(set(data["baseline_rows"]) == set(_TIDS[1:])
             and set(data["baseline_source_refs"]) == set(_TIDS[1:]), "only four imported baseline rows")
    for i, name in enumerate(_TIDS):
        first, repeat = rows[2*i:2*i+2]
        for row in (first, repeat):
            _row(row, {}, i, data["bundle"]["inputs"], plan)
        _require(all(_same(first[key], repeat[key]) for key in (
            "boundary_states_si", "boundary_masses_kg", "boundary_epochs_tdb_s", "boundary_labels",
            "final_state_si", "final_mass_kg", "settings", "environment_inventory", "check_coverage",
            "event_coverage", "progress", "origin_mode", "origin_ledger")), "complete exact baseline repeats")
        if i:
            _require(_same(data["baseline_rows"][name], [first, repeat])
                     and data["baseline_source_refs"][name] == result["rows"][2*i:2*i+2],
                     "literal imported operands/references")
    outcome = _read(_external(request["baseline_outcome"]))
    _require(outcome["schema"] == "ariadna-0407-fixed-origin-precision-outcome-v1"
             and all(outcome[key] is True for key in ("process_passed", "primary_audit_passed",
                  "independent_saved_row_review_passed", "checkout_unchanged", "final_resources_verified"))
             and outcome["first_error"] is None and outcome["counters"] == result["counters"]
             and outcome["qualification"]["sha256"] == qualification["baseline_qualification"]["sha256"]
             and outcome["evidence"]["sha256"] == request["baseline_source"]["sha256"]
             and outcome["evidence"]["bytes"] == _external(request["baseline_source"]).stat().st_size
             and outcome["evidence"]["members"] == len(members), "published baseline outcome joins")
    _require(result["repeats_exact"] == {_id: True for _id in _TIDS}
             and outcome["repeats_exact"] == result["repeats_exact"]
             and outcome["contracting"] is True and outcome["point_consistency_established"] is False
             and outcome["termination"] == result["termination"] == "qualified-floor",
             "baseline contracting unresolved question")


def _step_trace(row: dict[str, Any], inputs: dict[str, Any], plan: dict[str, Any], *, complete: bool) -> None:
    """Check accepted full-step evidence independently from guard-call counts."""
    trace = row["accepted_step_trace"]
    _require(type(trace) is dict and set(trace) == {"schema", "arcs"}
             and trace["schema"] == "ariadna-native-accepted-step-trace-v1", "accepted trace schema")
    arcs = trace["arcs"]
    _require(type(arcs) is list and len(arcs) <= 3 and (not complete or len(arcs) == 3), "accepted trace arc count")
    attempted, completed = row.get("attempted_arcs"), row.get("completed_arcs")
    if type(completed) is int:
        _require(completed <= len(arcs) <= min(completed+1, 3), "accepted trace completed prefix")
    if type(attempted) is int:
        _require(len(arcs) <= attempted, "accepted trace attempted prefix")
    controls = _decode(plan["controls_hex"], 6)
    candidate = inputs["context"]["candidate"]
    first, last = candidate["departure_epoch_tdb_s"], candidate["arrival_epoch_tdb_s"]
    epochs = [first, first+controls[2], last-controls[5], last]
    names = {"arc", "initial_epoch_tdb_s_hex", "terminal_epoch_tdb_s_hex", "save_frequency_in_steps",
             "intervals_s_hex", "interval_count", "minimum_interval_s_hex", "maximum_interval_s_hex",
             "native_start_error_s_hex", "native_final_error_s_hex", "native_span_s_hex"}
    for i, arc in enumerate(arcs):
        _require(type(arc) is dict and set(arc) == names and arc["arc"] == _ARCS[i]
                 and type(arc["save_frequency_in_steps"]) is int and arc["save_frequency_in_steps"] == 1,
                 "accepted full-step provenance")
        _require(_decode([arc["initial_epoch_tdb_s_hex"]], 1)[0].hex() == float(epochs[i]).hex()
                 and abs(_decode([arc["terminal_epoch_tdb_s_hex"]], 1)[0]-epochs[i+1]) <= 1e-6,
                 "native accepted endpoints")
        _require(all(abs(v) <= 1e-6 for v in _decode([
            arc["native_start_error_s_hex"], arc["native_final_error_s_hex"]], 2)), "native endpoint errors")
        span = _decode([arc["native_span_s_hex"]], 1)[0]
        _require(span > 0 and abs(Fraction(span)-(Fraction(epochs[i+1])-Fraction(epochs[i]))) <= Fraction(1e-6),
                 "native span coverage with unchanged time guard")
        words = arc["intervals_s_hex"]
        _require(type(words) is list and bool(words), "nonempty accepted intervals")
        intervals = _decode(words, len(words))
        cap = _step_settings()[_ARCS[i]]["maximum_step_s"]
        _require(type(arc["interval_count"]) is int and arc["interval_count"] == len(intervals)
                 and all(0 < interval <= cap for interval in intervals), "accepted interval progress/count/ceiling")
        _require(arc["minimum_interval_s_hex"] == min(intervals).hex()
                 and arc["maximum_interval_s_hex"] == max(intervals).hex(), "accepted interval exact extrema")


def _step_diagnostics(rows: dict[int, dict[str, Any]], target: list[float]) -> dict[str, Any]:
    """Derive separate saved-row diagnostics, never the older native residual."""
    delivered_target = _vector(target, 6)
    activity: list[dict[str, Any]] = []
    misses: list[dict[str, Any]] = []
    for repeat, row in sorted(rows.items()):
        arcs: list[dict[str, Any]] = []
        for trace in row["accepted_step_trace"]["arcs"]:
            name = trace["arc"]
            maximum = float.fromhex(trace["maximum_interval_s_hex"])
            ceiling = _step_settings()[name]["maximum_step_s"]
            arcs.append({"arc": name, "maximum_step_s": ceiling,
                         "observed_maximum_interval_s": maximum,
                         "ceiling_attained": maximum == ceiling})
        activity.append({"profile_id": _STEP_ID, "repeat_index": repeat, "arcs": arcs})
        delta = [Fraction(a)-Fraction(b) for a, b in zip(
            _vector(row["final_state_si"], 6), delivered_target)]
        position = sum((v*v for v in delta[:3]), Fraction())
        velocity = sum((v*v for v in delta[3:]), Fraction())
        misses.append({"profile_id": _STEP_ID, "repeat_index": repeat,
                       "target_source": "plan.target_state_si",
                       "position_m": math.sqrt(float(position)), "velocity_m_s": math.sqrt(float(velocity)),
                       "position_squared_fraction": str(position), "velocity_squared_fraction": str(velocity)})
    return {"step_cap_activity": activity, "delivered_target_misses": misses}


def _origin_ledger(row: dict[str, Any], inputs: dict[str, Any], *, complete: bool) -> None:
    ledger = row['origin_ledger']
    _require(row['origin_mode'] == _MODE and set(ledger) == {'mode', 'origin_rule', 'global_origin', 'orientation', 'arcs'}
        and ledger['mode'] == _MODE and ledger['origin_rule'] == 'incoming-canonical-ssb-position-v1'
        and ledger['global_origin'] == 'SSB' and ledger['orientation'] == 'J2000', 'actual constant inertial ledger identity')
    arcs = ledger['arcs']
    attempted = row.get('attempted_arcs')
    _require(type(arcs) is list and len(arcs) <= 3 and (not complete or len(arcs) == 3)
        and (type(attempted) is not int or len(arcs) == attempted), 'only actually attempted arc origin entries')
    states, masses = row.get('boundary_states_si', []), row.get('boundary_masses_kg', [])
    controls = _decode(row['controls_hex'], 6)
    candidate = inputs['context']['candidate']
    epochs = [candidate['departure_epoch_tdb_s'], candidate['departure_epoch_tdb_s']+controls[2],
              candidate['arrival_epoch_tdb_s']-controls[5], candidate['arrival_epoch_tdb_s']]
    initial = inputs['context']['initial_state']
    incoming = [*initial['position_m'], *initial['velocity_m_s']]
    incoming_mass = inputs['initial_mass_kg']
    terminals = 0
    for i, arc in enumerate(arcs):
        base_keys = {'arc', 'origin_name', 'origin_position_m_hex', 'initial_epoch_tdb_s_hex', 'initial_local_state_si_hex', 'terminal_local_state_si_hex'}
        terminal = arc['terminal_local_state_si_hex']
        _require(set(arc) == base_keys | ({'terminal_epoch_tdb_s_hex'} if terminal is not None else set())
            and arc['arc'] == _ARCS[i] and arc['origin_name'] == f'AriadnaResearchOrigin{i}', 'deterministic auxiliary origin and partial terminal schema')
        _require(arc['origin_name'] not in json.dumps(inputs['context']['environment']), 'auxiliary body absent from physical force/resource inventory')
        offset = _decode(arc['origin_position_m_hex'], 3)
        local = _decode(arc['initial_local_state_si_hex'], 7)
        _require(_same(offset, incoming[:3]) and _same(local, [0., 0., 0., *incoming[3:], incoming_mass])
            and _decode([arc['initial_epoch_tdb_s_hex']], 1)[0].hex() == float(epochs[i]).hex(), 'exact incoming canonical offset/local state/epoch')
        if complete:
            _require(i < len(states) and i < len(masses) and _same(incoming, states[i]) and _same(incoming_mass, masses[i]), 'accepted incoming boundary matches origin ledger')
        if terminal is not None:
            terminals += 1
            end = _decode(terminal, 7)
            actual_epoch = _decode([arc['terminal_epoch_tdb_s_hex']], 1)[0]
            _require(abs(actual_epoch-epochs[i+1]) <= 1e-6, 'actual native terminal epoch label')
            incoming = [end[j]+offset[j] for j in range(3)]+end[3:6]
            incoming_mass = end[6]
            if complete:
                _require(i+1 < len(states) and _same(incoming, states[i+1]) and _same(incoming_mass, masses[i+1]), 'exact position-only SSB addback')
        else:
            _require(not complete and i == len(arcs)-1, 'only final failed attempt lacks completed terminal')
    accepted = row.get('completed_arcs')
    if type(accepted) is int:
        _require(terminals == accepted if complete else accepted <= terminals <= min(accepted+1, len(arcs)),
            'native endpoints distinct from conservatively accepted completed arcs')



def _sources(value: dict[str, Any], *, translated: bool = False) -> dict[str, int]:
    counts = {"original_runtime_source_sha256": 69, "original_physical_source_sha256": 44,
              "unchanged_original_source_sha256": 40 if translated else 42, "qualified_numerical_extensions": 3 if translated else 2,
              "current_scipy_source_sha256": 7, "resource_sha256": 15, "conda_record_sha256": 4}
    if translated:
        counts["qualified_engineering_extensions"] = 1
    else:
        _require("qualified_engineering_extensions" not in value, "engineering extension is translated-only")
    for name, count in counts.items():
        _require(type(value[name]) is dict and len(value[name]) == count, "source inventory "+name)
    original = value["original_runtime_source_sha256"]
    current = value["current_runtime_source_sha256"]
    new = {str(Path(path).name) for path in set(current)-set(original)}
    _require(new == {"research_precision_profiles.py", "research_precision_campaign.py", "research_precision_audit.py"}
             and len(current) == 72 and set(original) <= set(current), "qualified runtime extension allowlist")
    changed = {Path(path).name for path in original if original[path] != current[path]}
    _require(changed <= {"research.py", "research_propagation.py", "research_sensitivity_native.py"} | ({"trajectory.py", "_owner_endpoint_run.py"} if translated else set()),
             "original runtime source transition")
    old_physical = value["original_physical_source_sha256"]
    unchanged = value["unchanged_original_source_sha256"]
    extensions = value["qualified_numerical_extensions"]
    _require({Path(p).name for p in extensions} == {"research.py", "research_propagation.py"} | ({"trajectory.py"} if translated else set()),
             "exact qualified numerical extensions")
    engineering = value["qualified_engineering_extensions"] if translated else {}
    _require(not translated or {Path(p).name for p in engineering} == {"_owner_endpoint_run.py"},
             "exact qualified engineering extension")
    _require(not set(extensions) & set(engineering)
             and set(extensions) | set(engineering) <= set(old_physical)
             and set(unchanged) == set(old_physical)-set(extensions)-set(engineering),
             "disjoint literal original44 ancestry")
    _require(all(unchanged[p] == old_physical[p] == current[p] for p in unchanged),
             "original physical bytes unchanged")
    _require(all(current[p] == h for mapping in (extensions, engineering) for p, h in mapping.items()),
             "qualified extension current identity")
    _require(all(original.get(p) == h for p, h in old_physical.items()), "literal historical44 ancestry")
    for name in ("current_runtime_source_sha256", "current_scipy_source_sha256", "resource_sha256", "conda_record_sha256"):
        for path, digest in value[name].items():
            _require(_pin(Path(path)) == digest, "current pinned bytes "+path)
    return {name: len(mapping) for name, mapping in value.items() if isinstance(mapping, dict)}


def _row(row: dict[str, Any], point: dict[str, Any], index: int,
         inputs: dict[str, Any], plan: dict[str, Any]) -> None:
    for key, value in point.items():
        _require(_same(row.get(key), value), "frozen native point "+key)
    translated = plan.get("origin_mode") == _MODE
    step = plan.get("method") == _STEP_METHOD
    ids = (*_TIDS, _STEP_ID) if step else _TIDS if translated else _IDS
    _require(row["profile"] == row["actual_profile"] == ids[index], "actual explicit profile")
    if translated:
        _origin_ledger(row, inputs, complete=True)
    _require(row["outcome"] == "completed" and not row.get("error") and not row.get("reason"),
             "complete native row")
    for key, expected in (("control_attempts", 1), ("attempted_arcs", 3), ("completed_arcs", 3)):
        _require(type(row[key]) is int and row[key] == expected, "native budget-origin "+key)
    _require(_same(row["settings"], _step_settings() if step else _settings(index)), "independent explicit settings")
    if step:
        _step_trace(row, inputs, plan, complete=True)
    _require([v.hex() for v in _vector(row["parameters"], 6)] == row["parameters_hex"]
             and [v.hex() for v in _vector(row["controls"], 6)] == row["controls_hex"], "numeric physical words")
    _require(row["parameters_hex"] == plan["q_hex"][:6] and row["controls_hex"] == plan["controls_hex"]
             and row["phase_hex"] == plan["phase_hex"], "same delivered physical point")
    states = row["boundary_states_si"]
    _require(type(states) is list and len(states) == 4, "four boundary states")
    for state in states:
        _vector(state, 6)
    masses = _vector(row["boundary_masses_kg"], 4)
    _require(_same(masses[0], inputs["initial_mass_kg"]), "exact initial mass operand")
    _require(_same(states[-1], row["final_state_si"]) and _same(masses[-1], row["final_mass_kg"]),
             "exact final boundary identity")
    context = inputs["context"]
    initial = context["initial_state"]
    _require(_same(states[0], initial["position_m"]+initial["velocity_m_s"]), "fixed initial state")
    controls = _decode(plan["controls_hex"], 6)
    candidate = context["candidate"]
    first, last = candidate["departure_epoch_tdb_s"], candidate["arrival_epoch_tdb_s"]
    epochs = [first, first+controls[2], last-controls[5], last]
    _require(all(a < b for a, b in zip(epochs, epochs[1:])), "representable epoch progress")
    _require(_same(row["boundary_epochs_tdb_s"], epochs), "exact boundary epochs")
    _require(tuple(row["boundary_labels"]) == _LABELS, "boundary labels")
    _require(type(row["checked_state_count"]) is int and row["checked_state_count"] >= 4
             and row["check_coverage"] == _COVERAGE
             and row["progress"] == {"attempted_arcs": 3, "completed_arcs": 3, "continuous_safety_verified": False},
             "actual sampled checks and native progress")
    native_target = inputs["target_state_si"]
    residual = [a-b for a, b in zip(row["final_state_si"], native_target)]
    scaled = [v/unit for v, unit in zip(residual, [1000.]*3+[.01]*3)]
    _require(_same(row["residual_si"], residual) and _same(row["scaled_residual"], scaled),
             "native fixed-target residual semantics")
    _require(row["checked_arc_count"] == 3 and type(row["checked_arc_count"]) is int,
             "three checked arcs")
    coverage = row["event_coverage"]
    _require(coverage["complete"] is True and row["progress"]["continuous_safety_verified"] is False
             and coverage == {"checked_arc_count": 3, "complete": True,
                         "coverage_interval_tdb_s": [first, last],
                         "source": "existing-three-arc-composer"}, "declared event coverage")
    _require(_same(row["environment_inventory"], context["environment"]), "fresh physical environment inventory")
    rate, initial_mass = Fraction(inputs["mass_rate_kg_s"]), Fraction(inputs["initial_mass_kg"])
    expected = [initial_mass, initial_mass-rate*Fraction(controls[2]),
                initial_mass-rate*Fraction(controls[2]),
                initial_mass-rate*(Fraction(controls[2])+Fraction(controls[5]))]
    _require(all(inputs["dry_mass_kg"] < mass <= initial_mass and abs(Fraction(mass)-wanted) <= Fraction(1e-6)
                 for mass, wanted in zip(masses, expected)), "constant-rate mass ledger")
    _require(masses[1].hex() == masses[2].hex(), "exact coast mass handoff")


def _refusal(directory: Path, result: dict[str, Any]) -> dict[str, Any]:
    _require(result["schema"] == "ariadna-precision-campaign-result-v1" and result["status"] == "failed"
             and type(result["first_error"]) is str and bool(result["first_error"]), "honest preflight refusal")
    _require(result["input_sha256"] is None and result["plan_sha256"] is None and not result["rows"]
             and all(type(v) is int and v == 0 for v in result["counters"].values()), "zero native work on refusal")
    _require(result["point_consistency_established"] is False and all(result[name] is False for name in (
        "scientific_acceptance", "model_adopted", "continuous_safety_verified")), "refusal cannot claim science")
    previous: str | None = None
    first_saved_error: str | None = None
    paths = sorted((directory/"records").iterdir())
    for index, path in enumerate(paths):
        record = _read(path)
        _require(path.name == f"{index:012d}.json" and record["sequence"] == index
                 and record["previous_sha256"] == previous and record["kind"] == "failure"
                 and bool(record["payload"]["error"]), "retained preflight failure chain")
        if index == 0:
            first_saved_error = record["payload"]["error"]
        previous = _pin(path)
    _require(result["first_error"] == first_saved_error, "preflight original first error retained")
    _require(result["p0_parity"] is False and not result["repeats_exact"] and not result["decisions"],
             "preflight refusal cannot claim observations")
    _require(bool(paths) and len(paths) == result["records"] and previous == result["last_record_sha256"],
             "complete refusal chain")
    for key in ("frozen_before", "frozen_after"):
        if result[key] is not None:
            _ref(directory, result[key])
    return {"schema": "ariadna-precision-campaign-audit-v1", "passed": True, "complete": False,
            "first_error": None, "records": len(paths), "refusal_error": result["first_error"],
            "point_consistency_established": False, "scientific_acceptance": False,
            "model_adopted": False, "continuous_safety_verified": False}


def _coast_parent(request: dict[str, Any], *, step: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """Independently verify one immutable parent and select its assigned coast row."""
    prefix = "t3" if step else "baseline"
    profile = _COAST_IDS[int(step)]
    method = _STEP_METHOD if step else _TMETHOD
    design = "0409-step-refinement" if step else "0407-fixed-origin-precision"
    indices = (1, 3) if step else (9, 11)
    selected_ids = (0, 1) if step else (4, 5)
    retained = request["data_profile"] == "retained"
    members = _capsule(request[prefix+"_source"])
    outcome = _read(_external(request[prefix+"_outcome"]))
    _require(_json_bytes(members["manifest.json"])["schema"] == f"ariadna-{design}-evidence-v1"
             and outcome["schema"] == f"ariadna-{design}-outcome-v1", "coast parent archive/outcome schemas")
    joined = ["input", "plan", "result", "audit", "completion", "request"]
    data, plan, result, audit, completion, saved_request = [
        _json_bytes(members[_ARCHIVE_CLIP+name+".json"]) for name in joined]
    digests = {name: sha256(members[_ARCHIVE_CLIP+name+".json"]).hexdigest() for name in joined}
    owner = _json_bytes(members["run/owner-completion.json"])
    _require(owner["passed"] is True and owner["first_error"] is None and owner["child_exit_code"] == 0
             and owner["completion_sha256"] == digests["completion"]
             and completion["passed"] is True and completion["first_error"] is None
             and completion["audit_sha256"] == digests["audit"]
             and completion["result_sha256"] == audit["result_sha256"] == digests["result"]
             and audit["passed"] is True and audit["complete"] is True and audit["first_error"] is None
             and result["status"] == "completed" and result["first_error"] is None
             and result["checkout_unchanged"] is True and result["final_resources_verified"] is True,
             "coast parent successful process, independent audit and verified protection")
    _require(all(artifact["method"] == method and artifact["origin_mode"] == _MODE
                 for artifact in (saved_request, plan, result, completion, outcome))
             and _same(data["request"], saved_request)
             and all(audit[name+"_sha256"] == result[name+"_sha256"] == digests[name]
                     for name in ("input", "plan")), "coast parent method, origin and receipts")
    outcome_evidence = outcome["evidence"]
    _require(outcome_evidence["sha256"] == request[prefix+"_source"]["sha256"]
             and outcome_evidence["members"] == len(members)
             and outcome_evidence["bytes"] == Path(request[prefix+"_source"]["path"]).stat().st_size
             and all(outcome[k] is True for k in ("process_passed", "primary_audit_passed",
                     "independent_saved_row_review_passed", "checkout_unchanged", "final_resources_verified"))
             and outcome["first_error"] is None and outcome["counters"] == result["counters"]
             and outcome["repeats_exact"] == result["repeats_exact"] and result["repeats_exact"][profile] is True,
             "coast parent published outcome and repeat joins")
    qname = "0408-step-refinement-qualification.json" if step else "0406-fixed-origin-qualification-02.json"
    raw_q = members["qualification/"+qname]
    _require(sha256(raw_q).hexdigest() == outcome["qualification"]["sha256"]
             and _same(_json_bytes(raw_q), data["qualification"]), "coast parent literal archived qualification")
    old = data["sources"]["current_runtime_source_sha256"]
    _require(old == data["qualification"]["runtime_source_sha256"] and len(old) == 72
             and all(sha256(members["runtime/"+Path(name).name]).hexdigest() == digest for name, digest in old.items()),
             "coast parent archived runtime bytes")
    before = _archived(members, _ARCHIVE_CLIP, result["frozen_before"])
    after = _archived(members, _ARCHIVE_CLIP, result["frozen_after"])
    _require(_same(before, after) and (not retained or before["head"] == outcome["base_revision"]), "coast parent frozen checkout")
    records = sorted(name for name in members if name.startswith(_ARCHIVE_CLIP+"records/"))
    previous: str | None = None
    for index, name in enumerate(records):
        record = _json_bytes(members[name])
        _require(name == _ARCHIVE_CLIP+f"records/{index:012d}.json" and record["sequence"] == index
                 and record["previous_sha256"] == previous, "coast parent immutable journal")
        previous = sha256(members[name]).hexdigest()
    count = 2 if step else 6
    _require(len(records) == result["records"] == audit["records"] == 2*count+1
             and previous == result["last_record_sha256"]
             and result["counters"] == {"evaluations_attempted": count, "control_attempts": count,
                                       "attempted_arcs": count*3, "completed_arcs": count*3},
             "coast parent complete archived-only work")
    rows = []
    for index, row_id in zip(indices, selected_ids, strict=True):
        note = result["rows"][row_id]
        _require(note["path"] == f"records/{index:012d}.json" and (not retained or note["sha256"] == _COAST_ARCHIVE_ROWS[index]),
                 "coast parent exact assigned journal row")
        record = _archived(members, _ARCHIVE_CLIP, note)
        row = record["payload"]["row"]
        _require(record["kind"] == "row" and record["payload"]["error"] is None
                 and row["role"] == "precision" and row["id"] == row["index"] == row_id,
                 "coast parent assigned precision observation")
        _row(row, {}, 3 if step else 2, data["bundle"]["inputs"], plan)
        rows.append(row)
    differing = {"id", "index", "started_monotonic_s", "finished_monotonic_s", "elapsed_s"}
    _require(_same(*({k: v for k, v in row.items() if k not in differing} for row in rows)),
             "archived exact same-profile coast repeat")
    if step:
        _require(data["baseline_source_refs"][_COAST_IDS[0]][0]["path"] == f"records/{9:012d}.json"
                 and data["baseline_source_refs"][_COAST_IDS[0]][1]["path"] == f"records/{11:012d}.json",
                 "T3 parent imported literal T2 roles")
        if retained:
            _require(all(data["baseline_source_refs"][_COAST_IDS[0]][j]["sha256"] == _COAST_ARCHIVE_ROWS[i]
                         for j, i in enumerate((9, 11))), "T3 parent imported archived T2 row hashes")
    return data, rows[0]


def _common_entry_anchors(data: dict[str, Any], *, static: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    """Authenticate saved coast operands without importing the producer or native science."""
    request, sources = data["request"], data["sources"]
    retained = request["data_profile"] == "retained"
    _require(request["method"] in (_COAST_METHOD, _CUTOFF_METHOD, _DEPARTURE_METHOD) and request["origin_mode"] == _MODE
             and (retained or request["data_profile"] == "synthetic-qualification"), "common-entry request identity")
    _require(("synthetic_factory" not in request) if retained else ("synthetic_factory" in request),
             "common-entry synthetic evaluator boundary")
    if retained:
        _require(all(request[k]["sha256"] == h for k, h in _COAST_ANCHORS.items()), "literal ADR0410 source pins")
    a2, r2 = _coast_parent(request, step=False)
    a3, r3 = _coast_parent(request, step=True)
    for key in ("bundle", "selected"):
        _require(_same(a2[key], a3[key]) and _same(a3[key], data[key]), "exact common-entry physical point "+key)
    _require(_same(a3["baseline_rows"][_COAST_IDS[0]][0], r2), "0409 literal imported T2 comparison row")
    _require(a3["request"]["baseline_source"]["sha256"] == request["baseline_source"]["sha256"]
             and a3["request"]["baseline_outcome"]["sha256"] == request["baseline_outcome"]["sha256"],
             "0409 lineage to the 0407 capsule and outcome")
    for key in ("original_runtime_source_sha256", "current_scipy_source_sha256", "original_physical_source_sha256",
                "unchanged_original_source_sha256", "qualified_engineering_extensions", "resource_sha256", "conda_record_sha256"):
        _require(a2["sources"][key] == a3["sources"][key] == sources[key], "unchanged common-entry protection "+key)
    _require(_same(r2["boundary_epochs_tdb_s"], r3["boundary_epochs_tdb_s"])
             and r2["controls_hex"] == r3["controls_hex"] == data["selected"]["row"]["controls_hex"]
             and r2["parameters_hex"] == r3["parameters_hex"] == data["selected"]["observation"]["q_hex"][:6]
             and r2["phase_hex"] == r3["phase_hex"] == data["selected"]["observation"]["phase_hex"],
             "coast parent same scheduled boundaries, commands and phase")
    if request["method"] == _DEPARTURE_METHOD:
        _departure_operands(data, (r2, r3))
    else:
        arc = r2["origin_ledger"]["arcs"][1]
        entry = {k: arc[k] for k in ("origin_name", "origin_position_m_hex", "initial_local_state_si_hex", "initial_epoch_tdb_s_hex")}
        end_word = float(r2["boundary_epochs_tdb_s"][2]).hex()
        _require(r2["origin_ledger"]["arcs"][2]["initial_epoch_tdb_s_hex"] == end_word, "literal archived arrival-ignition constructor word")
        entry["scheduled_end_epoch_tdb_s_hex"] = end_word
        _require(_same(data["coast_entry"], entry), "literal T2 supplied coast entry")
        baselines: dict[str, Any] = {}
        for row in (r2, r3):
            arc = row["origin_ledger"]["arcs"][1]
            baselines[row["profile"]] = {"end_si_hex": [v.hex() for v in _vector([*row["boundary_states_si"][2], row["boundary_masses_kg"][2]], 7)],
                                         "local_end_si_hex": arc["terminal_local_state_si_hex"],
                                         "terminal_epoch_tdb_s_hex": arc["terminal_epoch_tdb_s_hex"]}
        _require(_same(data["coast_baselines"], baselines), "literal pair of archived coast endpoint operands")
    current, old = sources["current_runtime_source_sha256"], a3["sources"]["current_runtime_source_sha256"]
    _require(set(current) == set(old) and all(old[p] == h or Path(p).name in _COAST_CHANGES for p, h in current.items()),
             "common-entry exact runtime ancestry from qualified 0409 bytes")
    _sources(sources, translated=True)
    if not static:
        _coast_qualification(data)
    return r2, r3


def _cutoff_inputs(data: dict[str, Any], rows: tuple[dict[str, Any], dict[str, Any]]) -> None:
    """Independently recover the switched handoff from the two validated ledgers."""
    t2, t3 = rows
    a = data["coast_entry"]
    fields = ("origin_name", "origin_position_m_hex", "initial_local_state_si_hex", "initial_epoch_tdb_s_hex")
    ledger = t3["origin_ledger"]["arcs"]
    coast = ledger[1]
    b_source = {key: coast[key] for key in fields}
    initial = _decode(b_source["initial_local_state_si_hex"], 7)
    o3 = _decode(b_source["origin_position_m_hex"], 3)
    o2 = _decode(a["origin_position_m_hex"], 3)
    start, stop = [_decode([a[key]], 1)[0] for key in ("initial_epoch_tdb_s_hex", "scheduled_end_epoch_tdb_s_hex")]
    _require(b_source["origin_name"] == a["origin_name"] == "AriadnaResearchOrigin1"
             and a["initial_local_state_si_hex"][:3] == b_source["initial_local_state_si_hex"][:3] == ["0x0.0p+0"]*3
             and b_source["initial_epoch_tdb_s_hex"] == a["initial_epoch_tdb_s_hex"]
             and ledger[2]["initial_epoch_tdb_s_hex"] == stop.hex() and start < stop,
             "matching historical cutoff constructor and end schedule")
    for row in (t2, t3):
        departure = row["origin_ledger"]["arcs"][0]
        origin = _decode(departure["origin_position_m_hex"], 3)
        terminal = _decode(departure["terminal_local_state_si_hex"], 7)
        _require(departure["terminal_epoch_tdb_s_hex"] == start.hex()
                 and [v.hex() for v in [*(a+b for a, b in zip(origin, terminal[:3], strict=True)), *terminal[3:]]]
                 == [v.hex() for v in _vector([*row["boundary_states_si"][1], row["boundary_masses_kg"][1]], 7)],
                 "actual departure terminal and cutoff SSB handoff")
    exact = [Fraction(x) + Fraction(y) - Fraction(z) for x, y, z in zip(o3, initial[:3], o2, strict=True)]
    decoded = [float(v) for v in exact]
    residual = [Fraction(word)-v for word, v in zip(decoded, exact, strict=True)]
    words = [v.hex() for v in decoded]
    canonical = [v.hex() for v in [*(x+y for x, y in zip(o2, decoded, strict=True)), *initial[3:]]]
    expected = [v.hex() for v in _vector([*t3["boundary_states_si"][1], t3["boundary_masses_kg"][1]], 7)]
    _require(not any(residual) and any(exact) and canonical == expected,
             "exact nonzero fixed-origin cutoff translation and canonical round trip")
    if data["request"]["data_profile"] == "retained":
        _require(words == ["-0x1.a800000000000p-12", "-0x1.6000000000000p-13", "-0x1.c000000000000p-12"]
                 and start.hex() == "0x1.d2d2d78a79c38p+29" and stop.hex() == "0x1.ded3028017aa6p+29",
                 "literal ADR0412 local input and schedule")
    _require(_same(data["cutoff_entries"], {
        _CUTOFF_ROLES[0]: a, _CUTOFF_ROLES[1]: {**a, "initial_local_state_si_hex": words + b_source["initial_local_state_si_hex"][3:]}
    }) and data["cutoff_translation"] == {
        "exact_position_m_fraction": list(map(str, exact)), "rounding_residual_m_fraction": list(map(str, residual)),
        "canonical_state_si_hex": canonical,
    }, "independently verified cutoff input and translation receipts")


def _cutoff_parent(data: dict[str, Any]) -> dict[str, str]:
    """Authenticate and check the previous common-entry control apart from the producer."""
    request = data["request"]
    retained = request["data_profile"] == "retained"
    for key, digest in _CUTOFF_ANCHORS.items():
        _require(not retained or request[key]["sha256"] == digest, "literal ADR0412 common-entry pin "+key)
    members = _capsule(request["common_entry_source"])
    outcome = _read(_external(request["common_entry_outcome"]))
    _require(_json_bytes(members["manifest.json"])["schema"] == "ariadna-0411-common-entry-coast-evidence-v1"
             and outcome["schema"] == "ariadna-0411-common-entry-coast-outcome-v1", "0411 archive and outcome schemas")
    e = outcome["evidence"]
    _require(e["members"] == len(members) and e["sha256"] == request["common_entry_source"]["sha256"]
             and e["bytes"] == Path(request["common_entry_source"]["path"]).stat().st_size,
             "0411 outcome binds whole capsule")
    names = ("request", "input", "plan", "result", "audit", "completion")
    raw = {name: members[f"run/{name}.json"] for name in names}
    digests = {name: sha256(value).hexdigest() for name, value in raw.items()}
    saved_request, saved, plan, result, audit, completion = map(_json_bytes, (raw[name] for name in names))
    _require(all(v["method"] == _COAST_METHOD and v["origin_mode"] == _MODE
                 for v in (saved_request, plan, result, audit, completion, outcome))
             and _same(saved["request"], saved_request)
             and all(request[k]["sha256"] == saved_request[k]["sha256"] for k in _COAST_ANCHORS)
             and all(_same(data[k], saved[k]) for k in ("bundle", "selected", "coast_entry", "coast_baselines")),
             "0411 identical archived campaign inputs and T2 entry")
    _require(outcome["first_error"] is None and outcome["process_passed"] is True
             and all(v["status"] == "completed" for v in (result, outcome))
             and all(v["first_error"] is None for v in (result, audit, completion))
             and audit["passed"] is audit["complete"] is completion["passed"] is True
             and completion["result_sha256"] == audit["result_sha256"] == digests["result"]
             and completion["audit_sha256"] == digests["audit"]
             and all(result[name+"_sha256"] == audit[name+"_sha256"] == digests[name] for name in ("input", "plan"))
             and result["checkout_unchanged"] is result["final_resources_verified"] is True,
             "0411 successful provenance and audit receipts")
    _require(_same(plan["coast_entry"], saved["coast_entry"]) and _same(outcome["entry"], saved["coast_entry"])
             and plan["profile_ids"] == list(_COAST_IDS)
             and _same(plan["settings"], {_COAST_IDS[0]: _settings(2)["coast"], _COAST_IDS[1]: _step_settings()["coast"]}),
             "0411 plan and outcome controls")
    _require(result["records"] == audit["records"] == 5 and result["termination"] == "coast-compared"
             and result["counters"] == outcome["counters"] == {
                 "attempted_arcs": 2, "completed_arcs": 2, "control_attempts": 0, "evaluations_attempted": 2},
             "0411 completed pair counters")
    paths = sorted(name for name in members if name.startswith("run/records/"))
    expected_kinds = ("attempt", "row", "attempt", "row", "decision")
    record_refs = []
    records = []
    previous: str | None = None
    for i, (path, kind) in enumerate(zip(paths, expected_kinds, strict=True)):
        record = _json_bytes(members[path])
        digest = sha256(members[path]).hexdigest()
        _require(path == f"run/records/{i:012d}.json" and record["kind"] == kind
                 and record["sequence"] == i and record["previous_sha256"] == previous
                 and (not retained or i not in _CUTOFF_ARCHIVE_ROWS or digest == _CUTOFF_ARCHIVE_ROWS[i]),
                 "0411 exact ordered record chain and pins")
        record_refs.append({"path": path.removeprefix("run/"), "sha256": digest})
        records.append(record["payload"])
        previous = digest
    _require(result["last_record_sha256"] == previous and result["rows"] == [record_refs[j] for j in (1, 3)]
             and result["decisions"] == [record_refs[4]], "0411 row and decision references")
    rows = []
    for i, profile in enumerate(_COAST_IDS):
        point = {"id": i, "index": i, "role": "coast", "profile": profile}
        attempt, payload = records[2*i:2*i+2]
        row = payload["row"]
        _require(_same(attempt, {"profile_id": profile, "repeat_index": 0, "point": point})
                 and payload["attempt"] == record_refs[2*i] and payload["error"] is None
                 and all(type(row[k]) is type(v) and row[k] == v for k, v in point.items()), "0411 exact replay operands")
        _coast_row(row, profile, saved, plan["settings"][profile])
        rows.append(row)
    baseline = data["coast_baselines"][_COAST_IDS[0]]
    _require(_same(data["common_entry_rows"], rows) and _coast_time(records[4]["time"], rows)
             and _same(outcome["native_time_comparison"], records[4]["time"]) and audit["coeval"] is True
             and audit["restart_words_match"] is outcome["t2_restart_words_match"] is True
             and all(rows[0][key] == baseline[key] for key in ("end_si_hex", "local_end_si_hex"))
             and rows[0]["step_trace"]["terminal_epoch_tdb_s_hex"] == baseline["terminal_epoch_tdb_s_hex"],
             "0411 literal coeval common-entry rows and exact T2 replay")
    if retained:
        independent, owner, cold = map(lambda k: _json_bytes(members[k]),
                                      ("independent.json", "owner-completion.json", "cold-audit.json"))
        _require(_same(independent, outcome["independent_review"]) and independent["review_passed"] is True
                 and independent["verification_error"] is None and owner["first_error"] is None
                 and owner["child_exit_code"] == 0 and cold["agrees_with_original"] is True
                 and cold["scientific_calls"] == 0 and _same(cold["audit"], audit)
                 and all(owner["outputs"][name+".json"] == digests[name] for name in ("result", "completion", "audit"))
                 and owner["claim_sha256"] == sha256(members["owner-claim.json"]).hexdigest()
                 and outcome["receipt_sha256"] == {
                     name: sha256(members[name]).hexdigest()
                     for name in ("independent.json", "cold-audit.json", "run/result.json", "run/audit.json", "run/completion.json")}
                 and all(outcome["parents"][key]["sha256"] == request[key]["sha256"] for key in _COAST_ANCHORS)
                 and _same(outcome["qualification"], saved_request["qualification"]) and outcome["records"] == 5,
                 "0411 successful owner and separate saved-only reviews")
    before = _archived(members, "run/", result["frozen_before"])
    after = _archived(members, "run/", result["frozen_after"])
    _require(_same(before, after), "0411 frozen evidence")
    sources = data["sources"]
    old = saved["sources"]["current_runtime_source_sha256"]
    _require(old == saved["qualification"]["runtime_source_sha256"] == data["common_entry_runtime_source_sha256"]
             and saved["qualification"]["common_entry_qualified"] is True
             and set(old) == set(sources["current_runtime_source_sha256"])
             and all(v == sources["current_runtime_source_sha256"][k] or Path(k).name in _COAST_CHANGES for k, v in old.items())
             and all(saved["sources"][k] == sources[k] for k in sources if k not in (
                 "current_runtime_source_sha256", "qualified_numerical_extensions")), "0411 runtime and resource ancestry")
    return old


def _cutoff_anchors(data: dict[str, Any], *, static: bool = False) -> None:
    """Verify inputs and exact arithmetic without any native or producer imports."""
    _require(data["request"]["method"] == _CUTOFF_METHOD, "fixed-origin cutoff method")
    historical = _common_entry_anchors(data, static=True)
    _cutoff_inputs(data, historical)
    previous = _cutoff_parent(data)
    if not static:
        _coast_qualification(data, previous=previous)


def _departure_operands(data: dict[str, Any], rows: tuple[dict[str, Any], dict[str, Any]]) -> None:
    """Derive the two departure controls and cutoffs from authenticated ledgers."""
    entry_fields = ("origin_name", "origin_position_m_hex", "initial_local_state_si_hex", "initial_epoch_tdb_s_hex")
    baselines: dict[str, Any] = {}
    for row in rows:
        burn, coast = row["origin_ledger"]["arcs"][:2]
        ignition, cutoff = [v.hex() for v in _vector(row["boundary_epochs_tdb_s"][:2], 2)]
        entry = {key: burn[key] for key in entry_fields} | {"scheduled_end_epoch_tdb_s_hex": cutoff}
        local_cutoff = burn["terminal_local_state_si_hex"]
        ssb_cutoff = [v.hex() for v in _vector([*row["boundary_states_si"][1], row["boundary_masses_kg"][1]], 7)]
        start, duration = float.fromhex(ignition), _decode(row["controls_hex"], 6)[2]
        _require(_same(entry, data["departure_entry"]) and burn["origin_name"] == "AriadnaResearchOrigin0"
                 and burn["initial_epoch_tdb_s_hex"] == ignition and (start+duration).hex() == cutoff
                 and burn["terminal_epoch_tdb_s_hex"] == coast["initial_epoch_tdb_s_hex"] == cutoff
                 and _departure_ssb(entry["origin_position_m_hex"], local_cutoff) == ssb_cutoff
                 and coast["origin_position_m_hex"] == ssb_cutoff[:3]
                 and coast["initial_local_state_si_hex"] == ["0x0.0p+0"]*3 + ssb_cutoff[3:],
                 "identical archived ignition and exact powered cutoff-to-coast handoff")
        baselines[row["profile"]] = {"end_si_hex": ssb_cutoff, "local_end_si_hex": local_cutoff,
                                      "terminal_epoch_tdb_s_hex": cutoff}
    _require(_same(data["departure_baselines"], baselines), "literal pair of archived powered cutoffs")
    if data["request"]["data_profile"] == "retained":
        entry = data["departure_entry"]
        _require((entry["initial_epoch_tdb_s_hex"], entry["scheduled_end_epoch_tdb_s_hex"]) ==
                 ("0x1.d2d247f9d7e7ap+29", "0x1.d2d2d78a79c38p+29"), "literal ADR0414 departure schedule")


def _departure_ssb(origin_words: list[str], local_words: list[str]) -> list[str]:
    origin, local = _decode(origin_words, 3), _decode(local_words, 7)
    return [v.hex() for v in [*(a+b for a, b in zip(origin, local[:3], strict=True)), *local[3:]]]


def _departure_parent(data: dict[str, Any]) -> dict[str, str]:
    """Verify E29.44 receipt and exact joins from 0413 coast entries to burn cutoffs."""
    request = data["request"]
    retained = request["data_profile"] == "retained"
    _require(not retained or all(request[k]["sha256"] == v for k, v in _DEPARTURE_ANCHORS.items()),
             "literal ADR0414 cutoff coast source and outcome pins")
    members = _capsule(request["cutoff_source"])
    outcome = _read(_external(request["cutoff_outcome"]))
    evidence = outcome["evidence"]
    _require(outcome["schema"] == "ariadna-0413-cutoff-state-coast-outcome-v1"
             and _json_bytes(members["manifest.json"])["schema"] == "ariadna-0413-cutoff-state-coast-evidence-v1"
             and evidence["sha256"] == request["cutoff_source"]["sha256"] and evidence["members"] == len(members)
             and evidence["bytes"] == Path(request["cutoff_source"]["path"]).stat().st_size,
             "0413 exact archive and published outcome join")
    raw = {name: members[f"run/{name}.json"] for name in ("request", "input", "plan", "result", "audit", "completion")}
    old_request, old_data, plan, result, audit, completion = map(_json_bytes, raw.values())
    checksum = {name: sha256(value).hexdigest() for name, value in raw.items()}
    counts = {"attempted_arcs": 2, "completed_arcs": 2, "control_attempts": 0, "evaluations_attempted": 2}
    _require(all(v["method"] == _CUTOFF_METHOD and v["origin_mode"] == _MODE
                 for v in (old_request, plan, result, audit, completion, outcome))
             and _same(old_request, old_data["request"]) and old_request["data_profile"] == request["data_profile"]
             and _same(old_data["selected"], data["selected"]) and _same(old_data["bundle"], data["bundle"])
             and all(request[k]["sha256"] == old_request[k]["sha256"] == outcome["parents"][k]["sha256"]
                     for k in _COAST_ANCHORS)
             and _same(old_request["qualification"], outcome["qualification"]), "0413 common point and parent lineage")
    _require(all(v["first_error"] is None for v in (completion, result, audit, outcome))
             and result["status"] == outcome["status"] == "completed" and result["termination"] == "cutoff-compared"
             and result["checkout_unchanged"] is result["final_resources_verified"] is True
             and result["qualification_only"] is (not retained)
             and audit["passed"] is audit["complete"] is completion["passed"] is outcome["process_passed"] is True
             and audit["coeval"] is audit["archive_epoch_matches"] is audit["restart_words_match"] is True
             and result["counters"] == outcome["counters"] == counts and result["records"] == audit["records"] == 5
             and completion["audit_sha256"] == checksum["audit"]
             and completion["result_sha256"] == audit["result_sha256"] == checksum["result"]
             and all(result[name+"_sha256"] == audit[name+"_sha256"] == checksum[name] for name in ("input", "plan")),
             "0413 successful immutable cutoff results and receipts")
    zero = {"equal": True, "delta_s_hex": "0x0.0p+0"}
    _require(_same(outcome["native_time_comparison"], {"start": zero, "end": zero})
             and _same(outcome["entries"], plan["cutoff_entries"])
             and _same(plan["cutoff_entries"], old_data["cutoff_entries"]), "0413 reported native times and exact inputs")
    if retained:
        reviewer = _json_bytes(members["independent.json"])
        cold = _json_bytes(members["cold-audit.json"])
        owner = _json_bytes(members["owner-completion.json"])
        _require(reviewer["review_passed"] is True and reviewer["verification_error"] is None
                 and cold["agrees_with_original"] is True and cold["scientific_calls"] == 0
                 and _same(cold["audit"], audit)
                 and owner["child_exit_code"] == 0 and owner["first_error"] is None
                 and all(owner["outputs"][k+".json"] == checksum[k] for k in ("result", "completion", "audit"))
                 and all(outcome["receipt_sha256"][k] == sha256(members[k]).hexdigest() for k in
                         ("run/result.json", "run/completion.json", "run/audit.json", "cold-audit.json", "independent.json")),
                 "0413 one-shot owner and independent audits")
    for profile, role in zip(_COAST_IDS, _CUTOFF_ROLES, strict=True):
        entry = plan["cutoff_entries"][role]
        cutoff = data["departure_baselines"][profile]
        _require(_departure_ssb(entry["origin_position_m_hex"], entry["initial_local_state_si_hex"]) == cutoff["end_si_hex"]
                 and entry["initial_epoch_tdb_s_hex"] == cutoff["terminal_epoch_tdb_s_hex"],
                 "0413 exact canonical ignition of the coast equals the archived powered cutoff")
    sources, old_sources = data["sources"], old_data["sources"]
    previous, current = old_sources["current_runtime_source_sha256"], sources["current_runtime_source_sha256"]
    _require(previous == old_data["qualification"]["runtime_source_sha256"] == data["cutoff_runtime_source_sha256"]
             and old_data["qualification"]["cutoff_state_qualified"] is True
             and len(previous) == 72 and set(previous) == set(current)
             and all(v == current[p] or Path(p).name in _COAST_CHANGES for p, v in previous.items())
             and all(old_sources[k] == sources[k] for k in sources if k not in (
                 "current_runtime_source_sha256", "qualified_numerical_extensions")), "0413 exact runtime/provenance transition")
    return previous


def _departure_anchors(data: dict[str, Any], *, static: bool = False) -> None:
    """Independently authenticate 0407/0409 burn operands and their 0413 use."""
    _require(data["request"]["method"] == _DEPARTURE_METHOD, "powered departure method")
    _common_entry_anchors(data, static=True)
    previous = _departure_parent(data)
    if not static:
        _coast_qualification(data, previous=previous)


def _coast_qualification(data: dict[str, Any], *, previous: dict[str, str] | None = None) -> None:
    request, sources = data["request"], data["sources"]
    qpath = _external(request["qualification"])
    q = _read(qpath)
    method = request["method"]
    cutoff = method == _CUTOFF_METHOD
    departure = method == _DEPARTURE_METHOD
    ids = [_STEP_ID] if cutoff else list(_COAST_IDS)
    flag = ("cutoff_state_qualified" if cutoff else
            "departure_qualified" if departure else "common_entry_qualified")
    _require(_same(q, data["qualification"]) and q["schema"] == "ariadna-precision-campaign-qualification-v1"
             and q["status"] == "qualified-for-retained-calculation"
             and q["method"] == method
             and q["origin_mode"] == _MODE and q["p3_qualified"] is False and q["qualification_only"] is True
             and q["retained_campaign_executed"] is False and q[flag] is True
             and q["qualified_profile_ids"] == ids and q["native_qualification"] == {
                 "qualified_profile_ids": ids, "p3_qualified": False, flag: True},
             "explicit qualified coast identity")
    if previous is not None:
        current = sources["current_runtime_source_sha256"]
        changes = {Path(path).name: digest for path, digest in current.items() if previous[path] != digest}
        source_key, transition_key = (("cutoff_qualified_runtime_source_sha256", "source_transition_from_0413")
                                      if departure else ("common_entry_qualified_runtime_source_sha256",
                                                         "source_transition_from_0411"))
        _require(q[source_key] == previous and q[transition_key] == changes,
                 "exact isolated qualification runtime source transition")
    full = q["required_full"]
    _require(type(full["exit_code"]) is int and full["exit_code"] == 0 and full["first_error"] is None
             and full["checkout_frozen"] is True and full["runtime_source_sha256"] == q["runtime_source_sha256"]
             and all(type(q["lane_counts"][k]) is int and q["lane_counts"][k] >= n
                     for k, n in (("portable", 10218), ("live", 434)))
             and all(q["checks"][k] is True for k in ("ruff", "strict", "cold", "native_oracles", "retained_static")),
             "qualified full portable/live and scoped lanes")
    for key, source in (("runtime_source_sha256", "current_runtime_source_sha256"),
                        ("qualified_scipy_source_sha256", "current_scipy_source_sha256"),
                        ("ancestral_runtime_source_sha256", "original_runtime_source_sha256"),
                        ("numerical_source_sha256", "qualified_numerical_extensions"),
                        ("engineering_source_sha256", "qualified_engineering_extensions")):
        _require(q[key] == sources[source], "qualified common-entry source join "+key)
    evidence = q["evidence"]
    evidence_path = _external({**evidence, "path": str(qpath.parent/evidence["path"])})
    with zipfile.ZipFile(evidence_path) as archive:
        _require(evidence_path.stat().st_size == evidence["bytes"] and len(archive.namelist()) == evidence["members"],
                 "qualified common-entry evidence capsule")

def _coast_delta(left: list[Fraction], right: list[Fraction]) -> list[Fraction]:
    return [a-b for a, b in zip(left, right, strict=True)]


def _coast_measures(delta: list[Fraction], *, comparable: bool) -> dict[str, Any]:
    squared = [sum((v*v for v in group), Fraction()) for group in (delta[:3], delta[3:6], delta[6:])]
    return {"position_delta_m": [float(v) for v in delta[:3]],
            "velocity_delta_m_s": [float(v) for v in delta[3:6]], "mass_delta_kg": float(delta[6]),
            "position_norm_m": math.sqrt(float(squared[0])),
            "velocity_norm_m_s": math.sqrt(float(squared[1])), "mass_abs_kg": float(abs(delta[6])),
            "signed_delta_fraction": [str(v) for v in delta],
            "passed": all(v <= gate for v, gate in zip(squared, _GATES, strict=True)) if comparable else None}


def _coast_exact_comparison(saved: list[list[float]], fresh: list[list[float]], *,
                            coeval: bool, archive_epoch_matches: bool) -> dict[str, Any]:
    """Independently verify and classify the three signed endpoint differences."""
    s2, s3, c2, c3 = [[Fraction(v) for v in _vector(state, 7)] for state in saved+fresh]
    restart = _coast_delta(c2, s2)
    common = _coast_delta(c3, c2)
    remainder = _coast_delta(s3, c3)
    _require([r+d+h for r, d, h in zip(restart, common, remainder, strict=True)] == _coast_delta(s3, s2),
             "signed coast decomposition of archived gap")
    return {"restart": _coast_measures(restart, comparable=archive_epoch_matches),
            "common_entry": _coast_measures(common, comparable=coeval),
            "archival_remainder": _coast_measures(remainder, comparable=False)}


def _coast_row(row: dict[str, Any], profile: str, data: dict[str, Any], settings: dict[str, Any],
               *, cutoff_role: str | None = None, departure: bool = False) -> dict[str, Any]:
    """Verify saved single-arc receipts and derive cap telemetry without science."""
    entry = data["departure_entry"] if departure else (
        data["coast_entry"] if cutoff_role is None else data["cutoff_entries"][cutoff_role])
    _require(row["outcome"] == "completed" and row["actual_profile"] == profile
             and row["thrust_enabled"] is departure
             and _same(row["entry"], entry) and _same(row["settings"], settings)
             and _same(row["environment_inventory"], data["bundle"]["inputs"]["context"]["environment"]),
             "native coast profile/entry/recipe/fresh environment identity")
    _require(all(type(row[name]) is int and row[name] == value for name, value in
                 (("control_attempts", 0), ("attempted_arcs", 1), ("completed_arcs", 1))), "one completed coast and no burn/command attempt")
    start, end = _decode([entry["initial_epoch_tdb_s_hex"], entry["scheduled_end_epoch_tdb_s_hex"]], 2)
    _decode(row["end_si_hex"], 7)
    _require(row["end_si_hex"] == _departure_ssb(entry["origin_position_m_hex"], row["local_end_si_hex"])
             and (departure or row["local_end_si_hex"][6] == entry["initial_local_state_si_hex"][6]),
             "position-only exact SSB add-back and constant coast mass")
    trace = row["step_trace"]
    _require(set(trace) == {"arc", "initial_epoch_tdb_s_hex", "terminal_epoch_tdb_s_hex", "save_frequency_in_steps",
                          "intervals_s_hex", "interval_count", "minimum_interval_s_hex", "maximum_interval_s_hex",
                          "native_start_error_s_hex", "native_final_error_s_hex", "native_span_s_hex"}
             and trace["arc"] == ("departure-burn" if departure else "coast")
             and type(trace["save_frequency_in_steps"]) is int
             and trace["save_frequency_in_steps"] == 1, "single accepted full-step native trace")
    label = _decode([trace["terminal_epoch_tdb_s_hex"]], 1)[0]
    start_error, offset, span = _decode([trace["native_start_error_s_hex"], trace["native_final_error_s_hex"],
                                         trace["native_span_s_hex"]], 3)
    _require(start_error == 0.0 and trace["initial_epoch_tdb_s_hex"] == start.hex()
             and abs(label-end) <= 1e-6 and abs(offset) <= 1e-6
             and span > 0 and abs(Fraction(span)-(Fraction(end)-Fraction(start))) <= Fraction(1e-6),
             "exact common start and unchanged native completion/coverage guards")
    # The native subtraction and float labels are separate projections. At an
    # exact rounding midpoint the adjacent label can be valid if the offset rounded to the tie.
    centre = Fraction(end) + Fraction(offset)
    _require(abs(Fraction(label)-centre) <= (Fraction(math.ulp(label))+Fraction(math.ulp(offset)))/2,
             "native final offset corroborates projected epoch label")
    words = trace["intervals_s_hex"]
    _require(type(words) is list and bool(words), "nonempty native accepted steps")
    intervals = _decode(words, len(words))
    cap = settings["maximum_step_s"]
    _require(type(trace["interval_count"]) is int and trace["interval_count"] == len(intervals)
             and all(0 < interval <= cap for interval in intervals)
             and trace["minimum_interval_s_hex"] == min(intervals).hex()
             and trace["maximum_interval_s_hex"] == max(intervals).hex(), "accepted full-step count/progress/ceiling/extrema")
    _require(type(row["checked_state_count"]) is int and row["checked_state_count"] >= len(intervals)+2
             and row["check_coverage"] == _COVERAGE, "sampled guard coverage, separate from accepted steps")
    if departure:
        _departure_history(row, data["bundle"]["inputs"], intervals)
        _departure_scheduled_time(row)
    return {"profile_id": profile, "maximum_step_s": cap, "interval_count": len(intervals),
            "observed_maximum_interval_s": max(intervals), "ceiling_attained": max(intervals) == cap}


def _coast_time(time: dict[str, Any], rows: list[dict[str, Any]], *, start: bool = False) -> bool:
    _require(set(time) == {"equal", "delta_s_hex"} and type(time["equal"]) is bool,
             "direct native time pair receipt")
    delta = _decode([time["delta_s_hex"]], 1)[0]
    offset_key, label_key = (("native_start_error_s_hex", "initial_epoch_tdb_s_hex") if start
                             else ("native_final_error_s_hex", "terminal_epoch_tdb_s_hex"))
    offsets = _decode([r["step_trace"][offset_key] for r in rows], 2)
    rounding = sum((Fraction(math.ulp(v))/2 for v in [delta, *offsets]), Fraction())
    _require(time["equal"] is (delta == 0.0)
             and abs(Fraction(delta)-(Fraction(offsets[1])-Fraction(offsets[0]))) <= rounding,
             "native pair comparison disagrees with independently audited time receipts")
    _require(not time["equal"] or rows[0]["step_trace"][label_key] == rows[1]["step_trace"][label_key],
             "coeval native epochs cannot have different labels")
    return time["equal"]


def _cutoff_replay(row: dict[str, Any], saved: dict[str, Any]) -> bool:
    fields = ("initial_epoch_tdb_s_hex", "terminal_epoch_tdb_s_hex",
              "native_start_error_s_hex", "native_final_error_s_hex")
    return all(row[k] == saved[k] for k in ("end_si_hex", "local_end_si_hex")) and all(
        row["step_trace"][k] == saved["step_trace"][k] for k in fields)


def _cutoff_differences(data: dict[str, Any], rows: list[dict[str, Any]],
                        *, coeval: bool | None, archive_epoch_matches: bool | None) -> dict[str, Any]:
    def vector(words: list[str]) -> list[Fraction]:
        return [Fraction(v) for v in _decode(words, 7)]

    c2, c3 = (vector(row["end_si_hex"]) for row in data["common_entry_rows"])
    a = vector(rows[0]["end_si_hex"])
    replay = _coast_delta(a, c3)
    metrics = {"replay_drift": _coast_measures(replay, comparable=False)}
    if len(rows) < 2:
        return metrics
    b = vector(rows[1]["end_si_hex"])
    s2, s3 = (vector(data["coast_baselines"][profile]["end_si_hex"]) for profile in _COAST_IDS)
    response = _coast_delta(b, a)
    response_local = _coast_delta(vector(rows[1]["local_end_si_hex"]), vector(rows[0]["local_end_si_hex"]))
    residual = _coast_delta(s3, b)
    _require([k+p+j for k, p, j in zip(replay, response, residual, strict=True)] == _coast_delta(s3, c3)
             and [sum(parts) for parts in zip(_coast_delta(c2, s2), _coast_delta(c3, c2),
                                              replay, response, residual, strict=True)] == _coast_delta(s3, s2),
             "exact signed cutoff and total archival decomposition")
    return {**metrics, "cutoff_response": _coast_measures(response, comparable=coeval is True),
            "cutoff_response_local": _coast_measures(response_local, comparable=False),
            "archival_residual": _coast_measures(residual, comparable=coeval is True and archive_epoch_matches is True)}


def _departure_history(row: dict[str, Any], inputs: dict[str, Any], intervals: list[float]) -> None:
    history, trace = row["history"], row["step_trace"]
    n = len(intervals)
    _require(type(history) is list and len(history) == n+1 and all(
        type(item) is dict and set(item) == {"epoch_tdb_s_hex", "local_si_hex"} for item in history),
        "accepted powered state inventory")
    labels = _decode([item["epoch_tdb_s_hex"] for item in history], n+1)
    m0, rate, dry = _vector([inputs["initial_mass_kg"], inputs["mass_rate_kg_s"], inputs["dry_mass_kg"]], 3)
    _require(rate > 0 and m0 > dry > 0 and
             history[0] == {"epoch_tdb_s_hex": trace["initial_epoch_tdb_s_hex"],
                            "local_si_hex": row["entry"]["initial_local_state_si_hex"]}
             and history[-1] == {"epoch_tdb_s_hex": trace["terminal_epoch_tdb_s_hex"],
                                 "local_si_hex": row["local_end_si_hex"]}, "powered history native entry and cutoff readback")
    for i, step in enumerate(intervals):
        previous, current = labels[i:i+2]
        roundoff = sum((Fraction(math.ulp(v))/2 for v in (previous, current, step)), Fraction())
        _require(previous <= current and abs(Fraction(current)-Fraction(previous)-Fraction(step)) <= roundoff,
                 "powered history projected labels corroborate ordered native intervals")
    for item, label in zip(history, labels, strict=True):
        mass = _decode(item["local_si_hex"], 7)[6]
        expected = Fraction(m0) - Fraction(rate)*(Fraction(label)-Fraction(labels[0]))
        _require(dry < mass <= m0 and abs(Fraction(mass)-expected) <= Fraction(1e-6),
                 "powered history follows the pinned constant mass rate")


def _departure_scheduled_time(row: dict[str, Any]) -> bool:
    receipt, trace = row["scheduled_cutoff_time"], row["step_trace"]
    _require(type(receipt) is dict and set(receipt) == {"equal", "delta_s_hex"} and type(receipt["equal"]) is bool,
             "direct scheduled native cutoff comparison")
    delta = _decode([receipt["delta_s_hex"]], 1)[0]
    _require(receipt["delta_s_hex"] == trace["native_final_error_s_hex"] and receipt["equal"] is (delta == 0)
             and (not receipt["equal"] or trace["terminal_epoch_tdb_s_hex"] == row["entry"]["scheduled_end_epoch_tdb_s_hex"]),
             "native scheduled cutoff comparison corroborates accepted trace")
    return receipt["equal"]


def _departure_replay(row: dict[str, Any], reference: dict[str, Any]) -> bool:
    return (row["step_trace"]["terminal_epoch_tdb_s_hex"] == reference["terminal_epoch_tdb_s_hex"]
            and all(row[k] == reference[k] for k in ("end_si_hex", "local_end_si_hex")))


def _departure_bracket(receipts: Any, rows: list[dict[str, Any]], *, start: bool, end: bool,
                       end_delta: float) -> dict[str, Any]:
    """Verify a complete native merge receipt and independently derive observed differences."""
    histories = [row["history"] for row in rows]
    sizes = [len(history) for history in histories]
    cursors = [0, 0]
    last_equal: list[int] | None = None
    preceding: list[int] | None = None
    first: list[int] | None = None
    interior = 0
    terminal_events = []
    _require(type(receipts) is list and bool(receipts), "nonempty powered native merge receipt")
    for event in receipts:
        _require(type(event) is list and len(event) == 3, "powered merge receipt shape")
        indices, delta = event[:2], event[2]
        matched = indices[0] is not None and indices[1] is not None
        _require(any(i is not None for i in indices) and all(i is None or
                 (type(i) is int and i == cursors[j] < sizes[j]) for j, i in enumerate(indices)),
                 "powered merge indices cover each ordered history exactly once")
        _require(delta == ("0x0.0p+0" if matched else None), "only matched native keys carry a zero delta")
        if any(i == sizes[j]-1 for j, i in enumerate(indices)):
            terminal_events.append(indices)
        current = [histories[j][i] if i < sizes[j] else None for j, i in enumerate(cursors)]
        labels = [float.fromhex(item["epoch_tdb_s_hex"]) if item is not None else math.inf for item in current]
        if matched:
            a, b = (histories[j][i] for j, i in enumerate(indices))
            _require(a["epoch_tdb_s_hex"] == b["epoch_tdb_s_hex"], "native merge match disagrees with projected labels")
            interior += int(all(0 < i < sizes[j]-1 for j, i in enumerate(indices)))
            different = any(x != y for x, y in zip(_decode(a["local_si_hex"], 7), _decode(b["local_si_hex"], 7), strict=True))
            if different and first is None:
                first, preceding = indices, last_equal
            elif not different:
                last_equal = indices
        else:
            present = 0 if indices[0] is not None else 1
            _require(labels[present] <= labels[1-present], "powered merge receipt contradicts projected epoch ordering")
        for j, i in enumerate(indices):
            cursors[j] += int(i is not None)
    finale = [n-1 for n in sizes]
    _require(cursors == sizes and start is (receipts[0][:2] == [0, 0])
             and end is (terminal_events == [finale]), "powered merge endpoint coverage agrees with direct native comparisons")
    if not end:
        early = 0 if end_delta > 0 else 1
        _require(terminal_events[0][early] == finale[early], "terminal merge order agrees with native end delta")
    return {"preceding_equal": preceding, "first_nonzero": first, "paired_interior_count": interior}


def _departure_measures(rows: list[dict[str, Any]], *, comparable: bool) -> dict[str, Any]:
    def source(row: dict[str, Any], field: str, width: int) -> list[Fraction]:
        target = row["entry"] if field == "origin_position_m_hex" else row
        return list(map(Fraction, _decode(target[field], width)))

    local2, local3 = [source(row, "local_end_si_hex", 7) for row in rows]
    ssb2, ssb3 = [source(row, "end_si_hex", 7) for row in rows]
    origin = source(rows[0], "origin_position_m_hex", 3)+[Fraction()]*4
    residual2 = [s-o-local for s, o, local in zip(ssb2, origin, local2, strict=True)]
    residual3 = [s-o-local for s, o, local in zip(ssb3, origin, local3, strict=True)]
    local = _coast_delta(local3, local2)
    canonical = _coast_delta(ssb3, ssb2)
    correction = _coast_delta(residual3, residual2)
    _require(not any(correction[3:]) and canonical == [a+b for a, b in zip(local, correction, strict=True)],
             "signed powered cutoff add-back rounding identity")
    return {"cutoff": _coast_measures(canonical, comparable=comparable),
            "cutoff_local": _coast_measures(local, comparable=False),
            "add_back_rounding": _coast_measures(correction, comparable=False)}


def _coast_journal(directory: Path, result: dict[str, Any], plan: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    method = data["request"]["method"]
    cutoff = method == _CUTOFF_METHOD
    departure = method == _DEPARTURE_METHOD
    profiles = (_STEP_ID, _STEP_ID) if cutoff else _COAST_IDS
    roles = _CUTOFF_ROLES if cutoff else _DEPARTURE_ROLES if departure else ("coast", "coast")
    archive_replay: dict[str, bool] = {}
    replay: bool | None = None
    paths = sorted((directory/"records").iterdir())
    previous: str | None = None
    pending: dict[str, str] | None = None
    first_error: str | None = None
    decision: dict[str, Any] | None = None
    attempts = 0
    rows: list[dict[str, Any]] = []
    row_refs: list[dict[str, str]] = []
    decision_refs: list[dict[str, str]] = []
    cap_activity: list[dict[str, Any]] = []
    counters = {"control_attempts": 0, "attempted_arcs": 0, "completed_arcs": 0}
    for index, path in enumerate(paths):
        record = _read(path)
        digest = _pin(path)
        ref = {"path": "records/"+path.name, "sha256": digest}
        _require(path.name == f"{index:012d}.json" and record["sequence"] == index
                 and record["schema"] == "ariadna-precision-campaign-record-v1" and record["previous_sha256"] == previous,
                 "immutable common-entry journal chain")
        previous = digest
        payload = record["payload"]
        kind = record["kind"]
        if kind == "attempt":
            _require(pending is None and first_error is None and decision is None and attempts < 2,
                     "no overlap, no continuation after failure, and no retry")
            profile = profiles[attempts]
            point = {"id": attempts, "index": attempts, "role": roles[attempts], "profile": profile}
            if departure:
                point["controls_hex"] = data["selected"]["row"]["controls_hex"]
            _require(not (cutoff or departure) or attempts == 0 or replay is True,
                     "second attempt requires verified first replay")
            _require(_same(payload, {"profile_id": profile, "repeat_index": 0, "point": point}), "exact coast schedule")
            pending = ref
            attempts += 1
        elif kind == "row":
            _require(pending is not None and payload["attempt"] == pending and first_error is None, "row retains its live attempted role")
            row, error = payload["row"], payload["error"]
            _require(error is None or (type(error) is str and bool(error)), "honest contextual coast error")
            profile, role = profiles[attempts-1], roles[attempts-1]
            for k, expected in (("id", attempts-1), ("index", attempts-1), ("role", role), ("profile", profile)):
                _require(type(row[k]) is type(expected) and row[k] == expected, "frozen coast row point "+k)
            if departure:
                _require(_same(row["controls_hex"], data["selected"]["row"]["controls_hex"]), "frozen powered departure controls")
            for k in counters:
                _require(type(row[k]) is int and row[k] in (0, 1), "bounded single-coast counter "+k)
                counters[k] += row[k]
            _require(row["control_attempts"] == 0 and row["completed_arcs"] <= row["attempted_arcs"],
                     "no controls and no invented successful work")
            if error is None:
                telemetry = _coast_row(row, profile, data, plan["settings"][profile],
                                       cutoff_role=role if cutoff else None, departure=departure)
                cap_activity.append({**telemetry, "role": role} if cutoff or departure else telemetry)
                rows.append(row)
                if cutoff and attempts == 1:
                    replay = _cutoff_replay(row, data["common_entry_rows"][1])
                if departure:
                    archive_replay[role] = _departure_replay(row, data["departure_baselines"][profile])
                    if attempts == 1:
                        replay = archive_replay[role] and _departure_scheduled_time(row)
            else:
                first_error = error
            row_refs.append(ref)
            pending = None
        elif kind == "decision":
            _require(decision is None and first_error is None and pending is None and len(rows) == 2
                     and set(payload) == {"time"}, "pair decision only after two valid fresh coasts")
            decision = payload["time"]
            decision_refs.append(ref)
        elif kind == "failure":
            error = payload["error"]
            _require(pending is None and type(error) is str and bool(error), "durable contextual failure")
            first_error = first_error or error
        else:
            _require(False, "unexpected common-entry journal record "+str(kind))
    _require(pending is None and len(paths) == result["records"] and previous == result["last_record_sha256"]
             and row_refs == result["rows"] and decision_refs == result["decisions"], "complete common-entry record joins")
    _require(all(type(result["counters"][k]) is int and result["counters"][k] == v for k, v in
                 {"evaluations_attempted": attempts, **counters}.items()), "actual common-entry counters")
    complete = result["status"] == "completed"
    _require((complete and first_error is None and result["first_error"] is None and decision is not None)
             or (result["status"] == "failed" and first_error is not None and result["first_error"] == first_error),
             "first failure preserved and no partial completion claim")
    coeval = None
    bracket = None
    if decision is not None:
        if cutoff or departure:
            fields = {"start", "end", "merge"} if departure else {"start", "end"}
            _require(set(decision) == fields, "fresh native start and end receipts")
            start = _coast_time(decision["start"], rows, start=True)
            end = _coast_time(decision["end"], rows)
            coeval = start and end
            if departure:
                bracket = _departure_bracket(decision["merge"], rows, start=start, end=end,
                                             end_delta=float.fromhex(decision["end"]["delta_s_hex"]))
                coeval = coeval and all(_departure_scheduled_time(row) for row in rows)
        else:
            coeval = _coast_time(decision, rows)
    if complete:
        compared = "cutoff-compared" if cutoff else "departure-compared" if departure else "coast-compared"
        _require(result["termination"] == (compared if coeval else "epoch-mismatch"), "terminal outcome matches native epoch comparison")
    info: dict[str, Any] = {"coeval": coeval, "archive_epoch_matches": None, "restart_words_match": None,
                           "comparisons": None, "step_cap_activity": cap_activity}
    if departure:
        historical = complete and coeval is True and all(archive_replay.values())
        info.update(archive_replay=archive_replay, historical_cutoff_reproduced=historical,
                    observation_bracket=bracket if complete else None,
                    comparisons=_departure_measures(rows, comparable=complete and coeval is True) if len(rows) == 2 else None)
    elif cutoff:
        entry_label = data["coast_baselines"][_STEP_ID]["terminal_epoch_tdb_s_hex"]
        label_match = rows[1]["step_trace"]["terminal_epoch_tdb_s_hex"] == entry_label if complete else None
        info.update(archive_epoch_matches=label_match, restart_words_match=replay)
        if rows:
            info["comparisons"] = _cutoff_differences(data, rows, coeval=coeval if complete else None,
                                                       archive_epoch_matches=label_match)
    elif complete:
        saved = [data["coast_baselines"][profile] for profile in _COAST_IDS]
        label_matches = all(r["step_trace"]["terminal_epoch_tdb_s_hex"] == s["terminal_epoch_tdb_s_hex"]
                            for r, s in zip(rows, saved, strict=True))
        exact = all(rows[0][k] == saved[0][k] for k in ("end_si_hex", "local_end_si_hex"))
        info.update(archive_epoch_matches=label_matches, restart_words_match=exact if label_matches else None,
                    comparisons=_coast_exact_comparison(
                        [_decode(r["end_si_hex"], 7) for r in saved], [_decode(r["end_si_hex"], 7) for r in rows],
                        coeval=coeval is True, archive_epoch_matches=label_matches))
    return info


def _audit_coast(directory: Path, data: dict[str, Any], plan: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Audit saved coast evidence without giving invalid or partial work a gate verdict."""
    request = data["request"]
    method = request["method"]
    cutoff = method == _CUTOFF_METHOD
    departure = method == _DEPARTURE_METHOD
    if departure:
        _departure_anchors(data)
        ids, fields = list(_COAST_IDS), ("departure_entry",)
        settings = {_COAST_IDS[0]: _settings(2)["departure-burn"], _STEP_ID: _step_settings()["departure-burn"]}
    elif cutoff:
        _cutoff_anchors(data)
        ids, fields = [_STEP_ID], ("cutoff_entries", "cutoff_translation")
        settings = {_STEP_ID: _step_settings()["coast"]}
    else:
        _common_entry_anchors(data)
        ids, fields = list(_COAST_IDS), ("coast_entry",)
        settings = {_COAST_IDS[0]: _settings(2)["coast"], _STEP_ID: _step_settings()["coast"]}
    _require(_same(request, _read(directory/"request.json")), "literal saved coast request")
    _require(all(a["method"] == method and a["origin_mode"] == _MODE for a in (plan, result))
             and plan["p3_qualified"] is False and result["p3_qualified"] is False
             and plan["profile_ids"] == ids and all(_same(plan[k], data[k]) for k in fields)
             and _same(plan["settings"], settings), "distinct method and literal coast plan")
    _require(result["qualification_only"] is (request["data_profile"] == "synthetic-qualification")
             and all(result[k] is False for k in ("scientific_acceptance", "model_adopted", "continuous_safety_verified",
                                                 "point_consistency_established", "p0_parity"))
             and not result["repeats_exact"] and not result["ssb_comparisons"], "coast result cannot claim full-route or physical success")
    obs = data["selected"]["observation"]
    _require(all(_same(plan[k], obs[k]) for k in ("q_hex", "raw_z_hex", "phase_hex", "target_state_si"))
             and plan["controls_hex"] == data["selected"]["row"]["controls_hex"]
             and plan["units"] == {"origin": "SSB", "orientation": "J2000", "time_scale": "TDB seconds since J2000",
                                     "position": "m", "velocity": "m/s", "mass": "kg"}, "coast mission identity and coordinate labels")
    metrics = _coast_journal(directory, result, plan, data)
    before, after = [_ref(directory, result[k]) for k in ("frozen_before", "frozen_after")]
    _require(before.read_bytes() == after.read_bytes() and result["checkout_unchanged"] is True,
             "frozen common-entry checkout")
    snapshot = _read(after)
    repo = Path(request["repository"])
    _require(all(not Path(name).is_absolute() and (repo/name).resolve().is_relative_to(repo.resolve())
                 and _pin(repo/name) == digest for name, digest in snapshot["files"].items()), "current frozen coast checkout members")
    pins_before, pins_after = [_read(directory/name) for name in ("pinned-before.json", "pinned-after.json")]
    _require(pins_before == pins_after and all(_pin(Path(name)) == digest for name, digest in pins_after.items()),
             "unchanged coast protected bytes")
    for mapping_name in ("current_runtime_source_sha256", "current_scipy_source_sha256", "resource_sha256", "conda_record_sha256"):
        _require(all(pins_before.get(p) == h for p, h in data["sources"][mapping_name].items()), "coast protected inventory "+mapping_name)
    anchors = (*_COAST_ANCHORS, *(_CUTOFF_ANCHORS if cutoff else _DEPARTURE_ANCHORS if departure else ()))
    factory = ("synthetic_factory",) if "synthetic_factory" in request else ()
    for key in (*anchors, "qualification", *factory):
        _require(pins_before.get(request[key]["path"]) == request[key]["sha256"], "coast protected request reference "+key)
    complete = result["status"] == "completed"
    _require(not complete or result["final_resources_verified"] is True, "final coast native resources verified before complete")
    return {"schema": "ariadna-precision-campaign-audit-v1", "method": method, "origin_mode": _MODE,
            "passed": True, "complete": complete, "first_error": None, "records": result["records"],
            "input_sha256": _pin(directory/"input.json"), "plan_sha256": _pin(directory/"plan.json"),
            "result_sha256": _pin(directory/"result.json"), "frozen_head": snapshot["head"], "frozen_snapshot_equal": True,
            "point_consistency_established": False, "scientific_acceptance": False, "model_adopted": False,
            "continuous_safety_verified": False, **metrics}


def _audit(directory: Path) -> dict[str, Any]:
    result = _read(directory/"result.json")
    if not (directory/"input.json").exists():
        return _refusal(directory, result)
    data, plan = [_read(directory/name) for name in ("input.json", "plan.json")]
    for value, name in ((data, "input"), (plan, "plan"), (result, "result")):
        _require(value["schema"] == f"ariadna-precision-campaign-{name}-v1", name+" schema")
    _require(result["input_sha256"] == _pin(directory/"input.json") and
             result["plan_sha256"] == _pin(directory/"plan.json"), "input/plan hashes")
    if data["request"].get("method") in (_COAST_METHOD, _CUTOFF_METHOD, _DEPARTURE_METHOD):
        return _audit_coast(directory, data, plan, result)
    _anchors(data)
    _require(_same(data["request"], _read(directory/"request.json")), "literal saved request")
    _require(data["request"].get("method", "fixed-command-explicit-integration-precision-v1") in ("fixed-command-explicit-integration-precision-v1", _TMETHOD, _STEP_METHOD), "supported maintained method")
    step = data["request"].get("method") == _STEP_METHOD
    translated = data["request"].get("method") in (_TMETHOD, _STEP_METHOD)
    ids = (*_TIDS, _STEP_ID) if step else _TIDS if translated else _IDS
    source_counts = _sources(data["sources"], translated=translated)
    inputs, selected = data["bundle"]["inputs"], data["selected"]
    obs = selected["observation"]
    _require(plan["q_hex"] == obs["q_hex"] and plan["raw_z_hex"] == obs["raw_z_hex"]
             and plan["controls_hex"] == selected["row"]["controls_hex"]
             and plan["phase_hex"] == obs["phase_hex"]
             and _same(plan["target_state_si"], obs["target_state_si"]), "frozen selected point and target")
    q = _decode(plan["q_hex"], 7)
    maximum = inputs["maximum_burn_s"]
    total = q[2]*maximum
    control = [q[0], q[1], q[5]*total, q[3], q[4], (1-q[5])*total]
    _require([v.hex() for v in control] == plan["controls_hex"], "independent physical command mapping")
    phase = (float.fromhex(obs["phase0_hex"])+q[6]) % math.tau
    phase = 0.0 if phase in (0, math.tau) else phase
    _require(phase.hex() == plan["phase_hex"], "independent canonical phase")
    _require(type(plan["p3_qualified"]) is bool and result["p3_qualified"] == plan["p3_qualified"]
             == data["qualification"]["p3_qualified"]
             and plan["profile_ids"] == data["qualification"]["qualified_profile_ids"],
             "P3 qualification identity")
    _require(plan["units"] == {"origin": "SSB", "orientation": "J2000", "time_scale": "TDB seconds since J2000",
                                "position": "m", "velocity": "m/s", "mass": "kg"}, "scientific coordinate units")
    _require(result["qualification_only"] is (data["request"]["data_profile"] == "synthetic-qualification"),
             "qualification outcome label")
    allowed = [_STEP_ID] if step else list(ids if translated or plan["p3_qualified"] else ids[:3])
    if step:
        _require(plan["baseline_profile_ids"] == list(_TIDS[1:])
                 and plan["step_refinement_qualified"] is True
                 and result["step_refinement_qualified"] is True, "step qualification plan/result identity")
    _require(plan.get("method", "fixed-command-explicit-integration-precision-v1") == data["request"].get("method", "fixed-command-explicit-integration-precision-v1")
        and plan.get("origin_mode", "ssb") == data["request"].get("origin_mode", "ssb"), "plan method/origin identity")
    _require(result.get('method', 'fixed-command-explicit-integration-precision-v1') == plan.get('method', 'fixed-command-explicit-integration-precision-v1')
        and result.get('origin_mode', 'ssb') == plan.get('origin_mode', 'ssb'), 'result method/origin identity')
    _require(plan["profile_ids"] == allowed, "qualified ladder only")
    _require(set(plan["settings"]) == set(allowed) and all(
        _same(plan["settings"][name], _step_settings() if step else _settings(i)) for i, name in enumerate(allowed)), "literal profile recipe")
    records: list[dict[str, Any]] = []
    previous: str | None = None
    paths = sorted((directory/"records").iterdir())
    for sequence, path in enumerate(paths):
        record = _read(path)
        _require(path.name == f"{sequence:012d}.json" and record["sequence"] == sequence
                 and record["schema"] == "ariadna-precision-campaign-record-v1"
                 and record["previous_sha256"] == previous, "immutable record hash chain")
        previous = _pin(path)
        records.append(record)
    _require(len(records) == result["records"] and previous == result["last_record_sha256"],
             "complete record count and chain tip")
    schedule = ([(3, 0), (3, 1)] if step else [(i, repeat) for i in range(3) for repeat in (0, 1)] if translated else
                [(0, 0), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (3, 1)])
    completed: dict[tuple[int, int], dict[str, Any]] = ({(i, repeat): data["baseline_rows"][ids[i]][repeat]
        for i in (1, 2) for repeat in (0, 1)} if step else {})
    attempts: list[dict[str, Any]] = []
    row_refs: list[dict[str, str]] = []
    decisions: list[dict[str, Any]] = []
    decision_refs: list[dict[str, str]] = []
    pending: dict[str, Any] | None = None
    failures = 0
    retained_errors: list[str] = []
    parity_records = 0
    for record in records:
        payload = record["payload"]
        if record["kind"] == "attempt":
            _require(pending is None and not failures and len(attempts) < len(schedule), "no retry or overlapping attempt")
            index, repeat = schedule[len(attempts)]
            _require((step or index < len(allowed)) and payload["profile_id"] == ids[index]
                     and payload["repeat_index"] == repeat, "exact ladder schedule")
            if index >= 1 and not translated:
                _require(parity_records == 1, "P0 parity precedes continuation")
            if index >= (1 if translated else 2) and repeat == 0:
                previous_first, previous_repeat = completed[index-1, 0], completed[index-1, 1]
                _require(all(_same(previous_first[key], previous_repeat[key]) for key in (
                    "boundary_states_si", "boundary_masses_kg", "boundary_epochs_tdb_s", "boundary_labels",
                    *(["origin_mode", "origin_ledger"] if translated else []))),
                    "no continuation after failed exact repeat")
            _require(not decisions or decisions[-1]["stop_reason"] == "continue", "no continuation after scientific stop")
            if index == 3 and not step:
                _require(decisions and decisions[-1]["contracting"] and not decisions[-1]["passed"],
                         "conditional P3 requires contracting failed higher pair")
            pending = record
            attempts.append(record)
        elif record["kind"] == "row":
            _require(pending is not None, "row without attempt")
            expected_path = f"records/{pending['sequence']:012d}.json"
            _require(payload["attempt"]["path"] == expected_path and
                     _ref(directory, payload["attempt"]) == directory/expected_path, "row joins exact attempt")
            point = pending["payload"]
            index = ids.index(point["profile_id"])
            repeat = point["repeat_index"]
            if payload["error"] is None:
                _row(payload["row"], point["point"], index, inputs, plan)
                completed[index, repeat] = payload["row"]
            else:
                _require(type(payload["error"]) is str and bool(payload["error"]), "failed native row error")
                if translated and "origin_ledger" in payload["row"] and payload["row"].get("outcome") != "completed":
                    _origin_ledger(payload["row"], inputs, complete=False)
                if step and "accepted_step_trace" in payload["row"] and payload["row"].get("outcome") != "completed":
                    _step_trace(payload["row"], inputs, plan, complete=False)
                failures += 1
                retained_errors.append(payload["error"])
            row_refs.append({"path": f"records/{record['sequence']:012d}.json",
                             "sha256": _pin(directory/f"records/{record['sequence']:012d}.json")})
            pending = None
        elif record["kind"] == "failure":
            _require(type(payload["error"]) is str and bool(payload["error"]), "retained failure evidence")
            failures += 1
            retained_errors.append(payload["error"])
        elif record["kind"] == "parity":
            _require(not translated, "translated observations have no SSB parity gate")
            _require(parity_records == 0 and pending is None and len(attempts) == 1 and (0, 0) in completed,
                     "single P0 parity at exact lifecycle point")
            _require(payload["passed"] is True and payload["row"] == row_refs[0] and
                     all(_same(completed[0, 0][key], data["saved_p0"][key]) for key in (
                         "boundary_states_si", "boundary_masses_kg", "final_state_si", "final_mass_kg", "settings")),
                     "honest P0 parity record")
            parity_records += 1
        elif record["kind"] == "decision":
            expected_pair = 2 if step else len(decisions)+1
            _require(pending is None and not failures and payload["pair_index"] == expected_pair
                     and len(attempts) == (2 if step else (4 if translated else 3)+2*expected_pair)
                     and (not step or not decisions) and expected_pair <= (2 if step else 1 if translated else 2),
                     "single ordered decision immediately after complete higher repeat")
            decisions.append(payload)
            decision_refs.append({"path": f"records/{record['sequence']:012d}.json",
                                  "sha256": _pin(directory/f"records/{record['sequence']:012d}.json")})
        else:
            raise PrecisionAuditError("unknown record kind")
    _require(row_refs == result["rows"] and decision_refs == result["decisions"], "complete ordered row/decision references")
    parity = False
    if (0, 0) in completed and not translated:
        p0, archived = completed[0, 0], data["saved_p0"]
        parity = all(_same(p0[key], archived[key]) for key in (
            "boundary_states_si", "boundary_masses_kg", "final_state_si", "final_mass_kg", "settings"))
        _require(parity == result["p0_parity"], "explicit P0 parity truth")
        _require(parity or len(attempts) == 1, "no continuation after failed P0 parity")
    _require(parity == result["p0_parity"], "P0 parity summary identity")
    repeats = {ids[i]: all(_same(completed[i, 0][key], completed[i, 1][key]) for key in (
        "boundary_states_si", "boundary_masses_kg", "boundary_epochs_tdb_s", "boundary_labels",
        "final_state_si", "final_mass_kg", "settings", "environment_inventory",
        "check_coverage", "event_coverage", "progress", *(["origin_mode", "origin_ledger"] if translated else [])))
        for i in ((3,) if step else range(3) if translated else range(1, 4)) if (i, 1) in completed}
    _require(result["repeats_exact"] == repeats, "exact repeated state/mass/epoch identities")
    if translated and (decisions or result["status"] == "completed"):
        _require(set(repeats) == set(allowed) and all(repeats.values()), "all translated origin/state repeats precede scientific decision")
    derived: list[dict[str, Any]] = []
    for decision in decisions:
        k = decision["pair_index"]
        _require(type(k) is int and k in (1, 2) and (k+1, 1) in completed, "decision has completed higher repeats")
        current, current_exact = _differences(completed[k, 0], completed[k+1, 0])
        before, before_exact = _differences(completed[k-1, 0], completed[k, 0])
        contracting = _contracts(before_exact, current_exact)
        repeated = repeats[_STEP_ID] if step else repeats[ids[k]] and repeats[ids[k+1]]
        accepted = contracting and repeated and all(row["passed"] for row in current)
        _require(_same(decision["d_k"], current) and _same(decision["previous_d_k"], before)
                 and decision["contracting"] is contracting and decision["repeats_exact"] is repeated
                 and decision["passed"] is accepted, "independent exact contraction decision")
        expected_stop = ("point-consistency" if accepted else "noncontraction" if not contracting
                         else "qualified-floor" if k == 2 or not plan["p3_qualified"] else "continue")
        _require(decision["stop_reason"] == expected_stop, "scientific stop reason")
        derived.append({"pair_index": k, "d_k": current, "previous_d_k": before,
                        "contracting": contracting, "repeats_exact": repeated, "passed": accepted})
    point_consistency = bool(derived and derived[-1]["passed"] and (repeats.get(_STEP_ID if step else ids[0], False) if translated else parity) and result["status"] == "completed")
    _require(result["point_consistency_established"] is point_consistency, "point consistency separate from execution")
    if step:
        _require(result["ssb_comparisons"] == {}, "no invented SSB-T3 comparison")
        _require(result["imported_work"] == {"rows": 4, "evaluations_attempted": 0,
            "attempted_arcs": 0, "completed_arcs": 0, "historical_evaluations": 4,
            "historical_arcs": 12, "source_evaluations": 6, "source_arcs": 18},
            "imported work separate from fresh counters")
    elif translated:
        comparisons = {ids[i]: _differences(data["ssb_profiles"][ids[i]], completed[i, 0])[0]
                       for i in range(3) if (i, 1) in completed}
        _require(_same(result["ssb_comparisons"], comparisons), "independent cross-mode diagnostics without accuracy gate")
    counters = result["counters"]
    _require(counters["evaluations_attempted"] == len(attempts), "attempt count")
    for key in ("control_attempts", "attempted_arcs", "completed_arcs"):
        values = [r["payload"]["row"].get(key) for r in records if r["kind"] == "row"]
        known = all(type(value) is int and value >= 0 for value in values)
        if known:
            _require(type(counters[key]) is int and counters[key] == sum(values), "actual native total "+key)
        else:
            _require(result["status"] == "failed" and counters[key] is None,
                     "unknown failed native counter cannot become an invented zero")
    before_path, after_path = [_ref(directory, result[key]) for key in ("frozen_before", "frozen_after")]
    frozen_before, frozen_after = _read(before_path), _read(after_path)
    frozen_equal = before_path.read_bytes() == after_path.read_bytes()
    pins_before, pins_after = [_read(directory/name) for name in ("pinned-before.json", "pinned-after.json")]
    _require(pins_before == pins_after and all(_pin(Path(path)) == digest for path, digest in pins_after.items()),
             "saved and current protected bytes frozen")
    for mapping_name in ("current_runtime_source_sha256", "current_scipy_source_sha256", "resource_sha256", "conda_record_sha256"):
        _require(all(pins_before.get(path) == digest for path, digest in data["sources"][mapping_name].items()),
                 "frozen protected inventory joins")
    repo = Path(data["request"]["repository"])
    _require(all(not Path(name).is_absolute() and (repo/name).resolve().is_relative_to(repo.resolve())
                 and _pin(repo/name) == digest for name, digest in frozen_after["files"].items()),
             "current frozen checkout members")
    _require(result["checkout_unchanged"] is frozen_equal, "frozen checkout truth")
    _require(all(result[name] is False for name in (
        "scientific_acceptance", "model_adopted", "continuous_safety_verified")), "scientific and safety flags remain false")
    _require(result["status"] in ("completed", "failed"), "campaign process status")
    if result["status"] == "completed":
        _require(result["first_error"] is None and not failures and pending is None
                 and result["final_resources_verified"] is True and frozen_equal,
                 "complete process evidence")
        _require(len(attempts) in ((2,) if step else (6,) if translated else (5, 7)) and len(decisions) == (1 if translated else (len(attempts)-3)//2)
                 and decisions[-1]["stop_reason"] != "continue"
                 and result["termination"] == decisions[-1]["stop_reason"], "complete scientific lifecycle")
    else:
        _require(type(result["first_error"]) is str and bool(result["first_error"])
                 and retained_errors and result["first_error"] == retained_errors[0], "failed process retains first error")
    return {"schema": "ariadna-precision-campaign-audit-v1", "passed": True,
            "method": result.get("method", "fixed-command-explicit-integration-precision-v1"),
            "origin_mode": result.get("origin_mode", "ssb"),
            "complete": result["status"] == "completed", "first_error": None,
            "records": len(records), "source_counts": source_counts,
            "input_sha256": _pin(directory/"input.json"), "plan_sha256": _pin(directory/"plan.json"),
            "result_sha256": _pin(directory/"result.json"), "p0_parity": parity,
            "repeats_exact": repeats, "decisions": derived,
            **(_step_diagnostics({repeat: completed[3, repeat] for repeat in (0, 1)
                                  if (3, repeat) in completed}, plan["target_state_si"]) if step else {}),
            "point_consistency_established": point_consistency,
            "scientific_acceptance": False, "model_adopted": False,
            "continuous_safety_verified": False,
            "frozen_head": frozen_before.get("head"),
            "frozen_snapshot_equal": frozen_before == frozen_after}


def audit(directory: Path) -> dict[str, Any]:
    """Authenticate and independently classify complete or partial saved evidence."""
    try:
        return _audit(Path(directory))
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError, zipfile.BadZipFile) as exc:
        return {"schema": "ariadna-precision-campaign-audit-v1", "passed": False,
                "complete": False, "first_error": f"{type(exc).__name__}: {exc}",
                "point_consistency_established": False, "scientific_acceptance": False,
                "model_adopted": False, "continuous_safety_verified": False}
