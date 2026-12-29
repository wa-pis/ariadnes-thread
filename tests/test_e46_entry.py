"""Actual isolated E46 entry qualification; only evaluator/data are injected."""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import json
from pathlib import Path
import platform
import subprocess
import sys
from typing import Any

import pytest

from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e41 import continuation_entry as entry
from ignition_ci_admission import installed_ignition_refusal, static_ignition_operands
from checkpoint_ci_admission import exception_line
from ignition_entry_data import put
from immutable_test_template import copy_template
from test_native_ignition_entry import IgnitionBoundary

REPO = Path(__file__).resolve().parents[1]


def cold_wrapper(path: Path, *, artificial: bool = False) -> None:
    """Use actual module main, with no preloaded scientific module substitutes."""
    injection = (f"sys.path.insert(0,{str(REPO/'tests')!r})\n"
        "from test_e46_entry import ContinuationBoundary\n"
        "boundary=ContinuationBoundary(Path(sys.argv[3]),Path(sys.argv[2]),sys.argv[1])\n"
        "from space_nav.research_e41 import continuation_recovery as recovery\n"
        "recovery.mark_consumed(boundary.recovery_parent(Path(sys.argv[3])),"
        "Path(sys.argv[3])/'fixture.json',registry=boundary.recovery_registry(Path(sys.argv[3])))\n"
        ) if artificial else "boundary=None\n"
    path.write_text("import sys\nfrom pathlib import Path\nfrom importlib.abc import MetaPathFinder\n"
        "blocked={'tudatpy','spiceypy','scipy'}\n"
        "if sys.argv[1]!='run': blocked.add('numpy')\n"
        "class ForbidScience(MetaPathFinder):\n"
        " def find_spec(self,fullname,path=None,target=None):\n"
        "  if fullname.split('.')[0] in blocked:\n"
        "   raise AssertionError('cold E46 imported forbidden runtime: '+fullname)\n"
        "sys.meta_path.insert(0,ForbidScience())\n"+injection+
        "from space_nav.research_e41.continuation_entry import main\ntry:\n main(boundary=boundary)\nfinally:\n"
        " assert not any(k.split('.')[0] in blocked for k in sys.modules)\n"
        " print('native-imports:0' if sys.argv[1]=='run' else 'science-imports:0',flush=True)\n")


def invoke(wrapper: Path, mode: str, output: Path, repo: Path, *args: str,
           isolated: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run([sys.executable, '-IB' if isolated else '-B', str(wrapper), mode,
        str(output), str(repo), *args], stdin=subprocess.DEVNULL, capture_output=True, check=False)


@pytest.mark.parametrize('mode', ['saved', 'inventory'])
def test_current_production_entry_is_isolated_positive_or_exact_foreign_prefix_refusal(
        tmp_path: Path, mode: str) -> None:
    """Pinned native inputs admit; old source authority rejects prospective E47."""
    wrapper, output = tmp_path/'cold.py', tmp_path/'output.json'
    cold_wrapper(wrapper)
    process = invoke(wrapper, mode, output, REPO)
    assert process.stdout == b'science-imports:0\n'
    _, installed = static_ignition_operands(REPO)
    refusal = installed_ignition_refusal(Path(sys.prefix), installed)
    if sys.platform == 'darwin' and platform.machine() == 'arm64':
        assert refusal is None, 'the pinned Mac must retain actual E46 admission'
    if refusal is not None:
        assert process.returncode != 0
        assert process.stderr.decode().splitlines()[-1] == exception_line(refusal)
        assert not output.exists()
        assert {p.name for p in tmp_path.iterdir()} == {'cold.py'}
        return
    if (REPO/'src/space_nav/research_e47/native_entry.py').is_file():
        assert process.returncode != 0
        assert process.stderr.decode().splitlines()[-1] == 'ValueError: E37: E46 undeclared executable change'
        assert not output.exists()
        return
    assert process.returncode == 0, process.stderr.decode()
    result = read(output)
    if mode == 'saved':
        assert result['execution_authority'] is False
        assert result['plan']['trial'] == result['trial']
        assert len(result['center_hex']) == 7
        assert result['baseline_sha256'] == entry.BASELINE_SHA256
        assert len(result['plan']['segments']) == 4398
    else:
        assert result['baseline_sha256'] == entry.BASELINE_SHA256
        assert result['model_retention_sha256'] == entry.continuation_model.RETENTION_SHA256
        assert result['source_compatibility']['review_required'] is True
        assert set(result['source_compatibility']['changed_from_E45']) <= entry._ALLOWED
        assert result['source_compatibility']['new']
        assert result['collector_source_sha256']
        assert result['dynamic_collector_source_sha256']
        assert 'execution_authority' not in result


@pytest.mark.parametrize('damage', ['not-isolated', 'inside-checkout', 'symlink'])
def test_actual_entry_refuses_unsafe_invocation_before_saved_data(tmp_path: Path, damage: str) -> None:
    wrapper, output = tmp_path/'cold.py', tmp_path/'output.json'
    cold_wrapper(wrapper)
    repo = tmp_path/'repo'
    repo.mkdir()
    if damage == 'inside-checkout':
        output = repo/'output.json'
    elif damage == 'symlink':
        output.symlink_to(tmp_path/'missing-output')
    process = invoke(wrapper, 'saved', output, repo, isolated=damage != 'not-isolated')
    assert process.returncode == 2
    assert process.stdout == b'science-imports:0\n'
    assert 'requires isolated Python and output outside the checkout' in process.stderr.decode()
    assert not (tmp_path/'missing-output').exists()
    assert not (repo/'output.json').exists()


@pytest.fixture
def compatibility_operands(tmp_path: Path) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    import shutil

    destination = tmp_path/entry.PRIOR_Q
    destination.parent.mkdir(parents=True)
    shutil.copyfile(REPO/entry.PRIOR_Q, destination)
    sources = deepcopy(read(destination)['inputs']['sources'])
    sources['src/space_nav/research_e41/continuation_entry.py'] = 'a'*64
    changed = sorted(entry._ALLOWED)[0]
    sources[changed] = 'b'*64
    bundle = {'prior_E44_qualification': {'inputs': {'sources': {'historical': 'c'*64}}},
              'original_base': {'manifest': {'sources': {'original': 'd'*64}}}}
    return tmp_path, sources, bundle


def test_source_review_describes_declared_delta_without_minting_authority(
        compatibility_operands: tuple[Path, dict[str, Any], dict[str, Any]]) -> None:
    repo, sources, bundle = compatibility_operands
    result = entry.compatibility(repo, sources, bundle)
    assert result['review_required'] is True and 'reviewed' not in result
    assert set(result['changed_from_E45']) == {sorted(entry._ALLOWED)[0]}
    assert result['new'] == {'src/space_nav/research_e41/continuation_entry.py': 'a'*64}


@pytest.mark.parametrize('damage', ['remove-old', 'change-science', 'unrelated-new', 'invalid-pin', 'prior-bytes'])
def test_undeclared_source_delta_cannot_be_qualified(
        compatibility_operands: tuple[Path, dict[str, Any], dict[str, Any]], damage: str) -> None:
    repo, sources, bundle = compatibility_operands
    if damage == 'remove-old':
        sources.pop('src/space_nav/trajectory.py')
    elif damage == 'change-science':
        sources['src/space_nav/trajectory.py'] = '0'*64
    elif damage == 'unrelated-new':
        sources['src/space_nav/unreviewed_backend.py'] = '0'*64
    elif damage == 'invalid-pin':
        sources['src/space_nav/research_e41/continuation_entry.py'] = 'not-a-pin'
    else:
        with (repo/entry.PRIOR_Q).open('ab') as stream:
            stream.write(b'\n')
    with pytest.raises(ValueError, match='E46 (removes historical|undeclared executable|prior qualified source)'):
        entry.compatibility(repo, sources, bundle)


@pytest.mark.parametrize('damage', ['unreviewed', 'gate-change', 'hidden-surrogate', 'noncanonical', 'wrong-compatibility'])
def test_source_review_requires_exact_canonical_explicit_review(tmp_path: Path, damage: str) -> None:
    expected = {'changed_from_E45': {'declared': {'old': 'a'*64, 'new': 'b'*64}}}
    review = {'schema': 'ariadna-e46-source-api-review-v1', 'compatibility': expected,
        'reviewed': True, 'passed': True, 'physical_helpers_settings_and_gates_unchanged': True,
        'surrogate_proposal_change_explicit': True}
    if damage == 'unreviewed':
        review['reviewed'] = False
    elif damage == 'gate-change':
        review['physical_helpers_settings_and_gates_unchanged'] = False
    elif damage == 'hidden-surrogate':
        review['surrogate_proposal_change_explicit'] = False
    elif damage == 'wrong-compatibility':
        review['compatibility'] = {}
    path = tmp_path/'review.json'
    path.write_bytes(encode(review)+(b'\n' if damage == 'noncanonical' else b''))
    with pytest.raises(ValueError, match='noncanonical receipt' if damage == 'noncanonical' else 'not independently reviewed'):
        entry.reviewed_sources(tmp_path, {'path': path.name, 'sha256': file_sha256(path)}, expected)

class ClosedObservations:
    """Manufactured closed H operands at the actual injectable data boundary."""

    def __init__(self, root: Path, bundle: dict[str, Any], rows: dict[str, Any], *, writable: bool) -> None:
        self.root, self.bundle, self.rows, self.writable = root, bundle, rows, writable

    def observe(self, raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        raise AssertionError('closed artificial baseline must not dispatch a new observation')

    def row(self, ref: str) -> dict[str, Any]:
        return deepcopy(self.rows[ref])

    def checked(self, ref: str, raw: list[str], role: str,
                frozen: list[str] | None = None) -> dict[str, Any]:
        assert ref == 'baseline-'+role and raw == self.bundle['center_hex']
        assert frozen == (None if role == 'T2' else self.rows['baseline-T2']['cutoff'])
        return self.row(ref)

    def profiles(self, t2: str, t3: str) -> dict[str, Any]:
        from test_e46_continuation_model import anchor
        assert (t2, t3) == ('baseline-T2', 'baseline-T3')
        return {'admitted': True, 'profile_anchor': anchor(self.row(t2))}

    def evidence(self, refs: Iterable[str]) -> dict[str, str]:
        from space_nav.research_e36.trial import digest
        return {ref: digest(self.rows[ref]) for ref in sorted(set(refs))}

    def references(self) -> set[str]:
        return set(self.rows)

    def new_pair_native_arcs(self, refs: Iterable[str]) -> int:
        assert set(refs) <= self.references()
        return 0

    def confirm(self, t2: str, t3: str) -> None:
        assert self.writable and (t2, t3) == ('baseline-T2', 'baseline-T3')
        put(self.root/'manufactured-confirmation.json', {'confirmed': True,
            'qualification_only': True, 'native_arcs': 0, 't2': t2, 't3': t3})

    def confirmation(self, t2: str, t3: str) -> dict[str, Any]:
        value = read(self.root/'manufactured-confirmation.json')
        assert value['qualification_only'] is True and value['native_arcs'] == 0
        assert (value['t2'], value['t3']) == (t2, t3)
        return value


class ContinuationBoundary(IgnitionBoundary):
    """Inject data/observation only: actual entry receipt and cold audit remain."""

    @staticmethod
    def recovery_registry(repo: Path) -> Path:
        return repo.parent / "manufactured-e46-state"

    @staticmethod
    def recovery_parent(repo: Path) -> str:
        return "c" * 64

    @staticmethod
    def baseline(repo: Path, bundle: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        from test_e46_continuation_model import row
        rows = {'baseline-'+role: row((0.0,)*6) | {'role': role, 'trial': bundle['trial']}
                for role in ('T2', 'T3')}
        return {'archive': {'process_sha256': 'e'*64}}, rows

    @staticmethod
    def observations(root: Path, bundle: dict[str, Any], base: dict[str, Any], archive: Any,
                     manifest: dict[str, Any] | None, **kwargs: Any) -> ClosedObservations:
        return ClosedObservations(root, bundle, kwargs['baseline_rows'], writable=manifest is not None)


def copy_retained_initializer(repo: Path) -> list[str]:
    """Copy only the immutable authenticated operands needed by saved_initial."""
    import shutil
    prefix = 'docs/adr/experiments/0445/'
    names = ['retention.json', 'campaign/nodes/node-00000000/node.json',
        'campaign/nodes/node-00000001/node.json',
        'campaign/nodes/node-00000000/attempts/attempt-00000000/gate.json',
        'campaign/nodes/node-00000001/plan.json']
    for index in (0, 1):
        node = read(REPO/prefix/f'campaign/nodes/node-{index:08d}/node.json')
        names.append(f"campaign/observations/{node['t2']}/observation.json")
    names.extend(f'campaign/observations/case-{index:08d}/observation.json' for index in range(32, 39))
    for name in names:
        destination = repo/prefix/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO/prefix/name, destination)
    return [prefix+name for name in names]


def historical_source_scope(repo: Path, data: dict[str, Any]) -> list[str]:
    """Project only the synthetic E46 fixture onto its historical source scope."""
    import shutil

    prefix = 'src/space_nav/research_e47/'
    removed = sorted(name for name in data['source_paths'] if name.startswith(prefix))
    assert removed
    data['source_paths'] = [name for name in data['source_paths'] if not name.startswith(prefix)]
    bundle = data['bundle']
    previous = bundle['prior_E44_qualification']['inputs']['sources']
    bundle['prior_E44_qualification']['inputs']['sources'] = {
        name: pin for name, pin in previous.items() if not name.startswith(prefix)}
    base = bundle['original_base']
    base['manifest']['sources'] = {name: pin for name, pin in base['manifest']['sources'].items()
                                 if not name.startswith(prefix)}
    base['seed']['resources']['source_sha256'] = digest(base['manifest']['sources'])
    base['seed']['resources_sha256'] = digest(base['seed']['resources'])
    base['saved']['original'] = deepcopy(base['seed'])
    shutil.rmtree(repo / prefix)
    return removed


@pytest.fixture(scope='module')
def continuation_template(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One fixed detached package plus the dynamic package share real auditors."""
    import shutil
    import time
    from space_nav.research_native_epoch.continuation_qualification import audit_dynamic_qualification
    from space_nav.research_native_epoch.ignition_qualification import audit_qualification
    from space_nav.research_native_epoch.ladder_entry import bridge
    from test_e46_inventory import artificial_dynamic_pack
    from ignition_entry_data import build_pack

    temporary = tmp_path_factory.mktemp('continuation-qualified-template')
    repo = temporary/'repo'
    copy_template(request.getfixturevalue('ignition_template'), repo)
    prior = repo/entry.PRIOR_Q
    prior.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPO/entry.PRIOR_Q, prior)
    shutil.copyfile(REPO/'tests/test_e46_inventory.py', repo/'tests/test_e46_inventory.py')
    copy_retained_initializer(repo)
    data = read(repo/'fixture.json')
    removed = historical_source_scope(repo, data)
    bundle = data['bundle']
    center = read(repo/'docs/adr/experiments/0445/campaign/nodes/node-00000001/node.json')['center_hex']
    bundle.update(center_hex=center, anchor={'controls_and_phase_hex': center,
        'epochs_tdb_s_hex': bundle['trial']['epochs']})
    put(repo/'fixture.json', data)
    boundary = ContinuationBoundary(repo, temporary/'unused', 'inventory')
    expected = entry.inventory(repo, boundary, bundle)
    authority = bridge(bundle['prior_E44_qualification']['terminal_bridge'], bundle)
    old = read(repo/'qualification.json')
    # This additional synthetic package has the historical source scope. The
    # all-current native qualification package remains immutable and distinct.
    assert set(old['inputs']['sources']) - set(expected['inputs']['sources']) == set(removed)
    assert expected['inputs']['runtime'] == old['inputs']['runtime']
    assert all(old['inputs']['sources'][name] == pin for name, pin in expected['inputs']['sources'].items())
    for key in ('archive_sha256', 'design_sha256', 'plan_sha256',
                'retained_inputs_sha256', 'installed_source_binary_sha256',
                'native_control_inputs_sha256', 'collector_source_sha256'):
        assert expected[key] == old[key]
    started, cpu = time.monotonic(), time.process_time()
    fixed_pack = build_pack(temporary/'historical-raw-controls', repo, bundle, expected, authority)
    fixed = audit_qualification(repo, fixed_pack, bundle, expected, authority)
    assert fixed['artifact_valid'] is fixed['qualified'] is True, fixed
    put(temporary/'historical-source-scope.json', {
        'schema': 'ariadna-synthetic-e46-historical-source-scope-v1',
        'historical_source_count': len(expected['inputs']['sources']),
        'current_template_source_count': len(old['inputs']['sources']), 'excluded_e47_paths': removed,
        'elapsed_s': time.monotonic()-started, 'cpu_s': time.process_time()-cpu,
        'retained_bytes': sum(path.stat().st_size for path in (temporary/'historical-raw-controls').rglob('*')
                              if path.is_file()), 'retained_mission_integrations': 0,
        'current_package_changed': False})
    dynamic_root = temporary/'dynamic'
    dynamic_root.mkdir()
    _, dynamic, _, _, _ = artificial_dynamic_pack(dynamic_root, supplied=(repo, bundle, expected, authority))
    dynamic_verdict = audit_dynamic_qualification(repo, dynamic, bundle, expected, authority)
    assert dynamic_verdict['artifact_valid'] is dynamic_verdict['qualified'] is True, dynamic_verdict
    review = {'schema': 'ariadna-e46-source-api-review-v1', 'compatibility': expected['source_compatibility'],
        'reviewed': True, 'passed': True, 'physical_helpers_settings_and_gates_unchanged': True,
        'surrogate_proposal_change_explicit': True}
    put(repo/'source-review.json', review)
    q = {'schema': entry.SCHEMA, **expected, **dict.fromkeys(entry.FLAGS, True),
        'source_review': {'path': 'source-review.json', 'sha256': file_sha256(repo/'source-review.json')},
        'terminal_bridge': old['terminal_bridge'], 'controlled_evidence': fixed_pack,
        'controlled_audit': fixed, 'dynamic_controlled_evidence': dynamic,
        'dynamic_controlled_audit': dynamic_verdict, 'retained_executed': False}
    put(repo/'qualification.json', q)
    put(repo/'committed-qualification.json', q)
    return repo


@pytest.fixture(scope='module')
def complete_entry(continuation_template: Path, tmp_path_factory: pytest.TempPathFactory
                   ) -> tuple[Path, Path, Path, Path]:
    temporary = tmp_path_factory.mktemp('continuation-complete-entry')
    repo, wrapper, root = temporary/'repo', temporary/'cold.py', temporary/'run'
    copy_template(continuation_template, repo)
    cold_wrapper(wrapper, artificial=True)
    q, pin = repo/'qualification.json', file_sha256(repo/'qualification.json')
    for mode, output, arguments in (
        ('saved', temporary/'saved.json', ()),
        ('inventory', temporary/'inventory.json', ()),
        ('preflight', temporary/'preflight.json', (str(q), pin)),
        ('run', root, (str(q), pin)),
        ('audit', root, ()),
    ):
        process = invoke(wrapper, mode, output, repo, *arguments)
        (temporary/f'{mode}.stdout').write_bytes(process.stdout)
        (temporary/f'{mode}.stderr').write_bytes(process.stderr)
        assert process.returncode == 0, f'{mode}: '+process.stderr.decode()
        assert (b'native-imports:0' if mode == 'run' else b'science-imports:0') in process.stdout
    return repo, wrapper, root, temporary


def test_actual_cold_entry_all_modes_use_complete_raw_qualification_and_independent_audit(
        complete_entry: tuple[Path, Path, Path, Path]) -> None:
    repo, _, root, temporary = complete_entry
    expected = read(temporary/'inventory.json')
    q = read(repo/'qualification.json')
    assert q['inputs'] == expected['inputs']
    assert not any(name.startswith('src/space_nav/research_e47/') for name in q['inputs']['sources'])
    assert not (repo/'src/space_nav/research_e47').exists()
    assert q['controlled_audit']['controller_arcs'] == 8796
    assert q['dynamic_controlled_audit']['controller_arcs'] == 50
    assert q['dynamic_controlled_audit']['primitive_controls'] == 4
    assert read(temporary/'saved.json')['execution_authority'] is False
    assert read(temporary/'preflight.json')['attempted_arcs'] == 0
    process, result, audit = (read(path) for path in (root/'process.json', root/'result.json', temporary/'run-audit.json'))
    assert process['status'] == 'returned' and process['ephemeris_query_count'] is None
    assert process['retained_bytes'] > 0 and process['elapsed_s'] >= 0.0 and process['cpu_s'] >= 0.0
    assert result['outcome'] == audit['outcome'] == 'numerical-orbit-closed'
    assert result['accepted_steps'] == 0
    assert result['physical_validation'] is audit['physical_validation'] is False
    assert audit['artifact_valid'] is True
    assert not (root/'solver').exists() and not (root/'observations').exists()
    assert len(list((root/'events').iterdir())) == 1
    assert read(root/'initial.json')['model']['physical_rank'] is None


def test_actual_cold_inspect_and_nonclaiming_check_preserve_consumed_audit(
        complete_entry: tuple[Path, Path, Path, Path]) -> None:
    repo, wrapper, root, _ = complete_entry
    registry = ContinuationBoundary.recovery_registry(repo)
    before = {path.name: path.read_bytes() for path in (registry/'claims').iterdir()}
    for mode in ('inspect', 'check'):
        process = invoke(wrapper, mode, root, repo)
        assert process.returncode == 0, process.stderr.decode()
        assert process.stdout.endswith(b'science-imports:0\n')
        raw = process.stdout.removesuffix(b'science-imports:0\n')
        if mode == 'check':
            diagnostic, separator, raw = raw.partition(b'\n')
            assert separator == b'\n' and diagnostic.startswith(b'cold-entry-pid:')
            pid = diagnostic.removeprefix(b'cold-entry-pid:')
            assert pid.isdigit() and int(pid) > 0
        value = json.loads(raw)
        if mode == 'inspect':
            assert value['scientifically_verified'] is False
            assert value['committed_events'] == 1
        else:
            assert value['artifact_valid'] is True
            assert value['outcome'] == 'numerical-orbit-closed'
    assert {path.name: path.read_bytes() for path in (registry/'claims').iterdir()} == before


@pytest.mark.parametrize('damage', ['dirty', 'unpushed', 'branch', 'uncommitted', 'wrong-digest', *entry.FLAGS])
def test_actual_cold_preflight_rejects_git_or_incomplete_qualification_before_preparation(
        continuation_template: Path, tmp_path: Path, damage: str) -> None:
    repo, wrapper, output = tmp_path/'repo', tmp_path/'cold.py', tmp_path/'preflight.json'
    copy_template(continuation_template, repo)
    cold_wrapper(wrapper, artificial=True)
    q, pin = repo/'qualification.json', file_sha256(repo/'qualification.json')
    if damage in ('dirty', 'unpushed', 'branch'):
        data = read(repo/'fixture.json')
        data[damage] = 'main' if damage == 'branch' else True
        put(repo/'fixture.json', data)
    elif damage == 'uncommitted':
        (repo/'committed-qualification.json').write_bytes(b'changed committed receipt')
    elif damage == 'wrong-digest':
        pin = '0'*64
    else:
        qualification = read(q)
        qualification[damage] = False
        put(q, qualification)
        put(repo/'committed-qualification.json', qualification)
        pin = file_sha256(q)
    process = invoke(wrapper, 'preflight', output, repo, str(q), pin)
    assert process.returncode != 0 and not output.exists()
    assert b'science-imports:0' in process.stdout and b'ignition-prepare-pid:' not in process.stdout
    expected = ('requires clean pushed dev' if damage in ('dirty', 'unpushed', 'branch') else
                'qualification not committed' if damage == 'uncommitted' else
                'qualification digest differs' if damage == 'wrong-digest' else
                'qualification incomplete or inputs changed')
    assert expected in process.stderr.decode()


@pytest.mark.parametrize('damage', ['baseline', 'retained-bytes'])
def test_actual_cold_audit_refuses_resealed_invocation_or_false_resource_claim(
        complete_entry: tuple[Path, Path, Path, Path], tmp_path: Path, damage: str) -> None:
    import shutil
    from space_nav.research_e41.storage import files

    original_repo, _, original_run, _ = complete_entry
    repo, wrapper, root = tmp_path/'repo', tmp_path/'cold.py', tmp_path/'run'
    shutil.copytree(original_repo, repo)
    shutil.copytree(original_run, root)
    cold_wrapper(wrapper, artificial=True)
    process = read(root/'process.json')
    if damage == 'baseline':
        request = read(root/'request.json')
        request['baseline_sha256'] = '0'*64
        put(root/'request.json', request)
        process['digests'] = files(root, except_names=('process.json',))
        process['retained_bytes'] = sum((root/name).stat().st_size for name in process['digests'])
    else:
        process['retained_bytes'] += 1
    put(root/'process.json', process)
    result = invoke(wrapper, 'audit', root, repo)
    assert result.returncode != 0 and not (tmp_path/'run-audit.json').exists()
    assert b'science-imports:0' in result.stdout
    expected = 'archived invocation differs' if damage == 'baseline' else 'process incomplete or evidence changed'
    assert expected in result.stderr.decode()



def test_current_proposal_source_delta_is_separate_from_frozen_e45_scope() -> None:
    from space_nav.research_native_epoch import ignition_entry

    path = "src/space_nav/research_e41/numerics.py"
    assert path in entry._ALLOWED
    assert path not in ignition_entry._ALLOWED
    assert path not in ignition_entry._CI_REPLACEMENTS


def test_current_objective_delta_still_requires_explicit_independent_review(
        compatibility_operands: tuple[Path, dict[str, Any], dict[str, Any]]) -> None:
    repo, sources, bundle = compatibility_operands
    path = "src/space_nav/research_e41/numerics.py"
    sources[path] = "e"*64
    description = entry.compatibility(repo, sources, bundle)
    assert description["changed_from_E45"][path]["new"] == "e"*64
    assert description["review_required"] is True
    with pytest.raises(ValueError, match="E46 source review descriptor differs"):
        entry.reviewed_sources(repo, None, description)
