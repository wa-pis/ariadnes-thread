"""E31-only access to the shared three-arc native evaluator."""

from collections.abc import Callable
import sys
from typing import Any

from ..research_sensitivity_native import prepare_e31_trial


def prepare(
    plan: dict[str, Any],
) -> tuple[Callable[[dict[str, Any], float], None], Callable[..., None]]:
    """Open the already-admitted 450 kg context and final resource verifier."""
    evaluate, verify_final = prepare_e31_trial(
        plan["inputs"], sys.float_info.max,
        numerical_source_sha256=plan["numerical_source_sha256"],
        engineering_source_sha256=plan["engineering_source_sha256"],
    )

    def verify(deadline_s: float = sys.float_info.max) -> None:
        verify_final(deadline_s)

    return evaluate, verify
