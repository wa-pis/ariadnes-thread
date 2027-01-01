"""Authenticate actual same-HEAD hosted CI operands; read-only, stdlib only.

No report, successful verdict, metadata, remote request or job is produced here.
Root must supply an actual reviewed verdict and original GitHub API response
bytes after final publication. Importing this file performs no validation/action.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

REPOSITORY = 'wa-pis/ariadnes-thread'
WORKFLOW_NAME = 'CI'
WORKFLOW_PATH = '.github/workflows/ci.yml'
WORKFLOW_SHA256 = '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae'
REQUIRED = {'Python quality': ('Lint', 'Validate every OpenSpec change and specification strictly'),
 'live regression': ('Collect and verify all four test inventories',
                     'Run complete required lane',
                     'Verify mandatory completion and reports'),
 'portable shard 1 regression': ('Collect and verify all four test inventories',
                                 'Run complete assigned portable shard',
                                 'Verify mandatory shard completion and reports'),
 'portable shard 2 regression': ('Collect and verify all four test inventories',
                                 'Run complete assigned portable shard',
                                 'Verify mandatory shard completion and reports'),
 'portable shard 3 regression': ('Collect and verify all four test inventories',
                                 'Run complete assigned portable shard',
                                 'Verify mandatory shard completion and reports'),
 'portable complete union': ('Download exact portable shard 1 evidence',
                             'Download exact portable shard 2 evidence',
                             'Download exact portable shard 3 evidence',
                             'Verify exact portable shard union and all four inventories'),
 'Python quality and scientific tests': ('Require explicit success of every mandatory job',)}


def safe(path: Path) -> Path:
    assert path.is_absolute() and '..' not in path.parts
    assert not any(p.is_symlink() for p in (path, *path.parents)), path
    return path


def sha(path: Path) -> str:
    safe(path)
    assert path.is_file(), path
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pin(path: Path) -> dict[str, str]:
    return {'path': str(safe(path)), 'sha256': sha(path)}


def original(repo: Path, value: Any) -> Path:
    assert type(value) is dict and set(value) == {'path', 'sha256'}
    assert type(value['path']) is str and type(value['sha256']) is str
    assert re.fullmatch('[0-9a-f]{64}', value['sha256'])
    path = safe(Path(value['path']))
    assert not path.is_relative_to(repo), 'CI evidence must remain external original bytes'
    assert pin(path) == value
    return path


def read(path: Path) -> dict[str, Any]:
    safe(path)
    value = json.loads(path.read_bytes())
    assert type(value) is dict, path
    return value


def git(repo: Path, *args: str) -> bytes:
    result = subprocess.run(['/usr/bin/git', '-C', str(repo), *args],
        stdin=subprocess.DEVNULL, capture_output=True, check=False,
        env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
    assert result.returncode == 0, (args, result.stderr)
    return result.stdout


def validate_ci(repo: Path, expected_head: str, verdict_descriptor: Any) -> dict[str, Any]:
    """Rehash root review/API bodies and all mandatory completed successful jobs."""
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
    safe(repo)
    assert type(expected_head) is str and re.fullmatch('[0-9a-f]{40}', expected_head)
    assert git(repo, 'rev-parse', '--show-toplevel') == (str(repo) + '\n').encode()
    assert git(repo, 'branch', '--show-current') == b'dev\n'
    assert git(repo, 'rev-parse', 'HEAD') == (expected_head + '\n').encode()
    assert git(repo, 'rev-parse', 'origin/dev') == (expected_head + '\n').encode()
    assert git(repo, 'status', '--porcelain=v1', '--untracked-files=all') == b''
    assert sha(repo / WORKFLOW_PATH) == WORKFLOW_SHA256
    assert git(repo, 'show', expected_head + ':' + WORKFLOW_PATH) == (repo / WORKFLOW_PATH).read_bytes()
    verdict = read(original(repo, verdict_descriptor))
    assert verdict['schema'] == 'ariadna-e47-hosted-ci-root-verdict-v1'
    assert verdict['passed'] is True
    assert verdict['repository'] == REPOSITORY
    assert verdict['workflow_name'] == WORKFLOW_NAME and verdict['workflow_path'] == WORKFLOW_PATH
    workflow_id = verdict['workflow_id']
    assert type(workflow_id) is int and workflow_id > 0
    assert verdict['published_head'] == expected_head
    run_id, attempt = verdict['run_id'], verdict['run_attempt']
    assert type(run_id) is int and run_id > 0 and type(attempt) is int and attempt > 0
    raw_run = verdict['run_metadata']
    run = read(original(repo, raw_run))
    assert run['id'] == run_id and run['run_attempt'] == attempt
    assert type(run['id']) is type(run['run_attempt']) is int
    assert run['repository']['full_name'] == run['head_repository']['full_name'] == REPOSITORY
    assert run['head_sha'] == expected_head and run['head_commit']['id'] == expected_head
    assert run['head_branch'] == 'dev' and run['event'] == 'push'
    assert run['name'] == WORKFLOW_NAME and run['path'] == WORKFLOW_PATH
    assert type(run['workflow_id']) is int and run['workflow_id'] == workflow_id
    assert run['status'] == 'completed' and run['conclusion'] == 'success'
    assert run['url'] == f'https://api.github.com/repos/{REPOSITORY}/actions/runs/{run_id}'
    assert run['html_url'] == f'https://github.com/{REPOSITORY}/actions/runs/{run_id}'
    assert run['jobs_url'] == run['url'] + '/jobs'

    pages = verdict['jobs_metadata']
    assert type(pages) is list and pages
    assert len({item['path'] for item in pages}) == len(pages)
    jobs: list[dict[str, Any]] = []
    for item in pages:
        page = read(original(repo, item))
        assert type(page['total_count']) is int and page['total_count'] == len(REQUIRED)
        assert type(page['jobs']) is list and page['jobs']
        assert all(type(row) is dict for row in page['jobs'])
        jobs.extend(page['jobs'])
    assert len(jobs) == len(REQUIRED)
    assert len({row['id'] for row in jobs}) == len(jobs)
    assert {row['name'] for row in jobs} == set(REQUIRED)
    job_ids: dict[str, int] = {}
    for row in jobs:
        assert type(row['id']) is int and row['id'] > 0
        assert row['run_id'] == run_id and row['run_attempt'] == attempt
        assert type(row['run_id']) is type(row['run_attempt']) is int
        assert row['head_sha'] == expected_head and row['head_branch'] == 'dev'
        assert row['workflow_name'] == WORKFLOW_NAME
        assert row['status'] == 'completed' and row['conclusion'] == 'success'
        assert row['url'] == f"https://api.github.com/repos/{REPOSITORY}/actions/jobs/{row['id']}"
        assert row['html_url'] == f"https://github.com/{REPOSITORY}/actions/runs/{run_id}/job/{row['id']}"
        steps = row['steps']
        assert type(steps) is list and all(type(step) is dict for step in steps)
        assert len({step['number'] for step in steps}) == len(steps)
        for name in REQUIRED[row['name']]:
            selected = [step for step in steps if step['name'] == name]
            assert len(selected) == 1
            assert selected[0]['status'] == 'completed' and selected[0]['conclusion'] == 'success'
        job_ids[row['name']] = row['id']

    review_descriptor = verdict['root_review']
    review = read(original(repo, review_descriptor))
    assert review['schema'] == 'ariadna-e47-hosted-ci-root-review-v1'
    assert review['reviewer_role'] == 'root' and review['metadata_origin'] == 'actual-github-actions-api'
    assert review['reviewed'] is review['passed'] is True
    for key in ('repository', 'workflow_name', 'workflow_path', 'workflow_id', 'published_head', 'run_id', 'run_attempt'):
        assert review[key] == verdict[key]
    assert review['workflow_sha256'] == WORKFLOW_SHA256
    assert review['run_metadata'] == raw_run and review['jobs_metadata'] == pages
    assert review['required_job_ids'] == job_ids
    # Return bindings to supplied original operands; do not manufacture a verdict.
    return {'schema': 'ariadna-e47-hosted-ci-binding-v1',
        'verdict': verdict_descriptor, 'root_review': review_descriptor,
        'repository': REPOSITORY, 'workflow_name': WORKFLOW_NAME,
        'workflow_path': WORKFLOW_PATH, 'workflow_id': workflow_id, 'workflow_sha256': WORKFLOW_SHA256,
        'published_head': expected_head, 'run_id': run_id, 'run_attempt': attempt,
        'run_metadata': raw_run, 'jobs_metadata': pages, 'required_job_ids': job_ids,
        'validator': pin(Path(__file__).resolve())}
