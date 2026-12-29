"""Render the source181/final03 report from retained data; never run science."""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import json
import re
from typing import Any
from pathlib import Path
import statistics
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/Users/agrudin/dev/my/ariadna/src')
from space_nav.research_e31.tnw_refusal_contract import encode
from space_nav.research_precision_profiles import get_profile

ROOT = Path('/Users/agrudin/ariadna/e47-implementation-20261229')
OUT = Path(__file__).parent
REPO = Path('/Users/agrudin/dev/my/ariadna')
NUM = ROOT/'optimization/cold-final-03'
LIFE = ROOT/'lifecycle/qualified-03'

def load(path: Path) -> dict:
    return json.loads(path.read_bytes())

def descriptor(path: Path) -> dict:
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def table(headers: list[str], rows: list[list[object]]) -> str:
    return '\n'.join(['| '+' | '.join(str(cell).replace('|',r'\|') for cell in headers)+' |','| '+' | '.join(['---']*len(headers))+' |',*['| '+' | '.join(str(cell).replace('|',r'\|') for cell in row)+' |' for row in rows]])

def number(value: float | int) -> str:
    return format(value,'.12g')

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--make-results',type=Path)
parser.add_argument('--release-results',type=Path)
parser.add_argument('--output-version',help='New unique output suffix; existing evidence is never overwritten')
args=parser.parse_args()
draft=load(ROOT/'qualification/first-experiment-report-draft/first-experiment-draft.json')
input_path=REPO/'docs/adr/experiments/0460/observed-e46.json'; inputs=load(input_path)
proposal=load(NUM/'proposal/proposal.json'); p=proposal['proposal']; numerical=load(NUM/'verification.json')
comparison=load(NUM/'comparison.json'); study=load(NUM/'first-study-verification.json'); first=load(NUM/'first-proposal.json')
lifecycle=load(LIFE/'proof.json'); cold_life=load(LIFE/'cold-audit.json'); cold=load(NUM/'result.json')
seed=load(ROOT/'qualification/real-seed-03/result.json')
broyden_path=Path(draft['provenance']['broyden']['path']); broyden=load(broyden_path)
assert descriptor(broyden_path)['sha256']==draft['provenance']['broyden']['sha256']
assert broyden['columns']==draft['measured_broyden_columns']
assert len(proposal['sources'])==181 and proposal['sources']==cold_life['source_inventory_before']==study['source_inventory_before']
assert numerical['passed'] and cold_life['passed'] and seed['passed']
assert numerical['study_parity']['all7_offset_words_identical'] and numerical['study_parity']['all7_certificates_identical']
assert [row['candidate_hex'] for row in draft['controls']]==first['selection_metrics']['domain']['controls_and_phase_hex']
assert p['offset_hex']==[row['normalized_offset_hex'] for row in draft['controls']]
def pinned(item: dict[str, Any]) -> Path:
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
        assert pinned(value['head_stdout']).read_text()==head+'\n'
        _,remote_argv=successful_process(value['remote_process'])
        assert 'ls-remote' in remote_argv and remote_argv[-2:]==[remote,ref]
        assert pinned(value['remote_stdout']).read_text()==head+'\t'+ref+'\n'
        committed=pinned(value['committed_qualification'])
        assert descriptor(committed)['sha256']==release['qualification']['descriptor']['sha256']
        _,committed_argv=successful_process(value['committed_qualification_process'])
        assert 'show' in committed_argv
        qrelative=Path(release['qualification']['descriptor']['path']).relative_to(REPO)
        assert committed_argv[-1] in (head+':'+str(qrelative),'HEAD:'+str(qrelative))
        # The recorder admits literal HEAD:Q. Raw bytes and actual preflight
        # separately bind the same retained published HEAD and Q digest.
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
version=args.output_version or ('first-proposal-qualified-v9-campaign-pending' if full_qualification_complete else 'make-v9-campaign-pending' if args.make_results else 'pending-v9-campaign')
assert re.fullmatch('[A-Za-z0-9_.-]+',version)
campaign_path=ROOT/'qualification/campaign-steering-review-01/review.json'
campaign=load(campaign_path)
benchmark_path=ROOT/'qualification/learning-policy-benchmark-01/run-02/results.json'
benchmark=load(benchmark_path)
benchmark_verification_path=ROOT/'qualification/learning-policy-benchmark-01/verification.json'
benchmark_verification=load(benchmark_verification_path)
assert benchmark_verification['results']['sha256']==descriptor(benchmark_path)['sha256']
assert campaign['user_campaign_authorized'] is True and campaign['additional_user_confirmation_required'] is False
assert campaign['selected_first_proposal']['sha256']==descriptor(NUM/'proposal/proposal.json')['sha256']
assert benchmark['source181_unchanged'] and benchmark['first_proposal_unchanged']
assert benchmark['runtime']['nice']==19 and all(item['fine'] and item['coarse'] for item in benchmark['legacy_four_updates_exact'])
first_proposal_preparation_complete=full_qualification_complete
full_qualification_complete=False  # source181 is a first-pair snapshot, not the new continuous campaign.
data=deepcopy(draft)
data.pop('draft',None)
data.update({'schema':'ariadna-e47-first-experiment-final-source-report-v1','report_version':version,'full_qualification_complete':full_qualification_complete,'approval_requested':False,'full_make':make,'release_evidence':release,'final_source_qualification':{'source_state':'frozen181','source_count':181,'source_inventory_sha256':numerical['source_inventory_sha256'],'offline_numeric':True,'real_seed':True,'os_lifecycle':True,'full_make':make['passed'],'new_Q_published':release['qualification']['state']=='passed' and release['publication']['state']=='passed','native_preflight':release['native_preflight']['state'],'retained_experiment_authorized':False},'measured_dirtytree_base_head':proposal['head'],'measured_dirtytree_production_sources':proposal['sources'],'certificate':p['certificate'],'real_seed_cost':seed,'physical_validation':False,'retained_execution_authorized':False,'retained_E47_native_integrations':0,'native_integrations_during_report':0,'resource_quota':None,'future_elapsed_guarantee_s':None,'old_case37_partial_reused':False,'old_run_authority_consumed':True,'partial_case37_solver6_resumable':False,'first_proposal_record':first,'study_current_verification':numerical['study_parity'],'source_bound_study':study,'lifecycle_proof':lifecycle,'lifecycle_cold_audit':cold_life})
data.update({'user_campaign_authorized':True,'additional_user_confirmation_required':False,'user_campaign_authorization':campaign['authorization'],'user_authorization_is_conditional_on_successful_qualification':True,'first_proposal_preparation_complete':first_proposal_preparation_complete,'continuous_campaign_qualification_complete':False,'current_source181_scope':'final frozen preparation snapshot for first candidate; continuous validation executor and later episode still require qualification','campaign_steering_evidence_review':campaign,'learning_policy_retrospective_benchmark':benchmark,'learning_benchmark_verification':benchmark_verification,'learning_benchmark_verification_descriptor':descriptor(benchmark_verification_path),'reserved_first_experiment_stop_superseded_as_user_scope':True})
profiles={key:{'origin_mode':get_profile(key).origin_mode,'settings':get_profile(key).settings()} for key in (inputs['baseline']['profile'],inputs['t3']['profile'])}
data['native_profiles']=profiles
actual_profiles=deepcopy(profiles)
for value in actual_profiles.values():
    value['settings']['arrival-burn']['initial_step_s']=-value['settings']['arrival-burn']['initial_step_s']
data['actual_native_profiles_first_pair']=actual_profiles
comparisons=[]
for row in comparison['records']:
    q=row['proposal']; comparisons.append({'method':row['method'],'radius':row['radius'],'admitted':q['admitted'],'fine_gain_m':q['fine_reductions'][0]*10.,'coarse_gain_m':q['coarse_reductions'][0]*10.,'fine_v_m_s':q['fine_norms'][1]*1e-4,'coarse_v_m_s':q['coarse_norms'][1]*1e-4,'certificate_gap':q.get('certificate',{}).get('gap'),'reason':q.get('reason'),'wall_s':row['wall_s'],'cpu_s':row['cpu_s']})
data['comparison_16']=comparisons
current_study=[]
for row in study['records']:
    old=next(x for x in draft['first_study'] if x['radius']==row['radius'])
    current_study.append(old|{'admitted':row['proposal']['admitted'],'fresh_diagonal_screen':row['fresh_saved_diagonal_screen'],'offset_words_identical_to_prior':row['offset_words_equal'],'certificate_identical_to_prior':row['certificate_equal'],'current_certificate':row['proposal']['certificate'],'current_reason':row['proposal'].get('reason')})
data['first_study']=current_study
data['diagonal_curvature_screening']=[{'radius':r['radius'],'levels':r['fresh_saved_diagonal_screen']} for r in study['records']]
data['complete_atomic_proposal_directory']={'path':str(NUM/'proposal'),'members':[descriptor(f) for f in sorted((NUM/'proposal').iterdir()) if f.is_file()]}
paths={key:Path(item['path']) for key,item in draft['provenance'].items()}
paths.update({'proposal':NUM/'proposal/proposal.json','comparison':NUM/'comparison.json','cold_sequence':NUM/'result.json','real_seed':ROOT/'qualification/real-seed-03/result.json','final_verification':NUM/'verification.json','fresh_study':NUM/'first-study-verification.json','first_proposal':NUM/'first-proposal.json','lifecycle':LIFE/'proof.json','lifecycle_cold_audit':LIFE/'cold-audit.json','source_profiles':REPO/'src/space_nav/research_precision_profiles.py','source_optimizer':REPO/'src/space_nav/research_e47/optimization.py','source_owner':REPO/'src/space_nav/research_e47/owner.py','source_helper':REPO/'src/space_nav/research_e47/one_shot.py','source_reverse_flight':REPO/'src/space_nav/research_e38/flight.py','source_reverse_audit':REPO/'src/space_nav/research_e38/evidence.py'})
data['provenance']={key:descriptor(path) for key,path in paths.items()}
data['required_before_launch']=([item for needed,item in ((not make_complete,'complete full Make portable+live and immutable resource receipts'),(release['qualification']['state']!='passed','publish and admit new distinct Q with final source/API/native same-generation reviews'),(release['publication']['state']!='passed','retain actual publication HEAD and matching origin/dev proof'),(release['native_preflight']['state']!='passed','pass actual zero-arc native preflight after publication')) if needed]+['bind existing explicit full-campaign user grant to exact Q/proposal/one-shot plan without another user confirmation; qualify continuous strategy before later iterations'])
parts=[]
parts.append('# E47: первый шаг ρ = 1,5 и полная кампания — новое поручение пользователя')
parts.append('Пользователь явно авторизовал полную физическую кампанию E47 после успешной квалификации; дополнительного подтверждения не требуется. Подготовлен конкретный первый кандидат на замороженных **181 production source files**. Холодные static/propose/check, сборка настоящего сохранённого seed через NativeBoundary/Store и искусственный OS-прогон владельца процесса прошли. **Полный Make portable+live ещё выполняется; новый Q, публикация и отдельное подтверждение запуска ещё не завершены.** Этот отчёт фиксирует уже данную пользовательскую авторизацию, но не подменяет технические qualification/publication/preflight gates и не утверждает выполненную дугу или claim. Численные улучшения ниже — прогнозы; retained-физический эксперимент E47 не выполнялся.')
parts.append(f"Точный [proposal]({NUM/'proposal/proposal.json'}): `{descriptor(NUM/'proposal/proposal.json')['sha256']}`. [First-proposal record]({NUM/'first-proposal.json'}): `{descriptor(NUM/'first-proposal.json')['sha256']}`. Digest всех 181 исходников: `{numerical['source_inventory_sha256']}`. Measured base HEAD `{proposal['head']}` обозначает базу dirty working tree; новые файлы не приписываются этому старому commit. Финальная публикация должна сохранить точные source/runtime pins.")
parts.append('## Статус подготовки')
parts.append(table(['Проверка','Состояние'],[
 ['Authentic E46 prefix и observed 29-row input','saved-only проверен; complete=false, resume_authorized=false'],
 ['Cold final03: static / propose / stdlib check','passed; научные импорты заблокированы в static/check'],
 ['Real seed03: настоящий NativeBoundary/Store/frozen proposal','passed; native_dispatches=0; scientific_imports=[]'],
 ['OS03: quit/relaunch, cancel, death, duplicates','6 сценариев passed; общий owner.qualification принят холодно'],
 ['Полный Make portable+live','выполняется; финальные количества тестов и ресурсы ожидаются'],
 ['Новый distinct Q и публикация','ожидаются; старый E46 Q не переиспользуется'],
 ['User campaign grant / точный launch plan','полная кампания авторизована; exact Q/proposal/plan binding и technical admission ещё требуются'],
 ['Retained E47 integrations / claims при подготовке отчёта','0 / 0; physical_validation=false'],
]))
parts.append('## Исходный центр и семь управляющих величин')
parts.append('Сохранившиеся case6/7 E46 дают полный измеренный центр; шесть committed events и четыре принятые коррекции проверены без resume. Потерянный исторический центр около 8,26·10⁹ м с уже закрытой скоростью не реконструируется. Старая run authority потреблена; incomplete case37/solver6 сохранены и не повторяются. SI, SSB/J2000, TDB seconds since J2000; исходные силы, SPICE/kernel identities, geometry, eligibility и топливные проверки неизменны.')
parts.append(table(['Профиль','Позиция, м','Скорость, м/с','Mass residual, кг','Резерв, кг'],[
 [role,number(inputs[key]['residual']['position_m']),number(inputs[key]['residual']['speed_m_s']),number(inputs[key]['residual']['mass_kg']),number(inputs[key]['cutoff_reserve_kg'])]
 for role,key in [('T2 / case6','baseline'),('T3 / case7','t3')]]))
parts.append('Оба блока сейчас открыты. Исходные gates: позиция ≤10 м, скорость ≤10⁻⁴ м/с, масса ≤10⁻⁶ кг. Масштаб z — 1° для пяти углов и 10 с для двух длительностей; ||z||∞≤1,5. Десятичные SI значения предназначены для чтения; полные binary64 words и source pointers сохранены в JSON.')
parts.append(table(['Ось / единица','Центр SI','Кандидат SI','Представленная Δ SI','Кандидат hex'],[[str(c['axis'])+' '+c['name']+' ('+c['unit']+')',number(c['center_si']),number(c['candidate_si']),number(c['represented_delta_si']),'`'+c['candidate_hex']+'`'] for c in data['controls']]))
parts.append('Длительность отправления уменьшается на 15 с, прибытия увеличивается на 15 с; их сумма сохраняется. Domain feasible=true: analytic reserve '+number(data['domain']['analytic_reserve_kg'])+' кг, represented reserve '+number(data['domain']['represented_reserve_kg'])+' кг; исходные массы 2000/500 кг. Time margins, с: '+str(data['domain']['time_margins_s'])+'; elevation margins, рад: '+str(data['domain']['elevation_margins_rad'])+'. Actual native admission повторно проверяет прежние физические условия.')
parts.append('## Аффинный прогноз, независимый сертификат и его пределы')
parts.append(table(['Величина','Fine','Coarse'],[
 ['Позиция после шага, м',number(p['fine_norms'][0]*10),number(p['coarse_norms'][0]*10)],
 ['Улучшение позиции, м',number(p['fine_reductions'][0]*10),number(p['coarse_reductions'][0]*10)],
 ['Скорость после шага, м/с',number(p['fine_norms'][1]*1e-4),number(p['coarse_norms'][1]*1e-4)],
 ['Улучшение скорости, м/с',number(p['fine_reductions'][1]*1e-4),number(p['coarse_reductions'][1]*1e-4)],
]))
parts.append('Прогноз 1,8923 м/с существенно выше gate 10⁻⁴ м/с; ни один блок не объявлен закрытым. Profile noise p/v = '+str(data['noise_si'])+'; 5noise = '+str(data['actual_t2_strict_5noise_si'])+'. Fine/coarse разность векторов = '+str(data['fine_coarse_vector_spread_si'])+'. Эмпирическая directional column envelope с 5noise = '+str(data['empirical_column_plus_5noise_si'])+' (м, м/с). Это screening масштабы, а не строгие физические error bounds.')
cert=p['certificate']
parts.append(table(['Сертификат affine convex задачи','Значение'],[[k,number(cert[k]) if isinstance(cert[k],(float,int)) and not isinstance(cert[k],bool) else str(cert[k])] for k in ('method','passed','feasible','objective','lower_bound','gap','tolerance','primal_violation','stationarity_inf','complementarity_inf')]))
parts.append(f"SLSQP сообщает status={p['solver_status']}, success={p['solver_success']}; calls={p['solver_calls']}, iterations={p['solver_iterations']}. Допуск задаёт независимый `exact-rational-convex-box-lower-bound-v1`, не флаг success. Для неотрицательных dual multipliers выпуклый Lagrangian даёт нижнюю границу через минимум своей касательной на trust box. Feasibility и gap пересчитываются Fraction-арифметикой по точным представленным operands; SciPy/NumPy не требуются для replay. Multipliers могут создаваться NNLS/HiGHS, но не служат непроверяемым oracle. Допуск gap 10⁻⁷ относится к безразмерному objective.")
parts.append('Сертификат доказывает численную точность этой представленной affine-задачи с её convex constraints. Он не доказывает точность Jacobian или propagation, physical rank, bounded curvature, глобальную сходимость либо физическое закрытие миссии. Raw x/jac/fun и status сохраняются до координатных/affine вычислений, включая nonfinite/overflow отказы; safe workview отказной квитанции не выдаётся за точку solver. После такого численного отказа нет dispatch или radius shrink.')
parts.append('## После закрытия скорости: caps и normal/null координаты')
parts.append('При двух открытых блоках относительный quadratic objective сопровождается отдельными convex constraints полезного fine/coarse прогресса по обоим блокам. Когда скорость закрыта, она удаляется из objective: минимизируется позиционная невязка, а оба скоростных прогноза явно ограничены исходным cap с noise margin. Симметричное правило действует при закрытой позиции. Это изменение численной политики, а не физических gates.')
noise=data['noise_si']
parts.append(table(['Режим','Objective','Обязательные fine И coarse constraints'],[
 ['p и v открыты','Relative-block quadratic по обоим открытым блокам','отдельные одинаковые caps для fine/coarse каждого блока; исходный Domain и trust box'],
 ['v закрыта, p открыта','Только позиция','||v_f||, ||v_c|| ≤ 10⁻⁴−5noise_v; дополнительный directional uncertainty screen'],
 ['p закрыта, v открыта','Только скорость','||p_f||, ||p_c|| ≤ 10−5noise_p; дополнительный directional uncertainty screen'],
]))
parts.append('Для открытого блока caps задаются в gate-normalized units как `max(1, initial_norm − max(5noise, 4096ulp(initial_norm)))` отдельно для fine и coarse. Admission дополнительно требует fine closure либо строгое fine improvement >5noise; coarse обязан пройти свой cap и closure либо положительный progress. Это не требование максимизировать минимальный gain. Actual native T2 использует отдельные физические условия ниже.')
parts.append('При нынешнем noise численный скоростной cap был бы '+number(1e-4-5*noise[1])+' м/с до добавления column envelope. Fine и coarse обязаны отдельно удовлетворять `norm + 5noise + Σu_axis·|z_axis| ≤ original gate`. Для позиции нынешние 5noise='+number(5*noise[0])+' м больше 10 м: переносить этот noise на будущий position-closed режим и объявлять его допустимым нельзя. Неположительный cap или провал screen означают ненадёжную модель/необходимость validation, не доказанную физическую infeasibility и не разрешение ослабить gate. Текущий опыт остаётся joint-open; закрытый по скорости native-центр не выдумывается.')
parts.append('Чтобы stiff closed-block constraint оставался вычислимым, SVD fine матрицы закрытого блока выделяет до трёх численно resolved normal-направлений и дополняет basis до семи направлений. Resolved normal coordinates масштабируются через 1/max(1,σ), остальные через radius; все fine/coarse caps и Domain constraints затем применяются в полном семимерном пространстве. Это не замена задачи произвольной null-space проекцией и не удаление малых физических столбцов. Rank threshold и SVD diagnostics сохраняются; cold auditor проверяет mapping сохранённых transform words и весь proposal/certificate в исходных семи координатах. Аналитические stiff/scaling/closed-cap oracle tests покрывают оба симметричных режима.')
parts.append('Для сохранённого measured Jacobian gate-scaled condition ≈'+number(inputs['model']['surrogate_condition'])+'; шесть численных singular values = '+', '.join(number(v) for v in broyden['gate_scaled_singular_values'])+'. Его velocity submatrix имеет три численных singular values '+str(broyden['velocity_singular_values_m_s'])+' м/с на нормированную ось и четырёхмерное algebraic null space. Это структура данной конечной разности при открытой скорости 47,48 м/с, не доказательство physical rank; `physical_rank=null`. Fine/coarse agreement также не ограничивает общую коррелированную ошибку модели.')
parts.append('## Actual native profiles неизменны')
parts.append('Оба зарегистрированных профиля используют Tudat RKDP87 (`rkdp_87`), relative tolerance 10⁻¹⁴ и абсолютные SI tolerances `[10⁻⁶ м]×3, [10⁻⁹ м/с]×3, 10⁻¹² кг`. Origin mode — `arc-start-constant-inertial`; публичные состояния остаются SSB/J2000. T3 сохраняет T2 tolerances и уменьшает только указанные initial/maximum steps.')
profile_rows=[]
for profile_id,profile in profiles.items():
    role='T2' if '-t2-' in profile_id else 'T3'
    for arc in ('departure-burn','coast','arrival-burn'):
        v=actual_profiles[profile_id]['settings'][arc];profile_rows.append([role,arc+(' (reverse)' if arc=='arrival-burn' else ' (forward)'),number(v['initial_step_s']),number(v['minimum_step_s']),number(v['maximum_step_s'])])
parts.append(table(['Профиль','Дуга','Initial step, с','Minimum, с','Maximum, с'],profile_rows))
parts.append('В таблице указан signed initial step: actual reverse-arrival wrapper меняет его знак на отрицательный; minimum/maximum — положительные magnitudes. Registered forward-arrival recipes имеют initial +0,0625/+0,03125 с и сохраняются отдельно для последующего unreset confirmation, который не выполняется в первом pair. `assess_termination_on_minor_steps=false`; minimum-step handling — `throw_exception_below_minimum`; `accept_infinity_step=false`, `accept_nan_step=false`. Registered recipes и actual first-pair settings всех шести комбинаций сохранены в JSON и привязаны к неизменным source hashes профилей и reverse wrapper/audit. Обязательны прежние original-epoch/native endpoint receipts, независимая T3-проверка и все geometry/fuel/eligibility границы; новая численная политика не подменяет их solver certificate.')
parts.append('## Почему первым выбран ρ=1,5')
parts.append('ρ=1,5 сохраняет крупный совместный прогноз относительно эмпирической directional envelope и уменьшает измеренный диагональный curvature diagnostic по сравнению с ρ=2. Выбор не доказывает оптимальность или физическую безопасность; ρ=2 не объявлен неприемлемым. Это один информативный эксперимент, а не новый универсальный radius или исследовательская quota.')
rows=[]
for r in current_study:
    level=r['fresh_diagonal_screen'][1]
    rows.append([r['radius'],r['admitted'],number(r['forecast_position_gain_m']),number(r['forecast_final_norms_SI'][1]),number(r['gain_to_envelope'][0]),number(level['signed_diagonal_position_gain_m']),number(level['signed_diagonal_speed_m_s']),number(level['abs_diagonal_sum_position_m_speed_m_s'][0])+' / '+number(level['abs_diagonal_sum_position_m_speed_m_s'][1])])
parts.append(table(['ρ','Admitted','Affine gain p, м','Affine v, м/с','Gain/envelope p','Diag hypothesis gain p, м','Diag hypothesis v, м/с','Σ|diag| p / v'],rows))
parts.append('На окончательном solver все семь offset words, admissions и convex certificates точно совпали с first-study; ρ=1,25 по-прежнему admitted=false. Старые proposal receipts не объявлены текущим форматом: cold audit честно отказывает из-за отсутствующего `numerical_trace`; все семь предложений пересчитаны и проверены в новом формате. SHA модели совпадает с прежним при прежнем compact JSON encoding; различие с project canonical SHA обусловлено только кодированием.')
selected=next(r for r in current_study if r['radius']==1.5)
parts.append('Свежие диагональные гипотезы пересчитаны из тех же 29 measured rows для точных окончательных candidate words. При ширинах 0,25/0,125 результат ρ=1,5: gain '+number(selected['fresh_diagonal_screen'][0]['signed_diagonal_position_gain_m'])+' / '+number(selected['fresh_diagonal_screen'][1]['signed_diagonal_position_gain_m'])+' м, конечная скорость '+number(selected['fresh_diagonal_screen'][0]['signed_diagonal_speed_m_s'])+' / '+number(selected['fresh_diagonal_screen'][1]['signed_diagonal_speed_m_s'])+' м/с. Компоненты шага достигают 6/12 measured half-widths. Mixed derivatives и higher-order остаток не измерены; ни близость двух widths, ни Σ|diag| не дают physical error bound. При ρ=0,03125 gain247,269 м меньше derivative+5noise envelope≈371,656 м: scalar noise сам по себе недостаточен для выбора первого опыта.')
parts.append('## Все восемь радиусов E46/E47 на одних matrices')
parts.append('Fine/coarse/noise/domain идентичны; это 16 offline proposal+audit сравнений, а не разрешение на восемь физических попыток. Старое E46 objective сохранено для replay. Большие box дают практически одинаковый позиционный прогноз: общего физического выигрыша E47 эти числа не доказывают. В малых box прежнее objective жертвует открытой позицией ради скорости, а E47 отдельно ограничивает каждый блок.')
parts.append(table(['Метод','ρ','Admitted','Fine gain p, м','Coarse gain p, м','Fine v, м/с','Coarse v, м/с','Gap / причина'],[[r['method'],r['radius'],r['admitted'],number(r['fine_gain_m']),number(r['coarse_gain_m']),number(r['fine_v_m_s']),number(r['coarse_v_m_s']),number(r['certificate_gap']) if r['certificate_gap'] is not None else (r['reason'] or 'нет E47 certificate')] for r in comparisons]))
parts.append('Wall/CPU каждого proposal+audit находятся в JSON; первый E46 включает импорты, последующие calls тёплые, BLAS ограничен одним thread для сопоставимости измерения. Это не cold benchmark стоимости каждого solver. Static gates малых radii не обещают actual improvement: их gain может быть меньше derivative uncertainty envelope.')
parts.append('## Все семь измеренных ошибок Broyden')
parts.append('Независимый full observed refresh относится к тому же case6 и исходным 29 rows; все 84 fine/coarse числа реконструированы точно. Rel error = ||B_surrogate−B_observed|| / ||B_observed|| отдельно по трём компонентам позиции и скорости. Cosine показывает направление; абсолютные ошибки приведены на нормированную ось z. На потерянный velocity-closed исторический центр эти измерения не переносятся.')
parts.append(table(['Ось','Rel error p','Rel error v','Abs p, м/ось','Abs v, м/с/ось','F/C rel p','F/C rel v','Cos p / v'],[[r['axis'],number(r['relative_error_blocks'][0]),number(r['relative_error_blocks'][1]),number(r['absolute_error_blocks_SI'][0]),number(r['absolute_error_blocks_SI'][1]),number(r['fine_coarse_relative_blocks'][0]),number(r['fine_coarse_relative_blocks'][1]),number(r['cosines'][0])+' / '+number(r['cosines'][1])] for r in broyden['columns']]))
parts.append('Последняя good-Broyden секущая не идентифицирует семь физических столбцов: она может перераспределять дефект между столбцами и в зависимости, отсутствующие в физической branch support. Fine/coarse обновляются одной H-to-H секущей и потому коррелированы; их согласие не является двумя независимыми свидетельствами. E47 начинает с observed stencil, сохраняет endpoint support и проверяет accepted learning относительно исходной root envelope. Rejected/unresolved secant сохраняет minimal validation plan и durable stop; автоматического полного refresh нет. Physical rank остаётся null.')
parts.append('## Первый native опыт: неизменные actual gates и остановка')
parts.append('Actual T2 обязан быть complete/eligible, с положительным reserve и mass residual≤10⁻⁶ кг. Каждый открытый блок должен либо закрыться в исходный gate, либо одновременно показать строгое улучшение >5noise и ≥25% положительного fine forecast. Для выбранного шага quarter forecast = '+str(data['actual_t2_quarter_forecast_si'])+' (м, м/с); 5noise = '+str(data['actual_t2_strict_5noise_si'])+'. Это два отдельных условия, а не сумма quarterforecast+5noise. Уже закрытый блок обязан остаться закрытым.')
parts.append('Физический T2 rejection сохраняет rejection event и raw evidence, после чего T3 не запускается. Native failures сохраняют first-error там, где он был выпущен. T2 pass допускает независимо подготовленный полный T3 с frozen actual T2 cutoff/mass. Accepted center меняется лишь после passing pair, всех прежних geometry/eligibility/fuel/native проверок и согласия всех native boundaries T2/T3 по 10 м, 10⁻⁴ м/с, 10⁻⁶ кг с прежними exact-inclusive правилами. T3 не копируется из T2 и не заменяется прежним E45 certificate. Signed forecast defect измеряется по обоим блокам; curvature/model диагноз остаётся условным.')
parts.append('Frozen source181 сохраняет после первой candidate T2 и условной T3 durable local stop: конкретный отказ либо first-experiment-complete. Новое поручение supersedes этот stop как завершение всей кампании: после квалификации continuous entry следующий корректно допущенный episode продолжает итерации/проверки без повторного пользовательского согласования. Эти расширения пока не объявлены квалифицированными. Passing pair не означает orbit closure. Для последующего объявления numerical closure по-прежнему нужен unreset forward-arrival confirmation от actual полного forward state; здесь этот шаг не выполнен.')
parts.append('## Независимый владелец процесса: actual OS03')
casefacts={name:load(Path(item['path']))['facts'] for name,item in lifecycle['cases'].items()}
appfacts=casefacts['app_quit_relaunch']
parts.append('Проверен точный maintained one_shot.py, exact plist template и текущий runtime; затем настоящий common owner.qualification прошёл в холодном интерпретаторе с blocked NumPy/SciPy/TudatPy/SPICE. Полная production source inventory до/после одинакова. Синтетический LaunchServices/AppKit клиент закрылся и перезапустился; реальный Codex не закрывался. Наблюдатель имеет PPID1, worker — его ребёнок; обе libproc resource/jetsam coalitions совпадают у пары и отличаются от клиента и интерактивного приложения.')
parts.append(table(['Искусственный сценарий','Наблюдаемый результат'],[
 ['Client quit/relaunch',str(appfacts['first_client']['pid'])+' → '+str(appfacts['second_client']['pid'])+'; observer/worker birth и PID сохранены; heartbeats продолжаются'],
 ['Duplicate при занятой lease','отказ41 до потребления новой synthetic authority'],
 ['Duplicate уже consumed authority','отказ42 после освобождения lease'],
 ['Явная отмена','received SIGTERM15, target worker записан, raw wait status15 / returncode−15'],
 ['Worker death','pinned kill request SIGKILL9; raw wait9 / returncode−9'],
 ['Observer death','pinned kill request9; launchd завершил worker; exit receipt не выдуман; claim сохранён, lease освобождена'],
]))
parts.append('Все шесть временных jobs отсутствуют: exact launchctl print return113 с текстом missing-service; bootout возвращал3 после их автоматического удаления. KeepAlive=false, RunAtLoad=false, LaunchOnlyOnce=true, trigger keys отсутствуют; запуск — только явный kickstart. Постоянные LaunchAgents не устанавливались, расписания и autorestart не включались. Run01 остаётся prototype; run02 common audit отказал из-за неверно ожидавшегося print rc3, исходные failure receipts сохранены; final run03 принят.')
parts.append('Q связывает static helper/template/runtime proof. Поздний concrete plan связывает свежую app identity, exact argv/cwd/output и Q/proposal; машиночитаемая привязка уже данного user grant связывает digest этого плана без повторного вопроса пользователю. Actual libproc birth/parent/coalitions и launchctl job PID/args/plist проверяются до lease и claim, не по env marker. Cold audit архивного результата использует сохранённые OS facts. Подтверждён scope app quit/relaunch; logout/reboot persistence не обещается. При смерти процессов возможен incomplete raw receipt; если claim уже выполнен, право остаётся consumed. Автоматического resume нет.')
parts.append('## Стоимость первого pair и что ещё не измерено')
parts.append('Новый exact-word candidate меняет departure controls и ignition epochs: exact forward reuse не разрешён. Статический план содержит 4398 forward ladder segments и одну reverse arrival arc — 4399 свежих дуг T2; ещё 4399 выполняются только после passing T2. Это структура первого candidate в уже авторизованной после квалификации кампании, не исследовательская quota. Incomplete старый case37 не повторяется; normalized L∞ расстояние выбранного шага до него '+number(first['selection_metrics']['delta_from_case37_normalized_linf'])+'.')
rows=[]
for label,item in [('E46 case6 T2',data['historical_t2_cost']),('E46 case7 T3',data['historical_t3_cost'])]:
    r=item['resources']; rows.append([label,number(r['elapsed_s']),number(r['cpu_s']),r['maximum_resident_set_size'],item['observation_subtree_original_logical_cost']['bytes']])
rows.append(['Real cold seed03, native=0',number(seed['elapsed_s']),number(seed['cpu_s']),seed['maximum_resident_set_size_bytes'],'не измерено отдельно'])
for r in cold['records']:
    rows.append(['Cold final03 '+r['mode'],number(r['wall_s']),number(r['cpu_s']),r['maximum_rss_bytes'],'см. полный ledger'])
parts.append(table(['Измеренная операция','Wall, с','CPU, с','RSS bytes','Logical raw bytes'],rows))
cohort=first['empirical_resources']; cohort_rows=[]
for role in ('T2','T3'):
    times=[r['resources']['elapsed_s'] for r in cohort if r['role']==role]
    cpus=[r['resources']['cpu_s'] for r in cohort if r['role']==role]
    cohort_rows.append([role,len(times),number(min(times)),number(statistics.median(times)),number(max(times)),number(statistics.median(cpus))])
parts.append(table(['Полные свежие observations E46','N','Min wall, с','Median wall, с','Max wall, с','Median CPU, с'],cohort_rows))
parts.append('Историческая case6/7 pair заняла wall966,9904 с (16,12 мин), CPU955,3251 с, 1 479 430 731 logical bytes в 52 794 файлах. Сумма cohort medians ≈1005,56 с (16,76 мин) относится к observation work; отдельно real cold seed03 занял 182,44 с. Дополнительные Q auditors, preflight, source/runtime/SPICE checks, hashing/durability, final coldcheck и owner startup/cleanup ещё стоят времени. Полная будущая стоимость invocation не измерена: обещать весь опыт за 17 минут нельзя.')
parts.append('RSS исторических observations — process-lifetime high-water mark к seal, не независимый профильный peak. 1,8686 GB real seed03 — максимум отдельного cold assembly, не RAM limit. Время/память не ограничены новой quota; SPICE/ephemeris query count unavailable и не выдумывается. Logical bytes — объём прежних raw, не гарантия размера нового результата. Ресурсные оценки служат контролю уже авторизованной кампании; они не требуют нового пользовательского подтверждения.')
parts.append('## Полный Make и дальнейшие ворота')
parts.append(table(['Поле полной проверки','Значение по сохранённым artifacts'],[
 ['Состояние',make['state']],['Portable counts',str(make.get('portable')) if make.get('portable') is not None else 'ожидаются'],['Live counts',str(make.get('live')) if make.get('live') is not None else 'ожидаются'],['Wall / CPU, с',str(make.get('wall_s'))+' / '+str(make.get('cpu_s')) if make.get('wall_s') is not None else 'ожидаются'],['Maximum RSS bytes',str(make.get('maximum_rss_bytes')) if make.get('maximum_rss_bytes') is not None else 'ожидается'],['Before/after source / Git-status identity',str(make.get('source_inventory_verified_after_exit')) if make.get('source_inventory_verified_after_exit') is not None else 'проверяется после выхода'],['Immutable process/resource receipt',str(make.get('receipt')) if make.get('receipt') is not None else 'ожидается'],
]))
if first_proposal_preparation_complete:
    parts.append('Actual полный Make, distinct Q, publication HEAD/remote и zero-arc native preflight приняты для exact source181/proposal. Физический опыт этим отчётом не выполнялся. Concrete one-shot launch plan и machine-readable authority должны связать уже данное явное user grant с exact Q/proposal/plan. Новое пользовательское подтверждение не требуется. Для продолжения за пределами frozen first-pair entry отдельно квалифицируется continuous strategy; её готовность не предполагается. Этот экземпляр отчёта сохранён вне checkout; прежние версии и исходные receipts сохранены.')
elif make_complete:
    parts.append('Actual полный Make принят вместе с frozen before/after identity и immutable resource receipts. Distinct Q, publication HEAD/remote и actual zero-arc native preflight принимаются только при наличии соответствующих artifacts в таблице ниже. Concrete one-shot launch plan и machine-readable authority должны связать уже данное явное user grant с exact Q/proposal/plan. Новое пользовательское подтверждение не требуется. Для продолжения за пределами frozen first-pair entry отдельно квалифицируется continuous strategy; её готовность не предполагается. Этот экземпляр отчёта сохранён вне checkout; прежние версии и исходные receipts сохранены.')
else:
    parts.append('Полный Make пока не подтверждён завершённым immutable receipt и frozen before/after identity. После полного Make требуются окончательные source/API и native same-generation reviews, действительный новый Q, публикация и actual zero-arc native preflight. Concrete one-shot launch plan и machine-readable authority должны связать уже данное явное user grant с exact Q/proposal/plan. Новое пользовательское подтверждение не требуется. Для продолжения за пределами frozen first-pair entry отдельно квалифицируется continuous strategy; её готовность не предполагается. Этот экземпляр отчёта сохранён вне checkout; прежние версии и исходные receipts сохранены.')
parts.append('## Новый Q, публикация и actual zero-arc native preflight')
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
parts.append('Наличие descriptor Q само по себе не объявляется успешной native admission. Проверка actual preflight заново проходит maintained Q/native/clean-dev admission и связывает exact published HEAD, Q и proposal; число attempted_arcs должно быть 0. Публикация подтверждается сохранёнными successful git process receipts, raw HEAD/ls-remote stdout и точными committed Q bytes. Отсутствующие артефакты остаются pending. Отдельный повторный пользовательский launch confirmation не требуется: полная campaign grant уже дана. Machine-readable exact authority и technical admission всё ещё должны быть созданы/проверены.')
if args.release_results:
    parts.append(table(['Release evidence input','SHA256'],[[f"[{args.release_results}]({args.release_results})",'`'+descriptor(args.release_results)['sha256']+'`']]))
parts.append('## Новое поручение: историческая нелинейность и выбор первого шага')
parts.append('Проверены все507 manifest members исходного расследования,73 retained input members дополнительного velocity-constrained анализа и9 pinned corrected-oracle artifacts: mismatches=0. Существующие328 offline сравнений на7 центрах использованы; sweep не перезапускался. Дополнительный corrected conic oracle содержит350 строк; все84 fine/coarse matrix values и noise совпали с authenticated E47 input. Один observed центр остаётся velocity-open47,4835м/с; closed-speed historical J не восстановлен.')
parts.append(table(['Logged event / rho','Fine forecast gain p, м','Logged actual gain p, м','Forecast / actual v, м/с','Actual/predicted p / v'],[[str(row['event'])+' / '+row['radius'],row['forecast_reduction_SI']['position_m'],row['actual_reduction_SI']['position_m'],row['forecast_SI']['speed_m_s']+' / '+row['actual_SI']['speed_m_s'],row['actual_over_forecast_scalar_reduction']['position_m'][:14]+' / '+row['actual_over_forecast_scalar_reduction']['speed_m_s'][:14]] for row in campaign['historical_scalar_only']]))
parts.append('Это scalar logs потерянного запуска: три копии controller excerpts проверены по прежним SHA256; original public JSONL здесь повторно не хешировались, утраченные raw не переаудированы. Исторические case37/38 не превращают current incomplete recovery case37 в завершённую observation. Exact исторические offsets и signed endpoint vectors отсутствуют; logged accepted case38 не становится новым authenticated seed E47. Radius4 ухудшил оба блока, radius2 дал полезный, но существенно меньший forecast gain. Скалярные разности норм не называются signed vector defects.')
parts.append('Сохраняется exact final03 rho1,5: среди семи ранее исследованных кандидатов это обоснованный информативный выбор с крупным joint signal и меньшим diagonal diagnostic, чемrho2. Приrho≤1 diagonal hypothesis ухудшает позицию; rho1,25 имеет numerical primal refusal. Нет доказательства физически лучшего radius. Cosine E47 rho1,5/rho2 directions='+number(campaign['offset_r1_5_r2_cosine'])+', normalized L∞ difference='+number(campaign['offset_r1_5_r2_linf'])+'. Их words различны; historical scalar error нельзя переносить quadratic scaling на новый шаг. Mixed curvature не измерена, empirical/diagonal screening не является physical bound.')
parts.append('Corrected robust conic cap1e−4 приrho4 даёт≈62 028км affine gain; первоначальный inner cap8e−5 давал48 614км приrho4 и187 965км приrho8. Разные cap/recipe не смешиваются. Fine-only B нарушает coarse speed; vector-preserving D сохраняет открытую47,48м/с скорость. Приrho≤0,25 speed cap недостижим affine; при0,5 robust minimum≈2,29307e−4 выше gate; приrho2 robust closure ухудшает позицию. Поэтому форсировать закрытие скорости за первый шаг не следует. Rho4 —16/32 measured coarse/fine widths и остаётся диагностической экстраполяцией.')
parts.append('## Узкое сравнение safeguards, damping, structure и measurement options')
parts.append('328 прежних строк сравнивали objectives/solvers/radii, а не learning policies. Дополнительно выполнен один заранее описанный retrospective replay на том же saved E45 initial bridge и четырёх authentic accepted H-to-H secants. Все четыре canonical legacy aggregate updates побитно совпали с сохранёнными fine/coarse matrices. Endpoint decomposition реконструирован отдельно; его aggregate отличается от canonical legacy не более3,912e−7 gate units. Case6 held-out errors уже известны исследователю: это retrospective benchmark, а не blinded prospective validation. Правила guard/damping/structure зафиксированы до scoring, на held-out target не настраивались.')
benchrows=[]
for row in benchmark['policies']:
    metric=row['metrics']['residual']['fine'];direction=row['fixed_direction_scores']['1.5']['fine']['affine_direction_error_SI']
    benchrows.append([row['method'],number(metric['all_columns_error_SI'][0]),number(metric['all_columns_error_SI'][1]),number(direction[0]),number(direction[1]),', '.join(number(item['alpha']) for item in row['updates']) or row['role']])
parts.append(table(['Метод / information comparator','Column Frobenius error p, м/ось','Column error v, м/с/ось','rho1,5 directional error p, м','rho1,5 directional error v, м/с','Applied alpha / scope'],benchrows))
parts.append('Структурированный good update снижает all-column error относительно legacy, но оставляет большую directional ошибку: одного support исправления недостаточно. Fixed old-root guards отвергают все4 updates; максимально допустимое damping≈10⁻⁶ почти замораживает stale matrix. Этот guard означает необходимость validation, а не доказанную точность старого J: настоящая derivative curvature может выйти из прежней envelope. Это benchmark прежнего E41/E45 root, не симуляция нового production current-center root case6.')
parts.append('Partial0–4 comparator использует пять реально доступных в раннем partial refresh столбцов на том же case6;5/6 остаются явно stale. Directional comparators используют target directional action: почти нулевая ошибка на fitted direction является тождеством, не независимым успехом. На другом близком rho1,5/rho2 direction остаётся81,5–112,3млнм /9,37–13,05м/с error. Full observed reference имеет нулевую ошибку по определению. Эти information-consuming comparators не входят в held-out learning performance и не превращают one-dimensional measurement в полный7-column Jacobian. Полные left/right/group column errors, spectra и оба fixed-direction scores находятся в JSON benchmark; physical_rank=null.')
parts.append('Первый sandbox run сохранил nice-denial stderr и фактический nice0. Идентичный run02 проверен с nice19 и BLAS1; все12 policy score structures совпали. OS time: wall3,34с,user3,30с,sys0,02с,RSS36 634 624bytes. Никаких physical integrations/claims, source181 и exact final03 proposal не изменены. Это один узкий matrix replay, не повторение328 sweep.')
parts.append('## Авторизованная дальнейшая стратегия и техническая готовность')
parts.append('После qualified exact first T2 и условного genuine T3 passing pair является промежуточным результатом. Далее квалифицированный continuous entry должен продолжать accepted steps, необходимые probes, model validation и финальный unreset без новой команды пользователя. Numerical/certificate/scaling отказ сначала разрешается offline; generic refusal не вызывает blind halving или физический вывод. Actual signed endpoint/group defects и measured trust quality определяют смену направления, scale/radius и минимальную проверку. Root-envelope отказ может быть настоящей curvature; он требует cheapest scientifically adequate validation/subspace, а не автоматического28-probe refresh или финального science stop.')
parts.append('Directional held-out check или signed two-width stencil измеряет только выбранный subspace. Partial refresh сохраняет labels measured/surrogate/unknown и фиксирует неподдержанные оси. Full28 допустим при документированно неразрешённых relevant directions либо недостаточности более дешёвых проверок. Pure arrival-angle3/4/6 probe стоит одну reverse arc только при exact same-center/profile forward в том же новом native context. Seeded caches пусты и cross-context reuse=false; после rejected mixed step первоначальный accepted center может требовать нового full anchor. Unconditional one-arc cost не обещается.')
parts.append('При actual velocity closure работает position-only explicit F/C cap≤1e−4 с измеренным margin; симметрично для position closure. Неразрешимый margin требует response/noise validation, gates не ослабляются. Оба блока закрыты — genuine T3 и actual unreset forward-arrival orbit confirmation с исходными gates. Нет fixed iteration/time/refresh quotas. Допустимые завершения: подтверждённое замыкание, достоверный предел квалифицированного метода после предусмотренных проверок/альтернатив, ограничение физической постановки или неустранимый technical blocker. E46/consumed executions не повторяются.')
parts.append('User campaign authorization=true и additional_user_confirmation_required=false. Source181 technical snapshot остаётся first-pair entry; continuous validation executor, genuine E47 parent/alias/closed-parent bridge и последующая authority требуют отдельной технической квалификации, без нового разрешения пользователя. full_qualification_complete=false в этом экземпляре относится к полной непрерывной кампании; first_proposal_preparation_complete отдельно показывает завершённость exact first-proposal gates, когда появятся actual Make/Q/publication/preflight artifacts.')
parts.append(table(['Дополнительное свидетельство','SHA256'],[[f"[new user grant]({campaign['authorization']['path']})",campaign['authorization']['sha256']],[f"[campaign provenance review]({campaign_path})",descriptor(campaign_path)['sha256']],[f"[learning benchmark run02]({benchmark_path})",descriptor(benchmark_path)['sha256']],[f"[predeclared protocol]({ROOT/'qualification/learning-policy-benchmark-01/protocol.json'})",descriptor(ROOT/'qualification/learning-policy-benchmark-01/protocol.json')['sha256']]]))
parts.append('## Точные источники и atomic proposal ledger')
provenance_keys=['input','proposal','first_proposal','final_verification','fresh_study','comparison','cold_sequence','real_seed','lifecycle','lifecycle_cold_audit','broyden','costs','prefix','source_profiles','source_optimizer','source_owner','source_helper','source_reverse_flight','source_reverse_audit']
parts.append(table(['Артефакт','SHA256'],[[f"[{key}]({data['provenance'][key]['path']})",'`'+data['provenance'][key]['sha256']+'`'] for key in provenance_keys]))
parts.append(table(['Файл полной atomic directory','Bytes','SHA256'],[[f"[{Path(m['path']).name}]({m['path']})",m['bytes'],'`'+m['sha256']+'`'] for m in data['complete_atomic_proposal_directory']['members']]))
parts.append('Proposal.json и все return-*.json сохраняются вместе byte-for-byte; одна summary-строка не заменяет raw solver ledger. JSON отчёта содержит полные operands/certificates, 181 source pin, все 16 сравнений, семь Broyden columns, семь окончательно перепроверенных radii, native profile recipes и исходные resource receipts. Прежние numerical refusals, seed failure и OS02 failure сохранены отдельно; успех final03 их не стирает.')
text='\n\n'.join(parts)+'\n'
make_label=('завершён: '+make['state']) if args.make_results else 'выполняется; финальные количества тестов и ресурсы ожидаются'
text=text.replace('выполняется; финальные количества тестов и ресурсы ожидаются',make_label)
status_line='Полный Make: '+make['state']+'; distinct Q: '+release['qualification']['state']+'; публикация HEAD/remote: '+release['publication']['state']+'; actual zero-arc native preflight: '+release['native_preflight']['state']+'. Явная full-campaign user authorization дана; technical execution admission ещё не подразумевается.'
text=text.replace('Полный Make portable+live ещё выполняется; новый Q, публикация и отдельное подтверждение запуска ещё не завершены.',status_line)
text=text.replace('ожидаются; старый E46 Q не переиспользуется',release['qualification']['state']+' / '+release['publication']['state']+'; старый E46 Q не переиспользуется')
if first_proposal_preparation_complete:
    text=text.replace('окончательные исходники, квалификация ожидается','подготовка квалифицирована; запуск требует отдельного подтверждения')
    text=text.replace('После полного Make требуются окончательные source/API и native same-generation reviews, действительный новый Q и публикация квалифицированного состояния. Затем формируется concrete one-shot launch plan;','Полный Make и actual Q/publication/native-preflight evidence приняты для exact source181/proposal. Физический опыт ещё не выполнялся. Далее формируется concrete one-shot launch plan;')
text=text.replace('Весь отчёт и подготовка сохранены вне checkout, пока действует full freeze.','Этот экземпляр отчёта сохранён вне checkout; прежние версии и исходные receipts сохранены.')
name='first-experiment-report.'+version
json_path=OUT/(name+'.json'); md_path=OUT/(name+'.md')
with json_path.open('xb') as stream:stream.write(encode(data))
with md_path.open('x') as stream:stream.write(text)
members={'schema':'ariadna-e47-first-experiment-report-members-v1','report_version':version,'source_inventory_sha256':numerical['source_inventory_sha256'],'files':[descriptor(json_path),descriptor(md_path),descriptor(Path(__file__))],'native_dispatches_during_render':0,'checkout_writes':False,'full_qualification_complete':full_qualification_complete,'first_proposal_preparation_complete':first_proposal_preparation_complete}
with (OUT/('members.'+version+'.json')).open('xb') as stream:stream.write(encode(members))
print(json.dumps({'report':str(md_path),'json':str(json_path),'members':str(OUT/('members.'+version+'.json')),'source_count':len(proposal['sources']),'full_make':make['state'],'full_qualification_complete':full_qualification_complete,'release_stages':{key:release[key]['state'] for key in ('qualification','publication','native_preflight')}},sort_keys=True))
