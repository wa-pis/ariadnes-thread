"""Bounded observation of one artificial solve; never dispatch extra science calls."""
from __future__ import annotations

from collections.abc import Callable
from hashlib import sha256
import importlib
import importlib.metadata
import json
from pathlib import Path
import sys
from types import FrameType
from typing import Any

MAX_EVENTS = 256
MAX_BYTES = 2 * 1024 * 1024
_RESERVED_BYTES = 16 * 1024
_PINS = {
    "common.py": "87f56c7cf40cddfcbe316618d966cf0ef7f366cb013ac665df199a116c5fb0c7",
    "trf.py": "0c7c29d5d3fd6915720e9547f051d47e14ca5a821e7872686aa8cf1d1c4e4893",
}


def _word(value: Any) -> str | None:
    return None if value is None else float(value).hex()


def _words(value: Any) -> list[str] | None:
    return None if value is None else [float(item).hex() for item in value]


def _matrix(value: Any) -> list[list[str]] | None:
    return None if value is None else [[float(item).hex() for item in row] for row in value]


def _error(exc: BaseException) -> str:
    try:
        text = type(exc).__name__+": "+str(exc)
    except Exception as formatting:  # Broken diagnostic text must not replace the original exception.
        text = type(exc).__name__+": [unprintable exception; "+type(formatting).__name__+"]"
    prefix = text[:4096]
    if len(text) <= 4096 and len(json.dumps(text, ensure_ascii=True).encode()) <= 4096:
        return text
    suffix = " [diagnostic error text exceeds limit]"
    lo, hi = 0, len(prefix)
    while lo < hi:
        middle = (lo+hi+1)//2
        if len(json.dumps(prefix[:middle]+suffix, ensure_ascii=True).encode()) <= 4096:
            lo = middle
        else:
            hi = middle-1
    return prefix[:lo]+suffix


class SolverTrace:
    """Observe the fixed SciPy return frames and existing callback without perturbing values."""

    def __init__(self) -> None:
        self.record: dict[str, Any] = {
            "schema": "ariadna-e29-artificial-solver-trace-v1", "qualification_only": True,
            "events": [], "first_error": None, "observer_error": None, "solver_error": None,
            "complete": False, "solver_returned": False, "solver_dispatched": False, "scipy_version": "1.17.1",
            "source_sha256": {}, "event_limit": MAX_EVENTS, "byte_limit": MAX_BYTES,
            "prediction_identity": "scipy-trf-bound-scaled-quadratic-not-plain-jacobian",
        }
        self._started = False
        self._stopped = False
        self._step_code: Any = None
        self._radius_code: Any = None
        self._parent_codes: tuple[Any, ...] = ()

    def _failure(self, exc: BaseException, source: str) -> None:
        text = _error(exc)
        self.record[source+"_error"] = text
        if self.record["first_error"] is None:
            self.record["first_error"] = text
        self.record["complete"] = False
        if source == "observer":
            self._stopped = True

    def _observe(self, kind: str, build: Callable[[], dict[str, Any]]) -> None:
        if self._stopped:
            return
        try:
            events = self.record["events"]
            if len(events) >= MAX_EVENTS:
                raise ValueError("artificial trace event ceiling exhausted")
            event = {"index": len(events), "kind": kind, **build()}
            candidate = {**self.record, "events": [*events, event]}
            if len(json.dumps(candidate, allow_nan=False, sort_keys=True).encode()) > MAX_BYTES-_RESERVED_BYTES:
                raise ValueError("artificial trace prospective byte ceiling exhausted")
            events.append(event)
        except Exception as exc:  # Observation boundary: never alter solver values or its exception.
            self._failure(exc, "observer")

    def _sources(self) -> Callable[..., Any]:
        if importlib.metadata.version("scipy") != "1.17.1":
            raise ValueError("artificial trace requires pinned SciPy1.17.1")
        common = importlib.import_module("scipy.optimize._lsq.common")
        trf = importlib.import_module("scipy.optimize._lsq.trf")
        pins = {}
        for module in (common, trf):
            path = Path(module.__file__).resolve()
            digest = sha256(path.read_bytes()).hexdigest()
            if digest != _PINS[path.name]:
                raise ValueError("artificial trace pinned source differs: "+path.name)
            pins[str(path)] = digest
        if (trf.solve_lsq_trust_region is not common.solve_lsq_trust_region
                or trf.update_tr_radius is not common.update_tr_radius):
            raise ValueError("artificial trace requires unchanged imported TRF helpers")
        self.record["source_sha256"] = pins
        self._step_code = common.solve_lsq_trust_region.__code__
        self._radius_code = common.update_tr_radius.__code__
        self._parent_codes = (trf.trf_bounds.__code__, trf.trf_no_bounds.__code__)
        from scipy.optimize import least_squares
        return least_squares

    def _parent(self, frame: FrameType) -> dict[str, Any] | None:
        parent = frame.f_back
        if parent is None or parent.f_code not in self._parent_codes:
            return None
        value = parent.f_locals
        return {"function": parent.f_code.co_name,
                "nfev": int(value["nfev"]), "iteration": int(value["iteration"]),
                **{key+"_hex": _words(value.get(key)) for key in ("x", "x_new", "d", "diag_h")},
                **{key+"_hex": _word(value.get(key)) for key in ("Delta", "cost", "cost_new")}}

    def _profile(self, frame: FrameType, event: str, result: Any) -> None:
        if event != "return" or self._stopped:
            return
        if frame.f_code is self._step_code and result is not None:
            def step() -> dict[str, Any]:
                value = frame.f_locals
                return {**{key: int(value[key]) if key in value else None for key in ("m", "n", "it")},
                        **{key+"_hex": _word(value.get(key)) for key in (
                            "Delta", "initial_alpha", "alpha", "phi", "phi_prime", "rtol")},
                        **{key+"_hex": _words(value.get(key)) for key in ("s", "suf", "uf")},
                        "V_hex": _matrix(value.get("V")),
                        "full_rank": bool(value["full_rank"]) if "full_rank" in value else None,
                        "parent": self._parent(frame),
                        "returned": {"p_hex": _words(result[0]), "alpha_hex": _word(result[1]),
                                     "n_iter": int(result[2])}}
            self._observe("trust-step", step)
        elif frame.f_code is self._radius_code and result is not None:
            def update() -> dict[str, Any]:
                value = frame.f_locals
                parent = self._parent(frame)
                return {"Delta_hex": None if parent is None else parent["Delta_hex"],
                        "Delta_source": None if parent is None else "parent-trf",
                        "local_Delta_hex": _word(value.get("Delta")),
                        **{key+"_hex": _word(value.get(key)) for key in (
                            "actual_reduction", "predicted_reduction", "step_norm")},
                        "bound_hit": bool(value["bound_hit"]), "parent": parent,
                        "prediction_identity": self.record["prediction_identity"],
                        "returned": {"Delta_new_hex": _word(result[0]), "ratio_hex": _word(result[1])}}
            self._observe("trust-update", update)

    def run(self, fun: Callable[..., Any], x0: Any, *, solver: Callable[..., Any] | None = None,
            callback_will_forward: Callable[[Any], bool] | None = None, **settings: Any) -> Any:
        """Run once with unchanged numerical inputs; observation failure never substitutes a result."""
        if self._started:
            raise ValueError("artificial solver trace is single-use")
        self._started = True
        if sys.getprofile() is not None:
            exc = RuntimeError("artificial solver trace refuses an existing profiler")
            self._failure(exc, "observer")
            raise exc
        try:
            default_solver = self._sources()
            selected = default_solver if solver is None else solver
            jac = settings.get("jac")
            callback = settings.get("callback")
            if not callable(jac):
                raise ValueError("artificial trace requires the existing callable Jacobian")
            if callback_will_forward is not None and (not callable(callback_will_forward) or callback is None):
                raise ValueError("artificial forwarding predicate requires an existing callback")
            from scipy.optimize._optimize import _wrap_callback
            invoke_callback = _wrap_callback(callback)

            def wrapped_fun(x: Any, *args: Any, **kwargs: Any) -> Any:
                value = fun(x, *args, **kwargs)
                self._observe("fun-return", lambda: {"x_hex": _words(x), "fun_hex": _words(value)})
                return value

            def wrapped_jac(x: Any, *args: Any, **kwargs: Any) -> Any:
                value = jac(x, *args, **kwargs)
                self._observe("jac-return", lambda: {"x_hex": _words(x), "matrix_hex": _matrix(value)})
                return value

            def wrapped_callback(intermediate_result: Any) -> Any:
                self._observe("callback", lambda: {"x_hex": _words(intermediate_result.x),
                    "fun_hex": _words(intermediate_result.fun), "forwarded": True if callback_will_forward is None
                    else bool(callback_will_forward(intermediate_result))})
                return invoke_callback(intermediate_result)

            settings["jac"] = wrapped_jac
            if callback is not None:
                settings["callback"] = wrapped_callback
            sys.setprofile(self._profile)
            self.record["solver_dispatched"] = True
            try:
                result = selected(wrapped_fun, x0, **settings)
            finally:
                sys.setprofile(None)
            self.record["solver_returned"] = True
            self._observe("optimizer-return", lambda: {"x_hex": _words(result.x), "fun_hex": _words(result.fun),
                "status": int(result.status), "nfev": int(result.nfev), "njev": int(result.njev)})
            self.record["complete"] = self.record["observer_error"] is None
            return result
        except BaseException as exc:  # Preserve the identical solver exception, including StopIteration.
            self._failure(exc, "solver" if self.record["solver_dispatched"] else "observer")
            raise
