"""Fresh E44 authority and cold entry; E42/E43 receipts cannot authorize it."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

from . import ladder_workflow as workflow
from .terminal_audit import audit_bridge_qualification
from ..research_e31.tnw_refusal_contract import encode, is_sha256
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import read, require
from ..research_e38.__main__ import FAILURES, write
from ..research_e38.evidence import verify_context
from ..research_e41.__main__ import resources
from ..research_e41.storage import files

SCHEMA = "ariadna-e44-checkpoint-ladder-qualification-v1"
FLAGS = ("portable_passed", "live_passed", "armed_cold_passed", "static_domain_passed",
         "origin_reuse_passed", "controlled_ladder_passed")
_ALLOWED = {"src/space_nav/research_propagation.py", "src/space_nav/research_e37/flight.py",
            "src/space_nav/research_native_epoch/__main__.py"}


def inventory(repo: Path, boundary: workflow.Boundary, bundle: CaseData) -> CaseData:
    """Current execution identity stays separate from immutable baseline source pins."""
    return {"inputs": boundary.inputs(repo), "archive_sha256": boundary.archive(repo).sha256,
            "design_sha256": bundle["design_sha256"], "plan_sha256": digest(bundle["plan"]),
            "retained_inputs_sha256": bundle["source_receipts"],
            "installed_source_binary_sha256": bundle["installed_source_binary_sha256"],
            "native_control_inputs_sha256": bundle["native_control_inputs_sha256"],
            "native_control_installed_sha256": bundle["native_control_installed_sha256"]}


def compatibility(current: CaseData, bundle: CaseData) -> CaseData:
    """Permit only this method's maintained optional paths and new ladder modules."""
    old = bundle["prior_E43_qualification"]["inputs"]["sources"]
    require(set(old) <= set(current), "E44 historical runtime source removed")
    changed = {p: {"old": h, "new": current[p]} for p, h in old.items() if current[p] != h}
    new = {p: h for p, h in current.items() if p not in old}
    require(set(changed) <= _ALLOWED and all(p.startswith("src/space_nav/research_native_epoch/ladder_")
                                            and p.endswith(".py") for p in new),
            "E44 unrelated executable source change")
    return {"old_sources_sha256": digest(old), "new_sources_sha256": digest(current),
            "changed": changed, "new": new, "review_required": True}


def bridge(raw: CaseData, bundle: CaseData) -> CaseData:
    """Reuse a numeric bridge oracle explicitly; never reuse old execution authority."""
    prior = bundle["prior_E43_qualification"]
    require(raw == prior["terminal_bridge"], "E44 prior arithmetic bridge bytes differ")
    verdict = audit_bridge_qualification(raw,
        expected_inputs_sha256=prior["terminal_control_inputs_sha256"],
        expected_installed_sha256=prior["terminal_installed_sha256"],
        expected_inputs=prior["terminal_control_inputs"])
    require(verdict["artifact_valid"] is True and verdict["qualified"] is True,
            "E44 unqualified numeric bridge")
    return verdict


def controlled(raw: CaseData, expected: CaseData, bundle: CaseData, authority: CaseData) -> None:
    """Independently replay every controlled scope, domain and native/local handoff."""
    from .audit import _projection, _scalar, _snapshot, audit_capture
    from .ladder_arithmetic import audit_endpoint

    require(type(raw) is dict and set(raw) == {"schema", "plan_sha256", "source_sha256", "observations", "native_dependencies"}
            and raw["schema"] == "ariadna-e44-controlled-ladder-v1"
            and raw["plan_sha256"] == expected["plan_sha256"]
            and raw["source_sha256"] == expected["inputs"]["sources"], "E44 controlled authority differs")
    observations = raw["observations"]
    plan = bundle["plan"]["segments"]
    require(type(observations) is list and len(observations) == 2*len(plan), "E44 controlled ladder incomplete")
    dependencies = raw["native_dependencies"]
    require(type(dependencies) is list and len(dependencies) == len(observations),
            "E44 controlled native dependency receipt scope differs")
    fixture = bundle["native_control_inputs"]["fixture"]
    expected_outputs = [{"factory": name, "body": "Moon", "relative_body": "SSB"}
                        for name in ("relative_position", "relative_velocity")]
    require(encode(fixture["environment_dependencies"]["outputs"]) == encode(expected_outputs)
            and type(fixture["body_states_si_hex"]["Moon"]) is list
            and len(fixture["body_states_si_hex"]["Moon"]) == 6,
            "E44 controlled native dependency declaration differs")
    vehicle = fixture["spacecraft"]
    manufactured = {"seed": {"initial_state_si_hex": fixture["initial_state_si_hex"], **{
        target: vehicle[source]["binary64"] for target, source in (
            ("initial_mass_kg_hex", "initial_mass_kg"), ("dry_mass_kg_hex", "dry_mass_kg"),
            ("thrust_n_hex", "max_thrust_n"), ("isp_s_hex", "isp_s"))}},
        "manifest": {"forces": {"collision": {"surfaces": [
            {"body": body, "guard_radius_m": float.fromhex(fixture["collision_radius_m_hex"])}
            for body in fixture["body_states_si_hex"]]}}}}
    prior = None
    coast_origin = None
    for ordinal, item in enumerate(observations):
        profile, index = workflow.PROFILES[ordinal // len(plan)], ordinal % len(plan)
        segment = plan[index]
        require(type(item) is dict and set(item) == {"profile", "segment", "arc", "identity", "capsule", "epoch_witness", "epoch_witnesses"}
                and item["profile"] == profile and item["segment"] == segment,
                "E44 controlled order/profile/segment differs")
        arc, invocation = item["arc"], item["identity"]
        require(invocation["stage"] == "E44.2"
                and invocation["kind"] == bundle["native_control_inputs"]["fixture"]["model_id"]
                and invocation["frozen_inputs_sha256"] == bundle["native_control_inputs_sha256"]
                and invocation["plan_sha256"] == expected["plan_sha256"]
                and invocation["clock"] == bundle["clock"]
                and invocation["source_sha256"] == expected["inputs"]["sources"]
                and invocation["profile"] == profile and invocation["terminal_bridge_sha256"] == authority["canonical_record_sha256"],
                "E44 controlled executable context differs")
        require(arc["complete"] is True and arc["segment"] == segment and arc["attempted"] is True,
                "E44 incomplete controlled native return")
        if index == 0:
            prior, coast_origin = None, None
        elif index == 1:
            coast_origin = arc["entry"][:3]
        workflow.audit_arc(arc, segment, manufactured, profile, prior, coast_origin)
        for sample in arc["history"]:
            require(encode(sample["positions"]) == encode({
                body: state[:3] for body, state in fixture["body_states_si_hex"].items()})
                and sample["moon"] == fixture["body_states_si_hex"]["Moon"]
                and sample["mars"] == fixture["body_states_si_hex"]["Mars"],
                "E44 controlled constant ephemeris readbacks differ")
        origin = arc["entry"][:3] if index == 0 else coast_origin
        if ordinal >= len(plan):
            require(workflow.compare(observations[index]["arc"], arc, segment)["passed"] is True,
                    "E44 controlled profile agreement differs")
        proof = audit_endpoint(item["capsule"], segment=segment,
            expected_scope=workflow.scope(segment, profile, arc, origin, "end"),
            expected_identity=invocation, expected_history=arc["history"],
            expected_epoch_witness=item["epoch_witness"], bridge_qualification=authority)
        require(proof["qualified_for_next_dispatch"] is True, "E44 controlled endpoint/domain is not qualified")
        witnesses = item["epoch_witnesses"]
        require(type(witnesses) is list and len(witnesses) == 3
                and encode(witnesses[-1]) == encode(item["epoch_witness"]),
                "E44 controlled original epoch witnesses missing")
        for gate_index, (witness, kind, bound) in enumerate(zip(witnesses,
                ("native-start", "exact-receipt", "exact-receipt"), ("start", "start", "end"), strict=True)):
            verdict = audit_capture(witness,
                expected_scope=workflow.scope(segment, profile, arc, origin, bound), expected_identity=invocation)
            require(witness["kind"] == kind and type(witness["ordinal"]) is int
                    and witness["ordinal"] == 3*index+gate_index and witness["verdict"] == "passed"
                    and witness["capture"]["status"] == "complete" and verdict["artifact_valid"] is True
                    and verdict["epoch_gate_passed"] is True,
                    "E44 controlled original start/end gate evidence differs")
        handoff = arc["native_handoff"]
        first = _snapshot(handoff["current_first"], "controlled first")
        _snapshot(handoff["current_end"], "controlled end")
        require(first.total == float.fromhex(segment["start_epoch_tdb_s_hex"])
                and encode(handoff["current_first"]) == encode(witnesses[1]["operands"]["actual"])
                == encode(witnesses[0]["operands"]["actual"])
                and encode(handoff["current_end"]) == encode(item["capsule"]["saved"]["terminal"]["native"])
                == encode(item["epoch_witness"]["operands"]["actual"]),
                "E44 controlled handoff is not original constructor/end operand")
        dependency = dependencies[ordinal]
        require(type(dependency) is dict and set(dependency) == {
                    "profile", "index", "constructor_outputs", "history", "state_history_count", "state_native_keys"}
                and dependency["profile"] == profile and type(dependency["index"]) is int
                and dependency["index"] == index
                and encode(dependency["constructor_outputs"]) == encode(expected_outputs),
                "E44 controlled native dependency output/order differs")
        rows, state_keys = dependency["history"], dependency["state_native_keys"]
        count = dependency["state_history_count"]
        require(type(count) is int and count >= 2 and type(rows) is list and type(state_keys) is list
                and count == len(rows) == len(state_keys) == len(arc["history"]),
                "E44 controlled native dependency history count differs")
        previous_native = None
        for row_index, (row, key, sample) in enumerate(zip(rows, state_keys, arc["history"], strict=True)):
            require(type(row) is dict and set(row) == {"native", "state_si_hex"}
                    and encode(row["native"]) == encode(key)
                    and type(row["state_si_hex"]) is list and len(row["state_si_hex"]) == 6
                    and encode(row["state_si_hex"]) == encode(fixture["body_states_si_hex"]["Moon"]),
                    "E44 controlled native Moon dependency words/key differ")
            native = _snapshot(key, f"controlled dependency native key {row_index}")
            require((previous_native is None or native.total > previous_native)
                    and _projection(native).word == sample["epoch"],
                    "E44 controlled native dependency key order/projection differs")
            previous_native = native.total
        require(encode(state_keys[0]) == encode(witnesses[0]["operands"]["actual"])
                == encode(witnesses[1]["operands"]["actual"])
                and encode(state_keys[-1]) == encode(item["epoch_witness"]["operands"]["actual"])
                == encode(item["capsule"]["saved"]["terminal"]["native"])
                and encode(state_keys[-2]) == encode(item["capsule"]["saved"]["predecessor"]["native"]),
                "E44 controlled native dependency boundary/adjacent keys differ")
        if prior is not None:
            require(arc["entry"] == prior["end"]
                    and handoff["previous_end"] == prior["native_handoff"]["current_end"] == handoff["current_first"]
                    and _scalar(handoff["equal"], "E44 controlled handoff equality") is True
                    and handoff["components_equal"] is True, "E44 controlled native/state handoff differs")
        if index:
            require(arc["origin_action"] == ("install" if index == 1 else "reuse")
                    and arc["origin_binding"]["origin_position_m_hex"] == coast_origin
                    and all(v["vehicle"][-1] == arc["entry"][-1] for v in arc["history"])
                    and arc["local_end_si_hex"][-1] == arc["end"][-1] == arc["entry"][-1],
                    "E44 controlled origin/constant mass differs")
            if index > 1:
                require(arc["local_entry_si_hex"] == prior["local_end_si_hex"]
                        and arc["origin_binding"] == prior["origin_binding"], "E44 controlled local7/origin reuse differs")
        prior = arc


def receipt(raw: bytes, pin: str, expected: CaseData, bundle: CaseData) -> tuple[CaseData, CaseData]:
    require(is_sha256(pin) and hashlib.sha256(raw).hexdigest() == pin, "E44 qualification digest differs")
    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw and value.get("schema") == SCHEMA,
            "E44 qualification encoding/schema differs")
    require(all(value.get(k) == v for k, v in expected.items())
            and all(value.get(k) is True for k in FLAGS) and value.get("retained_executed") is False,
            "E44 qualification inputs differ, incomplete or consumed")
    authority = bridge(value.get("terminal_bridge"), bundle)
    controlled(value.get("controlled_ladder"), expected, bundle, authority)
    from .ladder_controls_audit import audit_controls

    controls = audit_controls(value.get("native_controls"),
        expected_inputs=bundle["native_control_inputs"],
        expected_inputs_sha256=bundle["native_control_inputs_sha256"],
        expected_source_sha256=expected["inputs"]["sources"],
        expected_installed_sha256=bundle["native_control_installed_sha256"],
        bridge_qualification=authority)
    require(controls["artifact_valid"] is True and controls["qualified"] is True
            and encode(controls) == encode(value.get("native_controls_audit")),
            "E44 native control evidence missing, unqualified or changed")
    return value, authority


def authorize(repo: Path, path: Path, pin: str, boundary: workflow.Boundary,
              bundle: CaseData) -> tuple[CaseData, CaseData]:
    head = boundary.git(repo, "rev-parse", "HEAD").decode().strip()
    require(boundary.git(repo, "rev-parse", "--show-toplevel").decode().strip() == str(repo)
            and boundary.git(repo, "branch", "--show-current") == b"dev\n"
            and not boundary.git(repo, "status", "--porcelain=v1", "--untracked-files=all")
            and boundary.git(repo, "rev-parse", "origin/dev").decode().strip() == head,
            "E44 requires clean pushed dev")
    relative = path.resolve(strict=True).relative_to(repo)
    raw = path.read_bytes()
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw, "E44 qualification not committed")
    value, authority = receipt(raw, pin, inventory(repo, boundary, bundle), bundle)
    compatibility(value["inputs"]["sources"], bundle)
    return {"schema": "ariadna-e33-native-manifest-v1", "head": head,
            "qualification_sha256": pin, **value["inputs"]}, authority


def claim(repo: Path, pin: str, kind: str, root: Path) -> None:
    """One fixed-authority claim across output names, separate run and cold audit."""
    require(kind in ("run", "audit") and is_sha256(pin), "E44 invalid exclusive claim")
    domain = hashlib.sha256(str(repo).encode()).hexdigest()[:16]
    path = Path(tempfile.gettempdir()) / f"ariadna-e44-{domain}-{pin}-{kind}.claim"
    with path.open("xb") as stream:
        stream.write(encode({"kind": kind, "qualification_sha256": pin, "output": str(root)}))


def audit(root: Path, repo: Path, boundary: workflow.Boundary) -> CaseData:
    """Verify raw retained artifacts without preparation, evaluator or scientific imports."""
    process, request, base = (read(root/name) for name in ("process.json", "request.json", "base.json"))
    require(process["status"] == "returned" and files(root, except_names=("process.json",)) == process["digests"],
            "E44 process incomplete or evidence changed")
    bundle = boundary.saved(repo)
    raw = (root/"qualification.json").read_bytes()
    q, authority = receipt(raw, request["qualification_sha256"], inventory(repo, boundary, bundle), bundle)
    head, relative = request["qualified_head"], request["qualification_path"]
    require(type(head) is str and len(head) == 40 and all(c in "0123456789abcdef" for c in head)
            and type(relative) is str and not Path(relative).is_absolute() and ".." not in Path(relative).parts,
            "E44 unsafe recorded qualification authority")
    require(boundary.git(repo, "show", f"{head}:{relative}") == raw
            and base["manifest"]["head"] == head
            and {k:base["manifest"][k] for k in ("runtime", "sources")} == q["inputs"],
            "E44 archived executable authority differs")
    require(request["stage"] == "E44.3" and request["method_id"] == workflow.METHOD
            and request["terminal_bridge_sha256"] == authority["canonical_record_sha256"]
            and request["plan_sha256"] == digest(bundle["plan"]), "E44 invocation scope differs")
    verify_context(base, bundle["original_base"]["saved"], request["qualification_sha256"])
    compatibility(q["inputs"]["sources"], bundle)
    report = workflow.audit_records(root, bundle, base, request, authority)
    roles = {"T2"} | ({"T3"} if len(report["profiles"]) == 2 else set())
    require({p.name for p in root.iterdir()} <= roles | {"request.json", "qualification.json", "base.json", "result.json",
             "process.json", "cancel.request"}, "E44 extra top-level artifact")
    return report | {"elapsed_s": process["elapsed_s"], "cpu_s": process["cpu_s"],
                     "retained_bytes": process["retained_bytes"]}


def main(argv: list[str] | None = None, *, boundary: workflow.Boundary | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("saved", "inventory", "preflight", "run", "audit"))
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", nargs="?", type=Path)
    parser.add_argument("pin", nargs="?")
    args = parser.parse_args(argv)
    root, repo = args.output.resolve(), args.repo.resolve(strict=True)
    if not sys.flags.isolated or root.is_relative_to(repo) or args.output.is_symlink():
        parser.error("requires isolated Python and output outside the checkout")
    boundary = workflow.NativeBoundary() if boundary is None else boundary
    if args.mode == "audit":
        request = read(root/"request.json")
        claim(repo, request["qualification_sha256"], "audit", root)
        # Audit output stays outside the sealed run directory/digest tree.
        write(root.parent/f"{root.name}-audit.json", audit(root, repo, boundary))
        return
    bundle = boundary.saved(repo)
    frozen = inventory(repo, boundary, bundle)
    compatibility(frozen["inputs"]["sources"], bundle)
    if args.mode == "saved":
        write(root, bundle["plan"] | {"design_sha256": bundle["design_sha256"],
                                     "compatibility": compatibility(frozen["inputs"]["sources"], bundle)})
        return
    if args.mode == "inventory":
        write(root, frozen)
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit E44 qualification receipt and digest required")
    qualification = args.qualification.resolve(strict=True)
    manifest, authority = authorize(repo, qualification, args.pin, boundary, bundle)
    archive = boundary.archive(repo)
    if args.mode == "preflight":
        _, base = boundary.prepare(manifest, archive, bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        write(root, {"head": manifest["head"], "qualification_sha256": args.pin,
                     "plan_sha256": digest(bundle["plan"]), "attempted_arcs": 0,
                     "force_resources_sha256": base["seed"]["resources"]["force_resources_sha256"],
                     "resources": resources(root)})
        return
    root.mkdir()
    start, cpu = time.monotonic(), time.process_time()
    status = "process-error"
    primary: BaseException | None = None

    def retain_first_error(fault: BaseException) -> None:
        try:
            write(root/"first-error.json", {"type": type(fault).__name__, "message": str(fault)})
        except BaseException as publication:
            fault.add_note(f"E44 first-error publication failed: {type(publication).__name__}: {publication}")

    try:
        claim(repo, args.pin, "run", root)
        request = {"stage": "E44.3", "method_id": workflow.METHOD, "qualified_head": manifest["head"],
                   "qualification_path": qualification.relative_to(repo).as_posix(),
                   "qualification_sha256": args.pin, "plan_sha256": digest(bundle["plan"]),
                   "terminal_bridge_sha256": authority["canonical_record_sha256"], "resources": resources(root)}
        write(root/"request.json", request)
        with (root/"qualification.json").open("xb") as stream:
            stream.write(qualification.read_bytes())
        setup, base = boundary.prepare(manifest, archive, bundle)
        verify_context(base, bundle["original_base"]["saved"], args.pin)
        write(root/"base.json", base)
        workflow.collect(root, bundle, base, setup, boundary, request, manifest, authority, archive)
        require(inventory(repo, boundary, boundary.saved(repo)) == frozen, "E44 executable/input custody changed")
        status = "returned"
    except KeyboardInterrupt as fault:
        primary = fault
        status = "interrupted"
        retain_first_error(fault)
        raise
    except FAILURES as fault:
        primary = fault
        retain_first_error(fault)
        raise
    except BaseException as fault:
        primary = fault
        raise
    finally:
        try:
            pins = files(root)
            write(root/"process.json", {"status": status, "elapsed_s": time.monotonic()-start,
                  "cpu_s": time.process_time()-cpu, "retained_bytes": sum((root/p).stat().st_size for p in pins),
                  "digests": pins, "maximum_resident_set_size": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
        except BaseException as publication:
            if primary is None:
                retain_first_error(publication)
                raise
            primary.add_note(f"E44 process finalization failed: {type(publication).__name__}: {publication}")
