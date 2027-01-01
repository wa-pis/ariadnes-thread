# Текущий проектный footprint Full01–Full09 и TOP20

Один свежий metadata-only проход: **2027-01-01T18:49:37.216995+00:00 → 2027-01-01T18:53:39.359025+00:00**. Два дерева: `/Users/agrudin/ariadna` и `/Users/agrudin/dev/my/ariadna`. GB=10⁹ B. Содержимое научных файлов и архивов не читалось; переходов по symlink нет. Свежие размеры не получены вычитанием старой очистки.

Обработано 5,086,248 regular files и 192,213 каталогов; ошибок 0. Логически 326.628143 GB; allocation references 326.919987 GB. После устранения только повторных hardlink inode references: 323.739181 GB references. Ни одно из этих чисел не является exclusive APFS use или обещанием reclaim.

## Full01–Full09

| Full / абсолютный путь | Regular files | Logical GB | Allocation-reference GB | Смысл сохранённой истории |
|---|---:|---:|---:|---|
| [Full01 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-01](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-01) | 12 | 0.000089 | 0.000111 | Подготовка; не запускался. |
| [Full02 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02) | 488,079 | 22.210142 | 21.361152 | Исторический прерванный Full; не успешная квалификация. |
| [Full03 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03) | 301,175 | 17.984001 | 16.678646 | Исторический отказ watchdog; live не запускался. |
| [Full04 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04) | 211,851 | 5.280408 | 5.756609 | Исторический успешный Full/Q0465; реальные native operands сохранены. |
| [Full05 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05) | 301,436 | 16.935039 | 15.631598 | Исторический ENOSPC/ошибки; live не запускался. |
| [Full06 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06) | 211,851 | 5.282609 | 5.758812 | Исторический успешный Full/Q0467; реальные native operands сохранены. |
| [Full07 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-07](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-07) | 11 | 0.000187 | 0.000205 | Подготовка; не запускался. |
| [Full08 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-08](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-08) | 211,849 | 5.284340 | 5.760532 | Оба pytest-среза PASS; строгая квалификация отказала по raw-index freeze. |
| [Full09 — /Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-09](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-09) | 211,849 | 5.284371 | 5.760565 | Весь Full PASS; текущий base-retainer — отдельная операция, исход здесь не оценивается. |

## Вложенные компоненты Full

Каждая колонка ниже — часть соответствующего Full. Native scopes находятся внутри pytest; архивы тоже могут находиться внутри pytest/native. Их нельзя прибавлять к total или суммировать между колонками. Native определён по точным fixture-prefixes `test_frozen_ignition_clock_ori*` / `test_dynamic_native_prefix_*`; это классификация пути, не новая квалификация. Archive leaves — обычные файлы с archive/compression suffix или `.tar.gz.part-*`, а не доказательство их ненужности.

| Full | pytest logical / refs GB | Native fixture logical / refs GB | Archive logical / refs GB | Archive files / exact controls.tar.gz |
|---|---:|---:|---:|---:|
| Full01 | — | 0.000000 / 0.000000 | 0.000000 / 0.000000 | 0 / 0 |
| Full02 | 22.198884 / 21.349143 | 4.818873 / 5.273850 | 10.943280 / 10.019602 | 107336 / 14 |
| Full03 | 17.966288 / 16.660771 | 0.000000 / 0.000000 | 10.893830 / 9.937756 | 98394 / 15 |
| Full04 | 5.262442 / 5.738480 | 5.260825 / 5.736403 | 1.643078 / 1.713107 | 35326 / 0 |
| Full05 | 16.914877 / 15.611273 | 0.000000 / 0.000000 | 9.833826 / 8.877466 | 98178 / 15 |
| Full06 | 5.262412 / 5.738451 | 5.260795 / 5.736374 | 1.643048 / 1.713078 | 35326 / 0 |
| Full07 | — | 0.000000 / 0.000000 | 0.000000 / 0.000000 | 0 / 0 |
| Full08 | 5.262425 / 5.738455 | 5.260808 / 5.736387 | 1.643061 / 1.713091 | 35326 / 0 |
| Full09 | 5.262427 / 5.738455 | 5.260811 / 5.736387 | 1.643064 / 1.713091 | 35326 / 0 |

## TOP20 непересекающихся проектных buckets

Разбиение: непосредственные дочерние деревья `/Users/agrudin/ariadna`; контейнер `e47-implementation-20261229` раскрыт на его непосредственные дочерние деревья; canonical раскрыт на непосредственные дочерние деревья. Прямые файлы и метаданные контейнеров учтены отдельными остаточными buckets. Родитель и потомок не ранжируются одновременно.

| № | Абсолютный путь / scope | Files | Logical GB | Allocation-reference GB |
|---:|---|---:|---:|---:|
| 1 | [/Users/agrudin/ariadna/e46-recovery-20261228](/Users/agrudin/ariadna/e46-recovery-20261228) | 1,129,679 | 40.053828 | 42.252607 |
| 2 | [/Users/agrudin/ariadna/ci-performance-20261228](/Users/agrudin/ariadna/ci-performance-20261228) | 52,616 | 38.667061 | 35.584070 |
| 3 | [/Users/agrudin/ariadna/main-checks-20261225T063000Z](/Users/agrudin/ariadna/main-checks-20261225T063000Z) | 487,787 | 30.322342 | 30.746681 |
| 4 | [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02) | 488,079 | 22.210142 | 21.361152 |
| 5 | [/Users/agrudin/ariadna/e47-implementation-20261229/ci756-runtime-fixture-repair-01](/Users/agrudin/ariadna/e47-implementation-20261229/ci756-runtime-fixture-repair-01) | 325,677 | 19.092912 | 19.629191 |
| 6 | [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03) | 301,175 | 17.984001 | 16.678646 |
| 7 | [/Users/agrudin/ariadna/e47-implementation-20261229/custody](/Users/agrudin/ariadna/e47-implementation-20261229/custody) | 6,833 | 17.227868 | 17.243464 |
| 8 | [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05) | 301,436 | 16.935039 | 15.631598 |
| 9 | [/Users/agrudin/dev/my/ariadna/docs](/Users/agrudin/dev/my/ariadna/docs) | 17,697 | 15.778224 | 15.819739 |
| 10 | [/Users/agrudin/ariadna/e47-implementation-20261229/qualification](/Users/agrudin/ariadna/e47-implementation-20261229/qualification) | 351,479 | 15.282910 | 15.839961 |
| 11 | [/Users/agrudin/dev/my/ariadna/.git](/Users/agrudin/dev/my/ariadna/.git) | 59 | 11.904192 | 11.904377 |
| 12 | [/Users/agrudin/ariadna/ariadnes-thread](/Users/agrudin/ariadna/ariadnes-thread) | 5,137 | 11.070174 | 11.081634 |
| 13 | [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-09](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-09) | 211,849 | 5.284371 | 5.760565 |
| 14 | [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-08](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-08) | 211,849 | 5.284340 | 5.760532 |
| 15 | [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06) | 211,851 | 5.282609 | 5.758812 |
| 16 | [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04) | 211,851 | 5.280408 | 5.756609 |
| 17 | [/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230-retry02](/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230-retry02) | 212,129 | 5.268932 | 5.725004 |
| 18 | [/Users/agrudin/ariadna/e47-science-20261230](/Users/agrudin/ariadna/e47-science-20261230) | 133,351 | 4.664125 | 5.026279 |
| 19 | [/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230](/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230) | 101,870 | 4.237023 | 4.167610 |
| 20 | [/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230-retry01](/Users/agrudin/ariadna/e47-implementation-20261229/continuous-qualification-20261230-retry01) | 96,777 | 4.120981 | 4.039578 |

Полное разбиение содержит 518 buckets; его logical sum 326.628143 GB совпадает с суммой двух корней. TOP20 — только первые двадцать этих buckets.

## Именованный минимум обязательных зависимостей

Это точно выбранные loader/retained operands из существующего dependency review, измеренные в этом проходе. Они не исчерпывают категорию C, не определяют global unique B и не делают прочие файлы автоматически удаляемыми. Подгруппы и union не надо складывать повторно.

| Выборка | Selected / observed regular files | Fresh logical B | Fresh reference B |
|---|---:|---:|---:|
| Full04_Full06_exact_loader_operands20 | 20 / 20 | 1,999,829,535 | 1,999,892,480 |
| Q0467_retained33 | 33 / 33 | 56,560,332 | 56,623,104 |
| canonical_native_parts32 | 32 / 32 | 1,904,435,164 | 1,904,447,488 |
| known_union_only | 85 / 85 | 3,960,825,031 | 3,960,963,072 |

## Научные оригиналы: отдельный вложенный view

Эти exact namespaces сохраняются. E46 scientific run вложен в E46 bucket, а три E47 run — в E47-science bucket выше; повторно складывать их с TOP20 нельзя. Проверены только текущие метаданные, не научная целостность по байтам.

| Namespace | Files | Logical B | Reference B |
|---|---:|---:|---:|
| [/Users/agrudin/ariadna/e47-science-20261230/first-01/run](/Users/agrudin/ariadna/e47-science-20261230/first-01/run) | 52,804 | 1,498,760,096 | 1,653,633,024 |
| [/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run](/Users/agrudin/ariadna/e47-science-20261230/scoped-01/run) | 26,462 | 831,172,291 | 904,851,456 |
| [/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run](/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run) | 52,807 | 1,562,649,526 | 1,693,622,272 |
| [/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run](/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run) | 677,745 | 19,197,909,813 | 21,226,291,200 |

## Full04/06 expanded native: потенциальный следующий адресный scope

Существующий source note сохраняет по пять реальных loader operands для каждой из четырёх fixed/dynamic fixture roots. Extracted member payloads могут быть отдельным кандидатом только при полном recovery/ownership proof и отдельном разрешённом executor. Широкая авторизация безопасной очистки уже дана. Для этого конкретного expanded scope исполнитель ещё не подготовлен и не допущен; нового подтверждения пользователя не требуется. Удаления этот отчёт не выполняет. Manifest сам по себе не является резервной копией. Ни источник проверки, ни свежий размер не дают оценки exclusive physical reclaim.

| Expanded root | Fresh total logical GB | Возможные payload bytes после исключения именованных manifest/process B |
|---|---:|---:|
| [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04/pytest/pytest-of-agrudin/pytest-5/test_frozen_ignition_clock_ori0/native-controls](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04/pytest/pytest-of-agrudin/pytest-5/test_frozen_ignition_clock_ori0/native-controls) | 4.280647 | 4,233,166,831 |
| [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04/pytest/pytest-of-agrudin/pytest-5/test_dynamic_native_prefix_ori0/dynamic-native-controls](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04/pytest/pytest-of-agrudin/pytest-5/test_dynamic_native_prefix_ori0/dynamic-native-controls) | 0.027938 | 27,722,396 |
| [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06/pytest/pytest-of-agrudin/pytest-5/test_frozen_ignition_clock_ori0/native-controls](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06/pytest/pytest-of-agrudin/pytest-5/test_frozen_ignition_clock_ori0/native-controls) | 4.280647 | 4,233,166,831 |
| [/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06/pytest/pytest-of-agrudin/pytest-5/test_dynamic_native_prefix_ori0/dynamic-native-controls](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06/pytest/pytest-of-agrudin/pytest-5/test_dynamic_native_prefix_ori0/dynamic-native-controls) | 0.027938 | 27,722,396 |

Сумма этой условной вложенной payload-оценки: 8,521,778,454 B (8.521778 GB). Она не вычтена из текущих Full и не является готовым допуском конкретного executor.

## Почему размеры отличаются от предыдущей таблицы

Исторический [actual03 consolidation](/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-01/full-generations-comparison-consolidated-actual-03.md) подтверждает 26 очищенных synthetic roots и 221 archive leaf: 133,317,718,392 B logical. Сумма десяти коротких df deltas 87,299,354,624 B отражает разные окна и concurrent/APFS noise; это не exclusive reclaim и не непрерывная net delta. Предыдущие «остатки» там были арифметикой старого saved scan; все размеры этой таблицы измерены заново.

D/E/F не равны всему pytest/root: после адресных удалений остаются anchors, source/raw/qualification/claim receipts, реальные native loader inputs и ещё не рассмотренные synthetic expansions. Наличие исторической ссылки не делает всё дерево mandatory; отсутствие файла в этой небольшой known-selection не делает его мусором. Новая очистка в этом отчёте не выполнялась.

## Ограничения

- Measurements span one traversal interval while base03 may create legitimate canonical qualification files. No atomic filesystem snapshot or completeness of a changing namespace is claimed.
- Logical bytes sum regular-file st_size; allocated references sum regular-file and directory st_blocks*512. Symlinks and special-file payload sizes are not added; links are never followed.
- APFS clone/shared extents, sparse/compressed storage, snapshots and hardlinks prevent equating summed references with exclusive disk use or reclaim.
- Global hardlink de-duplication removes repeated regular inode references only; it does not identify shared APFS extents.
- Known dependency selection is an exact named lower bound, not all mandatory C, all unique B, or an approval to delete other files.
- Native expanded candidate is a nested logical view; a concrete executor is not yet prepared/admitted; broad safe-cleanup authorization already exists, and no archive/member payload revalidation is performed.

Сканирование шло при base03; меняющиеся законные output paths могут быть увидены до или после записи. Снимок не является atomic freeze/audit verdict. Сам каталог этого отчёта исключён из обхода, чтобы запись progress/raw не меняла результат.

Сырые квитанции и JSON: [/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-current-02/scan-01.process.json](/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-current-02/scan-01.process.json), [/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-current-02/report.json](/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-current-02/report.json).

Scheduling: запрос `nice -n 10` ОС отклонила (`nice: setpriority: Operation not permitted`). Скан завершился raw0; снижение приоритета не заявляется. Повторного обхода не было.

## По Full: старый срез → подтверждённое удаление → свежий остаток

GB=10⁹B. «Было» взято из сохранённого actual03, «удалено» — из завершённых адресных квитанций. «Сейчас» измерено новым проходом; более поздние файлы/metadata означают, что это не арифметика old−deleted. Общий объём mandatory C **по каждому Full неизвестен**; известная выборка85 файлов приведена отдельно.

| Full | Было GB (saved) | Удалено logical GB | Сейчас GB (fresh) | Почему осталось / доказательство |
|---|---:|---:|---:|---|
| Full01 | 0.000089048 | 0.000000000 | 0.000089048 | Подготовка; payload не создавался. [Full01 preparation](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-01) |
| Full02 | 48.405331198 | 26.195367072 | 22.210142410 | Смешанная история/anchors/неотобранные synthetic и live inputs; весь остаток не объявляется mandatory. [Full02 result](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02/result.json) |
| Full03 | 44.637133307 | 26.653332993 | 17.984001142 | Watchdog failure/raw/anchors и неотобранные inputs; весь остаток не объявляется mandatory. [Full03 result](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03/result.json) |
| Full04 | 5.280354368 | 0.000000000 | 5.280407648 | Реальные fixed/dynamic loader operands плюс expanded members; конкретный executor для последних ещё не допущен. [Full04 result](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04/result.json) |
| Full05 | 43.588191936 | 26.653333448 | 16.935038824 | ENOSPC failure/raw/anchors и неотобранные inputs; весь остаток не объявляется mandatory. [Full05 result](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-05/result.json) |
| Full06 | 5.282555848 | 0.000000000 | 5.282609128 | Реальные fixed/dynamic loader operands плюс expanded members; конкретный executor для последних ещё не допущен. [Full06 result](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261231-06/result.json) |
| Full07 | 0.000186637 | 0.000000000 | 0.000186637 | Подготовка; workload не запускался. [Full07 preparation](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-07) |
| Full08 | не измерялось | 0.000000000 | 5.284340036 | Первый saved scan его не покрывал; тесты PASS, строгий index-freeze отказал. [Full08 result](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-08/result.json) |
| Full09 | не измерялось | 0.000000000 | 5.284371432 | Первый saved scan его не покрывал; настоящий Full PASS, base-retainer отдельный. [Full09 result](/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20270101-09/result.json) |

Источник старого среза и всех десяти завершённых операций: [actual03](/Users/agrudin/ariadna/e47-implementation-20261229/disk-audit-20270101-project-01/full-generations-comparison-consolidated-actual-03.md). Никакого дополнительного обхода для этой сравнительной таблицы не было.
