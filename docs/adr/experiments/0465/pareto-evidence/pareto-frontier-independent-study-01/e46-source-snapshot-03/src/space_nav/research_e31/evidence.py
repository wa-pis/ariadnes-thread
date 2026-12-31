"""Saved-only input admission and exact chart transfer for the E31 vehicle variant."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tomllib
from typing import Any
from zipfile import ZipFile

from ..research_central_trial import _physical
from ..research_precision_profiles import FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile
from ..research_sensitivity import decode, words
from ..scenario import scenario_from_mapping

VARIANT = "e31-dry450-fixed-geometry-v1"
PHASE_HEX = "0x1.4c3cec0ed1b89p+1"
T2 = FIXED_ORIGIN_PROFILE_IDS[2]
T3 = STEP_REFINEMENT_PROFILE_ID
ORIGIN_MODE = "arc-start-constant-inertial"
PARENT_MASS_KG = 500.0
DRY_MASS_KG = 450.0
INITIAL_MASS_KG = 2000.0
_SOURCE = "docs/adr/experiments/"
_OUTCOME = _SOURCE + "0403-continuous-outcome.json"
_CAPSULE = _SOURCE + "0403-continuous-retained-evidence.zip"
_PHYSICS = _SOURCE + "0360-retained-physical-evidence.zip"
_REFERENCE = _SOURCE + "0079-research-reference.json"
_SCENARIO = "examples/m3_feasible_mission.toml"
_QUALIFICATION_T2 = _SOURCE + "0406-fixed-origin-qualification-02.json"
_QUALIFICATION_T3 = _SOURCE + "0408-step-refinement-qualification.json"
_QUALIFICATION_EVIDENCE = _SOURCE + "0408-step-refinement-qualification-evidence.zip"
_PINNED = {
    _OUTCOME: "4160aa4873712e22e692c79ddd77f80f98e0b890e51782f88bcea28a5ca29537",
    _CAPSULE: "8f4cb7467eab4c9773c6cd3d2974beacbca9706375437e8300102cf6d0421df3",
    _PHYSICS: "b0a714ee613a71474ac3b3688c96f6f12bffcf3df0491052bc6ad93df1708025",
    _REFERENCE: "17f03d9557be6e439af5f1c388e1eb092f55236b3c2afc3de65006d5f639c235",
    _SCENARIO: "2c3b2a140d6e6ea00c2173caab5c51b1c4be87a112d2dec28a40cd1e2a0a9b42",
    _QUALIFICATION_T2: "ea15062424bf4548547e8c7c34fda1d40405abd0e504f8628a36fc28f1310c93",
    _QUALIFICATION_T3: "f2fd56b87ddac9640fb374fb4db5173043adeef18565781468ce50be472e95f1",
    _QUALIFICATION_EVIDENCE: "8ea2a13d80fe346f8df6417771147237ac5fc5e5c5adbc4f0bd6591bff769904",
}
_SELECTED = {
    "path": "records/000000000200.json",
    "sha256": "0f89c185c0df5be22d8d8fba893d4d7e8e3c63c827957edf571709b6c57a0210",
}
_REPEAT = {
    "path": "records/000000000281.json",
    "sha256": "80f7605c028b67f43354f35c18e565013cf2895831f1cc4e2bfc2d419f1eea6c",
}
_CONTROLS = [
    "-0x1.6cdc03a997549p-2", "0x1.718a4ca79c583p-1", "0x1.1f2143b7b57efp+12",
    "-0x1.73a1f41953dd7p+1", "0x1.116e3d923bdfep-2", "0x1.fa59a4d2463aap+10",
]


def _need(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError(f"E31 admission: {label}")


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _same(left: Any, right: Any, label: str) -> None:
    # Preserve the type and sign of zero when comparing loaded JSON roles.
    _need(_canonical(left) == _canonical(right), label)


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _pinned(repository: Path, role: str) -> bytes:
    path = repository / role
    _need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 64 * 1024**2, role)
    data = path.read_bytes()
    _need(_digest(data) == _PINNED[role], role + " SHA-256")
    return data


def _index(
    archive: ZipFile, name: str, schema: str, field: str, count: int,
) -> dict[str, Any]:
    index = json.loads(archive.read(name))
    members = index[field]
    names = archive.namelist()
    _need(
        index["schema"] == schema and len(names) == count
        and len(set(names)) == count and set(names) == {name, *members}
        and name not in members,
        "archive manifest and inventory",
    )
    return members


def _entry(
    archive: ZipFile, manifest: dict[str, Any], name: str, pin: str | None = None,
) -> dict[str, Any]:
    metadata = manifest[name]
    data = archive.read(name)
    digest = _digest(data)
    if type(metadata) is dict:
        _same(metadata, {"bytes": len(data), "sha256": digest}, name + " manifest entry")
    else:
        _need(metadata == digest, name + " manifest digest")
    _need(pin is None or pin == digest, name + " role digest")
    return json.loads(data)


def _joined_seed(
    archive: ZipFile, manifest: dict[str, Any], result: dict[str, Any],
) -> dict[str, Any]:
    _same(result["selected"], _SELECTED, "selected result reference")
    _same(result["verification"]["returned_repeat"], _REPEAT, "exact repeat reference")
    opt_ref = result["optimizer"]
    opt = _entry(archive, manifest, "run/science/" + opt_ref["path"], opt_ref["sha256"])
    selected = _entry(archive, manifest, "run/science/" + _SELECTED["path"], _SELECTED["sha256"])
    repeat = _entry(archive, manifest, "run/science/" + _REPEAT["path"], _REPEAT["sha256"])
    _need(
        opt["kind"] == "optimizer-return" and opt["sequence"] == 279
        and selected["kind"] == repeat["kind"] == "native-completed"
        and selected["sequence"] == 200 and repeat["sequence"] == 281,
        "genuine return and repeat record kinds",
    )
    optimizer = opt["payload"]
    _same(optimizer["selected"], _SELECTED, "genuine optimizer selected reference")
    _need(
        optimizer["optimizer"]["status"] == 3 and optimizer["optimizer"]["success"] is True,
        "recorded natural optimizer termination",
    )
    row, copy = (record["payload"]["row"] for record in (selected, repeat))
    _need(
        row["id"] == row["index"] == 77 and row["role"] == "objective"
        and copy["id"] == copy["index"] == 106 and copy["role"] == "returned-repeat"
        and copy["parent"] == 77 and row["outcome"] == copy["outcome"] == "completed"
        and row["profile"] == copy["profile"] == row["actual_profile"] == copy["actual_profile"] == "nominal",
        "exact source row identities (historical nominal profile)",
    )
    observation = selected["payload"]["observation"]
    _same(observation, repeat["payload"]["observation"], "saved returned observation exact replay")
    equal_fields = (
        "parameters", "parameters_hex", "controls", "controls_hex", "boundary_states_si",
        "boundary_masses_kg", "final_state_si", "final_mass_kg", "residual_si", "scaled_residual",
    )
    _same([row[key] for key in equal_fields], [copy[key] for key in equal_fields], "exact saved native replay")
    _same(optimizer["q_hex"], observation["q_hex"], "optimizer returned chart")
    _same(optimizer["raw_z_hex"], observation["raw_z_hex"], "optimizer returned raw chart")
    _same(optimizer["optimizer"]["x_hex"], observation["raw_z_hex"], "SciPy returned raw chart")
    _same(observation["q_hex"][:6], row["parameters_hex"], "six archived command chart words")
    _same(row["controls_hex"], _CONTROLS, "six literal command words")
    _need(words(row["controls"]) == _CONTROLS and observation["phase_hex"] == PHASE_HEX
          and observation["phase_rad"].hex() == PHASE_HEX, "literal command and delivered phase")
    return row


def _parent(repository: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    outcome = json.loads(_pinned(repository, _OUTCOME))
    raw = _pinned(repository, _CAPSULE)
    _same(outcome["archive"], {
        "path": Path(_CAPSULE).name, "bytes": len(raw), "members": 401, "sha256": _PINNED[_CAPSULE],
    }, "source outcome archive")
    _need(outcome["audit_passed"] is outcome["audit_complete"] is True
          and outcome["nominal_closure"] is outcome["confirmed_closure"] is False,
          "historical audit and no-closure outcome")
    with ZipFile(BytesIO(raw)) as archive:
        manifest = _index(archive, "manifest.json", "ariadna-continuous-closed-result-evidence-v1",
                          "member_manifest", 401)
        result = _entry(archive, manifest, "run/science/result.json")
        audit = _entry(archive, manifest, "run/independent-audit.json")
        review = _entry(archive, manifest, "independent-review/review.json")
        extra = _entry(archive, manifest, "independent-review/supplement.json",
                       outcome["independent_review_supplement"]["sha256"])
        _need(
            result["status"] == "completed" and result["termination"] == "step-stagnation"
            and result["nominal_closure"] is result["confirmed_closure"] is False
            and audit["complete"] is audit["passed"] is audit["result_present"] is True
            and audit["confirmed_closure"] is False and review["passed"] is extra["passed"] is True
            and extra["review_json_sha256"] == manifest["independent-review/review.json"]["sha256"]
            and audit["result_sha256"] == manifest["run/science/result.json"]["sha256"]
            and audit["input_sha256"] == result["input_sha256"]
            and audit["plan_sha256"] == result["plan_sha256"]
            and result["plan_sha256"] == manifest["run/science/plan.json"]["sha256"],
            "completed original independent audit and immutable result join",
        )
        _entry(archive, manifest, "run/science/plan.json", result["plan_sha256"])
        bundle = _entry(archive, manifest, "run/science/input.json", result["input_sha256"])
        _same(bundle, _entry(archive, manifest, "run/admission-bundle.json"),
              "admitted and delivered historical inputs")
        row = _joined_seed(archive, manifest, result)
    return bundle, row


def _qualifications(repository: Path) -> dict[str, Any]:
    t2 = json.loads(_pinned(repository, _QUALIFICATION_T2))
    t3 = json.loads(_pinned(repository, _QUALIFICATION_T3))
    for profile, qualification in ((T2, t2), (T3, t3)):
        _need(
            qualification["status"] == "qualified-for-retained-calculation"
            and qualification["qualification_only"] is True
            and profile in qualification["native_qualification"]["qualified_profile_ids"]
            and qualification["origin_mode"] == ORIGIN_MODE
            and qualification["checks"]["native_oracles"] is True,
            profile + " historical oracle qualification",
        )
    for source in ("previous_qualification", "baseline_qualification"):
        _need(t3[source]["sha256"] == _PINNED[_QUALIFICATION_T2]
              and Path(t3[source]["path"]).name == Path(_QUALIFICATION_T2).name,
              "qualified T2 ancestry link")
    raw = _pinned(repository, _QUALIFICATION_EVIDENCE)
    _same(t3["evidence"], {
        "path": Path(_QUALIFICATION_EVIDENCE).name, "bytes": len(raw),
        "members": 473, "sha256": _PINNED[_QUALIFICATION_EVIDENCE],
    }, "T3 qualification archive")
    native = t3["native_oracle_evidence"]
    with ZipFile(BytesIO(raw)) as archive:
        manifest = _index(archive, "manifest.json", "ariadna-0408-step-refinement-qualification-evidence-v1",
                          "members", 473)
        receipt = _entry(archive, manifest, native["path"], native["sha256"])
    _same(receipt, native["receipt"], "T3 qualifier archived receipt")
    _need(
        t3["step_refinement_qualified"] is True and t3["retained_campaign_executed"] is False
        and receipt["owned_sources_frozen"] is True and receipt["results"]["native"]["exit_code"] == 0
        and receipt["retained_e2938_executed"] is False,
        "T3 qualification scope and outcome",
    )
    return {
        "profile_ids": [T2, T3], "origin_mode": ORIGIN_MODE,
        "qualification_sha256": {T2: _PINNED[_QUALIFICATION_T2], T3: _PINNED[_QUALIFICATION_T3]},
        "t3_oracle_receipt_sha256": native["sha256"],
        "scope": "historical profile qualification; current E31 runtime qualification is separate",
    }


def _scenario(repository: Path, inputs: dict[str, Any]) -> dict[str, Any]:
    native = inputs["native"]
    prior = native["prior"]
    _need(
        native["capsule_sha256"] == _PINNED[_PHYSICS]
        and Path(native["capsule_path"]).name == Path(_PHYSICS).name
        and prior["scenario_sha256"] == _PINNED[_SCENARIO]
        and prior["reference_sha256"] == _PINNED[_REFERENCE],
        "historical scenario and physical capsule roles",
    )
    raw_capsule = _pinned(repository, _PHYSICS)
    with ZipFile(BytesIO(raw_capsule)) as archive:
        manifest = _index(archive, "evidence-manifest.json", "ariadna-e219-closed-evidence-manifest-v1",
                          "member_sha256", 105)
        _same(prior, _entry(archive, manifest, "episode/inputs/prior.json",
                            inputs["provenance"]["member_sha256"]["prior"]), "historical normalized role")
    _pinned(repository, _REFERENCE)
    raw = _pinned(repository, _SCENARIO).decode()
    before = tomllib.loads(raw)
    normalized = scenario_from_mapping(before).to_dict()
    _same(normalized, prior["scenario"], "normalized parent scenario")
    _need(raw.count("dry_mass_kg = 500.0\n") == 1, "unique original raw dry-mass line")
    variant_raw = raw.replace("dry_mass_kg = 500.0\n", "dry_mass_kg = 450.0\n", 1)
    variant_mapping = deepcopy(before)
    variant_mapping["spacecraft"]["dry_mass_kg"] = DRY_MASS_KG
    loaded_variant = tomllib.loads(variant_raw)
    _same(loaded_variant, variant_mapping, "single raw dry-mass change")
    expected = deepcopy(normalized)
    expected["spacecraft"]["dry_mass_kg"] = DRY_MASS_KG
    variant_normalized = scenario_from_mapping(loaded_variant).to_dict()
    _same(variant_normalized, expected, "single normalized dry-mass change")
    _need(
        normalized["spacecraft"]["initial_mass_kg"] == INITIAL_MASS_KG
        and normalized["spacecraft"]["dry_mass_kg"] == PARENT_MASS_KG
        and prior["mass_rate_kg_s"] == inputs["mass_rate_kg_s"],
        "fixed wet mass and flow, original dry mass",
    )
    for field in ("candidate", "environment", "initial_state", "orientation", "origin", "target_state"):
        _same(inputs["context"][field], prior[field], field + " unchanged physical role")
    return {
        "raw_toml": variant_raw, "raw_sha256": _digest(variant_raw.encode()),
        "normalized": variant_normalized, "normalized_sha256": _digest(_canonical(variant_normalized)),
        "parent_raw_sha256": _PINNED[_SCENARIO], "parent_normalized_sha256": _digest(_canonical(normalized)),
    }


def _transfer(
    inputs: dict[str, Any], row: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    candidate = inputs["context"]["candidate"]
    _need(candidate["candidate_id"] == "d0001-t0035"
          and inputs["initial_mass_kg"] == INITIAL_MASS_KG and inputs["dry_mass_kg"] == PARENT_MASS_KG,
          "fixed candidate and initial/parent dry masses")
    rate = inputs["mass_rate_kg_s"]
    max_old = inputs["maximum_burn_s"]
    _need(rate > 0 and max_old == (INITIAL_MASS_KG - PARENT_MASS_KG) / rate, "parent burn domain")
    max_new = (INITIAL_MASS_KG - DRY_MASS_KG) / rate
    q_old = decode(row["parameters_hex"])
    _same(words(_physical(q_old, inputs)), _CONTROLS, "parent chart round trip")
    total = q_old[2] * max_old
    q_seed = list(q_old)
    q_seed[2] = float(Fraction(total) / Fraction(max_new))
    _need(total.hex() == "0x1.9db7acec470d9p+12" and max_new.hex() == "0x1.ab8236c8b4394p+12"
          and q_seed[2].hex() == "0x1.ef7bb2a8a2ab4p-1", "transferred burn chart pinned words")
    q_probe = list(q_seed)
    q_probe[2] = float((Fraction(total) + 1 / Fraction(rate)) / Fraction(max_new))

    # Existing witness fields remain historical; the fit uses fresh native
    # offsets and never reuses prior endpoints, response matrix or search box.
    variant = dict(inputs)
    variant.update(
        dry_mass_kg=DRY_MASS_KG, maximum_burn_s=max_new,
        settings={"nominal": get_profile(T2).settings(), "tighter": get_profile(T3).settings()},
    )
    seed_controls = _physical(q_seed, variant)
    probe_controls = _physical(q_probe, variant)
    _same(words(seed_controls), _CONTROLS, "both burns and angles round trip without clipping")
    _need(q_seed[2] < q_probe[2] < 1 and all(probe_controls[i] > seed_controls[i] for i in (2, 5)),
          "strict, distinct fuel-only probe")
    coast_epochs = [
        [candidate["departure_epoch_tdb_s"] + x[2], candidate["arrival_epoch_tdb_s"] - x[5]]
        for x in (seed_controls, probe_controls)
    ]
    _need(coast_epochs[0][0] < coast_epochs[1][0] < coast_epochs[1][1] < coast_epochs[0][1],
          "distinct representable fuel-probe coast boundaries")
    additional = (_burn_duration(probe_controls) - _burn_duration(seed_controls)) * Fraction(rate)
    _need(additional > 0, "positive exact represented propellant increment")
    return variant, {
        "phase_hex": PHASE_HEX,
        "seed_q_hex": words(q_seed), "probe_q_hex": words(q_probe),
        "seed_controls_hex": words(seed_controls), "probe_controls_hex": words(probe_controls),
        "seed_coast_epochs_hex": words(coast_epochs[0]), "probe_coast_epochs_hex": words(coast_epochs[1]),
        "added_propellant_kg_fraction": str(additional), "added_propellant_kg_hex": float(additional).hex(),
        "parent_maximum_burn_s_hex": max_old.hex(), "maximum_burn_s_hex": max_new.hex(),
        "historical_chart_total_s_hex": total.hex(),
    }


def _burn_duration(controls: list[float]) -> Fraction:
    return Fraction(controls[2]) + Fraction(controls[5])


def _current_sources(repository: Path, filenames: tuple[str, ...]) -> dict[str, str]:
    sources = (repository / "src/space_nav" / filename for filename in filenames)
    return {str(path): _digest(path.read_bytes()) for path in sources}


def admit(repository: Path) -> dict[str, Any]:
    """Authenticate saved input bytes and chart words without importing a native evaluator."""
    repository = repository.resolve()
    original, row = _parent(repository)
    _need(original["goal"]["boundary"] == "f0-free-mars-phase-v1", "fixed Mars-orbit goal")
    scenario = _scenario(repository, original["inputs"])
    qualification = _qualifications(repository)
    inputs, command_receipt = _transfer(original["inputs"], row)
    model = original["inputs"]["model"]
    bundle = {
        "schema": "ariadna-e31-variant-bundle-v1", "method": original["method"],
        "scenario_id": VARIANT, "scenario": scenario, "inputs": inputs, "goal": original["goal"],
        "numerical_policy": original["numerical_policy"],
        "span_operands": {"h_hex": model["h_hex"], "u16_hex": model["u16_hex"]},
        "provenance": {
            "data_profile": "retained", "qualification_only": False,
            "original_boundary_sha256": original["provenance"]["boundary_sha256"],
            "source_selected": _SELECTED.copy(), "source_repeat": _REPEAT.copy(),
            "scope": "static E31 admission only; no retained-run authority",
        },
    }
    numerical_source_sha256 = _current_sources(
        repository, ("research.py", "research_propagation.py", "trajectory.py"),
    )
    engineering_source_sha256 = _current_sources(repository, ("_owner_endpoint_run.py",))
    return {
        "scenario_id": VARIANT, "bundle": bundle, "bundle_sha256": _digest(_canonical(bundle)),
        "numerical_source_sha256": numerical_source_sha256,
        "engineering_source_sha256": engineering_source_sha256,
        "scenario": scenario, "profile_qualification": qualification,
        "source_sha256": _PINNED.copy(), **command_receipt,
        "spice_queries": 0, "integrations": 0, "optimizer_calls": 0,
    }
