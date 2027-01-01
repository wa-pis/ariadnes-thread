from pathlib import Path, PurePosixPath
from collections import Counter, defaultdict
import ast, hashlib, json, os, re, subprocess, zipfile

P = Path('/Users/agrudin/ariadna/e47-implementation-20261229/ci759-failed-portable-analysis-01')
D = P / 'members'
R = Path('/Users/agrudin/dev/my/ariadna')
HEAD = '0b47656641fd924956f07073c8f34a38424b8657'

def sha(p: Path) -> str:
    with p.open('rb') as s:
        return hashlib.file_digest(s, 'sha256').hexdigest()

def pin(p: Path) -> dict:
    return {'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha(p)}

def save(n: str, d: object) -> None:
    with (P/n).open('x') as s:
        json.dump(d,s,indent=2,sort_keys=True);s.write('\n')

def label(n: str) -> dict:
    return {'prefix': n[:120], 'chars': len(n), 'sha256': hashlib.sha256(n.encode()).hexdigest()}

archive=P/'artifact-archive-01.stdout'; manifest=json.loads((P/'artifact-members.json').read_bytes())
assert sha(archive)==manifest['archive_sha256']=='03d274489157f2ad7797b72edc3625d4ba36a0733142590f2ad6cd3141f28f17'
verified=[]
with zipfile.ZipFile(archive) as z:
    assert len(z.infolist())==62 and len(manifest['members'])==62
    for row in manifest['members']:
        n=row['path'];relative=PurePosixPath(n);f=D/n
        assert not relative.is_absolute() and '..' not in relative.parts and '\\' not in n
        assert f.is_file() and not any(q.is_symlink() for q in (f,*f.parents))
        assert f.stat().st_size==row['bytes'] and sha(f)==row['sha256']
        with z.open(n) as s: assert hashlib.file_digest(s,'sha256').hexdigest()==row['sha256']
        verified.append(dict(row,original_path=str(f)))
assert {r['path'] for r in verified}=={str(f.relative_to(D)) for f in D.rglob('*') if f.is_file()}
assert sum(r['bytes'] for r in verified)==126175485
expected=(D/'portable.after').read_text().splitlines(); assert expected==(D/'pytest/nodeids.txt').read_text().splitlines()
assert len(expected)==len(set(expected))==12898
index={n:i for i,n in enumerate(expected)}; events=Counter(); phases=Counter(); times=Counter(); starts=[]; reports=defaultdict(dict); last=[]; skips=Counter(); duplicates=[]
for line_number,line in enumerate((D/'pytest/events.jsonl').open(),1):
    e=json.loads(line);kind=e['event'];events[kind]+=1
    if kind=='collection': assert e['nodeids']==expected; continue
    n=e['nodeid']; assert n in index
    if kind=='start': starts.append(n)
    if kind=='report':
        phase=e['phase'];outcome=e['outcome'];phases[phase,outcome]+=1;times[phase]+=e['duration_s']
        if phase in reports[n]: duplicates.append((label(n),phase))
        reports[n][phase]=outcome
        if outcome=='skipped': skips[ast.literal_eval(e['skip_reason'])[2]]+=1
    last.append({'line':line_number,'event':kind,'node':label(n),'index_zero_based':index[n],**{k:e[k] for k in ['phase','outcome','duration_s'] if k in e}});last=last[-14:]
complete=[n for n in expected if {'setup','teardown'}<=reports.get(n,{}).keys() and (reports[n]['setup']!='passed' or 'call' in reports[n])]
passed=[n for n in complete if reports[n]==dict.fromkeys(['setup','call','teardown'],'passed')]
skipped=[n for n in complete if reports[n]=={'setup':'skipped','teardown':'passed'}]
partial=[n for n in expected if n in reports and n not in set(complete)]
assert complete==expected[:8565] and len(passed)==8540 and len(skipped)==25
assert partial==[expected[8565],expected[8624],expected[8625]] and not duplicates
counts=Counter();stdout_starts=[];progress=[];errors=[]
for line_number,line in enumerate((D/'pytest.stdout').open(),1):
    m=re.fullmatch(r'(PASSED|SKIPPED|FAILED|ERROR|XFAIL|XPASS)\b.*?\[\s*(\d+)%\]\s*',line.rstrip('\n'))
    if m: counts[m[1]]+=1;progress.append({'line':line_number,'outcome':m[1],'percent':int(m[2])})
    if 'CI start: ' in line:
        n=line.split('CI start: ',1)[1].rstrip()
        if n in index: stdout_starts.append(n)
    if re.match(r'^(FAILED\s|ERROR\s|E\s{2,}|##\[error\]|KeyboardInterrupt|Fatal Python error)',line): errors.append({'line':line_number,'prefix':line[:120]})
assert (D/'pytest.stderr').read_bytes()==b'' and sha(D/'pytest.stdout')==sha(D/'pytest.log')
log=P/'job-logs-02.stdout'; assert sha(log)=='aa02d9881c1e9053f58b6d0ebb414450e945b4516527e1d8b575b6b0fdd9619a'
markers=[]
for number,line in enumerate(log.open(),1):
    if "##[error]The action 'Run complete required lane' has timed out after 345 minutes." in line:
        markers.append({'line':number,'text':line.strip()})
assert len(markers)==1
snapshot=json.loads((D/'snapshot.before.json').read_bytes()); assert snapshot['head']==HEAD
source=P/'measured-source';source.mkdir();source_pins=[]
for relative in ['scripts/ci_runner.py','scripts/ci_report.py','.github/workflows/ci.yml']:
    raw=subprocess.check_output(['/usr/bin/git','-C',str(R),'show',f'{HEAD}:{relative}'],env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),stdin=subprocess.DEVNULL)
    assert hashlib.sha256(raw).hexdigest()==snapshot['files'][relative]
    f=source/Path(relative).name
    with f.open('xb') as s:s.write(raw)
    source_pins.append(dict(pin(f),measured_relative_path=relative))
seals={n:(D/n).exists() for n in ['pytest.result.json','pytest/summary.json','junit.xml','snapshot.after.json','result.json','verified.json']};assert not any(seals.values())
for row in verified:assert sha(D/row['path'])==row['sha256']
save('verified-leaves.json',{'archive':pin(archive),'manifest':pin(P/'artifact-members.json'),'leaves':verified,'zip_decompressed_hashes_match':True,'original_leaves_before_after_equal':True})
report={'schema':'ariadna-ci759-failed-portable-final-artifact-analysis-v1','head':HEAD,'status':'HOSTED_REQUIRED_STEP_TIMEOUT_CONFIRMED_INCOMPLETE_UNSEALED_PYTEST','artifact':pin(archive),'verified_leaves':pin(P/'verified-leaves.json'),'leaf_count':62,'uncompressed_bytes':126175485,'inventory':{'selected':12898,'unique':12898,'portable_and_plugin_and_collection_event_equal':True,'portable':pin(D/'portable.after'),'nodeids':pin(D/'pytest/nodeids.txt')},'events':{'source':pin(D/'pytest/events.jsonl'),'json_lines':sum(events.values()),'valid_jsonl':True,'event_counts':dict(events),'phase_outcome_counts':[{'phase':p,'outcome':o,'count':c} for (p,o),c in sorted(phases.items())],'observed_phase_duration_s':dict(times),'recorded_failed_phase_count':sum(c for (p,o),c in phases.items() if o=='failed'),'complete_whole_node_phase_tuples':len(complete),'whole_passed':len(passed),'whole_skipped':len(skipped),'complete_exact_ordered_prefix':8565,'skip_reasons':dict(skips),'nodes_with_phase_reports':len(reports),'nodes_without_phase_reports':12898-len(reports),'start_records':len(starts),'unique_starts':len(set(starts)),'nodes_without_start_records':12898-len(set(starts)),'partial_nodes':[{'node':label(n),'index_zero_based':index[n],'start_observed':n in set(starts),'phases':reports[n]} for n in partial],'last_events':last,'continuity_limit':'After setup index8565, the file jumps to call+teardown index8624, then start+setup index8625. Valid JSONL is not a continuous complete event history; the cause of the missing records is unknown.'},'stdout':{'source':pin(D/'pytest.stdout'),'same_bytes_as_pytest_log':True,'standalone_progress_outcomes':dict(counts),'last_progress_row':progress[-1],'recognized_start_labels':len(stdout_starts),'recognized_starts_equal_inventory_prefix':stdout_starts==expected[:len(stdout_starts)],'last_start_node':label(stdout_starts[-1]),'explicit_error_prefixes':errors,'limit':'Observed console outcomes do not replace complete phase tuples/JUnit/terminal seals.'},'stderr':pin(D/'pytest.stderr'),'mandatory_seals_present':seals,'cause':{'official_final_job_log':pin(log),'official_process':pin(P/'job-logs-02.process.json'),'decisive_marker':markers[0],'confirmed':'GitHub reports the required lane action timed out after its345-minute step limit. This conclusion uses the explicit marker, not elapsed time alone.','not_established':['Intrinsic deadlock or defective last test','Why the lane consumed345minutes','OOM or an assertion failure as the cause','Exact pytest exit code/raw signal/actor beyond the hosted timeout marker','Cause of the event-file continuity gap']},'last_unfinished_node':{'node':label(expected[8625]),'phases':reports[expected[8625]],'meaning':'start and passed setup recorded; no captured call/teardown result. Earlier index8565 also remains partial; index8624 has only call/teardown.'},'source_protocol':{'measured_sources':source_pins,'references':['ci_report.py:pytest_sessionfinish writes summary; complete requires setup/teardown and call after passed setup.','ci_runner.py:run/lane_run writes result/after snapshot and verifies summary/JUnit; those terminal seals are absent.','collections.after.json comes from the collection step before the lane; its suffix does not certify lane completion.']},'initial_job_log_get':{'process':pin(P/'job-logs-01.process.json'),'stdout':pin(P/'job-logs-01.stdout'),'stderr':pin(P/'job-logs-01.stderr'),'preserved':True,'reason_supplied_by_root':'gh rejected terminal escape sequences; root obtained02with --allow-escape-sequences.'},'limits':['No PASS or complete portable outcome is asserted.','Zero captured failures does not imply all selected tests passed.','Final job log and artifact are separate captures; no shared terminal process seal exists.'],'actions':{'new_api_calls_by_analysis':0,'tests_project_imports_native_canonical_or_claim_changes':0}}
save('report.json',report)
with (P/'report.md').open('x') as s:s.write(f"Official final log confirms the345-minute hosted required-step timeout at2026-12-31T21:13:05.1986138Z (line{markers[0]['line']}). It does not establish an intrinsic deadlock or the cause of test cost.\n\nZIP/all62original leaves rehashed against decompressed members and unchanged after analysis. Inventory12898. Complete recorded whole-node tuples:8540passed+25skipped. Recorded failed phases:0. Three partial nodes and a59-node sequence gap prevent treating events as a complete stream. Stdout has{dict(counts)}, reaches66%, and ends at the [final] case with start+passed setup only. All six mandatory terminal seals are absent. No portable PASS, final pytest exit/signal, or last-test defect is inferred.\n\nBoth original GET failure and root's successful final-log GET are preserved. No new API/test/native/project import/canonical/claim operation occurred.\n")
print(json.dumps({'report':pin(P/'report.json'),'timeout_marker':markers[0],'whole_passed':len(passed),'whole_skipped':len(skipped),'stdout_outcomes':dict(counts),'partial_nodes':len(partial)},sort_keys=True))
