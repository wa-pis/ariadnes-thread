"""Portable artificial paths never borrow a historical checkout identity."""
from __future__ import annotations

from pathlib import Path

import pytest

from portable_artificial_inputs import source_snapshot, verify_snapshot


@pytest.mark.parametrize('checkout', ['checkout-a', 'checkout-b'])
def test_snapshot_uses_complete_paths_under_each_checkout(tmp_path: Path, checkout: str) -> None:
    root = tmp_path/checkout
    for directory, data in [('package-one', b'first'), ('package-two', b'second')]:
        path = root/directory/'same.py'
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
    snapshot = source_snapshot(root, ['package-one/same.py', 'package-two/same.py'])
    assert len(snapshot) == 2 and len(set(snapshot.values())) == 2
    assert all(Path(path).is_relative_to(root) for path in snapshot)
    verify_snapshot(root, snapshot)
    (root/'package-one/same.py').write_bytes(b'First')
    with pytest.raises(ValueError, match='artificial source byte mismatch'):
        verify_snapshot(root, snapshot)


@pytest.mark.parametrize('damage', ['missing', 'duplicate', 'outside', 'absolute', 'symlink'])
def test_snapshot_refuses_unsafe_source_inventory(tmp_path: Path, damage: str) -> None:
    root = tmp_path/'checkout'
    root.mkdir()
    (root/'source.py').write_bytes(b'artificial source')
    outside = tmp_path/'source.py'
    outside.write_bytes(b'outside')
    names = ['source.py']
    if damage == 'missing':
        names.append('missing.py')
    elif damage == 'duplicate':
        names.append('source.py')
    elif damage == 'outside':
        names.append('../source.py')
    elif damage == 'absolute':
        names.append(str(outside))
    else:
        (root/'link.py').symlink_to(outside)
        names.append('link.py')
    with pytest.raises(ValueError, match='missing|duplicate|outside trusted root|symlink'):
        source_snapshot(root, names)
