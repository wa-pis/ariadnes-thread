"""One isolated E40 campaign; audit saved evidence before dispatching a correction."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import time

from . import response
from .anchor import E39, PROFILE_GATES, need, saved, seam
from .branch import Trial, audit_trial, checked_base, fly, make_trial
from .response import Probe
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33 import native
from ..research_e33.admission import load_archive
from ..research_e36.trial import CaseData, decode
from ..research_e37.inputs import read
from ..research_e38.evidence import verify_context
from ..research_e38.__main__ import FAILURES, write

SCHEMA = "ariadna-e40-seam-qualification-v1"
BASE = Path("docs/adr/experiments/0442-seam-baseline.json")


def files(root: Path, *, except_names: tuple[str, ...] = ()) -> dict[str, str]:
    return {
        str(p.relative_to(root)): file_sha256(p)
        for p in sorted(root.rglob("*"))
        if p.is_file() and str(p.relative_to(root)) not in except_names
    }


def admit_saved(repo: Path) -> tuple[CaseData, CaseData, list[Trial]]:
    """Cheap proof and admissible plan, without native construction or solver."""
    anchor = saved(repo)
    need(
        encode(anchor) == (repo / BASE).read_bytes(),
        "stored seam operands or signed residual differ",
    )
    base = read(repo / "docs/adr/experiments/0441/inputs.json")["base"]
    trials = []
    for p in response.plan():
        trial = make_trial(p, anchor, base)
        need(trial is not None, f"preflight control refusal: {p.name}")
        if trial is None:
            raise AssertionError("unreachable")
        trials.append(trial)
    need(len({(*t.controls, t.phase_rad) for t in trials}) == 29, "collapsed stencil")
    for axis, epoch in ((2, 1), (5, 3)):
        for width in range(2):
            at = 1 + axis * 4 + width * 2
            need(
                trials[at].epochs[epoch] != trials[at + 1].epochs[epoch],
                "represented duration perturbation collapsed",
            )
    return anchor, base, trials


def repeat_ok(anchor: CaseData, actual: CaseData) -> bool:
    if actual["status"] != "complete" or not actual["eligible"]:
        return False
    old = anchor["states"]["T2"]
    for key in ("left_state_hex", "right_state_hex"):
        check = seam(actual[key], old[key])
        if not all(
            check[k] <= gate
            for k, gate in zip(
                ("position_m", "speed_m_s", "mass_kg"), PROFILE_GATES, strict=True
            )
        ):
            return False
    return True


def audit_rows(root: Path, repo: Path, *, gate: bool) -> CaseData:
    """Reconstruct role order and step decisions from raw independent process inputs."""
    anchor, old, trials = admit_saved(repo)
    req = read(root / "request.json")
    data = read(root / "base.json")
    base = data["base"]
    need(
        req["stage"] == "E40.3"
        and is_sha256(req["qualification_sha256"])
        and data["baseline_sha256"] == file_sha256(repo / BASE),
        "archived run identity differs",
    )
    verify_context(base, old["saved"], req["qualification_sha256"])
    actual_m2 = load_archive(repo).candidate.arrival_v_infinity_m_s
    rows = []
    directories = set()
    for p, t in zip(response.plan(), trials, strict=True):
        directory = root / "rows" / p.name
        directories.add(directory)
        need(
            encode(read(directory / "trial.json")) == encode(t.record()),
            "saved trial coordinates differ",
        )
        row = audit_trial(t, base, directory, actual_m2)
        rows.append(row | {"id": p.name})
        if row["status"] != "complete" or (
            p.name == "baseline" and not repeat_ok(anchor, row)
        ):
            break
    result: CaseData = {
        "rows": rows,
        "model": None,
        "proposal": None,
        "outcome": "baseline-refused" if len(rows) == 1 else "probe-refused",
        "step": None,
        "attempted_arcs": None,
        "orbit_closure": False,
    }
    if len(rows) == 29 and rows[-1]["status"] == "complete":
        result["model"] = response.diagnostics(anchor, rows)
        z = (
            response.proposal(rows, result["model"])
            if gate
            else response.prediction(
                rows, result["model"], read(root / "gate.json")["proposal"]
            )
        )
        result.update(proposal=z, outcome=z["reason"])
        if z["admitted"]:
            offsets = decode(z["offset_hex"], 7)
            p = Probe("correction", offsets)
            trial = make_trial(p, anchor, base)
            if trial is None or any(trial == x for x in trials):
                z.update(admitted=False, reason="nonunique-or-inadmissible-trial")
                result["outcome"] = z["reason"]
            else:
                result["outcome"] = "proposal-eligible"
                if not gate:
                    directory = root / "rows" / p.name
                    directories.add(directory)
                    need(
                        encode(read(directory / "trial.json"))
                        == encode(trial.record()),
                        "frozen correction differs",
                    )
                    row = audit_trial(trial, base, directory, actual_m2)
                    result["step"] = response.step_result(
                        rows[0], row, result["model"], z
                    ) | {"physical_trial": row}
                    result["outcome"] = (
                        "first-step-confirmed"
                        if result["step"]["confirmed"]
                        else "first-step-refused"
                    )
    need(set((root / "rows").iterdir()) == directories, "unexpected physical dispatch")
    result["attempted_arcs"] = sum(row["attempted_arcs"] for row in rows) + (
        result["step"]["physical_trial"]["attempted_arcs"] if result["step"] else 0
    )
    need(result["attempted_arcs"] <= 120, "native budget exceeded")
    return result


def authenticate(repo: Path, receipt: Path, pin: str) -> CaseData:
    q = read(receipt)
    need(
        q.get("baseline_sha256") == file_sha256(repo / BASE)
        and q.get("source_receipts") == E39,
        "qualification does not bind E39 and the saved seam",
    )
    return native.authenticate(
        repo, receipt, pin, load_archive(repo).sha256, schema=SCHEMA
    )


def execute(root: Path, repo: Path, manifest: CaseData) -> None:
    anchor, _, trials = admit_saved(repo)
    archive = load_archive(repo)
    base = checked_base(repo, manifest, archive)
    write(
        root / "base.json", {"base": base, "baseline_sha256": file_sha256(repo / BASE)}
    )
    rows = root / "rows"
    rows.mkdir()
    for p, t in zip(response.plan(), trials, strict=True):
        directory = rows / p.name
        directory.mkdir()
        write(directory / "trial.json", t.record())
        fly(t, base, archive, manifest, directory)
        verdict = audit_trial(
            t, base, directory, archive.candidate.arrival_v_infinity_m_s
        )
        if verdict["status"] != "complete" or (
            p.name == "baseline" and not repeat_ok(anchor, verdict)
        ):
            break
    with (root / "gate.out").open("xb") as out, (root / "gate.err").open("xb") as err:
        subprocess.run(
            [
                sys.executable,
                "-IB",
                "-m",
                "space_nav.research_e40",
                "_gate",
                str(root),
                str(repo),
            ],
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=err,
            check=True,
        )
    gate = read(root / "gate.json")
    if gate["outcome"] != "proposal-eligible":
        return
    need(
        gate["digests"] == files(rows),
        "stencil bytes changed after independent admission",
    )
    t = make_trial(
        Probe("correction", decode(gate["proposal"]["offset_hex"], 7)), anchor, base
    )
    need(t is not None, "audited proposal no longer admissible")
    if t is None:
        raise AssertionError("unreachable")
    directory = rows / "correction"
    directory.mkdir()
    write(directory / "trial.json", t.record())
    fly(t, base, archive, manifest, directory)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("saved", "inventory", "preflight", "run", "audit", "_gate")
    )
    parser.add_argument("output", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", nargs="?", type=Path)
    parser.add_argument("pin", nargs="?")
    args = parser.parse_args()
    root, repo = args.output.resolve(), args.repo.resolve(strict=True)
    if not sys.flags.isolated or root.is_relative_to(repo):
        parser.error("requires isolated Python and output outside the checkout")
    if args.mode == "saved":
        anchor, _, trials = admit_saved(repo)
        write(root, {"anchor": anchor, "trials": [t.record() for t in trials]})
        return
    if args.mode == "inventory":
        write(
            root,
            {
                "inputs": native.qualification_inputs(repo),
                "archive_sha256": load_archive(repo).sha256,
                "source_receipts": E39,
                "baseline_sha256": file_sha256(repo / BASE),
            },
        )
        return
    if args.mode == "_gate":
        gate = audit_rows(root, repo, gate=True)
        write(root / "gate.json", gate | {"digests": files(root / "rows")})
        return
    if args.mode == "audit":
        process = read(root / "process.json")
        need(
            process["status"] == "returned"
            and files(root, except_names=("process.json",)) == process["digests"],
            "missing or altered campaign evidence",
        )
        verdict = audit_rows(root, repo, gate=False)
        gate = read(root / "gate.json")
        keys = ("rows", "model", "proposal")
        expected = files(root / "rows")
        expected = {
            k: v for k, v in expected.items() if not k.startswith("correction/")
        }
        need(
            encode({k: gate[k] for k in keys}) == encode({k: verdict[k] for k in keys})
            and gate["digests"] == expected
            and (gate["outcome"] == "proposal-eligible")
            == (verdict["step"] is not None),
            "gate and final replay diverge",
        )
        write(
            root / "audit.json",
            verdict | {"physical_validation": False, "elapsed_s": process["elapsed_s"]},
        )
        return
    if args.qualification is None or not is_sha256(args.pin):
        parser.error("explicit qualified receipt and digest required")
    manifest = authenticate(repo, args.qualification.resolve(strict=True), args.pin)
    if args.mode == "preflight":
        _, _, trials = admit_saved(repo)
        base = checked_base(repo, manifest, load_archive(repo))
        write(
            root,
            {
                "qualification_sha256": args.pin,
                "head": manifest["head"],
                "attempted_arcs": 0,
                "stencil_trials": len(trials),
                "force_sha256": base["seed"]["resources"]["force_resources_sha256"],
            },
        )
        return
    root.mkdir()
    write(root / "request.json", {"stage": "E40.3", "qualification_sha256": args.pin})
    start, status = time.monotonic(), "process-error"
    try:
        execute(root, repo, manifest)
        status = "returned"
    except FAILURES as error:
        write(
            root / "first-error.json",
            {"type": type(error).__name__, "message": str(error)},
        )
        raise
    finally:
        write(
            root / "process.json",
            {
                "status": status,
                "elapsed_s": time.monotonic() - start,
                "digests": files(root),
            },
        )


if __name__ == "__main__":
    main()
