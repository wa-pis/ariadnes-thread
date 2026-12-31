"""Independent detached scalar fixtures for the maintained E45 cold entry.

These data describe synthetic clocks and a manufactured force fixture. They
are not retained mission propagation or native qualification authority.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from functools import lru_cache
import gzip
from hashlib import sha256
import io
import math
from pathlib import Path
import tarfile

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import CaseData, digest, words
from space_nav.research_e37.inputs import read
from space_nav.research_e38.evidence import tangent
from space_nav.research_native_epoch import ignition_audit, ignition_contract
from space_nav.research_native_epoch.ignition_contract import PROFILE_IDS
from test_native_epoch_entry import tnw_admission
from test_native_terminal_entry import artificial_bridge
from test_research_checkpoint_contract import _digest, _endpoint, _native, _scalar, _settings
from test_research_ignition_workflow import artificial_arc, fixture_data

REPO = Path(__file__).resolve().parents[1]
COLLECTORS = ("tests/test_research_ignition_native.py", "tests/test_research_checkpoint_native.py")
CLOCK_METHOD = "e45-constant-seven-clock-control-v1"


def put(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encode(value))


def synthetic_bundle(scratch: Path, *, runtime: CaseData | None = None) -> tuple[CaseData, CaseData]:
    """Expand synthetic physical inputs for the actual context/target verifiers."""
    bundle, minimal, _, _ = fixture_data()
    base = deepcopy(read(REPO/"docs/adr/experiments/0443/base.json")["base"])
    if runtime is not None:
        # Manufactured logical metadata, never a replay of historical native data.
        base["manifest"]["runtime"] = deepcopy(runtime)
    seed = base["seed"]
    seed.update(deepcopy({k: v for k, v in minimal["seed"].items()
                          if k not in {"resources", "resources_sha256"}}))
    seed["candidate_id"] = "d0004-t0001"
    base["manifest"]["forces"]["collision"]["surfaces"] = deepcopy(
        minimal["manifest"]["forces"]["collision"]["surfaces"])
    forces = base["manifest"]["forces"]
    resource = seed["resources"]
    resource["force_resources_sha256"] = digest(forces)
    resource["runtime_sha256"] = digest(base["manifest"]["runtime"])
    seed["resources_sha256"] = digest(resource)
    common = bundle["references"]["T2"]["reverse_entry7_hex"]
    saved = base["saved"]
    saved.update(original=deepcopy(seed), forces=deepcopy(forces),
                 reference_manifest=deepcopy(base["manifest"]["runtime"]),
                 saved=deepcopy(bundle["trial"]), target=common[:6])
    saved["left"]["T2"]["vehicle"] = bundle["references"]["T2"]["burn_end7_hex"]
    base.update(cutoff=list(common), mass_rate=minimal["mass_rate"],
                runtime_tangent=tangent(bundle["trial"]["controls_hex"]).hex())
    bundle["original_base"] = base
    bundle["design_sha256"] = ignition_contract.DESIGN_SHA256
    bundle["source_receipts"] = {ignition_contract.CONTROL_INPUTS_PATH: ignition_contract.CONTROL_INPUTS_SHA256,
                                 ignition_contract.TRIAL_PATH: ignition_contract.TRIAL_SHA256}
    controls = read(REPO/ignition_contract.CONTROL_INPUTS_PATH)
    prior44 = read(REPO/ignition_contract.PRIOR_E44_PATH)
    bridge_folder = scratch/"bridge"
    bridge_folder.mkdir()
    frozen, raw_bridge = artificial_bridge(bridge_folder)
    bundle.update(native_control_inputs=controls, native_control_inputs_sha256=ignition_contract.CONTROL_INPUTS_SHA256,
                  installed_source_binary_sha256=prior44["installed_source_binary_sha256"],
                  native_control_installed_sha256=prior44["native_control_installed_sha256"],
                  prior_E43_qualification={"terminal_bridge": raw_bridge, "terminal_control_inputs": frozen,
                      "terminal_control_inputs_sha256": raw_bridge["inputs_sha256"],
                      "terminal_installed_sha256": raw_bridge["installed_sha256"]})
    return bundle, raw_bridge


def at(value: float) -> CaseData:
    hour = math.floor(value/3600.0)
    return _native(hour, value-float(hour*3600))


def total(value: CaseData) -> Fraction:
    return Fraction(value["full_periods"]*3600)+Fraction(float.fromhex(value["seconds_into_period_hex"]))


@lru_cache(maxsize=1)
def prototype() -> CaseData:
    return _endpoint(1)["expected_epoch_witness"]


def gate(scope: CaseData, identity: CaseData, ordinal: int, actual: CaseData,
         scheduled: float, *, native_start: bool = False, refused: bool = False) -> CaseData:
    """Independent binary64 clock operands, with no production oracle calls."""
    result = deepcopy(prototype())
    expected = at(scheduled)
    difference = float(total(actual)-total(expected))
    result.update(identity=identity, scope=scope, ordinal=ordinal, scheduled=_scalar(scheduled),
                  operands={"actual": actual, "expected": expected,
                            "difference": _native(0, max(0.0, difference))},
                  results={"equal": _scalar(not refused), "not_equal": None,
                           "offset": _scalar(max(0.0, difference)),
                           "projected": _scalar(float(total(actual)))},
                  predicates={"equal_is_not_true": _scalar(refused)},
                  verdict="refused" if refused else "passed",
                  original_error=None if not refused else {"type": "builtins.ValueError",
                    "message": "actual native boundary differs from the scheduled constructor"})
    if not refused:
        result["predicates"].update({k: _scalar(False) for k in (
            "offset_is_not_zero", "projected_not_float", "projected_word_differs")})
    if native_start:
        result.update(kind="native-start", stages=["history", "constructor", "inequality", "predicates"],
            operands={"actual": actual, "expected": expected, "difference": None},
            results={"equal": None, "not_equal": _scalar(False), "offset": None, "projected": None},
            predicates={"native_history_empty": _scalar(False), "native_start_differs": _scalar(False)})
    return result


def capsule(scope: CaseData, invocation: CaseData, ordinal: int, profile: str,
            history: list[CaseData], local: list[list[str]], predecessor: CaseData,
            terminal: CaseData, epoch: CaseData, *, coast: bool, mass_backend: bool = False) -> CaseData:
    """A half-second or full-span exact scalar transition, independently serialized."""
    scheduled = epoch["operands"]["expected"]
    dh = scheduled["full_periods"]-predecessor["full_periods"]
    dr = float.fromhex(scheduled["seconds_into_period_hex"])-float.fromhex(predecessor["seconds_into_period_hex"])
    if dr < 0 or dr >= 3600:
        shift = math.floor(dr/3600.0)
        dh, dr = dh+shift, dr-float(shift*3600)
    scalar = float(Fraction(dh*3600)+Fraction(dr))
    rows = [{"epoch_tdb_s_hex": s["epoch"], "local_si_hex": state}
            for s, state in zip(history, local, strict=True)]
    size = len(rows)
    settings = _settings("T2" if profile == PROFILE_IDS[0] else "T3", coast)
    if mass_backend:
        settings["coupled_type"] = "tudatpy.kernel.dynamics.propagation_setup.propagator.MassPropagatorSettings"

    def tail(index: int, native: CaseData) -> CaseData:
        return {"ordinal": index, "native": native, "projected": _scalar(float.fromhex(history[index]["epoch"])),
                "local_si_hex": local[index], "ssb_si_hex": history[index]["vehicle"]}

    return {"schema": "ariadna-native-terminal-capsule-v1", "identity": invocation,
        "clock": deepcopy(epoch["clock"]), "scope": scope, "ordinal": ordinal,
        "epoch_witness": {"ordinal": epoch["ordinal"], "path": f"epoch-check-{epoch['ordinal']:08d}.json",
            "sha256": sha256(encode(epoch)).hexdigest(), "verdict": epoch["verdict"],
            "original_error": epoch["original_error"]},
        "settings": {"before": deepcopy(settings), "after": deepcopy(settings)},
        "saved": {"count": size, "direction": 1, "order": "integration-native", "ordinals": [size-2, size-1],
            "adjacent": True, "terminal_is_epoch_actual": _scalar(True),
            "predecessor": tail(size-2, predecessor), "terminal": tail(size-1, terminal),
            "ordered_local_rows": rows, "ordered_local_rows_sha256": _digest(rows),
            "ordered_ssb_rows_sha256": _digest([{"epoch_tdb_s_hex": s["epoch"], "vehicle": s["vehicle"]} for s in history])},
        "replay": {"kind": "fresh-clone-bound-inplace", "subtraction_kind": "component-constructed-internal-model",
            "scheduled": scheduled, "subtraction": _native(dh, dr), "scalar_step": _scalar(scalar),
            "step_time": at(scalar), "clone_before": predecessor, "returned": _scalar(None),
            "returned_native": None, "return_is_clone": _scalar(False), "clone_after": terminal,
            "saved_predecessor_after": predecessor, "saved_terminal_after": terminal},
        "capture": {"status": "complete", "errors": []},
        "bridge": {"status": "unqualified-saved-predecessor", "qualification": None}}


def primitive(data: CaseData, kind: str, ordinal: int, profile: str, sources: CaseData,
              authority: CaseData, *, segment: CaseData | None = None,
              outside: CaseData | None = None) -> CaseData:
    invocation = {"stage": "E45.2", "kind": CLOCK_METHOD,
        "frozen_inputs_sha256": ignition_contract.CONTROL_INPUTS_SHA256,
        "source_sha256": sources, "terminal_bridge_sha256": authority["canonical_record_sha256"]}
    if outside is None:
        assert segment is not None
        start, stop = [float.fromhex(segment[k]) for k in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
        first, actual = at(start), at(stop)
        name, segment_index = f"{kind}-{segment['name']}", segment["index"]
    else:
        previous = outside["predecessor_constructor"]
        first = _native(previous["full_hours"], float.fromhex(previous["seconds_into_hour_hex"]))
        start, stop = float(total(first)), float.fromhex(outside["scheduled_hex"])
        actual = _native(1, 2**-42) if outside["id"] == "tiny-positive-hour" else _native(0, 1.0)
        name, segment_index = outside["id"], None
    state = data["constant_state_hex"]
    scope = {"arc": name, "arc_ordinal": ordinal, "incoming": state, "origin": [0.0.hex()]*3,
        "boundary": "end", "metadata": {"index": ordinal, "segment_index": segment_index, "profile": profile,
        "start_epoch_tdb_s_hex": start.hex(), "end_epoch_tdb_s_hex": stop.hex(), "method_id": CLOCK_METHOD, "kind": kind}}
    gates = [gate(scope | {"boundary": "start"}, invocation, 3*ordinal, first, start, native_start=True),
             gate(scope | {"boundary": "start"}, invocation, 3*ordinal+1, first, start),
             gate(scope, invocation, 3*ordinal+2, actual, stop, refused=outside is not None)]
    cap = None
    if outside is not None or kind == "time":
        keys = [first, actual]
    else:
        assert segment is not None
        h, s = segment["target_native"]["full_hours"], float.fromhex(segment["target_native"]["seconds_into_hour_hex"])
        keys = [first, _native(h-1, 3599.5) if s == 0 else _native(h, s-.5), actual]
    history = [{"epoch_tdb_s_hex": float(total(key)).hex(), "local_si_hex": state} for key in keys]
    if outside is None:
        ordinary = [{"epoch": h["epoch_tdb_s_hex"], "vehicle": state} for h in history]
        cap = capsule(scope, invocation, ordinal, profile, ordinary, [state]*len(keys), keys[-2], actual,
                      gates[-1], coast=True, mass_backend=True)
    recipe = data["qualification_backend"]
    return {"segment": segment, "kind": kind, "input": outside, "identity": invocation,
        "capsule": cap, "epoch_witness": gates[-1], "epoch_witnesses": gates, "history": history,
        "first_native": first, "end_native": actual, "known_predecessor": first if kind == "time" else None,
        "backend": {"kind": "source-bound-factory-arguments", "factory": "mass", "settings_type": "MassPropagatorSettings",
            "auxiliary_names": recipe["auxiliary_names"], "mass_rate_models": {}, "initial_state_hex": state,
            "set_integrated_result": False, "clear_numerical_solution": False,
            "native_names_and_rates_readback": "unavailable", "source_sha256": recipe["source_sha256"]},
        "original_error": gates[-1]["original_error"]}


def fixture_arc(base: CaseData, bundle: CaseData, profile: str, segment: CaseData,
                previous: CaseData | None, origins: dict[int, list[str]]) -> CaseData:
    """Uniform coast oracle after a synthetic nonzero-thrust mass-law burn."""
    raw = artificial_arc(base, bundle, profile, segment, previous)
    index, slot = segment["index"], segment["origin_slot"]
    entry = raw["entry"]
    install = index in (0, 1, 25)
    if install:
        origins[slot] = entry[:3]
    center = origins[slot]
    local = [0.0.hex()]*3+entry[3:] if install else previous["local_end_si_hex"]
    start, stop = [float.fromhex(segment[k]) for k in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
    end_key = at(stop)
    h, s = end_key["full_periods"], float.fromhex(end_key["seconds_into_period_hex"])
    predecessor = _native(h-1, 3599.5) if s == 0 else _native(h, s-.5)
    labels = [start, float(total(predecessor)), stop]
    history, local_rows = [], []
    frozen = bundle["native_control_inputs"]["fixture"]
    bodies = frozen["body_states_si_hex"]
    rate = float.fromhex(base["seed"]["thrust_n_hex"])/(9.80665*float.fromhex(base["seed"]["isp_s_hex"]))
    for t in labels:
        dt = Fraction(t)-Fraction(start)
        state = list(local)
        if index:
            state[:3] = [float(Fraction(float.fromhex(local[i]))+Fraction(float.fromhex(local[i+3]))*dt).hex()
                         for i in range(3)]
        else:
            state[-1] = (float.fromhex(entry[-1])-rate*float(dt)).hex()
        ssb = words(tuple(float.fromhex(state[i])+float.fromhex(center[i]) for i in range(3))
                    + tuple(float.fromhex(w) for w in state[3:]))
        local_rows.append(state)
        history.append({"epoch": t.hex(), "vehicle": ssb, "kind": "history", "moon": bodies["Moon"],
            "mars": bodies["Mars"], "positions": {name: words_[:3] for name, words_ in bodies.items()}})
    raw.update(end=history[-1]["vehicle"], history=history, checks=3, last_admissible=history[-1],
               local_entry_si_hex=local_rows[0], local_end_si_hex=local_rows[-1])
    raw["origin"][0].update(origin_position_m_hex=center, initial_local_state_si_hex=local_rows[0],
                            terminal_local_state_si_hex=local_rows[-1])
    if index:
        raw["origin_binding"].update(origin_position_m_hex=center, constant_state_si_hex=center+[0.0.hex()]*3)
    return raw


def origin_challenge(data: CaseData, challenge: CaseData) -> CaseData:
    slot, identifier = challenge["slot"], challenge["id"]
    origin = data["fixture"]["initial_state_si_hex"][:3]
    state = origin+[0.0.hex()]*3
    before = {"body_type": "tudatpy.kernel.dynamics.environment.Body",
        "ephemeris_type": "tudatpy.kernel.dynamics.environment.ConstantEphemeris",
        "global_frame_origin": "SSB", "global_frame_orientation": "J2000", "frame_origin": "SSB",
        "frame_orientation": "J2000", "state_si_hex": state, "body_is_bound": _scalar(True),
        "ephemeris_is_bound": _scalar(True)}
    after = deepcopy(before)
    binding = {"name": f"AriadnaResearchOrigin{slot}", "index": slot, "origin_position_m_hex": origin,
        "frame_origin": "SSB", "frame_orientation": "J2000", "constant_state_si_hex": state,
        "lineage": "captured-at-installation-before-native-dispatch", "body_identity_checked": True,
        "ephemeris_identity_checked": True}
    error, returned = None, _scalar(f"AriadnaResearchOrigin{slot}")
    events = ["install", "bind", identifier, "reuse-check"]
    if identifier != "stable-native-wrapper-reuse":
        returned = _scalar(None)
        reason = {"replaced-body": "body was replaced", "replaced-ephemeris": "ephemeris was replaced",
                  "changed-constant-word": "constant state words changed", "default-slot3-refused": "requires logical coast index 1"}[identifier]
        error = {"type": "space_nav.errors.TrajectoryRefinementError", "message": f"fixed origin binding {reason}"}
        if identifier == "replaced-body":
            after["body_is_bound"] = _scalar(False)
        elif identifier == "replaced-ephemeris":
            after["ephemeris_is_bound"] = _scalar(False)
        elif identifier == "changed-constant-word":
            after["state_si_hex"][0] = math.nextafter(float.fromhex(state[0]), math.inf).hex()
        else:
            binding, events = None, ["install", "bind-refusal"]
    return {**challenge, "origin_position_m_hex": origin, "events": events, "before": before, "after": after,
            "binding": binding, "returned": returned, "original_error": error}


def build_pack(root: Path, repo: Path, bundle: CaseData, expected: CaseData, authority: CaseData) -> CaseData:
    """Build all detached operands, then stream a manifest-first authenticated pack."""
    data, sources = bundle["native_control_inputs"], expected["inputs"]["sources"]
    manifest: CaseData = {"schema": "ariadna-e45-controlled-native-pack-v1",
        "frozen_inputs_sha256": bundle["native_control_inputs_sha256"], "plan_sha256": digest(bundle["plan"]),
        "source_sha256": sources, "installed_sha256": bundle["native_control_installed_sha256"],
        "collector_source_sha256": expected["collector_source_sha256"], "files": {}, "profiles": [],
        "primitive_controls": [], "origin_controls": []}

    def retain(relative: str, value: object) -> CaseData:
        raw = gzip.compress(encode(value), mtime=0)
        path = root/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        pin = sha256(raw).hexdigest()
        manifest["files"][relative] = {"bytes": len(raw), "sha256": pin}
        return {"path": relative, "sha256": pin}

    for profile in PROFILE_IDS:
        for kind in ("time", "zero-ode"):
            for ordinal, segment in enumerate(bundle["plan"]["segments"][1:]):
                item = primitive(data, kind, ordinal, profile, sources, authority, segment=segment)
                manifest["primitive_controls"].append({"kind": kind, "profile": profile, "index": segment["index"],
                    **retain(f"primitives/{profile}/{kind}/{ordinal:08d}.json.gz", item)})
    for outside in data["outside_time_controls"]:
        item = primitive(data, "time", 0, PROFILE_IDS[0], sources, authority, outside=outside)
        manifest["primitive_controls"].append({"kind": "time", "profile": PROFILE_IDS[0], "index": None,
            "id": outside["id"], **retain(f"outside/{outside['id']}.json.gz", item)})
    for challenge in data["origin_challenge_ids"]:
        manifest["origin_controls"].append({**challenge,
            **retain(f"origins/{challenge['slot']}-{challenge['id']}.json.gz", origin_challenge(data, challenge))})
    manufactured = deepcopy(bundle["original_base"])
    seed, fixture = manufactured["seed"], data["fixture"]
    seed.update(initial_state_si_hex=fixture["initial_state_si_hex"],
                initial_mass_kg_hex=fixture["spacecraft"]["initial_mass_kg"]["binary64"],
                dry_mass_kg_hex=fixture["spacecraft"]["dry_mass_kg"]["binary64"],
                thrust_n_hex=fixture["spacecraft"]["max_thrust_n"]["binary64"],
                isp_s_hex=fixture["spacecraft"]["isp_s"]["binary64"])
    for profile in PROFILE_IDS:
        invocation = {"stage": "E45.2", "kind": fixture["model_id"], "profile": profile,
            "frozen_inputs_sha256": bundle["native_control_inputs_sha256"], "source_sha256": sources,
            "clock": bundle["clock"], "plan_sha256": digest(bundle["plan"]),
            "terminal_bridge_sha256": authority["canonical_record_sha256"]}
        observations, previous, origins = [], None, {}
        for segment in bundle["plan"]["segments"]:
            index = segment["index"]
            raw = fixture_arc(manufactured, bundle, profile, segment, previous, origins)
            center = raw["origin"][0]["origin_position_m_hex"]
            scope = ignition_audit.scope(segment, profile, raw, center, "end")
            first, last = at(float.fromhex(segment["start_epoch_tdb_s_hex"])), at(float.fromhex(segment["end_epoch_tdb_s_hex"]))
            gates = [gate(scope | {"boundary": "start"}, invocation, 3*index, first, float(total(first)), native_start=True),
                     gate(scope | {"boundary": "start"}, invocation, 3*index+1, first, float(total(first))),
                     gate(scope, invocation, 3*index+2, last, float(total(last)))]
            h, s = last["full_periods"], float.fromhex(last["seconds_into_period_hex"])
            predecessor = _native(h-1, 3599.5) if s == 0 else _native(h, s-.5)
            first_local = raw["local_entry_si_hex"]
            middle_local = list(first_local)
            delta = total(predecessor)-total(first)
            if index:
                middle_local[:3] = [float(Fraction(float.fromhex(first_local[i]))
                    + Fraction(float.fromhex(first_local[i+3]))*delta).hex() for i in range(3)]
            else:
                rate = float.fromhex(seed["thrust_n_hex"])/(9.80665*float.fromhex(seed["isp_s_hex"]))
                middle_local[-1] = (float.fromhex(raw["entry"][-1])-rate*float(delta)).hex()
            local = [first_local, middle_local, raw["local_end_si_hex"]]
            cap = capsule(scope, invocation, index, profile, raw["history"], local, predecessor, last, gates[-1], coast=index != 0)
            keys = [first, predecessor, last]
            dependency = {"profile": profile, "index": index,
                "constructor_outputs": fixture["environment_dependencies"]["outputs"],
                "history": [{"native": key, "state_si_hex": fixture["body_states_si_hex"]["Moon"]} for key in keys],
                "state_history_count": len(keys), "state_native_keys": keys}
            item = {"profile": profile, "segment": segment, "arc": raw, "identity": invocation,
                    "capsule": cap, "epoch_witnesses": gates, "native_dependency": dependency}
            observations.append({"index": index, **retain(f"controller/{profile}/{index:08d}.json.gz", item)})
            previous = ignition_audit.compact(raw)
        admission = tnw_admission(manufactured, bundle["trial"])
        admission.update(profile=profile, evaluation_ordinal=PROFILE_IDS.index(profile),
            inputs_sha256=digest({"fixture": fixture, "inputs_sha256": bundle["native_control_inputs_sha256"]}),
            guidance_sha256=sources["src/space_nav/trajectory.py"],
            recorder_sha256=sources["src/space_nav/research_e33/tnw_capture.py"])
        admission["binding"]["qualification_sha256"] = bundle["native_control_inputs_sha256"]
        row = {"profile": profile, "status": "complete", "error": None, "attempted_arcs": 4398,
               "publication_errors": [], "capture": {"admissions": [admission], "first_error": None,
                   "status": "armed", "sidecar_sha256": None},
               "arc_records": 4398, "budget": {"schema": "ariadna-e45-plan-budget-v1", "candidate_id": "d0004-t0001",
                "profile": profile, "plan_sha256": digest(bundle["plan"]), "control_attempts": 1,
                "propagation_evaluations": 1, "native_arc_propagations": 4398, "accepted_segments": 4398,
                "pending_index": None, "pending_dispatched": False, "stopped": False, "complete": True}}
        manifest["profiles"].append({"profile": profile, "identity": invocation, "controller_row": row,
                                     "observations": observations})
    # These are detached manufactured observations, not measured execution resources.
    process = {"attempted_native_arcs": 8796, "returned_native_arcs": 8796,
        "first_error": None, "dependency_capture_errors": [], "primitive_controls": 17590,
        "elapsed_s": 0.0, "cpu_s": 0.0, "maximum_process_rss_to_date_bytes": 0}
    raw_process = encode(process)
    put(root/"process.json", process)
    manifest["files"]["process.json"] = {"bytes": len(raw_process), "sha256": sha256(raw_process).hexdigest()}
    raw_manifest = encode(manifest)
    put(root/"manifest.json", manifest)
    archive = repo/"controls.tar.gz"
    with tarfile.open(archive, "w:gz") as stream:
        for relative in ("manifest.json", *sorted(manifest["files"])):
            value = (root/relative).read_bytes()
            member = tarfile.TarInfo(relative)
            member.size = len(value)
            stream.addfile(member, io.BytesIO(value))
    return {"schema": "ariadna-e45-qualified-controls-archive-v1",
        "parts": [{"path": archive.name, "sha256": file_sha256(archive), "bytes": archive.stat().st_size}],
        "manifest_sha256": sha256(raw_manifest).hexdigest()}
