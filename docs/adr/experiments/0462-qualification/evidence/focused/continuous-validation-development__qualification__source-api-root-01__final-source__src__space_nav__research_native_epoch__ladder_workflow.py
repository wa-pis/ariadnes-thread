"""E44 fixed checkpoint collection and independent saved-only custody audit.

All states are SI/SSB/J2000, epochs TDB seconds since J2000.  Exact native
identity, numerical agreement and physical validity are separate outcomes.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import ExitStack
import gzip
import math
from pathlib import Path
from typing import Protocol

from . import inputs, workflow
from .audit import audit_capture
from .capture import CaptureSession
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e33 import native
from ..research_e33.admission import ArchiveAdmission
from ..research_e36.trial import CaseData, decode, digest, words
from ..research_e37 import flight, verify
from ..research_e37.inputs import PROFILES, read, require
from ..research_e38.__main__ import write
from ..research_e38.evidence import verify_context
from ..research_precision_profiles import get_profile

METHOD = "exact-hour-checkpoint-coast-v1"


class Boundary(Protocol):
    """Inject data/evaluation while retaining the actual entry and audit path."""

    def saved(self, repo: Path) -> CaseData: ...
    def inputs(self, repo: Path) -> CaseData: ...
    def archive(self, repo: Path) -> ArchiveAdmission: ...
    def git(self, repo: Path, *args: str) -> bytes: ...
    def prepare(self, manifest: CaseData, archive: ArchiveAdmission,
                bundle: CaseData) -> tuple[native.NativeSetup, CaseData]: ...
    def evaluate(self, setup: native.NativeSetup, saved: CaseData, profile: str,
                 directory: Path, retain: Callable[[int, CaseData], None], *,
                 prefix_check: Callable[[CaseData], None] | None,
                 endpoint_check: Callable[[int, CaseData], None],
                 cancelled: Callable[[], None]) -> CaseData: ...


class NativeBoundary:
    """The existing authenticated preparation is the sole ephemeris boundary."""

    inputs = staticmethod(native.qualification_inputs)
    archive = staticmethod(workflow.NativeBoundary.archive)
    git = staticmethod(workflow.NativeBoundary.git)
    prepare = staticmethod(workflow.NativeBoundary.prepare)

    @staticmethod
    def saved(repo: Path) -> CaseData:
        from .ladder_contract import admit_static

        bundle = admit_static(repo)
        path = repo / "docs/adr/experiments/0450-checkpoint-controlled-inputs-v3.json"
        pin = "84688bee159fc9ba83f6850a92559a421bcc17302e9842a6bc9b342588fd0d67"
        require(file_sha256(path) == pin, "E44 frozen native control inputs changed")
        data = read(path)
        old = bundle["prior_E43_qualification"]["terminal_installed_sha256"]
        selected = bundle["installed_source_binary_sha256"]
        require(all(old.get(key, value) == value for key, value in selected.items()),
                "E44 native control installed authorities disagree")
        dependencies = data["installed_dependency_sha256"]
        require(type(dependencies) is dict and len(dependencies) == 8
                and all((old | selected).get(key, value) == value for key, value in dependencies.items()),
                "E44 manufactured dependency source authorities disagree")
        installed = old | selected | dependencies
        for name, expected in installed.items():
            target = inputs.safe_file(Path(bundle["design"]["installed_prefix"]), name)
            require(file_sha256(target) == expected, "E44 controlled native source/binary changed")
        return bundle | {"native_control_inputs": data, "native_control_inputs_sha256": pin,
                         "native_control_installed_sha256": installed}

    @staticmethod
    def evaluate(setup: native.NativeSetup, saved: CaseData, profile: str,
                 directory: Path, retain: Callable[[int, CaseData], None], *,
                 prefix_check: Callable[[CaseData], None] | None,
                 endpoint_check: Callable[[int, CaseData], None],
                 cancelled: Callable[[], None]) -> CaseData:
        return flight.evaluate_checkpoint_ladder(
            setup, saved, profile, directory, retain, prefix_check=prefix_check,
            endpoint_check=endpoint_check, cancelled=cancelled)


def metadata(segment: CaseData, profile: str) -> CaseData:
    """Build the exact scope; logical origin slot is distinct from segment index."""
    return {key: segment[key] for key in (
        "index", "start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex", "logical_arc",
        "coast_ordinal", "origin_slot")} | {"profile": profile, "method_id": METHOD}


def scope(segment: CaseData, profile: str, record: CaseData, origin: list[str],
          boundary: str) -> CaseData:
    return {"arc": segment["name"], "arc_ordinal": segment["index"], "boundary": boundary,
            "incoming": record["entry"], "origin": origin, "metadata": metadata(segment, profile)}


def identity(request: CaseData, base: CaseData, bundle: CaseData, profile: str) -> CaseData:
    return {"stage": "E44.3", "method_id": METHOD, "profile": profile,
            "qualified_head": request["qualified_head"],
            "qualification_sha256": request["qualification_sha256"],
            "plan_sha256": digest(bundle["plan"]), "design_sha256": bundle["design_sha256"],
            "context_sha256": digest(base), "source_sha256": base["manifest"]["sources"],
            "force_resources_sha256": base["seed"]["resources"]["force_resources_sha256"],
            "terminal_bridge_sha256": request["terminal_bridge_sha256"], "clock": bundle["clock"]}


def compare(t2: CaseData, t3: CaseData, segment: CaseData) -> CaseData:
    """Use unchanged inclusive SI agreement gates at an exact common endpoint."""
    require(t2["complete"] is True and t3["complete"] is True
            and t2["segment"] == t3["segment"] == segment
            and t2["native_epochs"] == t3["native_epochs"], "E44 comparison lacks exact coepoch endpoints")
    a, b = decode(t2["end"], 7), decode(t3["end"], 7)
    delta = {"position_m": math.dist(a[:3], b[:3]), "velocity_m_s": math.dist(a[3:6], b[3:6]),
             "mass_kg": abs(a[-1]-b[-1])}
    return {"segment_index": segment["index"], "epoch_tdb_s_hex": segment["end_epoch_tdb_s_hex"],
            **delta, "passed": delta["position_m"] <= 10.0 and delta["velocity_m_s"] <= 0.0001
            and delta["mass_kg"] <= 1e-6}


def endpoint(root: Path, capture: CaseData, record: CaseData, segment: CaseData,
             invocation: CaseData, bridge: CaseData) -> CaseData:
    """Read the already sealed original end witness; never manufacture one."""
    from .ladder_arithmetic import audit_endpoint

    receipts = []
    for receipt in capture["checks"]:
        path = inputs.safe_file(root / "epoch-capture", receipt["path"])
        require(file_sha256(path) == receipt["sha256"], "E44 original epoch witness bytes changed")
        raw = read(path)
        if (raw["kind"] == "exact-receipt" and raw["scope"]["arc_ordinal"] == segment["index"]
                and raw["scope"]["boundary"] == "end"):
            receipts.append(raw)
    require(len(receipts) == 1, "E44 complete endpoint lacks one original sealed end witness")
    epoch, = receipts
    capsules = [v for v in capture["terminal"]["capsules"] if v["ordinal"] == segment["index"]]
    require(len(capsules) == 1, "E44 complete endpoint lacks one terminal capsule")
    capsule, = capsules
    path = inputs.safe_file(root / "epoch-capture", capsule["path"])
    require(file_sha256(path) == capsule["sha256"], "E44 terminal capsule bytes changed")
    origin = record["origin"][0]["origin_position_m_hex"]
    raw = read(path)
    require(encode(record["native_handoff"]["current_end"]) == encode(raw["saved"]["terminal"]["native"])
            == encode(epoch["operands"]["actual"]), "E44 handoff end differs from original native operand")
    return audit_endpoint(raw, segment=segment,
                          expected_scope=scope(segment, invocation["profile"], record, origin, "end"),
                          expected_identity=invocation, expected_history=record["history"],
                          expected_epoch_witness=epoch, bridge_qualification=bridge)


def collect_profile(root: Path, campaign_root: Path, bundle: CaseData, base: CaseData,
                    setup: native.NativeSetup, boundary: Boundary, invocation: CaseData,
                    bridge: CaseData, t2: list[CaseData] | None) -> CaseData:
    """Publish raw arcs before proof/comparison; no later dispatch on a failure."""
    folder, captures, decisions = root / "flight", root / "epoch-capture", root / "decisions"
    for path in (folder, captures, decisions):
        path.mkdir()
    plan, profile = bundle["plan"]["segments"], invocation["profile"]
    records: list[CaseData] = []
    passed: list[CaseData] = []
    first_error = None
    row = None
    logical_origin: list[str] | None = None
    session = CaptureSession(captures, invocation, qualifier=lambda: bundle["clock"], terminal=True)

    def cancelled() -> None:
        if (campaign_root / "cancel.request").exists():
            raise KeyboardInterrupt("E44 cancellation before next native segment")

    with ExitStack() as stack:
        stack.enter_context(session)
        initial = [*base["seed"]["initial_state_si_hex"], base["seed"]["initial_mass_kg_hex"]]

        def bind(index: int, incoming: list[str]) -> None:
            nonlocal logical_origin
            segment = plan[index]
            if index == 1:
                logical_origin = incoming[:3]
            origin = incoming[:3] if index == 0 else logical_origin
            require(origin is not None, "E44 logical coast origin unavailable")
            stack.enter_context(session.bind_arc(segment["name"], incoming=incoming, origin=origin,
                                                metadata=metadata(segment, profile)))

        bind(0, initial)

        def retain(index: int, record: CaseData) -> None:
            require(index == len(records) and record["segment"] == plan[index], "E44 publication scope differs")
            workflow._publish(folder / f"arc-{index}.json.gz", gzip.compress(encode(record), mtime=0))
            records.append(record)

        def checked(index: int, record: CaseData) -> None:
            cancelled()
            proof = endpoint(root, session.evidence(), record, plan[index], invocation, bridge)
            prefix = None if index or t2 is not None else (
                workflow.scientific_prefix(record) == workflow.scientific_prefix(bundle["burn"]))
            comparison = None if t2 is None else compare(t2[index], record, plan[index])
            accepted = proof["qualified_for_next_dispatch"] is True and prefix is not False and (
                comparison is None or comparison["passed"] is True)
            decision = {"index": index, "proof": proof, "prefix_match": prefix,
                        "comparison": comparison, "accepted": accepted}
            write(decisions / f"segment-{index:02d}.json", decision)
            require(accepted, "E44 endpoint proof, prefix or profile comparison refused")
            passed.append(decision)
            cancelled()
            if index + 1 < len(plan):
                bind(index + 1, record["end"])

        try:
            cancelled()
            row = boundary.evaluate(setup, bundle["trial"], profile, folder, retain,
                                    prefix_check=None, endpoint_check=checked, cancelled=cancelled)
            write(root / "profile.json", row)
        except (KeyboardInterrupt, ValueError, RuntimeError, TypeError, OSError, ArithmeticError) as fault:
            first_error = {"type": type(fault).__name__, "message": str(fault)}
    write(root / "capture.json", session.evidence())
    complete = row is not None and row["status"] == "complete" and len(passed) == len(plan)
    result = {"profile": profile, "row": row, "first_error": first_error,
              "arc_records": len(records),
              "retained_attempted_arcs": sum(int(v["attempted"]) for v in records),
              "attempted_arcs": (row["attempted_arcs"] if row is not None else
                                 sum(int(v["attempted"]) for v in records)),
              "attempted_arcs_status": "returned-evaluator" if row is not None else "retained-lower-bound",
              "accepted_endpoints": len(passed), "complete": complete,
              "target_closure": False, "physical_validation": False}
    write(root / "result.json", result)
    return result


def collect(root: Path, bundle: CaseData, base: CaseData, setup: native.NativeSetup,
            boundary: Boundary, request: CaseData, manifest: CaseData, bridge: CaseData,
            archive: ArchiveAdmission) -> None:
    """One T2 and conditional independently prepared T3; never resume a failed arc."""
    results = []
    for ordinal, profile in enumerate(PROFILES):
        if (root / "cancel.request").exists():
            raise KeyboardInterrupt("E44 cancellation before profile preparation")
        if ordinal:
            require(results[-1]["complete"] is True, "E44 T3 cannot follow incomplete T2")
            setup, fresh = boundary.prepare(manifest, archive, bundle)
            verify_context(fresh, bundle["original_base"]["saved"], request["qualification_sha256"])
            require(fresh == base, "E44 fresh T3 scientific context differs")
        role = ("T2", "T3")[ordinal]
        folder = root / role
        folder.mkdir()
        write(folder / "base.json", base)
        reference = None if ordinal == 0 else [inputs.compressed(root / "T2/flight" / f"arc-{i}.json.gz")
                                               for i in range(len(bundle["plan"]["segments"]))]
        result = collect_profile(folder, root, bundle, base, setup, boundary,
                                 identity(request, base, bundle, profile), bridge, reference)
        results.append(result)
        if not result["complete"]:
            break
    write(root / "result.json", {"profiles": results,
          "attempted_arcs": sum(v["attempted_arcs"] for v in results),
          "attempted_arcs_status": ("returned-evaluators" if all(
              v["attempted_arcs_status"] == "returned-evaluator" for v in results) else
              "includes-retained-lower-bound"),
          "complete": len(results) == 2 and all(v["complete"] for v in results),
          "target_closure": False, "physical_validation": False,
          "ephemeris_query_count": None, "ephemeris_query_count_status": "unavailable"})


def audit_arc(arc: CaseData, segment: CaseData, base: CaseData, profile: str,
              previous: CaseData | None, coast_origin: list[str] | None) -> None:
    """Rebuild scientific guards, mass, native/local carry and origin custody."""
    from .audit import _scalar, _snapshot

    seed = base["seed"]
    entry = ([*seed["initial_state_si_hex"], seed["initial_mass_kg_hex"]]
             if previous is None else previous["end"])
    require(type(arc) is dict and arc["segment"] == segment and arc["name"] == segment["name"]
            and type(arc["attempted"]) is bool and type(arc["complete"]) is bool
            and arc["entry"] == entry and arc["settings"] == get_profile(profile).settings_for(
                "departure-burn" if segment["index"] == 0 else "coast"),
            "E44 arc scope/settings/entry differs")
    at, end = (float.fromhex(segment[key]) for key in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex"))
    history = arc["history"]
    radii = {s["body"]: s["guard_radius_m"] for s in base["manifest"]["forces"]["collision"]["surfaces"]}
    dry = float.fromhex(seed["dry_mass_kg_hex"])
    require(type(arc["checks"]) is int and arc["checks"] >= len(history), "E44 guard count differs")
    samples = [*history, *arc["termination_samples"]]
    if arc["last_admissible"] is not None:
        samples.append(arc["last_admissible"])
    require(all(at <= float.fromhex(s["epoch"]) <= end and verify._sample(s, radii, dry) is None for s in samples),
            "E44 admitted guard sample differs")
    require(all(s["kind"] == "history" for s in history)
            and [float.fromhex(s["epoch"]) for s in history] == sorted(float.fromhex(s["epoch"]) for s in history),
            "E44 accepted native history order differs")
    rejected = arc["first_rejected"]
    if rejected is not None:
        require(not arc["complete"] and at <= float.fromhex(rejected["epoch"]) <= end
                and verify._sample(rejected, radii, dry) == rejected["reason"], "E44 first physical refusal differs")
    if not arc["complete"]:
        require(arc["end"] is None and arc["local_end_si_hex"] is None,
                "E44 incomplete arc fabricates an endpoint")
        return
    require(arc["attempted"] and len(arc["origin"]) == 1 and bool(history), "E44 completion is unattested")
    epochs = [{"actual": segment[key], "scheduled": segment[key]}
              for key in ("start_epoch_tdb_s_hex", "end_epoch_tdb_s_hex")]
    require(arc["native_epochs"] == epochs and history[0]["epoch"] == segment["start_epoch_tdb_s_hex"]
            and history[-1]["epoch"] == segment["end_epoch_tdb_s_hex"]
            and history[0]["vehicle"] == entry and history[-1]["vehicle"] == arc["end"]
            and arc["last_admissible"] == history[-1], "E44 original epoch/row boundary differs")
    origin, = arc["origin"]
    center = entry[:3] if segment["index"] == 0 else coast_origin
    require(center is not None, "E44 missing original coast origin")
    zero = 0.0.hex()
    local = ([zero]*3 + entry[3:] if segment["index"] <= 1 else previous["local_end_si_hex"])
    require(arc["local_entry_si_hex"] == local
            and origin["initial_local_state_si_hex"] == local
            and origin["terminal_local_state_si_hex"] == arc["local_end_si_hex"]
            and origin["origin_position_m_hex"] == center
            and origin["origin_name"] == f"AriadnaResearchOrigin{segment['origin_slot']}"
            and origin["arc"] == ("departure-burn" if segment["index"] == 0 else "coast")
            and origin["initial_epoch_tdb_s_hex"] == segment["start_epoch_tdb_s_hex"]
            and origin["terminal_epoch_tdb_s_hex"] == segment["end_epoch_tdb_s_hex"],
            "E44 local7/original origin carry differs")
    for key, ssb in (("local_entry_si_hex", entry), ("local_end_si_hex", arc["end"])):
        x, c = decode(arc[key], 7), decode(center, 3)
        require(words(tuple(a+b for a, b in zip(x[:3], c, strict=True)) + x[3:]) == ssb,
                "E44 exact one-way SSB add-back differs")
    if segment["index"]:
        require(all(s["vehicle"][-1] == entry[-1] for s in history)
                and arc["end"][-1] == arc["local_end_si_hex"][-1] == entry[-1], "E44 constant coast mass differs")
        binding = {"name": "AriadnaResearchOrigin1", "index": 1,
                   "origin_position_m_hex": center, "frame_origin": "SSB", "frame_orientation": "J2000",
                   "constant_state_si_hex": center + [zero]*3,
                   "lineage": "captured-at-installation-before-native-dispatch",
                   "body_identity_checked": True, "ephemeris_identity_checked": True}
        require(arc["origin_action"] == ("install" if segment["index"] == 1 else "reuse")
                and encode(arc["origin_binding"]) == encode(binding), "E44 origin installation/reuse provenance differs")
    else:
        rate = float.fromhex(seed["thrust_n_hex"])/(9.80665*float.fromhex(seed["isp_s_hex"]))
        used = rate*(end-at)
        require(abs(float.fromhex(entry[-1])-float.fromhex(arc["end"][-1])-used) <= max(1e-8, 1e-11*used)
                and arc["origin_action"] == "burn" and arc["origin_binding"] is None,
                "E44 original powered mass law or origin differs")
    handoff = arc["native_handoff"]
    require(set(handoff) == {"previous_end", "current_first", "current_end", "equal", "components_equal"},
            "E44 native handoff keys differ")
    first, last = (_snapshot(handoff[k], k) for k in ("current_first", "current_end"))
    require(first.total == float.fromhex(segment["start_epoch_tdb_s_hex"])
            and last.total == float.fromhex(segment["end_epoch_tdb_s_hex"]), "E44 handoff native constructor differs")
    if previous is None:
        require(handoff["previous_end"] is None and handoff["equal"] is None
                and handoff["components_equal"] is None, "E44 fabricated initial handoff")
    else:
        require(handoff["previous_end"] == previous["native_handoff"]["current_end"]
                and handoff["previous_end"] == handoff["current_first"]
                and _scalar(handoff["equal"], "E44 native handoff equality") is True
                and handoff["components_equal"] is True, "E44 cross-native handoff differs")


def audit_profile(root: Path, bundle: CaseData, base: CaseData, invocation: CaseData,
                  bridge: CaseData, t2: list[CaseData] | None) -> tuple[CaseData, list[CaseData]]:
    """Audit the full reached prefix, including honest original/custody refusals."""
    result, report = read(root / "result.json"), read(root / "capture.json")
    require(report["identity"] == invocation and read(root / "base.json") == base
            and result["profile"] == invocation["profile"], "E44 profile context differs")
    plan, profile = bundle["plan"]["segments"], invocation["profile"]
    paths = sorted((root / "flight").glob("arc-*.json.gz"), key=lambda p: int(p.stem.split('-')[1].split('.')[0]))
    require([p.name for p in paths] == [f"arc-{i}.json.gz" for i in range(len(paths))]
            and len(paths) == result["arc_records"] <= len(plan), "E44 raw segment scope/count differs")
    arcs = [inputs.compressed(p) for p in paths]
    coast_origin = arcs[0]["end"][:3] if len(arcs) > 1 else None
    for i, arc in enumerate(arcs):
        require(i == 0 or arcs[i-1]["complete"], "E44 later arc after original refusal")
        audit_arc(arc, plan[i], base, profile, None if i == 0 else arcs[i-1], coast_origin)
    require(type(result["attempted_arcs"]) is int
            and result["retained_attempted_arcs"] == sum(int(a["attempted"]) for a in arcs)
            and result["attempted_arcs"] >= result["retained_attempted_arcs"]
            and result["attempted_arcs_status"] == ("returned-evaluator" if result["row"] is not None
                                                   else "retained-lower-bound"), "E44 attempted calls differ")
    raw_checks, names = [], set()
    for ordinal, receipt in enumerate(report["checks"]):
        name = f"epoch-check-{ordinal:08d}.json"
        require(receipt["ordinal"] == ordinal and receipt["path"] == name, "E44 witness order/path differs")
        if receipt["sha256"] is None:
            require(report["capture_errors"], "E44 missing witness without custody error")
            continue
        path = inputs.safe_file(root / "epoch-capture", name)
        require(file_sha256(path) == receipt["sha256"], "E44 epoch witness custody differs")
        raw = read(path)
        index = raw["scope"]["metadata"]["index"]
        require(type(index) is int and index in range(len(arcs)), "E44 epoch outside reached segments")
        original_origin = arcs[index]["entry"][:3] if index == 0 else coast_origin
        require(raw["scope"] == scope(plan[index], profile, arcs[index], original_origin, raw["scope"]["boundary"]),
                "E44 epoch scope differs")
        verdict = audit_capture(raw, expected_scope=raw["scope"], expected_identity=invocation)
        require(verdict["artifact_valid"] is True and receipt["verdict"] == raw["verdict"]
                and receipt["capture_status"] == raw["capture"]["status"], "E44 invalid original epoch witness")
        raw_checks.append(raw)
        names.add(name)
    terminal, terminal_names = workflow.audit_terminal_records(root, report, arcs, raw_checks, invocation, bridge)
    names.update(terminal_names)
    require({p.name for p in (root / "epoch-capture").iterdir()} == names, "E44 extra epoch artifacts")
    for i, arc in enumerate(arcs):
        checks = [v for v in raw_checks if v["scope"]["metadata"]["index"] == i]
        if arc["complete"]:
            require([(v["kind"], v["scope"]["boundary"]) for v in checks] == [
                ("native-start", "start"), ("exact-receipt", "start"), ("exact-receipt", "end")]
                and all(v["verdict"] == "passed" and v["capture"]["status"] == "complete" for v in checks),
                "E44 complete segment lacks original accepted epoch checks")
            require(encode(arc["native_handoff"]["current_first"]) == encode(checks[0]["operands"]["actual"])
                    == encode(checks[1]["operands"]["actual"]),
                    "E44 actual first key differs from original start operands")
    failures = [v for v in raw_checks if v["verdict"] != "passed"]
    require(len(failures) <= 1 and (not failures or raw_checks[-1] == failures[0]), "E44 work after first epoch failure")
    expected_failure = None if not failures else {k: failures[0][k] for k in ("ordinal", "kind", "verdict", "original_error")}
    require(report["first_failure"] == expected_failure or (report["capture_errors"]
            and any(c["sha256"] is None for c in report["checks"])), "E44 first epoch failure differs")
    incomplete = report["status"] == "capture-incomplete" or bool(report["capture_errors"])
    require(report["status"] == ("capture-incomplete" if incomplete else "captured" if failures else "armed"),
            "E44 original epoch capture disposition differs")
    decision_paths = sorted((root / "decisions").glob("segment-*.json"))
    accepted = 0
    for i, path in enumerate(decision_paths):
        require(path.name == f"segment-{i:02d}.json" and i < len(arcs) and arcs[i]["complete"], "E44 decision scope differs")
        arc = arcs[i]
        proof = endpoint(root, report, arc, plan[i], invocation, bridge)
        prefix = None if i or t2 is not None else workflow.scientific_prefix(arc) == workflow.scientific_prefix(bundle["burn"])
        comparison = None if t2 is None else compare(t2[i], arc, plan[i])
        good = proof["qualified_for_next_dispatch"] is True and prefix is not False and (
            comparison is None or comparison["passed"] is True)
        expected = {"index": i, "proof": proof, "prefix_match": prefix, "comparison": comparison, "accepted": good}
        require(read(path) == expected, "E44 saved proof/prefix/comparison differs")
        accepted += int(good)
        require(good or i == len(arcs)-1 == len(decision_paths)-1, "E44 dispatch after refused endpoint decision")
    require(result["accepted_endpoints"] == accepted, "E44 accepted endpoint accounting differs")
    row = result["row"]
    require(max(0, len(arcs)-1) <= len(decision_paths) <= len(arcs),
            "E44 later dispatch lacks prior endpoint decision")
    if len(decision_paths) < len(arcs) and arcs[-1]["complete"]:
        require(result["first_error"] is not None or (row is not None and row["error"] is not None),
                "E44 complete final arc lacks explained endpoint decision")
    if row is not None:
        require(read(root / "profile.json") == row and result["first_error"] is None
                and row["profile"] == profile and row["arc_records"] == len(arcs)
                and row["attempted_arcs"] == result["attempted_arcs"], "E44 profile summary differs")
        require((row["error"] is None) == (row["status"] == "complete"), "E44 profile first error differs")
        require(row["error"] is not None or accepted == len(plan) == len(arcs),
                "E44 successful evaluator lacks every accepted endpoint")
        if failures:
            fault = failures[0]["original_error"]
            require(row["error"] is not None and fault is not None
                    and fault["message"] in {row["error"]["message"], *(
                        cause["message"] for cause in row["capture"]["first_error"]["causes"])},
                    "E44 original epoch failure lost from evaluator error chain")
        # Audit original burn/TNW custody with the original helper.  For a coast
        # error, audit the completed burn admission independently of that error.
        original = row
        if len(arcs) > 1:
            original = row | {"status": "complete", "error": None,
                              "capture": row["capture"] | {"first_error": None}}
        verify._capture(original, arcs[:1], {"seed": base["seed"], "saved": bundle["trial"]}, root / "flight/tnw-refusal.json")
        if row["error"] is not None:
            first = row["capture"]["first_error"]
            require(first["causes"][0] == {k: row["error"][k] for k in ("type", "message")}
                    and first["arc"] == row["error"]["stage"] == arcs[-1]["name"]
                    and first["profile"] == profile and first["native_arc_started"] is arcs[-1]["attempted"],
                    "E44 original error scope/causes differ")
    else:
        require(type(result["first_error"]) is dict and set(result["first_error"]) == {"type", "message"},
                "E44 missing profile without first failure")
        require(result["attempted_arcs"] == result["retained_attempted_arcs"],
                "E44 lower-bound accounting differs from retained attempts")
        if failures:
            original = failures[0]["original_error"]
            require(original is not None and result["first_error"]["message"] == original["message"]
                    and result["first_error"]["type"] in (original["type"], original["type"].rsplit(".", 1)[-1]),
                    "E44 original epoch error lost from missing evaluator result")
    complete = row is not None and row["status"] == "complete" and accepted == len(plan)
    require(result["complete"] is complete and result["target_closure"] is False
            and result["physical_validation"] is False, "E44 profile outcome overclaim")
    require({p.name for p in root.iterdir()} == {"base.json", "flight", "epoch-capture",
             "decisions", "result.json", "capture.json"} | ({"profile.json"} if row is not None else set()),
            "E44 unaccounted profile artifacts")
    expected_flight = {p.name for p in paths}
    if row is not None and row["capture"]["status"] == "captured":
        expected_flight.add("tnw-refusal.json")
    require({p.name for p in (root / "flight").iterdir()} == expected_flight
            and {p.name for p in (root / "decisions").iterdir()} == {p.name for p in decision_paths},
            "E44 unaccounted flight/decision artifacts")
    return {"artifact_valid": terminal["artifact_valid"] and all(
                r["sha256"] is not None for r in report["checks"]), "capture_complete": terminal["capture_complete"] and not incomplete,
            "complete": complete, "accepted_endpoints": accepted, "attempted_arcs": result["attempted_arcs"],
            "first_error": result["first_error"] if row is None else row["error"],
            "attempted_arcs_status": result["attempted_arcs_status"],
            "direct_internal_observation": False, "target_closure": False, "physical_validation": False}, arcs


def audit_records(root: Path, bundle: CaseData, base: CaseData, request: CaseData,
                  bridge: CaseData) -> CaseData:
    """One independent cold audit of every reached profile, not a simulator call."""
    result = read(root / "result.json")
    require(type(result["profiles"]) is list and 1 <= len(result["profiles"]) <= 2,
            "E44 unknown profile scope")
    reports, reference = [], None
    for i, profile_result in enumerate(result["profiles"]):
        require(i == 0 or reports[-1]["complete"], "E44 T3 after failed T2")
        role, profile = ("T2", "T3")[i], PROFILES[i]
        folder = root / role
        require(read(folder / "result.json") == profile_result, "E44 duplicated profile summary differs")
        report, arcs = audit_profile(folder, bundle, base, identity(request, base, bundle, profile), bridge, reference)
        reports.append(report)
        if i == 0:
            reference = arcs
    complete = len(reports) == 2 and all(v["complete"] for v in reports)
    require(result["attempted_arcs_status"] == ("returned-evaluators" if all(
                v["attempted_arcs_status"] == "returned-evaluator" for v in reports) else
                "includes-retained-lower-bound")
            and result["complete"] is complete and result["attempted_arcs"] == sum(v["attempted_arcs"] for v in reports)
            and result["target_closure"] is False and result["physical_validation"] is False
            and result["ephemeris_query_count"] is None and result["ephemeris_query_count_status"] == "unavailable",
            "E44 campaign outcome/accounting differs")
    return {"schema": "ariadna-e44-checkpoint-audit-v1", "artifact_valid": all(v["artifact_valid"] for v in reports),
            "capture_complete": all(v["capture_complete"] for v in reports), "complete": complete,
            "outcome": "checkpoint-profiles-confirmed" if complete else "checkpoint-path-refused-or-incomplete",
            "profiles": reports, "attempted_arcs": result["attempted_arcs"],
            "attempted_arcs_status": result["attempted_arcs_status"],
            "direct_internal_observation": False, "target_closure": False, "physical_validation": False}
