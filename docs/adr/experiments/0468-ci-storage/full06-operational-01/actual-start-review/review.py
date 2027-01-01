"""Bounded read-only actual Full06 start audit; no owner/project imports."""
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
FULL = BASE / 'numerical-ci-qualification-20261231-06'
REPO = Path('/Users/agrudin/dev/my/ariadna')
INTENT = '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def desc(path):
    assert path.is_file() and not path.is_symlink()
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}


def read(name):
    return json.loads((FULL / name).read_bytes())


def put(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2); stream.write('\n')


def command(label, argv):
    run = subprocess.run(argv, capture_output=True, check=False)
    for suffix, payload in (('.stdout', run.stdout), ('.stderr', run.stderr)):
        with (OUT / (label + suffix)).open('xb') as stream:
            stream.write(payload)
    assert run.returncode == 0 and not run.stderr, label
    return run.stdout, {'argv': argv, 'returncode': run.returncode,
        'stdout': desc(OUT / (label + '.stdout')), 'stderr': desc(OUT / (label + '.stderr'))}


class BSD(c.Structure):
    _fields_ = [(name, c.c_uint32) for name in ('flags', 'status', 'xstatus', 'pid', 'ppid', 'uid', 'gid', 'ruid', 'rgid', 'svuid', 'svgid', 'reserved')]
    _fields_ += [('comm', c.c_char * 16), ('name', c.c_char * 32)]
    _fields_ += [(name, c.c_uint32) for name in ('nfiles', 'pgid', 'jobc', 'tdev', 'tpgid', 'nice')]
    _fields_ += [('start_sec', c.c_uint64), ('start_usec', c.c_uint64)]


def main():
    checks = []
    def check(value, label):
        assert value, label
        checks.append(label)
    intent, cold, live, release, worker, start, before = [read(name) for name in (
        'intent.json', 'cold-admission.json', 'live-admission.json', 'release.json',
        'worker-admission.json', 'workload-start.json', 'before.json')]
    check(sha(FULL / 'intent.json') == INTENT, 'exact Full06 actual intent')
    check(intent['label'] == 'org.ariadna.e47.paretoqualification06' and intent['output'] == str(FULL) and intent['mode'] == 'full', 'new Full06 label/output/mode')
    check(not intent['restart'] and not intent['schedule'] and not intent['scientific_authority'] and intent['full_timeout_seconds'] is None, 'finite actual Make qualification without scientific authority')
    check(intent['source_count'] == len(intent['sources']) == 184 and intent['source_sha256'] == 'a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de', 'exact source184 fingerprint')
    check(before['sources'] == intent['sources'] == read('expected-sources.json'), 'actual before expected/intent sources equal')
    check(all(sha(REPO / name) == digest for name, digest in intent['sources'].items()), 'fresh read-only source184 equality')
    check(sha(REPO / '.github/workflows/ci.yml') == '4255118e55f37b6579e7afcc9595a1e6a0de06f24259a2bff12490521d076aae', 'exact workflow425')
    check(sha(FULL / 'retain-e47.py') == 'af36ebbca9e560bb873bed982ffcea9b15f07537c6cd2e9a45a205c8b03f20b0', 'actual retaineraf36')
    for name, item in intent['pins'].items():
        check(sha(Path(item['path'])) == item['sha256'], 'actual implementation pin: ' + name)
    check(cold['ready'] and cold['intent']['sha256'] == INTENT and live['intent']['sha256'] == INTENT and worker['intent_sha256'] == INTENT and release['intent_sha256'] == INTENT, 'cold/live/worker/release exact actual intent')
    check(cold['pins'] == live['implementation'] == intent['pins'], 'actual cold/live implementation equality')
    check(cold['source_count'] == 184 and cold['source_sha256'] == intent['source_sha256'], 'cold actual source admission')
    check(cold['requester'] == live['requester'] == intent['requester'] and intent['requester']['pid'] == 83075 and intent['requester']['birth'] == [1798647661,815876], 'actual requester83075 exact saved birth')
    check(cold['runtime'] == live['runtime'] == intent['runtime'] == before['owner_runtime'], 'cold/live/before owner runtime exact')
    runtime = intent['runtime']
    check(runtime['python'] == list(sys.version_info[:3]) == [3,12,14] and runtime['uid'] == os.getuid() and runtime['machine'] == platform.machine() and runtime['release'] == platform.release() and runtime['system'] == platform.system(), 'current stdlib host runtime matches actual intent')
    check(before['scientific_runtime'] == intent['scientific_runtime'] and sha(Path(sys.executable)) == intent['scientific_runtime']['python_sha256'], 'actual scientific runtime snapshots/python pin equal without scientific imports')
    for key in ('admission','plan','power_assertions'):
        check(sha(Path(release[key]['path'])) == release[key]['sha256'], 'actual release nested pin: ' + key)
    check(sha(Path(worker['release']['path'])) == worker['release']['sha256'], 'actual worker release pin')
    check(worker['context']['facts']['self'] == release['identities']['worker'], 'actual worker admitted identity')
    check(worker['context']['facts']['app'] == live['native_owner'], 'actual native app admitted identity')
    check(start['argv'] == ['make','CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda','ENV=space-nav','check'], 'actual unchanged full Make command')
    for label in ('work-bootstrap','work-kickstart','power-bootstrap','power-kickstart'):
        process = read(label + '.process.json')
        check(process['returncode'] == 0 and (FULL / (label + '.stderr')).read_bytes() == b'', 'actual bootstrap/kickstart raw: ' + label)
    observation_path = BASE / 'full06-observations-01/observation-0001.json'
    observation = json.loads(observation_path.read_bytes())
    known = {**release['identities'], 'native_owner': live['native_owner'], 'controller': live['controller'], 'make': start['identity'], 'requester': intent['requester']}
    library = c.CDLL('/usr/lib/libproc.dylib', use_errno=True)
    library.proc_pidinfo.argtypes = [c.c_int,c.c_int,c.c_uint64,c.c_void_p,c.c_int]
    library.proc_pidinfo.restype = c.c_int
    check(c.sizeof(BSD) == 136, 'exact BSD kernel identity layout')
    births = []
    for role, identity in known.items():
        current = BSD(); c.set_errno(0)
        size = library.proc_pidinfo(identity['pid'],3,0,c.byref(current),136)
        check(size == 136 and [int(current.start_sec),int(current.start_usec)] == identity['birth'], 'fresh same exact kernel birth alive: ' + role)
        births.append({'role': role,'pid': identity['pid'],'birth': identity['birth'],'returned_bytes': size,'query_errno': c.get_errno(),'alive_same_birth': True})
        if role != 'requester':
            check(observation['observations'][role]['same_birth_alive'] and observation['observations'][role]['expected'] == identity, 'saved observation exact expected birth: ' + role)
    put('fresh-exact-births.json', {'time_ns': time.time_ns(),'rows': births,'no_enumeration_or_signals': True})
    power, power_raw = command('fresh-power', ['/usr/bin/pmset','-g','assertions'])
    text = power.decode()
    check(f"pid {release['identities']['power']['pid']}(caffeinate):" in text and 'PreventUserIdleSystemSleep' in text and f"Created for PID: {release['identities']['observer']['pid']}." in text, 'actual fresh observer-scoped power assertion')
    git = ['/usr/bin/git','--no-optional-locks','-C',str(REPO)]
    status, status_raw = command('canonical-status', git + ['status','--porcelain=v1','--untracked-files=all'])
    head, head_raw = command('canonical-head', git + ['rev-parse','HEAD'])
    check(status.hex() == before['status_hex'] and head.decode().strip() == before['head'] == intent['head'], 'fresh canonical HEAD/status match actual first snapshot')
    stdout = (FULL / 'make.stdout').read_bytes()
    with (OUT / 'make-progress-sample.stdout').open('xb') as stream: stream.write(stdout)
    stderr = (FULL / 'make.stderr').read_bytes()
    check(len(stdout) > 0 and not stderr, 'actual Make has progress with empty stderr at sample')
    immutable_names = ('intent.json','cold-admission.json','live-admission.json','release.json','worker-admission.json','workload-start.json','before.json','support-inputs.json','power-assertions-start.stdout')
    pins = [desc(FULL / name) for name in immutable_names]
    report = {'schema':'ariadna-full06-independent-actual-start-review-v1','time_ns':time.time_ns(),
        'passed':True,'start_only_not_full_verdict':True,'check_count':len(checks),'checks':checks,'pins':pins,
        'first_actual_before':desc(FULL / 'before.json'),'first_actual_before_file_count':len(before['files']),
        'actual_observation':desc(observation_path),'fresh_births':desc(OUT / 'fresh-exact-births.json'),
        'canonical_head_status_matches_first_actual_before':True,'commands':[power_raw,status_raw,head_raw],
        'make_progress_sample':desc(OUT / 'make-progress-sample.stdout'),'latest_saved_progress':observation['progress'],
        'no_project_native_import_or_instrumentation':True,'no_canonical_write_signal_or_process_enumeration':True,
        'limitations':['This checks actual startup and current liveness; successful full terminal, final checkout equality, cleanup, retainer and qualification remain pending.',
            'Source184 and small pinned files were rehashed; all16000+ canonical payloads were not reread.',
            'Make launch can exec Xcode gnumake in the same recorded kernel birth; argv/executable transitions are preserved in saved observations.']}
    put('report.json',report)
    print(json.dumps({'passed':True,'start_only':True,'check_count':len(checks),'report':desc(OUT / 'report.json'),'before':desc(FULL / 'before.json'),'mapped_file_count':len(before['files'])},sort_keys=True))


if __name__ == '__main__': main()
