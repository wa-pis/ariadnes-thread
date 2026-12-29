"""Cold saved-only actual NativeBoundary.store assembly; grants no authority."""
from __future__ import annotations
import copy
import importlib.abc
import json
from pathlib import Path
import resource
import sys
import time

class NoScience(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname: str, path: object = None, target: object = None) -> None:
        if fullname.split('.')[0] in {'numpy', 'scipy', 'tudatpy', 'spiceypy'}:
            raise RuntimeError('saved-only assembly forbids scientific import: ' + fullname)

sys.meta_path.insert(0, NoScience())
from space_nav.research_e31.tnw_refusal_contract import encode, file_sha256
from space_nav.research_e36.trial import digest
from space_nav.research_e37.inputs import read
from space_nav.research_e41.continuation_store import FullObservations, baseline
from space_nav.research_e47 import native_entry, seed
from space_nav.research_e47 import __main__ as saved
from space_nav.research_native_epoch.ladder_entry import bridge

repo = Path('/Users/agrudin/dev/my/ariadna')
work = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
out = Path(sys.argv[1]).absolute()
proposal = Path(sys.argv[2]).resolve(strict=True)
out.mkdir()
started, cpu = time.monotonic(), time.process_time()
adapter = native_entry.NativeBoundary()
bundle, archive = adapter.saved(repo), adapter.archive(repo)
parent_root = Path('/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run')
parent_request, parent_base = read(parent_root/'request.json'), read(parent_root/'base.json')
authority = bridge(read(parent_root/'qualification.json')['terminal_bridge'], bundle)
report, rows = baseline(repo, bundle)
parent = FullObservations(parent_root, bundle, parent_base, archive, None, repo=repo,
    invocation=parent_request, bridge=authority, baseline_rows=rows,
    baseline_report=report, allow_incomplete_tail=True)
prefix_path = work/'custody/prefix-verdict.json'
seed_path = repo/'docs/adr/experiments/0460/observed-e46.json'
prefix, source = read(prefix_path), read(seed_path)
base = copy.deepcopy(parent_base)
sources = saved.sources(repo)
unqualified_pin = digest({'purpose': 'saved-only-native-shaped-assembly-no-authority', 'sources': sources})
base['manifest'].update(head=saved.head(repo), sources=sources, qualification_sha256=unqualified_pin)
resources = base['seed']['resources']
resources.update(source_sha256=digest(sources), qualification_sha256=unqualified_pin)
base['seed']['resources_sha256'] = digest(resources)
request = {'qualification_sha256': unqualified_pin, 'stage': 'E47-saved-only-assembly',
           'retained_execution_authorized': False}
review = seed.review_inputs(parent, prefix, source, base, request, authority)
review_path = out/'seed-review.json'
review_path.write_bytes(encode(review))
descriptor = lambda path: {'path': str(path), 'sha256': file_sha256(path)}
lineage = {'parent_run': str(parent_root), 'prefix': descriptor(prefix_path),
           'seed': descriptor(seed_path), 'seed_review': descriptor(review_path)}
q = {'lineage': lineage, 'proposal': descriptor(proposal), 'proposal_input': descriptor(seed_path),
     'proposal_sources': sources, 'proposal_runtime': saved.runtime()}
opened, initial = adapter.store(out/'readonly', repo, bundle, base, archive, None,
                                 request, authority, lineage)
proposed = native_entry.frozen_proposal(repo, q, initial, opened, base)
assert not (out/'readonly').exists()
assert initial['radius_hex'] == (1.5).hex()
result = {'schema': 'ariadna-e47-real-seed-cold-assembly-v1', 'passed': True,
    'actual_native_boundary_store': True, 'actual_open_seed': True,
    'actual_frozen_proposal': True, 'source_sha256': digest(sources),
    'proposal': descriptor(proposal), 'lineage': lineage,
    'initial_state_sha256': digest(initial), 'proposal_admitted': proposed['admitted'],
    'manufactured_new_qualification_is_authority': False,
    'retained_execution_authorized': False, 'physical_validation': False,
    'scientific_imports': sorted(set(sys.modules) & {'numpy', 'scipy', 'tudatpy', 'spiceypy'}),
    'native_dispatches': 0, 'elapsed_s': time.monotonic()-started,
    'cpu_s': time.process_time()-cpu,
    'maximum_resident_set_size_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(out/'result.json').write_bytes(encode(result))
print(json.dumps({k: v for k,v in result.items() if k != 'lineage'}, sort_keys=True))
