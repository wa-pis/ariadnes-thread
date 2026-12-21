"""Run one E33.10 retained trial in a fresh process, with exclusive evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

from ..errors import EphemerisError, TrajectoryRefinementError
from ..research import _ResearchBudget
from ..research_e31.tnw_refusal_capture import _publish
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_precision_profiles import IntegrationProfileId
from . import native
from .admission import FrozenSeed, load_archive
from .tnw_capture import CaptureCampaign, native_binding_probe
from .trial import compose_profile, run_trial

_ERRORS = (OSError, KeyError, ValueError, TypeError, ArithmeticError, RuntimeError,
           ImportError, subprocess.SubprocessError, EphemerisError, TrajectoryRefinementError)


def _persist(directory: Path, name: str, data: object) -> None:
    _publish(directory / name, encode(data))


def _worker(repo: Path, qualification: Path, pin: str, directory: Path) -> int:
    # A repeat must not add anything to the original evidence directory.
    _persist(directory, "worker.json", {"qualification_sha256": pin})
    stage = "admission"
    try:
        archive = load_archive(repo)
        admitted = native.authenticate(repo, qualification, pin, archive.sha256)
        prepared = native.prepare(archive, admitted)
        seed = prepared.seed
        _persist(directory, "seed.json", seed.as_record())
        _persist(directory, "native-manifest.json", prepared.manifest)
        stage = "trial"
        budget = _ResearchBudget(seed.candidate.candidate_id, sys.float_info.max)
        capture = CaptureCampaign(
            directory, candidate_id=seed.candidate.candidate_id, inputs_sha256=seed.sha256,
            command_sha256=seed.controls_sha256, qualification_sha256=pin,
            binding_probe=native_binding_probe(pin),
        )

        def evaluate(frozen: FrozenSeed, profile: IntegrationProfileId, recorder: CaptureCampaign) -> dict[str, Any]:
            slot = "t2" if budget.snapshot().completed_arcs == 0 else "t3"
            _persist(directory, f"{slot}-entered.json", {"profile": profile, "seed_sha256": frozen.sha256})
            result = compose_profile(frozen, profile, recorder, budget=budget, environment=prepared.environment)
            _persist(directory, f"{slot}-profile.json", result)
            return result

        trial = run_trial(seed, capture, evaluate=evaluate)
        _publish(directory / "trial.json", trial.raw)
        return 0
    except _ERRORS as error:
        # The child retains diagnostics and the parent retains the raw stderr
        # and exit/signal regardless of ordinary exception or native abort.
        _persist(directory, "worker-error.json",
                 {"stage": stage, "type": type(error).__name__, "message": str(error)})
        raise


def _launch(repo: Path, qualification: Path, pin: str, directory: Path) -> int:
    if not is_sha256(pin):
        raise ValueError("E33 requires an external SHA-256 qualification pin")
    archive = load_archive(repo)
    native.authenticate(repo, qualification, pin, archive.sha256)
    if directory.is_relative_to(repo):
        raise ValueError("E33 evidence must be collected outside the frozen checkout")
    directory.mkdir()
    _persist(directory, "request.json", {
        "schema": "ariadna-e33-native-request-v1", "candidate_id": archive.candidate.candidate_id,
        "archive_sha256": archive.sha256, "qualification_sha256": pin,
    })
    started = time.monotonic()
    with (directory / "stdout.log").open("xb") as stdout, (directory / "stderr.log").open("xb") as stderr:
        result = subprocess.run(
            [sys.executable, "-IB", "-m", "space_nav.research_e33", "_worker",
             "--repo", str(repo), "--qualification", str(qualification), "--qualification-sha256", pin,
             "--output", str(directory)],
            stdout=stdout, stderr=stderr, stdin=subprocess.DEVNULL, check=False,
        )
    files = {path.name: file_sha256(path) for path in directory.iterdir() if path.is_file()}
    _persist(directory, "process.json", {
        "schema": "ariadna-e33-native-process-v1", "qualification_sha256": pin, "files_sha256": files,
        "child_exit": result.returncode if result.returncode >= 0 else None,
        "child_signal": -result.returncode if result.returncode < 0 else None,
        "elapsed_s": time.monotonic() - started,
    })
    return 0 if result.returncode == 0 else 2


def main(argv: list[str] | None = None) -> int:
    """Admit and dispatch once; run the offline auditor separately."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inventory", "run", "_worker"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--qualification", type=Path)
    parser.add_argument("--qualification-sha256")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        repo = args.repo.resolve(strict=True)
        output = args.output.resolve()
        if args.action == "inventory":
            _publish(output, encode(native.qualification_inputs(repo) | {"archive_sha256": load_archive(repo).sha256}))
            return 0
        if not sys.flags.isolated or args.qualification is None or not is_sha256(args.qualification_sha256):
            raise ValueError("E33 run requires isolated CPython and an explicit qualified receipt and digest")
        qualification = args.qualification.resolve(strict=True)
        if args.action == "_worker":
            request = json.loads((output / "request.json").read_bytes())
            if request["qualification_sha256"] != args.qualification_sha256 or output.is_relative_to(repo):
                raise ValueError("E33 worker requires its exclusive parent request outside the checkout")
            return _worker(repo, qualification, args.qualification_sha256, output)
        return _launch(repo, qualification, args.qualification_sha256, output)
    except _ERRORS as error:
        parser.exit(2, f"{type(error).__name__}: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
