"""Artificial checks of saved E31 arithmetic, without production dynamics."""

from copy import deepcopy
from fractions import Fraction

import pytest

from space_nav.research_e31 import audit

_T2 = "precision-fixed-origin-rkdp87-t2-v1"
_T3 = "precision-fixed-origin-rkdp87-t3-v1"


def _words(values):
    return [float(x).hex() for x in values]


def _row(profile, terminal_position, terminal_velocity, *, probe=False):
    return {
        "e31_profile": profile,
        "controls_hex": _words([0, 0, 13 if probe else 12, 0, 0, 13 if probe else 12]),
        "parameters_hex": _words([0, 0, .6 if probe else .5, 0, .5, 0, 0]),
        "phase_hex": (.375).hex(),
        "target_si_hex": _words([0]*6),
        "e31_native_epochs": [
            {"actual": key, "scheduled": key} for key in
            ("ignition", "probe-dep" if probe else "seed-dep", "probe-arr" if probe else "seed-arr", "cutoff")
        ],
        "boundary_states_si": [[0.]*6 for _ in range(3)]+[[terminal_position, 0., 0., terminal_velocity, 0., 0.]],
        "boundary_masses_kg": [2000., 1810., 1810., 1600.],
    }


def _rows():
    return [
        _row(_T2, 0., 0.), _row(_T3, 12., 1/512),
        _row(_T2, 30., 1/32, probe=True), _row(_T3, 42., 17/512, probe=True),
    ]


def _closure_rows():
    selected = _row(_T2, 990., 0.01)
    return selected, deepcopy(selected), _row(_T3, 1000., 0.01)


def test_resolved_response_is_separate_from_absolute_agreement():
    decision = audit.response(_rows())
    assert decision["resolved"] is True
    assert decision["blocks"]["position"] == {
        "delta_t2": ["30", "0", "0"],
        "delta_t3": ["30", "0", "0"],
        "seed_t3_minus_t2": ["12", "0", "0"],
        "probe_t3_minus_t2": ["12", "0", "0"],
        "response_t3_minus_t2": ["0", "0", "0"],
        "signal_squared": "900",
        "noise_squared": "144",
        "resolved": True,
    }
    assert decision["blocks"]["velocity"]["signal_squared"] == "1/1024"
    assert decision["blocks"]["velocity"]["noise_squared"] == "1/262144"
    assert [ac["passed"] for ac in decision["absolute_agreement"].values()] == [False, False]
    assert decision["target_miss_squared"]["probe-t3"] == {"position_m2": "1764", "velocity_m2_s2": "289/262144"}
    assert decision["target_miss_change_squared"]["t2"] == {"position_m2": "900", "velocity_m2_s2": "1/1024"}


def test_position_floor_is_strict_and_both_blocks_must_resolve():
    rows = _rows()
    for row, position in zip(rows, [0., 0., 10., 10.], strict=True):
        row["boundary_states_si"][-1][0] = position
    decision = audit.response(rows)
    position = decision["blocks"]["position"]
    assert position["signal_squared"] == position["noise_squared"] == "100"
    assert position["resolved"] is False
    assert decision["blocks"]["velocity"]["resolved"] is True
    assert decision["resolved"] is False


def test_response_vector_disagreement_contributes_noise():
    rows = _rows()
    for row, position in zip(rows, [0., 32., 32., 0.], strict=True):
        row["boundary_states_si"][-1][0] = position
    position = audit.response(rows)["blocks"]["position"]
    assert position["signal_squared"] == "1024"
    assert position["noise_squared"] == "4096"
    assert position["response_t3_minus_t2"] == ["-64", "0", "0"]
    assert position["resolved"] is False


def test_response_uses_exact_binary64_words_before_subtraction():
    rows = _rows()
    for row, position in zip(rows, [-1., -1., float(2**53), float(2**53)], strict=True):
        row["boundary_states_si"][-1][0] = position
    position = audit.response(rows)["blocks"]["position"]
    assert position["delta_t2"][0] == str(2**53+1)
    assert position["signal_squared"] == str((2**53+1)**2)


@pytest.mark.parametrize(
    ("modify", "error"),
    [
        (lambda rows: rows.pop(), "four ordered prefit observations"),
        (lambda rows: rows.reverse(), "profile identification/order"),
        (lambda rows: rows[1]["e31_native_epochs"][1].update(actual="shift"), "scheduled key"),
        (lambda rows: rows[1]["e31_native_epochs"][1].update(actual="shift", scheduled="shift"), "native coepochs"),
        (lambda rows: rows[3]["boundary_masses_kg"].__setitem__(1, float("nan")), "finite exact binary64"),
        (lambda rows: rows[3]["target_si_hex"].__setitem__(0, "0x0p+0"), "canonical finite binary64"),
        (lambda rows: rows[3].pop("parameters_hex"), "missing E31 row field"),
        (lambda rows: rows[2].update(phase_hex=(.5).hex()), "fixed target phase"),
        (lambda rows: rows[2]["controls_hex"].__setitem__(1, (.5).hex()), "fuel-only probe"),
        (lambda rows: rows[2]["parameters_hex"].__setitem__(4, (.7).hex()), "total duration"),
    ],
)
def test_malformed_non_coepoch_or_changed_prefit_receipts_refused(modify, error):
    rows = _rows()
    modify(rows)
    with pytest.raises(audit.E31AuditError, match=error):
        audit.response(rows)


def test_confirmation_preserves_distinct_partial_and_complete_verdicts():
    selected, repeated, tighter = _closure_rows()
    nominal = audit.confirmation(selected, None, None)
    assert nominal == {
        "nominal_closure": True, "repeat_exact": None, "t2_replay_closure": None, "tighter_closure": None,
        "numerical_agreement": None, "boundary_agreement": None, "confirmed_closure": False,
    }
    replayed = audit.confirmation(selected, repeated, None)
    assert replayed == dict(nominal, repeat_exact=True, t2_replay_closure=True)
    full = audit.confirmation(selected, repeated, tighter)
    assert full["confirmed_closure"] is full["tighter_closure"] is full["numerical_agreement"] is True
    assert [item["boundary_index"] for item in full["boundary_agreement"]["boundaries"]] == [0, 1, 2, 3]
    assert full["boundary_agreement"]["boundaries"][-1]["position_squared_m2"] == "100"


def test_replay_observes_signed_zero_even_when_same_phase_closure_survives():
    selected, repeated, tighter = _closure_rows()
    repeated["boundary_states_si"][1][0] = -0.
    replayed = audit.confirmation(selected, repeated, None)
    assert replayed["repeat_exact"] is False
    assert replayed["t2_replay_closure"] is True
    assert replayed["confirmed_closure"] is False
    with pytest.raises(audit.E31AuditError, match="successful exact same-phase T2 replay"):
        audit.confirmation(selected, repeated, tighter)
    with pytest.raises(audit.E31AuditError, match="required exact T2 replay"):
        audit.confirmation(selected, None, tighter)


def test_confirmation_needs_terminal_closure_and_agreement_at_every_boundary():
    selected = _row(_T2, 999., 0.)
    tighter = _row(_T3, 1001., 0.)
    result = audit.confirmation(selected, deepcopy(selected), tighter)
    assert result["tighter_closure"] is False
    assert result["numerical_agreement"] is True
    assert result["confirmed_closure"] is False
    assert audit.confirmation(_row(_T2, 1001., 0.), None, None)["nominal_closure"] is False
    with pytest.raises(audit.E31AuditError, match="conditional on nominal closure"):
        audit.confirmation(_row(_T2, 1001., 0.), selected, None)

    tighter["boundary_states_si"][-1][0] = 1000.
    tighter["boundary_masses_kg"][1] += 2**-19
    result = audit.confirmation(selected, deepcopy(selected), tighter)
    assert result["tighter_closure"] is True
    assert result["boundary_agreement"]["boundaries"][1]["mass_squared_kg2"] == str(Fraction(1, 2**38))
    assert result["numerical_agreement"] is False
    assert result["confirmed_closure"] is False


def test_confirmation_rejects_retargeting_and_keeps_old_binary64_closure():
    selected, repeated, tighter = _closure_rows()
    repeated["phase_hex"] = tighter["phase_hex"] = (.5).hex()
    with pytest.raises(audit.E31AuditError, match="command or target phase"):
        audit.confirmation(selected, repeated, None)
    with pytest.raises(audit.E31AuditError, match="one command and target phase"):
        audit.comparison(selected, tighter)

    # The existing closure rule rounds component residuals to binary64 first.
    # An exact rational subtraction here would exceed the 1000 m threshold.
    tighter["target_si_hex"][0] = (-2.**-55).hex()
    assert audit.closed(tighter) is True
