"""Stage exact actual Q0464 inputs externally after all saved checks pass.

This stdlib-only copier does not qualify, launch, optimize, consume a claim,
import project code, or write the canonical checkout. The retained production
boundary remains responsible for rechecking these operands before any Q write.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
INTEGRATION = WORK / 'scoped-numerical-ci-integration-01'
ASSEMBLY = INTEGRATION / 'actual-seed-assembly-02'
COLD = INTEGRATION / 'cold-scoped-proposal-01'
VERIFIER = INTEGRATION / 'frozen-proposal-verification-01'
REVISION = WORK / 'scoped-successor-preparation-01/revision-04'
PARENT = Path('/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run')
SOURCE = 'b3e90d2a19c9179734c18caf7e5549e17f4e85d2f55c127ea45d427735243b2e'
RUNTIME = '981ee6a4b664c40522fcb9fce728e8b1e536a6d05fcf20af394454ba54d7a7d0'
PYTHON = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
ASSEMBLY_SHA = '1bbdc8e6401d9a7dd4cea59466be1e5c950043f2b0ebcee286b03affc0027961'
COLD_SHA = '2b00be83e887449b0ab200d0723fd916ff2880834e33c967e72d307f87d4045b'
RUN_SHA = '2002a8d7b04b4856cdcc89a767bce9c517b1e97872aba4f250a2e1f2e914f326'
GUARD_SHA = 'f19c4db9eb803f13c15e94e2bd129f89aa81838cbe16b6cb8699209206f4c205'
VERIFIER_SHA = '280c272412ef9d7a9b2a443be470c89e399c28196a7fed1c55ed8949371c9893'
FILES = {
    'accepted-e47-seed.json': (ASSEMBLY / 'accepted-e47-seed.json', 'e136e60df326ec6342a4a52335c5e1b837aba7ddd0cd211ca515845cede176e1'),
    'checked-prefix.json': (ASSEMBLY / 'checked-prefix.json', '7dad4b64e64b6cdb484b8f1ae9b325bf2be1607226763af2c62e95120a6dbcf2'),
    'seed-review.json': (ASSEMBLY / 'seed-review.json', '7e3aafd093282017c587bed882f52b757d0cc1cc4213bb3440df3e33ef828239'),
    'proposal.json': (COLD / 'proposal/proposal.json', '66253816f3eb3db23e23ef9ae2d26ed759b15ed62c685490ff45e76fdd395fcb'),
}
PARENT_CHECK = {'path': '/Users/agrudin/ariadna/e47-science-20261230/scoped-01/parent-check-01/receipt.json', 'sha256': '047cb876637c5d084c2b9962361213467de39dced81d4a91363cb634f58189ad'}
COUNTERSIGN = {'path': str(WORK / 'scoped01-cold-independent-review-01/report.json'), 'sha256': '5d0196d8c540925c0b32fa8fd76b11ac1c22e5a70e76995b71673dc80bdb82d5'}
LATEST = {'path': str(REPO / 'docs/adr/experiments/0463-scoped-response/authorization/user-request.txt'), 'sha256': '55c44ca29d489b255cac35d05cee183d27ddfffa539d3bf9b958ce6bc22383b6'}
STANDING = {'path': str(REPO / 'docs/adr/experiments/0460/authorization-update/user-request.txt'), 'sha256': '0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa'}


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')


def safe(path: Path) -> Path:
    assert path.is_absolute() and '..' not in path.parts
    assert not any(p.is_symlink() for p in (path, *path.parents)), path
    return path


def sha(path: Path) -> str:
    safe(path)
    assert path.is_file(), path
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pin(path: Path, expected: str | None = None) -> dict[str, str]:
    value = {'path': str(safe(path)), 'sha256': sha(path)}
    assert expected is None or value['sha256'] == expected, path
    return value


def descriptor(value: dict[str, str]) -> Path:
    assert set(value) == {'path', 'sha256'}
    path = safe(Path(value['path']))
    assert pin(path) == value
    return path


def read(path: Path) -> dict:
    safe(path)
    value = json.loads(path.read_bytes())
    assert type(value) is dict, path
    return value


def copy_exact(source: Path, target: Path, expected: str) -> dict:
    pin(source, expected)
    safe(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    copied = hashlib.sha256()
    size = 0
    with source.open('rb') as src, target.open('xb') as dst:
        while block := src.read(1024 * 1024):
            dst.write(block)
            copied.update(block)
            size += len(block)
    assert copied.hexdigest() == expected == sha(target) == sha(source)
    assert target.stat().st_size == source.stat().st_size == size
    return {'bytes': size, 'sha256': expected, 'original': pin(source, expected)}


def process(path: Path, expected_argv: list[str], expected_sha: str | None = None) -> dict:
    pin(path, expected_sha)
    value = read(path)
    assert value['argv'] == expected_argv
    assert value['exit_code'] == value['raw_wait_status'] == 0
    assert value['wall_s'] >= 0 and value['cpu_s'] >= 0 and value['maximum_rss_bytes'] > 0
    for name in ('stdout', 'stderr'):
        assert sha(path.parent / name) == value[name + '_sha256']
    spawn = read(path.parent / 'spawn.json')
    assert spawn['argv'] == expected_argv and spawn['pid'] == value['pid']
    return value


def main() -> None:
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='fresh external staging root under WORK')
    parser.add_argument('--verifier-result-sha256', required=True)
    parser.add_argument('--verifier-process-sha256', required=True)
    args = parser.parse_args()
    for value in (args.verifier_result_sha256, args.verifier_process_sha256):
        assert re.fullmatch('[0-9a-f]{64}', value)
    output = safe(args.output.absolute())
    assert output.is_relative_to(WORK) and not output.is_relative_to(REPO)
    assert not output.exists()
    assert all(not output.is_relative_to(p) for p in (ASSEMBLY, COLD, VERIFIER, REVISION))

    expected_sources = read(REVISION / 'expected-sources.json')
    sources = {str(p.relative_to(REPO)): sha(p) for p in sorted((REPO / 'src/space_nav').rglob('*.py'))}
    assert sources == expected_sources and len(sources) == 183
    assert hashlib.sha256(encode(sources)).hexdigest() == SOURCE
    static_pin = pin(ASSEMBLY / 'result.json', ASSEMBLY_SHA)
    cold_pin = pin(COLD / 'result.json', COLD_SHA)
    verifier_pin = pin(VERIFIER / 'result.json', args.verifier_result_sha256)
    pin(COLD / 'run.py', RUN_SHA)
    pin(COLD / 'guard.py', GUARD_SHA)
    pin(REVISION / 'verify-frozen-proposal.py', VERIFIER_SHA)
    static, cold, checked = (read(path) for path in (ASSEMBLY / 'result.json', COLD / 'result.json', VERIFIER / 'result.json'))
    assert static['schema'] == 'ariadna-e47-genuine-scoped-parent-static-v1'
    assert checked['schema'] == 'ariadna-e47-scoped-frozen-proposal-assembly-v1'
    assert cold['schema'] == 'ariadna-e47-real-cold-proposal-check-v1'
    assert static['passed'] is checked['passed'] is cold['passed'] is True
    assert static['candidate_sources_count'] == checked['source_count'] == 183
    assert static['candidate_sources_sha256'] == checked['source_sha256'] == cold['source_digest'] == SOURCE
    assert static['runtime_sha256'] == checked['runtime_sha256'] == RUNTIME
    assert static['initial_model_kind'] == checked['initial_model_kind'] == 'coordinate-observed'
    assert static['proposed_initial_action'] == checked['initial_action'] == 'frozen-proposal'
    assert static['initial_model_admitted'] is static['static_admitted'] is checked['proposal_admitted'] is True
    assert cold['sources_unchanged'] is True and cold['sources_before'] == cold['sources_after'] == sources
    assert cold['script_sha256'] == RUN_SHA and cold['guard_sha256'] == GUARD_SHA
    assert cold['input_path'] == str(FILES['accepted-e47-seed.json'][0])
    assert cold['input_sha256'] == FILES['accepted-e47-seed.json'][1]
    for value in (static, checked):
        assert value['scientific_imports'] == value['forbidden_import_attempts'] == []
        assert all(value[k] == 0 for k in ('native_dispatches', 'optimizer_calls', 'claims', 'canonical_writes'))
        assert all(value[k] is False for k in ('qualified', 'qualification_authority', 'retained_execution_authorized', 'physical_validation'))
    assert cold['physical_integrations'] == cold['claims_consumed'] == 0
    assert [r['mode'] for r in cold['records']] == ['static', 'propose', 'check']
    for mode, destination, record in zip(('static', 'propose', 'check'), (COLD / 'static.json', COLD / 'proposal', COLD / 'proposal'), cold['records'], strict=True):
        assert record['exit_code'] == record['raw_wait_status'] == 0
        assert record['command'] == [PYTHON, '-IB', str(COLD / 'guard.py'), mode, str(destination), str(REPO), cold['input_path'], cold['input_sha256'], '--radius', '1.5']
        pin(COLD / (mode + '.stdout'))
        pin(COLD / (mode + '.stderr'))
    assert read(COLD / 'check.stdout') == {'artifact_valid': True, 'admitted': True, 'physical_validation': False, 'retained_execution_authorized': False}
    assert read(COLD / 'static.json')['static_admitted'] is True
    assert checked['static_seed_result'] == static_pin
    assert checked['proposal'] == pin(FILES['proposal.json'][0], FILES['proposal.json'][1])
    assert static['lineage'] == checked['lineage'] == read(ASSEMBLY / 'lineage.json') == read(VERIFIER / 'lineage.json')
    assert static['lineage']['parent_run'] == str(PARENT)
    for key, name in (('seed', 'accepted-e47-seed.json'), ('prefix', 'checked-prefix.json'), ('seed_review', 'seed-review.json')):
        assert static['lineage'][key] == pin(*FILES[name])
    for directory in (ASSEMBLY, VERIFIER):
        before, after = read(directory / 'inputs-before.json'), read(directory / 'inputs-after.json')
        assert before == after and before['sources'] == sources
        assert hashlib.sha256(encode(before['runtime'])).hexdigest() == RUNTIME
    assert (ASSEMBLY / 'initial.json').read_bytes() == (VERIFIER / 'initial.json').read_bytes()
    seed = read(FILES['accepted-e47-seed.json'][0])
    assert seed['provenance']['parent_check'] == static['parent_check'] == PARENT_CHECK
    assert seed['provenance']['independent_saved_countersign'] == static['countersign'] == COUNTERSIGN
    for value in (PARENT_CHECK, COUNTERSIGN, LATEST, STANDING):
        descriptor(value)
    proposal = read(FILES['proposal.json'][0])
    assert proposal['sources'] == sources and proposal['input_sha256'] == FILES['accepted-e47-seed.json'][1]
    ledger = proposal['proposal']['solver_returns']
    assert {p.name for p in (COLD / 'proposal').iterdir()} == {'proposal.json'} | {f'return-{i:08d}.json' for i in range(len(ledger))}
    assert all((COLD / 'proposal' / f'return-{i:08d}.json').read_bytes() == encode(row) for i, row in enumerate(ledger))
    assert proposal['proposal']['admitted'] is proposal['proposal']['certificate']['passed'] is proposal['proposal']['certificate']['feasible'] is True
    assert proposal['proposal']['radius'] == 1.5 and proposal['proposal']['certificate']['tolerance'] == 1e-7
    cold_command = ['/usr/bin/caffeinate', '-i', PYTHON, '-IB', str(COLD / 'run.py'), str(FILES['accepted-e47-seed.json'][0])]
    verifier_command = ['/usr/bin/caffeinate', '-i', PYTHON, '-IB', str(REVISION / 'verify-frozen-proposal.py'), str(ASSEMBLY), str(FILES['proposal.json'][0]), str(VERIFIER)]
    cold_process = INTEGRATION / 'cold-proposal-process-01/process.json'
    verifier_process = INTEGRATION / 'frozen-proposal-process-01/process.json'
    process(cold_process, cold_command)
    process(verifier_process, verifier_command, args.verifier_process_sha256)

    # No destination is created until all supplied actual evidence passes above.
    output.mkdir()
    target = output / 'docs/adr/experiments/0464'
    files = {name: copy_exact(path, target / name, expected) for name, (path, expected) in FILES.items()}
    custody = {'schema': 'ariadna-e47-scoped-successor-input-custody-v1', 'source_digest': SOURCE,
        'initial_action': 'frozen-proposal', 'actual_static_result': static_pin,
        'actual_frozen_proposal_result': verifier_pin, 'files': files}
    with (target / 'input-custody.json').open('xb') as stream:
        stream.write(encode(custody))
    retained = {}
    evidence = [('actual-static-result.json', static_pin), ('actual-cold-result.json', cold_pin),
        ('actual-frozen-proposal-result.json', verifier_pin), ('actual-cold-process.json', pin(cold_process)),
        ('actual-verifier-process.json', pin(verifier_process, args.verifier_process_sha256)),
        ('parent-check-original.json', PARENT_CHECK), ('parent-check-independent-countersign.json', COUNTERSIGN),
        ('latest-user-request.txt', LATEST), ('standing-user-request.txt', STANDING)]
    for name, value in evidence:
        retained[name] = copy_exact(descriptor(value), output / 'evidence' / name, value['sha256'])
    assert {str(p.relative_to(REPO)): sha(p) for p in sorted((REPO / 'src/space_nav').rglob('*.py'))} == sources
    manifest = {'schema': 'ariadna-e47-scoped-input-staging-v1', 'passed': True,
        'source_count': 183, 'source_sha256': SOURCE, 'canonical_destination_relative': 'docs/adr/experiments/0464',
        'staged_files': {name: pin(target / name) for name in (*FILES, 'input-custody.json')},
        'original_evidence': retained, 'script': pin(Path(__file__).absolute()),
        'canonical_writes': 0, 'native_dispatches': 0, 'claims_consumed': 0,
        'qualification_authority': False, 'retained_execution_authorized': False,
        'physical_validation': False, 'raw_solver_returns_rewritten': False}
    with (output / 'result.json').open('xb') as stream:
        stream.write(encode(manifest))
    print(json.dumps({'passed': True, 'external_staging': str(output), 'result': pin(output / 'result.json'), 'canonical_writes': 0, 'qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
