# Единое дополнение: фактическая адресная очистка

**Все перечисленные операции подтверждены фактическими квитанциями.**

Исходные comparison01 и actual39 остаются неизменными. GB=10⁹B. «Было» — сохранённый единичный scan; «осталось» — exact logical subtraction только удалённых operands из того среза. Это не новый размер каталогов: более поздние логи/metadata и текущий Full08 в арифметику не добавлены. `st_blocks` — allocation references, не exclusive APFS blocks. Нового рескана, archive hashing или canonical записи нет.

| Каталог | Было GB | Удалено GB | Расчётный остаток GB | Что/почему сохранено |
|---|---:|---:|---:|---|
| [Full01](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-01) | 0.000089048 | 0.000000000 | 0.000089048 | C: preparation/refusal/source evidence; Full не запускался. |
| [Full02](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02) | 48.405331198 | 26.195367072 | 22.209964126 | C/D/F: interrupted Full02 raw/source/claim evidence, соседние JSON/cold.py, recovery anchors и unreviewed live/native inputs; failed .cow.tmp не включён в эти планы. |
| [Full03](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03) | 44.637133307 | 26.653332993 | 17.983800314 | C/D/F: watchdog/failure/source/raw/claim diagnostics, overlays, module anchors и прочие не допущенные payloads; 13 пустых consumer roots сохранены. |
| [Full04](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04) | 5.280354368 | 0.000000000 | 5.280354368 | C: Q0465 fixed/dynamic native package operands и authentic full/owner proof; эти fixture inputs не очищались. |
| [Full05](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05) | 43.588191936 | 26.653333448 | 16.934858488 | C/D/F: ENOSPC и failure/error/source/raw/claim diagnostics, overlays/anchors, не допущенные payloads; 13 пустых consumer roots сохранены. |
| [Full06](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06) | 5.282555848 | 0.000000000 | 5.282555848 | C: Q0467 fixed/dynamic native package operands и authentic full/owner proof; эти fixture inputs не очищались. |
| [Full07](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-07) | 0.000186637 | 0.000000000 | 0.000186637 | C: never-launched preparation/supersession proof; Full07 не получил qualification authority. |
| [Full08](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-08) | — | 0.000000000 | — | A/C: активный frozen run; manual cleanup его operands не затрагивает. Размер не покрыт исходным scan. |

| Историческая metadata Full | Birth UTC из saved scan | Files в saved scan | Allocation references GB до очисток | Исход |
|---|---|---:|---:|---|
| Full01 | 2026-12-30 11:01:04 | 12 | 0.000110592 | not launched |
| Full02 | 2026-12-30 11:08:48 | 488,100 | 47.556378624 | portable PASS; live interrupted SIGTERM |
| Full03 | 2026-12-30 20:27:50 | 303,780 | 43.337322496 | portable watchdog failure; live not run |
| Full04 | 2026-12-31 00:43:58 | 211,843 | 5.756538880 | local full PASS → historical Q0465 |
| Full05 | 2026-12-31 21:41:31 | 304,044 | 42.290302976 | portable ENOSPC/failures; live not run |
| Full06 | 2027-01-01 02:45:22 | 211,843 | 5.758742528 | local full PASS → historical Q0467 |
| Full07 | 2027-01-01 08:35:23 | 11 | 0.000204800 | not launched; later superseded before source changes |

File counts выше исторические. 26 emptied roots содержали ровно 5 200 regular files; leaf batches учитываются отдельно. Арифметический file decrement не заменяет свежий scan, поэтому текущие file counts/allocations не выдумываются.

| Другой закрытый/смешанный cohort | Было GB | Адресно удалено GB | Расчётный остаток GB | Граница |
|---|---:|---:|---:|---|
| [continuous-qualification-20261230](/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230) | 19.230234713 | 14.993359692 | 4.236875021 | Сохранены anchors, unique diagnostics/claims/raw/source и все не выбранные plan operands; это не blanket permanent KEEP всего root. |
| [continuous-qualification-20261230-retry01](/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230-retry01) | 14.109437158 | 9.988603971 | 4.120833187 | Сохранены anchors, unique diagnostics/claims/raw/source и все не выбранные plan operands; это не blanket permanent KEEP всего root. |
| [ci756-runtime-fixture-repair-01](/Users/agrudin/ariadna/e47-implementation-20261229/ci756-runtime-fixture-repair-01) | 26.354241127 | 7.261724847 | 19.092516280 | Сохранены anchors, unique diagnostics/claims/raw/source и все не выбранные plan operands; это не blanket permanent KEEP всего root. |
| [qualification](/Users/agrudin/ariadna/e47-implementation-20261229/qualification) | 16.950870705 | 1.668251907 | 15.282618798 | Сохранены anchors, unique diagnostics/claims/raw/source и все не выбранные plan operands; это не blanket permanent KEEP всего root. |
| [e46-recovery-20261228](/Users/agrudin/ariadna/e46-recovery-20261228) | 59.957383735 | 19.903744462 | 40.053639273 | Сохранены anchors, unique diagnostics/claims/raw/source и все не выбранные plan operands; это не blanket permanent KEEP всего root. |
| ↳ [E46 qualification-pytest-01 (часть E46, не слагаемое)](/Users/agrudin/ariadna/e46-recovery-20261228/qualification-pytest-01) | 40.732983887 | 19.903744462 | 20.829239425 | pytest-1 synthetic leaves адресны; science-01 и обязательный native pytest-2 исключены. |

| Операция | Exact operands | Logical удалено B | df available до B | df после B | Наблюдённая Δ B | Raw |
|---|---:|---:|---:|---:|---:|---|
| [26 roots](/Users/agrudin/ariadna/e47-implementation-20261229/closed-cold-preflight-cleanup-actual-01/result.json) | 26 | 13,733,601,857 | 31,840,030,720 | 45,599,899,648 | +13,759,868,928 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/closed-cold-preflight-cleanup-actual-command-01.process.json) |
| [39 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/duplicate-synthetic-archive-leaves-actual-01/result.json) | 39 | 20,280,858,156 | 39,471,525,888 | 59,752,558,592 | +20,281,032,704 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/duplicate-synthetic-archive-leaves-actual-command-01.process.json) |
| [15 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/duplicate-synthetic-archive-leaves-batch02-actual-01/result.json) | 15 | 7,800,330,060 | 58,082,459,648 | 65,880,399,872 | +7,797,940,224 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/duplicate-synthetic-archive-leaves-batch02-actual-command-01.process.json) |
| [24 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/duplicate-synthetic-archive-leaves-batch03-actual-01/result.json) | 24 | 13,255,611,840 | 67,869,642,752 | 67,866,796,032 | -2,846,720 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/duplicate-synthetic-archive-leaves-batch03-actual-command-01.process.json) |
| [42 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup42-actual-01/result.json) | 42 | 23,197,320,720 | 66,917,261,312 | 73,541,980,160 | +6,624,718,848 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup42-actual-command-01.process.json) |
| [32 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup32-actual-01/result.json) | 32 | 17,875,015,008 | 72,223,764,480 | 73,896,972,288 | +1,673,207,808 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup32-actual-command-01.process.json) |
| [13 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup13-actual-01/result.json) | 13 | 7,261,724,847 | 74,890,878,976 | 82,150,731,776 | +7,259,852,800 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup13-actual-command-01.process.json) |
| [15 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup15-actual-01/result.json) | 15 | 8,341,259,535 | 82,134,683,648 | 90,473,713,664 | +8,339,030,016 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup15-actual-command-01.process.json) |
| [3 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup3-actual-01/result.json) | 3 | 1,668,251,907 | 90,271,629,312 | 91,937,075,200 | +1,665,445,888 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup3-actual-command-01.process.json) |
| [38 leaves](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup38-actual-01/result.json) | 38 | 19,903,744,462 | 91,920,277,504 | 111,821,381,632 | +19,901,104,128 | [0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/reusable-synthetic-leaf-cleanup38-actual-command-01.process.json) |

Подтверждённый итог: **26 emptied roots + 221 archive leaves; 133,317,718,392 B logical**. Сумма 10 коротких наблюдённых `df` stage deltas: **87,299,354,624 B**. Это не exclusive physical reclaim и не непрерывная net delta между первым и последним checkpoint: между окнами работали host/APFS/Full08, а часть старых CoW blocks была shared. У batch24 `df` уменьшился на 2 846 720 B при exact logical unlink 13 255 611 840 B; causal physical reclaim ему не приписывается.

Последний включённый `df-after`: **111,821,381,632 B available**; это исторический момент операции, не обещание свободной ёмкости на будущий запуск. Перед запуском/новой очисткой нужна свежая фактическая `df` и ownership/protection admission. Permanent retained footprint и runtime peak различаются; hard quota/универсальная верхняя граница не установлены.

## Защищённая научная цепочка и классы данных

| Scientific run namespace | Files saved | Logical B saved | Allocation-reference B saved |
|---|---:|---:|---:|
| [first-01/run](/Users/agrudin/ariadna/e47-science-20261230/first-01/run) | 52,804 | 1,498,760,096 | 1,653,633,024 |
| [scoped-01/run](/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run) | 26,462 | 831,172,291 | 904,851,456 |
| [pareto-01/run](/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run) | 52,807 | 1,562,649,526 | 1,693,622,272 |
| [science-01/run](/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run) | 677,745 | 19,197,909,813 | 21,226,291,200 |
| Итого только эти 4 namespaces | 809,818 | 23,090,491,726 | 25,478,397,952 |

Это protected active scientific chain, не все global unique B и не exclusive APFS footprint. E46 science-01/run вложен в E46 root выше: складывать родителя и этот компонент нельзя. Original parent custody проверяет целые scientific namespaces; принятая пара T2/T3 не разрешает удалить остальные исходные run bytes. Сохраняются Q0467 retained33 inputs (56 560 332 B), named E45 baseline34, original Q/source/raw/lineage/permanent claims и canonical 32 native archive parts.

A — активные runtime/fixtures; B — уникальная scientific lineage; C — обязательные qualification/audit/recovery receipts; D — воспроизводимые synthetic inputs; E — staging/cache после доказанной ненужности; F — проверенные duplicates. Большой parent root может содержать несколько классов. D/E/F освобождаются только exact reviewed plan с retained recovery/ownership proof; неизвестные unique files остаются до отдельного решения. Исторический TOP30 и component view находятся в comparison01; их родительские/дочерние строки не складываются повторно.

Full04/06 сохранены: source review нашёл по 5 explicit loader operands для каждой из четырёх fixed/dynamic fixture roots, а не зависимость на каждый sibling pytest consumer. Освобождение extracted native members потребовало бы отдельного archive/member recovery proof. Эти операции этого не делали. Full06 retained pytest allocation refs около 5.738 GB — конечный retained fixture срез, а не peak всего qualification.

## Текущая lifecycle причина и повторяемое обслуживание

Реальное read-only наблюдение [13 current Full08 consumer roots](/Users/agrudin/ariadna/e47-implementation-20261229/full08-current-lifecycle-observation-command-01.stdout): все существуют и пусты (13/13, 0 entries), [raw0 / empty stderr](/Users/agrudin/ariadna/e47-implementation-20261229/full08-current-lifecycle-observation-command-01.process.json). Это прямое свидетельство cleanup passed mutable clones: старые 13×520 MB retained clone payloads здесь не повторились. Это не qualification verdict и не новый scientific запуск. Более ранний bounded `du` pytest checkpoint равен 1,276,825,600 B allocation refs; он исторический и не подменяет текущий размер.

Причина накопления: отдельные поколенческие pytest temporary roots плюс сохранявшиеся после passed tests mutable consumer copies; current bounded fixture builder не копирует весь historical archive в каждый тест. Старые ci-performance/source checkouts и отдельные cache/source trees требуют своей provenance/owner/dependency проверки, а не считаются автоматически permanent или мусором.

Штатная postqualification/abandoned процедура теперь имеет внешний reusable guarded runner: terminal owner evidence → existing retainer/extract обязательных inputs → verify selected retained mapping/recovery/independent exact dependency exclusion → fresh native PID/FD/cwd/protection snapshot → recorded dry-run → recorded exact-leaf execute → preserved-data guards/partial journal/df. Точка вызова после retainer, не owner finally до чтения fixture inputs. Source02/03/04 уже имеют реальные успешные batch receipts в таблице; source04 добавил только явно reviewed старые final183/E46 namespaces. Это отдельная bounded maintenance validation, не Full08 runtime/scientific authority. Maintained source freeze не изменялся, поэтому внешний runner сам по себе не требует Full09.

Отдельная ранняя root admission assertion про три используемых E46 backups отказала до admission/deletion. Коррекция различает два фактически используемых recovery archives и третий явно protected retained anchor; source04 guards не менялись. Original отказ и коррекция сохранены root как root-admission03-extra-anchor-check-correction-01.json.

Никаких directory/glob/age deletions, автоматического retry после partial failure или подмены required native inputs одним suite-summary. ENOSPC до write-ahead/unlink сохраняет текущий candidate; после unlink квитанция честно перечисляет уже удалённые leaves. Полная CAS/immutable shared-store миграция отложена: дубликаты подтверждены, но менять lineage/native loader contracts ради неё в frozen Full08 нельзя.

Основа: [comparison01](/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-01/full-generations-comparison-01.md), [неизменный actual39](/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-01/full-generations-comparison-addendum39-actual-02.md), [scientific dependency report](/Users/agrudin/ariadna/e47-implementation-20261229/scientific-lineage-dependency-review-01/report.json). Все числа этого дополнения получены из pinned saved metadata и actual receipts; live filesystem scan/project API/science не запускались.
