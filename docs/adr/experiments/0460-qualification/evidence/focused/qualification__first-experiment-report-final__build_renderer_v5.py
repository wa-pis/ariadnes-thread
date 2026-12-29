from pathlib import Path
folder = Path(__file__).parent
source = (folder / 'render_report.v4.py').read_text()
source = source.replace('import json\n', 'import json\nimport re\nfrom typing import Any\n', 1)
source = source.replace("parser.add_argument('--make-results',type=Path)\n", "parser.add_argument('--make-results',type=Path)\nparser.add_argument('--release-results',type=Path)\nparser.add_argument('--output-version',help='New unique output suffix; existing evidence is never overwritten')\n")
start = source.index("make={'state':")
end = source.index('data=deepcopy(draft)', start)
block = '''def pinned(item: dict[str, Any]) -> Path:
    assert type(item) is dict and type(item.get('path')) is str
    path = Path(item['path']).resolve(strict=True)
    assert path.is_file() and descriptor(path)['sha256'] == item.get('sha256')
    if 'bytes' in item:
        assert item['bytes'] == path.stat().st_size
    return path


def successful_process(item: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    process = load(pinned(item))
    assert process.get('returncode') == 0 and type(process.get('returncode')) is int
    argv = process.get('argv', process.get('args'))
    assert type(argv) is list and argv and all(type(arg) is str for arg in argv)
    return process, argv


make={'state':'running','passed':None,'portable':None,'live':None,'wall_s':None,'cpu_s':None,'maximum_rss_bytes':None,'receipt':None,'source_inventory_verified_after_exit':None}
if args.make_results:
    supplied=load(args.make_results)
    assert supplied['state'] in ('passed','failed') and type(supplied['passed']) is bool
    assert supplied['passed'] == (supplied['state'] == 'passed')
    make=supplied|{'report_input_descriptor':descriptor(args.make_results)}
    if make.get('receipt') is not None:
        item=make['receipt']
        if type(item) is str:
            item=descriptor(Path(item))
        pinned(item)
        make['receipt']=item
        make['receipt_verified']=True
release: dict[str, Any]={'qualification':{'state':'pending'},'publication':{'state':'pending'},'native_preflight':{'state':'pending'}}
q: dict[str, Any] | None=None
if args.release_results:
    supplied=load(args.release_results)
    release['report_input_descriptor']=descriptor(args.release_results)
    if supplied.get('qualification') is not None:
        item=supplied['qualification'];qpath=pinned(item);q=load(qpath)
        assert encode(q)==qpath.read_bytes()
        assert q.get('schema')=='ariadna-e47-first-experiment-qualification-v1'
        assert item['sha256']!='af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d'
        assert q.get('retained_executed') is False
        assert all(q.get(flag) is True for flag in ('portable_passed','live_passed','frozen_checkout_passed','static_domain_passed','cold_entry_passed','native_controls_passed','independent_review_passed'))
        assert q['inputs']['sources']==proposal['sources']
        assert q['proposal_sources']==proposal['sources'] and q['proposal_runtime']==proposal['runtime']
        assert q['proposal']['sha256']==descriptor(NUM/'proposal/proposal.json')['sha256']
        assert q['proposal_input']['sha256']==descriptor(input_path)['sha256']
        release['qualification']={'state':'descriptor_verified_common_admission_pending','descriptor':descriptor(qpath),'source_count':len(q['inputs']['sources']),'proposal_sha256':q['proposal']['sha256'],'input_sha256':q['proposal_input']['sha256'],'distinct_from_prior_Q':True,'accepted_by_actual_native_entry':False}
    if supplied.get('publication') is not None:
        assert q is not None
        value=supplied['publication'];head=value['head'];remote=value['remote'];ref=value['ref']
        assert type(head) is str and re.fullmatch('[0-9a-f]{40}',head)
        assert remote=='origin' and ref=='refs/heads/dev'
        _,head_argv=successful_process(value['head_process'])
        assert head_argv[-2:]==['rev-parse','HEAD']
        assert pinned(value['head_stdout']).read_text()==head+'\\n'
        _,remote_argv=successful_process(value['remote_process'])
        assert 'ls-remote' in remote_argv and remote_argv[-2:]==[remote,ref]
        assert pinned(value['remote_stdout']).read_text()==head+'\\t'+ref+'\\n'
        committed=pinned(value['committed_qualification'])
        assert descriptor(committed)['sha256']==release['qualification']['descriptor']['sha256']
        _,committed_argv=successful_process(value['committed_qualification_process'])
        assert 'show' in committed_argv and committed_argv[-1].startswith(head+':')
        qrelative=Path(release['qualification']['descriptor']['path']).relative_to(REPO)
        assert committed_argv[-1]==head+':'+str(qrelative)
        release['publication']={'state':'passed','head':head,'remote':remote,'ref':ref,'evidence':value,'committed_Q_sha256':descriptor(committed)['sha256'],'actual_remote_ref_matches_HEAD':True}
    if supplied.get('native_preflight') is not None:
        assert q is not None and release['publication']['state']=='passed'
        value=supplied['native_preflight'];record=load(pinned(value['receipt']))
        process,argv=successful_process(value['process'])
        assert 'preflight' in argv and any('research_e47.native_entry' in arg or arg.endswith('/research_e47/native_entry.py') for arg in argv)
        assert release['qualification']['descriptor']['path'] in argv and release['qualification']['descriptor']['sha256'] in argv
        assert record.get('head')==release['publication']['head']
        assert record.get('qualification_sha256')==release['qualification']['descriptor']['sha256']
        assert record.get('proposal_sha256')==descriptor(NUM/'proposal/proposal.json')['sha256']
        assert record.get('attempted_arcs')==0 and type(record.get('attempted_arcs')) is int
        assert all(record.get(key) is True for key in ('lifecycle_qualified','runtime_owner_required_before_run','proposal_admitted'))
        assert record.get('retained_execution_authorized') is False
        release['native_preflight']={'state':'passed','receipt':descriptor(pinned(value['receipt'])),'process':descriptor(pinned(value['process'])),'result':record,'actual_native_entry':True,'after_publication_bound_HEAD':True}
        release['qualification']['state']='passed'
        release['qualification']['accepted_by_actual_native_entry']=True
make_complete=make.get('passed') is True and make.get('source_inventory_verified_after_exit') is True and make.get('receipt_verified') is True
full_qualification_complete=make_complete and all(release[key]['state']=='passed' for key in ('qualification','publication','native_preflight'))
version=args.output_version or ('released-v5' if full_qualification_complete else 'make-v5' if args.make_results else 'pending-v5')
assert re.fullmatch('[A-Za-z0-9_.-]+',version)
'''
source = source[:start] + block + source[end:]
source = source.replace("'full_qualification_complete':False,'approval_requested':False,'full_make':make", "'full_qualification_complete':full_qualification_complete,'approval_requested':False,'full_make':make,'release_evidence':release")
source = source.replace("'new_Q_published':False,'retained_experiment_authorized':False", "'new_Q_published':release['qualification']['state']=='passed' and release['publication']['state']=='passed','native_preflight':release['native_preflight']['state'],'retained_experiment_authorized':False")
source = source.replace("data['required_before_launch']=['complete full Make portable+live and immutable resource receipts','complete final source/API/native same-generation reviews and publish new distinct Q','create exact one-shot plan and obtain separate explicit user confirmation binding Q/proposal/plan']", "data['required_before_launch']=([item for needed,item in ((not make_complete,'complete full Make portable+live and immutable resource receipts'),(release['qualification']['state']!='passed','publish and admit new distinct Q with final source/API/native same-generation reviews'),(release['publication']['state']!='passed','retain actual publication HEAD and matching origin/dev proof'),(release['native_preflight']['state']!='passed','pass actual zero-arc native preflight after publication')) if needed]+['create exact one-shot plan and obtain separate explicit user confirmation binding Q/proposal/plan'])")
source = source.replace("parts.append('T2 fail сохраняет original first-error/raw evidence и не запускает T3. T2 pass", "parts.append('Физический T2 rejection сохраняет rejection event и raw evidence, после чего T3 не запускается. Native failures сохраняют first-error там, где он был выпущен. T2 pass")
marker = "parts.append('## Точные источники и atomic proposal ledger')"
newsection = '''parts.append('## Новый Q, публикация и actual zero-arc native preflight')
release_rows=[]
for key,label in (('qualification','Distinct qualification Q'),('publication','Publication HEAD / origin/dev'),('native_preflight','Native preflight после публикации')):
    value=release[key]
    details='ожидается actual artifact; passed не предполагается'
    if key=='qualification' and value.get('descriptor'):
        item=value['descriptor'];details=f"[{item['path']}]({item['path']}); SHA256 `{item['sha256']}`; exact source181/proposal/input bindings проверены"
    elif key=='publication' and value['state']=='passed':
        details=f"HEAD `{value['head']}`; remote `{value['remote']}` ref `{value['ref']}`; actual stdout и committed Q bytes совпали"
    elif key=='native_preflight' and value['state']=='passed':
        item=value['receipt'];details=f"[actual receipt]({item['path']}); attempted_arcs=0; proposal_admitted=true; retained_execution_authorized=false"
    release_rows.append([label,value['state'],details])
parts.append(table(['Этап','Состояние','Сохранённое свидетельство'],release_rows))
parts.append('Наличие descriptor Q само по себе не объявляется успешной native admission. Проверка actual preflight заново проходит maintained Q/native/clean-dev admission и связывает exact published HEAD, Q и proposal; число attempted_arcs должно быть 0. Публикация подтверждается сохранёнными successful git process receipts, raw HEAD/ls-remote stdout и точными committed Q bytes. Отсутствующие артефакты остаются pending. Отдельный пользовательский launch confirmation здесь не создан и не подразумевается.')
if args.release_results:
    parts.append(table(['Release evidence input','SHA256'],[[f"[{args.release_results}]({args.release_results})",'`'+descriptor(args.release_results)['sha256']+'`']]))
'''
assert marker in source
source = source.replace(marker, newsection + marker)
start = source.index('if args.make_results:\n    text=text.replace')
end = source.index("name='first-experiment-report.'",start)
newtail = '''make_label=('завершён: '+make['state']) if args.make_results else 'выполняется; финальные количества тестов и ресурсы ожидаются'
text=text.replace('выполняется; финальные количества тестов и ресурсы ожидаются',make_label)
status_line='Полный Make: '+make['state']+'; distinct Q: '+release['qualification']['state']+'; публикация HEAD/remote: '+release['publication']['state']+'; actual zero-arc native preflight: '+release['native_preflight']['state']+'. Отдельное подтверждение запуска отсутствует.'
text=text.replace('Полный Make portable+live ещё выполняется; новый Q, публикация и отдельное подтверждение запуска ещё не завершены.',status_line)
text=text.replace('ожидаются; старый E46 Q не переиспользуется',release['qualification']['state']+' / '+release['publication']['state']+'; старый E46 Q не переиспользуется')
if full_qualification_complete:
    text=text.replace('окончательные исходники, квалификация ожидается','подготовка квалифицирована; запуск требует отдельного подтверждения')
    text=text.replace('После полного Make требуются окончательные source/API и native same-generation reviews, действительный новый Q и публикация квалифицированного состояния. Затем формируется concrete one-shot launch plan;','Полный Make и actual Q/publication/native-preflight evidence приняты для exact source181/proposal. Физический опыт ещё не выполнялся. Далее формируется concrete one-shot launch plan;')
text=text.replace('Весь отчёт и подготовка сохранены вне checkout, пока действует full freeze.','Этот экземпляр отчёта сохранён вне checkout; прежние версии и исходные receipts сохранены.')
'''
source = source[:start] + newtail + source[end:]
source = source.replace("'checkout_writes':False,'full_qualification_complete':False", "'checkout_writes':False,'full_qualification_complete':full_qualification_complete")
source = source.replace("'full_make':make['state'],'full_qualification_complete':False", "'full_make':make['state'],'full_qualification_complete':full_qualification_complete,'release_stages':{key:release[key]['state'] for key in ('qualification','publication','native_preflight')}")
with (folder/'render_report.v5.py').open('x') as stream:
    stream.write(source)
