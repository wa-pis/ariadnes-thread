"""E33 cold resource gate, no-replace worker receipt, and process/audit custody."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e33 import audit, native
from space_nav.research_e33.admission import load_archive

_ROOT = Path(__file__).resolve().parents[1]
_PIN = "f" * 64
_FIXTURE = """
from pathlib import Path
from types import SimpleNamespace
import sys
from space_nav.research_e33 import __main__ as runner

repo, qual, pin, output = sys.argv[1:]
def no_prepare(*args):
    print("first native resource message", file=sys.stderr, flush=True)
    raise ValueError("fixture refused before dispatch")
runner.load_archive = lambda repo: SimpleNamespace(
    candidate=SimpleNamespace(candidate_id="d0004-t0001"), sha256="d" * 64)
runner.native.authenticate = lambda *args: {}
runner.native.prepare = no_prepare
args = [repo, qual, pin, output]
if sys.argv[0] == "_worker":
    sys.exit(runner.main(["_worker", "--repo", repo, "--qualification", qual,
                         "--qualification-sha256", pin, "--output", output]))
actual = runner.subprocess.run
source = {source!r}
def cold(command, **kwargs):
    return actual([sys.executable, "-IB", "-c",
        "import sys; sys.argv[0] = '_worker'\\n" + source, *args], **kwargs)
runner.subprocess.run = cold
sys.exit(runner.main(["run", "--repo", repo, "--qualification", qual,
                      "--qualification-sha256", pin, "--output", output]))
"""


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_cold_entry_resource_refusal_has_stderr_and_offline_custody(tmp_path: Path) -> None:
    qualifier = tmp_path / "qualification.json"
    qualifier.write_bytes(b"fixture")
    output = tmp_path / "run"
    # Inject only at the data/authentication and child-dispatch boundary, leaving
    # the real worker, CLI checks, and evidence collectors in fresh interpreters.
    child, split, _ = _FIXTURE.partition('actual = runner.subprocess.run')
    assert split and child
    code = _FIXTURE.replace("{source!r}", repr(child))
    result = subprocess.run(
        [sys.executable, "-IB", "-c", code, str(_ROOT), str(qualifier), _PIN, str(output)],
        capture_output=True, check=False,
    )
    assert result.returncode == 2, result.stderr.decode()
    assert b"first native resource message" in (output / "stderr.log").read_bytes()
    error = json.loads((output / "worker-error.json").read_bytes())
    assert error == {"stage": "admission", "type": "ValueError", "message": "fixture refused before dispatch"}
    receipt = output / "checked.json"
    process = output / "process.json"
    result = subprocess.run(
        [sys.executable, "-IB", "-m", "space_nav.research_e33.audit",
         "--process", str(process), "--process-sha256", _digest(process),
         "--qualification-sha256", _PIN, "--receipt", str(receipt)],
        capture_output=True, check=False,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert json.loads(receipt.read_bytes())["trial_retained"] is False
    assert not (output / "t2-entered.json").exists()
    before = _digest(process)
    result = subprocess.run(
        [sys.executable, "-IB", "-c", code, str(_ROOT), str(qualifier), _PIN, str(output)],
        capture_output=True, check=False,
    )
    assert result.returncode == 2 and _digest(process) == before
    (output / "stderr.log").write_bytes(b"tamper")
    with pytest.raises(ValueError, match="custody digest"):
        audit.check_process(process, _digest(process), _PIN)


@pytest.mark.live
def test_retained_native_resources_and_seed_without_trial() -> None:
    archive = load_archive(_ROOT)
    fingerprint = native.qualification_inputs(_ROOT)
    setup = native.prepare(archive, {"schema": "ariadna-e33-native-manifest-v1",
                                    "head": "e" * 40, "qualification_sha256": _PIN, **fingerprint})
    actual = setup.seed
    assert actual.kind == "native"
    assert actual.controls == (
        2.247546089336457, 0.20695396305549624, 2614.5162388828353,
        -0.5022854792297259, -0.21658046285768714, 3130.230473155384,
    )
    audit._check_native_manifest(actual.as_record(), setup.manifest, _PIN)
    changed: dict[str, Any] = json.loads(encode(setup.manifest))
    changed["forces"]["rotations"].pop()
    with pytest.raises(ValueError, match="forces digest"):
        audit._check_native_manifest(actual.as_record(), changed, _PIN)
