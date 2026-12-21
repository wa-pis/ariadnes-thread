"""ADR0429 custody and deterministic seed exercise without SPICE or propagation."""

from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import pytest

from space_nav import trajectory
from space_nav.ephemeris import CartesianState
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e33 import admission as e33

_ROOT = Path(__file__).resolve().parents[1]


def _never(*unused: object) -> Any:
    raise AssertionError("an E33 artificial preflight reached a native or untrusted seam")


def _periapsis(
    a: float, e: float, inclination: float, w: float, node: float, phase: float, gm: float,
) -> e33.State6:
    assert w == node == phase == 0.0
    radius = a * (1.0 - e)
    speed = math.sqrt(gm * (1.0 + e) / radius)
    return (radius, 0.0, 0.0, 0.0, speed * math.cos(inclination), speed * math.sin(inclination))


def _resources(a: e33.ArchiveAdmission) -> e33.ResourceReceipt:
    c = a.candidate
    return e33.ResourceReceipt(
        kind="artificial",
        moon_state=CartesianState(
            "Moon", c.departure_epoch_utc, c.departure_epoch_tdb_s, "SSB", "J2000",
            (1e11, -2e11, 3e11), (4e4, 5e4, -6e4),
        ),
        mars_state=CartesianState(
            "Mars", c.arrival_epoch_utc, c.arrival_epoch_tdb_s, "SSB", "J2000",
            (2e11, 3e11, -4e11), (-3e4, 2e4, 5e4),
        ),
        kernels=a.kernels,
        coverage=tuple((role, c.departure_epoch_tdb_s, c.arrival_epoch_tdb_s)
                       for role in e33.COVERAGE_ROLES),
        force_model=trajectory.PHYSICAL_MODEL_IDENTIFIER,
        harmonic_coefficients=e33.HARMONIC_COEFFICIENTS,
        runtime_sha256="1" * 64,
        source_sha256="2" * 64,
        force_resources_sha256="3" * 64,
        qualification_sha256="4" * 64,
    )


@pytest.fixture(scope="module")
def archive() -> e33.ArchiveAdmission:
    return e33.load_archive(_ROOT)


def test_pinned_archive_and_artificial_boundary_to_seed(
    archive: e33.ArchiveAdmission, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(trajectory.ephemeris, "_query_body_state_tdb", _never)
    monkeypatch.setattr(trajectory.ephemeris, "_ensure_standard_kernels", _never)
    monkeypatch.setattr(trajectory, "_tudat_keplerian_to_cartesian", _never)
    monkeypatch.setattr(trajectory, "_search_impulsive_transfers", _never)
    c = archive.candidate
    assert c.candidate_id == "d0004-t0001"
    assert c.departure_epoch_tdb_s.hex() == "0x1.d3de1f6af5aacp+29"
    assert c.arrival_epoch_tdb_s.hex() == "0x1.db6a1e53afd95p+29"
    assert len(archive.kernels) == 13
    receipt = _resources(archive)
    seen: list[tuple[float, ...]] = []

    def converter(
        a: float, e: float, i: float, w: float, node: float, phase: float, gm: float,
    ) -> e33.State6:
        seen.append((a, e, i, w, node, phase, gm))
        return _periapsis(a, e, i, w, node, phase, gm)

    seed = e33.prepare_seed(
        archive, receipt, expected_resources_sha256=receipt.sha256, element_converter=converter,
    )
    assert seed.kind == "artificial" and len(seen) == 2
    assert tuple(sorted(seed.epochs_tdb_s)) == seed.epochs_tdb_s
    assert len(set(seed.epochs_tdb_s)) == 4
    assert seed.initial_state_si[0] - receipt.moon_state.position_m[0] == pytest.approx(
        1_837_400.0, abs=1e-3, rel=0,
    )
    assert seed.target_state_si[0] - receipt.mars_state.position_m[0] == pytest.approx(
        3_689_500.0, abs=1e-3, rel=0,
    )
    assert seed.goal.epoch_tdb_s == c.arrival_epoch_tdb_s
    assert seed.goal.body_state_si == (*receipt.mars_state.position_m, *receipt.mars_state.velocity_m_s)
    assert seed.initial_mass_kg == 2_000.0 and seed.scenario.spacecraft.dry_mass_kg == 500.0
    raw = encode(seed.as_record())
    assert encode(json.loads(raw)) == raw
    assert hashlib.sha256(raw).hexdigest() == seed.sha256
    assert seed.controls_sha256 == hashlib.sha256(encode(json.loads(raw)["controls_hex"])).hexdigest()

    # Independent constant-thrust mass relation at the two sequential seed durations.
    mass_rate = 1_000.0 / (9.80665 * 450.0)
    final = 2_000.0 - mass_rate * (seed.controls[2] + seed.controls[5])
    assert final == pytest.approx(c.final_mass_kg, abs=1e-8, rel=0)


@pytest.mark.parametrize("role", [role for role, _ in e33._PINS])
def test_authentication_refuses_every_changed_role(role: str, tmp_path: Path) -> None:
    for name, _ in e33._PINS:
        dest = tmp_path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if name == role:
            dest.write_bytes((_ROOT / name).read_bytes() + b"\n")
        else:
            dest.symlink_to(_ROOT / name)
    with pytest.raises(ValueError, match="archive digest mismatch"):
        e33.load_archive(tmp_path)


@pytest.mark.parametrize("edit", ["ulp-row", "duplicate-row", "different-scenario", "audit"])
def test_authenticated_roles_still_require_scientific_and_audit_links(
    edit: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Inject a trusted raw fixture at the file-reader seam to exercise the
    # semantic checks without re-pinning or claiming a new real archive.
    raw = {name: (_ROOT / name).read_bytes() for name, _ in e33._PINS}
    if edit in ("ulp-row", "duplicate-row"):
        grid = json.loads(raw[e33._GRID])
        row = next(item for item in grid["rows"] if item["candidate_id"] == e33.CANDIDATE_ID)
        if edit == "duplicate-row":
            grid["rows"].append(row)
        else:
            # One-ULP difference, numerically close but never bitwise equal.
            row["flight_time_s"] = math.nextafter(row["flight_time_s"], math.inf)
        raw[e33._GRID] = encode(grid)
    elif edit == "different-scenario":
        raw[e33._M3_SCENARIO] = raw[e33._M3_SCENARIO].replace(b"500.0", b"450.0")
        assert raw[e33._M3_SCENARIO] != (_ROOT / e33._M3_SCENARIO).read_bytes()
    else:
        audit = json.loads(raw[e33._AUDIT])
        audit["legacy_pareto_ids"].remove(e33.CANDIDATE_ID)
        raw[e33._AUDIT] = encode(audit)
    monkeypatch.setattr(e33, "_read_pins", lambda root: raw)
    with pytest.raises(ValueError, match="candidate rows differ|exactly one selected row|scenario|audit"):
        e33.load_archive(tmp_path)


@pytest.mark.parametrize(
    ("edit", "match"),
    [
        ("digest", "digest mismatch"),
        ("kernel", "resource/runtime/force"),
        ("force", "resource/runtime/force"),
        ("gravity", "resource/runtime/force"),
        ("coverage", "whole-interval"),
        ("coverage-duplicate", "whole-interval"),
        ("endpoint-epoch", "exact epoch"),
        ("body", "body/frame"),
        ("aberration", "no qualified native"),
        ("native", "no qualified native"),
    ],
)
def test_receipt_refuses_drift_before_element_conversion(
    edit: str, match: str, archive: e33.ArchiveAdmission,
) -> None:
    receipt = _resources(archive)
    if edit == "kernel":
        receipt = replace(receipt, kernels=tuple(reversed(receipt.kernels)))
    elif edit == "force":
        receipt = replace(receipt, force_model="different")
    elif edit == "gravity":
        receipt = replace(receipt, harmonic_coefficients=())
    elif edit == "coverage":
        name, start, end = receipt.coverage[-1]
        receipt = replace(receipt, coverage=(*receipt.coverage[:-1], (name, start + 1.0, end)))
    elif edit == "coverage-duplicate":
        receipt = replace(receipt, coverage=(*receipt.coverage[:-1], receipt.coverage[0]))
    elif edit == "endpoint-epoch":
        state = receipt.mars_state
        receipt = replace(receipt, mars_state=replace(
            state, epoch_tdb_s=math.nextafter(state.epoch_tdb_s, math.inf),
        ))
    elif edit == "body":
        receipt = replace(receipt, mars_state=replace(receipt.mars_state, body="Moon"))
    elif edit == "aberration":
        receipt = replace(receipt, aberration="LT")
    elif edit == "native":
        receipt = replace(receipt, kind="native")
    expected = "e" * 64 if edit == "digest" else receipt.sha256
    with pytest.raises(ValueError, match=match):
        e33.prepare_seed(archive, receipt, expected_resources_sha256=expected, element_converter=_never)


@pytest.mark.parametrize("part", [0, 4])
def test_converter_bias_refuses_under_unchanged_boundary_limits(
    archive: e33.ArchiveAdmission, part: int,
) -> None:
    resources = _resources(archive)

    def wrong(
        a: float, e: float, i: float, w: float, node: float, phase: float, gm: float,
    ) -> tuple[float, ...]:
        vector = list(_periapsis(a, e, i, w, node, phase, gm))
        vector[part] += 2e-3 if part == 0 else 2e-6
        return tuple(vector)

    with pytest.raises(ValueError, match="boundary parity failed"):
        e33.prepare_seed(
            archive, resources, expected_resources_sha256=resources.sha256, element_converter=wrong,
        )
