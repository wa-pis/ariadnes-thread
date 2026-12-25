"""Synthetic SI acceptance checks for the isolated payload example."""

import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1] / "examples" / "payload_planning"

# The standalone example is outside src and is absent from isolated Python's path.
with pytest.MonkeyPatch.context() as paths:
    paths.syspath_prepend(str(ROOT.parents[1]))
    from examples.payload_planning.planner import (
        InputError,
        combinations_for,
        frontier,
        search,
    )

Data = dict[str, Any]


@pytest.fixture
def case() -> Data:
    return json.loads((ROOT / "reference.json").read_text(encoding="utf-8"))


def test_reference_and_priority(case: Data) -> None:
    result = search(case, "reserve", 3)
    assert [(p.name, p.load_kg, p.margin_kg, p.fluid_kg) for p in result.plans] == [
        ("A", 95, 5, 80),
        ("B", 100, 0, 70),
        ("C", 100, 0, 50),
    ]
    assert frontier(result) == ("C", "B", "A")
    assert result.plans[1].fluid_m3 == pytest.approx(0.0875, abs=1e-12)
    assert result.plans[1].occupied_m3 == pytest.approx(0.15, abs=1e-12)
    assert result.plans[1].center_m == pytest.approx((0.375, 0.30, 0.24925), abs=1e-12)
    assert search(case, "science", 3).plans[0].name == "C"
    assert search(case, "volume", 3).plans[0].name == "C"
    assert search(case, "reserve", 3) == result


def test_partial(case: Data) -> None:
    result = search(case, "science", 2)
    assert (result.examined, result.total, result.plans[0].name) == (2, 3, "B")


def test_generate(case: Data) -> None:
    case["manifests"] = combinations_for(case)
    r = search(case, "science", 10)
    assert r.examined == 4 and len(r.plans) == 3
    assert "incompatible" in r.rejected[0][1]


@pytest.mark.parametrize(
    "value", [True, 0, -1, None, float("inf"), float("nan"), "800"]
)
def test_density(case: Data, value: object) -> None:
    case["material"]["density_kg_m3"] = value
    with pytest.raises(InputError, match="density"):
        search(case, "reserve", 3)


def test_constraints(case: Data) -> None:
    case["required"] = ["Спектрометр"]
    case["reserve_kg"] = 60
    result = search(case, "reserve", 3)
    assert not result.plans and ("C", "reserve shortfall 10 kg") in result.rejected
    case["manifests"]["C"]["fill_kg"] = 60
    assert ("C", "overweight 10 kg") in search(case, "reserve", 3).rejected


def test_explicit_fill(case: Data) -> None:
    case["manifests"]["A"].update(fill_kg=81, fill_m3=0.1)
    assert ("A", "tank excess 1 kg") in search(case, "science", 3).rejected
    case["manifests"]["A"]["fill_kg"] = 65
    assert "inconsistent" in search(case, "science", 3).rejected[0][1]


def test_volume_is_insufficient_proof(case: Data) -> None:
    tank = case["items"]["Модуль"]
    tank.update(size_m=[1.2, 0.5, 0.2], mounts_m=[[0, 0, 0]])
    case["bay_m"] = [1, 0.6, 0.3]
    assert "0.2 m" in search(case, "reserve", 1).rejected[0][1]


def test_balance(case: Data) -> None:
    case["offset_limit_m"][0] = 0.05
    case["items"]["Модуль"]["mounts_m"] = [[0.26, 0.05, 0.05]]
    assert "0.01 m" in search(case, "reserve", 1).rejected[0][1]


def test_mounts_and_rotation(case: Data) -> None:
    camera = case["items"]["Камера"]
    camera["mounts_m"] = [[0, 0, 0], [0.605, 0, 0]]
    assert "overlap" in search(case, "reserve", 2).rejected[0][1]
    camera["mounts_m"].append([0.74, 0, 0])
    camera["orientations_m"] = [[0.25, 0.4, 0.3]]
    assert search(case, "reserve", 2).plans[1].placements[1].size_m == (0.25, 0.4, 0.3)
    camera["orientations_m"] = [[0.1, 0.1, 0.1]]
    with pytest.raises(InputError, match="rotation"):
        search(case, "reserve", 2)


def test_conservation(case: Data) -> None:
    case["event"].update(mode="transfer", transfer_kg=60)
    assert not search(case, "reserve", 3).plans
    case["event"].update(connected=True, loss_kg=2, consumed_kg=5)
    result = search(case, "science", 3)
    stock = result.plans[0].stock
    assert result.plans[0].name == "B"
    assert stock.module_kg == 8 and stock.usable_kg == 55
    assert stock.probe_kg + stock.module_kg + stock.consumed_kg + stock.lost_kg == 70
    assert result.rejected[0][0] == "C"
    case["event"]["receiver_capacity_kg"] = 59
    assert not search(case, "reserve", 3).plans


@pytest.mark.parametrize(
    "mode,aboard,usable",
    [("separate", 0, 0), ("attached", 70, 0), ("activated", 70, 70)],
)
def test_activation(case: Data, mode: str, aboard: float, usable: float) -> None:
    case["event"]["mode"] = mode
    case["reserve_kg"] = 0
    p = search(case, "science", 2).plans[0]
    assert (
        p.load_kg == 100 and p.stock.probe_kg == aboard and p.stock.usable_kg == usable
    )
    assert p.stock.attached_tare_kg == (15 if aboard else 0)


def test_duplicate(case: Data) -> None:
    case["manifests"]["A"]["items"] *= 2
    with pytest.raises(InputError, match="duplicate"):
        search(case, "science", 3)


def test_app(monkeypatch: pytest.MonkeyPatch) -> None:
    from streamlit.testing.v1 import AppTest

    monkeypatch.syspath_prepend(str(ROOT.parents[1]))
    # Use the same bounded wait for cold startup and every widget rerun.
    t = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not t.exception and t.metric[2].value == "50 кг"
    t.sidebar.checkbox[0].check().run()
    assert not t.exception and len(t.warning) == 1
    t.sidebar.radio[0].set_value("Запас зонда").run()
    assert not t.exception and t.metric[2].value == "80 кг"
    t.sidebar.number_input[1].set_value(90.0).run()
    assert not t.exception and not t.metric and t.warning
    t.sidebar.number_input[1].set_value(0.0).run()
    t.sidebar.selectbox[0].set_value("transfer").run()
    assert not t.exception and not t.metric
    t.sidebar.checkbox[1].check().run()
    t.sidebar.number_input[3].set_value(60.0).run()
    assert not t.exception and t.metric[2].value == "60 кг"
