"""Saved inputs, independent hyperbola oracle and the ordered bounded E39 campaign."""
import math
from pathlib import Path
import subprocess
import sys

import pytest

from test_historical_ci_admission import admitted_or_static, cold_saved_result

from space_nav.research_e39 import screen as research_e39
from space_nav.research_e36.trial import CaseData, decode, words
from space_nav.research_e39.screen import Case, anchor, campaign, conic, context_for

ROOT = Path(__file__).resolve().parents[1]


def test_archive_and_cold_unqualified_entry(tmp_path: Path) -> None:
    out = tmp_path/"saved.json"
    proc = subprocess.run([sys.executable,"-IB","-m","space_nav.research_e39","saved",str(out),str(ROOT)],
                          capture_output=True, check=False)
    data = cold_saved_result(proc, out, ROOT, "E39-output")
    old = admitted_or_static(ROOT, "E39", anchor)
    assert len(data["cutoffs"]) == 13 and len({c["phase_rad"] for c in data["case_centers"]}) == 13
    assert data["cutoffs"][0] == old["cutoff"]
    ctx = context_for(old,Case("test",math.pi/6,160,-15))
    assert ctx["saved"]["saved"]["epochs"] == old["saved"]["saved"]["epochs"]
    assert ctx["cutoff"][-1] == old["cutoff"][-1]
    assert ctx["saved"]["saved"]["controls_hex"][:3] == old["saved"]["saved"]["controls_hex"][:3]
    assert decode(ctx["saved"]["saved"]["controls_hex"][-3:-1],2) == (math.radians(160),math.radians(-15))
    refused = tmp_path/"refused"
    proc = subprocess.run([sys.executable,"-IB","-m","space_nav.research_e39","run",str(refused),str(ROOT)],
                          capture_output=True, check=False)
    assert proc.returncode == 2 and b"qualified receipt" in proc.stderr and not refused.exists()


def test_incoming_asymptote_uses_velocity_not_the_opposite_ray() -> None:
    # e=2, semilatus rectum 3, mu=1, true anomaly -60 degrees, rotated +90 degrees.
    r = (3*math.sqrt(3)/4, 3/4, 0)
    v = (-5/(2*math.sqrt(3)), 0.5, 0)
    geom = {"mars_relative_position_m": r, "mars_relative_velocity_m_s": v,
            "angular_momentum_m2_s": (0,0,math.sqrt(3)), "energy_j_kg": 0.5}
    expected = (-math.sqrt(3)/2, 0.5, 0.)
    checked = conic(geom,1.,expected)
    assert sum(a*b for a,b in zip(r,v,strict=True)) < 0
    assert checked["eccentricity"] == pytest.approx(2,abs=1e-13)
    assert checked["osculating_periapsis_m"] == pytest.approx(1,abs=1e-13)
    assert checked["incoming_vinf_m_s"] == pytest.approx(expected,abs=1e-13)
    assert checked["m2_vinf_angle_rad"] == pytest.approx(0,abs=1e-13)


@pytest.mark.parametrize("negative", ["none","all-guard","gate","T3-parity"])
def test_bounded_order_same_cutoff_and_no_fallback(negative: str) -> None:
    old = admitted_or_static(ROOT, "E39", anchor)
    trace: list[tuple[str,str,str]] = []
    left = words((10.,20.,30.,1.,2.,3.,1407.))
    coast = words((1e6,2e5,3e4,1.,2.,3.,1407.))
    admit_calls = []

    def run(case: Case, role: str, kind: str, entry: list[str]) -> CaseData:
        trace.append((case.name,role,kind))
        got: CaseData = {"status":"complete","attempted":True}
        if kind == "reverse":
            assert entry == context_for(old,case)["cutoff"]
            if negative == "all-guard":
                return got | {"status":"guard-refused","eligible":False,"end":None}
            end = words((21.,20.,30.,1.,2.,3.,1407.)) if role == "T3" and negative == "T3-parity" else left
            return got | {"eligible": True, "end":end,"geometry":{
                "m2_vinf_angle_rad": 0.1 if case.name == "p00" else 0.2,
                "m2_vinf_speed_miss_m_s": len(trace)*1.0,
            }}
        assert entry == left
        if kind == "forward":
            return got | {"end":context_for(old,case)["cutoff"]}
        return got | {"end":coast,"position_m":1. if case.name == "control" else 2.,"speed_m_s":10.}

    def admit(result: CaseData) -> bool:
        admit_calls.append(result["finalist"])
        return negative != "gate"

    result = campaign(old,run,admit)
    assert len(trace) == len(set(trace))
    assert trace[0] == ("control","T2","reverse")
    assert [case for case,_,_ in trace[1:13]] == [f"p{i:02}" for i in range(12)]
    if negative == "all-guard":
        assert len(trace) == 13 and not result["confirmed"] and not admit_calls
        return
    assert result["centers"] == ["p00","p01"] and len(result["rows"]) == 29
    assert all(not name.endswith("-a5") for name,_,_ in trace)
    assert result["shortlist"] == ["p00","control"] and result["finalist"] == "control"
    assert admit_calls == ["control"]
    assert trace[29:32] == [("p00","T2","coast"),("control","T2","coast"),("control","T2","forward")]
    if negative == "gate":
        assert len(trace) == 32 and not result["confirmed"]
    elif negative == "T3-parity":
        assert trace[32:] == [("control","T3","reverse")] and not result["confirmed"]
    else:
        assert trace[32:] == [("control","T3","reverse"),("control","T3","forward"),("control","T3","coast")]
        assert result["confirmed"] is True


def test_exact_common_epoch_replay_and_tamper() -> None:
    # At t=1, a unit circular orbit with mu=1 has this trigonometric
    # state independently of the auditor's universal-variable f/g solver.
    at = 1.0
    base = {"saved": {"saved": {
        "epochs": words((0.,2.,3.,at+research_e39.DAY_S,at+research_e39.DAY_S+4)),
        "reference": {"initial_heliocentric_si_hex": words((1.,0.,0.,0.,1.,0.)),
                      "solar_gm_m3_s2_hex": 1.0.hex()},
    }}}
    state = (math.cos(at), math.sin(at),0.,-math.sin(at),math.cos(at),0.)
    ref = {"epoch":at.hex(),"sun":words((0.,)*6),"local":words(state),"ssb":words(state),
           "m2_arrival_vinf":words((1.,2.,3.))}
    research_e39.verify_reference(base,ref,(1.,2.,3.))
    with pytest.raises(ValueError,match="coepoch"):
        research_e39.verify_reference(base,ref | {"epoch":math.nextafter(at,math.inf).hex()},(1.,2.,3.))
    with pytest.raises(ValueError,match="coepoch"):
        research_e39.verify_reference(base,ref,(1.,2.,-3.))


def test_cold_gate_compares_canonical_receipt_and_rejects_digest_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    proof = {"finalist":"p00","comparison":{"T2_round_trip":{
        "residual_si": (0.,)*7, "pass": True,
    }}}
    arc = tmp_path/"arcs/p00/T2-forward/arc.json.gz"
    arc.parent.mkdir(parents=True)
    arc.write_bytes(b"frozen raw")
    expected = research_e39.receipt(proof,tmp_path,t2_only=True)

    def invoke(*args: object, **kwargs: object) -> None:
        assert kwargs["check"] is True
        research_e39.write(tmp_path/"gate.json", {"T2": expected, "eligible": True})

    monkeypatch.setattr(subprocess,"run",invoke)
    assert research_e39.cold_gate(proof,tmp_path,ROOT) is True
    for name in ("gate.out","gate.err","gate.json"):
        (tmp_path/name).unlink()
    arc.write_bytes(b"altered raw")
    with pytest.raises(ValueError,match="cold audit"):
        research_e39.cold_gate(proof,tmp_path,ROOT)
