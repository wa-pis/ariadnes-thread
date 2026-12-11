"""Manufactured evaluator/data seam used by the actual E22 cold entry."""
from __future__ import annotations

from fractions import Fraction
import importlib.abc
import json
from pathlib import Path
import sys
import time
from typing import Any

SCALES = (1000.0, 1000.0, 1000.0, 0.01, 0.01, 0.01)


def inputs(variant: str = "affine", **options: Any) -> dict[str, Any]:
    x0 = [0.1, 0.2, 0.4, -0.2, 0.1, 0.5]
    baseline = [0.0] * 6 if variant == "zero" else [1., 2., 3., 4., 5., 6.]
    final = [a*b for a, b in zip(baseline, SCALES)]
    matrix = [[0.0 if variant == "zero" else float(i == j) for j in range(6)] for i in range(6)]
    probe_angle = float(Fraction(x0[0]) + Fraction(0.01))
    probe_state = list(final)
    if variant != "zero":
        probe_state[0] = 1010.1 if variant == "quadratic" else 1010.0
    history = [{"controls_hex": [v.hex() for v in commands],
                "final_state_si": list(state), "final_mass_kg": 800.0}
               for commands, state in (
                   ([0.1, 0.2, 100.0, -0.2, 0.1, 100.0], final),
                   ([probe_angle, 0.2, 100.0, -0.2, 0.1, 100.0], probe_state),
                   ([0.1, 0.2, 100.0, -0.2, 0.1, 100.0], final))]
    return {"schema": "ariadna-e22-input-v1",
            "model": {"x0_hex": [v.hex() for v in x0], "h_hex": [0.01.hex()]*6,
                      "u16_hex": 0.005.hex(), "B_hex": [[v.hex() for v in r] for r in matrix]},
            "maximum_burn_s": 500.0, "flight_time_s": 10000.0,
            "initial_mass_kg": 1000.0, "dry_mass_kg": 500.0, "mass_rate_kg_s": 1.0,
            "target_state_si": [0.0]*6,
            "nominal_baseline": {"final_state_si": final, "residual_si": final,
                                 "scaled_residual": [a/b for a, b in zip(final,SCALES)], "final_mass_kg": 800.0},
            "historical_nominal": history,
            "context": {"origin": "SSB", "orientation": "J2000",
                        "time_scale": "TDB seconds since J2000", "variant": variant, **options},
            "settings": {p: {"fixture": True, "profile": p} for p in ("nominal", "tighter")},
            "provenance": {"scope": "manufactured-only"}}


class _DenyNative(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname: str, path: object = None, target: object = None) -> None:
        if fullname.split('.')[0] in {"tudatpy", "spiceypy"}:
            raise AssertionError("manufactured child attempted native import")
        return None


def prepare(data: dict[str, Any], deadline: float) -> Any:
    assert not any(n.split('.')[0] in {"tudatpy", "spiceypy"} for n in sys.modules)
    sys.meta_path.insert(0, _DenyNative())
    if time.monotonic() >= deadline:
        raise TimeoutError("fixture preparation deadline")
    options = data["context"]
    if options.get("prepare_sleep_s"):
        time.sleep(options["prepare_sleep_s"])
    if options.get("missing_import"):
        __import__("e22_deliberately_absent_dependency")
    x0 = [float.fromhex(v) for v in data["model"]["x0_hex"]]
    base = data["nominal_baseline"]["scaled_residual"]

    def evaluate(row: dict[str, Any], end: float) -> None:
        if time.monotonic() >= end:
            raise TimeoutError("fixture collection deadline")
        if options.get("sleep_s"):
            time.sleep(options["sleep_s"])
        row.update(control_attempts=1, attempted_arcs=0, completed_arcs=0)
        for arc in range(3):
            row["attempted_arcs"] += 1
            if row["index"] == options.get("fail_row") and arc == 1:
                raise RuntimeError("manufactured second-arc failure")
            row["completed_arcs"] += 1
        x = [float.fromhex(v) for v in row["parameters_hex"]]
        d = [v-b for v, b in zip(x,x0)]
        scaled = ([0.0]*6 if options["variant"] == "zero" else
                  [b+v+(v*v if options["variant"] == "quadratic" else 0.0) for b,v in zip(base,d)])
        controls = [float.fromhex(v) for v in row["controls_hex"]]
        row.update(outcome="completed", final_state_si=[a*b for a,b in zip(scaled,SCALES)],
                   final_mass_kg=data["initial_mass_kg"]-data["mass_rate_kg_s"]*(controls[2]+controls[5]),
                   settings=data["settings"][row["profile"]])
        if options.get("trace_path"):
            with Path(options["trace_path"]).open('a') as f:
                f.write(json.dumps({"index":row["index"], "attempted_arcs":row["attempted_arcs"]})+'\n')
        if row["index"] == 51 and options.get("parent_collision"):
            with Path(options["parent_collision"]).open('x') as f:
                f.write('{"original":"post-save administrative collision"}\n')
    return evaluate
