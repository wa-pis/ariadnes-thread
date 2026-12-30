"""Saved T2 versus frozen final03 only; no producer/native/solver imports."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
RUN = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/run')
OUT = Path(__file__).parent
GATES = (10.0, 1e-4)
Q_SHA = '1cac46b48886640bb054ced68cbd1f08ad17d6b63e3fbeb18279688c2d541473'
PROPOSAL_SHA = 'e6fe742f8085ff043e01009b02b18f465a91334bc3a7ce68dc7c0d681e2b1fa3'


def encode(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def descriptor(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def rational(value: Fraction) -> dict[str, str]:
    return {'numerator': str(value.numerator), 'denominator': str(value.denominator)}


def scaled(row: dict[str, Any]) -> list[float]:
    words = row['residual']['signed_rL_minus_rR_vL_minus_vR_mass_kg_hex']
    return [float.fromhex(word) / GATES[i // 3] for i, word in enumerate(words[:6])]


def norms(values: list[float]) -> list[float]:
    return [math.hypot(*values[:3]), math.hypot(*values[3:])]


def main() -> None:
    paths = {
        'actual_observation': RUN / 'observations/case-00000000/observation.json',
        'actual_case': RUN / 'observations/case-00000000/case.json',
        'actual_resources': RUN / 'observations/case-00000000/resources.json',
        'actual_request': RUN / 'request.json',
        'actual_qualification': RUN / 'qualification.json',
        'observed_input': REPO / 'docs/adr/experiments/0460/observed-e46.json',
        'frozen_proposal': ROOT / 'optimization/cold-final-03/proposal/proposal.json',
        'frozen_first_study': ROOT / 'optimization/cold-final-03/first-proposal.json',
        'make_v9_report': ROOT / 'qualification/first-experiment-report-final/first-experiment-report.make-v9-campaign-pending.json',
        'resource_writer_source': REPO / 'src/space_nav/research_e41/continuation_store.py',
        'physical_gate_source': REPO / 'src/space_nav/research_e41/numerics.py',
        'affine_replay_source': REPO / 'src/space_nav/research_e47/optimization.py',
        'script': Path(__file__).resolve(),
    }
    pins = {key: descriptor(path) for key, path in paths.items()}
    actual, case, resources, request, q, inputs, record, first, report = (
        read(paths[key]) for key in (
            'actual_observation', 'actual_case', 'actual_resources', 'actual_request',
            'actual_qualification', 'observed_input', 'frozen_proposal',
            'frozen_first_study', 'make_v9_report'))
    proposed = record['proposal']
    assert pins['actual_qualification']['sha256'] == Q_SHA
    assert pins['frozen_proposal']['sha256'] == PROPOSAL_SHA
    assert request['qualification_sha256'] == Q_SHA and request['proposal_sha256'] == PROPOSAL_SHA
    assert q['inputs']['sources'] == q['proposal_sources'] == record['sources']
    assert q['proposal_runtime'] == record['runtime']
    assert case['raw_hex'] == proposed['domain_margins']['controls_and_phase_hex']
    assert actual['exact_context_sha256'] == case['context_sha256']
    assert actual['role'] == case['role'] == 'T2' and actual['status'] == 'complete'
    assert actual['error'] is None and actual['mass_pass'] is True
    assert actual['native_audit']['artifact_valid'] is True and actual['native_audit']['complete'] is True
    assert actual['attempted_arcs'] == 4399 and actual['native_audit']['attempted_arcs'] == 4398
    assert len(actual['left_boundaries']) == 4399
    assert actual['forward_source'] is None and actual['reused_native_arcs'] == 0
    assert proposed['admitted'] is True and proposed['radius'] == 1.5
    baseline = inputs['baseline']
    before, after = scaled(baseline), scaled(actual)
    before_norms, after_norms = norms(before), norms(after)
    reduced = [a - b for a, b in zip(before_norms, after_norms, strict=True)]
    scalar_gain = [baseline['residual'][key] - actual['residual'][key]
                   for key in ('position_m', 'speed_m_s')]
    actual_closed = [actual['residual'][key] <= gate
                     for key, gate in zip(('position_m', 'speed_m_s'), GATES, strict=True)]
    initial_closed = [baseline['residual'][key] <= gate
                      for key, gate in zip(('position_m', 'speed_m_s'), GATES, strict=True)]
    assert initial_closed == actual_closed == [False, False]
    blocks = []
    for i in range(2):
        forecast = proposed['fine_reductions'][i]
        floor = 5.0 * inputs['model']['noise'][i]
        quarter = 0.25 * forecast
        strict_noise = reduced[i] > floor
        quarter_pass = forecast > 0.0 and reduced[i] >= quarter
        blocks.append({
            'block': ('position', 'speed')[i], 'unit': ('m', 'm/s')[i],
            'before_scaled': before_norms[i], 'after_scaled': after_norms[i],
            'actual_reduction_scaled': reduced[i], 'actual_reduction_si': reduced[i] * GATES[i],
            'stored_scalar_reduction_si': scalar_gain[i],
            'gate_vs_scalar_reduction_si_difference': reduced[i] * GATES[i] - scalar_gain[i],
            'fine_forecast_reduction_si': forecast * GATES[i],
            'actual_over_fine_forecast': reduced[i] / forecast,
            'represented_ratio_exact': rational(Fraction(reduced[i]) / Fraction(forecast)),
            'quarter_forecast_si': quarter * GATES[i], 'five_noise_si': floor * GATES[i],
            'strict_noise_pass': strict_noise, 'quarter_forecast_pass': quarter_pass,
            'closed': actual_closed[i],
            'physical_progress_subgate_pass': actual_closed[i] or (strict_noise and quarter_pass),
        })
    forecasts: dict[str, Any] = {}
    offsets = [float.fromhex(word) for word in proposed['offset_hex']]
    predicted_vectors: dict[str, list[float]] = {}
    envelope = report['empirical_column_plus_5noise_si']
    fc_spread = report['fine_coarse_vector_spread_si']
    for level in ('fine', 'coarse'):
        # _build_observed retains the legacy aggregate matrix verbatim. Replay
        # optimization._affine exactly: separately rounded products, fsum, b+dot.
        predicted = [base + math.fsum(a * z for a, z in zip(row, offsets, strict=True))
                     for base, row in zip(before, inputs['model'][level], strict=True)]
        predicted_vectors[level] = predicted
        predicted_norms = norms(predicted)
        assert predicted_norms == proposed[level + '_norms']
        defect = [a - p for a, p in zip(after, predicted, strict=True)]
        defect_norm_si = [value * gate for value, gate in zip(norms(defect), GATES, strict=True)]
        forecasts[level] = {
            'predicted_residual_scaled_hex': [v.hex() for v in predicted],
            'predicted_residual_si_hex': [(v * GATES[i // 3]).hex() for i, v in enumerate(predicted)],
            'predicted_norms_si': [v * gate for v, gate in zip(predicted_norms, GATES, strict=True)],
            'predicted_gains_si': [v * gate for v, gate in zip(proposed[level + '_reductions'], GATES, strict=True)],
            'actual_over_predicted_gain': [a / p for a, p in zip(reduced, proposed[level + '_reductions'], strict=True)],
            'actual_minus_predicted_norms_si': [(a - p) * GATES[i] for i, (a, p) in enumerate(zip(after_norms, predicted_norms, strict=True))],
            'signed_actual_minus_affine_scaled_hex': [v.hex() for v in defect],
            'vector_forecast_error_norms_si': defect_norm_si,
            'vector_error_over_empirical_column_plus_5noise': [a / e for a, e in zip(defect_norm_si, envelope, strict=True)],
            'vector_error_over_fine_coarse_vector_spread': [a / e for a, e in zip(defect_norm_si, fc_spread, strict=True)],
        }
    matrix_difference = [math.fsum((a - b) * z for a, b, z in zip(fine, coarse, offsets, strict=True))
                         for fine, coarse in zip(inputs['model']['fine'], inputs['model']['coarse'], strict=True)]
    replayed_fc_spread = [v * gate for v, gate in zip(norms(matrix_difference), GATES, strict=True)]
    assert replayed_fc_spread == fc_spread
    affine_vector_subtraction_spread = [v * gate for v, gate in zip(norms([
        a - b for a, b in zip(predicted_vectors['fine'], predicted_vectors['coarse'], strict=True)]), GATES, strict=True)]
    diagonal = []
    for item in first['fresh_diagonal_screen']:
        diagonal.append(item | {
            'actual_gain_m_minus_diagnostic_gain_m': scalar_gain[0] - item['signed_diagonal_position_gain_m'],
            'actual_speed_m_s_minus_diagnostic_speed_m_s': actual['residual']['speed_m_s'] - item['signed_diagonal_speed_m_s'],
            'actual_over_diagnostic_position_gain': scalar_gain[0] / item['signed_diagonal_position_gain_m'],
        })
    assert resources['ephemeris_query_count'] is None
    value = {
        'schema': 'ariadna-e47-sealed-t2-vs-final03-diagnostic-v1',
        'scope': 'Sealed first T2 only; read-only metadata and standard-library arithmetic, not a new raw native audit or pair decision.',
        'inputs': pins, 'published_head': request['qualified_head'],
        'source_count': len(record['sources']), 'qualification_sha256': Q_SHA, 'proposal_sha256': PROPOSAL_SHA,
        'exact_controls_match': True, 'radius': 1.5,
        'actual': {key: actual[key] for key in ('role', 'profile', 'status', 'eligible', 'mass_pass', 'seam_pass', 'cutoff_reserve_kg', 'residual', 'attempted_arcs', 'reused_native_arcs', 'forward_source')},
        'actual_residual_scaled_hex': [v.hex() for v in after],
        'physical_gate_arithmetic': blocks,
        't2_progress_mass_eligibility_subgate_pass': all(v['physical_progress_subgate_pass'] for v in blocks) and actual['eligible'] and actual['cutoff_reserve_kg'] > 0.0 and actual['residual']['mass_kg'] <= 1e-6,
        'mass_gate_kg': 1e-6, 'fine_coarse_affine_forecast': forecasts,
        'empirical_screening': {key: report[key] for key in ('noise_si', 'empirical_column_envelope_si', 'empirical_column_plus_5noise_si', 'fine_coarse_vector_spread_si')} | {
            'spread_recipe': 'norm(fsum((fine-coarse)*offset)) per block, multiplied by SI gate; exactly replays retained report',
            'subtraction_of_rounded_affine_vectors_spread_si': affine_vector_subtraction_spread,
            'subtraction_recipe_rounding_difference_si': [a-b for a,b in zip(affine_vector_subtraction_spread,fc_spread,strict=True)]},
        'diagonal_hypotheses': diagonal,
        'observed_cost': {'fresh_forward_arcs': 4398, 'fresh_reverse_arcs': 1, 'total_fresh_native_arcs': 4399, 'reused_native_arcs': 0,
            'resources': resources, 'resource_scope': 'resources.json wall/process CPU deltas cover this observation through store audit/durable publication. RSS is this worker process lifetime high-water mark, not an isolated T2 peak; startup/admission/T3/final pair/observer costs are excluded. SPICE query count is unavailable.'},
        'interpretation': [
            'Both original blocks remain open. The represented T2 progress/mass/eligibility gate passes and can permit conditional independent T3; this is not pair acceptance or closure.',
            'Fine/coarse here are the two observed finite-difference response widths, not an actual new T2/T3 profile comparison. No T3 result is read by this diagnostic.',
            'The observed affine vector forecast errors exceed both empirical screening and fine/coarse directional spread by large factors. These quantities were screening diagnostics, not rigorous nonlinear error bounds; no bound violation or unique curvature cause is claimed.',
            'The retained diagonal-only hypotheses are closer in scalar position forecast but still miss actual residual. Their two widths extrapolate six/twelve measured half-widths and omit mixed/higher terms; this one T2 neither validates them nor identifies a seven-column Jacobian.',
            'Stored scalar norms and controller gate-normalized arithmetic differ by about 1.4 micrometers in position gain through rounding. Both are retained; physical ratio/quarter/noise checks use the exact controller arithmetic recipe.',
        ],
        'pair_accepted': False, 'accepted_center_promoted': False, 'learning_applied': False,
        'closure': False, 'physical_validation_claimed': False,
        't3_result_included': False, 'campaign_finished': False,
        'diagnostic_actions': {'solver_calls': 0, 'probes': 0, 'native_dispatches': 0, 'production_imports': 0, 'claims_created': 0, 'source_changes': 0, 'canonical_writes': 0},
    }
    assert pins == {key: descriptor(path) for key, path in paths.items()}
    assert not any(name.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'} for name in sys.modules)
    output = OUT / 'comparison.json'
    with output.open('xb') as stream:
        stream.write(encode(value))
    lines = [
        '# E47: sealed first T2 versus frozen final03 rho1.5',
        'T2 only. Conditional T3 is outside this snapshot; no pair acceptance, center promotion, learning or closure is claimed.',
        '| Quantity | Position, m | Speed, m/s |', '| --- | ---: | ---: |',
        f"| Actual final norm | {actual['residual']['position_m']!r} | {actual['residual']['speed_m_s']!r} |",
        f'| Actual scalar gain | {scalar_gain[0]!r} | {scalar_gain[1]!r} |',
        f"| Fine forecast gain | {forecasts['fine']['predicted_gains_si'][0]!r} | {forecasts['fine']['predicted_gains_si'][1]!r} |",
        f"| Fraction of fine forecast, controller arithmetic | {blocks[0]['actual_over_fine_forecast']!r} | {blocks[1]['actual_over_fine_forecast']!r} |",
        f"| Quarter fine forecast | {blocks[0]['quarter_forecast_si']!r} | {blocks[1]['quarter_forecast_si']!r} |",
        f"| Strict five-noise threshold | {blocks[0]['five_noise_si']!r} | {blocks[1]['five_noise_si']!r} |",
        f"| Fine affine vector error norm | {forecasts['fine']['vector_forecast_error_norms_si'][0]!r} | {forecasts['fine']['vector_forecast_error_norms_si'][1]!r} |",
        f"| Coarse affine vector error norm | {forecasts['coarse']['vector_forecast_error_norms_si'][0]!r} | {forecasts['coarse']['vector_forecast_error_norms_si'][1]!r} |",
        f'| Empirical column + five-noise screening | {envelope[0]!r} | {envelope[1]!r} |',
        f"| Fine vector error / screening | {forecasts['fine']['vector_error_over_empirical_column_plus_5noise'][0]!r} | {forecasts['fine']['vector_error_over_empirical_column_plus_5noise'][1]!r} |",
        f'| Fine/coarse predicted vector spread | {fc_spread[0]!r} | {fc_spread[1]!r} |',
        f"T2 status complete/eligible, reserve {actual['cutoff_reserve_kg']!r} kg, mass residual {actual['residual']['mass_kg']!r} kg. Its progress/mass/eligibility gate passes; both scalar closure gates remain open.",
        f"Observation cost: 4398 new forward + 1 reverse arcs, reused0; wall {resources['elapsed_s']!r} s, process CPU {resources['cpu_s']!r} s; process-lifetime RSS {resources['maximum_resident_set_size']!r} bytes. No whole invocation or independent T2 RSS peak is inferred.",
        '| Diagonal width | Diagnostic position gain, m | Diagnostic final speed, m/s | Actual minus diagnostic gain, m | Actual minus diagnostic speed, m/s |',
        '| --- | ---: | ---: | ---: | ---: |',
        *[f"| {d['width']} | {d['signed_diagonal_position_gain_m']!r} | {d['signed_diagonal_speed_m_s']!r} | {d['actual_gain_m_minus_diagnostic_gain_m']!r} | {d['actual_speed_m_s_minus_diagnostic_speed_m_s']!r} |" for d in diagonal],
        *value['interpretation'],
        f'[Pinned operands, words, exact represented ratios and scope]({output})',
    ]
    with (OUT / 'comparison.md').open('x') as stream:
        diagonal_start = next(i for i, line in enumerate(lines) if line.startswith('| Diagonal width'))
        diagonal_end = diagonal_start + 2 + len(diagonal)
        paragraphs = [*lines[:2], '\n'.join(lines[2:15]), *lines[15:diagonal_start],
                      '\n'.join(lines[diagonal_start:diagonal_end]), *lines[diagonal_end:]]
        stream.write('\n\n'.join(paragraphs) + '\n')
    members = {'schema': 'ariadna-e47-t2-comparison-members-v1', 'files': [descriptor(path) for path in (Path(__file__).resolve(), output, OUT / 'comparison.md')], 'all_inputs_unchanged': True, 'pair_accepted': False, 't3_result_included': False}
    with (OUT / 'members.json').open('xb') as stream:
        stream.write(encode(members))
    print(json.dumps({'comparison': descriptor(output), 'markdown': descriptor(OUT / 'comparison.md'), 'members': descriptor(OUT / 'members.json'), 't2_progress_subgate_pass': value['t2_progress_mass_eligibility_subgate_pass'], 'pair_accepted': False}, sort_keys=True))


if __name__ == '__main__':
    main()
