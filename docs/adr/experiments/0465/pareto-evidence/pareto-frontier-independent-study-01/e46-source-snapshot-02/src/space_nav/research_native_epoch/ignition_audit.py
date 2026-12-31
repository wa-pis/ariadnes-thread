"""Independent E45 saved-only audit; SI/SSB/J2000, TDB seconds since J2000.

This module reconstructs decisions from immutable operands.  It never prepares
an environment, imports a scientific backend, or evaluates a native arc.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal, localcontext
import gzip
import math
from pathlib import Path

from .audit import _scalar, _snapshot, audit_capture
from .ignition_contract import (
    CONTINUATION_METHOD_ID, METHOD_ID, PROFILE_IDS, profile_settings,
    validate_segment, validate_trial_plan, validate_trial_segment,
)
from .ladder_arithmetic import source_domain
from .terminal_audit import audit_terminal
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e36.trial import CaseData, decode, digest, words
from ..research_e37 import verify
from ..research_e37.inputs import read, require
from ..research_native_epoch import inputs
from ..research_orbit_audit import _binary_target, oracle_target


def metadata(segment: CaseData, profile: str, *, method_id: str = METHOD_ID) -> CaseData:
    """The exact method scope, distinct from each original logical origin slot."""
    require(method_id in (METHOD_ID, CONTINUATION_METHOD_ID), "unknown ignition method scope")
    return {key: segment[key] for key in (
        "index", "start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex", "logical_arc",
        "coast_ordinal", "origin_slot")} | {"profile": profile, "method_id": method_id}


def scope(segment: CaseData, profile: str, arc: CaseData, origin: list[str],
          boundary: str, *, method_id: str = METHOD_ID) -> CaseData:
    return {"arc": segment["name"], "arc_ordinal": segment["index"], "boundary": boundary,
            "incoming": arc["entry"], "origin": origin, "metadata": metadata(segment, profile, method_id=method_id)}


def identity(request: CaseData, base: CaseData, bundle: CaseData, profile: str) -> CaseData:
    return {"stage": "E45.3", "method_id": METHOD_ID, "profile": profile,
            "qualified_head": request["qualified_head"],
            "qualification_sha256": request["qualification_sha256"],
            "plan_sha256": digest(bundle["plan"]), "design_sha256": bundle["design_sha256"],
            "context_sha256": digest(base), "source_sha256": base["manifest"]["sources"],
            "force_resources_sha256": base["seed"]["resources"]["force_resources_sha256"],
            "terminal_bridge_sha256": request["terminal_bridge_sha256"],
            "source_compatibility": request["source_compatibility"], "clock": bundle["clock"]}


def scientific_prefix(arc: CaseData) -> CaseData:
    return {key: arc[key] for key in (
        "name", "settings", "entry", "attempted", "complete", "native_epochs", "end",
        "origin", "checks", "history", "last_admissible", "first_rejected", "termination_samples")}


def compact(arc: CaseData) -> CaseData:
    """Keep endpoint/carry operands, never the accumulated scientific history."""
    return {key: arc[key] for key in (
        "segment", "name", "entry", "end", "complete", "attempted", "native_epochs",
        "local_end_si_hex", "native_handoff")} | {
        "sample": arc["history"][-1] if arc["complete"] and arc["history"] else None}


def compare(actual: list[str], expected: list[str]) -> CaseData:
    """Original inclusive SI profile/reference gates over full state vectors."""
    a, b = decode(actual, 7), decode(expected, 7)
    dr, dv, dm = math.dist(a[:3], b[:3]), math.dist(a[3:6], b[3:6]), abs(a[-1]-b[-1])
    return {"position_m": dr, "velocity_m_s": dv, "mass_kg": dm,
            "passed": dr <= 10.0 and dv <= 0.0001 and dm <= 1e-6}


def seam(left: list[str], right: list[str]) -> CaseData:
    """Signed represented-state differences and independently rounded norms."""
    a, b = decode(left, 7), decode(right, 7)
    with localcontext() as context:
        context.prec = 100
        delta = [Decimal(x)-Decimal(y) for x, y in zip(a, b, strict=True)]
        dr, dv = (sum(x*x for x in group).sqrt() for group in (delta[:3], delta[3:6]))
    return {"signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": words(tuple(map(float, delta))),
            "position_m": float(dr), "speed_m_s": float(dv), "mass_kg": abs(float(delta[-1]))}


def admit(base: CaseData, bundle: CaseData, compatibility: CaseData) -> None:
    """Bind reviewed source compatibility separately from unchanged physics."""
    old = bundle["original_base"]
    require(type(compatibility) is dict and compatibility.get("reviewed") is True
            and compatibility.get("new_sources_sha256") == digest(base["manifest"]["sources"])
            and compatibility.get("old_sources_sha256") == digest(bundle["prior_E44_qualification"]["inputs"]["sources"])
            and compatibility.get("historical_case_sources_sha256") == digest(old["manifest"]["sources"])
            and compatibility.get("review_required") is True,
            "E45 lacks reviewed current source compatibility")
    require(base["saved"] == old["saved"] and base["mass_rate"] == old["mass_rate"]
            and base["runtime_tangent"] == old["runtime_tangent"]
            and base["cutoff"] == old["cutoff"], "E45 historical physical context changed")
    excluded = {"resources", "resources_sha256"}
    require({k: v for k, v in base["seed"].items() if k not in excluded}
            == {k: v for k, v in old["seed"].items() if k not in excluded}, "E45 physical seed changed")
    allowed = {"source_sha256", "qualification_sha256"}
    require({k: v for k, v in base["seed"]["resources"].items() if k not in allowed}
            == {k: v for k, v in old["seed"]["resources"].items() if k not in allowed}
            # asdict retains runtime tuples; the immutable JSON stores arrays.
            # Compare the same canonical bytes used by resource fingerprints.
            and encode({k: v for k, v in base["manifest"].items()
                        if k not in {"head", "sources", "qualification_sha256"}})
            == encode({k: v for k, v in old["manifest"].items()
                       if k not in {"head", "sources", "qualification_sha256"}}),
            "E45 physical resources changed")


def _cross(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def reverse_oracle(sample: CaseData, burn_mass: str, role: str, base: CaseData,
                   bundle: CaseData, compatibility: CaseData) -> CaseData:
    """Admit the immutable right only under exact common target/mass lineage."""
    admit(base, bundle, compatibility)
    require(role in ("T2", "T3"), "E45 unknown saved-right role")
    trial, right = bundle["trial"], bundle["archived_rights"][role]
    reference = bundle["references"][role]
    old_sample = right["history"][-1]
    require(right["status"] == "complete" and right["error"] is None
            and right["profile"] == reference["profile"] and right["role"] == role
            and right["leg"] == "reverse" and right["end"] == reference["reverse_ignition7_hex"]
            and right["entry"] == reference["reverse_entry7_hex"]
            and sample["epoch"] == old_sample["epoch"] == trial["epochs"][3]
            and all(sample[key] == old_sample[key] for key in ("moon", "mars", "positions")),
            "E45 saved-right profile/epoch/native ephemeris lineage differs")
    common = bundle["references"]["T2"]["reverse_entry7_hex"]
    require(common == bundle["references"]["T3"]["reverse_entry7_hex"] == right["entry"],
            "E45 saved right is not common frozen T2 target")
    seed = base["seed"]
    rate = float.fromhex(seed["thrust_n_hex"])/(9.80665*float.fromhex(seed["isp_s_hex"]))
    require(rate.hex() == base["mass_rate"], "E45 original mass law changed")
    start, finish = decode(trial["epochs"][3:], 2)
    mass = float.fromhex(burn_mass)-rate*(finish-start)
    require(mass.hex() == common[-1] and mass > float.fromhex(seed["dry_mass_kg_hex"]),
            "E45 fresh T2 mass law does not reproduce common frozen cutoff")
    target, _ = _binary_target(seed["goal"], float.fromhex(trial["phase_hex"]))
    decimal_target, _ = oracle_target(seed["goal"], float.fromhex(trial["phase_hex"]))
    independent = tuple(map(float, decimal_target))
    require(words(tuple(target)) == common[:6]
            and math.dist(target[:3], independent[:3]) <= 1e-3
            and math.dist(target[3:], independent[3:]) <= 1e-6,
            "E45 common frozen target/phase oracle differs")
    x, mars = decode(right["end"], 7), decode(old_sample["mars"], 6)
    r = tuple(a-b for a, b in zip(x[:3], mars[:3], strict=True))
    v = tuple(a-b for a, b in zip(x[3:6], mars[3:], strict=True))
    rn, speed = math.hypot(*r), math.hypot(*v)
    require(rn > 0, "E45 undefined saved-right geometry")
    mu = seed["goal"]["gm_m3_s2"]
    radial = math.fsum(a/rn*b for a, b in zip(r, v, strict=True))
    energy = 0.5*speed**2-mu/rn
    h = _cross(r, v)
    hn = math.hypot(*h)
    evec = tuple(a/mu-b/rn for a, b in zip(_cross(v, h), r, strict=True))
    eccentricity = math.hypot(*evec)
    vinf = None
    if energy > 0 and eccentricity > 1 and hn:
        p = tuple(a/eccentricity for a in evec)
        q = _cross(tuple(a/hn for a in h), p)
        nu = -math.acos(-1/eccentricity)
        factor = math.sqrt(mu)/(hn/math.sqrt(mu))
        vinf = tuple(factor*(-math.sin(nu)*a+(eccentricity+math.cos(nu))*b)
                     for a, b in zip(p, q, strict=True))
        require(abs(math.sqrt(2*energy)-math.hypot(*vinf)) <= 1e-7+1e-11*math.sqrt(2*energy),
                "E45 incoming asymptote and energy disagree")
    from ..research_e38.evidence import tangent

    eligible = radial < 0 and energy > 0 and eccentricity > 1 and vinf is not None and tangent(trial["controls_hex"]) < 0
    require(bundle["archived_observations"][role]["eligible"] is True and eligible,
            "E45 original saved-right eligibility differs")
    residual = seam(sample["vehicle"], right["end"])
    return {"role": role, "eligible": eligible, "common_cutoff7_hex": common,
            "cutoff_reserve_kg": mass-float.fromhex(seed["dry_mass_kg_hex"]),
            "residual": residual, "mass_pass": residual["mass_kg"] <= 1e-6,
            "seam_pass": compare(sample["vehicle"], right["end"])["passed"],
            "radial_m_s": radial, "energy_j_kg": energy, "eccentricity": eccentricity,
            "incoming_vinf_m_s": None if vinf is None else list(vinf),
            "ephemeris_words_match": True, "source_compatibility_sha256": digest(compatibility),
            "physical_validation": False, "target_closure": False}


def audit_arc(arc: CaseData, segment: CaseData, base: CaseData, profile: str,
              previous: CaseData | None, origins: dict[int, list[str]], *,
              admitted_plan: CaseData | None = None) -> None:
    """Reconstruct guards, settings, origin lifecycle, raw carry and mass."""
    if admitted_plan is None:
        validate_segment(segment)
    else:
        validate_trial_segment(segment, admitted_plan)
    seed, index = base["seed"], segment["index"]
    entry = ([*seed["initial_state_si_hex"], seed["initial_mass_kg_hex"]]
             if previous is None else previous["end"])
    require(type(arc) is dict and arc["segment"] == segment and arc["name"] == segment["name"]
            and type(arc["attempted"]) is bool and type(arc["complete"]) is bool
            and arc["entry"] == entry and encode(arc["settings"]) == encode(profile_settings(profile, coast=index != 0)),
            "E45 arc scope/settings/entry differs")
    at, end = (float.fromhex(segment[key]) for key in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex"))
    history = arc["history"]
    require(type(history) is list and type(arc["checks"]) is int and arc["checks"] >= len(history),
            "E45 history/guard count differs")
    radii = {s["body"]: s["guard_radius_m"] for s in base["manifest"]["forces"]["collision"]["surfaces"]}
    dry = float.fromhex(seed["dry_mass_kg_hex"])
    samples = [*history, *arc["termination_samples"]]
    if arc["last_admissible"] is not None:
        samples.append(arc["last_admissible"])
    require(all(at <= float.fromhex(s["epoch"]) <= end and verify._sample(s, radii, dry) is None for s in samples),
            "E45 admitted scientific guard sample differs")
    require(all(s["kind"] == "history" for s in history)
            and [float.fromhex(s["epoch"]) for s in history] == sorted(float.fromhex(s["epoch"]) for s in history),
            "E45 native history order differs")
    rejected = arc["first_rejected"]
    if rejected is not None:
        require(not arc["complete"] and at <= float.fromhex(rejected["epoch"]) <= end
                and verify._sample(rejected, radii, dry) == rejected["reason"], "E45 first physical refusal differs")
    if not arc["complete"]:
        require(arc["end"] is None and arc["local_end_si_hex"] is None, "E45 incomplete arc fabricates endpoint")
        return
    require(arc["attempted"] and len(arc["origin"]) == 1 and bool(history), "E45 completion is unattested")
    expected_epochs = [{"actual": segment[key], "scheduled": segment[key]}
                       for key in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
    require(arc["native_epochs"] == expected_epochs and history[0]["epoch"] == segment["start_epoch_tdb_s_hex"]
            and history[-1]["epoch"] == segment["end_epoch_tdb_s_hex"]
            and history[0]["vehicle"] == entry and history[-1]["vehicle"] == arc["end"]
            and arc["last_admissible"] == history[-1], "E45 original epoch/row boundary differs")
    slot = segment["origin_slot"]
    install = previous is None or previous["segment"]["origin_slot"] != slot
    if install:
        require(slot not in origins, "E45 logical origin installed twice")
        origins[slot] = entry[:3]
    center = origins[slot]
    zero = 0.0.hex()
    local = [zero]*3+entry[3:] if install else previous["local_end_si_hex"]
    origin, = arc["origin"]
    require(arc["local_entry_si_hex"] == local and origin["initial_local_state_si_hex"] == local
            and origin["terminal_local_state_si_hex"] == arc["local_end_si_hex"]
            and origin["origin_position_m_hex"] == center
            and origin["origin_name"] == f"AriadnaResearchOrigin{slot}"
            and origin["arc"] == ("departure-burn" if index == 0 else "coast")
            and origin["initial_epoch_tdb_s_hex"] == segment["start_epoch_tdb_s_hex"]
            and origin["terminal_epoch_tdb_s_hex"] == segment["end_epoch_tdb_s_hex"],
            "E45 raw local7/original origin carry differs")
    for key, ssb in (("local_entry_si_hex", entry), ("local_end_si_hex", arc["end"])):
        local_values, center_values = decode(arc[key], 7), decode(center, 3)
        require(words(tuple(a+b for a, b in zip(local_values[:3], center_values, strict=True))+local_values[3:]) == ssb,
                "E45 exact SSB add-back differs")
    if index:
        require(all(s["vehicle"][-1] == entry[-1] for s in history)
                and arc["end"][-1] == arc["local_end_si_hex"][-1] == entry[-1], "E45 constant coast mass differs")
        binding = {"name": f"AriadnaResearchOrigin{slot}", "index": slot,
                   "origin_position_m_hex": center, "frame_origin": "SSB", "frame_orientation": "J2000",
                   "constant_state_si_hex": center+[zero]*3,
                   "lineage": "captured-at-installation-before-native-dispatch",
                   "body_identity_checked": True, "ephemeris_identity_checked": True}
        require(arc["origin_action"] == ("install" if install else "reuse")
                and encode(arc["origin_binding"]) == encode(binding), "E45 origin installation/reuse provenance differs")
    else:
        rate = float.fromhex(seed["thrust_n_hex"])/(9.80665*float.fromhex(seed["isp_s_hex"]))
        used = rate*(end-at)
        require(abs(float.fromhex(entry[-1])-float.fromhex(arc["end"][-1])-used) <= max(1e-8, 1e-11*used)
                and arc["origin_action"] == "burn" and arc["origin_binding"] is None, "E45 powered mass law differs")
    handoff = arc["native_handoff"]
    require(set(handoff) == {"previous_end", "current_first", "current_end", "equal", "components_equal"},
            "E45 native handoff keys differ")
    first, last = (_snapshot(handoff[k], k) for k in ("current_first", "current_end"))
    require(first.total == float.fromhex(segment["start_epoch_tdb_s_hex"])
            and last.total == float.fromhex(segment["end_epoch_tdb_s_hex"]), "E45 handoff constructor differs")
    if previous is None:
        require(handoff["previous_end"] is None and handoff["equal"] is None and handoff["components_equal"] is None,
                "E45 fabricated initial native handoff")
    else:
        require(handoff["previous_end"] == previous["native_handoff"]["current_end"] == handoff["current_first"]
                and _scalar(handoff["equal"], "E45 native equality") is True and handoff["components_equal"] is True,
                "E45 exact cross-native handoff differs")


def _file(root: Path, relative: str, pin: str) -> Path:
    path = inputs.safe_file(root, relative)
    require(file_sha256(path) == pin, "E45 immutable publication digest differs")
    return path


def _arc(path: Path) -> CaseData:
    raw = gzip.decompress(path.read_bytes())
    import json

    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw, "E45 noncanonical raw arc")
    return value


def audit_endpoint(record: CaseData, *, segment: CaseData, expected_scope: CaseData,
                   expected_identity: CaseData, expected_history: list[CaseData],
                   expected_epoch_witness: CaseData,
                   bridge_qualification: CaseData,
                   admitted_plan: CaseData | None = None) -> CaseData:
    """Pure E45 source-domain proof after the authoritative original end gate."""
    report: CaseData = {"schema": "ariadna-e45-endpoint-audit-v1", "artifact_valid": False,
        "capture_complete": False, "qualified_for_next_dispatch": False,
        "terminal_audit": None, "domain": None, "direct_internal_observation": False,
        "epoch_gate_passed": None, "domain_valid": False, "source_sequence_consistent": None,
        "conditional_internal_attribution": False, "first_error": None, "classification": "invalid-endpoint",
        "errors": []}
    try:
        chosen = (validate_segment(segment) if admitted_plan is None
                  else validate_trial_segment(segment, admitted_plan))
        method = METHOD_ID if admitted_plan is None else CONTINUATION_METHOD_ID
        profile = expected_scope["metadata"]["profile"]
        require(profile in PROFILE_IDS and expected_scope["arc"] == chosen["name"]
                and type(expected_scope["arc_ordinal"]) is int and expected_scope["arc_ordinal"] == chosen["index"]
                and expected_scope["boundary"] == "end"
                and encode(expected_scope["metadata"]) == encode(metadata(chosen, profile, method_id=method))
                and expected_epoch_witness["ordinal"] == 3*chosen["index"]+2,
                "E45 endpoint scope/ordinal differs")
        terminal = audit_terminal(record, expected_scope=expected_scope, expected_identity=expected_identity,
            expected_history=expected_history, expected_epoch_witness=expected_epoch_witness,
            bridge_qualification=bridge_qualification)
        report.update(terminal_audit=terminal, first_error=terminal["first_error"],
                      epoch_gate_passed=terminal["epoch_gate_passed"],
                      source_sequence_consistent=terminal["source_sequence_consistent"],
                      conditional_internal_attribution=terminal["conditional_internal_attribution"])
        require(terminal["artifact_valid"] is True, "E45 invalid original/terminal custody")
        report["artifact_valid"] = True
        if terminal["capture_complete"] is not True:
            report["classification"] = "capture-incomplete"
            return report
        for side in ("before", "after"):
            require(encode(record["settings"][side]["constructor"]["settings"])
                    == encode(profile_settings(profile, coast=chosen["index"] != 0)),
                    "E45 actual constructor words differ")
        require(record["saved"]["ordered_local_rows"][0]["epoch_tdb_s_hex"] == chosen["start_epoch_tdb_s_hex"]
                and bool(expected_history) and expected_history[0]["epoch"] == chosen["start_epoch_tdb_s_hex"]
                and expected_history[0]["vehicle"] == expected_scope["incoming"],
                "E45 first saved row differs from admitted entry")
        if chosen["endpoint_kind"] == "original-burn":
            domain = {"artifact_valid": True, "domain_valid": True, "reason": "original-burn-no-hour-lemma"}
        else:
            domain = source_domain(chosen["target_native"], record["saved"]["predecessor"]["native"],
                                   endpoint_kind=chosen["endpoint_kind"])
            require(domain["artifact_valid"] is True, "E45 malformed predecessor source domain")
            model = terminal["witnesses"]["source_sequence"]
            require(all(encode(model[key]) == encode(domain["model"][key]) for key in (
                "internal_difference", "scalar_step_hex", "step_time", "inplace_result", "saved_after_copy")),
                "E45 source model and domain reconstruction differ")
        good = (domain["domain_valid"] is True and terminal["epoch_gate_passed"] is True
                and terminal["source_sequence_consistent"] is True
                and terminal["conditional_internal_attribution"] is True
                and terminal["history_bound"] is True and terminal["epoch_witness_bound"] is True)
        report.update(capture_complete=True, domain=domain, domain_valid=domain["domain_valid"],
                      qualified_for_next_dispatch=good,
                      classification="qualified-endpoint" if good else "original-epoch-refused"
                      if terminal["epoch_gate_passed"] is not True else "domain-refused"
                      if domain["domain_valid"] is not True else "unqualified-endpoint")
    except (KeyError, TypeError, ValueError, OverflowError) as fault:
        report["artifact_valid"] = False
        error = {"type": type(fault).__name__, "message": str(fault)}
        report["errors"].append(error)
        if report["first_error"] is None:
            report["first_error"] = error
    return report


def endpoint(root: Path, view: CaseData, arc: CaseData, segment: CaseData,
             invocation: CaseData, bridge: CaseData, *, admitted_plan: CaseData | None = None,
             ) -> tuple[CaseData, set[str], list[CaseData]]:
    """Audit only this ordinal's sealed receipts; no global ledger search."""
    if admitted_plan is None:
        validate_segment(segment)
        method = METHOD_ID
    else:
        validate_trial_segment(segment, admitted_plan)
        method = CONTINUATION_METHOD_ID
    if admitted_plan is not None:
        require(invocation.get("method_id") == method, "endpoint invocation method differs")
    index = segment["index"]
    require(set(view) == {"arc_ordinal", "checks", "terminal"} and type(view["arc_ordinal"]) is int
            and view["arc_ordinal"] == index and set(view["terminal"]) == {"capsules"},
            "E45 bounded capture view differs")
    checks, names = [], set()
    by_offset: dict[int, CaseData] = {}
    unavailable: list[CaseData] = []
    origin = arc["origin"][0]["origin_position_m_hex"] if arc["origin"] else arc["entry"][:3]
    require(type(view["checks"]) is list and len(view["checks"]) <= 3, "E45 check count differs")
    capture_complete = True
    for offset, receipt in enumerate(view["checks"]):
        ordinal = 3*index+offset
        require(set(receipt) == {"ordinal", "path", "sha256", "verdict", "capture_status"}
                and type(receipt["ordinal"]) is int and receipt["ordinal"] == ordinal
                and receipt["path"] == f"epoch-check-{ordinal:08d}.json", "E45 check ordinal/path differs")
        if receipt["sha256"] is None:
            capture_complete = False
            require(offset == len(view["checks"])-1 and receipt["capture_status"] == "incomplete",
                    "E45 work after failed original publication")
            target = root/"epoch-capture"/receipt["path"]
            require(not (root/"epoch-capture").is_symlink() and not target.is_symlink(), "E45 linked failed publication")
            if target.exists():
                require(target.is_file() or target.is_dir(), "E45 unsafe failed-publication object")
                names.add(receipt["path"])
            unavailable.append({"path": receipt["path"], "trusted": False, "reason": "original-publication-unavailable"})
            continue
        path = _file(root/"epoch-capture", receipt["path"], receipt["sha256"])
        raw = read(path)
        kind, bound = (("native-start", "start"), ("exact-receipt", "start"), ("exact-receipt", "end"))[offset]
        verdict = audit_capture(raw, expected_scope=scope(segment, invocation["profile"], arc, origin, bound, method_id=method),
                                expected_identity=invocation)
        require(raw["kind"] == kind and raw["ordinal"] == ordinal and verdict["artifact_valid"] is True
                and receipt["verdict"] == raw["verdict"] and receipt["capture_status"] == raw["capture"]["status"],
                "E45 invalid original native epoch witness")
        capture_complete &= raw["capture"]["status"] == "complete"
        require(not checks or checks[-1]["verdict"] == "passed", "E45 check after first original refusal")
        checks.append(raw)
        by_offset[offset] = raw
        names.add(receipt["path"])
    capsules = view["terminal"]["capsules"]
    require(type(capsules) is list and len(capsules) <= 1, "E45 capsule count differs")
    terminal, domain = None, None
    for receipt in capsules:
        require(set(receipt) == {"ordinal", "path", "sha256", "capture_status", "epoch_ordinal"}
                and type(receipt["ordinal"]) is int and receipt["ordinal"] == index
                and receipt["path"] == f"terminal-capsule-{index:08d}.json"
                and receipt["epoch_ordinal"] == 3*index+2 and len(view["checks"]) == 3, "E45 terminal receipt binding differs")
        if receipt["sha256"] is None:
            capture_complete = False
            require(receipt["capture_status"] == "incomplete", "E45 null terminal pin claims complete capture")
            target = root/"epoch-capture"/receipt["path"]
            require(not target.is_symlink(), "E45 linked failed terminal publication")
            if target.exists():
                require(target.is_file() or target.is_dir(), "E45 unsafe failed terminal object")
                names.add(receipt["path"])
            unavailable.append({"path": receipt["path"], "trusted": False, "reason": "terminal-publication-unavailable"})
            continue
        raw = read(_file(root/"epoch-capture", receipt["path"], receipt["sha256"]))
        if 2 not in by_offset:
            require(raw["identity"] == invocation and raw["scope"] == scope(segment, invocation["profile"], arc, origin, "end", method_id=method)
                    and raw["ordinal"] == index and raw["capture"]["status"] == receipt["capture_status"] == "incomplete"
                    and raw["epoch_witness"]["ordinal"] == 3*index+2 and raw["epoch_witness"]["sha256"] is None,
                    "E45 missing original witness cannot support a complete terminal claim")
            capture_complete = False
            names.add(receipt["path"])
            unavailable.append({"path": receipt["path"], "trusted": False, "reason": "original-end-witness-unavailable"})
            continue
        terminal_report = audit_endpoint(raw, segment=segment,
            expected_scope=scope(segment, invocation["profile"], arc, origin, "end", method_id=method),
            expected_identity=invocation, expected_history=arc["history"], expected_epoch_witness=by_offset[2],
            bridge_qualification=bridge, admitted_plan=admitted_plan)
        require(terminal_report["artifact_valid"] is True
                and receipt["capture_status"] == raw["capture"]["status"], "E45 invalid terminal custody")
        terminal, domain = terminal_report["terminal_audit"], terminal_report["domain"]
        capture_complete &= terminal_report["capture_complete"] is True
        names.add(receipt["path"])
        if arc["complete"] and raw["capture"]["status"] == "complete":
            require(encode(arc["native_handoff"]["current_end"]) == encode(checks[-1]["operands"]["actual"])
                    == encode(raw["saved"]["terminal"]["native"]), "E45 actual endpoint is not sealed original operand")
    accepted_checks = len(checks) == 3 and all(c["verdict"] == "passed" and c["capture"]["status"] == "complete" for c in checks)
    if arc["complete"]:
        require(accepted_checks and len(capsules) == 1, "E45 complete arc lacks original accepted gates/capsule")
        require(encode(arc["native_handoff"]["current_first"]) == encode(checks[0]["operands"]["actual"])
                == encode(checks[1]["operands"]["actual"]), "E45 actual start differs from original operands")
    good = bool(terminal is not None and domain is not None and capture_complete and accepted_checks
                and domain["domain_valid"] is True and terminal["source_sequence_consistent"] is True
                and terminal["conditional_internal_attribution"] is True
                and terminal["history_bound"] is True and terminal["epoch_witness_bound"] is True)
    return {"schema": "ariadna-e45-endpoint-audit-v1", "artifact_valid": all(r["sha256"] is not None for r in view["checks"]+capsules),
            "capture_complete": capture_complete, "qualified_for_next_dispatch": good,
            "terminal_audit": terminal, "domain": domain, "direct_internal_observation": False,
            "unavailable_publications": unavailable}, names, checks


def decision(root: Path, view: CaseData, arc: CaseData, segment: CaseData, invocation: CaseData,
             bridge: CaseData, bundle: CaseData, base: CaseData, t2: CaseData | None,
             t2_burn_mass: str, *, proof: CaseData | None = None) -> CaseData:
    if proof is None:
        proof, _, _ = endpoint(root, view, arc, segment, invocation, bridge)
    role = "T2" if invocation["profile"] == PROFILE_IDS[0] else "T3"
    prefix = (scientific_prefix(arc) == scientific_prefix(bundle["archived_burns"][role])) if segment["index"] == 0 else None
    paired = None if t2 is None else compare(arc["end"], t2["end"])
    reference = None
    if segment["index"] in (24, len(bundle["plan"]["segments"])-1):
        field = "day_end7_hex" if segment["index"] == 24 else "ignition_end7_hex"
        reference = compare(arc["end"], bundle["references"][role][field])
    oracle = None
    if segment["index"] == len(bundle["plan"]["segments"])-1:
        oracle = reverse_oracle(arc["history"][-1], t2_burn_mass, role, base, bundle, invocation["source_compatibility"])
    good = (proof["qualified_for_next_dispatch"] is True and prefix is not False
            and (paired is None or paired["passed"] is True)
            and (reference is None or reference["passed"] is True)
            and (oracle is None or oracle["eligible"] is True and oracle["mass_pass"] is True))
    return {"index": segment["index"], "proof": proof, "prefix_match": prefix,
            "comparison": paired, "archived_reference_comparison": reference,
            "reverse_oracle": oracle, "accepted": good}


def audit_budget(row: CaseData, base: CaseData, plan: CaseData,
                 attempted: int, accepted: int, records: int) -> None:
    """Independently reconstruct compact plan-bound attempt accounting."""
    value = row["budget"]
    require(type(value) is dict and set(value) == {"schema", "candidate_id", "profile", "plan_sha256",
        "control_attempts", "propagation_evaluations", "native_arc_propagations", "accepted_segments",
        "pending_index", "pending_dispatched", "stopped", "complete"}, "E45 budget receipt fields differ")
    require(value["schema"] == "ariadna-e45-plan-budget-v1" and value["candidate_id"] == base["seed"]["candidate_id"]
            and value["profile"] == row["profile"] and value["plan_sha256"] == digest(plan),
            "E45 budget candidate/profile/plan binding differs")
    for key in ("control_attempts", "propagation_evaluations", "native_arc_propagations", "accepted_segments"):
        require(type(value[key]) is int and value[key] >= 0, "E45 budget count type differs")
    for key in ("pending_dispatched", "stopped", "complete"):
        require(type(value[key]) is bool, "E45 budget flag type differs")
    done = value["accepted_segments"]
    require(value["control_attempts"] == 1 and value["propagation_evaluations"] == int(attempted > 0)
            and value["native_arc_propagations"] == attempted and 0 <= done <= accepted
            and accepted-done <= 1 and done <= attempted <= done+1 <= len(plan["segments"])+1,
            "E45 budget monotonic control/evaluation/attempt counts differ")
    pending = value["pending_index"]
    require((pending is None and not value["pending_dispatched"] and done == attempted)
            or type(pending) is int and pending == done < len(plan["segments"])
            and value["pending_dispatched"] is (attempted == done+1), "E45 budget pending attempt differs")
    require(records in (attempted, attempted+1) and value["stopped"] is (row["status"] != "complete")
            and value["complete"] is (done == len(plan["segments"]) and not value["stopped"]),
            "E45 budget stop/completion overclaim")


def audit_profile(root: Path, bundle: CaseData, base: CaseData, invocation: CaseData,
                  bridge: CaseData, reference: list[CaseData] | None, *,
                  decision_policy: Callable[..., CaseData] | None = None,
                  admitted_plan: CaseData | None = None) -> CaseData:
    """One numeric-ordinal pass; retain one raw arc and compact carry only."""
    require((decision_policy is None) is (admitted_plan is None),
            "dynamic audit needs both admitted plan and decision policy")
    if admitted_plan is not None:
        require(encode(bundle["plan"]) == encode(admitted_plan)
                and invocation["method_id"] == CONTINUATION_METHOD_ID,
                "dynamic profile audit plan/method differs")
    choose = decision if decision_policy is None else decision_policy
    result, manifest, capture = (read(root/name) for name in ("result.json", "index.json", "capture.json"))
    require(read(root/"base.json") == base and result["profile"] == invocation["profile"]
            and capture["identity"] == invocation, "E45 profile context differs")
    require(set(manifest) == {"schema", "entries"}
            and manifest["schema"] == "ariadna-e45-sealed-index-v1" and type(manifest["entries"]) is list,
            "E45 sealed index missing")
    entries, plan = manifest["entries"], bundle["plan"]["segments"]
    require(len(entries) == result["arc_records"] <= len(plan), "E45 raw/index count differs")
    previous, burn, burn_mass = None, None, None
    names: set[str] = set()
    origins: dict[int, list[str]] = {}
    accepted = attempted = checks_count = capsules_count = 0
    first_failure, all_complete, artifact_valid = None, True, True
    decisions = 0
    missing_original: dict[int, CaseData] = {}
    for index, item in enumerate(entries):
        require(set(item) == {"index", "path", "sha256", "endpoint"}
                and type(item["index"]) is int and item["index"] == index
                and item["path"] == f"indices/segment-{index:08d}.json", "E45 numeric index order/path differs")
        entry = read(_file(root, item["path"], item["sha256"]))
        require(set(entry) == {"schema", "index", "arc", "capture", "endpoint", "decision"}
                and set(entry["arc"]) == {"path", "sha256"}
                and entry["schema"] == "ariadna-e45-sealed-arc-v1"
                and type(entry["index"]) is int and entry["index"] == index
                and entry["arc"]["path"] == f"flight/arc-{index:08d}.json.gz", "E45 sealed arc scope differs")
        arc = _arc(_file(root, entry["arc"]["path"], entry["arc"]["sha256"]))
        require(previous is None or previous["complete"] and accepted == index, "E45 dispatch after first refusal")
        audit_arc(arc, plan[index], base, invocation["profile"], previous, origins, admitted_plan=admitted_plan)
        require(encode(entry["endpoint"]) == encode(item["endpoint"]) == encode(compact(arc)), "E45 compact endpoint differs from raw")
        attempted += int(arc["attempted"])
        if index == 0:
            burn, burn_mass = arc, arc["end"][-1] if arc["complete"] else None
        proof, reached, checks = endpoint(root, entry["capture"], arc, plan[index], invocation, bridge, admitted_plan=admitted_plan)
        require(not names & reached, "E45 receipt alias across ordinals")
        names.update(reached)
        checks_count += len(entry["capture"]["checks"])
        missing_original.update({r["ordinal"]: r for r in entry["capture"]["checks"] if r["sha256"] is None})
        capsules_count += len(entry["capture"]["terminal"]["capsules"])
        artifact_valid &= proof["artifact_valid"]
        all_complete &= proof["capture_complete"]
        for check in checks:
            if check["verdict"] != "passed":
                require(first_failure is None, "E45 multiple original epoch refusals")
                first_failure = {k: check[k] for k in ("ordinal", "kind", "verdict", "original_error")}
        chosen = entry["decision"]
        if chosen is not None:
            require(arc["complete"] and burn_mass is not None, "E45 decision without complete endpoint")
            other = None if reference is None else reference[index]["endpoint"]
            mass = burn_mass if reference is None else reference[0]["endpoint"]["end"][-1]
            rebuilt = choose(root, entry["capture"], arc, plan[index], invocation, bridge, bundle, base, other, mass, proof=proof)
            require(encode(chosen) == encode(rebuilt), "E45 endpoint proof/comparison/oracle decision differs")
            if decision_policy is not None:
                require(chosen["accepted"] is not True or proof["qualified_for_next_dispatch"] is True
                        and (other is None or compare(arc["end"], other["end"])["passed"] is True),
                        "continuation policy bypasses native/domain/profile gate")
            decisions += 1
            accepted += int(chosen["accepted"])
        require(chosen is not None and chosen["accepted"] is True or index == len(entries)-1,
                "E45 later arc without accepted decision")
        previous = compact(arc)
    require({p.name for p in (root/"epoch-capture").iterdir()} == names, "E45 missing/extra epoch receipt file")
    require({p.name for p in (root/"indices").iterdir()} == {f"segment-{i:08d}.json" for i in range(len(entries))},
            "E45 missing/extra sealed index file")
    if first_failure is None and capture["first_failure"] is not None:
        claimed = capture["first_failure"]
        require(capture["capture_errors"] and type(claimed) is dict
                and set(claimed) == {"ordinal", "kind", "verdict", "original_error"}
                and type(claimed["ordinal"]) is int and claimed["ordinal"] in missing_original
                and claimed["verdict"] == missing_original[claimed["ordinal"]]["verdict"] != "passed",
                "E45 unavailable first original error is not an explained missing publication")
        first_failure = claimed
        artifact_valid = False
    require(capture["checks_count"] == checks_count and capture["terminal"]["capsules_count"] == capsules_count
            and capture["first_failure"] == first_failure, "E45 compact capture accounting/first failure differs")
    incomplete = (not all_complete or bool(capture["capture_errors"]) or bool(capture["terminal"]["capture_errors"])
                  or bool(capture["terminal"]["pending"]) or bool(result["secondary_errors"]))
    require(capture["status"] == ("capture-incomplete" if capture["capture_errors"]
                                  else "captured" if first_failure else "armed"),
            "E45 original epoch capture disposition differs")
    require(capture["terminal"]["status"] == ("capture-incomplete"
            if capture["terminal"]["capture_errors"] or capture["terminal"]["pending"]
            else "complete" if capsules_count else "armed"), "E45 terminal capture disposition differs")
    pending = capture["terminal"]["pending"]
    require(type(pending) is list and all(type(i) is int and 0 <= i < len(entries) for i in pending)
            and pending == sorted(set(pending)), "E45 terminal pending ordinal differs")
    row, first_error = result["row"], result["first_error"]
    require(type(result["secondary_errors"]) is list and all(type(e) is dict and set(e) == {"stage", "type", "message"}
            and all(type(e[k]) is str for k in e) for e in result["secondary_errors"]), "E45 secondary error ledger differs")
    if row is not None and row["error"] is not None:
        require(first_error == {key: row["error"][key] for key in ("type", "message")},
                "E45 returned original failure was replaced by later publication error")
    if row is None:
        require(type(first_error) is dict and set(first_error) == {"type", "message"}
                and result["attempted_arcs_status"] == "retained-lower-bound"
                and result["attempted_arcs"] == attempted, "E45 missing evaluator result lacks honest first error/count")
    else:
        require((read(root/"profile.json") == row if (root/"profile.json").exists() else first_error is not None)
                and row["profile"] == invocation["profile"] and row["arc_records"] == len(entries)
                and type(row["attempted_arcs"]) is int and row["attempted_arcs"] == attempted
                and result["attempted_arcs_status"] == "returned-evaluator"
                and (row["error"] is None) == (row["status"] == "complete"), "E45 evaluator summary differs")
        audit_budget(row, base, bundle["plan"], attempted, accepted, len(entries))
        if burn is not None:
            original = row
            if len(entries) > 1:
                original = row | {"status": "complete", "error": None,
                                  "capture": row["capture"] | {"first_error": None}}
            verify._capture(original, [burn], {"seed": base["seed"], "saved": bundle["trial"]}, root/"flight/tnw-refusal.json")
        if row["error"] is not None:
            error = row["capture"]["first_error"]
            require(error["causes"][0] == {k: row["error"][k] for k in ("type", "message")}
                    and error["arc"] == row["error"]["stage"] == entries[-1]["endpoint"]["name"]
                    and error["profile"] == invocation["profile"], "E45 evaluator original first error lost")
    if first_failure is not None:
        fault = first_failure["original_error"]
        saved = first_error if row is None else row["error"]
        require(saved is not None and fault is not None and (saved["message"] == fault["message"] or row is not None
                and any(c["message"] == fault["message"] for c in row["capture"]["first_error"]["causes"])),
                "E45 original epoch error lost from primary failure")
    complete = first_error is None and row is not None and row["status"] == "complete" and accepted == len(plan) == len(entries)
    require(result["complete"] is complete and result["accepted_endpoints"] == accepted
            and result["retained_attempted_arcs"] == attempted and result["attempted_arcs"] == attempted
            and result["target_closure"] is False and result["physical_validation"] is False,
            "E45 profile outcome/count overclaim")
    require(complete or first_error is not None or row is not None and row["error"] is not None,
            "E45 incomplete prefix lacks explained first failure")
    expected_flight = {f"arc-{i:08d}.json.gz" for i in range(len(entries))}
    if row is not None and row["capture"]["status"] == "captured":
        expected_flight.add("tnw-refusal.json")
    require({p.name for p in (root/"flight").iterdir()} == expected_flight,
            "E45 unaccounted flight files")
    require({p.name for p in root.iterdir()} == {"base.json", "flight", "epoch-capture", "indices", "index.json", "capture.json", "result.json"}
            | ({"profile.json"} if (root/"profile.json").exists() else set()), "E45 unaccounted profile files")
    return {"artifact_valid": artifact_valid, "capture_complete": not incomplete, "complete": complete,
            "accepted_endpoints": accepted, "attempted_arcs": attempted,
            "attempted_arcs_status": result["attempted_arcs_status"],
            "first_error": first_error,
            "original_epoch_checks": checks_count, "terminal_capsules": capsules_count,
            "direct_internal_observation": False, "target_closure": False, "physical_validation": False}


def audit_records(root: Path, bundle: CaseData, base: CaseData, request: CaseData,
                  bridge: CaseData) -> CaseData:
    """Single-pass cold audit, with compact T2 reference and no native work."""
    admit(base, bundle, request["source_compatibility"])
    result = read(root/"result.json")
    require(type(result["profiles"]) is list and 1 <= len(result["profiles"]) <= 2, "E45 unknown profile scope")
    reports, reference = [], None
    for index, profile_result in enumerate(result["profiles"]):
        require(index == 0 or reports[-1]["complete"], "E45 T3 follows incomplete T2")
        folder = root/("T2", "T3")[index]
        require(read(folder/"result.json") == profile_result, "E45 duplicated profile result differs")
        report = audit_profile(folder, bundle, base, identity(request, base, bundle, PROFILE_IDS[index]), bridge, reference)
        reports.append(report)
        if index == 0:
            reference = read(folder/"index.json")["entries"]
    complete = len(reports) == 2 and all(r["complete"] for r in reports)
    status = "returned-evaluators" if all(r["attempted_arcs_status"] == "returned-evaluator" for r in reports) else "includes-retained-lower-bound"
    require(result["complete"] is complete and result["attempted_arcs"] == sum(r["attempted_arcs"] for r in reports)
            and result["attempted_arcs_status"] == status and result["physical_validation"] is False
            and result["target_closure"] is False and result["ephemeris_query_count"] is None
            and result["ephemeris_query_count_status"] == "unavailable"
            and result["first_error"] == next((r["first_error"] for r in reports if r["first_error"] is not None), None),
            "E45 campaign accounting/claims differ")
    return {"schema": "ariadna-e45-ignition-audit-v1", "artifact_valid": all(r["artifact_valid"] for r in reports),
            "capture_complete": all(r["capture_complete"] for r in reports), "complete": complete,
            "outcome": "ignition-baseline-confirmed" if complete else "ignition-baseline-refused-or-incomplete",
            "profiles": reports, "attempted_arcs": result["attempted_arcs"], "attempted_arcs_status": status,
            "direct_internal_observation": False, "target_closure": False, "physical_validation": False}


def audit_trial_profile(
    root: Path, bundle: CaseData, base: CaseData, invocation: CaseData,
    bridge: CaseData, reference: list[CaseData] | None, *,
    decision_policy: Callable[..., CaseData],
) -> CaseData:
    """Cold-replay a trial's native/physical ledger with its declared endpoint policy.

    This is forward-half verification, not source compatibility admission,
    reverse-branch lineage or terminal mission closure. The campaign owns those
    independently checked boundaries.
    """
    admitted = validate_trial_plan(bundle["plan"])
    return audit_profile(root, bundle, base, invocation, bridge, reference,
                         decision_policy=decision_policy, admitted_plan=admitted)
