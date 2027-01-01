"""Cold replay of exact portable JUnit identities and recorded Conda bytes."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import ci_environment as environment_guard

SOURCE_ENVIRONMENT = Path(__file__).resolve().parents[1] / "environment.yml"


def need(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def sha(path: Path) -> str:
    need(path.is_file() and not path.is_symlink(), "regular evidence file required")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def junit_identity(nodeid: str) -> tuple[str, str]:
    """Use pytest8.4.2 JUnit spelling, protecting :: inside parameters."""
    path, bracket, params = nodeid.partition("[")
    names = path.split("::")
    names[0] = re.sub(r"\.py$", "", names[0].replace("/", "."))
    name = names[-1] + bracket + params
    def escape(match: re.Match[str]) -> str:
        value = ord(match.group())
        return f"#x{value:02X}" if value <= 0xFF else f"#x{value:04X}"
    # Same invalid-character visual encoding as pinned pytest's bin_xml_escape.
    pattern = "[^\u0009\u000a\u000d\u0020-\u007e\u0080-\ud7ff\ue000-\ufffd\u10000-\u10ffff]"
    return ".".join(names[:-1]), re.sub(pattern, escape, name)


def validate_junit(path: Path, expected: list[str], reports: dict) -> dict:
    cases = ET.parse(path).findall(".//testcase")
    expected_keys = [junit_identity(node) for node in expected]
    actual_keys = [(case.get("classname"), case.get("name")) for case in cases]
    need(len(expected_keys) == len(set(expected_keys)), "ambiguous expected JUnit identity")
    need(len(actual_keys) == len(set(actual_keys)) and Counter(actual_keys) == Counter(expected_keys),
         "JUnit testcase identities differ, duplicate or omitted")
    need(set(reports) == set(expected), "reports are not exact selected IDs")
    by_identity = dict(zip(expected_keys, expected, strict=True))
    for key, case in zip(actual_keys, cases, strict=True):
        phases = reports[by_identity[key]]
        # Recompute the maintained ci_report completeness rule from raw phases.
        need(isinstance(phases, dict) and {"setup", "teardown"} <= phases.keys()
             and set(phases) <= {"setup", "call", "teardown"}
             and all(outcome in {"passed", "skipped"} for outcome in phases.values())
             and (phases["setup"] != "passed" or "call" in phases)
             and (phases["setup"] != "skipped" or "call" not in phases),
             "incomplete, failed or illegal original test phases")
        need(case.find("failure") is None and case.find("error") is None, "JUnit failure/error")
        need((case.find("skipped") is not None) == ("skipped" in phases.values()),
             "JUnit skip status differs from original report")
    raw = json.dumps(sorted(expected_keys), ensure_ascii=True, separators=(",", ":")).encode()
    return {"cases": len(cases), "identity_sha256": hashlib.sha256(raw).hexdigest()}


def validate_environment(output: Path, context: dict) -> dict:
    raw = output / "conda-explicit.before-install.txt"
    sha(raw)
    receipt_path = output / "environment-verified.json"
    sha(receipt_path)
    receipt = json.loads(receipt_path.read_bytes())
    # Authenticates full lock bytes,389 packages,12 direct pins and source YAML.
    replay = environment_guard.verify(environment_guard.DEFAULT_LOCK, [SOURCE_ENVIRONMENT], raw)
    need(replay["raw_inventory_matches"] is True, "raw retained Conda bytes differ from pinned lock")
    need(receipt.get("schema_version") == 1 and receipt.get("operation") == "verify"
         and receipt.get("success") is True
         and receipt.get("expected_lock_sha256") == environment_guard.LOCK_SHA256
         and receipt.get("expected_source_sha256") == environment_guard.SOURCE_SHA256,
         "original environment verification receipt differs")
    for key in ("lock_sha256", "lock_bytes", "packages", "platform", "direct_packages",
                "package_payload_hashes_recorded", "actual_sha256", "actual_bytes", "raw_inventory_matches"):
        need(receipt.get(key) == replay[key], "environment raw/replayed receipt differs: " + key)
    need(receipt["actual_file"] == context["conda_explicit_path"]
         and receipt["lock_file"] == context["lock_path"]
         and receipt["source_environments"] == [{"path": context["measured_source_environment"],
                                                 "sha256": environment_guard.SOURCE_SHA256}],
         "original environment paths/source receipt differ")
    return {"actual_sha256": replay["actual_sha256"], "actual_bytes": replay["actual_bytes"],
            "lock_sha256": replay["lock_sha256"], "source_sha256": environment_guard.SOURCE_SHA256}
