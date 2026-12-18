"""Offline entry and immutable admission for the ADR0416 departure grid."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import sys
from typing import Any, NoReturn
from zipfile import BadZipFile, ZipFile

from .time import TimeContractError, clock_qualification, enclose_axis

SCHEMA = 'ariadna-powered-departure-grid-'
_PARENT = 'ariadna-0415-powered-departure-'
_METHOD = 'fixed-command-common-entry-departure-v1'
_PROFILES = ('precision-fixed-origin-rkdp87-t2-v1', 'precision-fixed-origin-rkdp87-t3-v1')
_ROLES = ('departure-t2', 'departure-t3')
_COUNTS = {'attempted_arcs': 2, 'completed_arcs': 2, 'control_attempts': 0, 'evaluations_attempted': 2}
_NATIVE_ZERO = {'equal': True, 'delta_s_hex': '0x0.0p+0'}
_UNITS = {'mass': 'kg', 'orientation': 'J2000', 'origin': 'SSB', 'position': 'm',
          'time_scale': 'TDB seconds since J2000', 'velocity': 'm/s'}
_PARENT_PINS = ('3c338e857bd6e7f0bdfe0a1a55cb0c9e53c01f6f49143c667e58c10fdc673297',
                '0bfee13238d42538243db190907f3b79109d6c7ffee6eae2876d23bae3e35459')
_REPORT_FLAGS = {'scientific_calls': 0, 'integrations': 0, 'spice_queries': 0,
                 'physical_acceptance': False, 'native_interior_equality_claimed': False}


class GridAdmissionError(ValueError):
    """The offline input, receipts or qualification could not be authenticated."""


@dataclass(frozen=True, slots=True)
class SavedHistory:
    """Original hex words from one accepted-step history, before interpolation."""

    labels: tuple[str, ...]
    intervals: tuple[str, ...]
    state_words: tuple[tuple[str, ...], ...]


@dataclass(frozen=True, slots=True)
class SavedDepartures:
    """Two authenticated histories with one common ignition and cutoff."""

    start: str
    end: str
    origin: tuple[str, ...]
    histories: tuple[SavedHistory, SavedHistory]
    parent_sha256: tuple[str, str]
    archive_members: int
    retained: bool


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise GridAdmissionError(message)


def _immutable_file(path: Path) -> bytes:
    _require(path.is_file() and not path.is_symlink(), f'regular input file: {path.name}')
    return path.read_bytes()


def _no_constant(value: str) -> NoReturn:
    raise GridAdmissionError(f'nonfinite JSON value: {value}')


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        _require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def _read(raw: bytes) -> dict[str, Any]:
    value = json.loads(raw, object_pairs_hook=_unique, parse_constant=_no_constant)
    _require(type(value) is dict, 'JSON object required')
    return value


def _word(word: object) -> float:
    if type(word) is not str:
        raise GridAdmissionError('saved SI/time word must be a binary64 hex string')
    value = float.fromhex(word)
    _require(isfinite(value) and value.hex() == word, 'canonical finite saved binary64 word')
    return value


def _words(words: object, size: int) -> tuple[str, ...]:
    if type(words) is not list or len(words) != size:
        raise GridAdmissionError(f'expected {size} saved words')
    for value in words:
        _word(value)
    return tuple(words)


def _capsule(raw: bytes) -> dict[str, bytes]:
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        _require(len(set(names)) == len(names) and all(not Path(n).is_absolute() and
                 '..' not in Path(n).parts and '\\' not in n and not n.endswith('/') for n in names),
                 'archive members must be unique regular relative paths')
        members = {n: z.read(n) for n in names}
    manifest = _read(members['manifest.json'])
    entries = manifest['members']
    _require(manifest['schema'] == _PARENT+'evidence-v1' and type(entries) is dict
             and set(entries) == set(members)-{'manifest.json'}, '0415 complete member manifest')
    for name, item in entries.items():
        _require(type(item) is dict and type(item.get('bytes')) is int
                 and item == {'bytes': len(members[name]), 'sha256': sha256(members[name]).hexdigest()},
                 f'0415 archive member hash: {name}')
    return members


def _receipt(members: dict[str, bytes], refs: object, seq: int) -> dict[str, Any]:
    path = f'records/{seq:012d}.json'
    data = members['run/'+path]
    _require(refs == {'path': path, 'sha256': sha256(data).hexdigest()}, '0415 original record reference')
    d = _read(data)
    _require(d['sequence'] == seq and d['schema'] == 'ariadna-precision-campaign-record-v1',
             '0415 original record sequence')
    return d


def _digest(members: dict[str, bytes], name: str) -> str:
    return sha256(members[name]).hexdigest()


def _history(row: dict[str, Any], entry: dict[str, Any], controls: object, index: int) -> SavedHistory:
    profile = _PROFILES[index]
    _require(row['role'] == _ROLES[index] and row['profile'] == row['actual_profile'] == profile
             and row['id'] == row['index'] == index and row['outcome'] == 'completed'
             and row['thrust_enabled'] is True and row['entry'] == entry and row['controls_hex'] == controls
             and row['scheduled_cutoff_time'] == _NATIVE_ZERO
             and [row[k] for k in ('control_attempts','attempted_arcs','completed_arcs')] == [0,1,1],
             '0415 fixed powered role and scheduled cutoff')
    samples = row['history']
    intervals = tuple(row['step_trace']['intervals_s_hex'])
    labels = tuple(sample['epoch_tdb_s_hex'] for sample in samples)
    states = tuple(_words(sample['local_si_hex'], 7) for sample in samples)
    epochs = tuple(_word(label) for label in labels)
    _require(len(labels) >= 2 and len(labels) == len(intervals)+1
             and all(a <= b for a,b in zip(epochs,epochs[1:]))
             and all(0 < _word(word) < 2 for word in intervals)
             and all(_word(state[6]) > 0 for state in states), 'positive ordered 0415 saved history support')
    _require(labels[0] == entry['initial_epoch_tdb_s_hex']
             and labels[-1] == entry['scheduled_end_epoch_tdb_s_hex']
             and states[0] == tuple(entry['initial_local_state_si_hex'])
             and states[-1] == _words(row['local_end_si_hex'], 7)
             and _word(states[0][6]) > _word(states[-1][6]), '0415 saved ignition and cutoff words')
    return SavedHistory(labels, intervals, states)


def _merge(history: tuple[SavedHistory, SavedHistory], decision: dict[str, Any], retained: bool) -> None:
    _require(set(decision) == {'start','end','merge'} and decision['start'] == decision['end'] == _NATIVE_ZERO,
             '0415 direct common native ignition and cutoff receipts')
    cursor = [0,0]
    sizes = [len(item.labels) for item in history]
    pairs = 0
    merge = decision['merge']
    _require(type(merge) is list and len(merge) >= 2, '0415 complete native merge')
    for event in merge:
        _require(type(event) is list and len(event) == 3, '0415 native merge event')
        a,b,word = event
        _require(a is not None or b is not None, '0415 empty native merge event')
        for axis,index in enumerate((a,b)):
            if index is not None:
                _require(type(index) is int and index == cursor[axis] < sizes[axis], '0415 native merge cursor')
                cursor[axis] += 1
        paired = a is not None and b is not None
        _require(word == (_NATIVE_ZERO['delta_s_hex'] if paired else None), '0415 paired native delta word')
        if paired:
            _require(history[0].labels[a] == history[1].labels[b], '0415 paired projections')
            pairs += 1
    _require(cursor == sizes and merge[0][:2] == [0,0] and merge[-1][:2] == [n-1 for n in sizes]
             and (not retained or pairs == 2), '0415 complete and endpoint-bound native history')


def admit(outcome_path: Path, capsule_path: Path, pins: tuple[str, str], *, retained: bool) -> SavedDepartures:
    """Authenticate the saved traces only; do not reconstruct time or interpolate."""
    outcome_raw, archive_raw = (_immutable_file(path) for path in (outcome_path,capsule_path))
    digests = (sha256(outcome_raw).hexdigest(), sha256(archive_raw).hexdigest())
    _require(digests == pins and (not retained or pins == _PARENT_PINS), '0415 immutable parent pins')
    q, members = _read(outcome_raw), _capsule(archive_raw)
    _require(q['schema'] == _PARENT+'outcome-v1' and q['experiment'] == 'E29.47' and q['method'] == _METHOD
             and q['process_passed'] is q['audit_complete'] is q['artifact_audit_passed'] is True
             and q['coeval'] is q['historical_cutoff_reproduced'] is True and q['first_error'] is None
             and q['evidence']['sha256'] == digests[1] and q['evidence']['members'] == len(members)
             and q['evidence']['bytes'] == len(archive_raw) and (not retained or len(members) == 31),
             '0415 complete archived outcome and actual evidence')
    receipts = ('run/result.json','run/audit.json','run/completion.json','cold-audit.json','independent.json')
    _require(q['receipt_sha256'] == {n:_digest(members,n) for n in receipts}, '0415 published outcome receipts')
    result, audit, completion, cold, independent = (_read(members[n]) for n in receipts)
    plan, inputs, request = (_read(members['run/'+n+'.json']) for n in ('plan','input','request'))
    _require(all(d['method'] == _METHOD and d['origin_mode'] == q['origin_mode'] for d in
                 (result,audit,completion,plan,request)) and request == inputs['request']
             and request['data_profile'] == ('retained' if retained else 'synthetic-qualification')
             and result['qualification_only'] is (not retained)
             and not result['repeats_exact'] and result['records'] == q['records'] == audit['records'] == 5
             and result['counters'] == q['counters'] == independent['counters'] == _COUNTS
             and result['status'] == q['status'] == 'completed'
             and result['termination'] == q['termination'] == 'departure-compared'
             and result['first_error'] is audit['first_error'] is completion['first_error'] is None,
             '0415 frozen identity, no retries and complete two-arc result')
    _require(completion['passed'] is audit['passed'] is audit['complete'] is audit['coeval'] is True
             and audit['historical_cutoff_reproduced'] is True
             and q['archive_replay'] == audit['archive_replay'] == dict.fromkeys(_ROLES,True)
             and completion['result_sha256'] == audit['result_sha256'] == q['receipt_sha256']['run/result.json']
             and completion['audit_sha256'] == q['receipt_sha256']['run/audit.json']
             and result['input_sha256'] == audit['input_sha256'] == _digest(members,'run/input.json')
             and result['plan_sha256'] == audit['plan_sha256'] == _digest(members,'run/plan.json')
             and cold['audit'] == audit and cold['agrees_with_original'] is True
             and independent['review_passed'] is independent['historical_cutoff_reproduced'] is True
             and independent['verification_error'] is None
             and cold['scientific_calls'] == independent['scientific_calls'] == 0,
             '0415 original and independent audited receipts')
    _require(all(d[k] is False for d in (q,audit,result,completion) for k in
                 ('scientific_acceptance','model_adopted','continuous_safety_verified')), '0415 research-only result')
    entry = q['entry']
    _require(entry == plan['departure_entry'] == inputs['departure_entry'] and plan['units'] == _UNITS
             and plan['profile_ids'] == list(_PROFILES) and entry['origin_name'] == 'AriadnaResearchOrigin0',
             '0415 common local position origin and SI/TDB/J2000 convention')
    origin = _words(entry['origin_position_m_hex'],3)
    start,end = (entry[key] for key in ('initial_epoch_tdb_s_hex','scheduled_end_epoch_tdb_s_hex'))
    t0,t1 = map(_word,(start,end))
    _require(0 < t0 < t1 < 2**53 and (not retained or
             (start,end)==('0x1.d2d247f9d7e7ap+29','0x1.d2d2d78a79c38p+29')), '0415 constructor epochs')
    _words(entry['initial_local_state_si_hex'],7)
    records = [_receipt(members,ref,i) for i,ref in enumerate((
        {'path':'records/000000000000.json','sha256':_digest(members,'run/records/000000000000.json')},
        result['rows'][0],{'path':'records/000000000002.json','sha256':_digest(members,'run/records/000000000002.json')},
        result['rows'][1],result['decisions'][0]))]
    _require(len(result['rows']) == 2 and len(result['decisions']) == 1
             and [d['kind'] for d in records] == ['attempt','row','attempt','row','decision']
             and [d['previous_sha256'] for d in records] == [None]+[
                 _digest(members,f'run/records/{i:012d}.json') for i in range(4)]
             and result['last_record_sha256'] == result['decisions'][0]['sha256'], '0415 ordered and chained raw journal')
    for i,role in enumerate(_ROLES):
        attempt,row = records[2*i]['payload'],records[2*i+1]['payload']
        _require(attempt == {'profile_id':_PROFILES[i], 'repeat_index':0,
                            'point':{'id':i,'index':i,'role':role,'profile':_PROFILES[i],
                                     'controls_hex':plan['controls_hex']}}
                 and row['error'] is None and row['attempt'] == {
                     'path':f'records/{2*i:012d}.json', 'sha256':_digest(members,f'run/records/{2*i:012d}.json')},
                 '0415 fixed no-retry schedule and row reference')
        b = inputs['departure_baselines'][_PROFILES[i]]
        _require(all(row['row'][k] == b[k] for k in ('end_si_hex','local_end_si_hex'))
                 and row['row']['step_trace']['terminal_epoch_tdb_s_hex'] == b['terminal_epoch_tdb_s_hex'] == end,
                 '0415 exact archival replay at scheduled cutoff')
    h2 = _history(records[1]['payload']['row'],entry,plan['controls_hex'],0)
    h3 = _history(records[3]['payload']['row'],entry,plan['controls_hex'],1)
    histories = (h2,h3)
    _require(not retained or tuple(len(h.labels) for h in histories) == (21970,19363), '0415 literal history counts')
    decision = records[4]['payload']['time']
    _merge(histories,decision,retained)
    _require(q['native_time_comparison'] == {k:decision[k] for k in ('start','end')}, '0415 published endpoint receipts')
    return SavedDepartures(start,end,origin,histories,digests,len(members),retained)


def _metadata(data: SavedDepartures) -> dict[str, Any]:
    return {'parent_sha256': list(data.parent_sha256),'data_profile': 'retained' if data.retained else 'synthetic-qualification',
            'archive_members': data.archive_members,'states': [len(h.labels) for h in data.histories],
            'native_endpoint_words': [data.start,data.end], 'origin_position_m_hex': list(data.origin),
            'state_frame': 'AriadnaResearchOrigin0/J2000', 'query_time': 'elapsed TDB seconds since ignition',
            'position': 'm', **_REPORT_FLAGS}


def _retained_qualification(path: Path, pin: str, clock: dict[str, Any]) -> None:
    qraw = _immutable_file(path)
    _require(sha256(qraw).hexdigest() == pin, 'immutable E29.49 qualification pin')
    q = _read(qraw)
    parts = ('__init__.py', '__main__.py', 'entry.py', 'time.py', 'math.py', 'audit.py')
    files = {name:sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() for name in parts}
    _require(q['schema'] == SCHEMA+'qualification-v1' and q['retained_ready'] is True
             and q['portable_passed'] is q['required_live_passed'] is q['time_only_passed'] is True
             and q['artificial_only'] is True and q['retained_executed'] is False
             and q['runtime_sha256'] == files and q['clock'] == clock,
             'E29.50 requires complete source-bound E29.49 qualification')


def _write(path: Path, value: dict[str, Any]) -> None:
    with path.open('x') as stream:
        json.dump(value,stream,sort_keys=True,allow_nan=False)
        stream.write('\n')


def main(argv: list[str] | None = None) -> int:
    """Run one offline admission, comparison, or independent audit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check','compare','audit'))
    parser.add_argument('--outcome', type=Path, required=True)
    parser.add_argument('--capsule', type=Path, required=True)
    parser.add_argument('--artificial-pins', nargs=2, metavar=('OUTCOME_SHA256','CAPSULE_SHA256'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--witness', type=Path)
    parser.add_argument('--authorize-retained', action='store_true')
    parser.add_argument('--qualification', type=Path)
    parser.add_argument('--qualification-sha256')
    args = parser.parse_args(argv)
    retained = args.artificial_pins is None
    pins = _PARENT_PINS if retained else (args.artificial_pins[0],args.artificial_pins[1])
    try:
        _require(not args.output.exists() and not args.output.is_symlink(), 'fresh output file required')
        if retained and args.command != 'check':
            _require(args.authorize_retained and args.qualification is not None and args.qualification_sha256 is not None,
                     'retained grid requires separate E29.50 authorization and qualification')
        _require((args.witness is not None) == (args.command == 'audit'), 'audit requires exactly one saved witness')
        data = admit(args.outcome,args.capsule,pins,retained=retained)
        metadata = _metadata(data)
        if args.command == 'check':
            output = {'schema': SCHEMA+'admission-v1','admitted': True,'evaluated_grid': False, **metadata}
        else:
            try:
                clock = clock_qualification() if retained else {'mode': 'artificial-clock'}
                clock_error = None
            except TimeContractError as exc:
                clock,clock_error = None,str(exc)
            if retained and args.command != 'check' and clock is not None:
                _retained_qualification(args.qualification,args.qualification_sha256,clock)
            a,b = data.histories
            words = (a.state_words,b.state_words)
            if args.command == 'compare':
                if clock_error is not None:
                    witness = {'status':'unresolved-time-contract','reason':clock_error}
                else:
                    try:
                        axes = tuple(enclose_axis(h.labels,h.intervals,data.start,data.end) for h in (a,b))
                    except TimeContractError as exc:
                        witness = {'status':'unresolved-time-contract','reason':str(exc)}
                    else:
                        from .math import compare

                        span = Fraction(float.fromhex(data.end))-Fraction(float.fromhex(data.start))
                        witness = compare((axes[0],axes[1]),words,span)
                output = {'schema':SCHEMA+'comparison-v1','clock':clock,'witness':witness,**metadata}
            else:
                from .audit import audit

                raw = _immutable_file(args.witness)
                saved = _read(raw)
                _require(saved['schema'] == SCHEMA+'comparison-v1' and saved['clock'] == clock
                         and all(saved[k] == v for k,v in metadata.items()), 'bound offline comparison metadata')
                if clock_error is not None:
                    _require(saved['witness'] == {'status':'unresolved-time-contract','reason':clock_error},
                             'bound clock contract refusal')
                    report = {'passed':True,'time_axes_admitted':False,'checked_samples':0,'scientific_calls':0}
                else:
                    report = audit((a.labels,b.labels),(a.intervals,b.intervals),words,data.start,data.end,saved['witness'])
                output = {'schema':SCHEMA+'audit-v1','comparison_sha256':sha256(raw).hexdigest(),'audit':report,**metadata}
        _write(args.output,output)
    except (OSError,ValueError,TypeError,KeyError,IndexError,ArithmeticError,BadZipFile) as exc:
        print(f'departure-grid: {exc}',file=sys.stderr)
        return 2
    return 0
