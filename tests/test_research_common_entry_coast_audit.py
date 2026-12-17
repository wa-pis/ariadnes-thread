"""Independent saved-only rejection after forging a valid coast journal link."""
from hashlib import sha256
from pathlib import Path
from typing import Any

from space_nav.research_precision_audit import audit
import test_research_common_entry_coast_campaign as cold
from test_research_precision_campaign import _put

artificial_parent = cold.artificial_parent


def test_audit_refuses_rehashed_false_coepoch(
    tmp_path: Path, artificial_parent: dict[str, Any],
) -> None:
    directory, result, log, exit_code = cold._cold(tmp_path, artificial_parent, "noncoeval")
    assert exit_code == 0, log
    assert audit(directory)["coeval"] is False
    link = result["decisions"][0]
    path = directory / link["path"]
    decision = cold._read(path)
    decision["payload"]["time"] = {"equal": True, "delta_s_hex": 0.0.hex()}
    _put(path, decision)
    link["sha256"] = result["last_record_sha256"] = sha256(path.read_bytes()).hexdigest()
    result["termination"] = "coast-compared"
    _put(directory / "result.json", result)
    check = audit(directory)
    assert check["passed"] is False and check["complete"] is False
    assert "native pair comparison disagrees" in check["first_error"]
