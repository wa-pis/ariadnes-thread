"""Independent artificial qualification of optional E46 objective balancing."""

from collections.abc import Callable
from copy import deepcopy
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from space_nav.research_e41 import numerics as n


TAG = "relative-block-v1"


def row(values: tuple[float, ...]) -> n.Record:
    signed = tuple(v * n.PROFILE_GATES[i // 3] for i, v in enumerate(values)) + (0.0,)
    return {"status": "complete", "eligible": True, "cutoff_reserve_kg": 100.0,
            "left_state_hex": n.words((*signed[:6], 1000.0)),
            "right_state_hex": n.words((0.0,) * 6 + (1000.0,)),
            "residual": {"signed_rL_minus_rR_vL_minus_vR_mass_kg_hex": n.words(signed),
                         "position_m": math.hypot(*signed[:3]),
                         "speed_m_s": math.hypot(*signed[3:6]), "mass_kg": 0.0}}


def domain(*, azimuth: float = 0.0) -> n.Domain:
    return n.Domain((azimuth, 0.0, 10.0, 0.0, 0.0, 10.0, 0.0),
                    (0.0, 10.0, 100.0, 190.0, 200.0), 1000.0, 500.0, 1.0)


def model(matrix: list[list[float]] | None = None) -> n.Record:
    if matrix is None:
        matrix = [[100.0 if i == j else 0.0 for j in range(7)] for i in range(6)]
    return {"admitted": True, "fine": matrix, "coarse": deepcopy(matrix), "noise": [1e-8, 1e-8]}


def tradeoff() -> tuple[n.Record, n.Record, n.Domain]:
    # Full-row-rank artificial sensitivity: original cost prefers x=y=1,
    # worsening speed, while relative cost selects an interior positive x.
    matrix = [[0.0] * 7 for _ in range(6)]
    matrix[0][0], matrix[0][1] = -1000.0, -100.0
    matrix[3][0], matrix[3][1] = 20.0, -10.0
    for i, axis in ((1, 2), (2, 3), (4, 4), (5, 6)):
        matrix[i][axis] = 10.0
    return model(matrix), row((1470.0, 0.0, 0.0, 10.0, 0.0, 0.0)), domain()


def decimal_oracle(matrix: n.Matrix, base: n.Vector, offset: n.Vector,
                   balanced: bool, radius: float) -> tuple[float, n.Vector, float]:
    """Independent high-precision formula, outside production workview helpers."""
    with localcontext() as context:
        context.prec = 100
        b = tuple(Decimal.from_float(value) for value in base)
        a = tuple(tuple(Decimal.from_float(value) for value in line) for line in matrix)
        x = tuple(Decimal.from_float(value) for value in offset)
        one = Decimal(1)
        scales = tuple(max(one, sum(v * v for v in b[3*k:3*k+3]).sqrt())
                       if balanced else one for k in range(2))
        work_b = tuple(value / scales[i // 3] for i, value in enumerate(b))
        work_a = tuple(tuple(value / scales[i // 3] for value in line)
                       for i, line in enumerate(a))
        common = max(one, *(abs(v) for v in work_b),
                     *(abs(v) * Decimal.from_float(radius) for line in work_a for v in line))
        r = tuple((value + sum(v * z for v, z in zip(line, x, strict=True))) / common
                  for value, line in zip(work_b, work_a, strict=True))
        objective = sum(v * v for v in r) / 2
        gradient = tuple(sum(line[j] * v for line, v in zip(work_a, r, strict=True)) / common
                         for j in range(7))
        return float(objective), tuple(map(float, gradient)), float(common)


def retained_return(fun: Callable[[n.Vector], float], jac: Callable[[n.Vector], n.Vector],
                    offset: n.Vector, *, status: int = 0) -> SimpleNamespace:
    return SimpleNamespace(x=offset, jac=jac(offset), fun=fun(offset), status=status,
        success=status == 0, message="independent artificial optimizer return", nit=1, nfev=1, njev=1)


@pytest.mark.parametrize("balanced", [False, True])
def test_objective_and_gradient_match_independent_decimal_formula(
    monkeypatch: pytest.MonkeyPatch, balanced: bool,
) -> None:
    from scipy import optimize

    base = (3.0, 4.0, 0.0, 0.0, 5.0, 12.0)
    matrix = tuple(tuple(float((i + 1) * (j - 2)) / 8.0 for j in range(7)) for i in range(6))
    z = (0.1, -0.1, 0.2, -0.2, 0.1, 0.1, 0.0)
    expected_f, expected_g, expected_common = decimal_oracle(matrix, base, z, balanced, 1.0)

    def fake(fun: Callable[[n.Vector], float], x: Any, **kwargs: Any) -> SimpleNamespace:
        assert fun(z) == pytest.approx(expected_f, rel=2e-15, abs=1e-15)
        assert kwargs["jac"](z) == pytest.approx(expected_g, rel=3e-15, abs=1e-15)
        return retained_return(fun, kwargs["jac"], z)

    monkeypatch.setattr(optimize, "minimize", fake)
    response, baseline = model([list(line) for line in matrix]), row(base)
    before = deepcopy((response, baseline))
    proposal = n.solve(response, baseline, domain(), 1.0, balance_blocks=balanced)
    assert float.fromhex(proposal["objective_common_hex"]) == pytest.approx(expected_common, rel=2e-15)
    assert (response, baseline) == before
    assert (proposal.get("objective_kind") == TAG) is balanced
    assert n.audit_prediction(response, baseline, proposal, domain()) == proposal


def test_relative_objective_recovers_joint_descent_from_147_to_one_tradeoff() -> None:
    response, baseline, dom = tradeoff()
    before = deepcopy((response, baseline))
    original = n.solve(response, baseline, dom, 1.0)
    balanced = n.solve(response, baseline, dom, 1.0, balance_blocks=True)
    assert n.norms(n.scaled(baseline))[0] / n.norms(n.scaled(baseline))[1] == 147.0
    assert original["solver_status"] == balanced["solver_status"] == 0
    assert original["admitted"] is False and original["fine_reductions"][1] < 0.0
    assert original["reason"] == "no-robust-two-block-prediction"
    assert balanced["objective_kind"] == TAG and balanced["admitted"] is True
    assert balanced["block_predictions_pass"] == [True, True]
    assert all(v > 0.0 for v in balanced["fine_reductions"] + balanced["coarse_reductions"])
    assert balanced["initial_norms"] == original["initial_norms"] == [1470.0, 10.0]
    assert (response, baseline) == before
    # The physical forecast is reconstructed directly from unchanged signed operands.
    point = n.decode(balanced["offset_hex"], 7)
    expected = abs(1470.0 - 1000.0*point[0] - 100.0*point[1]), abs(10.0 + 20.0*point[0] - 10.0*point[1])
    assert balanced["fine_norms"] == pytest.approx(expected, rel=1e-13)


def test_default_and_explicit_false_keep_identical_tagless_receipts() -> None:
    response, baseline, dom = tradeoff()
    implicit = n.solve(response, baseline, dom, 1.0)
    explicit = n.solve(response, baseline, dom, 1.0, balance_blocks=False)
    assert implicit == explicit and "objective_kind" not in implicit
    # The old workview is the very same operand objects, with no division.
    matrix, _, _ = n._model(response)
    physical = n.scaled(baseline)
    old_matrix, old_base = n._objective_workview(matrix, physical, False)
    assert old_matrix is matrix and old_base is physical


@pytest.mark.parametrize("values", [(0.0,)*6, (0.0, 0.0, 0.0, 10.0, 0.0, 0.0),
                                   (0.3, 0.4, 0.0, 0.0, 0.0, 0.25)])
def test_zero_and_closed_blocks_use_unit_floor_without_redefining_closure(
    values: tuple[float, ...],
) -> None:
    response, baseline, dom = model(), row(values), domain()
    matrix, _, _ = n._model(response)
    work, target = n._objective_workview(matrix, n.scaled(baseline), True)
    scales = tuple(max(1.0, math.hypot(*values[3*i:3*i+3])) for i in range(2))
    assert target == pytest.approx(tuple(v / scales[i//3] for i, v in enumerate(values)))
    assert all(math.isfinite(v) for line in work for v in line)
    proposed = n.solve(response, baseline, dom, 1.0, balance_blocks=True)
    assert proposed["objective_kind"] == TAG
    assert n.audit_prediction(response, baseline, proposed, dom) == proposed
    if not any(values):
        legacy = n.solve(response, baseline, dom, 1.0)
        assert {k: v for k, v in proposed.items() if k != "objective_kind"} == legacy
        assert proposed["fine_norms"] == [0.0, 0.0]
    else:
        assert proposed["admitted"] is True and max(proposed["fine_norms"]) <= 1.0


@pytest.mark.parametrize("flag", [None, 0, 1, "true", [], {}])
def test_balance_option_requires_an_actual_boolean(flag: Any) -> None:
    response, baseline, dom = tradeoff()
    with pytest.raises(ValueError, match="balance_blocks must be boolean"):
        n.solve(response, baseline, dom, 1.0, balance_blocks=flag)


@pytest.mark.parametrize("tag", [None, False, 1, "", "relative-block-v2", [], {}])
def test_unknown_or_wrong_type_objective_tags_are_rejected_even_without_a_ledger(tag: Any) -> None:
    response, baseline, dom = tradeoff()
    response["admitted"] = False
    raw = n.solve(response, baseline, dom, 1.0, balance_blocks=True)
    assert raw["objective_kind"] == TAG
    raw["objective_kind"] = tag
    with pytest.raises(ValueError, match="unknown affine objective kind"):
        n.audit_prediction(response, baseline, raw, dom)


@pytest.mark.parametrize("early", ["unresolved", "collapse", "nonfinite"])
def test_every_balanced_early_return_retains_its_objective_recipe(
    monkeypatch: pytest.MonkeyPatch, early: str,
) -> None:
    response, baseline, dom = tradeoff()
    if early == "unresolved":
        response["admitted"] = False
    elif early == "collapse":
        dom = domain(azimuth=1e20)
    else:
        from scipy import optimize

        monkeypatch.setattr(optimize, "minimize", lambda *a, **k: SimpleNamespace(
            x=(math.nan,) + (0.0,)*6, jac=(math.inf,)*7, fun=math.nan, status=4,
            success=False, message="manufactured nonfinite", nit=1, nfev=1, njev=1))
    raw = n.solve(response, baseline, dom, 1.0, balance_blocks=True)
    assert raw["objective_kind"] == TAG
    assert n.audit_prediction(response, baseline, raw, dom) == raw
    expected = {"unresolved": "unresolved-response", "collapse": "represented-radius-collapse",
                "nonfinite": "solver-nonfinite"}
    assert raw["reason"] == expected[early]


@pytest.mark.parametrize("damage", ["common", "gradient", "objective", "progress", "strip-tag"])
def test_balanced_cold_arithmetic_rejects_receipt_corruption(damage: str) -> None:
    response, baseline, dom = tradeoff()
    raw = n.solve(response, baseline, dom, 1.0, balance_blocks=True)
    if damage == "common":
        key = "objective_common_hex"
        raw[key] = math.nextafter(float.fromhex(raw[key]), math.inf).hex()
    elif damage == "strip-tag":
        del raw["objective_kind"]
    else:
        ledger = raw["solver_returns"][0]
        if damage == "gradient":
            value = float.fromhex(ledger["analytic_gradient_hex"][0])
            ledger["analytic_gradient_hex"][0] = math.nextafter(value, math.inf).hex()
        elif damage == "objective":
            value = float.fromhex(ledger["objective_hex"])
            ledger["objective_hex"] = math.nextafter(value, math.inf).hex()
        else:
            ledger["continue"] = not ledger["continue"]
    with pytest.raises(ValueError, match="objective normalization|arithmetic receipt|continuation receipt"):
        n.audit_prediction(response, baseline, raw, dom)


@pytest.mark.parametrize("balanced", [False, True])
def test_saved_prediction_replays_in_fresh_process_without_scientific_imports(
    tmp_path: Path, balanced: bool,
) -> None:
    response, baseline, dom = tradeoff()
    proposed = n.solve(response, baseline, dom, 1.0, balance_blocks=balanced)
    path = tmp_path/"prediction.json"
    path.write_text(json.dumps({"model": response, "baseline": baseline, "proposal": proposed,
        "center": n.words(dom.center), "epochs": n.words(dom.epochs_tdb_s)}))
    program = r'''
import importlib.abc,json,sys
from pathlib import Path
roots={"numpy","scipy","tudatpy","spiceypy"}
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split(".")[0] in roots:
   raise RuntimeError("cold prediction imported science: "+fullname)
sys.meta_path.insert(0,Guard())
from space_nav.research_e41 import numerics as n
v=json.loads(Path(sys.argv[1]).read_bytes())
dom=n.Domain(tuple(map(float.fromhex,v["center"])),tuple(map(float.fromhex,v["epochs"])),1000.,500.,1.)
assert n.audit_prediction(v["model"],v["baseline"],v["proposal"],dom)==v["proposal"]
assert not any(k.split(".")[0] in roots for k in sys.modules)
print(json.dumps({"verified":True,"scientific_imports":0}))
'''
    finished = subprocess.run([sys.executable, "-IB", "-c", program, str(path)],
                              capture_output=True, text=True, timeout=30, check=False)
    assert finished.returncode == 0, finished.stderr
    assert json.loads(finished.stdout) == {"verified": True, "scientific_imports": 0}


def test_balanced_doubled_batches_and_recorded_progress_replay_exactly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scipy import optimize

    calls: list[int] = []
    captured: list[n.Record] = []

    def fake(fun: Callable[[n.Vector], float], x: Any, **kwargs: Any) -> SimpleNamespace:
        calls.append(kwargs["options"]["maxiter"])
        point = (0.0, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0) if len(calls) == 1 else (
            0.15, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        return retained_return(fun, kwargs["jac"], point, status=9 if len(calls) == 1 else 0)

    monkeypatch.setattr(optimize, "minimize", fake)
    response, baseline, dom = tradeoff()
    proposal = n.solve(response, baseline, dom, 1.0, initial_batch=1,
                       record_return=captured.append, balance_blocks=True)
    assert calls == [1, 2] and captured == proposal["solver_returns"]
    assert proposal["objective_kind"] == TAG and proposal["admitted"] is True
    assert [entry["continue"] for entry in captured] == [True, False]
    assert n.audit_prediction(response, baseline, proposal, dom) == proposal


def test_immutable_legacy_scalar_ledger_replays_exactly_without_scientific_imports() -> None:
    # Genuine prior gate-normalized return, not another call to the new default.
    # Authenticate only five small saved JSON inputs; no archive or physical audit.
    repo = Path(__file__).resolve().parents[1]
    program = r'''
import hashlib,importlib.abc,json,sys
from pathlib import Path
roots={"numpy","scipy","tudatpy","spiceypy"}
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split(".")[0] in roots:
   raise RuntimeError("legacy ledger imported science: "+fullname)
sys.meta_path.insert(0,Guard())
from space_nav.research_e41 import numerics as n
repo=Path(sys.argv[1])
paths={
 "docs/adr/experiments/0456-cancelled-run/run/initial.json":"d4d13f28f04b56982d4598320d3b25ec1f121ae3533f44fc6949fcf9d499339b",
 "docs/adr/experiments/0456-cancelled-run/run/events/event-00000000.json":"ea30ca01c853db0714b47cb29a558adcace6283616d4a4af94ffd3ff429af08c",
 "docs/adr/experiments/0456-cancelled-run/run/base.json":"85aa0a2e4ad1a9950a9e84402e844c10f2da8987e752c8a8fda96eee5abe2818",
 "docs/adr/experiments/0456-cancelled-run/run/observations/case-00000000/case.json":"2079c52e194df2ca69a04b936488ea35d5995317e8409c994666be0a47530b3b",
 "docs/adr/experiments/0455-recovery-result/run/T2/indices/segment-00004397.json":"57d5e863dbcbe5fe6f8668b8a89d40df6cf30ca0c0ded15ede627a6573bd8e67"}
inputs=[]
for name,pin in paths.items():
 raw=(repo/name).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==pin
 inputs.append(json.loads(raw))
initial,event,base,case,last=inputs
baseline={"residual":last["decision"]["reverse_oracle"]["residual"]}
assert list(n.scaled(baseline))==initial["model"]["baseline_scaled"]
# Case0 changed only azimuth, so its five epoch words are the center epochs.
assert case["raw_hex"][1:]==initial["center_hex"][1:]
dom=n.domain(initial["center_hex"],base,case["trial"]["epochs"])
proposal=event["proposal"]
assert "objective_kind" not in proposal
assert n.audit_prediction(initial["model"],baseline,proposal,dom)==proposal
assert proposal["reason"]=="no-robust-two-block-prediction"
assert not any(k.split(".")[0] in roots for k in sys.modules)
print(json.dumps({"verified":True,"scientific_imports":0,"legacy_tag_absent":True}))
'''
    finished = subprocess.run([sys.executable, "-IB", "-c", program, str(repo)],
                              capture_output=True, text=True, timeout=30, check=False)
    assert finished.returncode == 0, finished.stderr
    assert json.loads(finished.stdout) == {"verified": True, "scientific_imports": 0,
                                          "legacy_tag_absent": True}
