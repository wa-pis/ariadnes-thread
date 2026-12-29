"""Adapt completed retained receipts for external reports; never execute their commands."""
from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path
from typing import Any
ROOT=Path('/Users/agrudin/ariadna/e47-implementation-20261229')

def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())

def descriptor(path: Path) -> dict[str, Any]:
    path=path.resolve(strict=True)
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def pinned(item: dict[str, Any]) -> Path:
    path=Path(item['path']).resolve(strict=True)
    assert descriptor(path)['sha256']==item['sha256']
    return path

def publish(path: Path, value: dict[str, Any]) -> None:
    assert path.is_absolute() and not path.is_relative_to(Path('/Users/agrudin/dev/my/ariadna'))
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')
    with path.open('xb') as stream:stream.write(raw)
    print(json.dumps(descriptor(path),sort_keys=True))

def make_input(directory: Path) -> dict[str, Any]:
    result=load(directory/'result.json');before=load(directory/'before.json');after=load(directory/'after.json')
    assert type(result['exit_code']) is int and result['exit_code']==0
    assert result['frozen_checkout'] is True and before==after
    for name,pin in result['log_sha256'].items():assert descriptor(directory/name)['sha256']==pin
    raw=(directory/'make.stdout').read_text();summaries=[]
    for line in raw.splitlines():
        match=re.search(r'(?P<counts>\d+ passed(?:, \d+ (?:skipped|deselected|xfailed|xpassed|warnings?))*) in (?P<seconds>[0-9.]+)s',line)
        if match:
            counts={key:int(value) for value,key in re.findall(r'(\d+) (passed|skipped|deselected|xfailed|xpassed|warnings?)',match['counts'])}
            summaries.append(counts|{'pytest_elapsed_s':float(match['seconds']),'raw_summary':line})
    assert len(summaries)==2,'Expected exactly portable and live pytest summaries from completed Make'
    sources=load(ROOT/'optimization/cold-final-03/proposal/proposal.json')['sources']
    assert len(sources)==181 and all(before['files'][path]['sha256']==pin for path,pin in sources.items())
    return {'state':'passed','passed':True,'portable':summaries[0],'live':summaries[1],
        'wall_s':result['elapsed_s'],'cpu_s':result['cpu_user_s']+result['cpu_system_s'],
        'cpu_user_s':result['cpu_user_s'],'cpu_system_s':result['cpu_system_s'],
        'maximum_rss_bytes':result['maximum_resident_set_size_bytes'],
        'receipt':descriptor(directory/'result.json'),'source_inventory_verified_after_exit':True,
        'source_count':181,'frozen_before_after_equal':True,
        'evidence':{name:descriptor(directory/name) for name in ('result.json','before.json','after.json','make.stdout','make.stderr','started.json')},
        'resource_scope':'Make child OS wait4 CPU/RSS; wrapper elapsed includes before-return after-snapshot work, no independently sampled tree sum or quota.'}

def recorded(directory: Path) -> tuple[dict[str, Any],dict[str, Any]]:
    item=descriptor(directory/'process.json');value=load(directory/'process.json')
    assert value['schema']=='ariadna-e47-recorded-process-v1' and type(value['returncode']) is int and value['returncode']==0
    assert value.get('spawn_or_wait_error') is None
    for key in ('stdout','stderr','started','request'):pinned(value[key])
    return item,value

def release_input(args: argparse.Namespace) -> dict[str, Any]:
    q=descriptor(args.qualification)
    head_item,head=recorded(args.head_record);remote_item,remote=recorded(args.remote_record)
    show_item,show=recorded(args.committed_q_record);preflight_item,preflight=recorded(args.preflight_record)
    actual_head=pinned(head['stdout']).read_text().strip();assert re.fullmatch('[0-9a-f]{40}',actual_head)
    assert head['argv'][-2:]==['rev-parse','HEAD']
    assert remote['argv'][-2:]==['origin','refs/heads/dev'] and 'ls-remote' in remote['argv']
    assert pinned(remote['stdout']).read_text()==actual_head+'\trefs/heads/dev\n'
    assert descriptor(pinned(show['stdout']))['sha256']==q['sha256']
    relative=Path(q['path']).relative_to('/Users/agrudin/dev/my/ariadna')
    assert show['argv'][-2:]==['show','HEAD:'+str(relative)] or show['argv'][-2:]==['show',actual_head+':'+str(relative)]
    argv=preflight['argv'];assert argv[1:5]==['-IB','-m','space_nav.research_e47.native_entry','preflight']
    assert argv[7:9]==[q['path'],q['sha256']]
    native=Path(argv[5]).resolve(strict=True)
    return {'qualification':q,'publication':{'head':actual_head,'remote':'origin','ref':'refs/heads/dev',
        'head_stdout':head['stdout'],'head_process':head_item,'remote_stdout':remote['stdout'],'remote_process':remote_item,
        'committed_qualification':show['stdout'],'committed_qualification_process':show_item},
        'native_preflight':{'receipt':descriptor(native),'process':preflight_item}}

def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='mode',required=True)
    make=sub.add_parser('make');make.add_argument('directory',type=Path);make.add_argument('output',type=Path)
    release=sub.add_parser('release')
    for name in ('qualification','head-record','remote-record','committed-q-record','preflight-record','output'):release.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();value=make_input(args.directory) if args.mode=='make' else release_input(args)
    publish(args.output,value)

if __name__=='__main__':main()
