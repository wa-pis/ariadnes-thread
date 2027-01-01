# Будущий CAS: тестовые архивы и scientific lineage

Предложение не меняет текущую кампанию. Сначала использовать CAS для **новых синтетических тестовых архивов**; миграцию научной lineage выделить в отдельную последующую квалификацию. Текущие absolute paths, sealed namespaces, Q, native fixtures и permanent claims сохраняются. Никакой реализации или копирования этим документом не разрешено.

В проверенных именованных каталогах отдельного CAS-проекта не найдено; существующий addendum уже отмечает deferred CAS. Это компактное развитие той записи. Источники и пределы проверки перечислены в source-map.json.

Сохранённые девять точных планов подтверждают 221 различный синтетический archive leaf, побайтово одинаковый с реально сохранённым оригиналом: **119,584,116,535 B (119,58 GB) логических дубликатов**. Это исторический размер доказанных повторных копий, а не дополнительное место, которое CAS освободит сейчас: часть уже удалена отдельными проверенными операциями, остальные имеют собственные gates. Повторно считать этот объём как будущую экономию нельзя.

| Измеренная операция | Логически удалено | Наблюдавшийся net available delta |
|---|---:|---:|
| exact42 | 23.197 GB | +6.625 GB |
| exact32 | 17.875 GB | +1.673 GB |
| exact13 | 7.262 GB | +7.260 GB |
| exact15 | 8.341 GB | +8.339 GB |

Счётчик st_blocks, число файлов и независимые inode не показывают эксклюзивность APFS extents. Наблюдавшийся df delta включает параллельные записи Full08 и системы. Поэтому размер логического дубликата, известные shared blocks и фактически изменившаяся ёмкость — разные показатели; гарантированной текущей экономии в этом предложении **0 B**. Для scientific raw observations отдельный census одинаковых payload SHA не выполнялся: количественной оценки CAS-экономии нет. Нельзя считать parent-chain целиком повторной копией или обещать, что CAS устранит рост следующего all7 run.

CAS хранит один неизменяемый blob по паре **SHA256 + длина**. Отдельная запись владения сохраняет роль, исходный logical path, byte hash, необходимые mode/mtime/xattrs и provenance; одинаковые байты не объединяют научные наблюдения, события или claims в одну семантическую запись. Существующие archive parts могут стать объектами только при доказанном совпадении их точных bytes. Одинаковый размер либо похожее содержимое распакованного tar не являются таким доказательством.

1. Сначала новый fixture writer может создавать object один раз и материализовать независимые test consumers. APFS clone/COW допустим как storage implementation; обычное независимое копирование остаётся Linux/fallback-путём. Изменяемый consumer не должен менять объект или другой consumer. Текущая cleanup lifecycle остаётся обязательной: CAS не заменяет завершение owned временных копий и сохранение failed diagnostics.
2. Ввести новый явный manifest/schema для новых outputs. Append-only публикация объекта: полная запись, flush/fsync, проверка SHA/длины, атомарное завершение без перезаписи существующего объекта. Параллельные writers и crash tails не должны выдавать неполный blob за готовый. Учёт owner manifests/leases и восстановление должны быть самостоятельными от наличия объекта. Пока ни один текущий reader не переключается.
3. Проверить read-only compatibility на сохранённых данных без native recollection, физики или новых claims. Старые loaders открывают конкретные absolute/relative paths, проверяют recursive custody, whole-file maps и оригинальные Q/fixtures. Простая подмена пути CAS URI, symlink или hardlink ломает часть этих контрактов либо независимость будущих записей. Recovery должен уметь восстановить точные legacy names/bytes и требуемые metadata; если inode/namespace входят в held evidence, такой namespace сохраняется, а миграция получает отдельное честное новое receipt, не переписывает старое.
4. Только после отдельной квалификации и актуальных source/full/native/CI/preflight gates рассматривать новый scientific writer/reader. Импорт старой lineage — последующая явно выбранная миграция с capacity budget, byte-for-byte проверкой и обратимым mapping. Начать с новых outputs позволяет не создавать на том же диске ещё одну гигабайтную копию всей науки. Никаких переносов текущих parent roots или повторного научного расчёта ради CAS.

Пять permanent claim-файлов из сохранённого dependency graph остаются самостоятельными необратимыми записями: CAS не отменяет consumed claim, не переносит claim domain и не создаёт право запуска. Четыре научных parent roots, 33 retained inputs Q0467, named E45 baseline members и оригинальные Full04/06 fixed/dynamic native operands сохраняются; оригинальные E46 Q0458/native pytest-2 и последующая квалификация также остаются отдельными roots. Manifest references, Git-retained evidence, pending recovery и активные owner leases являются корнями удержания. Ни reference count, ни возраст файла сами по себе не разрешают garbage collection.

После перехода допустим только отдельный dry-run GC: complete reachability от всех утверждённых roots, явный список кандидатов, отсутствие активных writers/readers, восстановимость и согласованный transactional checkpoint. Неоднозначные ссылки, недоступные ancestors, повреждённый manifest или чужой owner означают отказ от удаления. Отсутствие blob должно давать точный cold refusal; никакого скрытого rerun/native fallback. Физическую экономию измерять native-host df до/после на известном scope и отдельно записывать concurrent I/O.

Минимальные будущие проверки: same bytes/different roles; damaged/missing blob; crash before/after object publication; concurrent writers; mutation isolation для двух materializations и объекта; unsupported clone fallback; exact legacy restore; recursive parent/native receipt replay; непрерывность claims; GC refusal при активном lease и неполном graph. Это требования к будущей реализации, не выполненные здесь тесты и не утверждение её готовности.

Артефакты savings-basis.json и source-map.json содержат точные сохранённые основания. Здесь не было нового filesystem sweep, чтения scientific/native payloads, изменения manifests/claims, canonical writes, миграции или очистки.
