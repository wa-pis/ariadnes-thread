"""Distinct offline E22 diagnostics; original observations and failures stay immutable."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from fractions import Fraction
from hashlib import sha256
import math
import os
from pathlib import Path
import signal
import sys
import threading
import time
from typing import Any

from . import research_sensitivity_archive as archive
from . import research_sensitivity_cli as cli
from .research_sensitivity_lineage import admit_pair

CAPS = {'derive': 60.0, 'audit': 60.0, 'total': 150.0}
_GRANT_KEYS = {'schema', 'output', 'capsule', 'capsule_sha256', 'failed_capsule',
               'failed_capsule_sha256', 'source_sha256'}
_DESCRIPTORS = {'profile', 'axis', 'factor', 'parameter_unit', 'u', 'v', 'q',
                'u_hex', 'v_hex', 'q_hex'}


def _leaves(old: Any, new: Any, path: tuple[str | int, ...] = ()) -> list[tuple[tuple[str | int, ...], Any, Any]]:
    if isinstance(old, dict) and isinstance(new, dict) and set(old) == set(new):
        return [leaf for key in sorted(old) for leaf in _leaves(old[key], new[key], (*path, key))]
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        return [leaf for i, (a, b) in enumerate(zip(old, new)) for leaf in _leaves(a, b, (*path, i))]
    if isinstance(old, (dict, list)) or isinstance(new, (dict, list)):
        raise ValueError('diagnostic shape changed')
    if path[-1] in _DESCRIPTORS and (type(old) is not type(new) or old != new):
        raise ValueError('diagnostic descriptor changed')
    if old == new and type(old) is type(new):
        return []
    return [(path, old, new)]


def _unit(path: tuple[str | int, ...], diagnostics: dict[str, Any]) -> str:
    name = str(path[-1])
    if path[0] == 'replay':
        return {'position_m': 'm', 'velocity_m_s': 'm/s', 'mass_kg': 'kg'}[name]
    item = diagnostics[path[0]][path[1]]
    parameter = 'fraction' if item['axis'] in (2, 5) else 'rad'
    if name in ('value', 'reason'):
        return '1'
    field = str(path[2])
    if field.endswith('_si'):
        return ('m' if int(path[-1]) < 3 else 'm/s') + '/' + parameter
    return '1/' + parameter


def changed_leaves(old: dict[str, Any], new: dict[str, Any]) -> list[dict[str, Any]]:
    """Record every changed diagnostic leaf in stable path order, with explicit units."""
    result = []
    for path, before, after in _leaves(old, new):
        item = {'path': list(path), 'unit': _unit(path, new), 'original': before, 'derived': after}
        if type(before) in (int, float) and type(after) in (int, float):
            if not math.isfinite(before) or not math.isfinite(after):
                raise ValueError('finite diagnostic leaves required')
            difference = abs(Fraction(before) - Fraction(after))
            item.update(classification='numeric-change', absolute_difference=float(difference),
                        within_display_tolerance=difference <= Fraction(1e-7) + Fraction(1e-12) * abs(Fraction(after)))
        elif before is None or after is None or path[-1] == 'reason':
            item['classification'] = 'classification-change'
        else:
            raise ValueError('unexpected diagnostic classification change')
        result.append(item)
    return result


def _verify_changes(old: dict[str, Any], new: dict[str, Any], recorded: Any) -> None:
    # The auditor checks supplied entries against independently enumerated old/new leaves.
    leaves = _leaves(old, new)
    if not isinstance(recorded, list) or len(recorded) != len(leaves):
        raise ValueError('changed-leaf inventory differs')
    for (path, before, after), entry in zip(leaves, recorded):
        expected = {'path': list(path), 'unit': _unit(path, new), 'original': before, 'derived': after}
        numeric = type(before) in (int, float) and type(after) in (int, float)
        if numeric:
            a, b = Fraction(before), Fraction(after)
            delta = abs(a - b)
            expected['classification'] = 'numeric-change'
            expected['absolute_difference'] = float(delta)
            expected['within_display_tolerance'] = delta <= Fraction(1e-7) + Fraction(1e-12) * abs(b)
        elif before is None or after is None or path[-1] == 'reason':
            expected['classification'] = 'classification-change'
        else:
            raise ValueError('unexpected diagnostic classification change')
        if cli._bytes(entry) != cli._bytes(expected):
            raise ValueError('changed-leaf inventory differs')


def _limits(overrides: dict[str, float] | None) -> dict[str, float]:
    limits = dict(CAPS)
    for key, value in (overrides or {}).items():
        if key not in limits or type(value) not in (int, float) or not 0 < value <= CAPS[key]:
            raise ValueError('derived limits may only shorten fixed caps')
        limits[key] = value
    return limits


def _admit_request(directory: Path, phase: str) -> tuple[dict[str, Any], dict[str, Any], float]:
    if any((directory / name).exists() for name in (
            phase + '-completion.json', phase + '-late.json',
            'episode-completion.json', 'episode-late.json')):
        raise ValueError('consumed or terminal derived phase cannot be replayed')
    request = cli._read(directory / 'episode-request.json')
    grant = request['grant']
    claim = cli._read(directory / 'episode-claim.json')
    phase_claim = cli._read(directory / (phase + '-claim.json'))
    deadline = phase_claim['deadline_s']
    cli._check(deadline)
    limits = _limits(request['limits'])
    if (request['schema'] != 'ariadna-e22-derived-request-v1' or set(grant) != _GRANT_KEYS
            or grant['schema'] != 'ariadna-e22-derived-grant-v1'
            or sha256(cli._bytes(grant)).hexdigest() != request['grant_sha256']
            or claim['request_sha256'] != cli._digest(directory / 'episode-request.json')
            or phase_claim['request_sha256'] != claim['request_sha256']
            or str(directory.resolve()) != grant['output']
            or any(type(value) not in (int, float) or not math.isfinite(value) for value in (
                request['start_s'], request['deadline_s'], phase_claim['start_s'], deadline))
            or request['deadline_s'] != request['start_s'] + limits['total']
            or not request['start_s'] <= phase_claim['start_s'] < deadline
            or deadline != min(phase_claim['start_s'] + limits[phase], request['deadline_s'])
            or grant['source_sha256'] != archive._sources()):
        raise ValueError('derived source/request/clock identity changed')
    cli._write(directory / (phase + '-started.json'), {'request_sha256': claim['request_sha256']})
    return request, grant, deadline


def _lineage(grant: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    return admit_pair(Path(grant['capsule']), grant['capsule_sha256'],
                      Path(grant['failed_capsule']), grant['failed_capsule_sha256'])


def _identity(raw: dict[str, Any], proof: dict[str, Any], sources: dict[str, str]) -> dict[str, Any]:
    return {'schema': 'ariadna-e22-derived-diagnostics-v1', 'status': 'derived-comparison-only',
            'lineage': proof, 'old_diagnostics_sha256': sha256(cli._bytes(raw['diagnostics'])).hexdigest(),
            'producer_source_sha256': sources, 'context': raw['inputs']['context'],
            'units': {'position': 'm', 'velocity': 'm/s', 'mass': 'kg',
                      'angular_parameter': 'rad', 'burn_parameter': 'fraction'},
            'row_ids': [row['index'] for row in raw['rows']],
            'scientific_acceptance': False, 'model_adopted': False}


def derive_worker(capsule: Path, pin: str, failed: Path, failed_pin: str, directory: Path) -> int:
    """Derive only new diagnostics from authenticated original rows, without propagation."""
    request, grant, deadline = _admit_request(directory, 'derive')
    if (str(capsule.resolve()), pin, str(failed.resolve()), failed_pin) != (
            grant['capsule'], grant['capsule_sha256'], grant['failed_capsule'], grant['failed_capsule_sha256']):
        raise ValueError('capsule pair differs from canonical grant')
    raw, proof = _lineage(grant)
    cli._check(deadline)
    from .research_sensitivity import diagnostics

    corrected = diagnostics(raw['inputs'], raw['rows'])
    report = _identity(raw, proof, grant['source_sha256'])
    report.update(diagnostics=corrected, changed_leaves=changed_leaves(raw['diagnostics'], corrected))
    if archive._sources() != grant['source_sha256']:
        raise ValueError('derivation sources changed')
    cli._check(deadline)
    cli._write(directory / 'derived-report.json', report)
    cli._check(deadline)
    return 0


def _admit_derivation(directory: Path, request: dict[str, Any]) -> dict[str, Any]:
    completion = cli._read(directory / 'derive-completion.json')
    claim = cli._read(directory / 'derive-claim.json')
    audit_start = (cli._read(directory / 'audit-claim.json')['start_s']
                   if (directory / 'audit-claim.json').exists() else time.monotonic())
    clocks = [claim['start_s'], claim['deadline_s'], completion['start_s'],
              completion['finished_s'], completion['deadline_s'], audit_start]
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in clocks):
        raise ValueError('finite derivation receipt clocks required')
    request_pin = cli._digest(directory / 'episode-request.json')
    if (completion['schema'] != 'ariadna-e22-derived-phase-v1' or completion['phase'] != 'derive'
            or completion['passed'] is not True or completion['exit_code'] != 0
            or type(completion['exit_code']) is not int
            or completion['first_error'] is not None
            or completion['request_sha256'] != request_pin or claim['request_sha256'] != request_pin
            or claim['start_s'] < request['start_s']
            or claim['deadline_s'] != min(claim['start_s'] + request['limits']['derive'], request['deadline_s'])
            or completion['start_s'] != claim['start_s']
            or completion['deadline_s'] != claim['deadline_s']
            or not completion['start_s'] <= completion['finished_s'] < completion['deadline_s']
            or completion['finished_s'] > audit_start
            or completion['deadline_s'] > request['deadline_s']
            or (directory / 'derive-late.json').exists()
            or completion['report_sha256'] != cli._digest(directory / 'derived-report.json')
            or any(completion[key + '_sha256'] != cli._digest(directory / ('derive.' + key + '.log'))
                   for key in ('stdout', 'stderr'))):
        raise ValueError('complete timely derivation receipt required')
    return cli._read(directory / 'derived-report.json')


def audit_worker(directory: Path) -> int:
    """Reconstruct old observations independently; check only the distinct derived view."""
    from .research_sensitivity_audit import audit_result

    request, grant, deadline = _admit_request(directory, 'audit')
    report = _admit_derivation(directory, request)
    raw, proof = _lineage(grant)
    expected = _identity(raw, proof, grant['source_sha256'])
    if set(report) != set(expected) | {'diagnostics', 'changed_leaves'} or any(
            cli._bytes(report[key]) != cli._bytes(value) for key, value in expected.items()):
        raise ValueError('derived report lineage/identity differs')
    _verify_changes(raw['diagnostics'], report['diagnostics'], report['changed_leaves'])
    cli._check(deadline)
    result = audit_result({**raw, 'diagnostics': report['diagnostics']})
    result.update(evidence_kind='derived-e22-comparison',
                  report_sha256=cli._digest(directory / 'derived-report.json'),
                  raw_sha256=proof['raw_sha256'],
                  original_audit=proof['original_audit'],
                  second_failed_audit=proof['second_failed_audit'],
                  auditor_source_sha256=grant['source_sha256'],
                  derived_diagnostics_verified=True, old_diagnostics_accepted=False,
                  new_native_calls=0, new_spice_queries=0)
    if archive._sources() != grant['source_sha256']:
        raise ValueError('audit sources changed')
    cli._check(deadline)
    cli._write(directory / 'audit.json', result)
    cli._check(deadline)
    return 0


def _phase(directory: Path, request: dict[str, Any], phase: str, command: list[str]) -> dict[str, Any]:
    start = time.monotonic()
    deadline = min(start + request['limits'][phase], request['deadline_s'])
    try:
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, deadline - time.monotonic()))
        return _phase_body(directory, request, phase, command, start, deadline)
    finally:
        remaining = request['deadline_s'] - time.monotonic()
        signal.setitimer(signal.ITIMER_REAL, max(0, remaining))


def _phase_body(directory: Path, request: dict[str, Any], phase: str, command: list[str],
                start: float, deadline: float) -> dict[str, Any]:
    request_pin = cli._digest(directory / 'episode-request.json')
    cli._write(directory / (phase + '-claim.json'),
               {'request_sha256': request_pin, 'start_s': start, 'deadline_s': deadline})
    observation: dict[str, Any] = {'exit_code': None}
    error, report_pin = None, None
    report_name = 'derived-report.json' if phase == 'derive' else 'audit.json'
    try:
        observation = cli._watch_worker(command, directory / (phase + '.stdout.log'),
                                        directory / (phase + '.stderr.log'), deadline, cli._Logs())
        cli._check(deadline)  # Includes actual cold exit and watchdog cleanup.
        if observation['exit_code'] != 0:
            raise ValueError(f'{phase} child failed; see retained stderr')
        report = cli._read(directory / report_name)
        expected = 'derived-comparison-only' if phase == 'derive' else 'passed-comparison-evidence-only'
        if report['status'] != expected or archive._sources() != request['grant']['source_sha256']:
            raise ValueError('report status/source identity differs')
        report_pin = cli._digest(directory / report_name)
        cli._check(deadline)
    except Exception as exc:  # Offline subprocess boundary: retain the first failure, never retry.
        error = f'{type(exc).__name__}: {exc}'
    for name in ('stdout', 'stderr'):
        path = directory / (phase + '.' + name + '.log')
        if not path.exists():
            with path.open('xb') as stream:
                stream.flush()
                os.fsync(stream.fileno())
    result = {'schema': 'ariadna-e22-derived-phase-v1', 'phase': phase,
              'request_sha256': request_pin, 'start_s': start, 'finished_s': time.monotonic(),
              'deadline_s': deadline, 'exit_code': observation['exit_code'],
              'first_error': error, 'passed': error is None, 'report_sha256': report_pin,
              **{name + '_sha256': cli._digest(directory / (phase + '.' + name + '.log'))
                 for name in ('stdout', 'stderr')}}
    cli._write(directory / (phase + '-completion.json'), result)
    if cli._read(directory / (phase + '-completion.json')) != result:
        raise ValueError(phase + ' receipt readback differs')
    if time.monotonic() >= deadline:
        cli._write(directory / (phase + '-late.json'), {'observed_s': time.monotonic()})
        raise TimeoutError(phase + ' returned after original deadline')
    return result


def run_episode(grant_path: Path, grant_sha256: str, output: Path, *,
                limits: dict[str, float] | None = None) -> dict[str, Any]:
    """Qualified outer caller: consume one canonical grant and supervise the cold pair."""
    start = time.monotonic()  # Before grant/source reads or cold CLI creation.
    caps = _limits(limits)
    claimed: list[Path] = []
    deadline = start + caps['total']
    try:
        with _episode_watchdog(deadline):
            return _run_episode(grant_path, grant_sha256, output, start, caps, claimed)
    finally:
        if claimed and time.monotonic() >= deadline:
            marker = claimed[0] / 'episode-late.json'
            if not marker.exists():
                cli._write(marker, {'observed_s': time.monotonic()})


@contextmanager
def _episode_watchdog(deadline: float) -> Iterator[None]:
    # Main-thread POSIX caller only: cover blocking reads before any child exists.
    if threading.current_thread() is not threading.main_thread() or any(signal.getitimer(signal.ITIMER_REAL)):
        raise ValueError('derived caller requires main thread without an existing real timer')
    previous = signal.getsignal(signal.SIGALRM)

    def expired(signum: int, frame: Any) -> None:
        raise TimeoutError('outer derived phase/episode deadline exhausted')

    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    signal.signal(signal.SIGALRM, expired)
    try:
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})
        cli._check(deadline)
        signal.setitimer(signal.ITIMER_REAL, max(1e-9, deadline - time.monotonic()))
        yield
        cli._check(deadline)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)


def _run_episode(grant_path: Path, grant_sha256: str, output: Path,
                 start: float, caps: dict[str, float], claimed: list[Path]) -> dict[str, Any]:
    grant = cli._read(grant_path)
    if (set(grant) != _GRANT_KEYS or grant['schema'] != 'ariadna-e22-derived-grant-v1'
            or cli._digest(grant_path) != grant_sha256
            or sha256(cli._bytes(grant)).hexdigest() != grant_sha256
            or str(output.resolve()) != grant['output']):
        raise ValueError('canonical execution grant/output identity differs')
    directory = output.resolve()
    directory.mkdir(parents=False, exist_ok=False)
    request = {'schema': 'ariadna-e22-derived-request-v1', 'grant': grant,
               'grant_sha256': grant_sha256, 'start_s': start,
               'deadline_s': start + caps['total'], 'limits': caps}
    cli._write(directory / 'episode-request.json', request)
    cli._write(directory / 'episode-claim.json',
               {'request_sha256': cli._digest(directory / 'episode-request.json')})
    claimed.append(directory)
    error = None
    try:
        cli._check(request['deadline_s'])
        if grant['source_sha256'] != archive._sources():
            raise ValueError('qualified source identity changed')
        base = [sys.executable, '-I', '-B', '-m', cli.MODULE]
        derived = _phase(directory, request, 'derive', [*base, 'derive-archive', grant['capsule'],
                         grant['capsule_sha256'], grant['failed_capsule'],
                         grant['failed_capsule_sha256'], str(directory)])
        if not derived['passed']:
            raise ValueError(derived['first_error'])
        _admit_derivation(directory, request)
        audited = _phase(directory, request, 'audit', [*base, 'audit-derived', str(directory)])
        if not audited['passed']:
            raise ValueError(audited['first_error'])
        if archive._sources() != grant['source_sha256']:
            raise ValueError('episode sources changed during final readback')
        cli._check(request['deadline_s'])
    except Exception as exc:  # Consumed offline episode; preserve partial evidence and refuse recovery.
        error = f'{type(exc).__name__}: {exc}'
    result = {'schema': 'ariadna-e22-derived-episode-v1',
              'status': 'passed-derived-comparison-only' if error is None else 'failed',
              'passed': error is None, 'first_error': error, 'start_s': start,
              'finished_s': time.monotonic(), 'deadline_s': request['deadline_s'],
              'scientific_acceptance': False, 'model_adopted': False}
    cli._write(directory / 'episode-completion.json', result)
    if cli._read(directory / 'episode-completion.json') != result:
        raise ValueError('final episode receipt readback differs')
    if time.monotonic() >= request['deadline_s']:
        cli._write(directory / 'episode-late.json', {'observed_s': time.monotonic()})
        raise TimeoutError('episode returned after original deadline')
    return result
