"""Finite search over declared cargo manifests and mount positions, in SI units."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from math import prod
from typing import Any

Vector = tuple[float, float, float]
EPS = 1e-9  # absolute comparison tolerance in the indicated SI unit


class InputError(ValueError):
    """Malformed planning data, distinct from a rejected load."""


def number(value: object, key: str, positive: bool = False) -> float:
    if (
        type(value) not in (int, float)
        or not 0 <= value <= 1e12
        or (positive and value == 0)
    ):
        raise InputError(
            f"{key}: expected a finite {'positive' if positive else 'nonnegative'} number ≤ 1e12"
        )
    return float(value)


def vector(value: object, key: str, positive: bool = False) -> Vector:
    if not isinstance(value, list) or len(value) != 3:
        raise InputError(f"{key}: expected three coordinates")
    x, y, z = (number(v, key, positive) for v in value)
    return x, y, z


@dataclass(frozen=True, slots=True)
class Placement:
    name: str
    origin_m: Vector
    size_m: Vector
    mass_kg: float


@dataclass(frozen=True, slots=True)
class Inventory:
    module_kg: float
    probe_kg: float
    usable_kg: float
    consumed_kg: float
    lost_kg: float
    attached_tare_kg: float


def inventory(fill_kg: float, tare_kg: float, event: dict[str, Any]) -> Inventory:
    """Track only the additional supply. Carrier propulsion never draws from it."""
    number(fill_kg, "fill_kg")
    number(tare_kg, "tare_kg")
    mode = event["mode"]
    moved, loss, consumed, capacity = (
        number(event[k], k)
        for k in ("transfer_kg", "loss_kg", "consumed_kg", "receiver_capacity_kg")
    )
    if mode not in ("separate", "transfer", "attached", "activated"):
        raise InputError("mode")
    if mode != "transfer" and (moved or loss):
        raise InputError("transfer quantities require transfer mode")
    if mode == "transfer" and event["connected"] is not True:
        raise InputError("no compatible connection")
    if moved > capacity or moved + loss > fill_kg + EPS:
        raise InputError("transfer exceeds source or receiver capacity")
    attached = mode in ("attached", "activated")
    probe = fill_kg if attached else moved
    available = 0.0 if mode == "attached" else probe
    if consumed > available + EPS:
        raise InputError("consumption exceeds usable reserve")
    return Inventory(
        0.0 if attached else max(0.0, fill_kg - moved - loss),
        max(0.0, probe - consumed),
        max(0.0, available - consumed),
        consumed,
        loss,
        tare_kg if attached else 0.0,
    )


@dataclass(frozen=True, slots=True)
class Plan:
    name: str
    placements: tuple[Placement, ...]
    load_kg: float
    margin_kg: float
    fluid_kg: float
    fluid_m3: float
    occupied_m3: float
    center_m: Vector
    score: float
    stock: Inventory


@dataclass(frozen=True, slots=True)
class Search:
    plans: tuple[Plan, ...]
    rejected: tuple[tuple[str, str], ...]
    examined: int
    total: int


def placement_error(boxes: tuple[Placement, ...], bay: Vector, gap: float) -> str:
    for i, a in enumerate(boxes):
        for axis, (p, d, b) in enumerate(zip(a.origin_m, a.size_m, bay)):
            if p + d > b + EPS:
                return f"{a.name}: {'XYZ'[axis]} +{p + d - b:.6g} m"
        for b_box in boxes[:i]:
            if all(
                x + dx + gap > y + EPS and y + dy + gap > x + EPS
                for x, dx, y, dy in zip(
                    a.origin_m, a.size_m, b_box.origin_m, b_box.size_m
                )
            ):
                return f"{a.name} / {b_box.name}: overlap or clearance"
    return ""


def _options(name: str, item: dict[str, Any], extra: float) -> tuple[Placement, ...]:
    mass = number(item["mass_kg"], name + ".mass_kg", True) + extra
    size = vector(item["size_m"], name + ".size_m", True)
    mounts = item["mounts_m"]
    if not isinstance(mounts, list) or not mounts:
        raise InputError(name + ".mounts_m")
    orientations = [size]
    for v in item.get("orientations_m", []):
        orientation = vector(v, name + ".orientations_m", True)
        if sorted(orientation) != sorted(size):
            raise InputError(name + ".orientations_m: invalid rotation")
        orientations.append(orientation)
    return tuple(
        Placement(name, vector(p, name + ".mounts_m"), d, mass)
        for p in mounts
        for d in orientations
    )


def combinations_for(data: dict[str, Any]) -> dict[str, Any]:
    """Generate all subsets of up to twelve optional items with the tank."""
    tank = data["tank"]
    others = sorted(set(data["items"]) - {tank})
    if len(others) > 12:
        raise InputError("Too many optional items (maximum 12)")
    groups = (
        group for n in range(len(others) + 1) for group in combinations(others, n)
    )
    return {
        f"P{i:04d}": {"items": [tank, *group], "fill_kg": "max"}
        for i, group in enumerate(groups, 1)
    }


def _search(data: dict[str, Any], objective: str, limit: int) -> Search:
    bay = vector(data["bay_m"], "bay_m", True)
    gap = number(data["clearance_m"], "clearance_m")
    bounds = vector(data["offset_limit_m"], "offset_limit_m")
    allowance = number(data["allowance_kg"], "allowance_kg", True)
    reserve = number(data["reserve_kg"], "reserve_kg")
    material = data["material"]
    if not all(
        isinstance(material[k], str) and material[k].strip()
        for k in ("name", "state", "conditions")
    ):
        raise InputError("material metadata")
    rho = number(material["density_kg_m3"], "density_kg_m3", True)
    cap = number(data["capacity_m3"], "capacity_m3", True)
    items = data["items"]
    tank = data["tank"]
    if cap > prod(vector(items[tank]["size_m"], tank, True)) + EPS:
        raise InputError("capacity exceeds envelope")
    if (
        type(limit) is not int
        or limit < 1
        or objective not in ("reserve", "science", "volume")
    ):
        raise InputError("limit or objective")
    required = data["required"]
    forbidden = data["incompatible"]
    if not isinstance(required, list) or not set(required) <= items.keys():
        raise InputError("required")
    if not isinstance(forbidden, list) or any(
        not isinstance(pair, list)
        or len(set(pair)) != 2
        or len(pair) != 2
        or not set(pair) <= items.keys()
        for pair in forbidden
    ):
        raise InputError("incompatible")
    event = data["event"]
    if (
        event["mode"] not in ("activated", "transfer", "attached", "separate")
        or type(event["connected"]) is not bool
    ):
        raise InputError("invalid mode or connection")
    for field in ("transfer_kg", "loss_kg", "receiver_capacity_kg", "consumed_kg"):
        number(event[field], field)
    if event["mode"] != "transfer" and (event["transfer_kg"] or event["loss_kg"]):
        raise InputError("transfer quantities require transfer mode")
    if not all(isinstance(k, str) and k.strip() for k in items):
        raise InputError("invalid item name")
    choices = data["manifests"]
    if not isinstance(choices, dict) or not choices:
        raise InputError("manifests")
    plans: list[Plan] = []
    rejected: list[tuple[str, str]] = []
    examined = 0
    for name, manifest in sorted(choices.items()):
        if examined == limit:
            break
        examined += 1
        names = manifest["items"]
        if (
            not isinstance(names, list)
            or not names
            or len(set(names)) != len(names)
            or not set(names) <= items.keys()
            or tank not in names
        ):
            raise InputError(f"{name}: invalid or duplicate item or missing tank")
        missing = set(required) - set(names)
        if missing:
            rejected.append((name, "missing: " + ", ".join(sorted(missing))))
            continue
        bad = next((p for p in forbidden if set(p) <= set(names)), None)
        if bad:
            rejected.append((name, "incompatible: " + ", ".join(bad)))
            continue
        dry = sum(number(items[k]["mass_kg"], k, True) for k in names)
        fill = manifest["fill_kg"]
        fluid = (
            min(cap * rho, max(0.0, allowance - dry))
            if fill == "max"
            else number(fill, "fill_kg")
        )
        load = dry + fluid
        if fluid > cap * rho + EPS:
            rejected.append((name, f"tank excess {fluid - cap * rho:.6g} kg"))
            continue
        if load > allowance + EPS:
            rejected.append((name, f"overweight {load - allowance:.6g} kg"))
            continue
        if (
            "fill_m3" in manifest
            and abs(number(manifest["fill_m3"], "fill_m3") * rho - fluid) > EPS
        ):
            rejected.append((name, "inconsistent fluid mass and volume"))
            continue
        try:
            stock = inventory(fluid, items[tank]["mass_kg"], data["event"])
        except InputError as exc:
            rejected.append((name, str(exc)))
            continue
        if stock.usable_kg + EPS < reserve:
            rejected.append(
                (name, f"reserve shortfall {reserve - stock.usable_kg:.6g} kg")
            )
            continue
        score = sum(number(items[k]["score"], k + ".score") for k in names)
        options = [_options(k, items[k], fluid if k == tank else 0.0) for k in names]
        if prod(map(len, options)) > 100_000:
            raise InputError(f"{name}: more than 100000 mount combinations")
        for boxes in product(*options):
            problem = placement_error(boxes, bay, gap)
            if problem:
                continue
            x, y, z = (
                sum(b.mass_kg * (b.origin_m[j] + b.size_m[j] / 2) for b in boxes) / load
                for j in range(3)
            )
            center = (x, y, z)
            excess = max(abs(c - s / 2) - tol for c, s, tol in zip(center, bay, bounds))
            if excess > EPS:
                problem = f"launch load center offset exceeds limit by {excess:.6g} m"
                continue
            plans.append(
                Plan(
                    name,
                    boxes,
                    load,
                    allowance - load,
                    fluid,
                    fluid / rho,
                    sum(prod(b.size_m) for b in boxes),
                    center,
                    score,
                    stock,
                )
            )
            break
        else:
            rejected.append((name, problem))

    def rank(p: Plan) -> tuple[float, float, float, str]:
        value = {
            "reserve": p.stock.usable_kg,
            "science": p.score,
            "volume": p.occupied_m3,
        }[objective]
        return (-value, -p.stock.usable_kg, -p.score, p.name)

    return Search(
        tuple(sorted(plans, key=rank)), tuple(rejected), examined, len(choices)
    )


def search(data: dict[str, Any], objective: str, limit: int) -> Search:
    """Compare specified manifests and approved mounts. All dimensions use SI."""
    try:
        return _search(data, objective, limit)
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise InputError(f"Invalid scenario field: {exc}") from exc


def frontier(result: Search) -> tuple[str, ...]:
    """Maximize score and usable reserve among examined feasible plans."""
    best = -1.0
    selected: list[str] = []
    ordered = sorted(result.plans, key=lambda p: (-p.score, -p.stock.usable_kg, p.name))
    previous = None
    for p in ordered:
        if p.stock.usable_kg > best or previous == (p.score, p.stock.usable_kg):
            selected.append(p.name)
            best = p.stock.usable_kg
            previous = (p.score, best)
    return tuple(selected)
