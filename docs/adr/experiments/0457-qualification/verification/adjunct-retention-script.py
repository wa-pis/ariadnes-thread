"""Copy completed qualification adjunct evidence only; never replay or rewrite Q.

Prepared for root invocation after the one guarded Q replay has passed:
  python -IB e46-balanced-retain-verification-01.py --guard-outer-exit-code ACTUAL
Optional --additional-artifact LABEL ABSOLUTE_FILE retains independent metadata
reviews or actual outer resource records; labels are new simple filenames.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import time

REPO = Path('/Users/agrudin/dev/my/ariadna')
OUT = REPO/'docs/adr/experiments/0457-qualification'
Q = REPO/'docs/adr/experiments/0457-qualification.json'
Q_SHA256 = '0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d'
TARGET = OUT/'verification'
INDEX = OUT/'verification-index.json'
SOURCES = {'retainer-launcher.py': {'path': '/private/tmp/e46-balanced-retain-launcher-01.py', 'sha256': '02507c305523a5a872880d4061ac76c6882a4097a9622c99b117e266c14fcd38'}, 'retainer-command.json': {'path': '/private/tmp/e46-balanced-retain-command-01.json', 'sha256': '5f18fff7cd34c069327de80e1185b4979918eacb0d2a6c9be5d03ff24e983a36'}, 'retainer-command.txt': {'path': '/private/tmp/e46-balanced-retain-command-01.txt', 'sha256': '559c8c684b88790f2449039747d90c1db24d899c3f3eed431a3cb676e5c7f50e'}, 'retainer-instructions.md': {'path': '/private/tmp/e46-balanced-retain-qualification-01.md', 'sha256': 'b596707fb4a9184875849a6777cfb656883cb45fdc3e731bc4b78d442de73a25'}, 'retainer-review.json': {'path': '/private/tmp/e46-balanced-retainer-review-01.json', 'sha256': 'ce8d3c6f5cc1dbfbcede8866e92c463eaa1b621be1fb98e159a9b392660ba3db'}, 'retainer-review.md': {'path': '/private/tmp/e46-balanced-retainer-review-01.md', 'sha256': 'b58017c734142d2f3649699160c20e84da6e204f6bb16c58ebcec5d197f5365e'}, 'qualification-guard.py': {'path': '/private/tmp/e46-relative-qualification-replay-01.py', 'sha256': 'c2726f8b6653411e3fa81d3167bc4ae182b8b75d9340a70008b9feff6095f2bd'}, 'qualification-guard-review.json': {'path': '/private/tmp/e46-relative-qualification-guard-review-01.json', 'sha256': 'c733bc10caa69ece72981e435f375b0000a60b5eba3a1288c423ecdef6b0a617'}, 'qualification-guard-review.md': {'path': '/private/tmp/e46-relative-qualification-guard-review-01.md', 'sha256': 'a4f497480ce3b625be98a0466b2439274a3cf4100c09acf1adade1f64cf0010c'}, 'qualification-and-execution-procedure.md': {'path': '/private/tmp/e46-relative-qualification-and-execution-procedure-01.md', 'sha256': '7861d9e244994426a9b83f2cd47f2b5a0cbef4f6cccaf266482a51cd8b8b8173'}, 'full-observer.stdout': {'path': '/private/tmp/e46-balanced-full-observer-01.stdout', 'sha256': '07b810a1fe4088bbd1533a64f64af4ae05f5ecdeba927fb16bba7a3a2ca95471'}, 'full-observer.stderr': {'path': '/private/tmp/e46-balanced-full-observer-01.stderr', 'sha256': '18ccde6278a12788fdf039ed03287558c2bb2427776acabce4837206848eb8c0'}, 'retention-run/started.json': {'path': '/private/tmp/e46-balanced-retention-run-01/started.json', 'sha256': '6ff7dcd61f835fd9b69556667eb9796dab042f999dec3f419aaa6fedc2a0fe95'}, 'retention-run/result.json': {'path': '/private/tmp/e46-balanced-retention-run-01/result.json', 'sha256': 'd4c6e65660c2e092a8d8fd8d1ac06a93e886e3ac053a216cb3137ab4868acd75'}, 'retention-run/stdout': {'path': '/private/tmp/e46-balanced-retention-run-01/stdout', 'sha256': 'b8e984d266dfad659855f4335231d75fdc71d73b6efd518617f10b4ec169647f'}, 'retention-run/stderr': {'path': '/private/tmp/e46-balanced-retention-run-01/stderr', 'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}, 'qualification-guard-result.json': {'path': '/private/tmp/e46-relative-guarded-qualification-replay-01.json', 'sha256': '222bd16da322e72c004fe711ee1d3379e916e51ea28d2ab83b3fb418a04f3150'}, 'qualification-guard.stdout': {'path': '/private/tmp/e46-relative-guarded-qualification-replay-01.stdout', 'sha256': '296d72b0b892f1ed958a7a144137467622c7ca63d208bd232b4696030136a610'}, 'qualification-guard.stderr': {'path': '/private/tmp/e46-relative-guarded-qualification-replay-01.stderr', 'sha256': '3683fad09d476cbb89c24d5f40b165aeb3aa3e750262d6d20a254871139b1e21'}}
SCIENCE = ('tudatpy','spiceypy','numpy','scipy','space_nav')

def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024),b''):
            value.update(block)
    return value.hexdigest()

def read(path: Path):
    return json.loads(path.read_bytes())

def regular(path: Path) -> None:
    assert path.is_file() and not path.is_symlink() and path.resolve(strict=True)==path, str(path)

def descriptor(path: Path):
    return {'path':path.relative_to(REPO).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path)}

def put(path: Path,value) -> None:
    with path.open('x',encoding='utf-8') as stream:
        json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write('\n')

def copy(source: Path,target: Path,pin: str) -> None:
    regular(source)
    assert sha(source)==pin
    assert not target.exists() and not target.is_symlink()
    target.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as incoming,target.open('xb') as outgoing:
        shutil.copyfileobj(incoming,outgoing)
    assert sha(source)==sha(target)==pin

def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guard-outer-exit-code',required=True,type=int)
    parser.add_argument('--additional-artifact',nargs=2,action='append',default=[],metavar=('LABEL','SOURCE'))
    args=parser.parse_args()
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize
    assert not any(name.split('.')[0] in SCIENCE for name in sys.modules)
    assert OUT.is_dir() and not OUT.is_symlink() and OUT.resolve(strict=True)==OUT
    assert not TARGET.exists() and not TARGET.is_symlink() and not INDEX.exists() and not INDEX.is_symlink()
    regular(Q)
    assert sha(Q)==Q_SHA256
    qualification=read(Q)
    assert qualification['qualification_only'] is True and qualification['retained_executed'] is False
    assert qualification['physical_validation'] is qualification['target_closure'] is False
    suite=OUT/'suite-summary.json'
    regular(suite)
    assert qualification['test_evidence']=={'path':suite.relative_to(REPO).as_posix(),'sha256':sha(suite)}
    suites=read(suite)
    full=read(OUT/'full/result.json')
    assert full['exit_code']==0 and full['interruption'] is None
    assert full['checkout_and_index_identical'] is full['complete_ordered_portable_and_live_summaries'] is True
    assert suites['same_full_make_and_live_pytest_generation'] is True
    assert suites['native_collection_repeated_during_retention'] is False
    records=dict(SOURCES)
    for label,name in args.additional_artifact:
        assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',label) and label not in records
        path=Path(name).resolve(strict=True)
        regular(path)
        assert not path.is_relative_to(REPO)
        records[label]={'path':str(path),'sha256':sha(path)}
    for item in records.values():
        path=Path(item['path'])
        regular(path)
        assert sha(path)==item['sha256'], f'Completed adjunct changed: {path}'
    guard=read(Path(records['qualification-guard-result.json']['path']))
    assert guard['schema']=='ariadna-e46-guarded-qualification-replay-v1'
    assert guard['artifact_valid'] is guard['qualified'] is True
    assert guard['qualification_sha256']==Q_SHA256
    assert guard['scientific_imports']==0 and guard['claims_unchanged'] is True
    assert guard['claim_count_before']==guard['claim_count_after']
    assert guard['claims_before_sha256']==guard['claims_after_sha256']
    assert guard['exact_inventory_unchanged'] is guard['same_full_make_and_live_pytest_generation'] is True
    assert guard['retained_mission_dispatch'] is guard['retained_audit_claim_consumed'] is False
    assert guard['native_packages_recollected'] is guard['physical_validation'] is guard['target_closure'] is False
    assert guard['prospective_episode']=='E46.5' and guard['objective_kind']=='relative-block-v1'
    assert guard['replay_script_sha256']==records['qualification-guard.py']['sha256']
    assert guard['source_review_sha256']==qualification['source_review']['sha256']
    for field in ('controlled_audit','dynamic_controlled_audit'):
        assert guard[field]['artifact_valid'] is guard[field]['qualified'] is True
    retention=read(Path(records['retention-run/result.json']['path']))
    assert retention['exit_code']==0 and retention['interruption'] is retention['launch_error'] is None
    assert retention['receipt_replayed_by_launcher'] is retention['claims_consumed_by_launcher'] is retention['native_recollected_by_launcher'] is False
    assert retention['focused_artifact_count']==33
    assert retention['manifest_sha256']==records['retainer-command.json']['sha256']
    retainer_review=read(Path(records['retainer-review.json']['path']))
    assert retainer_review['reviewed'] is retainer_review['passed'] is True
    assert any(v['sha256']==retention['helper_sha256'] for v in retainer_review['reviewed_inputs'])
    guard_review=read(Path(records['qualification-guard-review.json']['path']))
    assert guard_review['reviewed'] is guard_review['passed'] is True
    assert guard_review['reviewed_inputs']['qualification_guard']['sha256']==guard['replay_script_sha256']
    focused=OUT/'focused-artifacts.json'
    regular(focused)
    # First repository mutation: only the new adjunct folder and index are created.
    start=time.monotonic()
    TARGET.mkdir()
    supplementary=[]
    for label,item in records.items():
        target=TARGET/label
        copy(Path(item['path']),target,item['sha256'])
        supplementary.append({'label':label,'original_path':item['path'],**descriptor(target)})
    own=Path(__file__).resolve(strict=True)
    copy(own,TARGET/'adjunct-retention-script.py',sha(own))
    supplementary.append({'label':'adjunct-retention-script.py','original_path':str(own),**descriptor(TARGET/'adjunct-retention-script.py')})
    assert sha(Q)==Q_SHA256
    index={'schema':'ariadna-e46-implementation-verification-index-v1',
        'qualification':descriptor(Q),'suite_summary':descriptor(suite),
        'source_review':qualification['source_review'],
        'focused_artifact_manifest':descriptor(focused),'focused_artifacts_recopied':False,
        'full_make_passed':True,'guarded_receipt_qualified':True,
        'outer_replay_resource_wrapper_exit_code':args.guard_outer_exit_code,
        'outer_exit_scope':'Caller-supplied actual completed wrapper exit; distinct from saved child qualification result',
        'scientific_imports_in_replay':guard['scientific_imports'],
        'claims_unchanged_in_replay':guard['claims_unchanged'],
        'replay_repeated':False,'replay_executed_by_this_archiver':False,
        'native_packages_recollected':False,'qualification_rewritten':False,
        'resources':{'full_make':suites['aggregate_make_resources'],
            'retention':{k:retention[k] for k in ('elapsed_s','cpu_s','maximum_resident_set_size_bytes','resource_scope')},
            'guarded_replay':{k:guard[k] for k in ('elapsed_s','cpu_s','maximum_resident_set_size_bytes','rss_definition')},
            'outer_replay_resources':'See copied qualification-guard.stderr; no missing metric inferred'},
        'supplementary_files':supplementary,
        'adjunct_copy_elapsed_s_before_index':time.monotonic()-start,
        'retained_mission_dispatched':False,'physical_validation':False,'target_closure':False}
    put(INDEX,index)
    assert sha(Q)==Q_SHA256
    assert not any(name.split('.')[0] in SCIENCE for name in sys.modules)
    print(json.dumps({'verification_index':str(INDEX),'sha256':sha(INDEX),
        'copied_files':len(supplementary),'focused_recopied':False,
        'qualification_unchanged':True,'replay_or_native_calls':0},sort_keys=True))

if __name__=='__main__':
    main()
