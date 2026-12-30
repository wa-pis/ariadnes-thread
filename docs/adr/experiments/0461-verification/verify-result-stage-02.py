"""Read-only integrity, links and strict checks for the E47 result stage."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import unquote

ROOT = Path('/Users/agrudin/dev/my/ariadna')
OUT = Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/result-stage-verification-02')
ART = ROOT / 'docs/adr/experiments/0461-first-correction'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    OUT.mkdir(exist_ok=False)
    started = time.monotonic()
    qpath = ROOT / 'docs/adr/experiments/0460-qualification.json'
    assert sha(qpath) == '1cac46b48886640bb054ced68cbd1f08ad17d6b63e3fbeb18279688c2d541473'
    sources = json.loads(qpath.read_bytes())['proposal_sources']
    assert len(sources) == 181 and all(sha(ROOT / p) == h for p, h in sources.items())
    assert {p.relative_to(ROOT).as_posix() for p in (ROOT / 'src').rglob('*.py')} == set(sources)
    members = json.loads((ART / 'members.json').read_bytes())
    assert len(members) == 357
    assert {p.relative_to(ART).as_posix() for p in ART.rglob('*') if p.is_file()} == set(members) | {'members.json'}
    for name, item in members.items():
        original = Path(item['original']) if item['original'] is not None else (
            Path('/Users/agrudin/ariadna/e47-science-20261230/first-01/publication/docs/adr/experiments/0461-first-correction') / name)
        assert (ART / name).stat().st_size == original.stat().st_size == item['bytes']
        assert sha(ART / name) == sha(original) == item['sha256'], name
    files = subprocess.check_output(['/usr/bin/git', 'diff', '--name-only'], cwd=ROOT).decode().splitlines()
    files += ['docs/adr/0461-first-correction-result.md']
    links = []
    for name in files:
        path = ROOT / name
        for target in re.findall(r'\]\(([^)]+)\)', path.read_text()):
            if target.startswith(('http:', 'https:', 'mailto:', '#')):
                continue
            local = unquote(target.split('#', 1)[0]).strip('<>')
            assert local and (path.parent / local).exists(), (name, target)
            links.append([name, target])
    assert len((ROOT / 'CURRENT_STATE.md').read_text().splitlines()) < 60
    checks = []
    for name, argv in [('tracked-diff', ['/usr/bin/git', 'diff', '--check']),
                       ('strict', ['/opt/homebrew/bin/openspec', 'validate', 'refine-physical-trajectory', '--strict'])]:
        with (OUT / (name + '.stdout')).open('xb') as stdout, (OUT / (name + '.stderr')).open('xb') as stderr:
            child = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, check=False)
        checks.append({'argv': argv, 'returncode': child.returncode})
        assert child.returncode == 0
    result = {'schema': 'ariadna-e47-first-result-stage-verification-v1',
        'artifact_valid': True, 'source_count': 181, 'source_and_q_unchanged': True,
        'members_and_originals_verified': len(members), 'local_links_checked': links,
        'document_hashes': {name: sha(ROOT / name) for name in files}, 'checks': checks,
        'runtime_suites_rerun': False, 'native_calls': 0, 'claims_acquired': 0,
        'script_sha256': sha(Path(__file__)), 'elapsed_s': time.monotonic() - started}
    with (OUT / 'result.json').open('x') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'artifact_valid': True, 'members': len(members), 'links': len(links)}))


if __name__ == '__main__':
    main()
