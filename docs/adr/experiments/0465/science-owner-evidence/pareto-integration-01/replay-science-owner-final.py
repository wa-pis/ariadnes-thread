"""Root cold replay of exact final finite scientific-owner evidence only."""
import hashlib
import importlib.util
import json
from pathlib import Path

repo = Path('/Users/agrudin/dev/my/ariadna')
source = repo / 'scripts/e47_science_owner.py'
assert hashlib.sha256(source.read_bytes()).hexdigest() == '8283483d4cdaf055ea51d9de265a088cbe1f44de3a658ef4018821dcadcdc334'
evidence = Path('/Users/agrudin/ariadna/e47-implementation-20261229/science-owner-controller-01/diagnostic-evidence-02.json')
assert hashlib.sha256(evidence.read_bytes()).hexdigest() == 'd83e5629dab2fdc049d13f1a47608ed7d080430bf9b5b18407ff0ae7579f1c38'
spec = importlib.util.spec_from_file_location('root_final_science_owner', source)
assert spec is not None and spec.loader is not None
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)
installation = Path('/Users/agrudin/ariadna/e47-implementation-20261229/qualification-owner-installation-01')
controller.diagnostics(controller.filepin(evidence), controller.pins(installation))
print(json.dumps({'passed': True, 'controller_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                  'evidence': controller.filepin(evidence), 'scope': 'cold finite artificial lifecycle replay only',
                  'physical_integrations': 0, 'claims_consumed': 0}, sort_keys=True))
