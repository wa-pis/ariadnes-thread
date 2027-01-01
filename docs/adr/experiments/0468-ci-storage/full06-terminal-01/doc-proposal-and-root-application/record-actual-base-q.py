"""Update five publication documents after actual successful Full06 retention."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path('/Users/agrudin/dev/my/ariadna')
WORK = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
Q_SHA = '3fd4bc47b1758ee54f10754901e14ba878acb44d8a2b42d6b38e9476a9efd6b7'


def main() -> None:
    qpath = REPO / 'docs/adr/experiments/0467-base-qualification.json'
    assert hashlib.sha256(qpath.read_bytes()).hexdigest() == Q_SHA
    process = json.loads((WORK / 'postfull-retention-readiness-06/retainer-process.process.json').read_bytes())
    assert process['raw_wait_status'] == process['returncode'] == 0
    assert process['stderr_sha256'] == hashlib.sha256(b'').hexdigest()
    changes = {
        'CURRENT_STATE.md': [
            ('Base/derived qualification retention, publication/actual remote, all seven hosted jobs and fresh scientific preflight remain pending.',
             'Base [Q0467-base](docs/adr/experiments/0467-base-qualification.json) `3fd4bc47…` is retained from these same-generation fixtures; derived all-seven qualification, publication/actual remote, all seven hosted jobs and fresh scientific preflight remain pending.'),
            ('The local Full06 PASS leaves the remaining retention, publication, hosted CI and scientific gates open.',
             'The local Full06 PASS and retained base Q leave derived retention, publication, hosted CI and scientific gates open.'),
        ],
        'docs/adr/0467-partition-portable-ci-with-an-exact-union.md': [
            ('qualification retention and hosted CI pending', 'base qualification retained; derived Q and hosted CI pending'),
            ('Base and derived qualification retention, publication, actual remote, all seven\nexact-head hosted jobs and fresh scientific preflight remain required.',
             'Base [Q0467-base](experiments/0467-base-qualification.json) `3fd4bc47…` is\nretained from the Full06 same-generation native fixtures. The retainer passed\nraw0/empty stderr in575.620968792s wall/558.717343s CPU, replayed saved receipts\nand consumed zero claims, with no scientific imports, native recollection or\nmission dispatch. Its last frozen gate preceded the first canonical write.\nDerived all-seven qualification, publication, actual remote, all seven exact-head\nhosted jobs and fresh scientific preflight remain required.'),
        ],
        'docs/adr/0468-preserve-independent-test-archives-with-cow.md': [
            ('qualification retention and hosted CI pending', 'base qualification retained; derived Q and hosted CI pending'),
            ('checks recorded below. Qualification retention, derived Q, publication,',
             'checks recorded below. Base Q is retained; derived Q, publication,'),
            ('- Base/derived qualification retention, publication/actual remote, all seven exact-head hosted jobs and a fresh scientific preflight remain pending.',
             '- Base [Q0467-base](experiments/0467-base-qualification.json) `3fd4bc47…` is retained; its575.620968792s wall/558.717343s CPU retainer passed raw0/empty stderr and the last frozen gate before writing. It replayed saved same-generation native receipts without scientific imports, native recollection, claim consumption or mission dispatch. Derived all-seven qualification, publication/actual remote, all seven exact-head hosted jobs and a fresh scientific preflight remain pending.'),
        ],
        'docs/adr/README.md': [
            ('Qualification retention, hosted CI and campaign continuation remain pending.',
             'Base qualification is retained; derived Q, hosted CI and campaign continuation remain pending.'),
            ('Qualification retention, all seven hosted jobs and campaign continuation remain pending.',
             'Base qualification is retained; derived Q, all seven hosted jobs and campaign continuation remain pending.'),
        ],
        'openspec/changes/refine-physical-trajectory/tasks.md': [
            ('Base/derived qualification retention, publication/actual remote, all seven exact-head hosted jobs and fresh scientific preflight remain pending;',
             'Base [Q0467-base](../../../docs/adr/experiments/0467-base-qualification.json) `3fd4bc47…` is retained with actual retainer raw0, saved native receipt replay and zero claim consumption/scientific imports. Derived all-seven qualification, publication/actual remote, all seven exact-head hosted jobs and fresh scientific preflight remain pending;'),
        ],
    }
    prepared = {}
    for name, pairs in changes.items():
        text = (REPO / name).read_text()
        for before, after in pairs:
            assert text.count(before) == 1, (name, before)
            text = text.replace(before, after)
        prepared[name] = text
    assert len(prepared['CURRENT_STATE.md'].splitlines()) < 60
    for name, text in prepared.items():
        (REPO / name).write_text(text)
    print(json.dumps({'updated': {name: hashlib.sha256((REPO / name).read_bytes()).hexdigest()
                                  for name in prepared}, 'base_Q': Q_SHA,
                      'new_science_or_derived_Q_claimed': False}, sort_keys=True))


if __name__ == '__main__':
    main()
