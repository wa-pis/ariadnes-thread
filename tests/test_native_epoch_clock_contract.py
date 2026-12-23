"""Pure guard-order checks; manufactured bytes never qualify a native clock."""

from __future__ import annotations

from collections.abc import Iterator
from hashlib import sha256
import json
from pathlib import Path
import sys

import pytest

import native_epoch_clock_contract as contract
from space_nav.research_native_epoch.capture import qualified_clock

QUALIFIED_ABI = contract.ClockRuntime('darwin', 'arm64', (3, 12), (2, 53, 1024, 1))


@pytest.fixture
def manufactured_pins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Change only predictor-local pins; the real qualifier remains untouched."""
    metadata = {'name': 'tudatpy', 'version': '1.0.0', 'build': contract.BUILD,
                'subdir': 'osx-arm64', 'sha256': contract.PACKAGE}
    record = tmp_path / f'conda-meta/tudatpy-1.0.0-{contract.BUILD}.json'
    record.parent.mkdir()
    record.write_text(json.dumps(metadata))
    pins: list[tuple[str, str]] = []
    for name in ('header', 'modulo', 'floor', 'binary'):
        raw = f'artificial predictor operand: {name}'.encode()
        (tmp_path / name).write_bytes(raw)
        pins.append((name, sha256(raw).hexdigest()))
    binding = tmp_path / 'binding'
    binding.write_bytes(b'artificial predictor operand: binding')
    monkeypatch.setattr(contract, 'CLOCK_FILES', tuple(pins))
    monkeypatch.setattr(contract, 'BINDING', 'binding')
    monkeypatch.setattr(contract, 'BINDING_SHA256', sha256(binding.read_bytes()).hexdigest())
    yield tmp_path


@pytest.mark.parametrize('runtime', [
    contract.ClockRuntime('linux', 'x86_64', (3, 12), (2, 53, 1024, 1)),
    contract.ClockRuntime('darwin', 'x86_64', (3, 12), (2, 53, 1024, 1)),
    contract.ClockRuntime('darwin', 'arm64', (3, 13), (2, 53, 1024, 1)),
    contract.ClockRuntime('darwin', 'arm64', (3, 12), (2, 64, 1024, 1)),
    contract.ClockRuntime('darwin', 'arm64', (3, 12), (2, 53, 16384, 1)),
    contract.ClockRuntime('darwin', 'arm64', (3, 12), (2, 53, 1024, 0)),
])
def test_abi_refusal_precedes_any_installed_file_access(tmp_path: Path, runtime: contract.ClockRuntime) -> None:
    expected = contract.Refusal(contract.TimeContractError,
        'unresolved-time-contract: unsupported Python or osx-arm64 binary64 ABI')
    assert contract.installed_clock_refusal(tmp_path / 'absent', runtime) == expected
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize('damage', ['missing-metadata', 'invalid-json', 'wrong-package', 'missing-header',
                                  'changed-header', 'changed-binary', 'missing-binding', 'changed-binding'])
def test_pin_refusal_identifies_the_exact_first_guard(manufactured_pins: Path, damage: str) -> None:
    root = manufactured_pins
    record = root / f'conda-meta/tudatpy-1.0.0-{contract.BUILD}.json'
    if damage == 'missing-metadata':
        record.unlink()
    elif damage == 'invalid-json':
        record.write_text('{')
    elif damage == 'wrong-package':
        value = json.loads(record.read_text())
        value['sha256'] = '0' * 64
        record.write_text(json.dumps(value))
    elif damage.startswith('missing-'):
        (root / damage.removeprefix('missing-')).unlink()
    else:
        (root / damage.removeprefix('changed-')).write_bytes(b'tampered')
    if damage in {'missing-metadata', 'invalid-json', 'missing-header'}:
        expected = contract.Refusal(contract.TimeContractError,
            'unresolved-time-contract: clock backend pins could not be verified')
    elif damage == 'wrong-package':
        expected = contract.Refusal(contract.TimeContractError,
            'unresolved-time-contract: unqualified TudatPy package metadata')
    elif damage in {'changed-header', 'changed-binary'}:
        name = damage.removeprefix('changed-')
        expected = contract.Refusal(contract.TimeContractError,
            f'unresolved-time-contract: unqualified clock source or binary: {name}')
    elif damage == 'changed-binding':
        expected = contract.Refusal(contract.EpochCaptureError,
            'unqualified native Time scalar serialization binding')
    else:
        try:
            (root / 'binding').read_bytes()
        except FileNotFoundError as error:
            expected = contract.Refusal(FileNotFoundError, str(error))
    assert contract.installed_clock_refusal(root, QUALIFIED_ABI) == expected


def test_predictor_admits_only_all_matching_manufactured_operands(manufactured_pins: Path) -> None:
    assert contract.installed_clock_refusal(manufactured_pins, QUALIFIED_ABI) is None
    (manufactured_pins / 'header').write_bytes(b'changed first')
    (manufactured_pins / 'binding').write_bytes(b'changed later')
    assert contract.installed_clock_refusal(manufactured_pins, QUALIFIED_ABI) == contract.Refusal(
        contract.TimeContractError, 'unresolved-time-contract: unqualified clock source or binary: header')


def test_actual_installed_qualification_matches_its_predicted_result() -> None:
    """Read genuine installed bytes only; this calls no TudatPy native object."""
    refusal = contract.installed_clock_refusal(Path(sys.prefix))
    if refusal is None:
        assert qualified_clock()['binding_source_sha256'] == contract.BINDING_SHA256
    else:
        contract.assert_exact_refusal(qualified_clock, refusal)


@pytest.mark.parametrize('fault', [ValueError('other message'), TypeError('expected')])
def test_refusal_assertion_never_accepts_an_unrelated_failure(fault: Exception) -> None:
    def invoke() -> None:
        raise fault

    expected = contract.Refusal(ValueError, 'expected')
    with pytest.raises((AssertionError, TypeError)):
        contract.assert_exact_refusal(invoke, expected)
