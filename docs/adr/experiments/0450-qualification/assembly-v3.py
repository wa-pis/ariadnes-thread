"""UNEXECUTED v3 preparation; prior full attempts remain failed. Require BOTH full-fourth lanes PASS.

Uses only stdlib to assemble an external candidate, then validates it in a fresh
isolated process through the actual maintained receipt with science forbidden.
Never writes the checkout, authorizes a run, consumes a claim, or archives files.

After BOTH PASS:
  /opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB \
      /private/tmp/e44-final-qualification-assembly-v3.py
Root must separately review/package evidence, publish the identical candidate in
repo, commit/push, and use maintained clean-pushed authorization/preflight.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = Path('/Users/agrudin/dev/my/ariadna')
ROOT = Path('/private/tmp/ariadna-e44-qualification-3lwlwd_k')
FULL = ROOT / 'full-fourth'
FIXTURE = ROOT / 'controlled-fourth-tmp/test_frozen_checkpoint_clock_a0'
PYTHON = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python'
FLAGS = ('portable_passed', 'live_passed', 'armed_cold_passed',
         'static_domain_passed', 'origin_reuse_passed', 'controlled_ladder_passed')
INVENTORY_KEYS = {'inputs', 'archive_sha256', 'design_sha256', 'plan_sha256',
                  'retained_inputs_sha256', 'installed_source_binary_sha256',
                  'native_control_inputs_sha256', 'native_control_installed_sha256'}
PRE_FULL_NONRUNTIME_DELTA = {'CURRENT_STATE.md', 'docs/adr/0450-design-exact-hour-checkpoint-coast.md',
    'tests/test_native_terminal_workflow.py', 'tests/test_research_affine_closure_cli.py'}
REVIEWED_TEST_CORRECTIONS = {
    'tests/test_native_terminal_workflow.py': (
        'b6c2885ea3aa3faa1c6eedcd596843c82eb89500ed892596dc4044e17ddce288',
        '620ace4ea1015f564cb0bc416b8492ccf5339fa7891f97a73eb7cb5bca2a13e2'),
    'tests/test_research_affine_closure_cli.py': (
        '81526975d7464bfd24853cdbe46e2815ae6dd915ec131dffdb251c10ec1ec3d3',
        'd3609d7465ed94e60434a745bd49b9fff8461984cbc6070aa9a993b0362d7bc7'),
}
PINNED = {
    ROOT / 'cold-fourth.py': '69ca92a716db5d9480034826140ff06566525ee6dbdd0c85d67d158d160be000',
    ROOT / 'controlled-fourth.py': '9d5a24a0443ac9b2dc751e1ba129fcd154c717e50bf995e35112f26a9580df73',
    ROOT / 'controlled-fourth-cold-audit.json': '8aa7c56db0ec53305b49fde1caafcec956af16999a2d89d2506f0b0e3cd466ed',
    ROOT / 'controlled-fourth-result.json': 'ddd629dc97f2222f701b7bcceb1c1daaffdc8e07e0a301e5771406785c5538fd',
    ROOT / 'snapshot-before-native-fourth.json': '58e424494c8decc35a3f150714b9acff0391bc18384be1f8fbc5d48289de368e',
    ROOT / 'snapshot-after-native-fourth.json': '58e424494c8decc35a3f150714b9acff0391bc18384be1f8fbc5d48289de368e',
    FULL / 'snapshot-before-portable.json': '89a86803c0e29baeea362e07e5a4d458d41f9569d79f9e5905f77c3e99ee8261',
    FULL / 'frozen-suites.py': 'd441ee66fd371f7fc6d3c93b9c585f04852a8d0ac33bd6848fdbf9eb2ff89abb',
    REPO / 'docs/adr/experiments/0448-native-terminal-qualification.json':
        '8661907e2be42a7f32758950031bdb632f001299f07af66accc7d66a534712f4',
}
VERIFY = r'''
import builtins,hashlib,json,sys
from pathlib import Path
original=builtins.__import__
forbidden={'tudatpy','numpy','scipy','spiceypy'}
def guard(name,*args,**kwargs):
    if name.split('.')[0] in forbidden:raise AssertionError('forbidden scientific import: '+name)
    return original(name,*args,**kwargs)
builtins.__import__=guard
from space_nav.research_native_epoch import ladder_entry,ladder_workflow
repo,path,pin=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
boundary=ladder_workflow.NativeBoundary()
bundle=boundary.saved(repo)
expected=ladder_entry.inventory(repo,boundary,bundle)
value,authority=ladder_entry.receipt(path.read_bytes(),pin,expected,bundle)
ladder_entry.compatibility(value['inputs']['sources'],bundle)
assert not any(k.split('.')[0] in forbidden for k in sys.modules)
print(json.dumps({'receipt_valid':True,'qualification_sha256':pin,
    'sources':len(expected['inputs']['sources']),
    'terminal_bridge_sha256':authority['canonical_record_sha256'],
    'scientific_imports':False,'native_dispatch':False,
    'authorization_checked':False},sort_keys=True,indent=2))
'''


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def encoded(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def read(path: Path) -> dict:
    need(path.is_file() and not path.is_symlink(), f'missing/unsafe artifact: {path}')
    value = json.loads(path.read_bytes())
    need(type(value) is dict, f'not a JSON object: {path}')
    return value


def sha(path: Path) -> str:
    need(path.is_file() and not path.is_symlink(), f'missing/unsafe artifact: {path}')
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('/private/tmp/e44-final-qualification-v3.json'))
    args = parser.parse_args()
    need(sys.flags.isolated and sys.version_info[:3] == (3, 12, 14), 'requires pinned isolated CPython')
    output = args.output.resolve()
    need(not output.is_relative_to(REPO) and not output.exists() and output.parent.is_dir(),
         'candidate must be a new path outside the checkout')

    # First gate: no files are written and no maintained module is imported until BOTH full PASS.
    complete = read(FULL / 'full-complete.json')
    need(complete.get('complete') is True and complete.get('checkout_identical') is True
         and complete.get('retained_mission_dispatch') is False, 'both frozen full lanes not complete')
    baseline = read(FULL / 'snapshot-before-portable.json')
    need(type(complete['nonignored_files']) is int
         and complete['nonignored_files'] == len(baseline['files']), 'full frozen file count differs')
    lane_results = {}
    for lane, arguments in (('portable', ['--offline']), ('live', ['-m', 'live'])):
        result, started = read(FULL / f'{lane}-result.json'), read(FULL / f'{lane}-started.json')
        command = [PYTHON, '-IB', '-m', 'pytest', '-q', '-ra', '-p', 'no:cacheprovider',
                   *arguments, '--basetemp', str(FULL / f'{lane}-tmp')]
        need(type(result['exit_code']) is int and result['exit_code'] == 0
             and result['interruption'] is None and result['checkout_identical'] is True
             and result['nonignored_files'] == len(baseline['files'])
             and result['command'] == started['command'] == command, f'{lane} lacks exact full PASS')
        need(encoded(read(FULL / f'snapshot-after-{lane}.json')) == encoded(baseline),
             f'{lane} snapshot differs')
        need(b' passed' in (FULL / f'{lane}.stdout').read_bytes(), f'{lane} missing pytest PASS summary')
        lane_results[lane] = result
    need(encoded(read(FULL / 'snapshot-final.json')) == encoded(baseline), 'final freeze differs')
    for path, pin in PINNED.items():
        need(sha(path) == pin, f'fixed preparation input changed: {path}')

    before, after = read(ROOT / 'snapshot-before-native-fourth.json'), read(ROOT / 'snapshot-after-native-fourth.json')
    need(encoded(before) == encoded(after), 'FOURTH checkout changed during qualification')
    need(after['head'] == baseline['head']
         and set(after['files']) == set(baseline['files']), 'native/full HEAD or path set differs')
    changed = {p for p in after['files'] if after['files'][p] != baseline['files'][p]}
    need(changed == PRE_FULL_NONRUNTIME_DELTA, f'unreviewed pre-full change: {changed}')
    # Deliberate test-only edits precede the full freeze. Every full-lane status
    # remains exactly its own baseline; do not pretend the older native status
    # already included these two edits or permit any unrelated status change.
    older_status = after['status']
    reviewed_status = baseline['status']
    for test_file, (old_pin, reviewed_pin) in REVIEWED_TEST_CORRECTIONS.items():
        need(after['files'][test_file] == old_pin
             and baseline['files'][test_file] == reviewed_pin,
             f'reviewed historical/current test correction differs: {test_file}')
        line = ' M ' + test_file + '\n'
        need(line not in older_status and reviewed_status.count(line) == 1,
             f'reviewed test status addition differs: {test_file}')
        reviewed_status = reviewed_status.replace(line, '')
    need(reviewed_status == older_status, 'unreviewed pre-full Git status delta')
    native = read(ROOT / 'controlled-fourth-result.json')
    need(type(native['exit_code']) is int and native['exit_code'] == 0
         and native['interruption'] is None and native['checkout_identical'] is True
         and native['retained_mission_dispatch'] is False, 'FOURTH did not qualify unchanged')
    cold = read(ROOT / 'controlled-fourth-cold-audit.json')
    need(cold['artifact_valid'] is True and cold['controlled_ladder_qualified'] is True
         and cold['first_error'] is None and cold['scientific_imports'] is False
         and cold['retained_mission_dispatch'] is False, 'FOURTH cold audit not valid')
    inventory = cold['inventory']
    need(set(inventory) == INVENTORY_KEYS, 'unexpected inventory shape')
    for relative, pin in baseline['files'].items():
        if relative.startswith(('src/', 'tests/')) or relative in {'moon_to_mars.py','environment.yml','pyproject.toml'}:
            need(sha(REPO / relative) == pin, f'tested runtime/test/config bytes changed: {relative}')
    for relative, pin in inventory['inputs']['sources'].items():
        need(baseline['files'].get(relative) == pin and sha(REPO / relative) == pin,
             f'FOURTH/full/current runtime pin differs: {relative}')
    need(cold['collector_sha256'] == baseline['files']['tests/test_research_checkpoint_native.py'],
         'FOURTH collector is not the fully tested collector')

    raw_paths = {'native_controls': FIXTURE / 'clock-controls/native-controls.json',
                 'controlled_ladder': FIXTURE / 'actual-controller/controlled-ladder.json'}
    raw = {}
    for key, path in raw_paths.items():
        need(sha(path) == cold['input_sha256'][key], f'FOURTH raw evidence changed: {key}')
        raw[key] = read(path)
        need(encoded(raw[key]['source_sha256']) == encoded(inventory['inputs']['sources']),
             f'FOURTH raw source authority differs: {key}')
    controls_audit = cold['native_controls_audit']
    need(controls_audit['artifact_valid'] is True and controls_audit['qualified'] is True
         and controls_audit['capture_complete'] is True and controls_audit['first_error'] is None,
         'native controls not complete/qualified')
    actual_process = read(FIXTURE / 'actual-controller/process.json')
    need(type(actual_process['attempted_native_arcs']) is int
         and actual_process['attempted_native_arcs'] == actual_process['returned_native_arcs'] == 50
         and actual_process['first_error'] is None and actual_process['dependency_capture_errors'] == [],
         'controlled process incomplete')
    need(read(FIXTURE / 'clock-controls/process.json')['first_error'] is None, 'clock control process failed')
    need(len(raw['controlled_ladder']['observations']) == len(raw['controlled_ladder']['native_dependencies']) == 50,
         'controlled full-size observation/dependency topology differs')
    prior = read(REPO / 'docs/adr/experiments/0448-native-terminal-qualification.json')
    value = {'schema': 'ariadna-e44-checkpoint-ladder-qualification-v1', **inventory,
             **dict.fromkeys(FLAGS, True), 'retained_executed': False,
             'terminal_bridge': prior['terminal_bridge'], 'controlled_ladder': raw['controlled_ladder'],
             'native_controls': raw['native_controls'], 'native_controls_audit': controls_audit}
    payload = encoded(value)
    pin = hashlib.sha256(payload).hexdigest()
    candidate = output.with_name(output.name + '.candidate')
    with candidate.open('xb') as stream:
        stream.write(payload)
    stdout, stderr = output.with_name(output.name + '.receipt.stdout'), output.with_name(output.name + '.receipt.stderr')
    with stdout.open('xb') as out, stderr.open('xb') as err:
        process = subprocess.run([PYTHON, '-IB', '-c', VERIFY, str(REPO), str(candidate), pin],
                                 cwd=REPO, stdin=subprocess.DEVNULL, stdout=out, stderr=err, check=False)
    need(process.returncode == 0, f'actual receipt refused candidate; preserve {candidate}, {stdout}, {stderr}')
    verification = read(stdout)
    need(verification['receipt_valid'] is True and verification['qualification_sha256'] == pin
         and verification['scientific_imports'] is False and verification['native_dispatch'] is False,
         'cold receipt verification report differs')
    # Exclusive publication only after actual receipt passes; no overwrite of evidence.
    with output.open('xb') as stream:
        stream.write(payload)
    artifacts = list(PINNED) + list(raw_paths.values()) + [
        FULL / 'full-complete.json', FULL / 'snapshot-final.json', FULL / 'snapshot-after-portable.json',
        FULL / 'snapshot-after-live.json', FULL / 'portable-result.json', FULL / 'live-result.json',
        FULL / 'portable.stdout', FULL / 'portable.stderr', FULL / 'live.stdout', FULL / 'live.stderr', stdout, stderr]
    provenance = {'qualification_path': str(output), 'qualification_sha256': pin,
                  'flags': list(FLAGS), 'inventory_keys': sorted(INVENTORY_KEYS),
                  'native_to_full_nonruntime_delta': sorted(changed),
                  'reviewed_pre_full_test_status_additions': sorted(REVIEWED_TEST_CORRECTIONS),
                  'lane_results': lane_results,
                  'actual_receipt': verification, 'artifact_sha256': {str(p):sha(p) for p in artifacts},
                  'checkout_written': False, 'authorization_checked': False, 'retained_dispatch': False}
    with output.with_name(output.name + '.assembly.json').open('xb') as stream:
        stream.write(encoded(provenance))
    print(json.dumps({'candidate': str(output), 'sha256': pin, 'actual_receipt': 'passed',
                      'authorization': 'root must publish, commit/push, then maintained preflight'}, sort_keys=True))


if __name__ == '__main__':
    main()
