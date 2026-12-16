"""Serial audited epoch-span research; checkpoints do not impose a global cap."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import fcntl
from hashlib import sha256
import json
import math
from pathlib import Path
import os
import shutil
import signal
import subprocess
import time
from typing import Any, Iterator
import zipfile

from . import research_native_closure_cli as entry
from . import research_orbit_cli as orbit
from . import research_sensitivity_cli as cli

SCHEMA = 'ariadna-e29-campaign-block-closed-evidence-v1'
OWNER = 'ariadna-e29-campaign-block-owner-v1'


def _frozen(request: dict[str, Any]) -> dict[str, Any]:
    """Record actual source words; retained work additionally freezes all Git files."""
    repository = Path(__file__).resolve().parents[2]
    if request['data_profile'] == 'synthetic-qualification':
        return {'head': 'synthetic-qualification', 'status': '', 'files': {
            'src/space_nav/'+Path(name).name: cli._digest(Path(name))
            for name in request['source_sha256']}}
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=repository).split(b'\0')
    return {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repository,
                                             text=True).strip(),
            'status': subprocess.check_output(['git', 'status', '--porcelain=v1'],
                                              cwd=repository, text=True),
            'files': {os.fsdecode(name): cli._digest(repository/os.fsdecode(name))
                      for name in names if name}}


@contextmanager
def _exclusive(request: dict[str, Any], root: Path) -> Iterator[None]:
    """Refuse a second retained campaign sharing this physical checkout."""
    key = str(Path(__file__).resolve().parent) if request['data_profile'] == 'retained' else str(root)
    path = Path('/private/tmp')/('ariadna-orbit-'+sha256(key.encode()).hexdigest()+'.lock')
    descriptor = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'a+b') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def close_block(directory: Path, destination: Path, request: dict[str, Any],
                owner: dict[str, Any]) -> dict[str, str]:
    """Close bounded direct-parent data, without embedding any ancestor capsule."""
    members = {f'episode/{path.relative_to(directory).as_posix()}': path
               for path in directory.rglob('*') if path.is_file()}
    orbit._require(not any(path.is_symlink() for path in directory.rglob('*')), 'block symlink refused')
    for name in request['source_sha256']:
        path = Path(name)
        members['measured-source/src/space_nav/'+path.name] = path
    orbit._require(len(members) < 5000 and all(path.stat().st_size <= orbit.EXTRA_BYTES
                   for path in members.values())
                   and sum(path.stat().st_size for path in members.values())
                   <= orbit.SNAPSHOT_BYTES+4*orbit.EXTRA_BYTES, 'closed block byte envelope')
    inventory = {'schema': SCHEMA, 'base_revision': owner['base_revision'], 'files': {}}
    source_pins = {'measured-source/src/space_nav/'+Path(name).name: pin
                   for name, pin in request['source_sha256'].items()}
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as capsule:
        for name, path in sorted(members.items()):
            payload = path.read_bytes()
            if name in source_pins:
                entry._same(sha256(payload).hexdigest(), source_pins[name], 'closed measured source '+name)
            inventory['files'][name] = {'bytes': len(payload), 'sha256': sha256(payload).hexdigest()}
            capsule.writestr(name, payload)
        capsule.writestr('inventory.json', cli._bytes(inventory))
    with zipfile.ZipFile(destination) as capsule:
        orbit._require(capsule.testzip() is None, 'closed block CRC')
        for name, record in inventory['files'].items():
            payload = capsule.read(name)
            entry._same({'bytes': len(payload), 'sha256': sha256(payload).hexdigest()}, record,
                        'closed block readback '+name)
    return {'path': str(destination.resolve()), 'sha256': cli._digest(destination)}


def _physical_files(bundle: dict[str, Any], deadline_s: float) -> None:
    """Check retained resource identities without importing SPICE or propagation."""
    if bundle['provenance']['data_profile'] != 'retained':
        return
    from .research_sensitivity_native import _current_file
    native = bundle['inputs']['native']
    prior, preflight = native['prior'], native['preflight']
    repository = Path(native['repository'])
    orbit._require(len(prior['source_sha256']) == 44
                   and len(preflight['resource_sha256']) == 15
                   and len(preflight['conda_record_sha256']) == 4, 'fixed physical resource roles')
    for name, digest in prior['source_sha256'].items():
        _current_file(repository/'src/space_nav'/name, digest, deadline_s)
    for group in ('resource_sha256', 'conda_record_sha256'):
        for name, digest in preflight[group].items():
            _current_file(Path(name), digest, deadline_s)


def run_block(request: dict[str, Any], directory: Path) -> dict[str, Any]:
    """Run one cold-child block, retaining every failure and the original clocks."""
    from .research_orbit_audit import check_continuation
    from .research_orbit_closure import _initial_point, _validate, research_continuation
    from .research_sensitivity_derived import _episode_watchdog
    directory.mkdir(exist_ok=False)
    path = directory/'request.json'
    cli._write(path, request)
    start, deadline = request['start_s'], request['deadline_s']
    owner: dict[str, Any] = {'schema': OWNER, 'base_revision': None,
        'entry_call_succeeded': False, 'first_error': None, 'frozen_checkout_unchanged': False,
        'start_s': start, 'deadline_s': deadline, 'finished_s': None,
        'inclusive_elapsed_s': None, 'within1500s': False}
    before: dict[str, Any] | None = None
    decision: dict[str, Any] | None = None
    try:
        with _episode_watchdog(min(entry._deadline(start, 120.), deadline)):
            orbit._request(path)
            before = _frozen(request)
            cli._write(directory/'frozen-before.json', before)
            owner['base_revision'] = before['head']
            orbit._require(before['status'] == '', 'clean retained campaign checkout')
            orbit._require(shutil.disk_usage(directory).free > 1024**3, 'one GiB free before block')
            bundle = orbit.load_bundle(path)
            cli._write(directory/'bundle.json', bundle)
            _physical_files(bundle, min(entry._deadline(start, 120.), deadline))
            _, point, spans, lower, upper = _validate(bundle)
            first = _initial_point(point+[0.], lower+[-math.tau], upper+[math.tau])
            cli._write(directory/'static-domain-preflight.json', {
                'schema': 'ariadna-e29-continuation-static-v1', 'passed': True,
                'bundle_sha256': sha256(cli._bytes(bundle)).hexdigest(),
                'guard_points_passed': 832, 'seed_parameters_hex': [x.hex() for x in point],
                'expected_first_parameters_hex': [x.hex() for x in first],
                'initial_parameters_adjusted': [x.hex() for x in first] != [x.hex() for x in point+[0.]],
                'h_hex': [x.hex() for x in spans], 'lower_hex': [x.hex() for x in lower],
                'upper_hex': [x.hex() for x in upper], 'spice_calls': 0,
                'native_evaluations': 0, 'optimizer_calls': 0,
                'finished_s': time.monotonic(), 'preparation_deadline_s': entry._deadline(start, 120.)})
        result = orbit.run_episode(path, Path(request['output']))
        cli._write(directory/'entry-call.json', result)
        orbit._require(result['passed'] is True, 'campaign block process failed: '+str(result['first_error']))
        with _episode_watchdog(deadline):
            raw = cli._read(Path(request['output'])/'orbit-result.json')
            checked = cli._read(Path(request['output'])/'orbit-audit.json')
            orbit._require(checked['passed'] is True and checked['complete'] is True
                           and checked['timely'] is True, 'complete timely block audit')
            entry._same(checked['bundle_sha256'], sha256(cli._bytes(bundle)).hexdigest(), 'campaign audited bundle')
            entry._same(checked['result_sha256'], sha256(cli._bytes(raw)).hexdigest(), 'campaign audited result')
            decision = research_continuation(bundle, raw)
            independent = check_continuation(bundle, raw)
            entry._same(decision, independent, 'independent research continuation decision')
            cli._write(directory/'research-continuation.json', decision)
            cli._write(directory/'research-continuation-audit.json', independent)
            orbit._sources(request)
            _physical_files(bundle, deadline)
            owner['entry_call_succeeded'] = True
    except entry._ERRORS as exc:
        owner['first_error'] = f'{type(exc).__name__}: {exc}'
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0.)
        try:
            after = _frozen(request)
            cli._write(directory/'frozen-after.json', after)
            owner['frozen_checkout_unchanged'] = before is not None and before == after
            if owner['frozen_checkout_unchanged'] is not True:
                owner['first_error'] = owner['first_error'] or 'campaign checkout changed'
        except entry._ERRORS as exc:
            owner['first_error'] = owner['first_error'] or f'{type(exc).__name__}: {exc}'
        owner['finished_s'] = time.monotonic()
        owner['inclusive_elapsed_s'] = owner['finished_s']-start
        owner['within1500s'] = owner['finished_s'] < deadline
        if not owner['within1500s']:
            owner['first_error'] = owner['first_error'] or 'campaign block parent deadline exhausted'
        if owner['first_error'] is not None:
            owner['entry_call_succeeded'] = False
        cli._write(directory/'owner-completion.json', owner)
    return {'owner': owner, 'decision': decision}


def run_campaign(request_path: Path, output: Path) -> dict[str, Any]:
    """Continue audited genuine returns serially, with no total block/time ceiling."""
    from .research_sensitivity_derived import _episode_watchdog
    with _episode_watchdog(entry._deadline(time.monotonic(), 120.)):
        template_payload = request_path.read_bytes()
        template = orbit._request(request_path)
        entry._same(template, json.loads(template_payload, object_pairs_hook=cli._unique),
                    'campaign source template semantics')
        orbit._require(request_path.read_bytes() == template_payload, 'campaign source template unchanged')
        orbit._require(template['method'] in orbit.EPOCH_SPAN_METHODS and 'continuation' in template,
                       'campaign requires an explicit epoch continuation source')
        orbit._require(output.is_absolute() and output == output.resolve(), 'canonical campaign output')
        entry._same(template['output'], str(output/'block-000001'/'episode'), 'first campaign block output')
        output.mkdir(exist_ok=False)
        template_pin = sha256(template_payload).hexdigest()
        with (output/'campaign-template.json').open('xb') as stream:
            stream.write(template_payload)
            stream.flush()
            os.fsync(stream.fileno())
        entry._same(cli._digest(output/'campaign-template.json'), template_pin, 'campaign template byte copy')
    prior_manifest: dict[str, str] | None = None
    source = deepcopy(template['continuation'])
    count = 0
    last: dict[str, Any] | None = None
    with _exclusive(template, output):
        while True:
            count += 1
            name = f'block-{count:06d}'
            directory = output/name
            start = template['start_s'] if count == 1 else time.monotonic()
            request = {**deepcopy(template), 'output': str(directory/'episode'),
                       'start_s': start, 'deadline_s': (template['deadline_s'] if count == 1
                            else entry._deadline(start, 1500.)), 'continuation': deepcopy(source)}
            last = run_block(request, directory)
            closed = close_block(directory, output/(name+'.zip'), request, last['owner'])
            node = {'schema': 'ariadna-e29-campaign-manifest-v1', 'block': count,
                'template_sha256': template_pin, 'previous_manifest': prior_manifest,
                'source': source, 'closed_block': closed, **last,
                'scientific_acceptance': False, 'model_adopted': False}
            manifest_path = output/(name+'-manifest.json')
            cli._write(manifest_path, node)
            prior_manifest = {'path': str(manifest_path), 'sha256': cli._digest(manifest_path)}
            if last['owner']['entry_call_succeeded'] is not True or last['decision'] is None:
                reason = last['owner']['first_error'] or 'incomplete-block'
                break
            if last['decision']['eligible'] is not True:
                reason = last['decision']['reason']
                break
            source = closed
    result = {'schema': 'ariadna-e29-campaign-outcome-v1', 'blocks': count,
              'passed': bool(last and last['owner']['entry_call_succeeded']), 'reason': reason,
              'last_manifest': prior_manifest, 'scientific_acceptance': False,
              'model_adopted': False, 'continuous_safety_verified': False}
    cli._write(output/'campaign-outcome.json', result)
    return result
