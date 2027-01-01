"""Finite read-only reconstruction of completed two-cohort CoW operations."""
import hashlib
import json
import stat
import time
from pathlib import Path

B = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
P = B / 'full05-closed-fixture-cow-preparation-01'
O = Path(__file__).parent
PY = '/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12'
checks = []
pins = {}
IDENTITY = ('path', 'dev', 'ino', 'ctime_ns', 'birthtime_ns', 'size', 'sha256', 'preserved', 'nlink', 'blocks')


def check(name, value):
    if not value:
        raise AssertionError(name)
    checks.append(name)


def descriptor(path):
    path = Path(path)
    st = path.lstat()
    check('regular evidence ' + str(path), stat.S_ISREG(st.st_mode) and not path.is_symlink())
    data = path.read_bytes()
    d = {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    pins[str(path)] = d
    return d


def verify(d):
    check('evidence pin ' + d['path'], descriptor(d['path']) == {k: d[k] for k in ('path', 'bytes', 'sha256')})


def read(path):
    descriptor(path)
    return json.loads(Path(path).read_text())


def same(a, b):
    return all(a[k] == b[k] for k in IDENTITY)


def meta(row):
    held = row['preserved']
    xattrs = held['xattrs_hex']
    return {**held, 'xattrs_hex': {k: v for k, v in xattrs.items() if k != 'com.apple.provenance'}, 'provenance_present': 'com.apple.provenance' in xattrs}


def lstat_matches(row):
    p = Path(row['path'])
    st = p.lstat()
    current = {'dev': st.st_dev, 'ino': st.st_ino, 'size': st.st_size, 'nlink': st.st_nlink, 'ctime_ns': st.st_ctime_ns, 'birthtime_ns': round(st.st_birthtime * 1_000_000_000), 'blocks': st.st_blocks, 'mode': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid, 'mtime_ns': st.st_mtime_ns, 'flags': st.st_flags}
    expected = {**{k: row[k] for k in ('dev', 'ino', 'size', 'nlink', 'ctime_ns', 'birthtime_ns', 'blocks')}, **{k: row['preserved'][k] for k in ('mode', 'uid', 'gid', 'mtime_ns', 'flags')}}
    return stat.S_ISREG(st.st_mode) and not p.is_symlink() and current == expected


def check_births(value, known, label):
    check('saved six original births absent ' + label, value['all_original_six_births_absent'] and len(value['rows']) == 6 and {x['role'] for x in value['rows']} == set(known) and all(x['pid'] == known[x['role']]['pid'] and x['expected_birth'] == known[x['role']]['birth'] and x['observed_birth'] is None and x['state'] == 'ESRCH' and x['query_returned_bytes'] == 0 and x['query_errno'] == 3 and x['same_original_birth_alive'] is False for x in value['rows']))
    advisory = value['advisory_descendant_pids_absent']
    check('advisory three absence without invented births ' + label, [(x['role'],x['pid']) for x in advisory] == [('conda',19243),('conda_shell',19244),('pytest',19263)] and all(x['historical_birth_not_saved'] is True and x['state'] == 'ESRCH' and x['query_errno'] == 3 and x['query_returned_bytes'] == 0 for x in advisory))


source_review = B / 'full05-closed-fixture-cow-independent-review-01/report.json'
check('independent source review exact', descriptor(source_review)['sha256'] == 'f24bd949073d9977335eaf35657d59fca04fa0c75e639232a4c187fb15d0b2a7')
previous = read(source_review)
check('prior source review passed', previous['passed'] and previous['all15_nonmain_functions_ast_identical'])
catalog = read(P / 'members.json')
for d in catalog['members']:
    verify(d)
old = read(P / 'current-29-pins.json')['rows']
proposal = read(P / 'cohort-proposal.json')
protected = read(P / 'protected-before.json')['rows']
for d in protected:
    verify(d)
check('215 protected originals', len(protected) == 215)
full = B / 'numerical-ci-qualification-20261231-05'
completion = read(full / 'owner-completion.json')
known = {**completion['known'], 'native_owner': completion['native_owner'], 'controller': completion['controller'], 'make': read(full / 'workload-start.json')['identity']}
check('genuine closed failed Full05', completion['success'] is False and completion['cancelled'] is False and completion['power_assertion_released'] is True and not any(completion['final_same_identities'].values()) and all(x['print_after'] == 113 for x in completion['cleanup']))
A = B / 'full05-closed-fixture-cow-actual-01'
known_doc = read(P / 'known-full05-births.json')
check('known six actual identities grounded', known_doc['known'] == known)
births = read(A / 'births-after-final-hash.json')
check_births(read(A / 'births-before-final-hash.json'), known, 'before author final hash')
check_births(births, known, 'after author final hash')
expected_result_hashes = [
    ['b1d6f049821a2242d70c153225fde7def19e4e1bb09830585d47e972216cb170', 'f58f1375043ff2dc72999cd1b816848329002ac78c3703984cba3ecd04ac31c9', '70aec4a6688445d6c18a4109d23d99728681eef63762c6a5c8249fc0a49e6ad7'],
    ['64f90510141848ce9744d3d9edbc050357976eb7ad2cfe2e7233218df2f86746', '5b119c9f717c645e02c70edba536f17242e39e6f59ad6a94dbc3e521a0ea14d0', '89169db9379b419e113b985f03f90022e3140819eda6cb424463d78a77ad021d']]
final_rows = []
summaries = []
for cohort, group in enumerate(proposal['cohorts'], 1):
    cp = P / f'cohort-{cohort:02d}'
    plan = read(cp / 'clone-plan.json')
    helper = descriptor(cp / 'clone-controls.py')
    plan_pin = descriptor(cp / 'clone-plan.json')
    check('held source/plan ' + str(cohort), helper['sha256'] == plan['helper_sha256'] and plan['minimum_control_reclaim_bytes'] == 268435456)
    selected = [old[i] for i in group['original29_indices']]
    check('fixed cohort ordering ' + str(cohort), [r['path'] for r in selected] == plan['paths'])
    prior = None
    stage_summaries = []
    for index, stage in enumerate(('inspect', 'control', 'bulk')):
        sp = cp / (stage + '-01')
        # Only bounded completed stage directories, never a fixture tree.
        for f in sp.iterdir():
            descriptor(f)
        result = read(sp / 'result.json')
        check('actual result hash ' + str(cohort) + stage, descriptor(sp / 'result.json')['sha256'] == expected_result_hashes[cohort - 1][index])
        raw = read(cp / (stage + '-process-01.process.json'))
        argv = [PY, '-IB', str(cp / 'clone-controls.py'), stage, str(cp / 'clone-plan.json'), plan_pin['sha256'], str(sp)]
        if prior is not None:
            predecessor = 'inspect' if stage == 'control' else 'control'
            argv += ['--receipt', str(cp / (predecessor + '-01/result.json')), '--receipt-sha256', expected_result_hashes[cohort - 1][index - 1]]
        check('exact raw0 argv ' + str(cohort) + stage, raw['argv'] == argv and raw['raw_wait_status'] == 0 and raw['returncode'] == 0)
        for stream in ('stdout', 'stderr'):
            d = descriptor(cp / (stage + '-process-01.' + stream))
            check('raw stream bound ' + str(cohort) + stage + stream, d['sha256'] == raw[stream + '_sha256'])
        check('actual empty stderr ' + str(cohort) + stage, (cp / (stage + '-process-01.stderr')).stat().st_size == 0)
        stdout = json.loads((cp / (stage + '-process-01.stdout')).read_text())
        check('stdout exact actual result projection ' + str(cohort) + stage, stdout == {k: v for k, v in result.items() if k != 'after_pins'})
        before = read(sp / 'before-pins.json')['rows']
        started = read(sp / 'started.json')
        check('stage source and success ' + str(cohort) + stage, result['success'] and result['stage'] == stage and result['helper_sha256'] == helper['sha256'] and result['plan_sha256'] == plan_pin['sha256'] and started['stage'] == stage and started['helper_sha256'] == helper['sha256'] and started['plan_sha256'] == plan_pin['sha256'])
        expected_before = selected if prior is None else prior['after_pins']
        check('exact predecessor full identity ' + str(cohort) + stage, len(before) == len(selected) and all(same(a, b) for a, b in zip(before, expected_before, strict=True)))
        operations = [] if stage == 'inspect' else [1] if stage == 'control' else list(range(2, len(selected)))
        check('exact replacement count ' + str(cohort) + stage, result['replacements'] == len(operations))
        if stage == 'bulk':
            check('own actual control capacity gate ' + str(cohort), prior['stage'] == 'control' and prior['reclaimed_bytes_observed'] >= 268435456)
        reconstructed = list(before)
        changes = []
        for number in operations:
            bef = read(sp / f'operation-{number:02d}-before.json')
            clone = read(sp / f'operation-{number:02d}-clone.json')
            after = read(sp / f'operation-{number:02d}-after.json')
            oldrow, newrow = before[number], after['after']
            check('operation old identity ' + str(cohort) + stage + str(number), same(bef['before'], oldrow) and same(after['before'], oldrow))
            check('temporary exact namespace ' + str(cohort) + stage + str(number), clone['path'] == bef['temporary'] and Path(clone['path']).parent == Path(oldrow['path']).parent and Path(clone['path']).name.startswith('.controls.tar.gz.cow-') and Path(clone['path']).suffix == '.tmp' and not Path(clone['path']).exists())
            check('operation independent equal payload/meta ' + str(cohort) + stage + str(number), clone['sha256'] == newrow['sha256'] == oldrow['sha256'] == group['sha256'] and clone['size'] == newrow['size'] == oldrow['size'] == 552317160 and clone['dev'] == newrow['dev'] == oldrow['dev'] and clone['ino'] == newrow['ino'] != oldrow['ino'] and clone['nlink'] == newrow['nlink'] == oldrow['nlink'] == 1 and meta(clone) == meta(newrow) == meta(oldrow) and clone['preserved'] == newrow['preserved'])
            provenance = {'name': 'com.apple.provenance', 'before_hex': oldrow['preserved']['xattrs_hex'].get('com.apple.provenance'), 'after_hex': newrow['preserved']['xattrs_hex'].get('com.apple.provenance'), 'value_changed': oldrow['preserved']['xattrs_hex'].get('com.apple.provenance') != newrow['preserved']['xattrs_hex'].get('com.apple.provenance'), 'allowed_only_for_replaced_new_inode': True, 'written_or_restored_by_helper': False}
            check('provenance exact allowed exception ' + str(cohort) + stage + str(number), after['provenance'] == provenance)
            changes.append({'path': oldrow['path'], **provenance})
            reconstructed[number] = newrow
        check('entire stage reconstructed and unreplaced held ' + str(cohort) + stage, len(result['after_pins']) == len(reconstructed) and all(same(a, b) for a, b in zip(result['after_pins'], reconstructed, strict=True)) and result['new_inode_provenance'] == changes and result['all_unreplaced_full_identity_unchanged'] is True)
        check('anchor unchanged every stage ' + str(cohort) + stage, same(selected[0], result['after_pins'][0]))
        check('actual control threshold ' + str(cohort) + stage, stage != 'control' or result['reclaimed_bytes_observed'] >= 268435456)
        stage_summaries.append({'stage': stage, 'result': descriptor(sp / 'result.json'), 'raw': descriptor(cp / (stage + '-process-01.process.json')), 'elapsed_s': raw['elapsed_s'], 'replacements': len(operations), 'net_free_bytes_observed': result['reclaimed_bytes_observed'], 'before_free_bytes': result['before_free_bytes'], 'after_free_bytes': result['after_free_bytes']})
        prior = result
    for row in prior['after_pins']:
        check('current final lstat ' + row['path'], lstat_matches(row))
    final_rows += prior['after_pins']
    summaries.append({'cohort': cohort, 'stages': stage_summaries})
check('29 exact disjoint current independent inodes', len(final_rows) == 29 and len({r['path'] for r in final_rows}) == 29 and len({(r['dev'], r['ino']) for r in final_rows}) == 29)
check('two immutable anchors and27 replacements', sum(not any(same(oldrow, final) for final in final_rows) for oldrow in old) == 27)
for d in protected:
    verify(d)
# Authenticate genuine final full-payload read by its raw/source records; do not repeat it.
summary = read(A / 'actual-summary.json')
check('author actual summary exact', descriptor(A / 'actual-summary.json')['sha256'] == 'e66e3a8066d706c1faa7d749335f1a4f0302adb9cabd62c3af8a370e54aeb007')
close_raw = read(A / 'close-actual-process.process.json')
check('author full29 rehash actually completed raw0', close_raw['raw_wait_status'] == close_raw['returncode'] == 0 and close_raw['argv'] == [PY,'-IB',str(A / 'close-actual.py')])
for stream in ('stdout','stderr'):
    check('author close raw stream ' + stream, descriptor(A / ('close-actual-process.' + stream))['sha256'] == close_raw[stream+'_sha256'])
check('author close empty stderr', (A / 'close-actual-process.stderr').stat().st_size == 0)
close_stdout = read(A / 'close-actual-process.stdout')
check('author close stdout binds actual summary', close_stdout['summary'] == descriptor(A / 'actual-summary.json') and close_stdout['fresh_final_payload_hashes'] == 29 and close_stdout['replacements'] == 27)
close_source = (A / 'close-actual.py').read_text()
descriptor(A / 'close-actual.py')
check('actual close source invokes genuine full pin per path', 'now = helper.pin(Path(row["path"]))' in close_source and 'assert helper.same_identity(row, now)' in close_source and 'helper = load_module("reviewed_readonly_actual_closure_pin", original_helper)' in close_source and 'c0c84ade94a4a513f04159f12c414d1d8277097135d64795a9845e38b655565d' in close_source)
post = read(A / 'final-29-full-pins.json')
check('author final29 hash map exact pin', descriptor(A / 'final-29-full-pins.json')['sha256'] == 'fc9670fa00e45103953f1c19bd3e3ae6fb1ca5103b2878f0413d3c95d70546d5')
post_map = {r['path']:r for r in post['rows']}
check('fresh full29 hash records equal reconstructed final state', post['all_payloads_freshly_rehashed_after_all_stages'] is True and len(post_map) == 29 and all(same(post_map[r['path']],r) and lstat_matches(post_map[r['path']]) for r in final_rows))
for name in ('protected-before-final-hash.json','protected-after-final-hash.json'):
    check('author post-hash all215 original pins ' + name, read(A/name)['rows'] == protected)
for value in summary['guards']:
    verify(value)
    path = Path(value['path']); guard = read(path)
    check('guard exact protected215 and source review ' + path.name, guard['protected_pins'] == protected and guard['protected_pin_count'] == 215 and guard['source_review_sha256'] == 'f24bd949073d9977335eaf35657d59fca04fa0c75e639232a4c187fb15d0b2a7')
    check_births(guard['births_before'],known,path.name+' before')
    check_births(guard['births_after'],known,path.name+' after')
    prefix=path.parent/(path.stem+'-process')
    raw=read(str(prefix)+'.process.json')
    check('guard actual raw0 ' + path.name, raw['raw_wait_status'] == raw['returncode'] == 0)
    descriptor(Path(raw['argv'][2]))
    for stream in ('stdout','stderr'):
        check('guard stream ' + path.name+stream, descriptor(str(prefix)+'.'+stream)['sha256'] == raw[stream+'_sha256'])
    printed=read(str(prefix)+'.stdout')
    check('guard stdout binding ' + path.name, printed['path'] == str(path) and printed['sha256'] == descriptor(path)['sha256'] and printed['protected_pin_count'] == 215)
    check('guard stderr empty ' + path.name, Path(str(prefix)+'.stderr').stat().st_size == 0)
check('all eight exact before-after capacity guards', len(summary['guards']) == 8)
for number in (1,2):
    root=P/f'cohort-{number:02d}/control-01'; tiny=read(root/'tiny-cow-control.json')
    check('actual tiny independent-write source ' + str(number), tiny['independent_writes_both_directions'] and tiny['source']['ino'] != tiny['clone']['ino'] and tiny['source']['dev'] == tiny['clone']['dev'])
    for role,expected in [('source',b'AC'+b'A'*8190),('clone',b'B'+b'A'*8191)]:
        path=Path(tiny[role]['path']); actual=descriptor(path)
        check('actual current tiny private bytes ' + str(number)+role, actual['bytes'] == 8192 and actual['sha256'] == tiny[role]['sha256'] == hashlib.sha256(expected).hexdigest() and lstat_matches(tiny[role]))
scientific=read(P/'source184-before.json')
check('protected scientific184 exact complete', len(scientific['rows']) == scientific['count'] == 184 and all(row in protected for row in scientific['rows']) and scientific['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de')
for row in scientific['rows']: verify(row)
# The author's final selected member catalog is separately pinned; never include archive payloads.
author_delivery=read(A/'delivery.json')
check('author delivery final pin', descriptor(A/'delivery.json')['sha256'] == '1d8c39a8f67acf2374b5ef36dd32726146ed43a81f111454267e8fdf4d44bc3d')
author_members=read(A/'members.json')
check('author members final pin', descriptor(A/'members.json')['sha256'] == '81666b39092c4f6e7419997b2e905a89052d7e79114a805c512a45ffe0e14420')
for item in author_members['members']: verify(item)
outside = {'latest_bulk_after_free_bytes_observed': summaries[-1]['stages'][-1]['after_free_bytes'], 'exclusive_causal_reclaim_claim':False}
(O / 'stage-members.json').write_text(json.dumps({'members': list(pins.values())}, indent=2, sort_keys=True) + '\n')
value = {'schema': 'ariadna-full05-two-cohort-actual-independent-forensic-review-v1', 'passed': True, 'checks': checks, 'check_count': len(checks), 'cohorts': summaries, 'actual_saved_postoperation_six_births_and_three_advisory_PIDs': descriptor(A / 'births-after-final-hash.json'), 'all29_current_lstat_matches_authenticated_post_payload_hash_records': True, 'all27_replacements_reconstructed': True, 'two_anchors_unchanged': True, 'all215_protected_raw_source184_Full05_pins_unchanged': True, 'stage_members': descriptor(O / 'stage-members.json'), 'outside_capacity': outside, 'new_qualification_or_science_authority': False, 'limitations': ['This independent reviewer replays authenticated helper/raw maps and current29lstat; it does not reread16GB. The author separately completed an actual full29 post-operation payload rehash, bound to its raw0/source/final-map receipts.', 'No helper/production/native/science API execution, PID queries or resource mutation by this audit. Genuine saved exactsix kernel-birth plus three advisoryESRCH refreshes are authenticated.', 'Current ACL/xattrs are grounded in authenticated after records plus unchanged inode/ctime; no new native attribute API is called.', 'Both own controls genuinely observed>=256MiB net free. Capacity figures include concurrent activity; no exclusive causal attribution or guaranteed saving is claimed. FailedFull05 remains failed and yields no qualification.', 'Only OS-assigned provenance VALUE on replaced new inodes may differ; held path/payload/mode/uid/gid/mtime/flags/ACL/otherxattrs and every unreplaced full identity remain exact.', 'Reported st_blocks may represent shared extents; they are not an independent physical allocation measurement.'], 'time_ns': time.time_ns()}
(O / 'report.json').write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
print(json.dumps({'passed': True, 'checks': len(checks), 'report': descriptor(O / 'report.json')}, sort_keys=True))
