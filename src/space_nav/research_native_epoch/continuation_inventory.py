"""Current qualification inputs, separate from frozen E45 mission admission.

This descriptive inventory grants neither source compatibility nor dispatch.
Manufactured control collection and its independent audit use these exact pins;
a mission entry must separately require its reviewed current-source authority.
"""

from __future__ import annotations

from pathlib import Path

from . import inputs
from .ignition_workflow import Boundary
from ..research_e31.tnw_refusal_contract import file_sha256, is_sha256
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import require

DYNAMIC_COLLECTOR = "tests/test_e46_inventory.py"
COLLECTORS = ("tests/test_research_ignition_native.py",
              "tests/test_research_checkpoint_native.py")


def current_inventory(repo: Path, boundary: Boundary, bundle: CaseData) -> CaseData:
    """Bind current runtime/source/collector bytes without historical admission.

    This is also the fixed manufactured-plan input view. The separately admitted
    trial plan and independently reviewed source delta belong to the caller's
    mission qualification; this function never manufactures either authority.
    """
    current = boundary.inputs(repo)
    require(type(current) is dict and set(current) == {"sources", "runtime"}
            and type(current["runtime"]) is dict and type(current["sources"]) is dict
            and bool(current["sources"]), "E46 malformed current inventory")
    require(all(type(name) is str and name.startswith("src/space_nav/")
                and name.endswith(".py") and is_sha256(pin)
                for name, pin in current["sources"].items()),
            "E46 malformed current source identity")
    archive_sha256 = boundary.archive(repo).sha256
    require(is_sha256(archive_sha256) and is_sha256(bundle["design_sha256"]),
            "E46 malformed archive/design identity")
    return {"inputs": current, "archive_sha256": archive_sha256,
            "design_sha256": bundle["design_sha256"], "plan_sha256": digest(bundle["plan"]),
            "retained_inputs_sha256": bundle["source_receipts"],
            "installed_source_binary_sha256": bundle["installed_source_binary_sha256"],
            "native_control_inputs_sha256": bundle["native_control_inputs_sha256"],
            "collector_source_sha256": {
                name: file_sha256(inputs.safe_file(repo, name)) for name in COLLECTORS},
            "dynamic_collector_source_sha256": {
                DYNAMIC_COLLECTOR: file_sha256(inputs.safe_file(repo, DYNAMIC_COLLECTOR))}}
