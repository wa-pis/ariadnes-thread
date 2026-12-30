"""Original first-entry regression extracted unchanged for cheap bridge verification."""
from copy import deepcopy
import math
from pathlib import Path
from types import SimpleNamespace
import pytest
from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e41 import continuation, numerics as n
from space_nav.research_e47 import native_entry as entry, optimization
from test_e47_model import _fixture
from test_e47_continuous_bridge import put

def _pin(repo: Path, name: str) -> dict[str, str]:
    return {"path": name, "sha256": file_sha256(repo / name)}


def test_frozen_baseline_uses_exact_serialized_operands_across_tuple_list_parity(tmp_path: Path) -> None:
    response, center, before = _fixture()
    before["residual"]["residual_si"] = list(n.decode(
        before["residual"]["signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"], 7))
    base = {"seed": {"initial_mass_kg_hex": (2000.0).hex(), "dry_mass_kg_hex": (500.0).hex()},
            "mass_rate": (1.0).hex()}
    bundle = {"anchor": {"epochs_tdb_s_hex": n.words((0.0, 20.0, 100.0, 980.0, 1000.0))}}
    domain = continuation._domain(center, bundle, base)
    proposed = optimization.solve(response, before, domain, 0.25)
    assert proposed["admitted"]
    put(tmp_path / "input.json", {"model": response, "baseline": before, "domain": {
        "center_hex": center, "epochs_tdb_s_hex": n.words(domain.epochs_tdb_s),
        "initial_mass_kg": 2000.0, "dry_mass_kg": 500.0, "mass_rate_kg_s": 1.0}})
    put(tmp_path / "proposal.json", {"schema": entry.saved_entry.SCHEMA,
        "input_sha256": file_sha256(tmp_path / "input.json"), "sources": {}, "runtime": {},
        "retained_execution_authorized": False, "physical_validation": False, "proposal": proposed})
    q = {"proposal": _pin(tmp_path, "proposal.json"), "proposal_input": _pin(tmp_path, "input.json"),
         "proposal_sources": {}, "proposal_runtime": {}}
    actual = deepcopy(before)
    actual["residual"]["residual_si"] = tuple(actual["residual"]["residual_si"])
    actual["left_state_hex"] = tuple(actual["left_state_hex"])
    store = SimpleNamespace(bundle=bundle, checked=lambda *args: deepcopy(actual))
    initial = {"center_hex": center, "t2": "baseline-T2", "model": response, "radius_hex": (2.0).hex()}
    assert entry.frozen_proposal(tmp_path, q, initial, store, base) == proposed
    assert initial["radius_hex"] == (0.25).hex()
    damaged = list(actual["residual"]["residual_si"])
    damaged[0] = math.nextafter(damaged[0], math.inf)
    actual["residual"]["residual_si"] = tuple(damaged)
    with pytest.raises(ValueError, match="frozen proposal baseline differs"):
        entry.frozen_proposal(tmp_path, q, initial, store, base)
