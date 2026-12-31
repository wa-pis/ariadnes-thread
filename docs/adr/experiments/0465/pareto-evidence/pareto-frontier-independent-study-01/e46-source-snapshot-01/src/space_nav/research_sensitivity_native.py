"""Lazy E22 data adapter and existing three-arc native evaluator.

Importing this module never loads kernels or queries ephemerides. A real campaign
must be explicitly admitted by the maintained runner before calling ``prepare``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, replace
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import time
from types import SimpleNamespace
from typing import Any
import zipfile

from .research_precision_profiles import (
    FIXED_ORIGIN_PROFILE_IDS, STEP_REFINEMENT_PROFILE_ID, get_profile,
)

_ARCS = ("departure-burn", "coast", "arrival-burn")
_SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)
_E31_PROFILES = {"nominal": FIXED_ORIGIN_PROFILE_IDS[2], "tighter": STEP_REFINEMENT_PROFILE_ID}
_E31_DRY_MASS_KG = 450.0
_MEMBERS = {
    "proposal": "episode/workbook/proposal.json",
    "result": "episode/workbook/episode/result.json",
    "audit": "episode/result-audit.json",
    "prior": "episode/inputs/prior.json",
    "nominal": "episode/inputs/nominal.json",
    "sixteenth": "episode/inputs/sixteenth.json",
    "preflight": "episode/physical-preflight.json",
    "staging": "episode/staging.json",
}


def _json(raw: bytes) -> dict[str, Any]:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in items:
            if key in value:
                raise ValueError(f"duplicate JSON key: {key}")
            value[key] = item
        return value

    def reject(item: str) -> None:
        raise ValueError(f"nonfinite JSON value: {item}")

    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)
    if type(value) is not dict:
        raise ValueError("JSON object required")
    json.dumps(value, allow_nan=False)
    return value


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _same(left: Any, right: Any, label: str) -> None:
    if json.dumps(left, sort_keys=True, allow_nan=False) != json.dumps(
        right, sort_keys=True, allow_nan=False
    ):
        raise ValueError(f"E22 retained {label} differs")


def _positive(value: Any, label: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"positive finite {label} required")
    return float(value)


def expected_settings() -> dict[str, dict[str, Any]]:
    """The unchanged ADR0319 nominal and tighter three-arc numerical bundles."""
    profiles: dict[str, dict[str, Any]] = {}
    for profile in ("nominal", "tighter"):
        tighter = profile == "tighter"
        profiles[profile] = {}
        for arc in _ARCS:
            if arc == "coast":
                steps = (75.0, 1e-5, 21600.0) if tighter else (300.0, 1e-3, 86400.0)
            else:
                steps = (0.25, 1e-8, 7.5) if tighter else (1.0, 1e-6, 30.0)
            profiles[profile][arc] = {
                "coefficient_set": "rkdp_87" if tighter else "rkf_78",
                "relative_tolerance": 1e-13 if tighter else 1e-11,
                "absolute_tolerances_si": (
                    [1e-5] * 3 + [1e-8] * 3 + [1e-11]
                    if tighter
                    else [1e-3] * 3 + [1e-6] * 3 + [1e-9]
                ),
                "initial_step_s": steps[0],
                "minimum_step_s": steps[1],
                "maximum_step_s": steps[2],
                "assess_termination_on_minor_steps": False,
                "minimum_step_handling": "throw_exception_below_minimum",
                "accept_infinity_step": False,
                "accept_nan_step": False,
            }
    return profiles


def load_retained_inputs(
    capsule_path: Path, expected_sha256: str, repo: Path
) -> dict[str, Any]:
    """Authenticate a closed E21.9 capsule and expose fixed E22 data, without SPICE.

    The expected SHA must come from the approved retained outcome. No archive
    code is imported and no files are extracted. Native calls are separate.
    """
    capsule_path, repo = capsule_path.resolve(), repo.resolve()
    raw = capsule_path.read_bytes()
    if _sha(raw) != expected_sha256:
        raise ValueError("E22 retained capsule SHA256 differs")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or any(
            PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts
            for n in names
        ):
            raise ValueError("duplicate or unsafe retained member")
        manifest = _json(archive.read("evidence-manifest.json"))
        if manifest.get("schema") != "ariadna-e219-closed-evidence-manifest-v1":
            raise ValueError("closed E21.9 manifest required")
        pins = manifest["member_sha256"]
        if type(pins) is not dict or set(pins) != set(names) - {
            "evidence-manifest.json"
        }:
            raise ValueError("closed retained member inventory differs")
        for name, pin in pins.items():
            if _sha(archive.read(name)) != pin:
                raise ValueError(f"retained member SHA256 differs: {name}")
        data = {role: _json(archive.read(name)) for role, name in _MEMBERS.items()}
        member_pins = {role: pins[name] for role, name in _MEMBERS.items()}
    proposal, result, audit = data["proposal"], data["result"], data["audit"]
    prior, preflight, staging = data["prior"], data["preflight"], data["staging"]
    if proposal.get("status") != "ready" or result.get("status") != "completed":
        raise ValueError("complete retained proposal and physical observation required")
    if (
        audit.get("status") != "passed-result-evidence-only"
        or audit.get("first_error") is not None
    ):
        raise ValueError("retained result evidence audit required")
    _same(result["proposal"], proposal, "embedded proposal")
    _same(result["model"], proposal["model"], "response model")
    _same(audit["result_sha256"], member_pins["result"], "audited result pin")
    _same(audit["proposal_sha256"], member_pins["proposal"], "audited proposal pin")
    _same(member_pins["proposal"], staging["proposal_sha256"], "proposal pin")
    _same(
        member_pins["proposal"], result["proposal_raw_sha256"], "physical proposal pin"
    )
    for role in ("prior", "nominal", "sixteenth"):
        _same(member_pins[role], staging["input_sha256"][role], f"{role} pin")
    if len(result["trials"]) != 3 or not result["baseline_comparability"]["matches"]:
        raise ValueError("comparable three-row E21 observation required")
    if preflight.get("first_error") is not None:
        raise ValueError("failed retained preflight")
    _same(
        preflight["proposal_sha256"], member_pins["proposal"], "preflight proposal pin"
    )
    model = proposal["model"]
    for key, value in model["context"].items():
        _same(value, prior[key], f"physical context {key}")
    _same(
        result["expected_integrator_settings"],
        expected_settings()["nominal"],
        "nominal settings",
    )
    spacecraft = prior["scenario"]["spacecraft"]
    initial = _positive(spacecraft["initial_mass_kg"], "initial mass")
    dry = _positive(spacecraft["dry_mass_kg"], "dry mass")
    rate = _positive(prior["mass_rate_kg_s"], "mass rate")
    if dry >= initial:
        raise ValueError("dry mass must be below initial mass")
    baseline = result["trials"][0]
    historical = [
        (role, index, row)
        for role in ("prior", "nominal", "sixteenth", "result")
        for index, row in enumerate(data[role]["trials"])
    ]
    if any(
        row.get("outcome") != "completed" or row.get("profile", "nominal") != "nominal"
        for _, _, row in historical
    ):
        raise ValueError("completed historical nominal controls required")
    baseline_fields = (
        "final_state_si",
        "residual_si",
        "scaled_residual",
        "final_mass_kg",
    )
    inputs = {
        "schema": "ariadna-e22-input-v1",
        "model": {key: model[key] for key in ("x0_hex", "h_hex", "u16_hex", "B_hex")},
        "maximum_burn_s": (initial - dry) / rate,
        "flight_time_s": prior["candidate"]["flight_time_s"],
        "initial_mass_kg": initial,
        "dry_mass_kg": dry,
        "mass_rate_kg_s": rate,
        "target_state_si": [
            *prior["target_state"]["position_m"],
            *prior["target_state"]["velocity_m_s"],
        ],
        "nominal_baseline": {key: baseline[key] for key in baseline_fields},
        "historical_nominal": [
            {
                "controls_hex": [float(v).hex() for v in row["controls"]],
                "final_state_si": row["final_state_si"],
                "final_mass_kg": row["final_mass_kg"],
                "source_member": _MEMBERS[role],
                "source_row_index": index,
            }
            for role, index, row in historical
        ],
        "context": {
            "origin": "SSB",
            "orientation": "J2000",
            "time_scale": "TDB seconds since J2000",
            "candidate": prior["candidate"],
            "initial_state": prior["initial_state"],
            "target_state": prior["target_state"],
            "environment": prior["environment"],
        },
        "settings": expected_settings(),
        "provenance": {
            "retained_capsule_sha256": expected_sha256,
            "member_sha256": member_pins,
            "historical_controls_are_replays": True,
        },
        "native": {
            "capsule_path": str(capsule_path),
            "capsule_sha256": expected_sha256,
            "repository": str(repo),
            "prior": prior,
            "preflight": preflight,
        },
    }
    return inputs


def _current_file(path: Path, expected: str, deadline_s: float) -> None:
    if time.monotonic() >= deadline_s:
        raise TimeoutError("E22 preparation deadline")
    before = path.stat()
    actual = _sha(path.read_bytes())
    after = path.stat()
    if actual != expected or (
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    ) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
        raise ValueError(f"E22 pinned file changed: {path}")
    if time.monotonic() >= deadline_s:
        raise TimeoutError("E22 preparation deadline")


def _dependencies() -> SimpleNamespace:
    """Import actual physics only after explicit native admission and byte checks."""
    from space_nav import ephemeris, trajectory
    from space_nav.cli import _runtime_manifest
    from space_nav.coast_diagnostic import _load_reference
    from space_nav.explorer import SCIENCE_LOCK
    from space_nav.models import ImpulsiveTransferCandidate, TrajectoryBoundaryState
    from space_nav.research import _ResearchBudget
    from space_nav.research_propagation import (
        _compose_research_run, _propagate_common_entry_coast, _propagate_cutoff_state_coast,
        _propagate_powered_departure,
    )
    from space_nav.scenario import load_scenario

    return SimpleNamespace(
        ephemeris=ephemeris,
        physical=trajectory,
        runtime=_runtime_manifest,
        reference=_load_reference,
        lock=SCIENCE_LOCK,
        candidate=ImpulsiveTransferCandidate,
        boundary=TrajectoryBoundaryState,
        budget=_ResearchBudget,
        compose=_compose_research_run,
        coast_budget=trajectory._RefinementBudget,
        coast=_propagate_common_entry_coast,
        cutoff_coast=_propagate_cutoff_state_coast,
        powered_departure=_propagate_powered_departure,
        scenario=load_scenario,
    )


def _inventory(env: Any) -> dict[str, Any]:
    return {
        "model_id": env.model_id,
        "origin": env.origin,
        "orientation": env.orientation,
        "initial_epoch_tdb_s": env.initial_epoch_tdb_s,
        "final_epoch_tdb_s": env.final_epoch_tdb_s,
        "harmonic_fields": [asdict(v) for v in env.harmonic_fields],
        "gravity": [asdict(v) for v in env.gravity_acceleration_inventory],
        "solar_radiation_pressure": asdict(env.solar_radiation_pressure),
        "relativity": asdict(env.relativity),
        "collision_resource": asdict(env.collision_resource),
    }


def _prepare_trial(
    inputs: dict[str, Any], deadline_s: float, *,
    numerical_source_sha256: dict[str, str] | None = None,
    engineering_source_sha256: dict[str, str] | None = None,
    origin_mode: str = "ssb",
    common_entry: dict[str, Any] | None = None,
    cutoff_entries: tuple[dict[str, Any], dict[str, Any]] | None = None,
    departure: tuple[dict[str, Any], tuple[str, ...]] | None = None,
    e31: bool = False,
) -> tuple[Callable[[dict[str, Any], float], Any], Callable[[float], None]]:
    """Admit retained physics and return an evaluator plus explicit resource check.

    Both callables receive the original shared collection deadline. The caller
    must invoke the final check after its last row; trial indices stay literal.
    """
    if origin_mode not in ("ssb", "arc-start-constant-inertial"):
        raise ValueError("unsupported precision origin mode")
    if origin_mode != "ssb" and numerical_source_sha256 is None:
        raise ValueError("translated mode requires three numerical overrides")
    if origin_mode != "ssb" and engineering_source_sha256 is None:
        raise ValueError("translated mode requires one engineering override")
    if origin_mode == "ssb" and engineering_source_sha256 is not None:
        raise ValueError("engineering source override is translated-only")
    _positive(deadline_s, "deadline")
    if time.monotonic() >= deadline_s:
        raise TimeoutError("E22 preparation deadline")
    native = inputs["native"]
    repo = Path(native["repository"])
    retained = load_retained_inputs(
        Path(native["capsule_path"]), native["capsule_sha256"], repo
    )
    if e31:
        if (origin_mode != "arc-start-constant-inertial"
                or any(variant is not None for variant in (common_entry, cutoff_entries, departure))
                or retained["initial_mass_kg"] != 2000.0 or retained["dry_mass_kg"] != 500.0
                or retained["context"]["candidate"]["candidate_id"] != "d0001-t0035"):
            raise ValueError("E31 requires the original vehicle, candidate and shared T2/T3 arcs")
        expected = {
            **retained,
            "dry_mass_kg": _E31_DRY_MASS_KG,
            "maximum_burn_s": (retained["initial_mass_kg"] - _E31_DRY_MASS_KG) / retained["mass_rate_kg_s"],
            "settings": {alias: get_profile(pid).settings() for alias, pid in _E31_PROFILES.items()},
        }
        _same(inputs, expected, "E31 variant input bundle")
    else:
        _same(inputs, retained, "input bundle")
    prior, preflight = native["prior"], native["preflight"]
    sources = prior["source_sha256"]
    if (
        len(sources) != 44
        or len(preflight["resource_sha256"]) != 15
        or len(preflight["conda_record_sha256"]) != 4
    ):
        raise ValueError(
            "E22 requires original 44 sources, 15 resources and 4 Conda records"
        )
    overrides = numerical_source_sha256
    numerical_names = {"research.py", "research_propagation.py"}
    if origin_mode != "ssb":
        numerical_names.add("trajectory.py")
    if overrides is not None:
        expected = {str(repo / "src/space_nav" / name)
                    for name in numerical_names}
        if (type(overrides) is not dict or set(overrides) != expected
                or not all(type(pin) is str and len(pin) == 64
                           and all(char in "0123456789abcdef" for char in pin)
                           for pin in overrides.values())):
            raise ValueError("precision exact numerical source overrides required")
        if not numerical_names <= set(sources):
            raise ValueError("precision literal original44 numerical ancestry required")
    if engineering_source_sha256 is not None:
        engineering_name = "_owner_endpoint_run.py"
        expected = {str(repo / "src/space_nav" / engineering_name)}
        if (type(engineering_source_sha256) is not dict
                or set(engineering_source_sha256) != expected
                or not all(type(pin) is str and len(pin) == 64
                           and all(char in "0123456789abcdef" for char in pin)
                           for pin in engineering_source_sha256.values())):
            raise ValueError("precision exact engineering source override required")
        if engineering_name not in sources:
            raise ValueError("precision literal original44 engineering ancestry required")
    source_overrides = {**(overrides or {}), **(engineering_source_sha256 or {})}
    files: list[tuple[Path, str]] = []
    for name, pin in sources.items():
        if Path(name).name != name or not name.endswith(".py"):
            raise ValueError("invalid physical source name")
        path = repo / "src/space_nav" / name
        files.append((path, source_overrides.get(str(path), pin)))
    scenario_path = repo / "examples/m3_feasible_mission.toml"
    reference_path = repo / "docs/adr/experiments/0079-research-reference.json"
    files.extend(
        (
            (scenario_path, prior["scenario_sha256"]),
            (reference_path, prior["reference_sha256"]),
        )
    )
    if e31:
        files.append((Path(native["capsule_path"]), native["capsule_sha256"]))
    for group in ("resource_sha256", "conda_record_sha256"):
        for path, pin in preflight[group].items():
            files.append((Path(path), pin))
    for path, pin in files:
        _current_file(path, pin, deadline_s)
    api = _dependencies()
    scenario = api.scenario(scenario_path)
    _same(scenario.to_dict(), prior["scenario"], "normalized scenario")
    reference = api.reference(reference_path, scenario)
    _same(
        reference["provenance"]["environment"],
        prior["environment"],
        "reference environment",
    )
    candidate_raw = dict(prior["candidate"])
    for field in ("departure_v_infinity_m_s", "arrival_v_infinity_m_s"):
        candidate_raw[field] = tuple(candidate_raw[field])
    candidate = api.candidate(**candidate_raw)
    boundaries = []
    for field in ("initial_state", "target_state"):
        raw = dict(prior[field])
        for key in ("position_m", "velocity_m_s"):
            raw[key] = tuple(raw[key])
        boundaries.append(api.boundary(**raw))
    initial, target = boundaries
    if e31:
        # Keep ADR0079 and its validation on the original scenario. The
        # new scenario is derived only after authenticating the parent.
        spacecraft = replace(scenario.spacecraft, dry_mass_kg=_E31_DRY_MASS_KG)
        scenario = replace(scenario, spacecraft=spacecraft)
        expected_scenario = {**prior["scenario"], "spacecraft": {
            **prior["scenario"]["spacecraft"], "dry_mass_kg": _E31_DRY_MASS_KG,
        }}
        _same(scenario.to_dict(), expected_scenario, "E31 normalized scenario")
    departure_controls: tuple[float, ...] = ()
    if departure is not None:
        entry, command = departure
        departure_controls = tuple(map(float.fromhex, command))
        if (
            len(departure_controls) != 6
            or not all(math.isfinite(v) and v.hex() == word for v, word in zip(departure_controls, command))
            or entry != {
                "origin_name": "AriadnaResearchOrigin0",
                "origin_position_m_hex": [v.hex() for v in initial.position_m],
                "initial_local_state_si_hex": [v.hex() for v in (
                    0.0, 0.0, 0.0, *initial.velocity_m_s, scenario.spacecraft.initial_mass_kg,
                )],
                "initial_epoch_tdb_s_hex": initial.epoch_tdb_s.hex(),
                "scheduled_end_epoch_tdb_s_hex": (initial.epoch_tdb_s + departure_controls[2]).hex(),
            }
        ):
            raise ValueError("powered departure ignition or command does not match the retained bundle")
    with api.lock:
        api.ephemeris._ensure_standard_kernels()
        api.physical._validate_direct_spice_coverage(
            candidate.candidate_id,
            candidate.departure_epoch_tdb_s,
            candidate.arrival_epoch_tdb_s,
        )
        runtime = api.runtime(scenario.limits.random_seed)
        for key in ("spice", "versions"):
            _same(runtime[key], prior["runtime"][key], f"runtime {key}")
    if time.monotonic() >= deadline_s:
        raise TimeoutError("E22 preparation deadline after coverage")

    coast_profiles = ((FIXED_ORIGIN_PROFILE_IDS[2], STEP_REFINEMENT_PROFILE_ID)
                      if cutoff_entries is None else (STEP_REFINEMENT_PROFILE_ID,) * 2)
    cutoff_roles = ("replay-control", "switched-cutoff")
    departure_roles = ("departure-t2", "departure-t3")
    coast_attempts = 0
    coast_completed = 0

    def evaluate_isolated(row: dict[str, Any], collection_deadline_s: float) -> Any:
        nonlocal coast_attempts, coast_completed
        if (
            coast_attempts >= len(coast_profiles)
            or coast_attempts != coast_completed
            or row["profile"] != coast_profiles[coast_attempts]
            or (cutoff_entries is not None and row.get("role") != cutoff_roles[coast_attempts])
            or (departure is not None and (row.get("role") != departure_roles[coast_attempts]
                or row.get("controls_hex") != list(departure[1])))
        ):
            if departure is not None:
                raise ValueError("powered departure allows only the admitted T2 and T3 roles; no retry")
            if cutoff_entries is not None:
                raise ValueError("fixed-origin coast allows one replay-control then one switched-cutoff; no retry")
            raise ValueError("common-entry coast allows one T2 followed by one T3; no retry")
        coast_attempts += 1
        remaining = collection_deadline_s - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("common-entry platform deadline")
        budget = api.coast_budget(candidate.candidate_id, remaining, max_arcs_per_evaluation=1)
        budget.deadline_monotonic_s = collection_deadline_s
        with api.lock:
            budget.check()
            env = api.physical._build_physical_environment(candidate, scenario.spacecraft, budget=budget)
            inventory = _inventory(env)
            _same(inventory, prior["environment"], "physical environment")
            row["environment_inventory"] = _json(json.dumps(inventory, allow_nan=False).encode())
            if departure is not None:
                keys = api.powered_departure(budget, scenario, env, departure[0], departure_controls, row)
            elif cutoff_entries is not None:
                keys = api.cutoff_coast(budget, scenario, env, cutoff_entries[coast_attempts - 1], row)
            else:
                keys = api.coast(budget, scenario, env, common_entry, row["profile"], row)
            coast_completed += 1
            return keys

    def evaluate(row: dict[str, Any], collection_deadline_s: float) -> Any:
        if common_entry is not None or cutoff_entries is not None or departure is not None:
            return evaluate_isolated(row, collection_deadline_s)
        explicit_profile = None
        profile_id = row["profile"]
        if e31:
            if row.get("e31_profile") != _E31_PROFILES.get(profile_id) or profile_id not in _E31_PROFILES:
                raise ValueError("E31 native row profile alias differs from the declared T2/T3 profile")
            profile_id = _E31_PROFILES[profile_id]
        if overrides is None:
            if row["profile"] not in ("nominal", "tighter"):
                raise ValueError("unknown E22 profile")
            expected_profile_settings = inputs["settings"][row["profile"]]
        else:
            explicit_profile = get_profile(profile_id)
            if explicit_profile.origin_mode != origin_mode:
                raise ValueError("precision profile and origin mode differ")
            expected_profile_settings = explicit_profile.settings()
        remaining = collection_deadline_s - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("E22 shared collection deadline")
        budget = api.budget(candidate.candidate_id, remaining)
        # _ResearchBudget construction reads the clock again; bind the original
        # absolute deadline so that constructor overhead cannot extend the budget.
        budget.deadline_monotonic_s = collection_deadline_s
        try:
            with api.lock:
                budget.check()
                env = api.physical._build_physical_environment(
                    candidate, scenario.spacecraft, budget=budget
                )
                _same(_inventory(env), prior["environment"], "physical environment")
                controls = tuple(float.fromhex(word) for word in row["controls_hex"])
                options = ({"explicit_profile": explicit_profile}
                           if explicit_profile is not None else {})
                if origin_mode != "ssb":
                    options["origin_mode"] = origin_mode
                if e31:
                    receipts: list[dict[str, str]] = []
                    row["e31_native_epochs"] = receipts
                    options["native_epoch_receipts"] = receipts
                result = api.compose(
                    budget,
                    scenario,
                    env,
                    initial,
                    target,
                    controls,
                    tighter=not e31 and row["profile"] == "tighter",
                    register_control=True,
                    **options,
                )
                row.update(
                    actual_profile=row["profile"] if e31 else result.profile,
                    outcome=result.outcome,
                    reason=result.reason,
                    settings=json.loads(result.integrator_settings_json),
                    boundary_masses_kg=list(result.boundary_masses_kg),
                    boundary_states_si=[
                        [*state.position_m, *state.velocity_m_s]
                        for state in result.boundaries
                    ],
                )
                if explicit_profile is not None:
                    row.update(
                        boundary_epochs_tdb_s=[state.epoch_tdb_s for state in result.boundaries],
                        boundary_labels=[state.label for state in result.boundaries],
                        environment_inventory=json.loads(json.dumps(_inventory(env), allow_nan=False)),
                        checked_state_count=result.checked_state_count,
                        check_coverage=result.check_coverage,
                        progress=asdict(result.progress),
                    )
                if origin_mode != "ssb":
                    row.update(origin_mode=result.origin_mode,
                               origin_ledger=_json(result.origin_ledger_json.encode()))
                    if result.origin_mode != origin_mode:
                        raise ValueError("precision result origin mode differs")
                if profile_id == STEP_REFINEMENT_PROFILE_ID and (not e31 or result.outcome == "completed"):
                    row["accepted_step_trace"] = _json(result.accepted_step_trace_json.encode())
                if result.profile != profile_id:
                    raise ValueError("E22 result profile differs")
                if e31:
                    row["e31_actual_profile"] = result.profile
                    if result.outcome == "completed" and len(receipts) != 4:
                        raise ValueError("E31 completed row requires four exact native epochs")
                _same(
                    row["settings"],
                    expected_profile_settings,
                    "integrator settings",
                )
                if result.outcome != "completed":
                    raise RuntimeError(result.reason)
                end = result.boundaries[-1]
                final = [*end.position_m, *end.velocity_m_s]
                residual = [a - b for a, b in zip(final, inputs["target_state_si"])]
                row.update(
                    final_state_si=final,
                    final_mass_kg=result.boundary_masses_kg[-1],
                    residual_si=residual,
                    scaled_residual=[v / s for v, s in zip(residual, _SCALES)],
                )
                budget.check()
        finally:
            row.update(
                control_attempts=budget.control_attempts,
                attempted_arcs=budget.native_arc_propagations,
                completed_arcs=budget.completed_arcs,
            )
            if explicit_profile is not None:
                row.update(checked_arc_count=budget.completed_arcs,
                    event_coverage={
                        "checked_arc_count": budget.completed_arcs,
                        "complete": row.get("outcome") == "completed" and budget.completed_arcs == 3,
                        "coverage_interval_tdb_s": [candidate.departure_epoch_tdb_s,
                                                    candidate.arrival_epoch_tdb_s],
                        "source": "existing-three-arc-composer",
                    })

    def verify_final(collection_deadline_s: float) -> None:
        for path, pin in files:
            _current_file(path, pin, collection_deadline_s)

    return evaluate, verify_final


def prepare_trial(
    inputs: dict[str, Any], deadline_s: float
) -> tuple[Callable[[dict[str, Any], float], None], Callable[[float], None]]:
    """Preserve literal original44 admission and nominal/tighter SI semantics."""
    return _prepare_trial(inputs, deadline_s)


def prepare_precision_trial(
    inputs: dict[str, Any], deadline_s: float, *,
    numerical_source_sha256: dict[str, str],
    engineering_source_sha256: dict[str, str] | None = None,
    origin_mode: str = "ssb",
) -> tuple[Callable[[dict[str, Any], float], None], Callable[[float], None]]:
    """Use explicit profiles with42+2 SSB or40+3+1 translated source admission.

    The historical input/source map stays literal. Resources, physical data,
    SSB/J2000, SI and TDB epochs use the existing native three-arc boundary.
    """
    if numerical_source_sha256 is None:
        raise ValueError("precision numerical source overrides required")
    return _prepare_trial(inputs, deadline_s,
                          numerical_source_sha256=numerical_source_sha256,
                          engineering_source_sha256=engineering_source_sha256,
                          origin_mode=origin_mode)


def prepare_e31_trial(
    inputs: dict[str, Any], deadline_s: float, *,
    numerical_source_sha256: dict[str, str],
    engineering_source_sha256: dict[str, str],
) -> tuple[Callable[[dict[str, Any], float], None], Callable[[float], None]]:
    """Bind the one authenticated 450 kg E31 variant to the shared T2/T3 engine."""
    return _prepare_trial(
        inputs, deadline_s, numerical_source_sha256=numerical_source_sha256,
        engineering_source_sha256=engineering_source_sha256,
        origin_mode="arc-start-constant-inertial", e31=True,
    )


def prepare_common_entry_coast(
    inputs: dict[str, Any], deadline_s: float, *,
    numerical_source_sha256: dict[str, str],
    engineering_source_sha256: dict[str, str],
    entry: dict[str, Any],
) -> tuple[Callable[[dict[str, Any], float], Any], Callable[[float], None]]:
    """Reuse qualification and fresh physical setup for exactly one coast per recipe."""
    return _prepare_trial(
        inputs, deadline_s, numerical_source_sha256=numerical_source_sha256,
        engineering_source_sha256=engineering_source_sha256,
        origin_mode="arc-start-constant-inertial",
        common_entry=_json(json.dumps(entry, allow_nan=False).encode()),
    )


def prepare_cutoff_state_coast(
    inputs: dict[str, Any], deadline_s: float, *,
    numerical_source_sha256: dict[str, str],
    engineering_source_sha256: dict[str, str],
    entries: tuple[dict[str, Any], dict[str, Any]],
) -> tuple[Callable[[dict[str, Any], float], tuple[Any, Any]], Callable[[float], None]]:
    """Bind the two admitted T3 inputs to one origin and two fresh environments."""
    a, b = tuple(_json(json.dumps(entry, allow_nan=False).encode()) for entry in entries)
    shared = {
        "origin_name", "origin_position_m_hex", "initial_epoch_tdb_s_hex", "scheduled_end_epoch_tdb_s_hex",
    }
    fields = shared | {"initial_local_state_si_hex"}
    if set(a) != fields or set(b) != fields or any(a[key] != b[key] for key in shared):
        raise ValueError("fixed-origin cutoff coast requires one origin and schedule")
    return _prepare_trial(
        inputs, deadline_s, numerical_source_sha256=numerical_source_sha256,
        engineering_source_sha256=engineering_source_sha256,
        origin_mode="arc-start-constant-inertial", cutoff_entries=(a, b),
    )


def prepare_powered_departure(
    inputs: dict[str, Any], deadline_s: float, *,
    numerical_source_sha256: dict[str, str],
    engineering_source_sha256: dict[str, str],
    entry: dict[str, Any],
    controls_hex: list[str],
) -> tuple[Callable[[dict[str, Any], float], tuple[Any, ...]], Callable[[float], None]]:
    """Prepare one original powered departure per admitted role, without a coast."""
    return _prepare_trial(
        inputs, deadline_s, numerical_source_sha256=numerical_source_sha256,
        engineering_source_sha256=engineering_source_sha256,
        origin_mode="arc-start-constant-inertial",
        departure=(_json(json.dumps(entry, allow_nan=False).encode()), tuple(controls_hex)),
    )


def compare_departure_times(first: tuple[Any, ...], second: tuple[Any, ...]) -> dict[str, Any]:
    """Merge ordered native Time histories without using projected absolute labels."""
    for keys in (first, second):
        if len(keys) < 2 or any(not left < right for left, right in zip(keys, keys[1:])):
            raise ValueError("powered departure needs two distinct endpoints and ordered native keys")
    merge: list[list[int | str | None]] = []
    i = j = 0
    while i < len(first) or j < len(second):
        if j == len(second) or (i < len(first) and first[i] < second[j]):
            merge.append([i, None, None])
            i += 1
        elif i == len(first) or second[j] < first[i]:
            merge.append([None, j, None])
            j += 1
        else:
            receipt = compare_common_entry_times(first[i], second[j])
            if not receipt["equal"]:
                raise ValueError("inconsistent native equality and ordering at departure")
            merge.append([i, j, receipt["delta_s_hex"]])
            i += 1
            j += 1
    return {"start": compare_common_entry_times(first[0], second[0]),
            "end": compare_common_entry_times(first[-1], second[-1]), "merge": merge}


def compare_cutoff_state_times(
    first: tuple[Any, Any], second: tuple[Any, Any],
) -> dict[str, dict[str, bool | str]]:
    """Compare actual native start and terminal keys before projecting either."""
    return {"start": compare_common_entry_times(first[0], second[0]),
            "end": compare_common_entry_times(first[1], second[1])}


def compare_common_entry_times(first: Any, second: Any) -> dict[str, bool | str]:
    """Compare native Time keys before using a float offset for the receipt."""
    if first is None or second is None:
        raise ValueError("both common-entry runs must return a native terminal epoch")
    comparison = first == second
    delta = (second - first).to_float()
    if type(comparison) is not bool or not math.isfinite(delta) or comparison != (delta == 0.0):
        raise ValueError("inconsistent signed native terminal epoch difference")
    return {"equal": comparison, "delta_s_hex": float(delta).hex()}


def prepare(
    inputs: dict[str, Any], deadline_s: float
) -> Callable[[dict[str, Any], float], None]:
    """Preserve E22 evaluation and its implicit resource check at row index 51."""
    evaluate, verify_final = prepare_trial(inputs, deadline_s)

    def evaluate_e22(row: dict[str, Any], collection_deadline_s: float) -> None:
        evaluate(row, collection_deadline_s)
        if row["index"] == 51:
            verify_final(collection_deadline_s)

    return evaluate_e22
