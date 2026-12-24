"""Pure checkpoint custody and manufactured prefix-boundary challenges."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest

from checkpoint_ci_admission import (
    checkpoint_installed_refusal, control_source_refusal, exception_line, static_checkpoint_bundle,
)
from native_epoch_clock_contract import Refusal
from space_nav.research_native_epoch.ladder_contract import CheckpointContractError, plan

REPO = Path(__file__).resolve().parents[1]


def manufactured_prefix(prefix: Path) -> dict[str, Any]:
    """Supply only a test predictor operand, never a production admission bundle."""
    return {'design': {'installed_prefix': str(prefix)},
            'installed_source_binary_sha256': {'header': sha256(b'header').hexdigest()},
            'native_control_installed_sha256': {'header': sha256(b'header').hexdigest(),
                                               'binding': sha256(b'binding').hexdigest()}}


def test_static_archive_custody_has_no_current_clock_authority() -> None:
    bundle = static_checkpoint_bundle(REPO)
    assert 'clock' not in bundle and bundle['historical_clock'] == bundle['prior_E43_qualification']['clock']
    assert bundle['plan'] == plan(bundle['trial'])
    assert len(bundle['plan']['segments']) == 25
    assert bundle['plan']['target_closure'] is bundle['plan']['physical_validation'] is False


@pytest.mark.parametrize('damage', ['missing-root', 'missing-header', 'changed-header', 'linked-root', 'linked-header'])
def test_actual_recorded_prefix_selector_refuses_each_distinct_damage(tmp_path: Path, damage: str) -> None:
    prefix = tmp_path / 'recorded-prefix'
    prefix.mkdir()
    (prefix / 'header').write_bytes(b'header')
    if damage == 'missing-root':
        (prefix / 'header').unlink()
        prefix.rmdir()
    elif damage == 'missing-header':
        (prefix / 'header').unlink()
    elif damage == 'changed-header':
        (prefix / 'header').write_bytes(b'changed')
    elif damage == 'linked-root':
        alias = tmp_path / 'alias'
        alias.symlink_to(prefix, target_is_directory=True)
        prefix = alias
    else:
        (prefix / 'target').write_bytes(b'header')
        (prefix / 'header').unlink()
        (prefix / 'header').symlink_to(prefix / 'target')
    expected = {
        'missing-root': 'E44: missing saved file: header',
        'missing-header': 'E44: missing saved file: header',
        'changed-header': 'E44: installed source/binary changed: header',
        'linked-root': 'E44: symbolic evidence root',
        'linked-header': 'E44: symbolic evidence component',
    }[damage]
    refusal = checkpoint_installed_refusal(manufactured_prefix(prefix), controlled=True)
    assert refusal == Refusal(CheckpointContractError, expected)
    assert exception_line(refusal) == f'space_nav.research_native_epoch.ladder_contract.CheckpointContractError: {expected}'


@pytest.mark.parametrize('damage', ['missing', 'changed', 'linked'])
def test_controlled_guard_follows_a_successful_static_prefix_guard(tmp_path: Path, damage: str) -> None:
    (tmp_path / 'header').write_bytes(b'header')
    bundle = manufactured_prefix(tmp_path)
    if damage == 'changed':
        (tmp_path / 'binding').write_bytes(b'changed')
    elif damage == 'linked':
        (tmp_path / 'target').write_bytes(b'binding')
        (tmp_path / 'binding').symlink_to(tmp_path / 'target')
    assert checkpoint_installed_refusal(bundle) is None
    expected = {'missing': 'E37: missing diagnostic input',
                'changed': 'E37: E44 controlled native source/binary changed',
                'linked': 'E37: linked diagnostic input'}[damage]
    assert checkpoint_installed_refusal(bundle, controlled=True) == Refusal(ValueError, expected)


def test_matching_prefix_requires_every_original_pin(tmp_path: Path) -> None:
    (tmp_path / 'header').write_bytes(b'header')
    (tmp_path / 'binding').write_bytes(b'binding')
    bundle = manufactured_prefix(tmp_path)
    assert checkpoint_installed_refusal(bundle, controlled=True) is None
    assert control_source_refusal(bundle, tmp_path) is None
    (tmp_path / 'binding').write_bytes(b'changed')
    assert control_source_refusal(bundle, tmp_path) == Refusal(AssertionError, 'binding')
    (tmp_path / 'binding').unlink()
    refusal = control_source_refusal(bundle, tmp_path)
    assert refusal is not None and refusal.error_type is FileNotFoundError
    assert exception_line(refusal).startswith('FileNotFoundError: ')
