"""Representable deadlines for manufactured requests, never historical receipts."""
from __future__ import annotations

from fractions import Fraction
import math


def bounded_deadline(start: float, limit_s: float) -> float:
    """Round an artificial deadline inward under both exact and float subtraction."""
    if not math.isfinite(start) or not math.isfinite(limit_s) or start < 0 or limit_s <= 0:
        raise ValueError("finite nonnegative start and positive limit required")
    deadline = start + limit_s
    if not math.isfinite(deadline):
        raise ValueError("finite deadline required")
    while (deadline - start > limit_s
           or Fraction(deadline) - Fraction(start) > Fraction(limit_s)):
        deadline = math.nextafter(deadline, -math.inf)
    if deadline <= start:
        raise ValueError("no representable future deadline within limit")
    return deadline
