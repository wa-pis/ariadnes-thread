"""Cold maintained locality transport with artificial closed evidence only."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import pytest
from space_nav import research_native_closure_cli as maintained
from space_nav import research_orbit_cli as entry
from space_nav import research_sensitivity_cli as cli
from _e29_archives import closed_evidence, request_for
from test_research_native_closure_cli import _FACTORY
from test_research_orbit_restart import _close, _members, _STEP_SOLVER


def put(path: Path, value: Any) -> None:
    path.write_bytes(cli._bytes(value))


def invoke(path: Path) -> subprocess.CompletedProcess[str]:
    request = cli._read(path)
    return subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-m",
            maintained.MODULE,
            "orbit-run",
            str(path),
            request["output"],
        ],
        capture_output=True,
        text=True,
        # Wide enough for the full-volume fixtures; the CLI still checks its own deadlines.
        timeout=1500,
    )


@pytest.fixture(scope="module")
def source(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[Any, dict[str, str], dict[str, Any]]:
    root = tmp_path_factory.mktemp("synthetic-locality-source").resolve()
    evidence = closed_evidence(root)
    path = request_for(root, evidence)
    request = cli._read(path)
    factory = Path(request["native_factory"]["path"])
    factory.write_text(factory.read_text() + _STEP_SOLVER)
    request["native_factory"]["sha256"] = cli._digest(factory)
    put(path, request)
    bundle = entry.load_bundle(path)
    actual = invoke(path)
    assert actual.returncode == 0, actual.stdout + "\n" + actual.stderr
    raw = cli._read(Path(request["output"]) / entry.FILES["orbit-native"])
    seed = raw["rows"][raw["verification"]["returned_repeat_id"]]
    assert seed["parameters_hex"] != bundle["seed"]["parameters_hex"]
    record = _close(root / "manufactured-source.zip", _members(path, bundle, actual))
    return evidence, record, seed


def request(tmp_path: Path, source: Any, *, failure: str = "") -> Path:
    evidence, record, seed = source
    path = request_for(tmp_path, evidence)
    data = cli._read(path)
    data["method"] = entry.LOCALITY_METHOD
    data["restart"] = record
    data["start_s"] = time.monotonic()
    data["deadline_s"] = maintained._deadline(data["start_s"], 7500.0)
    factory = Path(data["native_factory"]["path"])
    output = Path(data["output"])
    # This executes on factory import, proving the whole immutable plan was
    # durably written before the evaluator boundary loads in a fresh process.
    source_text = (
        "qualification_only = True\nfrom pathlib import Path\nimport json\n"
        + f"_plan = json.loads(Path({str(output / 'locality-plan.json')!r}).read_bytes())\n"
        + "assert len(_plan['plan']) == 172 and _plan['plan_sha256']\n"
        + _FACTORY.replace("__SEED__", repr(seed)).replace("__FAIL__", repr(failure))
        + "\ndef qualification_solver(*args, **kw):\n    raise AssertionError('locality solver invoked')\n"
    )
    factory.write_text(source_text)
    data["native_factory"]["sha256"] = cli._digest(factory)
    put(path, data)
    return path


@pytest.mark.parametrize("failure", ["", "native", "finalizer"])
def test_actual_cold_parent_native_checker_full_or_partial_volume(
    tmp_path: Path,
    source: Any,
    failure: str,
) -> None:
    path = request(tmp_path, source, failure=failure)
    actual = invoke(path)
    output = Path(cli._read(path)["output"])
    raw = cli._read(output / entry.FILES["orbit-native"])
    report = cli._read(output / entry.FILES["orbit-audit"])
    parent = cli._read(output / "episode-completion.json")
    assert raw["schema"] == "ariadna-e29-locality-result-v1"
    assert report["schema"] == "ariadna-e29-locality-audit-v1"
    assert report["passed"] and report["timely"] and report["qualification_only"]
    assert raw["provenance"]["restart_process_passed"] is True
    assert raw["phase_hex"] == raw["provenance"]["restart_phase_hex"]
    assert raw["solver_calls"] == raw["initializer_calls"] == 0
    assert raw["optimizer"] is None
    assert len(raw["plan"]) == 172
    assert cli._read(output / "locality-plan.json")["plan"] == raw["plan"]
    assert raw["deadline_s"] <= cli._read(path)["start_s"] + 7200.0
    assert raw["preparation_deadline_s"] <= cli._read(path)["start_s"] + 120.0
    assert parent["deadline_s"] <= cli._read(path)["start_s"] + 7500.0
    assert not raw["scientific_acceptance"] and not parent["scientific_acceptance"]
    assert (output / entry.ADMISSION).is_file()
    for phase in entry.PHASES:
        assert cli._read(output / (phase + "-completion.json"))["passed"]
        assert (output / (phase + ".stderr.log")).read_bytes() == b""
    if not failure:
        assert actual.returncode == 0, actual.stdout + "\n" + actual.stderr
        assert raw["status"] == "completed" and report["complete"] and parent["passed"]
        assert raw["native_evaluations"] == 172
        assert raw["attempted_arcs"] == raw["completed_arcs"] == 516
        assert len(raw["diagnostics"]["columns"]) == 84
        assert len(raw["diagnostics"]["profile_contrasts"]) == 42
    else:
        assert (
            raw["status"] == "partial-failed"
            and not report["complete"]
            and not parent["passed"]
        )
        assert raw["first_error"]
        if failure == "native":
            assert len(raw["rows"]) == 3 and len(raw["observations"]) == 2
            assert raw["attempted_arcs"] == 8 and raw["completed_arcs"] == 7
            assert raw["rows"][-1]["error"]
        else:
            assert len(raw["rows"]) == 172 and len(raw["diagnostics"]["columns"]) == 84
    # Keep only useful named evidence paths for the owner's qualification archive.
    marker = Path("/private/tmp") / (
        "ariadna-e29-locality-cold-" + (failure or "complete") + "-path.txt"
    )
    marker.write_text(str(output) + "\n")


@pytest.mark.parametrize("damage", ["no-restart", "unknown-method", "expanded-clock"])
def test_invalid_method_admission_before_any_output(
    tmp_path: Path, source: Any, damage: str
) -> None:
    path = request(tmp_path, source)
    data = cli._read(path)
    if damage == "no-restart":
        del data["restart"]
    elif damage == "unknown-method":
        data["method"] += "-changed"
    else:
        data["deadline_s"] = data["start_s"] + 7501.0
    put(path, data)
    actual = invoke(path)
    assert actual.returncode != 0
    assert not Path(data["output"]).exists()


def test_changed_fixed_phase_or_seed_proof_refuses_before_factory(
    tmp_path: Path, source: Any
) -> None:
    path = request(tmp_path, source)
    data = cli._read(path)
    # Authentic restart admission produces the same phase and returned-repeat
    # identity consumed by the producer, without loading the evaluator.
    loaded = entry.load_bundle(path)
    assert loaded["method"] == entry.LOCALITY_METHOD
    assert loaded["phase_hex"] == loaded["provenance"]["restart_phase_hex"]
    assert loaded["seed"]["id"] == loaded["provenance"]["restart_seed_row_id"]
    assert loaded["provenance"]["restart_capsule_sha256"] == data["restart"]["sha256"]
    from space_nav.research_orbit_closure import collect_locality

    for key in ("restart_seed_row_sha256", "restart_phase_hex"):
        changed = deepcopy(loaded)
        changed["provenance"][key] = "changed"

        def forbidden(*args: Any) -> Any:
            raise AssertionError("factory forbidden")

        result = collect_locality(
            changed, factory=forbidden, deadline_s=time.monotonic() + 7200.0
        )
        assert result["status"] == "preflight-refused" and result["rows"] == []
