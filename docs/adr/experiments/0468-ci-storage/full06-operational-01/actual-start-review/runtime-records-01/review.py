"""Read exact six current Conda records; no package/project imports."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
FULL = BASE / 'numerical-ci-qualification-20261231-06'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert sha(FULL / 'intent.json') == '4f9019f3a6dd1fbfe8cb549c23ee30a8d71a0e2d79c424c6863964b17a5f0aa5'
    intent = json.loads((FULL / 'intent.json').read_bytes())
    root = Path(intent['runtime']['executable']).parent.parent / 'conda-meta'
    rows = []
    for package, record in intent['scientific_runtime']['packages'].items():
        build = record['build']
        assert Path(build).name == build
        path = root / (build + '.json')
        before = path.stat()
        digest = sha(path)
        after = path.stat()
        assert (before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns) == (after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
        assert digest == record['sha256']
        rows.append({'package':package,'build':build,'path':str(path),'sha256':digest,'bytes':after.st_size})
    assert len(rows) == 6
    result = {'schema':'ariadna-full06-current-conda-record-readonly-supplement-v1','passed':True,
        'rows':rows,'no_package_project_or_native_import':True,'no_canonical_write':True}
    with (HERE / 'report.json').open('x') as stream:
        json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n')
    print(json.dumps({'passed':True,'current_conda_records':6,'report_sha256':sha(HERE / 'report.json')},sort_keys=True))


if __name__ == '__main__': main()
