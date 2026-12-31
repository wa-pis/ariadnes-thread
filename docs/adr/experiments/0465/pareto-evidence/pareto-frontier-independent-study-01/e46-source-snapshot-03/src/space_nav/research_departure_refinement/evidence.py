"""Authenticate the saved evidence and normalize ADR0418 operands; no calculation of new screens."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
import re
from typing import Any, NoReturn
from zipfile import ZipFile

Box = tuple[Fraction, Fraction]
Label = tuple[str, str | None]
LEVEL_M = Fraction(1, 10000)
TIMING_LIMIT_M = Fraction(1, 100000)
EMPIRICAL_LIMIT_M = Fraction(1, 50000)
QUERIES = 4594
WINDOW = range(2611, 2698)
CLOCK_WORDS = ['0x1.d2d247f9d7e7ap+29', '0x1.d2d2d78a79c38p+29']
FRAME = 'AriadnaResearchOrigin0/J2000'
TIME = 'elapsed TDB seconds since ignition'
OLD = 'ariadna-powered-departure-grid-'
SCHEMA = 'ariadna-powered-departure-directional-'
RETAINED_PINS = ('e1f142eb990484df32c8a86da4c39f373fcdc324c9c5a8a7ce12789edee5c475',
                 'cab3e86991665745abd4b6430ba7e233af9248e7790745d5c0bcce14e74ca11f')
_MEMBER_PINS = ('ad87e86274c968d290f2ee409571c9d726919e1bd4351af5ee3d67cc363967df',
                '28bba9b36790f81d4ddde5aa27c9bee7a72f989595fd3e4de991348ad36597f4')
_SOURCE = 'docs/adr/experiments/'
_ANCESTRY = {
    _SOURCE+'0415-powered-departure-outcome.json': '3c338e857bd6e7f0bdfe0a1a55cb0c9e53c01f6f49143c667e58c10fdc673297',
    _SOURCE+'0415-powered-departure-evidence.zip': '0bfee13238d42538243db190907f3b79109d6c7ffee6eae2876d23bae3e35459',
    _SOURCE+'0416-powered-departure-grid-full-qualification.json': '8b42861c8e8e0f62a7c82bf1bfad07f576013d757cf88ae04406364d17d2462c',
    _SOURCE+'0416-powered-departure-grid-full-qualification-evidence.zip': '6cd70fe3fa62370a99938e5cd7d10862e525cac729d651189ccf01bfd087a4a9',
}
_FLAGS = {'scientific_calls': 0, 'spice_queries': 0, 'integrations': 0,
          'native_interior_equality_claimed': False, 'physical_acceptance': False}
_REASONS = {'overlaps-level', 'timing-budget', 'empirical-budget', 'ambiguous-stencil', 'missing-stencil'}
_COLD_FILES = ('__init__.py','__main__.py','evidence.py','producer.py','auditor.py')
_HEX = re.compile('[0-9a-f]{64}')


class EvidenceError(ValueError):
    """Saved evidence has no admissible interpretation under ADR0418."""


@dataclass(frozen=True, slots=True)
class Profile:
    """One audited midpoint and position box in local J2000 metres."""
    position_m: tuple[Fraction, ...]
    position_boxes_m: tuple[Box, ...]
    wider_m: tuple[Fraction, ...]
    hidden_m: tuple[Fraction, ...]


@dataclass(frozen=True, slots=True)
class Screen:
    """One unchanged original ADR0416 screen for an interior elapsed TDB second."""
    elapsed_s: int
    old_screen_m: Box
    timing_m: Fraction
    empirical_m: Fraction
    profiles: tuple[Profile, Profile]


@dataclass(frozen=True, slots=True)
class Grid:
    """Admitted mask, ordered classifications, exact native span in elapsed TDB s."""
    span_s: Fraction
    targets: tuple[Screen, ...]
    labels: tuple[Label, ...]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise EvidenceError(message)


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def regular(path: Path) -> bytes:
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 64 * 2**20,
            'regular bounded evidence file required: '+path.name)
    return path.read_bytes()


def _unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        require(key not in result, 'duplicate evidence key: '+key)
        result[key] = value
    return result


def _nonfinite(token: str) -> NoReturn:
    raise EvidenceError('nonfinite JSON value: '+token)


def read(data: bytes) -> dict[str, Any]:
    value = json.loads(data, object_pairs_hook=_unique, parse_constant=_nonfinite)
    require(type(value) is dict, 'JSON object required')
    return value


def equal(left: Any, right: Any) -> bool:
    """Type-strict equality for JSON receipts; true is not the integer one."""
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def _array(obj: object, size: int, name: str) -> list[Any]:
    if type(obj) is not list or len(obj) != size:
        raise EvidenceError(f'{name}: expected {size} entries')
    return obj


def _rational(word: object) -> Fraction:
    if type(word) is not str or len(word)>5000:
        raise EvidenceError('canonical rational word required')
    n = Fraction(word)
    require(str(n)==word, 'noncanonical rational word')
    return n


def _hex_word(word: object) -> Fraction:
    if type(word) is not str:
        raise EvidenceError('canonical binary64 word required')
    x = float.fromhex(word)
    require(isfinite(x) and x.hex()==word, 'noncanonical binary64 word')
    return Fraction(x)


def _box(words: object) -> Box:
    lo, hi = map(_rational, _array(words, 2, 'closed interval'))
    require(lo<=hi, 'reversed interval')
    return lo, hi


def _members(raw: bytes) -> dict[str, bytes]:
    with ZipFile(BytesIO(raw)) as z:
        infos = z.infolist()
        names = {x.filename for x in infos}
        require(len(names)==len(infos) and 6<=len(names)<=64 and 'manifest.json' in names
                and all(not x.is_dir() for x in infos) and sum(x.file_size for x in infos)<=64*2**20,
                'invalid evidence inventory')
        m = read(z.read('manifest.json'))
        require(m['schema']==OLD+'retained-evidence-v1' and type(m['members']) is dict
                and names==set(m['members'])|{'manifest.json'} and 'manifest.json' not in m['members'],
                'exact evidence manifest required')
        content = {}
        for n,item in m['members'].items():
            b = z.read(n)
            require(equal(item, {'bytes':len(b),'sha256':digest(b)}), 'evidence member pin: '+n)
            content[n] = b
        return content


def _profile(data: dict[str, Any], elapsed: int) -> Profile:
    i = _array(data['support_indices'], 4, 'four-node support')
    require(all(type(k) is int and k>=0 for k in i) and i==list(range(i[0], i[0]+4)),
            'non-adjacent/wrong-order support indices')
    ts = tuple(map(_box, _array(data['time_boxes_s'], 4, 'four time boxes')))
    require(all(a[1]<b[0] for a,b in zip(ts, ts[1:])) and ts[1][1]<=elapsed<=ts[2][0],
            'missing or ambiguous admitted support')
    r = tuple(map(_rational, _array(data['position_m'],3,'midpoint position')))
    xyz = tuple(map(_box, _array(data['position_boxes_m'],3,'position bounds')))
    require(all(lo<=point<=hi for point,(lo,hi) in zip(r,xyz,strict=True)), 'midpoint outside saved position box')
    wider = tuple(map(_rational,_array(data['wider_difference_bounds_m'],2,'wider bounds')))
    hidden = tuple(map(_rational,_array(data['hidden_residual_bounds_m'],2,'hidden bounds')))
    require(all(x>=0 for x in wider+hidden), 'negative empirical operand')
    return Profile(r, xyz, wider, hidden)


def _screen(row: dict[str, Any], second: int) -> Screen:
    require(row['status']=='unresolved' and row['reason']=='overlaps-level',
            'changed target classification at '+str(second))
    t2, t3 = (_profile(data,second) for data in _array(row['profiles'],2,'profile pair'))
    delta = tuple(map(_rational, _array(row['delta_position_m'],3,'contrast')))
    require(delta==tuple(b-a for a,b in zip(t2.position_m,t3.position_m,strict=True)),
            'changed saved nominal contrast')
    timing = _rational(row['timing_bound_m'])
    empirical = _rational(row['empirical_bound_m'])
    require(0<=timing<=TIMING_LIMIT_M and 0<=empirical<=EMPIRICAL_LIMIT_M
            and empirical==max(t2.wider_m+t2.hidden_m)+max(t3.wider_m+t3.hidden_m),
            'original timing/empirical eligibility inconsistent')
    old = _box(row['norm_interval_m'])
    require(0<=old[0]<=LEVEL_M<=old[1], 'original overlap interval inconsistent')
    return Screen(second, old, timing, empirical, (t2,t3))


def _labels(rows: object) -> tuple[Label, ...]:
    labels = []
    for second,row in enumerate(_array(rows,QUERIES,'interior receipts'),1):
        require(type(row) is dict and equal(row['elapsed_s'],second), 'missing/reordered/duplicate epoch')
        s,r = row['status'],row['reason']
        require((s in ('below','above') and r is None) or (s=='unresolved' and r in _REASONS),
                'invalid saved label')
        labels.append((s,r))
    return tuple(labels)


def admit(outcome: Path, capsule: Path, pins: tuple[str,str], *, retained: bool) -> tuple[Grid,dict[str,Any]]:
    """Check all saved labels, anchors and target operands without refining any interval."""
    data, packed = regular(outcome), regular(capsule)
    require((digest(data),digest(packed))==pins and (not retained or pins==RETAINED_PINS), 'immutable input pins')
    o = read(data)
    artifact = o['evidence']
    require(o['schema']==OLD+'retained-outcome-v1' and o['experiment']=='E29.50'
            and o['process_status']=='completed-and-independently-audited' and o['time_axes_admitted'] is True
            and equal(o['grid_epochs'],QUERIES+2) and equal(o['interior_query_count'],QUERIES)
            and o['model_or_tolerance_changes'] is o['rerun'] is False
            and (retained or o.get('data_profile')=='synthetic-qualification')
            and artifact['sha256']==pins[1] and equal(artifact['bytes'],len(packed)), 'saved E29.50 outcome')
    require(all(equal(o[k],_FLAGS[k]) for k in _FLAGS), 'saved no-science and no-acceptance flags')
    counters = {'comparison_attempts':1,'comparison_exit_code':0,'audit_attempts':1,'audit_exit_code':0,
                'audit_passed':True,'checkout_unchanged':True,'retained_inputs_unchanged':True}
    require(equal(o['run_counters'],counters), 'saved one-shot execution receipts')
    members = _members(packed)
    require(equal(artifact['members'],len(members)+1), 'saved capsule member count')
    witness_pin, audit_pin = (digest(members[n]) for n in ('comparison.json','audit.json'))
    require((o['comparison_sha256'],o['audit_sha256'])==(witness_pin,audit_pin)
            and (not retained or (witness_pin,audit_pin)==_MEMBER_PINS), 'immutable comparison and audit pins')
    c, a, static, q, pre = (read(members[n]) for n in
                            ('comparison.json','audit.json','admission.json','qualification.json','preflight.json'))
    reviewed = dict(passed=True, checked_samples=QUERIES, time_axes_admitted=True,
                    localization_status='unresolved', scientific_calls=0)
    require(c['schema']==OLD+'comparison-v1' and a['schema']==OLD+'audit-v1'
            and static['schema']==OLD+'admission-v1' and static['admitted'] is True
            and static['evaluated_grid'] is False and a['comparison_sha256']==witness_pin
            and equal(a['audit'],reviewed) and equal(o['independent_audit'],reviewed), 'bound passing saved audit')
    profile = 'retained' if retained else 'synthetic-qualification'
    require(c['data_profile']==profile and c['state_frame']==o['state_frame']==FRAME
            and c['query_time']==o['query_time']==TIME and c['position']=='m', 'saved profile, frame or units')
    for k in _FLAGS:
        require(equal(c[k],_FLAGS[k]), 'saved science flag: '+k)
    for k in (*_FLAGS,'state_frame','query_time','position','data_profile','parent_sha256','native_endpoint_words',
              'states','origin_position_m_hex','archive_members'):
        require(equal(c[k],a[k]) and equal(c[k],static[k]), 'saved receipt metadata: '+k)
    for word in _array(c['origin_position_m_hex'],3,'local origin'):
        _hex_word(word)
    counts = _array(c['states'],2,'history sizes')
    require(all(type(n) is int and n>0 for n in counts)
            and type(c['archive_members']) is int and c['archive_members']>0
            and (not retained or (counts==[21970,19363] and c['archive_members']==31)),
            'saved history/member counts')
    parent = o['pinned_inputs_sha256']
    require(type(parent) is dict and set(parent)==set(_ANCESTRY)
            and all(type(pin) is str and _HEX.fullmatch(pin) is not None for pin in parent.values())
            and (not retained or parent==_ANCESTRY)
            and (retained or all(parent[k]!=v for k,v in _ANCESTRY.items()))
            and parent==pre['pinned_inputs_sha256']
            and c['parent_sha256']==[parent[k] for k in list(_ANCESTRY)[:2]], 'pinned source and qualification identities')
    require(pre['admission_sha256']==digest(members['admission.json'])
            and pre['qualifier_sha256']==digest(members['qualification.json'])
            and q['qualified'] is True and equal(q['diagnostic_grid_evaluations'],0)
            and type(q['clock']) is dict and bool(q['clock']) and equal(q['clock'],c['clock']),
            'bound saved qualification and clock')
    if retained:
        require(o['runtime_sha256']==pre['runtime_sha256'] and o['measured_revision']==pre['revision']
                and o['qualification_revision']==pre['qualification_revision'], 'saved producer qualification identity')
    words = _array(c['native_endpoint_words'],2,'native endpoints')
    start,end = map(_hex_word,words)
    span = end-start
    require(QUERIES<span<=QUERIES+1 and words==o['native_endpoint_words_tdb_s_hex']
            and (not retained or words==CLOCK_WORDS), 'different native endpoint words/span')
    w = c['witness']
    endpoints = _array(w['endpoints'],2,'copied endpoints')
    for row,t in zip(endpoints,(Fraction(),span),strict=True):
        require(_rational(row['elapsed_s'])==t,'changed endpoint time')
        for states in _array(row['state_words'],2,'copied state pair'):
            vals = tuple(map(_hex_word,_array(states,7,'saved endpoint state')))
            require(vals[-1]>0,'saved endpoint mass')
    labels = _labels(w['samples'])
    old = w['localization']
    require(old['status']=='unresolved' and old['reason']=='no-recent-interior-below'
            and old['bracket_elapsed_s']==['0',str(span)] and old['first_grid_crossing_claim'] is False
            and old['first_above_run_elapsed_s']==[2698,2699,2700]
            and labels[2609]==('below',None) and all(labels[k-1]==('above',None) for k in (2698,2699,2700))
            and not any(labels[i:i+3]==(('above',None),)*3 for i in range(2697))
            and equal(old['earlier_unresolved_elapsed_s'],[i for i in range(1,2698) if labels[i-1][0]=='unresolved'])
            and all(equal(o['localization'][k],v) for k,v in old.items())
            and equal(o['localization']['last_prior_below_elapsed_s'],2610)
            and equal(o['localization']['anchor_gap_s'],88) and equal(o['localization']['anchor_gap_limit_s'],4),
            'saved endpoint-only localization')
    targets = tuple(_screen(w['samples'][i-1], i) for i in WINDOW)
    metadata = {'data_profile':profile,'parent_sha256':list(pins),'comparison_sha256':witness_pin,
                'prior_audit_sha256':audit_pin,'native_endpoint_words':words,'span_elapsed_s':str(span),
                'state_frame':FRAME,'query_time':TIME,'position':'m','grid_labels':QUERIES,
                'target_count':len(targets),'target_elapsed_s':[WINDOW.start,WINDOW.stop-1], **_FLAGS}
    return Grid(span,targets,labels),metadata


def qualify(path: Path, pin: str) -> None:
    """Admit a separately source-bound full E29.52 receipt, not a local partial run."""
    raw = regular(path)
    require(digest(raw)==pin,'immutable E29.52 qualification pin')
    q = read(raw)
    runtime = {name:digest(Path(__file__).with_name(name).read_bytes()) for name in _COLD_FILES}
    require(q['schema']==SCHEMA+'qualification-v1' and q['retained_ready'] is True
            and q['portable_passed'] is q['required_live_passed'] is q['artificial_only'] is True
            and q['retained_executed'] is False and q['runtime_sha256']==runtime
            and q['retained_input_pins']==list(RETAINED_PINS), 'E29.53 requires complete source-bound E29.52 qualification')
