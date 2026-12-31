"""One fixed E38 anchor. Retained work requires the committed qualification."""

from __future__ import annotations

import argparse
import gzip
from pathlib import Path
import subprocess
import sys
import time

from . import evidence as ev, flight
from .. import trajectory as physical
from ..errors import EphemerisError, TrajectoryRefinementError, TransferSearchError
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33 import native
from ..research_e33.admission import load_archive
from ..research_e36.trial import CaseData, checked_seed, decode, mass_rate
from ..research_e37.inputs import read

MODULE = "space_nav.research_e38"
SCHEMA = "ariadna-e38-qualification-v1"
FAILURES = (ValueError, KeyError, TypeError, ArithmeticError, RuntimeError, OSError, subprocess.SubprocessError,
            EphemerisError, TrajectoryRefinementError, TransferSearchError)


def write(path: Path, payload: object) -> None:
    _publish(path, encode(payload))


def invoke(mode: str, root: Path, repo: Path, *args: str) -> None:
    with (root/f"{mode}.out").open("xb") as out, (root/f"{mode}.err").open("xb") as err:
        result = subprocess.run([sys.executable, "-IB", "-m", MODULE, mode, str(root), str(repo), *args],
                                stdin=subprocess.DEVNULL, stdout=out, stderr=err, check=False)
    write(root/f"{mode}-process.json", {"returncode": result.returncode})
    result.check_returncode()


def authorized(repo: Path, qualification: Path, pin: str) -> CaseData:
    archive = load_archive(repo)
    manifest = native.authenticate(repo, qualification, pin, archive.sha256, schema=SCHEMA)
    receipt = read(qualification)
    ev.need(receipt["E37_pins"] == ev.PINS and receipt["controlled_reverse_live_passed"] is True,
            "receipt does not bind qualified E38 reverse propagation and E37 evidence")
    return manifest


def native_plan(repo: Path, manifest: CaseData) -> tuple[native.NativeSetup, CaseData]:
    saved = ev.anchor(repo)
    setup = native.prepare(load_archive(repo), manifest)
    checked_seed(saved["original"], setup.seed)
    controls = decode(saved["saved"]["controls_hex"], 6)
    direction = physical._direction_tnw_from_angles(*controls[3:5])
    return setup, ev.freeze(saved, setup.seed.as_record(), setup.manifest,
                            mass_rate(setup.seed.scenario.spacecraft), direction[0])


def read_leg(root: Path, context: CaseData, role: str, leg: str, entry: list[str]) -> CaseData:
    folder = root/role/leg
    return ev.check_leg(ev.compressed(folder/"arc.json.gz"), context, role, leg, entry, folder/"tnw-refusal.json")


def assess_role(root: Path, context: CaseData, role: str, frozen: list[str] | None) -> CaseData:
    reverse = read_leg(root, context, role, "reverse", context["cutoff"])
    right = reverse["end"]
    pair = ev.compare(right, frozen) if right is not None and frozen is not None else None
    eligible = right is not None and (pair is None or pair["pass"] is True)
    ev.need({path.name for path in (root/role).iterdir()} == ({"reverse", "forward"} if eligible else {"reverse"}),
            "missing forward check or extra dispatch")
    forward = read_leg(root, context, role, "forward", frozen or right) if eligible else None
    end = forward["end"] if forward is not None else None
    observed = ev.compare(end, context["cutoff"]) if end is not None else None
    return {"reverse": reverse, "forward": forward, "reverse_parity": pair, "round_trip": observed,
            "round_trip_pass": observed is not None and observed["pass"] is True}


def execute(root: Path, repo: Path, qualification: Path, pin: str) -> None:
    manifest = authorized(repo, qualification, pin)
    setup, context = native_plan(repo, manifest)
    ev.verify_context(context, context["saved"], pin)
    write(root/"context.json", context)

    def perform(
        role: str, leg: str, entry: list[str], prepared: native.NativeSetup | None = None,
    ) -> CaseData:
        path = root/role/leg
        path.mkdir(parents=True)
        fresh = prepared or native.prepare(load_archive(repo), manifest)
        ev.need(fresh.seed.as_record() == context["seed"] and fresh.manifest == context["manifest"],
                "native leg environment differs")
        data = flight.evaluate(fresh, context, role, leg, entry, path)
        _publish(path/"arc.json.gz", gzip.compress(encode(data), mtime=0))
        return ev.check_leg(data, context, role, leg, entry, path/"tnw-refusal.json")

    # Each leg gets an unused body system so its first callback cannot read a stale state.
    first = perform("T2", "reverse", context["cutoff"], setup)
    if first["end"] is not None:
        perform("T2", "forward", first["end"])
    invoke("_gate", root, repo)
    gate = read(root/"gate.json")
    if gate["eligible"]:
        second = perform("T3", "reverse", context["cutoff"])
        if second["end"] is not None and ev.compare(second["end"], gate["frozen"])["pass"]:
            perform("T3", "forward", gate["frozen"])


def review(root: Path, repo: Path, *, preliminary: bool) -> None:
    request = read(root/"request.json")
    pin = request["qualification_sha256"]
    ev.need(is_sha256(pin) and request["stage"] == "E38.3", "invalid request identity")
    if not preliminary:
        receipt = read(root/"process.json")
        ev.need(receipt["status"] == "returned" and set(receipt["digests"]) == {
            str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and p.name != "process.json"
        } and all(file_sha256(root/name) == sha for name, sha in receipt["digests"].items()),
                "worker did not return intact evidence")
        ev.need(read(root/"_worker-process.json") == read(root/"_gate-process.json") == {"returncode": 0}
                and read(root/"worker-entered.json") == {"qualification_sha256": pin}
                and not (root/"worker-error.json").exists(), "successful cold process receipts are missing")
    context = read(root/"context.json")
    saved = ev.anchor(repo)
    ev.verify_context(context, saved, pin)
    t2 = assess_role(root, context, "T2", None)
    gate = {"eligible": t2["round_trip_pass"], "frozen": t2["reverse"]["end"] if t2["round_trip_pass"] else None,
            "T2_sha256": {str(p.relative_to(root)): file_sha256(p) for p in sorted((root/"T2").rglob("*")) if p.is_file()}}
    if preliminary:
        ev.need(not (root/"T3").exists(), "T3 entered before separate gate")
        write(root/"gate.json", gate)
        return
    ev.need(read(root/"gate.json") == gate and {p.name for p in root.iterdir() if p.is_dir()}
            == ({"T2", "T3"} if gate["eligible"] else {"T2"}), "real profile dispatch or gate differs")
    profiles = {"T2": t2}
    if gate["eligible"]:
        profiles["T3"] = assess_role(root, context, "T3", gate["frozen"])
    roles = tuple(profiles.values())
    observed = sum(row[leg]["attempted"] for row in roles for leg in ("reverse", "forward") if row[leg] is not None)
    radii = {s["body"]: s["guard_radius_m"] for s in context["manifest"]["forces"]["collision"]["surfaces"]}
    t = ev.tangent(saved["saved"]["controls_hex"])
    thrust = float.fromhex(context["seed"]["thrust_n_hex"])
    round_trip_pair = (ev.compare(profiles["T3"]["forward"]["end"], t2["forward"]["end"])
                       if len(roles) == 2 and profiles["T3"]["forward"] is not None
                       and profiles["T3"]["forward"]["end"] is not None else None)
    consistent = round_trip_pair is not None and round_trip_pair["pass"] and all(r["round_trip_pass"] for r in roles)
    geometries = [r["reverse"]["geometry"] for r in roles]
    local = [q["local_approach"] for q in geometries if q is not None]
    frames = {"position_unit": "m", "velocity_unit": "m/s", "mass_unit": "kg",
              "time": "TDB seconds since J2000", "retained_state_origin": "SSB", "orientation": "J2000",
              "approach_geometry_origin": "Mars"}
    reference = ev.mars_reference(context["manifest"]["forces"])
    write(root/"audit.json", {"status": "verified-evidence", "conventions": frames,
                             "tangential_fraction": t, "tangential_thrust_n": t*thrust,
                             "direction": "prograde" if t > 0 else "retrograde" if t < 0 else "transverse",
                             "E37_left_geometry": {role: ev.measure(s, context["seed"]["goal"], radii["Mars"], t, thrust,
                                                                  reference_radius_m=reference)
                                                   for role, s in saved["left"].items()}, "profiles": profiles,
                             "phase_rad": saved["phase_rad"], "attempted_arcs": observed,
                             "round_trip_pair": round_trip_pair, "numerical_round_trip": consistent,
                             "guarded_completion": len(roles) == 2 and all(r["forward"] is not None
                                 and r["forward"]["status"] == "complete" for r in roles),
                             "local_approach": local[0] if consistent and len(set(local)) == 1 else "undetermined",
                             "interplanetary_reachability": None})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("saved", "inventory", "run", "audit", "_worker", "_gate"))
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", type=Path, nargs="?")
    parser.add_argument("pin", nargs="?")
    args = parser.parse_args()
    root, repo = args.output.resolve(), args.repo.resolve(strict=True)
    if not sys.flags.isolated or root.is_relative_to(repo):
        parser.error("requires isolated CPython and output outside the checkout")
    if args.mode == "saved":
        saved = ev.anchor(repo)
        write(root, saved | {"tangential_fraction": ev.tangent(saved["saved"]["controls_hex"])})
        return
    if args.mode == "inventory":
        write(root, {"E37_pins": ev.PINS, "inputs": native.qualification_inputs(repo),
                     "archive_sha256": load_archive(repo).sha256})
        return
    if args.mode in ("audit", "_gate"):
        review(root, repo, preliminary=args.mode == "_gate")
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("an explicit qualified receipt and digest are required for native dispatch")
    qualification, pin = args.qualification.resolve(strict=True), args.pin
    if args.mode == "_worker":
        ev.need(read(root/"request.json") == {"stage": "E38.3", "qualification_sha256": pin},
                "worker request is not the original")
        write(root/"worker-entered.json", {"qualification_sha256": pin})
        began = time.monotonic()
        try:
            execute(root, repo, qualification, pin)
        except FAILURES as error:
            write(root/"worker-error.json", {"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            write(root/"worker-time.json", {"elapsed_s": time.monotonic()-began})
        return
    authorized(repo, qualification, pin)
    root.mkdir()
    write(root/"request.json", {"stage": "E38.3", "qualification_sha256": pin})
    status = "process-error"
    try:
        invoke("_worker", root, repo, str(qualification), pin)
        status = "returned"
    finally:
        write(root/"process.json", {"status": status, "digests": {
            str(p.relative_to(root)): file_sha256(p) for p in sorted(root.rglob("*")) if p.is_file()
        }})


if __name__ == "__main__":
    main()
