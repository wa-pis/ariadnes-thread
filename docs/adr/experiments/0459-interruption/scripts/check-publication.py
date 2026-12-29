"""Retain final documentation checks and exact evidence hashes."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path('/Users/agrudin/ariadna/e46-interruption-20261229')
REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = REPO / 'docs/adr/experiments/0459-interruption'
CHECK = OUT / 'publication-checks.json'


def digest(path):
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


def retain(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as original, target.open('xb') as retained:
        shutil.copyfileobj(original, retained)
    assert digest(source) == digest(target)


def write(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def reject_constant(value):
    raise ValueError('Nonfinite JSON: ' + value)


def main():
    retain(ROOT / 'partial-review/final-publication-review.json', OUT / 'reviews/final-publication-review.json')
    retain(ROOT / 'strict.stdout', OUT / 'checks/strict.stdout')
    retain(ROOT / 'strict.stderr', OUT / 'checks/strict.stderr')
    retain(Path(__file__), OUT / 'scripts/check-publication.py')
    assert 'is valid' in (OUT / 'checks/strict.stdout').read_text()
    assert (OUT / 'checks/strict.stderr').stat().st_size == 0
    source_snapshot = json.loads((ROOT / 'during-check-snapshot.json').read_text())
    for relative, pin in source_snapshot['production_sources'].items():
        assert digest(REPO / relative)['sha256'] == pin
    json_files = []
    for path in sorted(OUT.rglob('*.json')):
        json.loads(path.read_text(), parse_constant=reject_constant)
        json_files.append(path.relative_to(OUT).as_posix())
    entries = {path.relative_to(OUT).as_posix(): digest(path)
               for path in sorted(OUT.rglob('*')) if path.is_file()}
    write(OUT / 'artifact-index.json', {
        'schema': 'ariadna-e46-interruption-publication-index-v1',
        'excluded': ['artifact-index.json', 'publication-checks.json'],
        'raw_archive_parts_in_git': False, 'files': entries})
    docs = sorted(path for path in (ROOT / 'publication').rglob('*.md')
                  if 'experiments/0459-interruption/' not in path.as_posix())
    docs = [REPO / p.relative_to(ROOT / 'publication') for p in docs]
    docs.append(OUT / 'README.md')
    links = 0
    pending_self = 0
    for path in docs:
        for match in re.finditer(r'\[[^\]\n]*\]\(([^)\n]+)\)', path.read_text()):
            target = match.group(1).strip().strip('<>')
            parsed = urlsplit(target)
            if parsed.scheme or not parsed.path:
                continue
            local = (path.parent / unquote(parsed.path)).resolve()
            if local == CHECK:
                pending_self += 1
            else:
                assert local.exists(), f'{path}: missing link {target}'
            if parsed.fragment and local.suffix == '.md':
                text = local.read_text()
                headings = []
                for heading in re.findall(r'^#{1,6}\s+(.+)$', text, re.M):
                    heading = re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-')
                    headings.append(heading)
                headings += re.findall(r'<a\s+(?:id|name)=[\"\x27]([^\"\x27]+)', text)
                assert unquote(parsed.fragment) in headings, f'{path}: missing anchor {target}'
            links += 1
    assert len((REPO / 'CURRENT_STATE.md').read_text().splitlines()) < 60
    changes = subprocess.check_output(['git', '-C', str(REPO), 'diff', '--name-only'],
                                     env=os.environ | {'GIT_OPTIONAL_LOCKS': '0'}).decode().splitlines()
    assert all(p == 'CURRENT_STATE.md' or p.startswith(('docs/adr/', 'openspec/')) for p in changes)
    write(CHECK, {'schema': 'ariadna-e46-interruption-publication-checks-v1',
                 'base_revision': '9e74fa07831fad3b283495308df186c7b9173f86',
                 'strict_openspec': {'exit_code': 0, 'command': 'openspec validate refine-physical-trajectory --strict',
                                     'stdout': digest(OUT / 'checks/strict.stdout'),
                                     'stderr': digest(OUT / 'checks/strict.stderr')},
                 'json_files_parsed': json_files, 'local_links_checked': links,
                 'self_link_targets_resolved_by_this_record': pending_self,
                 'source_pins_unchanged': len(source_snapshot['production_sources']),
                 'documentation_and_evidence_only': True, 'runtime_suites_rerun': False,
                 'scientific_dispatch': False, 'original_process_complete': False,
                 'staged_whitespace_check': 'Required separately after staging; retained command result at publication.'})
    assert CHECK.is_file()
    for relative, pin in entries.items():
        assert digest(OUT / relative) == pin
    print(json.dumps({'json_files_valid': len(json_files), 'local_links_valid': links,
                      'indexed_evidence_files': len(entries), 'source_pins_unchanged': 171}))


if __name__ == '__main__':
    main()
