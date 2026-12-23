"""Portable custody checks and explicitly artificial admission boundaries.

Authenticated historical operands are never relabeled as a current-runtime
admission. The real saved entry must either reproduce on its recorded runtime
or refuse that exact mismatch; portable arithmetic still uses the original
authenticated operands in either case.
"""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from functools import cache
import gzip
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256, runtime_id
from space_nav.research_e36 import audit as e36_audit
from space_nav.research_e36.trial import CaseData, decode, words
from space_nav.research_e37 import inputs as e37
from space_nav.research_e38 import evidence as e38
from space_nav.research_e39 import screen as e39
from space_nav.research_e40 import anchor as e40_anchor
from space_nav.research_e40.branch import Trial, make_trial
from space_nav.research_e40.response import plan
from space_nav.research_native_epoch.inputs import safe_file

REPO = Path(__file__).resolve().parents[1]
RUNTIME_REFUSAL = "unexpected fixed-origin admission schema or runtime"
BASELINE = "docs/adr/experiments/0442-seam-baseline.json"
BASELINE_SHA = "847e39e5a86c9c337aef53cd246d0903361d5580cb19e6c965af44e1d55048c7"


def checked_bytes(path: Path, expected: str) -> bytes:
    """Authenticate bytes before using a saved operand or decoding its schema."""
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"historical fixture digest differs: {path.name}")
    return raw


def checked_stage(repo: Path, folder: str, pins: dict[str, str]) -> CaseData:
    """Authenticate immutable top-level pins and every referenced process file."""
    root = repo / "docs/adr/experiments" / folder
    for name, pin in pins.items():
        checked_bytes(safe_file(root, name), pin)
        if not name.endswith(".gz"):
            e37.read(root / name)
    process = e37.read(root / "process.json")
    assert process["status"] == "returned"
    for name, pin in process["digests"].items():
        checked_bytes(safe_file(root, name), pin)
    return process


@cache
def _snapshots(repo: Path) -> dict[str, CaseData]:
    """Read the authenticated chain once; callers receive independent copies."""
    checked_stage(repo, "0435", e37.PINS)
    checked_stage(repo, "0437", e38.PINS)
    checked_stage(repo, "0439", e39.PINS)
    checked_stage(repo, "0441", e40_anchor.E39)
    checked_bytes(repo / BASELINE, BASELINE_SHA)
    first = e37.read(repo / "docs/adr/experiments/0435/inputs.json")
    second = e37.read(repo / "docs/adr/experiments/0437/inputs.json")
    third = e37.read(repo / "docs/adr/experiments/0439/context.json")
    fourth = e37.read(repo / "docs/adr/experiments/0441/inputs.json")["base"]
    saved = second["saved"]
    command, = (row for row in first["commands"] if row["id"] == "A-9")
    assert saved["controls_hex"] == command["controls_hex"]
    assert saved["pins"] == e37.PINS
    assert saved["archive_sha256"] == first["seed"]["archive_sha256"]
    e36_audit.check_reference(first["reference"], second["seed"])
    for role, profile in zip(e37.ROLES, e37.PROFILES, strict=True):
        raw = gzip.decompress((repo / f"docs/adr/experiments/0435/{role}-A-9/row.json.gz").read_bytes())
        row = json.loads(raw)
        assert encode(row) == raw and row["status"] == "complete" and row["profile"] == profile
        burn, coast = row["arcs"]
        assert saved["prefix"][role] == {
            "epochs": [*burn["native_epochs"], coast["native_epochs"][-1]],
            "states": [burn["history"][0]["vehicle"], burn["end_si_hex"], coast["end_si_hex"]],
        }
        assert burn["end_si_hex"] == coast["history"][0]["vehicle"]
        assert len(row["capture"]["admissions"]) == 1
    assert third["saved"]["saved"] == saved
    assert fourth["saved"] == third["saved"]
    e38.verify_context(third, third["saved"], third["manifest"]["qualification_sha256"])
    e38.verify_context(fourth, third["saved"], fourth["manifest"]["qualification_sha256"])
    return {"E37": saved, "E38": third["saved"], "E39": third,
            "E40": e37.read(repo / BASELINE), "E40-base": fourth}


def saved_snapshot(repo: Path, stage: str) -> CaseData:
    """Return immutable historical evidence, without asserting runtime admission."""
    if stage == "E38-output":
        saved = saved_snapshot(repo, "E38")
        return saved | {"tangential_fraction": e38.tangent(saved["saved"]["controls_hex"])}
    if stage == "E39-output":
        saved = saved_snapshot(repo, "E39")
        rows = [e39.Case("control", saved["saved"]["phase_rad"])] + [
            e39.Case(f"p{i:02}", math.radians(30*i)) for i in range(12)]
        return {"E38_pins": e39.PINS, "case_centers": [row.record() for row in rows],
                "cutoffs": [e39.context_for(saved, row)["cutoff"] for row in rows]}
    if stage == "E40-output":
        anchor, _, trials = artificial_e40_inputs(repo)
        return {"anchor": anchor, "trials": [trial.record() for trial in trials]}
    return deepcopy(_snapshots(repo)[stage])


def recorded_runtime(repo: Path) -> str:
    """Read the authenticated A-9 runtime rather than selecting by operating system."""
    _snapshots(repo)
    row = json.loads(gzip.decompress(
        (repo / "docs/adr/experiments/0435/T2-A-9/row.json.gz").read_bytes()))
    result = row["capture"]["admissions"][0]["runtime"]
    assert type(result) is str
    return result


def cold_saved_result(process: subprocess.CompletedProcess[bytes], output: Path,
                      repo: Path, stage: str) -> CaseData:
    """Separate actual compatible replay from exact incompatible-runtime refusal."""
    snapshot = saved_snapshot(repo, stage)
    if runtime_id() == recorded_runtime(repo):
        assert process.returncode == 0, process.stderr.decode()
        actual = e37.read(output)
        assert actual == snapshot
        return actual
    assert process.returncode != 0
    assert process.stderr.decode().splitlines()[-1] == f"ValueError: {RUNTIME_REFUSAL}"
    assert not output.exists()
    return snapshot


def admitted_or_static(repo: Path, stage: str, admit: Callable[[Path], CaseData]) -> CaseData:
    """Keep the real positive admission on compatible machines and exact refusal elsewhere."""
    if runtime_id() == recorded_runtime(repo):
        actual = admit(repo)
        assert actual == saved_snapshot(repo, stage)
        return actual
    with pytest.raises(ValueError, match=f"^{RUNTIME_REFUSAL}$"):
        admit(repo)
    return saved_snapshot(repo, stage)


def artificial_e40_inputs(repo: Path) -> tuple[CaseData, CaseData, list[Trial]]:
    """Use authenticated numerical operands as a manufactured audit fixture.

    This data boundary supplies no historical runtime authorization. The fixture
    contains a manufactured pre-dispatch failure and never evaluates a spacecraft.
    """
    anchor, base = saved_snapshot(repo, "E40"), saved_snapshot(repo, "E40-base")
    trials = [make_trial(probe, anchor, base) for probe in plan()]
    assert all(trial is not None for trial in trials)
    admitted = [trial for trial in trials if trial is not None]
    assert len({(*trial.controls, trial.phase_rad) for trial in admitted}) == 29
    for axis, epoch in ((2, 1), (5, 3)):
        for width in range(2):
            at = 1 + axis * 4 + width * 2
            assert admitted[at].epochs[epoch] != admitted[at + 1].epochs[epoch]
    return anchor, base, admitted


def portable_e40_inputs(repo: Path) -> tuple[CaseData, CaseData, list[Trial]]:
    """Retain strict saved admission while keeping duration/scheduling checks portable."""
    from space_nav.research_e40.__main__ import admit_saved

    if runtime_id() == recorded_runtime(repo):
        return admit_saved(repo)
    with pytest.raises(ValueError, match=f"^{RUNTIME_REFUSAL}$"):
        admit_saved(repo)
    return artificial_e40_inputs(repo)


def artificial_e40_command(directory: Path) -> list[str]:
    """Run the actual cold E40 gate with only its named artificial data boundary."""
    wrapper = directory.parent / f"{directory.name}-artificial-e40.py"
    wrapper.write_text(
        "import sys\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy'):\n"
        "   raise AssertionError('artificial E40 imported science: '+fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        f"sys.path.insert(0, {str(Path(__file__).parent)!r})\n"
        "from test_historical_ci_admission import artificial_e40_inputs\n"
        "from space_nav.research_e40 import __main__ as entry\n"
        "entry.admit_saved = artificial_e40_inputs\n"
        "print('artificial-data-boundary:E40', flush=True)\n"
        "entry.main()\n"
    )
    return [sys.executable, "-IB", str(wrapper)]


def cold_tnw_command(directory: Path) -> list[str]:
    """Use the installed actual CLI while rejecting scientific imports in its child."""
    wrapper = directory / "cold_tnw.py"
    wrapper.write_text(
        "import sys\nimport runpy\nfrom importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy'):\n"
        "   raise AssertionError('cold TNW audit imported science: '+fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        "try:\n runpy.run_module('space_nav.research_e33.tnw_audit', run_name='__main__')\n"
        "finally:\n"
        " assert not any(k.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy') for k in sys.modules)\n"
        " print('static-science-imports:0', flush=True)\n"
    )
    return [sys.executable, "-IB", str(wrapper)]


def fresh_artificial_saved_bundle(stage: str) -> CaseData:
    """Construct fresh SI/SSB/J2000 operands without reading historical evidence."""
    from space_nav.research_orbit_goal import OrbitGoal

    goal = OrbitGoal(86401.0, (0.0,)*6, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0).to_record()
    phase = 0.25
    target = words((math.cos(phase), math.sin(phase), 0.0, -math.sin(phase), math.cos(phase), 0.0))
    prefix = {role: {"epochs": [{"actual": value.hex(), "scheduled": value.hex()}
                               for value in (0.0, 1.0, 86400.0)],
                     "states": [words((2.0, 0.0, 0.0, 0.0, 1.0, 0.0, mass))
                                for mass in (20.0, 19.0, 19.0)]}
              for role in e37.ROLES}
    saved = {"controls_hex": words((0.0, 0.0, 1.0, 0.0, 0.0, 1.0)),
             "epochs": words((0.0, 1.0, 86400.0, 86401.0, 86402.0)),
             "prefix": prefix,
             "reference": {"state_si_hex": words((1.0, 0.0, 0.0, 0.0, 1.0, 0.0)),
                           "initial_heliocentric_si_hex": words((1.0, 0.0, 0.0, 0.0, 1.0, 0.0)),
                           "solar_gm_m3_s2_hex": 1.0.hex()},
             "pins": {"artificial-input": "a"*64}, "archive_sha256": "b"*64}
    if stage == "E37":
        return saved
    seed = {"candidate_id": "artificial-ci-case", "goal": goal,
            "controls_hex": saved["controls_hex"], "initial_mass_kg_hex": 20.0.hex(),
            "dry_mass_kg_hex": 5.0.hex(), "thrust_n_hex": 9.80665.hex(), "isp_s_hex": 1.0.hex()}
    approach = {"saved": saved, "original": seed, "forces": {"model": "artificial-only"},
                "left": {role: {"epoch": 86401.0.hex(), "mars": words((0.0,)*6),
                                "vehicle": [*target, 19.0.hex()]} for role in e37.ROLES},
                "phase_rad": phase, "target": target, "pins": {"artificial-input": "c"*64},
                "reference_manifest": {"fixture_kind": "fresh-artificial", "runtime": runtime_id()}}
    if stage == "E38":
        return approach
    assert stage == "E39"
    return {"saved": approach, "seed": seed, "cutoff": [*target, 18.0.hex()],
            "mass_rate": 1.0.hex(), "runtime_tangent": 1.0.hex(),
            "manifest": {"forces": approach["forces"], "runtime": approach["reference_manifest"]}}


@pytest.mark.parametrize("stage", ["E37", "E38", "E39"])
def test_actual_cold_saved_entry_accepts_fresh_artificial_data_boundary(stage: str, tmp_path: Path) -> None:
    """Exercise each real saved main with an explicit data boundary and native imports forbidden."""
    bundle = fresh_artificial_saved_bundle(stage)
    fixture = tmp_path / "artificial-fixture.json"
    fixture.write_bytes(encode({"fixture_kind": "fresh-artificial", "bundle": bundle}))
    wrapper = tmp_path / "artificial_saved.py"
    wrapper.write_text(
        "import sys\nimport importlib\nfrom copy import deepcopy\nfrom pathlib import Path\n"
        "from importlib.abc import MetaPathFinder\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self, fullname, path=None, target=None):\n"
        "  if fullname.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy'):\n"
        "   raise AssertionError('artificial saved entry imported science: '+fullname)\n"
        "sys.meta_path.insert(0, ForbidScience())\n"
        "stage = sys.argv.pop(1)\nfixture_path = Path(sys.argv.pop(1))\n"
        "from space_nav.research_e37.inputs import read\nfixture = read(fixture_path)\n"
        "assert fixture['fixture_kind'] == 'fresh-artificial' and type(fixture['bundle']) is dict\n"
        "def artificial_anchor(repo: Path) -> dict[str, object]:\n"
        " assert repo.is_dir()\n return deepcopy(fixture['bundle'])\n"
        "boundary = {'E37':'space_nav.research_e37.inputs', 'E38':'space_nav.research_e38.evidence',\n"
        "            'E39':'space_nav.research_e39.screen'}[stage]\n"
        "module = importlib.import_module(boundary)\nmodule.anchor = artificial_anchor\n"
        "entry = importlib.import_module('space_nav.research_' + stage.lower() + '.__main__')\n"
        "try:\n entry.main()\nfinally:\n"
        " assert not any(k.split('.')[0] in ('tudatpy','spiceypy','scipy','numpy') for k in sys.modules)\n"
        " print('fresh-artificial-data-boundary:'+stage+';static-science-imports:0', flush=True)\n"
    )
    output = tmp_path / "saved.json"
    process = subprocess.run([sys.executable, "-IB", str(wrapper), stage, str(fixture),
                              "saved", str(output), str(REPO)], capture_output=True, check=False)
    assert process.returncode == 0, process.stderr.decode()
    assert process.stdout == f"fresh-artificial-data-boundary:{stage};static-science-imports:0\n".encode()
    actual = e37.read(output)
    if stage == "E37":
        assert actual == bundle
    elif stage == "E38":
        assert actual == bundle | {"tangential_fraction": 1.0}
    else:
        assert len(actual["case_centers"]) == len(actual["cutoffs"]) == 13
        assert len({row["phase_rad"] for row in actual["case_centers"]}) == 13
        assert actual["cutoffs"][1] == words((1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 18.0))
        assert all(cutoff[-1] == 18.0.hex() for cutoff in actual["cutoffs"])


def test_saved_chain_authenticates_original_bytes_and_profile_state_links() -> None:
    snapshots = _snapshots(REPO)
    assert set(snapshots) == {"E37", "E38", "E39", "E40", "E40-base"}
    assert recorded_runtime(REPO) == "CPython 3.12.14 (darwin; arm64)"
    start, cut, day, ignition, end = decode(snapshots["E37"]["epochs"], 5)
    assert start < cut < day == start + 86400 < ignition < end


def test_historical_fixture_digest_rejects_a_changed_byte(tmp_path: Path) -> None:
    original = REPO / "docs/adr/experiments/0435/T2-A-9/row.json.gz"
    copy = tmp_path / original.name
    raw = original.read_bytes()
    copy.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
    with pytest.raises(ValueError, match="^historical fixture digest differs: row.json.gz$"):
        checked_bytes(copy, e37.PINS["T2-A-9/row.json.gz"])


@pytest.mark.parametrize("damage", ["runtime", "profile", "state", "digest"])
def test_actual_cold_tnw_rejects_artificial_mutations(tmp_path: Path, damage: str) -> None:
    from test_e33_tnw_audit import _witness

    payload, admission = _witness()
    if damage in {"runtime", "profile"}:
        admission[damage] = "artificial-incompatible-runtime" if damage == "runtime" else "unknown-profile"
        payload["admission"] = deepcopy(admission)
        pin = hashlib.sha256(encode(admission)).hexdigest()
        payload["admission_sha256"] = pin
        for item in (payload, payload["spacecraft"], payload["central"]):
            item["invocation"]["admission_sha256"] = pin
    if damage == "state":
        payload["spacecraft"]["state_si_hex"][0] = 4.0.hex()
    capture = tmp_path / "tnw-refusal.json"
    trusted = tmp_path / "admission.json"
    output = tmp_path / "audit.json"
    capture.write_bytes(encode(payload))
    trusted.write_bytes(encode(admission))
    process = subprocess.run([
        *cold_tnw_command(tmp_path),
        "--capture", str(capture), "--capture-sha256",
        "0" * 64 if damage == "digest" else file_sha256(capture),
        "--admission", str(trusted), "--admission-sha256", file_sha256(trusted),
        "--receipt", str(output),
    ], capture_output=True, check=False)
    assert process.returncode == 2, process.stderr.decode()
    assert process.stdout == b"static-science-imports:0\n"
    if damage == "state":
        result = e37.read(output)
        assert result["status"] == "replay-mismatch" and result["reason"] == "rounded-subtraction"
    else:
        assert not output.exists()
        expected = {"runtime": RUNTIME_REFUSAL,
                    "profile": "unexpected evaluation ordinal or profile",
                    "digest": "fixed-origin capture SHA-256 mismatch"}[damage]
        assert expected in process.stderr.decode(), process.stderr.decode()


def test_actual_cold_tnw_accepts_fresh_artificial_current_runtime(tmp_path: Path) -> None:
    from test_e33_tnw_audit import _witness

    payload, admission = _witness()
    assert admission["runtime"] == runtime_id()
    capture, trusted, output = (tmp_path / name for name in ("tnw-refusal.json", "admission.json", "audit.json"))
    capture.write_bytes(encode(payload))
    trusted.write_bytes(encode(admission))
    process = subprocess.run([
        *cold_tnw_command(tmp_path),
        "--capture", str(capture), "--capture-sha256", file_sha256(capture),
        "--admission", str(trusted), "--admission-sha256", file_sha256(trusted),
        "--receipt", str(output),
    ], capture_output=True, check=False)
    assert process.returncode == 0, process.stderr.decode()
    assert process.stdout == b"static-science-imports:0\n"
    assert e37.read(output)["status"] == "reproduced"


@pytest.mark.archive
@pytest.mark.parametrize("stage", ["E37", "E38", "E39", "E40"])
def test_strict_historical_saved_positive(stage: str, tmp_path: Path) -> None:
    """Keep exact historical positive admission executable without any boundary substitution."""
    output = tmp_path / "saved.json"
    process = subprocess.run([
        sys.executable, "-IB", "-m", f"space_nav.research_{stage.lower()}",
        "saved", str(output), str(REPO),
    ], capture_output=True, check=False)
    assert process.returncode == 0, process.stderr.decode()
    actual = e37.read(output)
    assert actual == saved_snapshot(REPO, stage if stage == "E37" else f"{stage}-output")
