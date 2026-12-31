"""Export explicit-context SI comparisons without merging physical centers."""
import csv
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
report=json.loads((OUT/'report.json').read_text())
extension=json.loads((OUT/'new-default-independent-extension.json').read_text())
new_e46=json.loads((OUT/'measured-e46-new-default-comparison-03.json').read_text())
old=json.loads(Path('/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460-qualification/cold-saved/comparison.json').read_text())
first=json.loads((OUT/'retained-first-e46-center-proposal-independent-audit.json').read_text())
fields=['matrix_context','scope','algorithm','radius','production_admitted','original_caps_pass',
        'position_fine_gain_m','position_coarse_gain_m','speed_fine_gain_m_s','speed_coarse_gain_m_s',
        'physical_validation','reason']
rows=[]
for name,a in dict(report['algorithm_comparisons'],**{'new-E47-default':extension['new_selector']}).items():
    g=a['fine_coarse_gains_SI']
    admitted=({'old-E47-published':False,'repaired-E47-unpublished':True,'new-E47-default':True}.get(name,''))
    rows.append(dict(zip(fields,['current-scoped-center','measured axes 3/4/6',name,.125,admitted,
        a['original_gate_caps_pass'],g['fine'][0],g['coarse'][0],g['fine'][1],g['coarse'][1],False,
        'diagnostic control/objective' if admitted=='' else 'saved affine proposal only'])))
for record in new_e46['records']:
    p=record.get('proposal',{})
    rows.append(dict(zip(fields,['historical-E46-center','measured full seven controls',record['method'],record['radius'],
        p.get('admitted',False),all(p.get('block_predictions_pass',[False])),
        record.get('fine_forecast_position_gain_m',''),record.get('coarse_forecast_position_gain_m',''),
        record.get('fine_forecast_speed_gain_m_s',''),record.get('coarse_forecast_speed_gain_m_s',''),False,
        p.get('reason') or record.get('error') or 'saved affine proposal only'])))
for record in old['records']:
    if record['method']!='E47':continue
    p=record['proposal']
    rows.append(dict(zip(fields,['historical-E46-center','measured full seven controls','original-E47',record['radius'],p['admitted'],
        all(p['block_predictions_pass']),p['fine_reductions'][0]*10,p['coarse_reductions'][0]*10,
        p['fine_reductions'][1]*1e-4,p['coarse_reductions'][1]*1e-4,False,'authenticated retained comparison'])))
p=first['proposal']
rows.append(dict(zip(fields,['historical-E46-center','measured full seven controls','original-E47',1.5,p['admitted'],
    all(p['block_predictions_pass']),first['fine_forecast_position_gain_m'],first['coarse_forecast_position_gain_m'],
    first['fine_forecast_speed_gain_m_s'],first['coarse_forecast_speed_gain_m_s'],False,'authenticated retained first proposal'])))
with (OUT/'algorithm-comparison-SI.csv').open('w',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
