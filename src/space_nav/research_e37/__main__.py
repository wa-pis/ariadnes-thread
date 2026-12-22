"""One fixed E37 campaign; independent gate and final audit run cold."""

from __future__ import annotations

import argparse
from collections.abc import Callable
import gzip
from pathlib import Path
import subprocess
import sys
import time

from . import flight, inputs, report, verify
from .. import research_orbit_goal as orbit
from ..errors import EphemerisError, TrajectoryRefinementError, TransferSearchError
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33 import native
from ..research_e33.admission import ArchiveAdmission, load_archive
from ..research_e36.trial import CaseData, archived_seed, checked_seed, decode, words

MODULE = "space_nav.research_e37"
SCHEMA = "ariadna-e37-qualification-v1"
FAILURES = (ValueError, RuntimeError, TypeError, OSError, ArithmeticError, subprocess.SubprocessError,
            EphemerisError, TrajectoryRefinementError, TransferSearchError)


def write(path: Path, value: object) -> None:
    _publish(path, encode(value))


def _authorize(repo: Path, qualification: Path, pin: str, archive: ArchiveAdmission) -> CaseData:
    result = native.authenticate(repo, qualification, pin, archive.sha256, schema=SCHEMA)
    q = inputs.read(qualification)
    inputs.require(q["E36_pins"] == inputs.PINS and q["resource_preflight_passed"] is True,
                   "qualification does not admit the verified A-9 archive and resource preflight")
    return result


def preflight(repo: Path, archive: ArchiveAdmission, manifest: CaseData) -> tuple[native.NativeSetup, CaseData]:
    """Check real kernels and ideal M2 operands before the first spacecraft arc."""
    saved, archived = inputs.anchor(repo), archived_seed(repo)
    setup = native.prepare(archive, manifest)
    checked_seed(archived, setup.seed)
    bundle = {"seed": setup.seed.as_record(), "manifest": setup.manifest,
              "saved": saved, "ideal_m2": inputs.ideal_m2(saved)}
    verify.verify_inputs(bundle, saved, archived, manifest["qualification_sha256"])
    return setup, bundle


def _invoke(mode: str, directory: Path, repo: Path, *args: str) -> None:
    with (directory / f"{mode}.out").open("xb") as out, (directory / f"{mode}.err").open("xb") as err:
        result = subprocess.run([sys.executable, "-IB", "-m", MODULE, mode, str(directory), str(repo), *args],
                                stdin=subprocess.DEVNULL, stdout=out, stderr=err, check=False)
    write(directory / f"{mode}-process.json", {"returncode": result.returncode})
    result.check_returncode()


def _phase(t2: CaseData, arcs: list[CaseData], bundle: CaseData) -> CaseData:
    result: CaseData = {"trace": None, "target": None, "error": None}
    if t2["status"] != "complete":
        return result
    trace: CaseData = {}
    result["trace"] = trace
    endpoint = decode(arcs[-1]["end"], 7)[:6]
    try:
        goal = orbit.from_record(bundle["seed"]["goal"])
        orbit.initialize(goal, endpoint, trace=trace)
        target, _ = orbit.target(goal, trace["selected_phase_rad"])
        result["target"] = words(tuple(target))
    except (TypeError, ValueError, ArithmeticError, RuntimeError) as fault:
        result["error"] = {"type": type(fault).__name__, "message": str(fault)}
    return result


def _sequence(dispatch: Callable[[str], None], gate: Callable[[], bool]) -> None:
    dispatch("T2")
    if gate():
        dispatch("T3")


def _worker(directory: Path, repo: Path, qualification: Path, pin: str) -> None:
    archive = load_archive(repo)
    manifest = _authorize(repo, qualification, pin, archive)
    setup, bundle = preflight(repo, archive, manifest)
    write(directory / "inputs.json", bundle)

    def dispatch(role: str) -> None:
        actual = setup if role == "T2" else native.prepare(archive, manifest)
        inputs.require(actual.seed.as_record() == bundle["seed"] and actual.manifest == bundle["manifest"],
                       "profile environment differs from the frozen bundle")
        path = directory / role
        path.mkdir()
        profile = inputs.PROFILES[inputs.ROLES.index(role)]
        write(path / "entered.json", {"profile": profile, "command": bundle["saved"]["controls_hex"]})
        arcs: list[CaseData] = []

        def retain_arc(index: int, record: CaseData) -> None:
            _publish(path / f"arc-{index}.json.gz", gzip.compress(encode(record), mtime=0))
            arcs.append(record)

        measured = flight.evaluate(actual, bundle["saved"], profile, path, retain_arc)
        write(path / "profile.json", measured)
        if role == "T2":
            write(directory / "phase.json", _phase(measured, arcs, bundle))

    def gate() -> bool:
        _invoke("_gate", directory, repo)
        return inputs.read(directory / "gate.json")["eligible"] is True

    _sequence(dispatch, gate)


def _review(directory: Path, repo: Path, *, preliminary: bool) -> None:
    request = inputs.read(directory / "request.json")
    pin = request["qualification_sha256"]
    inputs.require(is_sha256(pin) and request["stage"] == "E37.3", "invalid request identity")
    if not preliminary:
        receipt = inputs.read(directory / "process.json")
        inputs.require(receipt["status"] == "returned" and set(receipt["digests"]) == {
            str(p.relative_to(directory)) for p in directory.rglob("*") if p.is_file() and p.name != "process.json"
        } and all(file_sha256(directory / name) == sha for name, sha in receipt["digests"].items()),
            "process failure or evidence changed")
    saved = inputs.anchor(repo)
    bundle = inputs.read(directory / "inputs.json")
    verify.verify_inputs(bundle, saved, archived_seed(repo), pin)
    roles = {"T2": verify.read_role(directory / "T2", bundle, "T2")}
    for role, expected in zip(inputs.ROLES, inputs.PROFILES, strict=True):
        entry = directory / role / "entered.json"
        if entry.exists():
            inputs.require(inputs.read(entry) == {"profile": expected, "command": saved["controls_hex"]},
                           "exclusive profile entry differs")
    phase = inputs.read(directory / "phase.json")
    target = verify.phase_target(phase, bundle, roles["T2"][0])
    gate = {"eligible": target is not None, "target": phase["target"],
            "T2_sha256": file_sha256(directory / "T2" / "profile.json"),
            "phase_sha256": file_sha256(directory / "phase.json")}
    if preliminary:
        inputs.require(not (directory / "T3").exists(), "T3 entered before gate")
        write(directory / "gate.json", gate)
        return
    inputs.require(inputs.read(directory / "gate.json") == gate, "pre-dispatch gate differs")
    inputs.require({p.name for p in directory.iterdir() if p.is_dir()} == ({"T2", "T3"} if gate["eligible"] else {"T2"}),
                   "unexpected or missing profile role")
    if gate["eligible"]:
        roles["T3"] = verify.read_role(directory / "T3", bundle, "T3")
    pair = verify.paired(roles["T2"][0], roles["T3"][0]) if "T3" in roles else []
    final: CaseData = {"status": "verified-evidence", "profiles": {}, "profile_differences": pair,
                       "numerical_agreement": len(pair) == 5 and all(x["pass"] for x in pair),
                       "target": phase["target"], "phase_error": phase["error"],
                       "phase_rad": phase["trace"]["selected_phase_rad"] if target is not None else None,
                       "attempted_arcs": sum(r[0]["attempted_arcs"] for r in roles.values()),
                       "physical_validation": False}
    inputs.require(final["attempted_arcs"] <= 8, "arc limit exceeded")
    for role, (summary, arcs) in roles.items():
        final["profiles"][role] = summary | report.observations(arcs, bundle, target)
    report.render(directory, {role: item[1] for role, item in roles.items()}, bundle, pair)
    write(directory / "audit.json", final)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inventory", "saved", "preflight", "run", "audit", "_worker", "_gate"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", type=Path, nargs="?")
    parser.add_argument("sha256", nargs="?")
    args = parser.parse_args()
    directory, repo = args.directory.resolve(), args.repo.resolve(strict=True)
    if not sys.flags.isolated or directory.is_relative_to(repo):
        parser.error("requires isolated CPython and output outside the checkout")
    if args.mode == "saved":
        write(directory, inputs.anchor(repo))
        return
    if args.mode == "inventory":
        write(directory, {"inputs": native.qualification_inputs(repo), "archive_sha256": load_archive(repo).sha256,
                          "E36_pins": inputs.PINS})
        return
    if args.mode == "preflight":
        trial_manifest = {"schema": "ariadna-e33-native-manifest-v1", "qualification_sha256": "0" * 64,
                          "head": native._git(repo, "rev-parse", "HEAD").decode().strip(),
                          **native.qualification_inputs(repo)}
        _, bundle = preflight(repo, load_archive(repo), trial_manifest)
        write(directory, {"scope": "resource-only", "attempted_arcs": 0, "inputs": bundle})
        return
    if args.mode in ("audit", "_gate"):
        _review(directory, repo, preliminary=args.mode == "_gate")
        return
    if args.qualification is None or not is_sha256(args.sha256):
        parser.error("an explicit qualified receipt and digest are required for native dispatch")
    qualification, pin = args.qualification.resolve(strict=True), args.sha256
    if args.mode == "_worker":
        inputs.require(inputs.read(directory / "request.json")["qualification_sha256"] == pin,
                       "worker requires the original request")
        write(directory / "worker-entered.json", {"qualification_sha256": pin})
        began = time.monotonic()
        try:
            _worker(directory, repo, qualification, pin)
        except FAILURES as error:
            write(directory / "worker-error.json", {"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            write(directory / "worker-time.json", {"elapsed_s": time.monotonic() - began})
        return
    _authorize(repo, qualification, pin, load_archive(repo))
    directory.mkdir()
    write(directory / "request.json", {"qualification_sha256": pin, "stage": "E37.3"})
    status = "process-error"
    try:
        _invoke("_worker", directory, repo, str(qualification), pin)
        status = "returned"
    finally:
        write(directory / "process.json", {"status": status, "digests": {
            str(p.relative_to(directory)): file_sha256(p) for p in sorted(directory.rglob("*")) if p.is_file()
        }})


if __name__ == "__main__":
    main()
