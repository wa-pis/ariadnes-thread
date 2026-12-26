"""Artificial invariants for E46 surrogate construction and cold replay."""
from copy import deepcopy
import builtins
import math
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e41 import continuation_model as m, numerics as n


def row(values: tuple[float, ...]) -> dict[str, Any]:
    signed = tuple(v*n.PROFILE_GATES[i//3] for i, v in enumerate(values))+(0.0,)
    return {"status": "complete", "eligible": True, "cutoff_reserve_kg": 100.0,
            "left_state_hex": n.words((*signed[:6], 1000.0)),
            "right_state_hex": n.words((0.0,)*6+(1000.0,)),
            "cutoff": n.words((0.0,)*6+(900.0,)),
            "residual": {"signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": n.words(signed),
                         "position_m": math.hypot(*signed[:3]),
                         "speed_m_s": math.hypot(*signed[3:6]), "mass_kg": 0.0}}


def anchor(value: dict[str, Any]) -> dict[str, Any]:
    return {"states": {"T2": value}, "left_profile_spread": {"position_m": 0.01, "speed_m_s": 1e-8},
            "right_profile_spread": {"position_m": 0.02, "speed_m_s": 2e-8}}


def initial(*, high_offset: float = 0.0) -> tuple[dict[str, Any], list[str], dict[str, Any]]:
    matrix = [[10.0 if i == j else 0.0 for j in range(7)] for i in range(6)]
    prior = {"fine": matrix, "coarse": deepcopy(matrix), "noise": [0.01, 0.02], "widths": [0.25, 0.125]}
    center = (0.0, 0.0, 20.0, 0.0, 0.0, 20.0, 0.0)
    previous = (-n.D[0], *center[1:])
    low_before, low = row((10.0, 0.0, 0.0, 20.0, 0.0, 0.0)), row((20.0, 0.0, 0.0, 20.0, 0.0, 0.0))
    high = row((20.0+high_offset, 0.0, 0.0, 20.0+high_offset, 0.0, 0.0))
    model = m.initialize(prior, low_before, low, high, n.words(previous), n.words(center), anchor(high),
                         provenance={"fixture": "artificial"})
    return model, n.words(center), high


def test_constant_fidelity_offset_changes_intercept_not_derivative() -> None:
    first, _, _ = initial()
    shifted, _, _ = initial(high_offset=100.0)
    assert shifted["fine"] == first["fine"]
    assert shifted["baseline_scaled"][0] == 120.0
    assert shifted["update"]["fidelity"] == "L-to-L"
    assert shifted["physical_rank"] is None and shifted["surrogate_rank"] == 6
    assert shifted["noise"] == [0.01, 0.02]


def test_broyden_secant_is_replayed_without_numpy_or_optimizer(monkeypatch: pytest.MonkeyPatch) -> None:
    model, _, _ = initial()
    original = builtins.__import__

    def guarded(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.split('.')[0] in ('numpy', 'scipy', 'tudatpy', 'spiceypy'):
            raise AssertionError('cold imported '+name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', guarded)
    assert m.audit(model) == model
    tampered = deepcopy(model)
    tampered["fine"][0][0] = math.nextafter(tampered["fine"][0][0], math.inf)
    with pytest.raises(ValueError, match='saved operands'):
        m.audit(tampered)


def test_saved_column_is_diagnostic_and_does_not_overwrite_secant() -> None:
    model, center, high = initial()
    inputs = deepcopy(model["inputs"])
    inputs["diagnostics"] = [{"axis": 0, "level": "fine", "column": [999.0, 0.0, 0.0, 0.0, 0.0, 0.0]}]
    changed = m._build(inputs)
    assert changed["fine"] == model["fine"]
    assert changed["saved_diagnostics"][0]["model_minus_saved_column"][0] == -989.0
    accepted = row((10.0, 0.0, 0.0, 10.0, 0.0, 0.0))
    next_center = n.words(tuple(float.fromhex(v)-n.D[i] for i, v in enumerate(center)))
    updated = m.accepted_update(changed, high, accepted, center, next_center, anchor(accepted))
    assert updated["update"]["fidelity"] == 'H-to-H'
    assert updated["noise"][0] >= changed["noise"][0]
    assert m.audit(updated) == updated


def test_zero_and_unrepresentable_secants_refuse() -> None:
    model, center, high = initial()
    with pytest.raises(ValueError, match='denominator'):
        m.accepted_update(model, high, high, center, center, anchor(high))
    tiny = list(center)
    tiny[0] = math.nextafter(0.0, 1.0).hex()
    with pytest.raises(ValueError, match='secant'):
        m.accepted_update(model, high, high, center, tiny, anchor(high))


def test_imposed_fine_coarse_agreement_does_not_remove_old_resolution_floor() -> None:
    model, _, _ = initial()
    inputs = deepcopy(model['inputs'])
    inputs['prior_resolution_floor'] = 3.0
    updated = m._build(inputs)
    assert updated['surrogate_resolution_floor'] == 3.0
    assert updated['noise'] == model['noise']


def test_rank_loss_is_surrogate_only_and_invalid_svd_witness_refuses() -> None:
    model, center, high = initial()
    after = row((20.0, 0.0, 0.0, 20.0, 0.0, 0.0))
    target = list(center)
    target[0] = n.D[0].hex()
    updated = m.accepted_update(model, high, after, center, target, anchor(after))
    assert updated['surrogate_rank'] == 5 and not updated['admitted']
    assert updated['physical_rank'] is None
    tampered = deepcopy(model)
    tampered['spectra']['fine']['u'][0][0] = 0.5
    with pytest.raises(ValueError, match='orthonormal'):
        m.audit(tampered)


def test_saved_initializer_requires_authenticated_retention_before_calculation(tmp_path: Path) -> None:
    root = tmp_path/'docs/adr/experiments/0445'
    root.mkdir(parents=True)
    (root/'retention.json').write_text('{}')
    _, _, high = initial()
    with pytest.raises(ValueError, match='retention differs'):
        m.saved_initial(tmp_path, high, anchor(high))
