"""Cold audit of E33 evidence, independent of propagation and guidance."""

from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Literal

from ..research_e31.tnw_refusal_contract import MAX_BYTES, encode, file_sha256, is_sha256
from ..research_orbit_audit import _binary_target, check_initializer
from ..research_precision_profiles import get_profile
from .tnw_audit import _admitted_frame, audit_witness

T2: Literal["precision-fixed-origin-rkdp87-t2-v1"] = "precision-fixed-origin-rkdp87-t2-v1"
T3: Literal["precision-fixed-origin-rkdp87-t3-v1"] = "precision-fixed-origin-rkdp87-t3-v1"
SCHEMA = "ariadna-e33-fixed-seed-trial-v1"
_ARCS = ("departure-burn", "coast", "arrival-burn")
_MODE = "arc-start-constant-inertial"
_CASE = "e33-d0004-t0001-fixed-seed-v1"


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"E33 evidence: {message}")


def _word(raw: object) -> float:
    _need(type(raw) is str, "finite hexadecimal word required")
    try:
        value = float.fromhex(raw)
    except OverflowError as error:
        raise ValueError("E33 evidence: overflowing hexadecimal word") from error
    _need(math.isfinite(value) and value.hex() == raw, "finite canonical binary64 required")
    return value


def _words(raw: object, size: int) -> tuple[float, ...]:
    _need(type(raw) is list and len(raw) == size, f"{size} hexadecimal words required")
    return tuple(_word(word) for word in raw)


def _hex(values: tuple[float, ...] | list[float]) -> list[str]:
    return [word.hex() for word in values]


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _fields(row: object, fields: str) -> dict[str, Any]:
    _need(type(row) is dict and set(row) == set(fields.split()), f"expected fields {fields}")
    return row


def checked_boundaries(
    seed: dict[str, Any], row: dict[str, Any], profile: str,
) -> list[tuple[float, ...]] | None:
    """Check the arrived arc prefix and restore canonical states from raw SI words."""
    _fields(row, "profile outcome reason attempted_arcs completed_arcs checked_state_count "
                 "settings origin_ledger native_epochs")
    _need(row["profile"] == profile, "profile order or identity")
    attempted, completed = row["attempted_arcs"], row["completed_arcs"]
    _need(type(attempted) is int and type(completed) is int
          and 0 <= completed <= attempted <= 3 and attempted - completed <= 1, "arc counts")
    passing = row["outcome"] == "completed"
    _need(
        (passing and completed == 3 and row["reason"] is None)
        or (not passing and row["outcome"] in ("aborted", "unavailable") and completed < 3
            and isinstance(row["reason"], str) and bool(row["reason"])),
        "profile completion",
    )
    checks = row["checked_state_count"]
    _need(type(checks) is int and checks >= (attempted if attempted else 0), "sampled guard evidence")
    _need(encode(row["settings"]) == encode(get_profile(profile).settings()), "changed profile settings")
    ledger = _fields(row["origin_ledger"], "mode origin_rule global_origin orientation arcs")
    _need(
        ledger["mode"] == _MODE and ledger["origin_rule"] == "incoming-canonical-ssb-position-v1"
        and ledger["global_origin"] == "SSB" and ledger["orientation"] == "J2000"
        and type(ledger["arcs"]) is list and len(ledger["arcs"]) == attempted, "origin ledger",
    )
    schedule = _words(seed["epochs_tdb_s_hex"], 4)
    _need(all(a < b for a, b in zip(schedule, schedule[1:])), "seed epoch order")
    burn_durations = _words(seed["controls_hex"], 6)
    _need(
        schedule[1].hex() == (schedule[0] + burn_durations[2]).hex()
        and schedule[2].hex() == (schedule[3] - burn_durations[5]).hex(),
        "schedule does not match frozen commands",
    )
    mass0, dry = _word(seed["initial_mass_kg_hex"]), _word(seed["dry_mass_kg_hex"])
    flow = _word(seed["thrust_n_hex"]) / (9.80665 * _word(seed["isp_s_hex"]))
    _need(mass0 > dry > 0 and math.isfinite(flow) and flow > 0, "positive mass and flow")
    states = [(*_words(seed["initial_state_si_hex"], 6), mass0)]
    previous_epoch = schedule[0]
    for index, arc in enumerate(ledger["arcs"]):
        _need(type(arc) is dict, "malformed arc")
        has_end = arc.get("terminal_local_state_si_hex") is not None
        _fields(arc, "arc origin_name origin_position_m_hex initial_epoch_tdb_s_hex "
                     "initial_local_state_si_hex terminal_local_state_si_hex"
                     + (" terminal_epoch_tdb_s_hex" if has_end else ""))
        _need(arc["arc"] == _ARCS[index] and arc["origin_name"] == f"AriadnaResearchOrigin{index}",
              "arc ordering or origin identity")
        start = _word(arc["initial_epoch_tdb_s_hex"])
        _need(start.hex() == schedule[index].hex() and abs(start - previous_epoch) <= 1e-6,
              "native start epoch or handoff differs")
        origin = _words(arc["origin_position_m_hex"], 3)
        initial = _words(arc["initial_local_state_si_hex"], 7)
        _need(
            _hex(initial[:3]) == ["0x0.0p+0"] * 3 and _hex(origin) == _hex(states[-1][:3])
            and _hex(initial[3:]) == _hex(states[-1][3:]),
            "native input must carry the prior SSB state and mass exactly",
        )
        _need(has_end or index >= completed, "completed arc is missing terminal data")
        if not has_end:
            continue
        endpoint = _words(arc["terminal_local_state_si_hex"], 7)
        previous_epoch = _word(arc["terminal_epoch_tdb_s_hex"])
        _need(abs(previous_epoch - schedule[index + 1]) <= 1e-6, "native completion time")
        result = (*(point + delta for point, delta in zip(origin, endpoint[:3], strict=True)), *endpoint[3:])
        _need(all(math.isfinite(value) for value in result) and result[-1] > dry, "terminal state or dry mass")
        if index == 1:
            _need(abs(initial[-1] - result[-1]) <= 1e-8, "coast mass changed")
        else:
            duration = burn_durations[2 if index == 0 else 5]
            consumed = flow * duration
            _need(duration > 0 and abs(result[-1] - (initial[-1] - consumed)) <= max(1e-8, 1e-11 * consumed),
                  "finite-burn mass law")
        states.append(result)

    receipts = row["native_epochs"]
    _need(
        type(receipts) is list and len(receipts) <= min(4, attempted + 1)
        and len(receipts) >= (completed + 1 if completed else 0), "native epoch receipt count",
    )
    for index, pair in enumerate(receipts):
        expected = schedule[index].hex()
        _need(pair == {"scheduled": expected, "actual": expected}, "exact native epoch receipt")
        if index:
            _need(ledger["arcs"][index - 1].get("terminal_epoch_tdb_s_hex") == expected,
                  "native key differs from retained terminal boundary")
    return states if passing else None


def _under(a: tuple[float, ...], b: tuple[float, ...], threshold: float) -> bool:
    residual = ((Fraction(x) - Fraction(y)) ** 2 for x, y in zip(a, b, strict=True))
    return sum(residual, Fraction()) <= Fraction(threshold) ** 2


def _agreement(left: list[tuple[float, ...]], right: list[tuple[float, ...]]) -> list[bool]:
    return [
        _under(a[:3], b[:3], 10.0) and _under(a[3:6], b[3:6], 1e-4) and _under(a[6:], b[6:], 1e-6)
        for a, b in zip(left, right, strict=True)
    ]


def _target(result: dict[str, Any], seed: dict[str, Any], terminal: tuple[float, ...] | None) -> list[float] | None:
    trace = result["initializer"]
    if trace is None:
        _need(result["common_target_si"] is None, "target without phase evidence")
        return None
    _need(terminal is not None, "phase ran without valid T2 completion")
    check_initializer(seed["goal"], list(terminal[:6]), trace)
    if trace["status"] != "completed":
        _need(result["common_target_si"] is None, "target from refused phase")
        return None
    target, _ = _binary_target(seed["goal"], trace["selected_phase_rad"])
    _need(encode(target) == encode(result["common_target_si"]), "common target words drift")
    return target


def audit_trial(
    raw: bytes, *, seed: dict[str, Any], expected_seed_sha256: str,
    expected_trial_sha256: str, witness: bytes | None = None,
    native_manifest: dict[str, Any] | None = None, expected_qualification_sha256: str | None = None,
) -> dict[str, Any]:
    """Independently check the frozen seed linkage and trial evidence, offline."""
    _need(_digest(raw) == expected_trial_sha256, "trial digest mismatch")
    _need(_digest(encode(seed)) == expected_seed_sha256 and seed["case"] == _CASE
          and seed["kind"] in ("artificial", "native") and seed["candidate_id"] == "d0004-t0001",
          "trusted seed identity mismatch")
    if seed["kind"] == "native":
        _check_native_manifest(seed, native_manifest, expected_qualification_sha256)
    else:
        _need(native_manifest is None and expected_qualification_sha256 is None, "foreign native qualification")
    _need(all(_digest(encode(seed[key])) == seed[digest] for key, digest in (
        ("controls_hex", "controls_sha256"), ("archive", "archive_sha256"), ("resources", "resources_sha256"),
    )), "seed component digests")
    result = _fields(
        json.loads(raw),
        "schema seed_sha256 profiles initializer common_target_si first_error capture",
    )
    _need(encode(result) == raw and result["schema"] == SCHEMA, "trial schema or canonical bytes")
    _need(result["seed_sha256"] == expected_seed_sha256, "trial refers to a different seed")
    profiles = result["profiles"]
    _need(type(profiles) is list and len(profiles) <= 2, "one ordered pair at most")
    states = [checked_boundaries(seed, row, profile) for row, profile in zip(profiles, (T2, T3))]
    t2 = states[0] if states else None
    target = _target(result, seed, t2[-1] if t2 is not None else None)
    if len(profiles) == 2:
        _need(t2 is not None and target is not None, "T3 before valid T2 and common phase")
    t3 = states[1] if len(states) == 2 else None
    complete = t2 is not None and t3 is not None
    first_error = result["first_error"]
    _need((first_error is None and complete) or (not complete and type(first_error) is dict),
          "inconsistent first error and completion")
    capture = _check_capture(seed, expected_seed_sha256, profiles, result["capture"], first_error, witness)
    agreement = None if not complete else _agreement(t2, t3)
    closure = None if target is None else [
        None if boundaries is None else (
            _under(boundaries[-1][:3], tuple(target[:3]), 1000.0)
            and _under(boundaries[-1][3:6], tuple(target[3:]), 0.01)
        ) for boundaries in (t2, t3)
    ]
    return {
        "status": "verified-evidence", "trial_sha256": expected_trial_sha256,
        "seed_sha256": expected_seed_sha256, "completed_pair": complete, "boundary_agreement": agreement,
        "closure_by_profile": closure, "capture": capture, "first_error": first_error,
        "physical_validation": False,
    }


def _check_native_manifest(
    seed: dict[str, Any], manifest: object, qualification: str | None,
) -> None:
    result = _fields(manifest, "schema qualification_sha256 head runtime sources forces")
    resource = seed["resources"]
    _need(
        result["schema"] == "ariadna-e33-native-manifest-v1"
        and type(result["head"]) is str and len(result["head"]) == 40
        and is_sha256(result["head"] + "0" * 24)
        and is_sha256(qualification)
        and resource["qualification_sha256"] == result["qualification_sha256"] == qualification,
        "native manifest or external qualification pin differs",
    )
    for section, role in (("runtime", "runtime"), ("sources", "source"), ("forces", "force_resources")):
        _need(_digest(encode(result[section])) == resource[f"{role}_sha256"],
              f"native manifest {section} digest")
    _need(resource["kind"] == "native" and resource["aberration"] == "NONE"
          and resource["kernels"] == seed["archive"]["kernels"]
          and result["forces"]["model"] == resource["force_model"]
          and result["forces"]["coverage"] == resource["coverage"]
          and result["forces"]["kernels"] == resource["kernels"], "native force/coverage identity")
    for field in result["sources"].values():
        _need(is_sha256(field), "native source checksum")
    epochs = _words(seed["epochs_tdb_s_hex"], 4)
    for role, name, epoch in (("moon_state", "Moon", epochs[0]), ("mars_state", "Mars", epochs[3])):
        state = resource[role]
        _need((state["body"], state["origin"], state["orientation"]) == (name, "SSB", "J2000")
              and _word(state["epoch_tdb_s"]["binary64"]) == epoch, f"exact {name} resource identity")
        _need(all(_word(word["binary64"]).hex() == word["binary64"]
                  for word in state["position_m"] + state["velocity_m_s"]), "geometric state words")


def _check_capture(
    seed: dict[str, Any], seed_sha: str, profiles: list[dict[str, Any]],
    capture: object, failure: dict[str, Any] | None, witness: bytes | None,
) -> dict[str, Any]:
    row = _fields(capture, "status admissions sidecar_sha256 first_error custody_error")
    status = row["status"]
    admissions = row["admissions"]
    _need(type(admissions) is list and len(admissions) <= 4, "capture window count")
    _need(row["first_error"] is None or encode(row["first_error"]) == encode(failure),
          "first capture-path error not retained")
    by_scope: dict[tuple[int, int], dict[str, Any]] = {}
    for value in admissions:
        _need(type(value) is dict, "malformed capture admission")
        evaluation = value.get("evaluation_ordinal")
        arc = value.get("arc")
        _need(type(evaluation) is int and 0 <= evaluation < len(profiles)
              and arc in ("departure-burn", "arrival-burn"), "impossible armed window")
        index = _ARCS.index(arc)
        profile = profiles[evaluation]
        _need(value.get("profile") == profile["profile"] and value.get("inputs_sha256") == seed_sha
              and value.get("candidate_id") == seed["candidate_id"]
              and value.get("command_sha256") == seed["controls_sha256"], "armed seed identity")
        scope = (evaluation, index)
        _need(scope not in by_scope and (not by_scope or scope > max(by_scope)), "capture window order")
        by_scope[scope] = value
        _admitted_frame(value)
        if seed["kind"] == "native":
            _need(value["schema"] == "ariadna-e33-tnw-admission-v2",
                  "native trial did not attest first readable ignition state")
            if index == 0:
                moon = seed["resources"]["moon_state"]
                _need(value["binding"]["central_reference_si_hex"] == [
                    item["binary64"] for item in moon["position_m"] + moon["velocity_m_s"]
                ], "departure runtime center differs from frozen geometric Moon")
        binding = value["binding"]
        _need(binding["qualification_sha256"] == seed["resources"]["qualification_sha256"],
              "capture qualification identity")
        arcs = profile["origin_ledger"]["arcs"]
        if index < len(arcs):
            origin = arcs[index]
            _need(
                binding.get("origin_name") == origin["origin_name"]
                and binding.get("origin_si_hex") == origin["origin_position_m_hex"] + ["0x0.0p+0"] * 3
                and binding.get("epoch_tdb_s_hex") == origin["initial_epoch_tdb_s_hex"]
                and binding.get("initial_local_si_hex") == origin["initial_local_state_si_hex"][:6],
                "capture origin differs from the native ledger",
            )
        else:
            _need(failure is not None, "armed capture outside attempted arcs")

    for index, profile in enumerate(profiles):
        if profile["outcome"] == "completed":
            _need((index, 0) in by_scope and (index, 2) in by_scope, "completed profile was not armed")
    digest = row["sidecar_sha256"]
    custody_error = row["custody_error"]
    basis = failure.get("basis_refusal") if failure is not None else None
    if status in ("captured", "capture-error"):
        _need(failure is not None and bool(by_scope) and failure.get("native_arc_started") is True,
              "capture attempt missing actual refusal/dispatch")
        scope = max(by_scope)
        last = by_scope[scope]
        _need((failure.get("profile"), failure.get("arc")) == (last["profile"], last["arc"]),
              "capture attempt not from the original failing arc")
        failed_profile = profiles[scope[0]]
        _need(failed_profile["outcome"] == "aborted"
              and failed_profile["completed_arcs"] == scope[1]
              and len(failed_profile["origin_ledger"]["arcs"]) == scope[1] + 1
              and len(profiles) == scope[0] + 1, "another arc or profile ran after first refusal")
        _check_partial_refusal(seed, failed_profile, failure, scope[1])
        _need(type(basis) is dict and (basis.get("profile"), basis.get("arc")) == (last["profile"], last["arc"])
              and basis.get("type") == "ValueError" and type(basis.get("callback_ordinal")) is int
              and basis["callback_ordinal"] >= 0 and bool(basis.get("predicate")) and bool(basis.get("message")),
              "capture attempt missing original basis refusal")
        if status == "capture-error":
            _need(witness is None and digest is None and custody_error is None, "uncustodied sidecar")
            return {"status": "incomplete-capture"}
        _need(is_sha256(digest), "missing published digest")
        if custody_error is not None:
            _need(witness is None and type(custody_error) is str and bool(custody_error), "invalid custody error")
            return {"status": "incomplete-capture", "custody_error": custody_error}
        _need(witness is not None, "published sidecar missing")
        audited = audit_witness(witness, expected_sha256=digest, expected_admission=last)
        _need(audited["status"] == "reproduced", "TNW witness could not be independently reproduced")
        refused = audited["first_refusal"]
        _need(basis == {
            **refused, "profile": last["profile"], "arc": last["arc"],
            "callback_ordinal": audited["invocation"]["callback_ordinal"],
        }, "witness does not reproduce an original exception")
        return {"status": "witnessed-first-refusal", "audit": audited}

    _need(witness is None and digest is None and custody_error is None and basis is None,
          "uncustodied sidecar or inconsistent consumed basis refusal")
    if status == "not-reached":
        _need(not admissions and failure is not None, "claimed unarmed completion")
        return {"status": "not-reached"}
    _need(status == "armed" and bool(admissions), "invalid capture disposition")
    return {"status": "no-observed-refusal" if failure is None else "no-eligible-witness"}



def _check_partial_refusal(
    seed: dict[str, Any], profile: dict[str, Any], failure: dict[str, Any], failed_arc: int,
) -> None:
    labels = ("departure-ignition", "departure-cutoff", "arrival-ignition")
    state = seed["initial_state_si_hex"]
    mass = seed["initial_mass_kg_hex"]
    expected = []
    for index in range(failed_arc + 1):
        expected.append({
            "label": labels[index], "epoch_tdb_s_hex": seed["epochs_tdb_s_hex"][index],
            "state_si_hex": state, "mass_kg_hex": mass,
        })
        if index < failed_arc:
            arc = profile["origin_ledger"]["arcs"][index]
            origin = _words(arc["origin_position_m_hex"], 3)
            terminal = _words(arc["terminal_local_state_si_hex"], 7)
            state = _hex([*(x + y for x, y in zip(origin, terminal[:3], strict=True)), *terminal[3:6]])
            mass = terminal[-1].hex()
    _need(failure.get("partial_boundaries") == expected, "first refusal partial boundaries differ from ledger")
    causes = failure.get("causes")
    _need(type(causes) is list and bool(causes) and all(
        type(row) is dict and set(row) == {"type", "message"} and type(row["type"]) is str
        and bool(row["type"]) and type(row["message"]) is str for row in causes
    ) and profile["reason"].endswith(causes[0]["message"]), "missing original exception chain")

def check_process(path: Path, expected_sha256: str, qualification: str) -> dict[str, Any]:
    """Independently verify child exit, scope ordering, and exclusive file custody."""
    raw = path.read_bytes()
    _need(_digest(raw) == expected_sha256 and is_sha256(qualification), "process or qualification pin mismatch")
    result = _fields(json.loads(raw), "schema qualification_sha256 files_sha256 child_exit child_signal elapsed_s")
    _need(result["schema"] == "ariadna-e33-native-process-v1" and encode(result) == raw
          and result["qualification_sha256"] == qualification, "process qualification identity")
    files = result["files_sha256"]
    directory = path.parent
    allowed = {
        "request.json", "worker.json", "worker-error.json", "seed.json", "native-manifest.json",
        "t2-entered.json", "t3-entered.json", "t2-profile.json", "t3-profile.json",
        "tnw-refusal.json", "trial.json", "stdout.log", "stderr.log",
    }
    _need(type(files) is dict and {"request.json", "stdout.log", "stderr.log"} <= files.keys() <= allowed,
          "process file inventory")
    for name, digest in files.items():
        artifact = directory / name
        _need(not artifact.is_symlink() and is_sha256(digest) and file_sha256(artifact) == digest,
              f"custody digest differs for {name}")
    request = json.loads((directory / "request.json").read_bytes())
    _need(request["schema"] == "ariadna-e33-native-request-v1"
          and request["qualification_sha256"] == qualification
          and request["candidate_id"] == "d0004-t0001" and is_sha256(request["archive_sha256"]),
          "native process request identity")
    code, signal, elapsed = result["child_exit"], result["child_signal"], result["elapsed_s"]
    _need(((type(code) is int and code >= 0 and signal is None)
           or (code is None and type(signal) is int and signal > 0))
          and type(elapsed) in (float, int) and math.isfinite(elapsed) and elapsed >= 0,
          "child exit/signal and elapsed time")
    _need((code == 0) == ("trial.json" in files), "child process result and trial custody disagree")
    for slot, profile in (("t2", T2), ("t3", T3)):
        entry, body = f"{slot}-entered.json", f"{slot}-profile.json"
        if entry in files:
            _need("seed.json" in files and "native-manifest.json" in files and json.loads(
                (directory / entry).read_bytes()
            ) == {"profile": profile, "seed_sha256": files["seed.json"]}, f"{slot} dispatch custody")
        if body in files:
            _need(entry in files and json.loads((directory / body).read_bytes())["profile"] == profile,
                  f"{slot} result custody")
    if "t3-entered.json" in files:
        _need("t2-profile.json" in files and json.loads(
            (directory / "t2-profile.json").read_bytes()
        )["outcome"] == "completed", "T3 entered before completed T2")
    if "trial.json" in files:
        trial = json.loads((directory / "trial.json").read_bytes())
        _need(trial["seed_sha256"] == files["seed.json"], "trial process seed digest")
        _need(trial["profiles"] == [
            json.loads((directory / f"{slot}-profile.json").read_bytes())
            for slot in ("t2", "t3") if f"{slot}-profile.json" in files
        ], "trial does not reproduce independently persisted profile rows")
    return {"status": "verified-process-custody", "process_sha256": expected_sha256,
            "child_exit": code, "child_signal": signal, "trial_retained": "trial.json" in files}


def main(argv: list[str] | None = None) -> int:
    """Audit frozen evidence in a fresh process, with external SHA-256 pins."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path)
    parser.add_argument("--seed-sha256")
    parser.add_argument("--trial", type=Path)
    parser.add_argument("--trial-sha256")
    parser.add_argument("--process", type=Path)
    parser.add_argument("--process-sha256")
    parser.add_argument("--witness", type=Path)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--native-manifest", type=Path)
    parser.add_argument("--qualification-sha256")
    args = parser.parse_args(argv)
    try:
        process = None
        if args.process is not None:
            process = check_process(args.process, args.process_sha256, args.qualification_sha256)
            if not process["trial_retained"]:
                _need(args.trial is None and args.seed is None, "failed child cannot claim propagated results")
                with args.receipt.open("xb") as stream:
                    stream.write(encode(process))
                return 0
            process_files = json.loads(args.process.read_bytes())["files_sha256"]
            for role, expected in (("seed", args.seed_sha256), ("trial", args.trial_sha256)):
                _need(getattr(args, role) == args.process.parent / f"{role}.json"
                      and expected == process_files[f"{role}.json"], f"process {role} pin")
            _need(args.native_manifest == args.process.parent / "native-manifest.json"
                  and ((args.witness is None and "tnw-refusal.json" not in process_files)
                       or args.witness == args.process.parent / "tnw-refusal.json"), "process artifact selection")
        _need(args.seed is not None and args.trial is not None
              and is_sha256(args.seed_sha256) and is_sha256(args.trial_sha256), "seed and trial pins required")
        seed_raw = args.seed.read_bytes()
        seed = json.loads(seed_raw)
        _need(encode(seed) == seed_raw, "seed is not canonical")
        witness = None
        if args.witness is not None:
            with args.witness.open("rb") as stream:
                witness = stream.read(MAX_BYTES + 1)
            _need(len(witness) <= MAX_BYTES, "oversized witness")
        result = audit_trial(
            args.trial.read_bytes(), seed=seed, expected_seed_sha256=args.seed_sha256,
            expected_trial_sha256=args.trial_sha256, witness=witness,
            native_manifest=json.loads(args.native_manifest.read_bytes()) if args.native_manifest else None,
            expected_qualification_sha256=args.qualification_sha256,
        )
        with args.receipt.open("xb") as stream:
            stream.write(encode(result if process is None else result | {"process": process}))
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError, IndexError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
