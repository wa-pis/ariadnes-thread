"""Reproduce review-only follow-up proofs without modifying the checkout."""
from __future__ import annotations

import argparse
from copy import deepcopy
import errno
from fractions import Fraction
from hashlib import sha256
import importlib.abc
import importlib.util
import json
import math
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import time
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
DOCUMENTS = Path(__file__).resolve().parent
PATCHES = ('0001-portable-shared-campaign-lock.patch', '0002-e24-inward-native-deadlines.patch')
SCIENTIFIC_MODULES = {'tudatpy', 'spiceypy', 'numpy', 'scipy'}


class _RejectScience(importlib.abc.MetaPathFinder):
    """Prevent a candidate proof from loading a scientific dependency."""

    def find_spec(self, fullname: str, path: object = None, target: object = None) -> None:
        if fullname.split('.', 1)[0] in SCIENTIFIC_MODULES:
            raise ImportError('scientific imports forbidden in follow-up proof: '+fullname)


def _git_environment() -> dict[str, str]:
    return {name: value for name, value in os.environ.items() if not name.startswith('GIT_')}


def _checkout_state() -> tuple[bytes, str | None]:
    """Read status/index without refreshing or locking the checkout index."""
    status = subprocess.check_output(
        ['git', '--no-optional-locks', 'status', '--porcelain=v1', '-z', '--untracked-files=all'],
        cwd=REPO, env=_git_environment())
    index_name = subprocess.check_output(
        ['git', '--no-optional-locks', 'rev-parse', '--git-path', 'index'],
        cwd=REPO, env=_git_environment(), text=True).strip()
    index = REPO/index_name
    return status, sha256(index.read_bytes()).hexdigest() if index.exists() else None


def _relative_path(name: str) -> Path:
    relative = PurePosixPath(name)
    if (relative.is_absolute() or '..' in relative.parts or str(relative) != name
            or not relative.parts or relative.parts[0] not in {'src', 'tests'}):
        raise ValueError('unsafe follow-up patch path: '+name)
    return Path(*relative.parts)


def _source_hashes() -> dict[str, dict[str, str]]:
    value = json.loads((DOCUMENTS/'production-followup-source-hashes.json').read_bytes())
    if type(value) is not dict or len(value) != 2:
        raise ValueError('two recorded protected-source hashes required')
    for name, record in value.items():
        _relative_path(name)
        if (type(record) is not dict or set(record) != {'before_sha256', 'candidate_sha256'}
                or any(type(digest) is not str or len(digest) != 64
                       or any(letter not in '0123456789abcdef' for letter in digest)
                       for digest in record.values())):
            raise ValueError('invalid recorded protected-source hash: '+name)
    return value


def _verify_hashes(root: Path, records: dict[str, dict[str, str]], key: str) -> None:
    for name, record in records.items():
        path = root/_relative_path(name)
        if path.is_symlink() or sha256(path.read_bytes()).hexdigest() != record[key]:
            raise ValueError('recorded protected-source hash differs: '+name)


def _prepare_candidates(root: Path, records: dict[str, dict[str, str]]) -> None:
    """Apply committed patches only to copied files in an external directory."""
    patch_names: list[Path] = []
    names: set[str] = set()
    for name in PATCHES:
        patch_path = DOCUMENTS/name
        patch_names.append(patch_path)
        names.update(line[6:] for line in patch_path.read_text().splitlines() if line.startswith('--- a/'))
    for name in sorted(names):
        relative = _relative_path(name)
        original = REPO/relative
        if original.is_symlink() or not original.resolve().is_relative_to(REPO):
            raise ValueError('follow-up source escapes checkout: '+name)
        copied = root/relative
        copied.parent.mkdir(parents=True, exist_ok=True)
        copied.write_bytes(original.read_bytes())
    for patch_path in patch_names:
        subprocess.run(['git', 'apply', '--unidiff-zero', '--', str(patch_path)],
                       cwd=root, env=_git_environment(), check=True)
    _verify_hashes(root, records, 'candidate_sha256')


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location('space_nav.'+name, path)
    if spec is None or spec.loader is None:
        raise ValueError('candidate module cannot be loaded: '+str(path))
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    assert candidate.__package__ == 'space_nav'
    return candidate


def _exercise(candidates: Path, output: Path, started: float) -> dict[str, object]:
    sys.path.insert(0, str(REPO/'tests'))
    import space_nav
    import test_research_central_trial_audit as fixture
    assert Path(space_nav.__file__).resolve().is_relative_to(REPO/'src')
    candidate = _load('_candidate_e24_bounded_deadlines', candidates/'src/space_nav/research_central_trial_native.py')
    bundle = fixture._bundle()
    proposal = fixture._proposal(bundle)
    original = fixture._result(bundle, proposal, clock_start=500.000000014)
    try:
        fixture.audit_result(bundle, proposal, original)
    except ValueError as exc:
        assert 'native60/120/180 caps' in str(exc)
        baseline_refusal = str(exc)
    else:
        raise AssertionError('original collector mismatch was not reproduced')

    boundary_cases = 0
    for start in [0., 500., 500.000000014, math.nextafter(500., -math.inf), math.nextafter(500., math.inf)]:
        for cap in [60., 120., 150., 180., 420.]:
            deadline = candidate._deadline(start, cap)
            assert 0 < deadline-start <= cap
            assert 0 < Fraction(deadline)-Fraction(start) <= Fraction(cap)
            below, above = math.nextafter(deadline, -math.inf), math.nextafter(deadline, math.inf)
            assert Fraction(below)-Fraction(start) <= Fraction(cap)
            assert (above-start > cap or Fraction(above)-Fraction(start) > Fraction(cap))
            boundary_cases += 1

    positive_cases = 0
    negative_cases = 0
    original_collect, original_native = fixture.collect, fixture.native
    try:
        fixture.collect, fixture.native = candidate.collect, candidate
        for start in [500., 500.000000014, math.nextafter(500., -math.inf), math.nextafter(500., math.inf)]:
            result = fixture._result(bundle, proposal, clock_start=start)
            checked = fixture.audit_result(bundle, proposal, result)
            assert checked['passed'] and checked['rows_checked'] == 3
            assert checked['attempted_arcs_checked'] == 9
            for end_key, start_key, cap in [
                ('deadline_s', 'started_monotonic_s', 180.),
                ('preparation_deadline_s', 'preparation_started_monotonic_s', 60.),
                ('collection_deadline_s', 'collection_started_monotonic_s', 120.),
            ]:
                assert 0 < result[end_key]-result[start_key] <= cap
                assert 0 < Fraction(result[end_key])-Fraction(result[start_key]) <= Fraction(cap)
                inward = deepcopy(result)
                inward[end_key] = math.nextafter(result[end_key], -math.inf)
                assert fixture.audit_result(bundle, proposal, inward)['passed']
                outward = deepcopy(result)
                increased = math.nextafter(result[end_key], math.inf)
                while Fraction(increased)-Fraction(result[start_key]) <= Fraction(cap):
                    increased = math.nextafter(increased, math.inf)
                outward[end_key] = increased
                try:
                    fixture.audit_result(bundle, proposal, outward)
                except ValueError as exc:
                    assert 'native60/120/180 caps' in str(exc), str(exc)
                    negative_cases += 1
                else:
                    raise AssertionError('increased exact cap was admitted')
            positive_cases += 1
    finally:
        fixture.collect, fixture.native = original_collect, original_native

    with patch.object(candidate, 'time', SimpleNamespace(monotonic=lambda: 600.)):
        try:
            candidate._check(600., 'expired control')
        except TimeoutError:
            negative_cases += 1
        else:
            raise AssertionError('expired deadline admitted')

    lock_candidate = _load('_candidate_portable_shared_lock', candidates/'src/space_nav/research_orbit_campaign.py')
    with tempfile.TemporaryDirectory(prefix='ariadna-lock-candidate-', dir=output) as directory:
        root = Path(directory)
        original_path = Path
        lock_candidate.Path = lambda value: root if str(value) == '/tmp' else original_path(value)
        request = {'data_profile': 'synthetic-qualification'}
        key = root/'same-key'
        with lock_candidate._exclusive(request, key):
            try:
                with lock_candidate._exclusive(request, key):
                    raise AssertionError('conflicting key admitted')
            except BlockingIOError:
                negative_cases += 1
            with lock_candidate._exclusive(request, root/'independent-key'):
                pass
        with lock_candidate._exclusive(request, key):
            pass
        target = root/'target'
        target.write_bytes(b'unchanged')
        symlink_key = root/'symlink-key'
        lock = root/('ariadna-orbit-'+sha256(str(symlink_key).encode()).hexdigest()+'.lock')
        lock.symlink_to(target)
        try:
            with lock_candidate._exclusive(request, symlink_key):
                raise AssertionError('symlink lock admitted')
        except OSError as exc:
            assert exc.errno == errno.ELOOP
            assert target.read_bytes() == b'unchanged'
            negative_cases += 1

    assert not any(name.split('.', 1)[0] in {'tudatpy','spiceypy','numpy','scipy'} for name in sys.modules)
    result = {'baseline_refusal': baseline_refusal, 'bounded_deadline_cases': boundary_cases,
              'actual_collector_plus_original_auditor_cases': positive_cases,
              'negative_controls': negative_cases, 'scientific_imports': [],
              'elapsed_s': time.perf_counter()-started,
              'source_mutations': False, 'editable_install': False,
              'full_qualification': False, 'e44_execution_authority': False}
    assert result['elapsed_s'] < 5., result
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='external directory for fresh proof evidence')
    args = parser.parse_args(argv)
    output = args.output.expanduser().resolve()
    if output.is_relative_to(REPO):
        parser.error('--output must be outside the checkout, including through symlinks')
    # Imports of source/test modules must never create bytecode in the checkout.
    sys.dont_write_bytecode = True
    sys.meta_path.insert(0, _RejectScience())
    records = _source_hashes()
    _verify_hashes(REPO, records, 'before_sha256')
    before = _checkout_state()
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ariadna-followup-candidates-', dir=output) as directory:
        candidates = Path(directory)
        _prepare_candidates(candidates, records)
        result = _exercise(candidates, output, started)
    _verify_hashes(REPO, records, 'before_sha256')
    if _checkout_state() != before:
        raise RuntimeError('checkout status or index changed during review-only proof')
    with (output/'production-followup-proof.json').open('x') as stream:
        stream.write(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
