"""Authenticated native E33 resource boundary; no propagation during preparation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from typing import Any

from .. import ephemeris, trajectory
from ..research_e31.tnw_refusal_contract import encode, file_sha256, runtime_id
from .admission import ArchiveAdmission, COVERAGE_ROLES, FrozenSeed, ResourceReceipt, prepare_seed

QUALIFICATION_SCHEMA = "ariadna-e33-native-qualification-v1"
_PACKAGES = {
    "python": "3.12.14", "tudatpy": "1.0.0", "tudat-resources": "2.4",
    "spiceypy": "8.2.0", "numpy": "1.26.4", "scipy": "1.17.1",
}


def _digest(document: object) -> str:
    return hashlib.sha256(encode(document)).hexdigest()


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(repo), *args])


def qualification_inputs(repo: Path) -> dict[str, Any]:
    """Inventory the exact source and runtime used by the cold entry."""
    src = repo / "src/space_nav"
    if Path(__file__).resolve().parent.parent != src:
        raise ValueError("the E33 cold entry must use the requested checkout")
    metadata = Path(sys.prefix) / "conda-meta"
    packages = {}
    for package, version in _PACKAGES.items():
        records = sorted(metadata.glob(f"{package}-{version}-*.json"))
        if len(records) != 1:
            raise ValueError(f"unique pinned Conda record required for {package}={version}")
        packages[package] = {"build": records[0].stem, "sha256": file_sha256(records[0])}
    return {
        "runtime": {"id": runtime_id(), "packages": packages, "python_sha256": file_sha256(Path(sys.executable))},
        "sources": {str(path.relative_to(repo)): file_sha256(path)
                    for path in sorted(src.rglob("*.py"))},
    }


def authenticate(
    repo: Path, path: Path, pin: str, archive_sha256: str, *, schema: str = QUALIFICATION_SCHEMA,
) -> dict[str, Any]:
    """Require the completed, pushed qualification and exactly the tested executable inputs."""
    head = _git(repo, "rev-parse", "HEAD").decode().strip()
    if (_git(repo, "rev-parse", "--show-toplevel").decode().strip() != str(repo)
            or _git(repo, "branch", "--show-current") != b"dev\n"
            or _git(repo, "status", "--porcelain=v1", "--untracked-files=all")
            or _git(repo, "rev-parse", "origin/dev").decode().strip() != head):
        raise ValueError("E33 requires the clean, pushed dev checkout")
    relative = path.resolve(strict=True).relative_to(repo)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin or _git(repo, "show", f"{head}:{relative}") != raw:
        raise ValueError("E33 qualification receipt does not match the committed bytes and supplied pin")
    receipt = json.loads(raw)
    inputs = qualification_inputs(repo)
    if (encode(receipt) != raw or receipt.get("schema") != schema
            or receipt.get("archive_sha256") != archive_sha256 or receipt.get("inputs") != inputs
            or receipt.get("portable_passed") is not True or receipt.get("live_passed") is not True
            or receipt.get("armed_cold_passed") is not True or receipt.get("retained_executed") is not False):
        raise ValueError("E33 native qualification, archive, runtime or sources differ")
    return {"schema": "ariadna-e33-native-manifest-v1", "head": head,
            "qualification_sha256": pin, **inputs}


def _geometric_state(body: str, epoch: float) -> ephemeris.CartesianState:
    # Independent CSPICE call uses km and km/s; both comparisons are in SI.
    import spiceypy

    state = ephemeris._query_body_state_tdb(body, epoch)
    try:
        raw, _ = spiceypy.spkezr(body, epoch, "J2000", "NONE", "SOLAR SYSTEM BARYCENTER")
    except spiceypy.utils.exceptions.SpiceyError as error:
        raise ValueError(f"E33 could not verify geometric state for {body} at TDB {epoch}") from error
    other = tuple(float(value) * 1000.0 for value in raw)
    if len(other) != 6 or not all(math.isfinite(value) for value in other):
        raise ValueError(f"E33 invalid independent {body} state")
    if (math.dist(state.position_m, other[:3]) > 1e-3
            or math.dist(state.velocity_m_s, other[3:]) > 1e-6):
        raise ValueError(f"E33 TudatPy and direct CSPICE disagree at exact {body} TDB epoch")
    return state


@dataclass(frozen=True, slots=True)
class NativeSetup:
    """One verified environment and its frozen seed; native state never serializes."""

    seed: FrozenSeed
    environment: trajectory._PhysicalEnvironment
    manifest: dict[str, Any]


def prepare(archive: ArchiveAdmission, manifest: dict[str, Any]) -> NativeSetup:
    """Check the real kernels, state chains, rotation and forces before any dispatch."""
    import spiceypy

    candidate = archive.candidate
    start, end = candidate.departure_epoch_tdb_s, candidate.arrival_epoch_tdb_s
    kernel_metadata = ephemeris.kernel_metadata()
    kernels = tuple((item["name"], item["sha256"]) for item in kernel_metadata["kernels"])
    if kernels != archive.kernels or kernel_metadata["loaded_kernel_count"] != len(kernels):
        raise ValueError("E33 actual ordered kernels differ from ADR0429")
    # Shared model validates the full positional SPK chains, direct no-aberration
    # bodies, both official coefficient files, collision PCK and force settings.
    environment = trajectory._build_physical_environment(candidate, archive.scenario.spacecraft)
    fields = environment.harmonic_fields
    if tuple((field.rotation_base_frame, field.rotation_target_frame) for field in fields) != (
        ("J2000", "IAU_Moon"), ("J2000", "IAU_Mars"),
    ):
        raise ValueError("E33 actual rotation frames differ from the pinned PCK model")
    rotations = []
    for field in fields:
        # The admitted IAU text PCK rotation is analytic over the interval,
        # without an interpolated orientation table or a binary PCK override.
        if spiceypy.ktotal("PCK") != 0:
            raise ValueError("E33 unexpected binary rotation PCK")
        for epoch in (start, end):
            try:
                matrix = spiceypy.pxform(field.rotation_base_frame, field.rotation_target_frame, epoch)
            except spiceypy.utils.exceptions.SpiceyError as error:
                raise ValueError(f"E33 could not verify rotation for {field.body} at TDB {epoch}") from error
            if not all(math.isfinite(float(value)) for row in matrix for value in row):
                raise ValueError(f"E33 rotation unavailable for {field.body} at {epoch}")
        rotations.append([field.rotation_base_frame, field.rotation_target_frame])
    coverage = tuple((role, start, end) for role in COVERAGE_ROLES)
    coefficients = tuple((field.body, field.actual_sha256) for field in fields)
    forces: dict[str, Any] = {
        "model": environment.model_id, "kernels": [list(row) for row in kernels],
        "coverage": [[role, a.hex(), b.hex()] for role, a, b in coverage],
        "rotations": rotations, "harmonics": [asdict(field) for field in fields],
        "gravity": [asdict(item) for item in environment.gravity_acceleration_inventory],
        "srp": asdict(environment.solar_radiation_pressure), "relativity": asdict(environment.relativity),
        "collision": asdict(environment.collision_resource),
    }
    receipt = ResourceReceipt(
        kind="native", moon_state=_geometric_state("Moon", start), mars_state=_geometric_state("Mars", end),
        kernels=kernels, coverage=coverage, force_model=environment.model_id,
        harmonic_coefficients=coefficients, runtime_sha256=_digest(manifest["runtime"]),
        source_sha256=_digest(manifest["sources"]), force_resources_sha256=_digest(forces),
        qualification_sha256=manifest["qualification_sha256"],
    )
    seed = prepare_seed(
        archive, receipt, expected_resources_sha256=receipt.sha256,
        element_converter=trajectory._tudat_keplerian_to_cartesian, allow_native=True,
    )
    return NativeSetup(seed, environment, manifest | {"forces": forces})
