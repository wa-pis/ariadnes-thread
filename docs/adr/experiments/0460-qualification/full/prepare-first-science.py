"""Prepare one concrete first E47 launch binding from the standing user grant.

No bootstrap, kickstart, native run, claim, lease or scientific import is present.
Call only after published Q, actual remote proof and actual preflight success.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib.abc import MetaPathFinder
import json
import math
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any


class ForbidScience(MetaPathFinder):
    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> None:
        if fullname.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            raise AssertionError('first launch preparation imported science: ' + fullname)


sys.meta_path.insert(0, ForbidScience())
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_e36.trial import digest
from space_nav.research_e41 import continuation_recovery as recovery
from space_nav.research_e47 import native_entry as entry, owner

REPO = Path('/Users/agrudin/dev/my/ariadna')
PYTHON = Path('/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12')
SOURCE_SHA = '5cf7123d737fd45e293f722a1b57cba6349876753cfeefbee50239e09565569e'
GRANT_SHA = '0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'
RECORDER_SHA = 'b7d274d67ff72a63fc49eaa6afb94fe29b23c892a8cbaa46e8307d0c3db1aca6'
OWNER_SHA = 'd8da57d560ea4b51dcf9e7490d5a7318b2cd87fdc151dcb89f28fca2a29a3c86'
HELPER_SHA = '4377f14cd96f3c063137270c3b67726a0cc7330125b4f038f19c5a9927cc8f15'
INPUTS = 'ariadna-e47-first-science-preparation-inputs-v1'


def unlinked(path: Path) -> None:
    assert path.is_absolute() and '..' not in path.parts
    assert not any(p.is_symlink() for p in (path, *path.parents)), str(path)


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pin(path: Path) -> dict[str, str]:
    unlinked(path)
    assert path.is_file()
    return {'path': str(path), 'sha256': sha(path)}


def pinned(item: dict[str, str]) -> Path:
    assert type(item) is dict and set(item) == {'path', 'sha256'}
    path = Path(item['path'])
    assert pin(path) == item
    return path


def read(path: Path) -> Any:
    unlinked(path)
    raw = path.read_bytes()
    value = json.loads(raw)
    assert encode(value) == raw, str(path)
    return value


def git(*args: str) -> bytes:
    value = subprocess.run(['/usr/bin/git', '-C', str(REPO), *args],
        stdin=subprocess.DEVNULL, capture_output=True, check=False,
        env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    assert value.returncode == 0, (args, value.stderr)
    return value.stdout


def process(item: dict[str, str], argv: list[str], kind: str, runtime: dict[str, Any]) -> tuple[dict[str, Any], bytes]:
    path = pinned(item)
    value = read(path)
    assert path.name == 'process.json' and value['schema'] == 'ariadna-e47-recorded-process-v1'
    assert value['argv'] == argv and value['cwd'] == str(REPO) and value['kind'] == kind
    assert type(value['returncode']) is int and value['returncode'] == value['raw_wait_status'] == 0
    assert type(value['pid']) is int and value['pid'] > 0
    assert value['forwarded_signals'] == [] and value['spawn_or_wait_error'] is None
    assert value['recorder_created_scientific_claims'] is value['recorder_changed_checkout'] is False
    stdout, stderr = pinned(value['stdout']), pinned(value['stderr'])
    assert stdout == path.parent / 'stdout' and stderr == path.parent / 'stderr'
    assert pinned(value['started']) == path.parent / 'started.json'
    assert pinned(value['request']) == path.parent / 'request.json'
    request, started = read(path.parent / 'request.json'), read(path.parent / 'started.json')
    assert request == {'schema': 'ariadna-e47-process-recording-request-v1', 'kind': kind,
        'cwd': str(REPO), 'output': str(path.parent), 'argv': argv}
    assert started['schema'] == 'ariadna-e47-recorded-process-start-v1'
    assert all(started[key] == value[key] for key in ('argv', 'cwd', 'kind'))
    assert read(pinned(started['request'])) == request
    assert pinned(started['recorder']).name == 'record-process.py'
    assert started['recorder']['sha256'] == RECORDER_SHA
    expected = {key: runtime[key] for key in ('python', 'executable', 'executable_sha256', 'system', 'release', 'machine', 'uid')}
    assert started['runtime'] == expected | {'isolated': True, 'dont_write_bytecode': True, 'optimize': 0}
    assert started['environment_overrides'] == {'PYTHONDONTWRITEBYTECODE': '1', 'GIT_OPTIONAL_LOCKS': '0'}
    assert read(path.parent / 'spawn.json') == {'pid': value['pid'], 'argv': argv}
    assert type(started['started_unix_ns']) is int and started['started_unix_ns'] > 0
    assert type(value['elapsed_s']) in (int, float) and math.isfinite(value['elapsed_s']) and value['elapsed_s'] >= 0
    return started, stdout.read_bytes()


def write(path: Path, value: Any) -> None:
    recovery.durable_write(path, value)


def main() -> None:
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
    assert sys.version_info[:3] == (3, 12, 14) and Path(sys.executable).resolve(strict=True) == PYTHON
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('inputs_sha256')
    args = parser.parse_args()
    inputs_path = pinned({'path': str(args.inputs.absolute()), 'sha256': args.inputs_sha256})
    config = read(inputs_path)
    assert set(config) == {'schema', 'qualification', 'standing_authorization', 'publication', 'preflight', 'episode', 'label', 'app_pid'}
    assert config['schema'] == INPUTS and set(config['publication']) == {'head', 'remote', 'qualification'}
    assert set(config['preflight']) == {'process', 'receipt'}
    qualification = pinned(config['qualification'])
    assert qualification == REPO / 'docs/adr/experiments/0460-qualification.json'
    grant = pinned(config['standing_authorization'])
    assert config['standing_authorization']['sha256'] == GRANT_SHA and grant.stat().st_size == 34799
    episode = Path(config['episode'])
    unlinked(episode)
    recovery.require_persistent(episode)
    assert episode.parent.is_dir() and not episode.exists() and not episode.resolve().is_relative_to(REPO)
    assert type(config['label']) is str and re.fullmatch(r'org\.ariadna\.e47\.science\.[A-Za-z0-9_.-]{1,140}', config['label'])
    assert type(config['app_pid']) is int and config['app_pid'] > 0
    runtime = owner.runtime()
    assert runtime['executable'] == str(PYTHON)
    head = git('rev-parse', 'HEAD').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}', head)
    assert git('rev-parse', '--show-toplevel') == (str(REPO) + '\n').encode()
    assert git('branch', '--show-current') == b'dev\n' and git('status', '--porcelain=v1', '--untracked-files=all') == b''
    assert git('rev-parse', 'origin/dev') == (head + '\n').encode()
    assert git('show', 'HEAD:docs/adr/experiments/0460-qualification.json') == qualification.read_bytes()
    q = read(qualification)
    assert q['schema'] == entry.SCHEMA and all(q[key] is True for key in entry.FLAGS)
    assert q['qualification_only'] is True and q['retained_executed'] is q['physical_validation'] is q['target_closure'] is False
    boundary = entry.NativeBoundary()
    inventory = entry.inventory(REPO, boundary, boundary.saved(REPO))
    assert all(q[key] == value for key, value in inventory.items())
    sources = inventory['inputs']['sources']
    assert len(sources) == 181 and digest(sources) == SOURCE_SHA
    assert sources['src/space_nav/research_e47/owner.py'] == OWNER_SHA
    assert sources['src/space_nav/research_e47/one_shot.py'] == HELPER_SHA
    assert runtime == inventory['lifecycle_runtime']
    prefix = ['/usr/bin/git', '-C', str(REPO)]
    head_started, head_stdout = process(config['publication']['head'], prefix + ['rev-parse', 'HEAD'], 'publication-read', runtime)
    remote_path = pinned(config['publication']['remote'])
    remote_argv = read(remote_path)['argv']
    assert remote_argv in (prefix + ['ls-remote', 'origin', 'refs/heads/dev'], prefix + ['ls-remote', '--heads', 'origin', 'refs/heads/dev'])
    remote_started, remote_stdout = process(config['publication']['remote'], remote_argv, 'publication-read', runtime)
    q_started, q_stdout = process(config['publication']['qualification'], prefix + ['show', 'HEAD:docs/adr/experiments/0460-qualification.json'], 'publication-read', runtime)
    assert head_stdout == (head + '\n').encode() and remote_stdout == (head + '\trefs/heads/dev\n').encode()
    assert q_stdout == qualification.read_bytes()
    preflight_path = pinned(config['preflight']['receipt'])
    recovery.require_persistent(preflight_path)
    assert not preflight_path.resolve().is_relative_to(REPO)
    preflight = read(preflight_path)
    qpin, proposal_pin = config['qualification']['sha256'], q['proposal']['sha256']
    preflight_argv = [str(PYTHON), '-IB', '-m', 'space_nav.research_e47.native_entry', 'preflight', str(preflight_path), str(REPO), str(qualification), qpin]
    flight_started, _ = process(config['preflight']['process'], preflight_argv, 'native-preflight', runtime)
    assert flight_started['started_unix_ns'] > max(s['started_unix_ns'] for s in (head_started, remote_started, q_started))
    assert preflight == {'head': head, 'qualification_sha256': qpin, 'proposal_sha256': proposal_pin,
        'attempted_arcs': 0, 'lifecycle_qualified': True, 'runtime_owner_required_before_run': True,
        'proposal_admitted': True, 'retained_execution_authorized': False}
    proof = owner.qualification(REPO, q['lifecycle_proof'], sources)
    helper = owner.pin(REPO, proof['helper_descriptor'])
    assert helper == REPO / 'src/space_nav/research_e47/one_shot.py' and sha(helper) == HELPER_SHA
    app = owner.identity(config['app_pid'])
    assert app['executable'] == proof['scope']['interactive_app_identity']['executable']
    assert sha(Path(app['executable'])) == proof['scope']['interactive_app_executable_sha256']
    registry = boundary.recovery_registry(REPO)
    recovery.require_persistent(registry)
    assert not (registry / 'claims' / (qpin + '-run.claim')).exists()
    assert not list(Path(tempfile.gettempdir()).glob('ariadna-e46-*-' + qpin + '-run.claim'))
    target = 'gui/' + str(os.getuid()) + '/' + config['label']
    absent = subprocess.run(['/bin/launchctl', 'print', target], stdin=subprocess.DEVNULL, capture_output=True, check=False)
    expected_missing = f'Bad request.\nCould not find service "{config["label"]}" in domain for user gui: {os.getuid()}\n'.encode()
    assert absent.returncode == 113 and absent.stdout == b'' and absent.stderr == expected_missing
    supervisor, run = episode / 'supervisor', episode / 'run'
    plan_path, confirmation_path = supervisor / 'plan.json', supervisor / 'confirmation.json'
    argv = [str(PYTHON), '-IB', '-m', 'space_nav.research_e47.native_entry', 'run', str(run), str(REPO), str(qualification), qpin, '--confirmation', str(confirmation_path)]
    assert len(argv) == 11
    value = owner.plan({'schema': owner.PLAN, 'label': config['label'], 'uid': os.getuid(), 'argv': argv,
        'cwd': str(REPO), 'output': str(supervisor), 'qualification_sha256': qpin,
        'proposal_sha256': proposal_pin, 'interactive_app_identity': app})
    # Plan bytes bind Q/proposal and the future confirmation PATH, without its hash.
    plan_pin = hashlib.sha256(encode(value)).hexdigest()
    approved = {'schema': 'ariadna-e47-retained-confirmation-v1', 'qualification_sha256': qpin,
        'proposal_sha256': proposal_pin, 'launch_plan': {'path': str(plan_path), 'sha256': plan_pin},
        'first_retained_experiment_authorized': True, 'machine_execution_binding': True,
        'authorization_basis': {'kind': 'standing-user-instruction', 'request': config['standing_authorization'],
            'full_campaign_authorized': True, 'no_additional_user_confirmation_required': True,
            'new_human_exact_proposal_approval_claimed': False,
            'scope': 'First physical E47 episode; its one-pair durable stop is a campaign checkpoint. Successors require their own correct executable/source/runtime/seed qualification.'}}
    confirmation_pin = hashlib.sha256(encode(approved)).hexdigest()
    native = owner.native_argv(value, plan_path, plan_pin, confirmation_pin)
    job = owner.plist(value, helper, plan_path)
    assert job['RunAtLoad'] is job['KeepAlive'] is False and job['LaunchOnlyOnce'] is True
    assert set(job) == set(owner.TEMPLATE)
    assert owner.identity(config['app_pid']) == app and git('rev-parse', 'HEAD') == (head + '\n').encode()
    assert git('status', '--porcelain=v1', '--untracked-files=all') == b''
    # First write: external exclusive episode only. No job or scientific process.
    episode.mkdir()
    supervisor.mkdir()
    recovery.sync_ancestors(supervisor)
    write(plan_path, value)
    write(confirmation_path, approved)
    assert entry.confirmation(REPO, pin(confirmation_path), qpin, proposal_pin) == approved
    with (supervisor / 'job.plist').open('xb') as stream:
        plistlib.dump(job, stream)
        stream.flush()
        os.fsync(stream.fileno())
    recovery.sync_directory(supervisor)
    preparation = {'schema': 'ariadna-e47-first-science-preparation-v1', 'producer': pin(Path(__file__).resolve()),
        'inputs': pin(inputs_path), 'head': head, 'qualification': config['qualification'],
        'standing_authorization': config['standing_authorization'], 'publication': config['publication'],
        'preflight': config['preflight'], 'source_sha256': SOURCE_SHA, 'runtime': runtime,
        'app_identity': app, 'helper': proof['helper_descriptor'], 'plan': pin(plan_path),
        'confirmation': pin(confirmation_path), 'job': pin(supervisor / 'job.plist'),
        'native_argv_after_helper_binds_confirmation_and_plan': native,
        'launchctl_target': target, 'absent_job_observation': {'argv': ['/bin/launchctl', 'print', target],
            'returncode': absent.returncode, 'stdout': absent.stdout.decode(), 'stderr': absent.stderr.decode()},
        'available_disk_bytes': shutil.disk_usage(episode).free,
        'manual_commands': {'bootstrap_idle': ['/bin/launchctl', 'bootstrap', 'gui/' + str(os.getuid()), str(supervisor / 'job.plist')],
            'verify_loaded_idle_before_kickstart': ['/bin/launchctl', 'print', target],
            'kickstart_separately': ['/bin/launchctl', 'kickstart', target]},
        'execution_binding_created': True, 'launch_performed': False, 'claims_consumed': 0,
        'native_integrations': 0, 'checkout_writes': 0, 'power_assertion_created': False,
        'scope': 'Preparation only; no lease reservation. Native owner/admission/lease/claim gates recheck at actual launch; first181 performs one frozen pair. No campaign quota or global closure claim.'}
    write(episode / 'preparation.json', preparation)
    assert not any(name.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'} for name in sys.modules)
    print(json.dumps({'preparation': pin(episode / 'preparation.json'), 'plan': pin(plan_path),
        'confirmation': pin(confirmation_path), 'job': pin(supervisor / 'job.plist'),
        'launchctl_target': target, 'launch_performed': False, 'claims_consumed': 0}, indent=2))


if __name__ == '__main__':
    main()
