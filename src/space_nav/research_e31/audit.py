"""Saved-data E31 response and confirmation audit, independent of production dynamics."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from typing import Any

_T2 = "precision-fixed-origin-rkdp87-t2-v1"
_T3 = "precision-fixed-origin-rkdp87-t3-v1"
# The existing closure/absolute-agreement policy uses binary64 thresholds.
_AGREEMENT = (Fraction(10)**2, Fraction(0.0001)**2, Fraction(1e-6)**2)
_CLOSURE = (Fraction(1000)**2, Fraction(0.01)**2)
_ROLES = ("seed-t2", "seed-t3", "probe-t2", "probe-t3")


class E31AuditError(ValueError):
    """The saved E31 rows do not support the requested audit."""


def _require(ok: bool, label: str) -> None:
    if not ok:
        raise E31AuditError(label)


def _array(value: object, size: int, label: str) -> list[Any]:
    if type(value) is not list or len(value) != size:
        raise E31AuditError(f"{label}: expected {size} entries")
    return value


def _word(raw: object, label: str) -> float:
    if type(raw) is not str:
        raise E31AuditError(f"{label}: canonical binary64 required")
    try:
        x = float.fromhex(raw)
    except (ValueError, OverflowError) as exc:
        raise E31AuditError(f"{label}: canonical binary64 required") from exc
    _require(isfinite(x) and x.hex() == raw, f"{label}: canonical finite binary64 required")
    return x


def _number(raw: object, label: str) -> float:
    if type(raw) not in (float, int):
        raise E31AuditError(f"{label}: finite binary64 required")
    try:
        x = float(raw)
    except OverflowError as exc:
        raise E31AuditError(f"{label}: finite binary64 required") from exc
    _require(isfinite(x) and x == raw, f"{label}: finite exact binary64 required")
    return x


def _field(row: dict[str, Any], key: str) -> Any:
    if key not in row:
        raise E31AuditError("missing E31 row field: "+key)
    return row[key]


def _difference(a: tuple[Fraction, ...], b: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    return tuple(x-y for x, y in zip(a, b, strict=True))


def _norm2(values: tuple[Fraction, ...]) -> Fraction:
    return sum((x*x for x in values), Fraction())


@dataclass(frozen=True, slots=True)
class _Saved:
    """A closed-format numerical observation from an audited receipt, not a trajectory."""

    profile: str
    controls: tuple[str, ...]
    parameters: tuple[str, ...]
    phase: str
    target: tuple[str, ...]
    native_epochs: tuple[str, ...]
    boundary_words: tuple[tuple[str, ...], ...]
    boundaries: tuple[tuple[Fraction, ...], ...]
    mass_words: tuple[str, ...]
    masses: tuple[Fraction, ...]
    target_miss_squared: tuple[Fraction, Fraction]


def _saved(row: dict[str, Any], profile: str | None = None) -> _Saved:
    _require(type(row) is dict, "E31 completed receipt object required")
    observed = _field(row, "e31_profile")
    _require(observed in (_T2, _T3) and (profile is None or observed == profile),
             "unexpected E31 profile identification/order")
    controls = tuple(_array(_field(row, "controls_hex"), 6, "controls"))
    command = tuple(_word(x, "control") for x in controls)
    _require(command[2] > 0 and command[5] > 0, "nonpositive literal burn duration")
    par = _field(row, "parameters_hex")
    _require(type(par) is list and len(par) in (6, 7), "physical chart and optional phase offset required")
    parameters = tuple(par)
    for x in parameters:
        _word(x, "chart parameter")
    phase = _field(row, "phase_hex")
    _word(phase, "arrival phase")
    target = tuple(_array(_field(row, "target_si_hex"), 6, "shared target state"))
    wanted = tuple(_word(x, "target component") for x in target)

    epochs = []
    for item in _array(_field(row, "e31_native_epochs"), 4, "four native boundary receipts"):
        _require(type(item) is dict and set(item) == {"actual", "scheduled"}, "malformed native epoch receipt")
        actual, scheduled = item["actual"], item["scheduled"]
        _require(type(actual) is str and type(scheduled) is str and 0 < len(actual) <= 256
                 and actual == scheduled, "actual native key does not match scheduled key")
        epochs.append(actual)
    _require(len(set(epochs)) == 4, "distinct native boundary keys required")

    boundary = tuple(tuple(_number(x, "state component") for x in _array(y, 6, "six SI components"))
                     for y in _array(_field(row, "boundary_states_si"), 4, "four boundary states"))
    masses = tuple(_number(x, "boundary mass") for x in _array(_field(row, "boundary_masses_kg"), 4, "four masses"))
    _require(all(x > 0 for x in masses), "nonpositive boundary mass")
    # Keep the existing binary64 subtraction-before-norm closure policy, not an
    # alternate terminal subtraction with an extra exactness claim.
    residual = tuple(_number(x-y, "same-phase SI residual") for x, y in zip(boundary[-1], wanted, strict=True))
    miss = (_norm2(tuple(map(Fraction, residual[:3]))), _norm2(tuple(map(Fraction, residual[3:]))))
    return _Saved(
        observed, controls, parameters, phase, target, tuple(epochs),
        tuple(tuple(x.hex() for x in y) for y in boundary), tuple(tuple(map(Fraction, y)) for y in boundary),
        tuple(x.hex() for x in masses), tuple(map(Fraction, masses)), miss,
    )


def _point(row: _Saved) -> tuple[tuple[str, ...], tuple[str, ...], str, tuple[str, ...]]:
    return row.controls, row.parameters, row.phase, row.target


def _within(values: tuple[Fraction, ...], limits: tuple[Fraction, ...]) -> bool:
    return all(value <= limit for value, limit in zip(values, limits, strict=True))


def _closed(saved: _Saved) -> bool:
    return _within(saved.target_miss_squared, _CLOSURE)


def closed(row: dict[str, Any]) -> bool:
    """Check inclusive same-phase SI closure on a saved observation."""
    return _closed(_saved(row))


def _comparison(t2: _Saved, t3: _Saved) -> dict[str, Any]:
    _require(_point(t2) == _point(t3), "profile comparison requires one command and target phase")
    _require(t2.native_epochs == t3.native_epochs, "all four profile boundaries must be native coepochs")
    boundaries = []
    for i, (x, y, m, n) in enumerate(zip(t2.boundaries, t3.boundaries, t2.masses, t3.masses, strict=True)):
        delta = _difference(y, x)
        squared = (_norm2(delta[:3]), _norm2(delta[3:]), (n-m)**2)
        boundaries.append({
            "boundary_index": i, "position_squared_m2": str(squared[0]), "velocity_squared_m2_s2": str(squared[1]),
            "mass_squared_kg2": str(squared[2]), "passed": _within(squared, _AGREEMENT),
        })
    return {"passed": all(item["passed"] for item in boundaries), "boundaries": boundaries}


def comparison(t2: dict[str, Any], t3: dict[str, Any]) -> dict[str, Any]:
    """Independently compare all four paired native boundaries with inclusive gates."""
    return _comparison(_saved(t2, _T2), _saved(t3, _T3))


def _block(s2: tuple[Fraction, ...], s3: tuple[Fraction, ...],
           p2: tuple[Fraction, ...], p3: tuple[Fraction, ...], floor: Fraction) -> dict[str, Any]:
    d2, d3 = _difference(p2, s2), _difference(p3, s3)
    seed_difference, probe_difference = _difference(s3, s2), _difference(p3, p2)
    disagreement = _difference(d3, d2)
    signal = min(_norm2(d2), _norm2(d3))
    noise = max(floor, _norm2(seed_difference), _norm2(probe_difference), _norm2(disagreement))
    return {
        "delta_t2": list(map(str, d2)), "delta_t3": list(map(str, d3)),
        "seed_t3_minus_t2": list(map(str, seed_difference)), "probe_t3_minus_t2": list(map(str, probe_difference)),
        "response_t3_minus_t2": list(map(str, disagreement)),
        "signal_squared": str(signal), "noise_squared": str(noise), "resolved": signal > noise,
    }


def _miss(values: tuple[Fraction, Fraction]) -> dict[str, str]:
    return {"position_m2": str(values[0]), "velocity_m2_s2": str(values[1])}


def response(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Reconstruct the strict response gate from the four ordered saved observations."""
    s2, s3, p2, p3 = (_saved(row, expected) for row, expected in zip(
        _array(rows, 4, "four ordered prefit observations"), (_T2, _T3, _T2, _T3), strict=True))
    _require(s2.phase == p2.phase and s2.target == p2.target, "prefit observations must share one fixed target phase")
    _require((s2.native_epochs[0], s2.native_epochs[-1]) == (p2.native_epochs[0], p2.native_epochs[-1]),
             "seed and probe must share ignition and terminal native keys")
    _require(s2.controls != p2.controls and all(s2.controls[i] == p2.controls[i] for i in (0, 1, 3, 4)),
             "distinct fuel-only probe must preserve all four angles")
    _require(len(s2.parameters) == len(p2.parameters) and s2.parameters[2] != p2.parameters[2]
             and s2.parameters[:2]+s2.parameters[3:] == p2.parameters[:2]+p2.parameters[3:],
             "prefit chart probe changed something other than total duration")
    absolute = {"seed": _comparison(s2, s3), "probe": _comparison(p2, p3)}
    endpoints = tuple(x.boundaries[-1] for x in (s2, s3, p2, p3))
    blocks = {"position": _block(*(e[:3] for e in endpoints), _AGREEMENT[0]),
              "velocity": _block(*(e[3:] for e in endpoints), _AGREEMENT[1])}
    return {
        "resolved": all(item["resolved"] for item in blocks.values()), "blocks": blocks, "absolute_agreement": absolute,
        "target_miss_squared": {role: _miss(x.target_miss_squared) for role, x in zip(_ROLES, (s2, s3, p2, p3), strict=True)},
        "target_miss_change_squared": {key: _miss((p.target_miss_squared[0]-s.target_miss_squared[0],
                                                    p.target_miss_squared[1]-s.target_miss_squared[1]))
                                        for key, s, p in (("t2", s2, p2), ("t3", s3, p3))},
    }


def confirmation(selected: dict[str, Any], repeated: dict[str, Any] | None,
                 tighter: dict[str, Any] | None) -> dict[str, Any]:
    """Assess nominal closure, exact replay and conditional T3 using present completed rows only."""
    t2 = _saved(selected, _T2)
    nominal = _closed(t2)
    result: dict[str, Any] = {
        "nominal_closure": nominal, "repeat_exact": None, "t2_replay_closure": None,
        "tighter_closure": None, "numerical_agreement": None, "boundary_agreement": None, "confirmed_closure": False,
    }
    if repeated is None:
        _require(tighter is None, "T3 without the required exact T2 replay")
        return result

    _require(nominal, "T2 replay is conditional on nominal closure")
    replay = _saved(repeated, _T2)
    _require(_point(t2) == _point(replay), "T2 replay changed the command or target phase")
    exact = (replay.native_epochs == t2.native_epochs and replay.boundary_words == t2.boundary_words
             and replay.mass_words == t2.mass_words)
    replay_closed = _closed(replay)
    result.update(repeat_exact=exact, t2_replay_closure=replay_closed)
    if tighter is None:
        return result

    _require(exact and replay_closed, "T3 without a successful exact same-phase T2 replay")
    t3 = _saved(tighter, _T3)
    agreement = _comparison(replay, t3)
    tighter_closed = _closed(t3)
    result.update(tighter_closure=tighter_closed, numerical_agreement=agreement["passed"], boundary_agreement=agreement,
                  confirmed_closure=tighter_closed and agreement["passed"])
    return result
