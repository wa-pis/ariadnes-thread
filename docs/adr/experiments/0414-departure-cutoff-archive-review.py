"""Reproduce ADR0414 from repository root with standard-library Python only."""
from fractions import Fraction
from hashlib import sha256
import json
from math import sqrt, ulp
from pathlib import Path
from zipfile import ZipFile

MEMBER_COUNTS: dict[str, int] = {}
ROOT = Path('docs/adr/experiments')
PINS = {
    '0407-fixed-origin-precision': (
        '27ad69f3d8769a7df2fd2f99dc7dba3515ab55b5cad9355bd3cc28ab502fd1da',
        'b92641831f6c3a41e946eb291786c5cf31f6ea5f2f6cfd0ba25eb9cad5cec28f',
    ),
    '0409-step-refinement': (
        '1b538ac02c9bc814d53c6298e1650ca412f7109b90cad5b58aac911e41a33aee',
        '4c708d711c0d161a4547536a0a3b30fcdc1b996e62011695f31d59e82791c6dc',
    ),
    '0413-cutoff-state-coast': (
        '14cd6e817a1cac35404e07356265324ab921c8658b367f148dc537411f29716c',
        'e189d97f566a4a8cfbe8cbcb0d70dc931d6479bfcaee06aed2f6b116a6d74707',
    ),
}


def word(value: str) -> Fraction:
    return Fraction(float.fromhex(value))


def archive(stem: str) -> tuple[dict, dict[str, bytes]]:
    summary_raw = (ROOT / f'{stem}-outcome.json').read_bytes()
    summary = json.loads(summary_raw)
    path = ROOT / f'{stem}-evidence.zip'
    expected = PINS[stem]
    assert (sha256(summary_raw).hexdigest(), sha256(path.read_bytes()).hexdigest()) == expected
    assert summary['evidence']['sha256'] == expected[1]
    with ZipFile(path) as z:
        names = z.namelist()
        pins = json.loads(z.read('manifest.json'))['members']
        assert len(set(names)) == len(names) == summary['evidence']['members']
        assert set(names) == set(pins) | {'manifest.json'}
        members = {name: z.read(name) for name in pins}
    for name, raw in members.items():
        assert {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} == pins[name]
    assert summary['process_passed'] is True and summary['first_error'] is None
    MEMBER_COUNTS[stem] = len(names)
    return summary, members


def select(stem: str, selected: tuple[int, int], row_ids: tuple[int, int], profile: str) -> tuple[dict, dict]:
    summary, members = archive(stem)
    result = json.loads(members['run/science/result.json'])
    audit = json.loads(members['run/science/audit.json'])
    completion = json.loads(members['run/science/completion.json'])
    assert audit['passed'] is completion['passed'] is True
    assert completion['audit_sha256'] == sha256(members['run/science/audit.json']).hexdigest()
    assert completion['result_sha256'] == audit['result_sha256'] == sha256(members['run/science/result.json']).hexdigest()
    assert all(packet['repeats_exact'][profile] is True for packet in (summary, result, audit))
    rows = []
    for index, row_id in zip(selected, row_ids, strict=True):
        ref = f'records/{index:012}.json'
        raw = members[f'run/science/{ref}']
        assert {'path': ref, 'sha256': sha256(raw).hexdigest()} in result['rows']
        record = json.loads(raw)
        row = record['payload']['row']
        assert record['sequence'] == index and row['id'] == row_id
        assert row['outcome'] == 'completed' and row['actual_profile'] == profile
        assert row['boundary_labels'][:2] == ['departure-ignition', 'departure-cutoff']
        rows.append(row)
    a, b = rows
    for key in ('origin_ledger', 'boundary_states_si', 'boundary_epochs_tdb_s', 'boundary_masses_kg', 'accepted_step_trace'):
        assert a.get(key) == b.get(key), key
    return a, json.loads(members['run/science/plan.json'])


def delta(minuend: tuple[Fraction, ...], subtrahend: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    return tuple(a - b for a, b in zip(minuend, subtrahend, strict=True))


def canonical(row: dict, boundary: int) -> tuple[Fraction, ...]:
    return tuple(map(Fraction, (*row['boundary_states_si'][boundary], row['boundary_masses_kg'][boundary])))


def metric(vector: tuple[Fraction, ...]) -> dict:
    return {
        'signed_delta_fraction_si': list(map(str, vector)),
        'position_norm_m': sqrt(sum(v*v for v in vector[:3])),
        'velocity_norm_m_s': sqrt(sum(v*v for v in vector[3:6])),
        'mass_delta_kg': float(vector[6]) if len(vector) == 7 else None,
    }


a, plan2 = select('0407-fixed-origin-precision', (9, 11), (4, 5), 'precision-fixed-origin-rkdp87-t2-v1')
b, plan3 = select('0409-step-refinement', (1, 3), (0, 1), 'precision-fixed-origin-rkdp87-t3-v1')
for key in ('parent', 'controls_hex', 'parameters_hex', 'phase_hex', 'origin_mode', 'environment_inventory'):
    assert a[key] == b[key], key
for key in ('q_hex', 'raw_z_hex', 'controls_hex', 'phase_hex', 'target_state_si', 'units'):
    assert plan2[key] == plan3[key], key
x, y = (row['origin_ledger']['arcs'][0] for row in (a, b))
settings = [row['settings']['departure-burn'] for row in (a, b)]
assert set(k for k in settings[0] if settings[0][k] != settings[1][k]) == {'initial_step_s', 'maximum_step_s'}
for key in ('arc', 'origin_name', 'origin_position_m_hex', 'initial_epoch_tdb_s_hex', 'initial_local_state_si_hex', 'terminal_epoch_tdb_s_hex'):
    assert x[key] == y[key], key
assert x['arc'] == 'departure-burn' and x['origin_name'] == 'AriadnaResearchOrigin0'
origin = tuple(map(word, x['origin_position_m_hex']))
local_ends = []
for row, arc in ((a, x), (b, y)):
    for index, epoch_key, words in ((0, 'initial_epoch_tdb_s_hex', 'initial_local_state_si_hex'), (1, 'terminal_epoch_tdb_s_hex', 'terminal_local_state_si_hex')):
        assert float.fromhex(arc[epoch_key]) == row['boundary_epochs_tdb_s'][index]
        state = tuple(map(word, arc[words]))
        restored = tuple(Fraction(float(pos + off)) for pos, off in zip(origin, state[:3], strict=True)) + state[3:]
        assert restored == canonical(row, index)
    coast = row['origin_ledger']['arcs'][1]
    assert coast['initial_epoch_tdb_s_hex'] == arc['terminal_epoch_tdb_s_hex']
    assert list(map(word, coast['origin_position_m_hex'])) == list(canonical(row, 1)[:3])
    assert coast['initial_local_state_si_hex'][:3] == ['0x0.0p+0']*3
    assert tuple(map(word, coast['initial_local_state_si_hex'][3:])) == canonical(row, 1)[3:]
    local_ends.append(tuple(map(word, arc['terminal_local_state_si_hex'])))
start = delta(canonical(b, 0), canonical(a, 0))
local_end = delta(local_ends[1], local_ends[0])
ssb_end = delta(canonical(b, 1), canonical(a, 1))
rounding = delta(ssb_end, local_end)
assert not any(start) and not any(rounding[3:])
assert 'accepted_step_trace' not in a
trace = b['accepted_step_trace']['arcs'][0]
intervals = trace['intervals_s_hex']
span = word(x['terminal_epoch_tdb_s_hex']) - word(x['initial_epoch_tdb_s_hex'])
assert trace['arc'] == x['arc'] and trace['initial_epoch_tdb_s_hex'] == x['initial_epoch_tdb_s_hex']
assert trace['terminal_epoch_tdb_s_hex'] == x['terminal_epoch_tdb_s_hex']
assert len(intervals) == trace['interval_count'] and trace['save_frequency_in_steps'] == 1
assert word(trace['native_span_s_hex']) == span
assert word(trace['maximum_interval_s_hex']) == max(map(word, intervals)) == Fraction(settings[1]['maximum_step_s'])
assert trace['native_start_error_s_hex'] == trace['native_final_error_s_hex'] == '0x0.0p+0'
assert set(trace) == {'arc', 'initial_epoch_tdb_s_hex', 'interval_count', 'intervals_s_hex', 'maximum_interval_s_hex', 'minimum_interval_s_hex', 'native_final_error_s_hex', 'native_span_s_hex', 'native_start_error_s_hex', 'save_frequency_in_steps', 'terminal_epoch_tdb_s_hex'}
prior, _ = archive('0413-cutoff-state-coast')
for name, row in (('replay-control', a), ('switched-cutoff', b)):
    entry = prior['entries'][name]
    state = tuple(map(word, entry['initial_local_state_si_hex']))
    pos = tuple(Fraction(float(word(o) + s)) for o, s in zip(entry['origin_position_m_hex'], state[:3], strict=True))
    assert pos + state[3:] == canonical(row, 1)
    assert entry['initial_epoch_tdb_s_hex'] == x['terminal_epoch_tdb_s_hex']
print(json.dumps({
    'schema': 'ariadna-0414-departure-cutoff-archive-review-v1',
    'pinned_outcome_and_zip_sha256': PINS,
    'members_verified_including_manifests': sum(MEMBER_COUNTS.values()),
    'selected_and_repeat_ids': {'T2': [4, 5], 'T3': [0, 1]},
    'departure_origin_m_hex': x['origin_position_m_hex'],
    'initial_tdb_s_hex': x['initial_epoch_tdb_s_hex'], 'cutoff_tdb_s_hex': x['terminal_epoch_tdb_s_hex'],
    'commanded_duration_s': float.fromhex(a['controls_hex'][2]),
    'terminal_projected_ulp_s': ulp(float.fromhex(x['terminal_epoch_tdb_s_hex'])),
    'one_label_ulp_times_t2_cutoff_speed_m': ulp(float.fromhex(x['terminal_epoch_tdb_s_hex'])) * sqrt(sum(v*v for v in canonical(a, 1)[3:6])),
    'span_s': float(span), 'span_s_fraction': str(span),
    'ignition_canonical': metric(start), 'cutoff_local': metric(local_end), 'cutoff_canonical': metric(ssb_end),
    'cutoff_add_back_rounding_difference': metric(rounding),
    'archived_native_coepoch_certificate': False,
    't3_departure_interval_count': len(intervals), 't3_first_accepted_step_s': float.fromhex(intervals[0]), 't3_largest_accepted_step_s': float.fromhex(trace['maximum_interval_s_hex']),
    'paired_interior_states_available': False, 'joined_E29_44_cutoffs': True,
    'spice_queries': 0, 'integrations': 0,
}, indent=2, sort_keys=True, allow_nan=False))
