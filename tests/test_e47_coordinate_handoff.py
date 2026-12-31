"""Auditable coordinate responses survive E47 lineage without weakening E46 custody.

The native evaluator and old-process evidence are explicitly manufactured by the
existing bridge fixture. Model construction/audit and every seed guard are real.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e40.anchor import seam
from space_nav.research_e41 import continuation_model as legacy, numerics as n
from space_nav.research_e41.storage import files
from space_nav.research_e47 import model, native_entry as entry, seed
from test_e47_continuous_bridge import E47Parent
from test_e47_parent_check import process_fixture
from test_e47_seed import SeedFixture

Record = dict[str, Any]


def _coordinate_response(baseline: Record, center: list[str], anchor: Record) -> Record:
    rows, offsets = [deepcopy(baseline)], [[0.0] * 7]
    original = n.decode(baseline['right_state_hex'], 7)
    for axis in (3, 4, 6):
        for width in n.WIDTHS:
            for sign in (1.0, -1.0):
                nominal = tuple(sign * width if j == axis else 0.0 for j in range(7))
                raw = n.words(n.Probe('analytic scoped measurement', nominal).controls(center))
                represented = legacy.secant_resolution(center, raw)['offset']
                right = list(original)
                # Independent endpoint oracle: three distinct measured columns;
                # real reverse-position response retained, fixed left unchanged.
                component = (3, 4, 6).index(axis)
                right[component] += 4.0 * represented[axis] * n.PROFILE_GATES[0]
                right[3 + component] += 2.0 * represented[axis] * n.PROFILE_GATES[1]
                row = deepcopy(baseline)
                row['right_state_hex'] = n.words(tuple(right))
                row['residual'] = seam(row['left_state_hex'], row['right_state_hex'])
                rows.append(row)
                offsets.append(represented)
    value = model.scoped_observed(anchor, rows, n.WIDTHS, axes=[3, 4, 6], center_hex=center,
        represented_offsets=offsets, provenance={
            'oracle': 'manufactured analytic scoped parent',
            'evidence': {'explicitly-manufactured-model-input': '1' * 64}})
    assert value['admitted'] and model.audit(value) == value
    return value


def _parent_model(f: E47Parent, kind: str) -> Record:
    baseline = f.parent.row(f.prefix['last_state']['t2'])
    profile = f.parent.profiles(f.prefix['last_state']['t2'], f.prefix['last_state']['t3'])
    center = list(f.center)
    if kind == 'coordinate-invalidated':
        center[3] = (float.fromhex(center[3]) - n.D[3] * 0.03125).hex()
    value = _coordinate_response(baseline, center, profile['profile_anchor'])
    if kind == 'coordinate-invalidated':
        value = model.accepted_update(value, baseline, baseline, center, f.center, profile['profile_anchor'])
        assert not value['admitted'] and value['validation_required']
    assert value['kind'] == kind and model.audit(value) == value
    return value


@pytest.mark.parametrize('kind', ['coordinate-observed', 'coordinate-invalidated'])
def test_coordinate_projection_preserves_hashed_provenance_and_rejects_tampering(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kind: str) -> None:
    f = E47Parent(monkeypatch, tmp_path)
    value = _parent_model(f, kind)
    original = deepcopy(value)
    projected = seed._model_projection(value)
    assert projected == value and digest(projected) == digest(value)
    assert model.audit(projected) == value
    inputs = (projected['inputs'] if kind == 'coordinate-observed'
              else projected['inputs']['prior_model']['inputs'])
    inputs['provenance']['evidence']['explicitly-manufactured-model-input'] = 'f' * 64
    assert value == original  # Projection must not alias original operands.
    with pytest.raises(ValueError, match='model differs from saved operands'):
        model.audit(projected)


def _seal_model(f: E47Parent, value: Record, root: Path) -> None:
    f.value['model'] = f.prefix['last_state']['model'] = value
    f.prefix['last_state_sha256'] = digest(f.prefix['last_state'])
    facts = root / 'explicitly-manufactured-coordinate-process-facts'
    process_fixture(f.parent, f.prefix, f.old_repo, facts)
    f.check_path = facts / 'receipt.json'
    f.value['provenance']['parent_check'] = {'path': str(f.check_path), 'sha256': file_sha256(f.check_path)}
    f.persist()


@pytest.mark.parametrize('kind', ['coordinate-observed', 'coordinate-invalidated'])
def test_audited_coordinate_parent_preserves_exact_scope_admission_center_and_radius(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kind: str) -> None:
    f = E47Parent(monkeypatch, tmp_path)
    value = _parent_model(f, kind)
    calls = len(f.original.physical.events)
    _seal_model(f, value, tmp_path)
    before = files(f.parent.root)
    store = f.open()
    initial = seed.initial(f.value, store)
    assert initial['model'] == value and initial['center_hex'] == f.center
    assert initial['radius_hex'] == f.prefix['last_state']['radius_hex'] == (0.75).hex()
    assert initial['model']['scope']['axes'] == [3, 4, 6]
    assert initial['model']['scope']['radius_cap_normalized'] == 0.125
    assert initial['model']['physical_rank'] is None
    assert initial['model']['admitted'] is (kind == 'coordinate-observed')
    assert initial['model']['validation_required'] is (kind == 'coordinate-invalidated')
    assert ('maintained-targeted-model-validation-required' in entry.continuation_needs(store, initial)) is (kind == 'coordinate-invalidated')
    assert not store.cache and not (f.root / 'observations').exists()
    assert len(f.original.physical.events) == calls and files(f.parent.root) == before


@pytest.mark.parametrize('kind', ['coordinate-observed', 'coordinate-invalidated'])
def test_coordinate_kind_never_weakens_original_e46_observed_only_rule(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kind: str) -> None:
    f = SeedFixture(monkeypatch, tmp_path)
    baseline = f.parent.row(f.prefix['last_state']['t2'])
    anchor = f.parent.profiles(f.prefix['last_state']['t2'], f.prefix['last_state']['t3'])['profile_anchor']
    prior_center = list(f.center)
    if kind == 'coordinate-invalidated':
        prior_center[3] = (float.fromhex(prior_center[3]) - n.D[3] * 0.03125).hex()
    value = _coordinate_response(baseline, prior_center, anchor)
    if kind == 'coordinate-invalidated':
        value = model.accepted_update(value, baseline, baseline, prior_center, f.center, anchor)
    assert model.audit(value) == value
    f.value['model'] = f.prefix['last_state']['model'] = value
    f.prefix['last_state_sha256'] = digest(f.prefix['last_state'])
    count = len(f.physical.events)
    with pytest.raises(ValueError, match="prefix's accepted center/model"):
        seed.review_inputs(f.parent, f.prefix, f.value, f.base, f.invocation, f.bridge)
    assert len(f.physical.events) == count


def test_new_coordinate_kind_still_requires_exact_model_reconstruction(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f = E47Parent(monkeypatch, tmp_path)
    value = _parent_model(f, 'coordinate-observed')
    value['fine'][0][0] = 1.0  # Invented derivative in the undefined complement.
    f.value['model'] = f.prefix['last_state']['model'] = value
    f.prefix['last_state_sha256'] = digest(f.prefix['last_state'])
    count = len(f.original.physical.events)
    with pytest.raises(ValueError, match='model differs from saved operands'):
        seed.review_inputs(f.parent, f.prefix, f.value, f.base, f.request, f.bridge)
    assert len(f.original.physical.events) == count


def test_coordinate_parent_raw_custody_is_rechecked_before_alias_use(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f = E47Parent(monkeypatch, tmp_path)
    _seal_model(f, _parent_model(f, 'coordinate-invalidated'), tmp_path)
    store = f.open()
    count = len(f.original.physical.events)
    path = seed.physical_path(f.parent, f.prefix['last_state']['t2']) / 'resources.json'
    path.write_bytes(path.read_bytes() + b' ')
    with pytest.raises(ValueError, match='custody changed'):
        store.row('baseline-T2')
    assert len(f.original.physical.events) == count
