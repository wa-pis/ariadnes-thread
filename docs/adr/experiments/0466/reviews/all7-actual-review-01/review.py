"""Independently inspect saved all-seven assembly outputs using stdlib only."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import time
from typing import Any

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
A = B / 'pareto-accepted-all7-assembly-actual-01'
O = B / 'pareto-accepted-all7-actual-review-01'
R = Path('/Users/agrudin/dev/my/ariadna')
P = Path('/Users/agrudin/ariadna/e47-science-20261230/pareto-01')
SOURCE = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
checks: list[dict[str, Any]] = []


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def digest(value: object) -> str:
    return hashlib.sha256(encode(value)).hexdigest()


def need(condition: bool, label: str) -> None:
    checks.append({'label': label, 'passed': bool(condition)})
    if not condition:
        raise ValueError(label)


def read(path: Path, expected: str | None = None) -> dict[str, Any]:
    need(not any(x.is_symlink() for x in (path, *path.parents)) and path.is_file(),
         'plain absolute input: ' + str(path))
    raw = path.read_bytes()
    if expected is not None:
        need(hashlib.sha256(raw).hexdigest() == expected, 'exact input pin: ' + str(path))
    value = json.loads(raw)
    need(type(value) is dict, 'JSON mapping: ' + str(path))
    return value


def pinned(item: dict[str, Any]) -> dict[str, Any]:
    return read(Path(item['path']), item['sha256'])


def main() -> None:
    started = time.monotonic()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode, 'isolated -IB stdlib review')
    result = read(A / 'result.json', 'c483c7cc96e1c7acffc6b2366b3ea4ba7b5e2c506c7dc4eef0467915775988f3')
    plan = read(A / 'starting-plan.json', '2dd1974c1411a25ae4504123be2f8bb8f5a043c24888c2c3f4ce203ab9415233')
    seed = read(A / 'accepted-e47-seed.json', '09af9f536219b1c59022bbc31448131b3e9d2fd01a12d7cfbdac4004d23adcf4')
    sr = read(A / 'seed-review.json', 'bec5e973d55cc3894a833f1926c612b6ab4f4ea23a6fd65d944d78283954471c')
    config = read(B / 'pareto-accepted-all7-assembly-preparation-01/inputs.actual-01.json',
                  '65b89c8d36bf59c2f531a7b2ee804510a0385718550c656333ebbaf062c858b8')
    selection = pinned(config['selection'])
    need(config['selection']['sha256'] == 'baca9ecbe9993be3b8cecd19c016c04c188a6dd3e39161e06b90d33dd7fedf4b',
         'root actual all-seven selection pin')
    parent_receipt = pinned(config['parent_check'])
    counter = pinned(config['countersign'])
    q = pinned(config['parent_qualification'])
    need(config['parent_check']['sha256'] == '0c32d7de019a5f97de7ad22f5e3c3b48b250adc9c407000b343f9f6c987992a7',
         'genuine completed parent receipt pin')
    need(config['countersign']['sha256'] == '482acd7b11c20f75cc4f14085c8eb768c8dab05c588b33ae0d1b2f2f8f75c879',
         'genuine independent countersign pin')
    need(result['parent_check'] == config['parent_check'] and result['countersign'] == config['countersign'],
         'result binds actual parent and independent counter')
    before = pinned(parent_receipt['before'])
    after = pinned(parent_receipt['after'])
    need(before == after, 'genuine parent before equals after')
    need(before['inputs'] == q['inputs'], 'genuine parent inputs equal original Q0465')
    parent_process = pinned(parent_receipt['process'])
    need(parent_process['returncode'] == 0, 'genuine parent inner return0')
    for key in ('stdout', 'stderr', 'executable'):
        item = parent_process[key]
        need(sha(Path(item['path'])) == item['sha256'], 'parent process pinned ' + key)
    need(counter['passed'] and counter['reviewed'] and counter['independent_review'],
         'actual independent countersign passed')
    need(counter['parent_check'] == config['parent_check'] and counter['qualification'] == config['parent_qualification'],
         'counter binds exact original parent and Q')
    prefix = read(A / 'checked-prefix.json', counter['checked_prefix_sha256'])
    state = prefix['last_state']
    need(digest(state) == counter['accepted_state_sha256'] == prefix['last_state_sha256'],
         'checked accepted state digest bound by independent counter')
    need(digest(before['parent_custody']) == counter['parent_custody_sha256'],
         'independent counter binds genuine complete parent custody')
    initial = pinned(result['initial'])
    last_result = read(P / 'run/result.json')
    need(seed['center_hex'] == initial['center_hex'] == state['center_hex'] == last_result['last_center_hex'] == plan['center_hex'],
         'exact accepted center shared by seed/initial/prefix/result/plan')
    need(seed['model'] == initial['model'] == state['model'], 'exact accepted invalidated model carried unchanged')
    need(seed['radius_hex'] == initial['radius_hex'] == state['radius_hex'] == plan['radius_hex'] == (1.5).hex(),
         'accepted global radius1.5 unchanged')
    model = initial['model']
    need(model['kind'] == 'coordinate-invalidated' and model['admitted'] is False
         and model['validation_required'] is True and model['physical_rank'] is None,
         'current model invalidated/unadmitted/validation-required/rank unknown')
    need(digest(initial) == plan['state_sha256'] and digest(model) == plan['model_sha256'],
         'plan binds actual initial state and model bytes')
    need(digest(seed['profile_anchor']) == plan['accepted_profile_sha256'],
         'plan binds accepted profile anchor')
    need(seed['provenance']['parent_check'] == config['parent_check']
         and seed['provenance']['independent_saved_countersign'] == config['countersign'],
         'seed provenance actual cold and counter')
    for role, ref in (('T2', 'case-00000000'), ('T3', 'case-00000001')):
        observation = pinned(seed['provenance']['observation_inputs'][role])
        row = seed['baseline'] if role == 'T2' else seed['t3']
        need(seed['provenance']['observation_inputs'][role]['path'] == str(P / 'run/observations' / ref / 'observation.json'),
             'original accepted observation path ' + role)
        need(row['residual'] == observation['residual'] and row['cutoff_reserve_kg'] == observation['cutoff_reserve_kg'],
             'exact accepted residual/reserve ' + role)
    need(sr['seed_sha256'] == sha(A / 'accepted-e47-seed.json') and sr['center_hex'] == initial['center_hex'],
         'actual seed review binds seed and center')
    need(sr['parent_check_sha256'] == config['parent_check']['sha256']
         and sr['parent_prefix_sha256'] == counter['checked_prefix_sha256'], 'seed review parent/prefix bindings')
    need(sr['old_authority_reused'] is False and sr['cross_context_forward_reuse'] is False
         and sr['native_dispatch_authorized'] is False, 'no old authority/cache/native dispatch in seed review')
    inputs_before = read(A / 'inputs-before.json')
    inputs_after = read(A / 'inputs-after.json')
    sources_before = read(A / 'canonical-source-before.json')
    sources_after = read(A / 'canonical-source-after.json')
    current_sources = {str(p.relative_to(R)): sha(p) for p in sorted((R / 'src/space_nav').rglob('*.py'))}
    need(inputs_before == inputs_after, 'assembly saved source/runtime before equals after')
    need(sources_before == sources_after == inputs_before['sources'] == current_sources == q['inputs']['sources'],
         'all current184 source files match before/after/original Q')
    need(len(current_sources) == 184 and digest(current_sources) == SOURCE, 'exact source184 digest')
    expected_runtime = inputs_before['runtime']
    packages = {}
    for name, item in expected_runtime['packages'].items():
        build = item['build']
        need(Path(build).name == build, 'safe runtime build ' + name)
        path = Path(sys.prefix) / 'conda-meta' / (build + '.json')
        packages[name] = {'build': build, 'sha256': sha(path)}
    runtime = {'id': f'CPython {platform.python_version()} ({sys.platform}; {platform.machine()})',
               'packages': packages, 'python_sha256': sha(Path(sys.executable))}
    need(runtime == expected_runtime == q['inputs']['runtime'] == seed['base']['manifest']['runtime'],
         'current interpreter and six exact Conda metadata records equal assembly/Q/parent')
    need(digest(runtime) == result['runtime_sha256'] == sr['new_runtime_sha256'], 'runtime digest981ee6 bound')
    need(selection['axes'] == result['selected_axes'] == plan['axes'] == list(range(7)), 'explicit all-seven selected scope')
    need(plan['purpose'] == 'model-validation' and plan['refusal'] is None and plan['admitted'] is True,
         'admitted model-validation plan, no coverage-refusal relabel')
    need(plan['rationale'] == selection['rationale'] and plan['cheaper_scope_inadequacy'] == selection['cheaper_scope_inadequacy'],
         'actual root rationale and cheaper-scope inadequacy unchanged')
    need(plan['widths'] == [0.25, 0.125] and plan['scope'] is None
         and plan['scoped_local_radius_cap_normalized'] is None
         and plan['global_radius_unchanged'] is True and plan['physical_rank'] is None,
         'two widths/all-seven/no scoped local cap/global radius/rank boundaries')
    need(len(plan['probes']) == 29 and plan['probes'][0]['name'] == 'baseline'
         and plan['new_observations'] == 28, 'baseline plus28 signed two-width rows')
    expected_names = {f'd{axis}-{index}-{sign}' for axis in range(7) for index in range(2) for sign in ('plus', 'minus')}
    need({x['name'] for x in plan['probes'][1:]} == expected_names, 'complete unique signed stencil names')
    for probe in plan['probes']:
        raw = probe['controls_hex']
        offset = [float.fromhex(x) for x in probe['offset_hex']]
        represented = [float.fromhex(x) for x in probe['represented_offset_hex']]
        need(len(raw) == len(offset) == len(represented) == 7 and all(math.isfinite(x) for x in offset + represented),
             'finite seven-coordinate probe: ' + probe['name'])
        if probe['name'] == 'baseline':
            need(raw == initial['center_hex'] and not any(offset) and not any(represented), 'exact zero baseline row')
        else:
            axis_word, width_word, sign = probe['name'].split('-')
            axis, width_index = int(axis_word[1:]), int(width_word)
            requested = plan['widths'][width_index] * (1 if sign == 'plus' else -1)
            need(offset[axis] == requested and all(x == 0 for j, x in enumerate(offset) if j != axis),
                 'exact requested signed axis/width: ' + probe['name'])
            need(raw[axis] != initial['center_hex'][axis] and all(x == initial['center_hex'][j] for j, x in enumerate(raw) if j != axis),
                 'only named raw coordinate changed: ' + probe['name'])
            need(all(x == 0 for j, x in enumerate(represented) if j != axis), 'represented complement zero: ' + probe['name'])
        need(probe['margins']['feasible'] is True, 'saved domain margin feasible: ' + probe['name'])
    families = Counter(tuple(row['controls_hex'][j] for j in (0, 1, 2, 5)) for row in plan['probes'][1:])
    need(len(families) == 17 and sorted(families.values()) == [1] * 16 + [12], 'actual forward-context17 family grouping')
    forward_arcs = seed['baseline']['native_audit']['attempted_arcs']
    need(forward_arcs == 4398 and plan['cost']['forward_families_fresh_alias_episode'] == 17
         and plan['cost']['reverse_arrival_arcs'] == 28, 'physical segment4398 and plan family/reverse counts')
    total = len(families) * forward_arcs + 28
    need(total == result['conditional_cost']['complete_row_arc_total'] == 74794,
         'independent rational cost17*4398+28=74794')
    need(plan['cost']['count_is_conditional_on_complete_rows'] is True
         and plan['restrictions']['no_cross_context_forward_reuse'] is True,
         'conditional cost and no cross-context cache authority')
    command = read(B / 'ci758-root-admission-01/all7-seed-assembly-01.process.json')
    need(command['raw_wait_status'] == command['returncode'] == 0, 'actual outer raw0/return0 assembly')
    for suffix in ('stdout', 'stderr'):
        path = B / ('ci758-root-admission-01/all7-seed-assembly-01.' + suffix)
        need(sha(path) == command[suffix + '_sha256'], 'actual outer ' + suffix + ' pin')
    need((B / 'ci758-root-admission-01/all7-seed-assembly-01.stderr').stat().st_size == 0, 'actual empty assembly stderr')
    driver = read(A / 'driver.json')
    need(sha(Path(driver['path'])) == driver['sha256'], 'executed assembly driver exact pin')
    need(command['argv'][2] == driver['path'] and command['argv'][-1] == sha(B / 'pareto-accepted-all7-assembly-preparation-01/inputs.actual-01.json'),
         'raw actual argv binds driver and actual operands')
    for key in ('native_dispatches', 'optimizer_calls', 'claims', 'canonical_writes'):
        need(result[key] == 0, 'saved assembly zero ' + key)
    need(result['scientific_imports'] == result['forbidden_import_attempts'] == [], 'saved assembly no scientific imports/attempts')
    for key in ('qualified', 'retained_execution_authorized', 'new_qualification_is_authority', 'qualification_authority', 'physical_validation', 'static_admitted'):
        need(result[key] is False, 'no readiness/authority promoted: ' + key)
    need(not (A / 'readonly').exists() and result['prior_native_cache_authority_reused'] is False,
         'read-only store created no output/native cache authority')
    need(not (R / 'docs/adr/experiments/0466').exists() and not (R / 'docs/adr/experiments/0466-qualification.json').exists(),
         'canonical0466 and newQ remain absent')
    git_head = subprocess.check_output(['git', '--no-optional-locks', '-C', str(R), 'rev-parse', 'HEAD']).decode().strip()
    git_status = subprocess.check_output(['git', '--no-optional-locks', '-C', str(R), 'status', '--porcelain=v1', '-z'])
    (O / 'git-status.porcelain-z').write_bytes(git_status)
    need(git_head == '6f523137e440defc64d8fa38eab77f4c5bedfa34' and not git_status,
         'current published6f checkout clean before future derived-Q candidate')
    report = {
        'schema': 'ariadna-e47-all7-actual-saved-output-independent-review-v1',
        'passed': True, 'checks': len(checks), 'actual_assembly_result_sha256': sha(A / 'result.json'),
        'starting_plan_sha256': sha(A / 'starting-plan.json'), 'seed_sha256': sha(A / 'accepted-e47-seed.json'),
        'seed_review_sha256': sha(A / 'seed-review.json'), 'source184_sha256': SOURCE,
        'current_runtime_sha256': digest(runtime), 'parent_receipt': config['parent_check'],
        'independent_countersign': config['countersign'], 'root_selection': config['selection'],
        'initial_state_sha256': digest(initial), 'accepted_center_hex': initial['center_hex'],
        'model_kind': model['kind'], 'model_admitted': False, 'validation_required': True,
        'axes': plan['axes'], 'widths': plan['widths'], 'global_radius': 1.5, 'scoped_local_cap': None,
        'new_observations': 28, 'forward_families': 17, 'forward_arcs_per_family': 4398,
        'reverse_arcs': 28, 'conditional_total_new_arcs': total,
        'within_episode_forward_dependency_reuses': 11 * 4398,
        'native_cache_authority_transferred': False,
        'actual_outer_assembly': {k: command[k] for k in ('raw_wait_status', 'returncode', 'elapsed_s', 'cpu_s_host_recorder', 'maxrss_bytes_host_recorder')},
        'assembly_internal_resource_scope': {k: result[k] for k in ('elapsed_s', 'cpu_s', 'maximum_resident_set_size_bytes')},
        'current_head': git_head, 'current_clean_status_bytes': len(git_status),
        'authority': 'Saved-output review only. No derivedQ/launch/claim authority is issued; root producer must genuinely rebuild initial action and admit its actual candidate.',
        'limits': ['No expensive maintained parent reconstruction or scientific/native/optimizer/test execution was repeated.',
                   'No fresh OS process/service absence probe or claim-namespace scan; zero dispatch/claim statements are checked against saved actual result and inspected driver read-only-store path.',
                   'Probe feasibility is authenticated saved-plan feasibility, not measured new derivatives. Cost assumes complete rows and is not elapsed-time prediction.',
                   'All-seven selected scope does not establish rank, model adequacy, physical accuracy, seam/orbit/unreset closure or campaign completion.',
                   'External candidate is prepared on clean published6f/map1771 before canonical result/doc retention; final documentation-only closure/publication remains separately checked.'],
        'canonical_writes': 0, 'new_qualification_or_scientific_execution': False,
        'review_elapsed_s': time.monotonic() - started,
    }
    (O / 'checks.json').write_bytes(encode(checks))
    (O / 'report.json').write_bytes(encode(report))
    print(json.dumps({k: report[k] for k in ('passed', 'checks', 'source184_sha256', 'current_runtime_sha256', 'conditional_total_new_arcs', 'review_elapsed_s')}, sort_keys=True))


if __name__ == '__main__':
    main()
