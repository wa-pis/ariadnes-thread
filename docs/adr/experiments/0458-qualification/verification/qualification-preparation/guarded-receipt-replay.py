"""One guarded E46 receipt replay, with both saved-only audits and no claims.

Prepared for ADR0458 / distinct E46.5; DO NOT RUN before fresh full
qualification, retainer assembly and explicit root authorization. Using -IB:
    e46-relative-qualification-replay-01.py NEW_RESULT_JSON
No native package collection, run, preflight or retained mission audit is called.
"""
from __future__ import annotations

import hashlib
from importlib.abc import MetaPathFinder
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
from typing import Any


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> None:
        if fullname.split('.')[0] in ('tudatpy', 'spiceypy', 'numpy', 'scipy'):
            raise AssertionError('E46 receipt replay imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e41 import continuation_entry as entry

REPO = Path('/Users/agrudin/dev/my/ariadna')
EVIDENCE = REPO/'docs/adr/experiments/0458-qualification'
QUALIFICATION = REPO/'docs/adr/experiments/0458-qualification.json'
SCIENCE = ('tudatpy', 'spiceypy', 'numpy', 'scipy')


def claims() -> dict[str, Any]:
    """Preserve every legacy/current Ariadna claim's name and exact bytes."""
    result = {}
    for path in sorted(Path(tempfile.gettempdir()).glob('ariadna-*.claim')):
        assert path.is_file() and not path.is_symlink(), str(path)
        result[str(path)] = {'bytes': path.stat().st_size, 'sha256': file_sha256(path)}
    for path in sorted(entry.recovery.state_root().glob('claims/*.claim')):
        assert path.is_file() and not path.is_symlink()
        result[str(path)] = {'bytes': path.stat().st_size, 'sha256': file_sha256(path)}
    return result


def main() -> None:
    assert len(sys.argv) == 2
    out = Path(sys.argv[1]).absolute()
    assert not out.exists() and not out.is_symlink() and out != QUALIFICATION
    start, cpu = time.monotonic(), time.process_time()
    before = claims()
    pin = None
    primary: BaseException | None = None
    payload: dict[str, Any] = {}
    try:
        boundary = entry.NativeBoundary()
        bundle = boundary.saved(REPO)
        expected = entry.inventory(REPO, boundary, bundle)
        assert expected == json.loads((EVIDENCE/'inventory.json').read_bytes())
        raw = QUALIFICATION.read_bytes()
        pin = hashlib.sha256(raw).hexdigest()
        # Bind the same retained full-Make generation before the one raw receipt replay.
        retained_q = json.loads(raw)
        suites_path = EVIDENCE/'suite-summary.json'
        assert retained_q['test_evidence'] == {
            'path': str(suites_path.relative_to(REPO)), 'sha256': file_sha256(suites_path)}
        suites = json.loads(suites_path.read_bytes())
        assert suites['same_full_make_and_live_pytest_generation'] is True
        assert suites['native_collection_repeated_during_retention'] is False
        assert suites['fixed_native_fixture_count'] == suites['dynamic_native_fixture_count'] == 1
        assert suites['checkout_and_index_frozen_through_both_suites'] is True
        assert suites['retained_mission_dispatch'] is False
        full = suites['raw_make_result']
        assert full['exit_code'] == 0 and full['interruption'] is None
        assert full['checkout_and_index_identical'] is True
        assert full['complete_ordered_portable_and_live_summaries'] is True
        portable, live = suites['portable'], suites['live']
        assert portable['failed'] == portable['errors'] == portable['xfailed'] == portable['xpassed'] == 0
        assert live['failed'] == live['errors'] == live['skipped'] == live['xfailed'] == live['xpassed'] == 0
        assert portable['passed'] > 0 and live['passed'] > 0
        assert portable['deselected'] == live['passed']
        assert live['deselected'] == portable['passed'] + portable['skipped']
        fixed, dynamic = Path(suites['native_fixture']), Path(suites['dynamic_fixture'])
        assert fixed.is_absolute() and dynamic.is_absolute() and fixed.parent == dynamic.parent
        started = json.loads((EVIDENCE/'full/started.json').read_bytes())
        assert fixed.parent.parent == Path(started['pytest_temporary_root']).resolve(strict=True)
        assert fixed.parent.name not in started['prior_pytest_directories']
        assert str(fixed.parent) not in started['prior_resolved_pytest_directories']
        value, authority, reviewed = entry.receipt(raw, pin, expected, bundle, REPO)
        assert expected == entry.inventory(REPO, boundary, boundary.saved(REPO))
        assert QUALIFICATION.read_bytes() == raw
        assert all(value[key]['artifact_valid'] is value[key]['qualified'] is True
                   for key in ('controlled_audit', 'dynamic_controlled_audit'))
        assert value['execution_protocol'] == entry.recovery.PROTOCOL
        assert value['recovery_parent_qualification_sha256'] == entry.recovery.PARENT_Q
        entry.recovery.consumed(entry.recovery.PARENT_Q)
        assert before == claims()
        assert not any(name.split('.')[0] in SCIENCE for name in sys.modules)
        payload = {'artifact_valid': True, 'qualified': True,
            'controlled_audit': value['controlled_audit'],
            'dynamic_controlled_audit': value['dynamic_controlled_audit'],
            'source_review_sha256': reviewed['review_sha256'],
            'terminal_bridge_sha256': authority['canonical_record_sha256'],
            'exact_inventory_unchanged': True,
            'same_full_make_and_live_pytest_generation': True,
            'prospective_episode': 'E46.R3', 'objective_kind': 'relative-block-v1',
            'execution_protocol': entry.recovery.PROTOCOL,
            'recovery_parent_qualification_sha256': entry.recovery.PARENT_Q}
    except BaseException as fault:
        primary = fault
        payload = {'artifact_valid': False, 'qualified': False,
            'first_error': {'type': type(fault).__name__, 'message': str(fault)}}
        raise
    finally:
        try:
            after = claims()
            result = {'schema': 'ariadna-e46-guarded-qualification-replay-v1', **payload,
                'qualification_sha256': pin,
                'scientific_imports': sum(name.split('.')[0] in SCIENCE for name in sys.modules),
                'scientific_import_guard_roots': list(SCIENCE),
                'isolated_process': True, 'bytecode_writes': False,
                'claims_unchanged': before == after, 'claim_count_before': len(before),
                'claim_count_after': len(after),
                'claims_before_sha256': hashlib.sha256(encode(before)).hexdigest(),
                'claims_after_sha256': hashlib.sha256(encode(after)).hexdigest(),
                'retained_mission_dispatch': False, 'retained_audit_claim_consumed': False,
                'native_packages_recollected': False, 'physical_validation': False, 'target_closure': False,
                'replay_script_sha256': file_sha256(Path(__file__)),
                'elapsed_s': time.monotonic()-start, 'cpu_s': time.process_time()-cpu,
                'maximum_resident_set_size_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                    * (1 if sys.platform == 'darwin' else 1024),
                'rss_definition': 'RUSAGE_SELF; Darwin bytes, Linux KiB converted to bytes'}
            with out.open('xb') as stream:
                stream.write(encode(result))
        except BaseException as secondary:
            if primary is None:
                raise
            primary.add_note(f'E46 receipt resource publication also failed: {secondary!r}')
    assert result['qualified'] is True and result['claims_unchanged'] is True and result['scientific_imports'] == 0
    print(json.dumps({'qualified': True, 'qualification_sha256': pin,
        'elapsed_s': result['elapsed_s'], 'scientific_imports': 0, 'claims_unchanged': True}))


if __name__ == '__main__':
    main()
