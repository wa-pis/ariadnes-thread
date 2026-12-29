from pathlib import Path
folder=Path(__file__).parent
source=(folder/'render_report.v5.py').read_text()
changes={
    "'released-v5' if full_qualification_complete else 'make-v5' if args.make_results else 'pending-v5'":"'released-v6' if full_qualification_complete else 'make-v6' if args.make_results else 'pending-v6'",
    'Numerical rank threshold и transform words сохраняются и проверяются cold auditor.':'Rank threshold и SVD diagnostics сохраняются; cold auditor проверяет mapping сохранённых transform words и весь proposal/certificate в исходных семи координатах.',
    'При смерти процессов возможен incomplete raw receipt, право остаётся consumed, автоматического resume нет.':'При смерти процессов возможен incomplete raw receipt; если claim уже выполнен, право остаётся consumed. Автоматического resume нет.',
    'LaunchAgents не устанавливались, расписания и autorestart не включались.':'Постоянные LaunchAgents не устанавливались, расписания и autorestart не включались.',
    "'закрытие или >5noise полезного прогресса каждого блока; исходный Domain и trust box'":"'отдельные одинаковые caps для fine/coarse каждого блока; исходный Domain и trust box'",
}
for old,new in changes.items():
    assert old in source,old
    source=source.replace(old,new)
needle="parts.append('При нынешнем noise численный скоростной cap был бы '"
extra="parts.append('Для открытого блока caps задаются в gate-normalized units как `max(1, initial_norm − max(5noise, 4096ulp(initial_norm)))` отдельно для fine и coarse. Admission дополнительно требует fine closure либо строгое fine improvement >5noise; coarse обязан пройти свой cap и closure либо положительный progress. Это не требование максимизировать минимальный gain. Actual native T2 использует отдельные физические условия ниже.')\n"
assert needle in source
source=source.replace(needle,extra+needle)
with (folder/'render_report.v6.py').open('x') as stream:
    stream.write(source)
