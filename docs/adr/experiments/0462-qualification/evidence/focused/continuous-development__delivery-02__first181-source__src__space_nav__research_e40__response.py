"""Deterministic local stencils and audited affine proposal for E40."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING

from .anchor import PROFILE_GATES, need
from ..research_e36.trial import CaseData, decode, words

if TYPE_CHECKING:
    import numpy as np

ANGLE_RAD = math.radians(1)
D = (ANGLE_RAD, ANGLE_RAD, 10.0, ANGLE_RAD, ANGLE_RAD, 10.0, ANGLE_RAD)
WIDTHS = (0.25, 0.125)


@dataclass(frozen=True, slots=True)
class Probe:
    """One exact normalized offset with its deterministic evidence directory."""

    name: str
    offset: tuple[float, ...]

    def controls(self, start: list[str]) -> tuple[float, ...]:
        """Keep variables continuous across angular wrap for differentiation."""
        return tuple(
            v if z == 0 else v + s * z
            for v, s, z in zip(decode(start, 7), D, self.offset, strict=True)
        )


def plan() -> tuple[Probe, ...]:
    rows = [Probe("baseline", (0.0,) * 7)]
    for axis in range(7):
        for j, h in enumerate(WIDTHS):
            for sign in (1, -1):
                rows.append(
                    Probe(
                        f"d{axis}-{j}-{'plus' if sign == 1 else 'minus'}",
                        tuple(sign * h if i == axis else 0.0 for i in range(7)),
                    )
                )
    return tuple(rows)


def scaled(row: CaseData) -> tuple[float, ...]:
    residual = decode(row["residual"]["signed_rL_minus_rR_vL_minus_vR_mass_kg_hex"], 7)
    return tuple(v / PROFILE_GATES[i // 3] for i, v in enumerate(residual[:6]))


def norms(v: tuple[float, ...]) -> tuple[float, float]:
    return math.hypot(*v[:3]), math.hypot(*v[3:])


def delta(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(v - w for v, w in zip(a, b, strict=True))


def noise(saved: CaseData, repeated: CaseData) -> tuple[float, float]:
    """Empirical two-block floor from observed profile spreads and T2 replay."""
    original = saved["states"]["T2"]
    reference = delta(
        decode(original["left_state_hex"], 7), decode(original["right_state_hex"], 7)
    )
    operands = (
        *decode(original["left_state_hex"], 7),
        *decode(original["right_state_hex"], 7),
    )
    replay = norms(delta(scaled(repeated), scaled(original)))
    values = []
    for i, unit in enumerate(("position_m", "speed_m_s")):
        gate = PROFILE_GATES[i]
        p = i * 3
        ulps = math.hypot(
            *(
                math.ulp(operands[k])
                + math.ulp(operands[k + 7])
                + math.ulp(reference[k])
                for k in range(p, p + 3)
            )
        )
        spreads = (
            saved["left_profile_spread"][unit] + saved["right_profile_spread"][unit]
        )
        values.append(max(spreads / gate, replay[i], ulps / gate))
    return values[0], values[1]


def matrices(rows: list[CaseData]) -> tuple[np.ndarray, np.ndarray]:
    """Central derivatives in normalized, unwrapped coordinates."""
    import numpy as np

    need(
        len(rows) == 29 and all(r["status"] == "complete" for r in rows),
        "incomplete signed stencil",
    )
    values = [scaled(r) for r in rows[1:]]
    coarse, fine = (
        np.asarray(
            [delta(values[4 * i + 2 * j], values[4 * i + 2 * j + 1]) for i in range(7)]
        ).T
        / (2 * h)
        for j, h in enumerate(WIDTHS)
    )
    return coarse, fine


def diagnostics(saved: CaseData, rows: list[CaseData]) -> CaseData:
    """Show noise, signed response, spread and resolved rank before proposal."""
    import numpy as np
    from scipy.linalg import svdvals

    coarse, fine = matrices(rows)
    n = noise(saved, rows[0])
    atol = math.sqrt(2) * max(n) / WIDTHS[1]
    eps = float(svdvals(fine - coarse)[0]) + math.sqrt(7) * atol
    sigma = svdvals(fine)
    rank = int(sum(sigma > eps))
    floors = [math.sqrt(2) * value / WIDTHS[1] for value in n for _ in range(3)]
    both_measured = (np.abs(fine) > np.array(floors)[:, None]) & (
        np.abs(coarse) > np.array(floors)[:, None]
    )
    sign = bool(np.all((np.sign(coarse) == np.sign(fine)) | ~both_measured))
    blocks = [bool(np.any(both_measured[:3, :])), bool(np.any(both_measured[3:, :]))]
    return {
        "coarse": coarse.tolist(),
        "fine": fine.tolist(),
        "noise": list(n),
        "empirical_svd_floor": eps,
        "effective_rank": rank,
        "singular_values": sigma.tolist(),
        "resolved_condition": float(sigma[0] / sigma[rank - 1]) if rank else None,
        "resolved_signs_agree": sign,
        "resolved_blocks": blocks,
        "admitted": rank == 6 and sign and all(blocks),
    }


def proposal(rows: list[CaseData], model: CaseData) -> CaseData:
    """Solve only the affine problem; the solver cannot dispatch a physical arc."""
    import numpy as np
    from scipy.optimize import least_squares

    if not model["admitted"]:
        return {"admitted": False, "reason": "unresolved-response"}
    fine = np.asarray(model["fine"])
    base = np.asarray(scaled(rows[0]))
    result = least_squares(
        lambda z: base + fine @ z,
        np.zeros(7),
        jac=lambda _: fine.copy(),
        bounds=(-1.0, 1.0),
        method="trf",
        tr_solver="exact",
        x_scale=1.0,
        max_nfev=100,
    )
    record = {
        "offset_hex": words(tuple(map(float, result.x))),
        "solver_status": int(result.status),
        "solver_calls": result.nfev,
        "active_box_bounds": result.active_mask.tolist(),
    }
    return prediction(rows, model, record)


def prediction(rows: list[CaseData], model: CaseData, record: CaseData) -> CaseData:
    """Audit the saved affine proposal without running a second optimization."""
    if not model["admitted"]:
        return {"admitted": False, "reason": "unresolved-response"}
    z = decode(record["offset_hex"], 7)
    status, calls, active = (
        record[k] for k in ("solver_status", "solver_calls", "active_box_bounds")
    )
    need(
        all(-1 <= x <= 1 for x in z)
        and type(status) is int
        and status in {-1, 0, 1, 2, 3, 4}
        and type(calls) is int
        and 1 <= calls <= 100
        and len(active) == 7
        and all(type(x) is int and x in (-1, 0, 1) for x in active)
        and all(not a or abs(x - a) <= 1.01e-8 for x, a in zip(z, active, strict=True)),
        "affine proposal outside local box or invalid solver receipt",
    )
    base = scaled(rows[0])
    top = norms(base)
    f, c = (
        delta(
            top,
            norms(
                tuple(
                    math.fsum((b, *(x * y for x, y in zip(row, z, strict=True))))
                    for b, row in zip(base, model[key], strict=True)
                )
            ),
        )
        for key in ("fine", "coarse")
    )
    admit = status > 0 and all(
        a > 5 * n and v > 0 for a, n, v in zip(f, model["noise"], c, strict=True)
    )
    return {
        k: record[k]
        for k in ("offset_hex", "solver_status", "solver_calls", "active_box_bounds")
    } | {
        "admitted": admit,
        "reason": None if admit else "no-robust-two-block-prediction",
        "fine_reductions": f,
        "coarse_reductions": c,
    }


def step_result(
    initial: CaseData, actual: CaseData, model: CaseData, proposed: CaseData
) -> CaseData:
    """Accept an empirical improvement only when both physical blocks improve."""
    if actual["status"] != "complete":
        return {"confirmed": False, "refusal": actual["status"]}
    reductions = delta(norms(scaled(initial)), norms(scaled(actual)))
    ratios = [
        a / b for a, b in zip(reductions, proposed["fine_reductions"], strict=True)
    ]
    return {
        "confirmed": bool(
            actual["eligible"]
            and actual["cutoff_reserve_kg"] > 0
            and all(
                a > 5 * n and r >= 0.25
                for a, n, r in zip(reductions, model["noise"], ratios, strict=True)
            )
        ),
        "scaled_actual_reductions": reductions,
        "fraction_of_prediction": ratios,
        "cutoff_reserve_kg": actual["cutoff_reserve_kg"],
        "local_capture_eligible": actual["eligible"],
        "seam_closed": all(
            actual["residual"][k] <= g
            for k, g in zip(
                ("position_m", "speed_m_s", "mass_kg"), PROFILE_GATES, strict=True
            )
        ),
    }
