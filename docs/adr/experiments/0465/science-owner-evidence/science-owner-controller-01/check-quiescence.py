"""Read-only actual final-birth/service/assertion check; no new launches."""
from pathlib import Path
import importlib.util
import json

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/Users/agrudin/dev/my/ariadna/scripts/e47_science_owner.py')
spec = importlib.util.spec_from_file_location('quiescence_science_owner', SOURCE)
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
out = ROOT / 'quiescence-01'
out.mkdir()
evidence = L.read(ROOT / 'diagnostic-evidence-02.json')
L.diagnostics(L.filepin(ROOT / 'diagnostic-evidence-02.json'), evidence['implementation'])
identities = {}
services = {}
for case, descriptor in evidence['cases'].items():
    report = L.read(L.verify(descriptor))
    intent = L.load_intent(L.verify(report['intent']), report['intent']['sha256'])
    run = Path(intent['output'])
    live = L.read(run / 'live-admission.json')
    completion = L.read(run / 'owner-completion.json')
    selected = {'native_owner': live['native_owner'], 'controller': live['controller'],
                'requester': intent['requester'], **completion['known']}
    if case == 'boundary':
        selected['control_observer'] = report['control']['observer']
        selected['control_worker'] = L.read(run.parent / 'control/worker-ready.json')['identity']
    for name, expected in selected.items():
        try:
            actual = L.identity(expected['pid'])
        except (OSError, ValueError):
            actual = None
        assert actual != expected, (case, name, actual)
        identities[case + '.' + name] = {'expected': expected, 'observed': actual,
            'same_exact_identity_alive': actual == expected}
    targets = {name: f"gui/{intent['runtime']['uid']}/{intent['label']}.{name}" for name in ('work', 'power')}
    if case == 'boundary':
        targets['control'] = report['control']['target']
    for name, target in targets.items():
        label = case + '-' + name
        code, raw = L.helpers().command(out, label, ['/bin/launchctl', 'print', target])
        saved = L.read(out / (label + '.process.json'))
        assert code == 113 and saved['raw_wait_status'] == 113 * 256
        services[label] = L.filepin(out / (label + '.process.json'))
code, raw = L.helpers().command(out, 'final-power', ['/usr/bin/pmset', '-g', 'assertions'])
assert code == 0
for name, value in identities.items():
    if name.endswith('.power'):
        assert ('pid ' + str(value['expected']['pid']) + '(').encode() not in raw
first = L.read(ROOT / 'diagnostic-boundary-01/requester/origin-ready.json')
try:
    first_actual = L.identity(first['pid'])
except (OSError, ValueError):
    first_actual = None
assert first_actual is None, ('failed attempt requester remains/reused; inspect', first_actual)
custody = L.read(ROOT / 'custody-after-02.json')
assert custody['sources'] == L.sources()
assert custody['implementation'] == evidence['implementation']
assert custody['permanent_claims'] == {
    str(path): L.filepin(path) for path in sorted(L.helpers().CLAIMS.rglob('*')) if path.is_file()}
report = {'identities': identities, 'service_receipts': services,
    'power_process': L.filepin(out / 'final-power.process.json'),
    'failed_attempt_requester': {'ready': first, 'observed': first_actual},
    'sources_count': len(L.sources()), 'custody_equal': True,
    'physical_integrations': 0, 'scientific_claims': 0}
L.put(out / 'report.json', report)
print(json.dumps({'report': L.filepin(out / 'report.json'), 'exact_births_gone': len(identities),
    'owned_services_absent': len(services), 'power_released': True, 'custody_equal': True}, sort_keys=True))
