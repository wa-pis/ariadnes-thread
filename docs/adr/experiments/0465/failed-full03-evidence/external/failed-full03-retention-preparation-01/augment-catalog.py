"""Add root's completed independent terminal review and Ruff02; external only."""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path):
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def replace(name, value):
    (HERE / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')


peer = BASE / 'full03-terminal-independent-review-01'
assert sha(peer / 'review.json') == 'e0dfc1f16fe066fcc54ebfd2d632e696bab5494bab4becc1158990ced45f02e7'
assert sha(peer / 'report-pins.json') == '3368a7911603df8a153e941bad8d14cc0d6e8b6c2b7772bb4e19f0e329762d4f'
spec = importlib.util.spec_from_file_location('external_failed_helper', HERE / 'retain-failed-full03.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
catalog = json.loads((HERE / 'versions/01/selected-members.json').read_text())
rows = catalog['members']
for row in rows:
    path = Path(row['source'])
    data = helper.screened(path)
    if path == HERE / 'retain-failed-full03.py':
        row.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    else:
        assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256']
added = [p for p in peer.iterdir() if p.is_file()]
added.extend(BASE / 'pareto-integration-01' / ('workflow-quality-final-02.' + suffix)
             for suffix in ('process.json', 'stdout', 'stderr'))
added.append(Path(__file__))
for path in sorted(added):
    data = helper.screened(path)
    rows.append({'source': str(path), 'destination': 'external/' + str(path.relative_to(BASE)),
                 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
assert len({r['destination'] for r in rows}) == len(rows)
catalog.update(members=sorted(rows, key=lambda r: r['destination']), member_count=len(rows),
               total_bytes=sum(r['bytes'] for r in rows),
               supplemental_scope='Full03 terminal independent review e0dfc1f1/report-pins3368a791, actual focused35 already selected, workflow-quality-final-02 raw receipts; earlier candidate version preserved under versions/01.')
replace('selected-members.json', catalog)
proposal = json.loads((HERE / 'versions/01/proposal.json').read_text())
proposal.update(catalog=desc(HERE / 'selected-members.json'), helper=desc(HERE / 'retain-failed-full03.py'),
    supplemental_completed_evidence={'independent_terminal_review': desc(peer / 'review.json'),
        'peer_report_pins': desc(peer / 'report-pins.json'),
        'postpatch_focused': desc(BASE / 'pareto-integration-01/watchdog-actual-focused-01.process.json'),
        'workflow_quality': desc(BASE / 'pareto-integration-01/workflow-quality-final-02.process.json')})
replace('proposal.json', proposal)
review = json.loads((HERE / 'versions/01/root-review.template.json').read_text())
review.update(helper=desc(HERE / 'retain-failed-full03.py'), catalog=desc(HERE / 'selected-members.json'),
              proposal=desc(HERE / 'proposal.json'))
replace('root-review.template.json', review)
print(json.dumps({'external_catalog_updated': True, 'member_count': len(rows), 'total_bytes': catalog['total_bytes'],
                  'catalog': desc(HERE / 'selected-members.json'), 'helper': desc(HERE / 'retain-failed-full03.py'),
                  'proposal': desc(HERE / 'proposal.json')}))
