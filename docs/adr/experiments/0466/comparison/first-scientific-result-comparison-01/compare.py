"""Compare only the first committed attempt of the pinned actual Pareto run."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any

Record = dict[str, Any]
REPO = Path('/Users/agrudin/dev/my/ariadna')
OWNER = Path('/Users/agrudin/ariadna/e47-science-20261230/pareto-01')
RUN = OWNER / 'run'
PREREG = REPO / 'docs/adr/experiments/0465/first-physical-comparison-preregistration-01'
Q_SHA = '8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40'
SOURCE_SHA = 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de'
PROPOSAL_SHA = '12691ff0f2b91025c97e95e15bc2e9b34e22593699a461eb3156d69126489565'
SEED_SHA = 'e136e60df326ec6342a4a52335c5e1b837aba7ddd0cd211ca515845cede176e1'
HEAD = '6f523137e440defc64d8fa38eab77f4c5bedfa34'
INTENT_SHA = '02a501385b711a6a836f133abdfa801343fab77dd8e095d1f7503636c01db772'
PLAN_SHA = '325bab27f9d2ccdcf839f949156859ef249d13f799610d16c7b5e0f692ef1fcf'
COMPARISON_SHA = 'fb712f1a4494a2f7f6162be88e56c5556cfdfebbe4e1c8797394ce1725c41634'
WORDS_SHA = '8a68565048dcb409e7c6c0125ee89a5f935a985b9e84b75f4e458a181fcb80e1'
SIGNED = 'signed_rL_minus_rR_vL_minus_vR_mass_kg_hex'
INPUTS: Record = {}


def need(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def read(path: Path, expected: str | None = None) -> Record:
    need(path.is_absolute() and path.is_file(), 'missing actual file: ' + str(path))
    need(not any(part.is_symlink() for part in (path, *path.parents)), 'symlink operand')
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    need(expected is None or digest == expected, 'changed identity: ' + str(path))
    value: Any = json.loads(raw)
    need(type(value) is dict, 'JSON object required: ' + str(path))
    INPUTS[str(path)] = {'sha256': digest, 'bytes': len(raw)}
    return value


def word(value: object) -> Fraction:
    need(type(value) is str, 'binary64 hexadecimal word required')
    number = float.fromhex(value)
    need(math.isfinite(number), 'nonfinite saved word')
    return Fraction.from_float(number)


def vector(values: object, size: int) -> list[Fraction]:
    need(type(values) is list and len(values) == size, 'saved vector dimension differs')
    return [word(value) for value in values]


def numeric(value: object) -> float:
    need(type(value) in (int, float) and math.isfinite(value), 'finite numeric value required')
    return float(value)


def decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / Decimal(value.denominator)


def quantity(value: Decimal) -> Record:
    return {'value': float(value), 'decimal': str(value)}


def norms(values: list[Fraction]) -> list[Decimal]:
    need(len(values) == 6, 'six signed residual components required')
    return [decimal(sum((x * x for x in values[start:start + 3]), Fraction())).sqrt()
            for start in (0, 3)]


def signed(row: Record) -> list[Fraction]:
    return vector(row['residual'][SIGNED], 7)[:6]


def measured(row: Record, baseline: Record) -> Record:
    if row['status'] != 'complete':
        return {'status': row['status'], 'measurement': None, 'reason': row.get('error')}
    actual, original = norms(signed(row)), norms(signed(baseline))
    gains = [a - b for a, b in zip(original, actual, strict=True)]
    reserve = Decimal.from_float(numeric(row['cutoff_reserve_kg']))
    previous = Decimal.from_float(numeric(baseline['cutoff_reserve_kg']))
    return {'status': row['status'], 'profile': row['profile'],
        'recorded_residual_SI': {key: numeric(row['residual'][key])
                               for key in ('position_m', 'speed_m_s', 'mass_kg')},
        'signed_word_norms_SI': dict(zip(('position_m', 'speed_m_s'), map(quantity, actual))),
        'gains_SI': dict(zip(('position_m', 'speed_m_s'), map(quantity, gains))),
        'cutoff_reserve_kg': numeric(row['cutoff_reserve_kg']),
        'reserve_delta_kg_actual_minus_baseline': quantity(reserve - previous),
        'extra_fuel_used_kg_baseline_minus_actual_reserve': quantity(previous - reserve),
        'gain_arithmetic': '100-digit Decimal sqrt of exact stored signed binary64 residual words; distinct from subtraction of rounded scalar norm receipts.'}


def forecast_comparison(gains: Record, forecasts: Record) -> Record:
    output: Record = {}
    for resolution in ('fine', 'coarse'):
        output[resolution] = {}
        for metric, source_key in (('position_m', 'position_gain_m'), ('speed_m_s', 'speed_gain_m_s')):
            raw = forecasts[resolution][source_key]
            prediction = numeric(raw['midpoint_float'] if type(raw) is dict else raw)
            observed = Decimal(gains[metric]['decimal'])
            predicted = Decimal.from_float(prediction)
            output[resolution][metric] = {'forecast': prediction,
                'actual_minus_forecast': quantity(observed - predicted),
                'actual_over_forecast': quantity(observed / predicted) if predicted > 0 else None,
                'ratio_null_reason': None if predicted > 0 else 'forecast is not positive'}
    return output


def observation(ref: object, role: str, controls: object, baseline: Record,
                evidence: Record) -> tuple[Record, Record]:
    need(type(ref) is str and re.fullmatch(r'case-[0-9]{8,}', ref), 'fresh observation reference differs')
    rows = {}
    for filename in ('case.json', 'observation.json', 'resources.json'):
        relative = f'observations/{ref}/{filename}'
        need(type(evidence.get(relative)) is str, 'committed evidence pin missing: ' + relative)
        rows[filename] = read(RUN / relative, evidence[relative])
    case, row = rows['case.json'], rows['observation.json']
    need(case['role'] == row['role'] == role and case['raw_hex'] == controls,
         'actual controls or profile role changed')
    need(row['trial'] == case['trial'] and row['profile'] == baseline['profile'],
         'actual trial/profile identity changed')
    for key in ('attempted_arcs', 'reused_native_arcs'):
        need(type(row[key]) is int and row[key] >= 0, 'invalid actual arc counter')
    return row, rows


def compare() -> Record:
    registration = read(PREREG / 'comparison.json', COMPARISON_SHA)
    words = read(PREREG / 'saved-model-words.json', WORDS_SHA)
    point, = [item for item in registration['points'] if item['point'] == 'pareto-current']
    need(all(value is None for value in point['actual'].values()), 'preregistration was rewritten')
    q = read(RUN / 'qualification.json', Q_SHA)
    read(REPO / 'docs/adr/experiments/0465-qualification.json', Q_SHA)
    proposal = read(REPO / 'docs/adr/experiments/0465/proposal.json', PROPOSAL_SHA)
    seed = read(REPO / 'docs/adr/experiments/0465/accepted-e47-seed.json', SEED_SHA)
    read(OWNER / 'intent.json', INTENT_SHA)
    read(OWNER / 'supervisor/plan.json', PLAN_SHA)
    request, base, initial = (read(RUN / name) for name in ('request.json', 'base.json', 'initial.json'))
    need(request['qualified_head'] == HEAD and request['qualification_sha256'] == Q_SHA
         and request['proposal_sha256'] == PROPOSAL_SHA and request['lineage'] == q['lineage'],
         'actual run authority changed')
    need(request['ownership']['plan_sha256'] == PLAN_SHA
         and q['proposal']['sha256'] == PROPOSAL_SHA and q['lineage']['seed']['sha256'] == SEED_SHA,
         'actual proposal/seed/plan identity changed')
    sources = q['inputs']['sources']
    need(len(sources) == 184 and hashlib.sha256(encode(sources)).hexdigest() == SOURCE_SHA
         and {key: base['manifest'][key] for key in ('sources', 'runtime')} == q['inputs'],
         'actual frozen source/runtime differs')
    need(initial['center_hex'] == seed['center_hex'] == registration['baseline_accepted']['center_hex']
         and initial['model'] == seed['model'], 'actual baseline/model changed')
    need(seed['baseline']['residual'][SIGNED][:6] == words['baseline_signed_SI_hex']
         and point['offset_hex'] == proposal['proposal']['offset_hex']
         == words['point_offsets_hex']['pareto-current'], 'preregistered model/offset changed')
    for label, key in (('T2', 'baseline'), ('T3', 't3')):
        baseline = registration['baseline_accepted'][label]
        need(all(seed[key]['residual'][metric] == baseline[metric]
                 for metric in ('position_m', 'speed_m_s'))
             and seed[key]['cutoff_reserve_kg'] == baseline['cutoff_reserve_kg'],
             'accepted baseline differs')
    event_path = None
    event = None
    for path in sorted((RUN / 'events').glob('event-*.json')):
        if not re.fullmatch(r'event-[0-9]{8,}\.json', path.name):
            continue
        candidate = read(path)
        if candidate.get('kind') == 'attempt':
            event_path, event = path, candidate
            break
    need(event is not None and event_path is not None, 'no first committed attempt yet')
    need(event['candidate'] is not None, 'first attempt has candidate=null; no correction T2')
    need(event['proposal'] == proposal['proposal'], 'first actual proposal differs from preregistration')
    controls = point['represented_controls_and_phase_hex']
    row2, files2 = observation(event['candidate'], 'T2', controls, seed['baseline'], event['evidence'])
    need(files2['case.json']['frozen'] is None, 'T2 unexpectedly frozen to another observation')
    actual2 = measured(row2, seed['baseline'])
    actual3, row3, files3 = None, None, None
    t3_reason = ('cancelled before T3' if event.get('cancelled_before_t3') else
                 event['result'].get('refusal') or 'conditional T3 was not recorded')
    if event['t3'] is not None:
        row3, files3 = observation(event['t3'], 'T3', controls, seed['t3'], event['evidence'])
        need(files3['case.json']['frozen'] == row2['cutoff']
             == row3['frozen_cutoff_hex'], 'T3 does not use this actual T2 common cutoff')
        actual3, t3_reason = measured(row3, seed['t3']), None
    scalar, stable, defects = None, None, None
    if row2['status'] == 'complete':
        scalar = forecast_comparison(actual2['gains_SI'], point['primary_forecast_SI'])
        stable = forecast_comparison(actual2['gains_SI'], point['independent_SI_replay'])
        residual = signed(row2)
        origin = vector(words['baseline_signed_SI_hex'], 6)
        offset = vector(point['offset_hex'], 7)
        gates = vector(words['SI_row_gates_hex'], 2)
        defects = {}
        for resolution in ('fine', 'coarse'):
            matrix = [vector(row, 7) for row in words[resolution + '_gate_matrix_hex']]
            affine = [origin[i] + gates[i // 3] * sum((a * z for a, z in
                      zip(matrix[i], offset, strict=True)), Fraction()) for i in range(6)]
            defect = [a - p for a, p in zip(residual, affine, strict=True)]
            defects[resolution] = {'signed_actual_minus_affine_SI': [quantity(decimal(x)) for x in defect],
                'block_norms_SI': dict(zip(('position_m', 'speed_m_s'), map(quantity, norms(defect))))}
    unique = {event['candidate']: (row2, files2)}
    if row3 is not None:
        unique[event['t3']] = (row3, files3)
    costs = {ref: {'attempted_arcs': row['attempted_arcs'],
        'reused_native_arcs': row['reused_native_arcs'], 'forward_source': row.get('forward_source'),
        'resources': files['resources.json']} for ref, (row, files) in unique.items()}
    profile = event.get('profile')
    profile_summary = None
    if profile is not None:
        anchor = profile.get('profile_anchor') or {}
        profile_summary = {key: profile.get(key) for key in ('admitted', 'pass', 'reason', 'boundaries')}
        profile_summary.update({key: anchor.get(key) for key in ('left_profile_spread', 'right_profile_spread')})
    terminal: Record = {}
    for name, path, keys in (
        ('process', RUN / 'process.json', ('status', 'elapsed_s', 'cpu_s',
            'maximum_resident_set_size', 'preclaim_initial_admission_elapsed_s',
            'preclaim_initial_admission_cpu_s')),
        ('result', RUN / 'result.json', ('outcome', 'last_t2', 'last_t3',
            'last_center_hex', 'accepted_steps', 'orbit_closure', 'physical_validation')),
        ('observer_exit', OWNER / 'supervisor/observer-exit.json', ('raw_wait_status',
            'returncode', 'user_cpu_s', 'system_cpu_s', 'max_rss_bytes', 'time_ns',
            'monotonic_ns')),
    ):
        raw = read(path) if path.is_file() else None
        terminal[name] = {key: raw.get(key) for key in keys} if raw is not None else None
    observation_resources = [files['resources.json'] for _, files in unique.values()]
    resource_totals = {
        'elapsed_s_sum': sum(numeric(row['elapsed_s']) for row in observation_resources),
        'cpu_s_sum': sum(numeric(row['cpu_s']) for row in observation_resources),
        'process_high_water_RSS_bytes_max': max(numeric(row['maximum_resident_set_size'])
                                               for row in observation_resources),
    }
    return {'schema': 'ariadna-first-actual-pareto-result-comparison-v1',
        'observed_utc': datetime.now(timezone.utc).isoformat(), 'owner': str(OWNER),
        'run': str(RUN), 'head': HEAD, 'Q_sha256': Q_SHA, 'source184_sha256': SOURCE_SHA,
        'point': point['point'], 'event': str(event_path), 'T2': actual2, 'T3': actual3,
        'T3_null_reason': t3_reason, 'T2_primary_receipt_forecast_comparison': scalar,
        'T2_stable_SI_replay_forecast_comparison': stable,
        'T2_vector_model_defects': defects, 'first_attempt_unique_observation_costs': costs,
        'referenced_observation_resource_totals': resource_totals,
        'fresh_native_arc_attempts': sum(row['attempted_arcs'] for row, _ in unique.values()),
        'reused_native_arcs': sum(row['reused_native_arcs'] for row, _ in unique.values()),
        'cost_scope': 'Unique observations referenced by the first attempt only; solver/admission/refresh and whole-episode costs remain separate. Per-case RSS is cumulative process high-water, not incremental memory.',
        'actual_event': {'result': event['result'], 'profile': profile_summary,
            'outcome': event['outcome'], 'transition': event['transition'],
            'cancelled_before_t2': event.get('cancelled_before_t2'),
            'cancelled_before_t3': event.get('cancelled_before_t3')},
        'terminal_receipts': terminal, 'preregistered_other_points': [
            {'point': item['point'], 'forecast_SI': item['primary_forecast_SI'],
             'certificate': item['certificate'], 'actual': None}
            for item in registration['points'] if item['point'] != point['point']],
        'input_pins': INPUTS, 'reader_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'precision': 'Binary64 words lifted to exact Fraction for affine products/differences; norms and ratios use100-digit Decimal. Decimal strings are arithmetic representations, not physical accuracy. Recorded scalar norms are retained separately.',
        'limits': ['Saved-result comparison only; no native arc replay, maintained cold audit or independent acceptance verdict is performed.',
                   'Fine/coarse are T2 model resolutions, not physical T2/T3 profile labels.',
                   'Old published original had no correction T2 after certificate refusal; repaired legacy is a different numerical point.',
                   'Empirical even-response proxy/envelope are not physical error bounds; no final/unreset closure or campaign adequacy conclusion.'],
        'physical_or_unreset_closure_inferred': False,
        'tests_native_project_imports_claims_run_mutations': 0}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new JSON file directly beside this external reader')
    args = parser.parse_args()
    need(args.output.is_absolute() and args.output.parent.resolve(strict=True)
         == Path(__file__).parent.resolve() and not args.output.exists(), 'exclusive external output required')
    with localcontext() as context:
        context.prec = 100
        result = compare()
        encoded = encode(result)
    with args.output.open('xb') as stream:
        stream.write(encoded)
    print(json.dumps({'output': str(args.output), 'sha256': hashlib.sha256(encoded).hexdigest(),
                      'event': result['event'], 'T2_status': result['T2']['status'],
                      'T3_recorded': result['T3'] is not None}))


if __name__ == '__main__':
    main()
