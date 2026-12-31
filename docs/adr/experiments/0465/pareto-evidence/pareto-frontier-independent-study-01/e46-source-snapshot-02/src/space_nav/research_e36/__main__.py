"""One private E36 campaign; retention and offline audit are separate processes."""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

from . import audit, trial as seed
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33 import native
from ..research_e33.admission import load_archive

SCHEMA = "ariadna-e36-qualification-v1"
MODULE = "space_nav.research_e36"


def _write(path: Path, record: object) -> None:
    _publish(path, encode(record))


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _inventory(path: Path) -> dict[str, Any]:
    return native.qualification_inputs(path) | {"archive_sha256": load_archive(path).sha256,
                                               "negative_seed_sha256": seed.ARCHIVED_SEED}


def _authorize(repo: Path, qualification: Path, pin: str) -> dict[str, Any]:
    archive = load_archive(repo)
    qualified = native.authenticate(repo, qualification, pin, archive.sha256, schema=SCHEMA)
    if _read(qualification).get("negative_seed_sha256") != seed.ARCHIVED_SEED:
        raise ValueError("qualification does not pin the E36 negative control")
    seed.archived_seed(repo)
    return qualified


def _invoke(mode: str, *args: str, directory: Path) -> None:
    with (directory / f"{mode}.out").open("xb") as out, (directory / f"{mode}.err").open("xb") as err:
        result = subprocess.run([sys.executable, "-IB", "-m", MODULE, mode, str(directory), *args],
                                stdin=subprocess.DEVNULL, stdout=out, stderr=err, check=False)
    _write(directory / f"{mode}-process.json", {"returncode": result.returncode})
    result.check_returncode()


def _role(directory: Path, profile: str, command: seed.Command) -> Path:
    return directory / (("T2-" if profile == seed.T2 else "T3-") + command.id)


def _worker(directory: Path, repo: Path, qualification: Path, pin: str) -> None:
    original = seed.archived_seed(repo)
    manifest = _authorize(repo, qualification, pin)
    archive = load_archive(repo)
    roster = seed.commands(original)
    if len({c.values for c in roster}) != 18:
        raise ValueError("18 unique commands required")
    vehicle = archive.scenario.spacecraft
    for command in roster:
        seed.admit_command(archive.candidate.candidate_id, vehicle, archive.candidate.departure_epoch_tdb_s,
                           archive.candidate.arrival_epoch_tdb_s, command)
    setup = native.prepare(archive, manifest)
    seed.checked_seed(original, setup.seed)
    reference = seed.freeze_reference(setup.seed)
    audit.check_reference(reference, original)
    _write(directory / "inputs.json", {"seed": setup.seed.as_record(), "negative_seed_sha256": seed.ARCHIVED_SEED,
        "reference": reference, "commands": [c.record() for c in roster], "manifest": setup.manifest})

    def dispatch(command: seed.Command, profile: seed.IntegrationProfileId, prepared: native.NativeSetup) -> str:
        path = _role(directory, profile, command)
        path.mkdir()
        _write(path / "entered.json", command.record() | {"profile": profile})
        data = seed.evaluate(prepared, command, profile, path)
        _publish(path / "row.json.gz", gzip.compress(encode(data), mtime=0))
        return data["status"]

    for i, command in enumerate(roster):
        # A fresh body graph prevents the previous engine/origin/readbacks from
        # affecting the next row. No other candidate or native case is prepared.
        actual = setup if i == 0 else native.prepare(archive, manifest)
        seed.checked_seed(original, actual.seed)
        if dispatch(command, seed.T2, actual) == "blocked":
            break
    _invoke("_shortlist", str(repo), directory=directory)
    result = _read(directory / "shortlist.json")
    if result["finalist"] is not None:
        finalist = next(c for c in roster if c.id == result["finalist"])
        actual = native.prepare(archive, manifest)
        seed.checked_seed(original, actual.seed)
        dispatch(finalist, seed.T3, actual)


def _load_row(path: Path) -> dict[str, Any]:
    raw = gzip.decompress((path / "row.json.gz").read_bytes())
    value = json.loads(raw)
    if not isinstance(value, dict) or encode(value) != raw:
        raise ValueError("row is not canonical")
    return value


def _verification(directory: Path, repo: Path, *, preliminary: bool) -> dict[str, Any]:
    original = seed.archived_seed(repo)
    data = _read(directory / "inputs.json")
    native_seed, reference, manifest = (data[key] for key in ("seed", "reference", "manifest"))
    for k in ("candidate_id", "epochs_tdb_s_hex", "initial_state_si_hex", "target_state_si_hex",
              "controls_hex", "archive_sha256", "thrust_n_hex", "isp_s_hex", "initial_mass_kg_hex",
              "dry_mass_kg_hex", "goal"):
        if native_seed[k] != original[k]:
            raise ValueError(f"saved input differs: {k}")
    if data["negative_seed_sha256"] != seed.ARCHIVED_SEED or seed.digest(manifest["forces"]) != original["resources"]["force_resources_sha256"]:
        raise ValueError("saved force resources or negative control differ")
    audit.check_reference(reference, original)
    surfaces = manifest["forces"]["collision"]["surfaces"]
    radii = {s["body"]: s["guard_radius_m"] for s in surfaces}
    roster = seed.commands(original)
    if data["commands"] != [c.record() for c in roster]:
        raise ValueError("grid was changed")
    scores, live_scores, rows, used = [], [], {}, set()

    def examine(command: seed.Command, profile: str) -> dict[str, Any] | None:
        path = _role(directory, profile, command)
        retained = _load_row(path)
        if _read(path / "entered.json") != command.record() | {"profile": profile}:
            raise ValueError("exclusive entry receipt disagrees")
        used.add(path.name)
        summary = audit.check_row(retained, command.record(), profile, native_seed, reference,
                                  radii, path / "tnw-refusal.json")
        measured = seed.score(retained, reference)
        if summary is not None:
            if measured is None or measured["eligible"] != summary["eligible"] or any(
                not math.isclose(a, b, rel_tol=1e-14, abs_tol=1e-10)
                for a, b in zip(measured["scores_m"], summary["scores_m"], strict=True)
            ):
                raise ValueError("independent score differs")
        if profile == seed.T2 and measured is not None:
            live_scores.append(measured)
        rows[path.name] = retained
        return summary

    blocked = False
    for command in roster:
        key = _role(directory, seed.T2, command).name
        value = examine(command, seed.T2)
        if value is not None:
            scores.append(value)
        if rows[key]["status"] == "blocked":
            blocked = True
            break
    ranks = [seed.rank(live_scores, i) for i in range(3)]
    independent = [[v["id"] for v in sorted(scores, key=lambda x: (
        x["scores_m"][i], x["position_m"], x["speed_m_s"], x["id"]))] for i in range(3)]
    if ranks != independent:
        raise ValueError("rank disagrees with audited ordering")
    eligible = {x["id"] for x in scores if x["eligible"]}
    finalist = next((name for name in ranks[1] if name in eligible), None) if not blocked else None
    outcome = {"finalist": finalist, "scores_t2": scores, "ranks": ranks, "blocked": blocked}
    if not preliminary:
        if _read(directory / "shortlist.json") != outcome:
            raise ValueError("selection differs from independent pre-T3 receipt")
        comparison = []
        confirmed = False
        if finalist is not None:
            command = next(c for c in roster if c.id == finalist)
            third = examine(command, seed.T3)
            if third is not None:
                comparison = audit.paired(rows["T2-"+finalist], rows["T3-"+finalist])
                confirmed = third["eligible"] and all(item["pass"] for item in comparison)
        if sum(row["attempted_arcs"] for row in rows.values()) > 38:
            raise ValueError("excess native arcs")
        outcome["guard_samples"] = {
            name: {arc["arc"]: {k: audit.sample_summary(arc[k], seed.decode(row["controls_hex"], 6),
                    powered=arc["arc"] == "departure-burn") if arc[k] is not None else None
                for k in ("last_admissible", "first_rejected", "lowest_sample")} for arc in row["arcs"]}
            for name, row in rows.items()
        }
        outcome.update(confirmed=confirmed, comparisons=comparison,
                       counts={"cases": len(rows), "arcs": sum(r["attempted_arcs"] for r in rows.values())})
    if used != {d.name for d in directory.iterdir() if d.is_dir()}:
        raise ValueError("unreviewed or out-of-order row directory")
    if not preliminary:
        _render(directory, rows, scores, float.fromhex(reference["start_tdb_s_hex"]))
    return outcome


def _render(directory: Path, rows: dict[str, Any], scores: list[dict[str, Any]], start: float) -> None:
    fields = ("position_m", "speed_m_s", "radial_m_s", "energy_j_kg", "mass_kg", "reserve_kg", "eligible")
    scored = {s["id"]: s for s in scores}
    sink = io.StringIO(newline="")
    writer = csv.writer(sink)
    writer.writerow(("case", "status", "arcs", "observed_min_altitude_m", "failure", *fields))
    traces: dict[str, list[tuple[float, float, float | None]]] = {}
    for name, row in rows.items():
        minima = []
        traces[name] = []
        for arc in row["arcs"]:
            command = seed.decode(row["controls_hex"], 6)
            def metrics(sample: dict[str, Any]) -> dict[str, Any]:
                return audit.sample_summary(sample, command, powered=arc["arc"] == "departure-burn")

            minima.extend(metrics(arc[key])["height_m"] for key in ("lowest_sample", "first_rejected")
                          if arc[key] is not None)
            samples = arc["history"] or sorted(
                arc["accepted_checks"] + ([arc["first_rejected"]] if arc["first_rejected"] is not None else []),
                key=lambda s: float.fromhex(s["epoch"]),
            )
            for s in samples:
                result = metrics(s)
                traces[name].append((float.fromhex(s["epoch"])-start, result["height_m"], result["energy_j_kg"]))
        score = scored.get(row["id"], {}) if row["profile"] == seed.T2 else {}
        writer.writerow((name, row["status"], row["attempted_arcs"], min(minima, default=None),
                         (row["error"] or {}).get("message"), *(score.get(k) for k in fields)))
    _publish(directory / "commands.csv", sink.getvalue().encode())
    for col, filename, label in ((1, "height.svg", "lunar spherical altitude (m)"), (2, "energy.svg", "lunar point-mass energy (J/kg)")):
        values = [p[col] for trace in traces.values() for p in trace if p[col] is not None]
        lo, hi = min(values, default=0.0), max(values, default=0.0)
        span = hi-lo or 1.0
        lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="500" viewBox="0 0 1000 500">',
                 '<rect width="1000" height="500" fill="white"/>',
                 f'<text x="55" y="24">{label}</text>',
                 f'<text x="55" y="45">range {lo:.5g} to {hi:.5g}; sampled states only</text>',
                 '<path d="M55 60V455H945" fill="none" stroke="#111"/>',
                 '<text x="55" y="477">0</text><text x="730" y="477">86400 elapsed TDB seconds</text>']
        for k, (name, trace) in enumerate(traces.items()):
            xy = [(55+890*t[0]/86400, 455-395*(t[col]-lo)/span) for t in trace if t[col] is not None]
            points = " ".join(f"{x:.3f},{y:.3f}" for x,y in xy)
            hue = (k*137)%360
            lines.append(f'<polyline points="{points}" fill="none" stroke="hsl({hue},65%,43%)"><title>{name}</title></polyline>')
            if len(xy) == 1:
                x,y = xy[0]
                lines.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="2" fill="hsl({hue},65%,43%)"><title>{name}</title></circle>')
        _publish(directory / filename, ("\n".join([*lines, "</svg>"])+"\n").encode())


def main() -> None:
    """Bound a fresh process and retain the original process outcome."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inventory", "run", "audit", "_worker", "_shortlist"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("repo", type=Path)
    parser.add_argument("qualification", type=Path, nargs="?")
    parser.add_argument("sha256", nargs="?")
    args = parser.parse_args()
    directory, repo = args.directory.resolve(), args.repo.resolve(strict=True)
    if args.mode == "inventory":
        _write(directory, _inventory(repo))
        return
    if args.mode == "_shortlist":
        _write(directory / "shortlist.json", _verification(directory, repo, preliminary=True))
        return
    if args.mode == "audit":
        process = _read(directory / "process.json")
        if process["status"] != "returned" or any(
            file_sha256(directory / name) != checksum for name, checksum in process["digests"].items()
        ):
            raise ValueError("failed process or changed retained bytes")
        _write(directory / "audit.json", _verification(directory, repo, preliminary=False))
        return
    if not sys.flags.isolated or args.qualification is None or not is_sha256(args.sha256):
        parser.error("run requires isolated CPython and an explicit qualified receipt and digest")
    qualification, pin = args.qualification.resolve(strict=True), args.sha256
    if directory.is_relative_to(repo):
        raise ValueError("put native evidence outside the frozen repository")
    if args.mode == "_worker":
        if _read(directory / "request.json")["qualification_sha256"] != pin:
            raise ValueError("worker requires its parent's original request")
        _write(directory / "worker-entered.json", {"qualification_sha256": pin})
        began = time.monotonic()
        try:
            _worker(directory, repo, qualification, pin)
        except (ValueError, RuntimeError, TypeError, OSError, ArithmeticError, subprocess.SubprocessError) as error:
            _write(directory / "worker-error.json", {"type": type(error).__name__, "message": str(error)})
            raise
        finally:
            _write(directory / "worker-time.json", {"elapsed_s": time.monotonic()-began})
    else:
        _authorize(repo, qualification, pin)
        directory.mkdir()
        _write(directory / "request.json", {"qualification_sha256": pin, "stage": "E36.3"})
        status = "process-error"
        try:
            _invoke("_worker", str(repo), str(qualification), pin, directory=directory)
            status = "returned"
        finally:
            _write(directory / "process.json", {"status": status, "digests": {
                str(p.relative_to(directory)): file_sha256(p)
                for p in sorted(directory.rglob("*")) if p.is_file()
            }})


if __name__ == "__main__":
    main()
