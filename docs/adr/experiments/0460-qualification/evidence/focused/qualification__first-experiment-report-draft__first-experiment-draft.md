# E47: проект первого физического эксперимента, ρ = 1.5

Это проект до окончательной фиксации исходников и полной квалификации нового Q. Все улучшения — прогнозы сохранённой модели. Owner gate и итоговые исходники ещё не объявлены квалифицированными. Формирование отчёта не выполняло native integrations, не приобретало claims и не меняло старые данные. Нужны отдельное подтверждение пользователя и квалифицированный окончательный план запуска.

Численный кандидат: [cold-final-02 proposal](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-02/proposal/proposal.json), SHA256 `c674db2c89fd4bb10bd3ea154b3c3e4f0460c048b3279c0a24bec18ccf7b9ebc`. Его controls, fine/coarse нормы и уменьшения совпадают с выбранной строкой first-study. Измеренный dirty-tree base HEAD `d0609e00daed5fddeaf04560db345f81ba2d6558` — provenance рабочего дерева, а не утверждение, что новые исходники уже существовали в base commit. Receipt связывает 179 точных production source pins своего состояния. Более поздний owner-код требует повторных cold checks и окончательного Q.

## Аутентифицированный центр

Используется сохранившийся case6/7 прерванного E46. Свежий saved-only check подтвердил шесть committed events и четыре принятые коррекции. Complete=false, resume_authorized=false, physical_validation=false; старая run claim остаётся потреблённой, audit claim не получалась. Недоступный исторический центр около 8.26e9 м с закрытой скоростью не реконструируется.

| Профиль | Позиционная невязка, м | Скоростная, м/с | Массовая, кг | Резерв, кг |
| --- | --- | --- | --- | --- |
| T2 / case6 | 8918743382.35913 | 47.483507719436666 | 1.6393641999457031e-10 | 159.93371319725225 |
| T3 / case7 | 8918743383.945583 | 47.483507431943956 | 2.5352164811920375e-10 | 159.93371319725225 |

Оба блока открыты: исходные пределы 10 м и 1e-4 м/с; mass gate 1e-6 кг. Полный observed refresh содержит 29 завершённых строк; все 84 fine/coarse значения воспроизведены точно. Состояния — SI/SSB/J2000, время — секунды TDB от J2000. Исходные profile/eligibility/geometry/fuel/native проверки сохраняются.

## Семь точных управлений

Масштаб z: 1 градус для пяти углов и 10 секунд для двух длительностей; ρ ограничивает ||z||∞. Десятичные SI значения — для чтения; hex содержит точные binary64 operands. Δ вычислена между представленными candidate и center words; последние разряды могут отличаться от отдельного округления D·z. Кандидат задаётся полными words.

| Ось / единица | Центр SI | Кандидат SI | Δ SI | Кандидат hex | Δ hex |
| --- | --- | --- | --- | --- | --- |
| 0 Азимут отправления (rad) | 0.16566892305400863 | 0.18970165027724054 | 0.02403272722323191 | `0x1.84824c7f80fa5p-3` | `0x1.89c0905d47300p-6` |
| 1 Угол места отправления (rad) | 0.12217304774913622 | 0.14835298652905116 | 0.026179938779914938 | `0x1.2fd3b0cb3fe78p-3` | `0x1.acee9f37bebd4p-6` |
| 2 Длительность отправления (s) | 2774.516237958764 | 2759.516237958764 | -15.0 | `0x1.58f0850577bb1p+11` | `-0x1.e000000000000p+3` |
| 3 Азимут прибытия (rad) | -3.141587089123602 | -3.115407150343687 | 0.02617993877991509 | `-0x1.8ec5a95839b04p+1` | `0x1.acee9f37bec00p-6` |
| 4 Угол места прибытия (rad) | -0.10336515013982939 | -0.10450427723292847 | -0.0011391270930990877 | `-0x1.ac0cad501ee7bp-4` | `-0x1.2a9d8671822c0p-10` |
| 5 Длительность прибытия (s) | 3139.1862352016387 | 3154.1862352016387 | 15.0 | `0x1.8a45f5a3868cep+11` | `0x1.e000000000000p+3` |
| 6 Целевая фаза (rad) | 3.046653980069005 | 3.029128074289963 | -0.017525905779042006 | `0x1.83ba77ff3c44dp+1` | `-0x1.1f24fa09d7400p-6` |

Точные center/normalized-offset words и source JSON pointers сохранены в [машиночитаемом отчёте](first-experiment-draft.json). Суммарная длительность burns сохраняется: -15 с и +15 с.

## Аффинный прогноз и сертификат

| Величина | Fine | Coarse |
| --- | --- | --- |
| Позиция после шага, м | 8772032366.491621 | 8772051328.196957 |
| Улучшение позиции, м | 146711015.86750984 | 146692054.16217446 |
| Скорость после шага, м/с | 1.8922955165956483 | 1.888752568241184 |
| Улучшение скорости, м/с | 45.59121220284102 | 45.594755151195486 |

Прогноз скорости около 1.89 м/с всё ещё выше 1e-4 м/с. Ни положение, ни скорость модель не объявляет закрытыми. Profile noise: 3.526253191292973 м / 8.276107502065576e-07 м/с; 5noise: 17.631265956464865 м / 4.138053751032788e-06 м/с. Fine/coarse разность векторов: `[25518.363604496502, 0.003979753276860515]` (м, м/с). Эмпирическая column envelope: `[27211.950875484432, 0.007636021522758104]`; с добавлением 5noise: `[27229.582141440893, 0.007640159576509136]`. Это диагностические эмпирические масштабы, не строгие физические error bounds.

`exact-rational-convex-box-lower-bound-v1`: passed=true, feasible=true; objective=0.4844796327889289, lower_bound=0.4844796326038425, gap=1.8508643234717785e-10, tolerance=1e-07; primal_violation=0.0, stationarity_inf=1.9239399640043154e-10. Сертификат ограничивает ошибку решения данной выпуклой affine-задачи. Он не доказывает точность Jacobian, propagation, physical rank или глобальную сходимость. Exact rational operands сохранены в JSON.

Domain feasible=true: analytic reserve=159.93371319792547 кг, represented reserve=159.9337131971999 кг; исходные массы 2000/500 кг. Time margins, с: `[2759.516237974167, 83640.48376202583, 15737354.904673934, 3154.186235189438]`; elevation margins, рад: `[1.4224433402658454, 1.466292049561968]`. Точные epochs: `['0x1.d3de1f6af5aacp+29', '0x1.d3de75a716ec2p+29', '0x1.d3e8ab6af5aacp+29', '0x1.db69bbc232707p+29', '0x1.db6a1e53afd95p+29']`. Actual admission отдельно проверит прежние физические условия.

## Почему 1.5, а не 2 или очень малый box

При ρ=2 affine gain 251.968 млн м и скорость 1.215 м/с; при ρ=1.5 gain 146.711 млн м и скорость 1.892 м/с. Выбранный шаг сохраняет большой прогнозируемый сигнал относительно эмпирической envelope и уменьшает диагностический масштаб диагональной кривизны. ρ=2 не доказан неприемлемым, ρ=1.5 не доказан оптимальным или физически безопасным. Это информативный первый эксперимент, не новый универсальный лимит исследования.

| ρ | Affine gain p, м | Affine v, м/с | Gain/envelope p | Диагональная гипотеза gain p, м | Диагональная гипотеза v, м/с | Σ|diag| p / v |
| --- | --- | --- | --- | --- | --- | --- |
| 2.0 | 251968064.679 | 1.21460174319 | 6532.48242188 | 138689236.545 | 14.9160540312 | 217437919.407 / 40.5557368204 |
| 1.5 | 146711015.868 | 1.8922955166 | 5387.92755267 | 91809215.9256 | 5.67756539157 | 110816262.4 / 21.4879515188 |
| 1.25 | 79760141.4652 | 1.90707436221 | 3984.69300976 | 49180431.9465 | 1.78983067421 | 63784850.921 / 13.3035868662 |
| 1.0 | 10694305.6464 | 1.92185320277 | 834.903044729 | -3683826.35993 | 1.32407912221 | 31049665.8272 / 7.34644267503 |
| 0.75 | 6048.40616345 | 9.8802859586 | 0.672873085364 | -7338049.67651 | 9.71542668215 | 16354757.4313 / 4.08606461915 |
| 0.5 | 3911.66062832 | 19.5174212499 | 0.664719777172 | -3106128.52472 | 19.559686967 | 7139718.0185 / 1.9015737078 |
| 0.03125 | 247.269415855 | 42.7030405112 | 0.665317634209 | -10836.1160171 | 42.7056219054 | 26995.7193771 / 0.00994557028695 |

Диагональные вторые разности берутся из measured signed-axis stencil widths 0.25/0.125. В ρ=1.5 компоненты достигают 6/12 измеренных half-widths: это экстраполяция. Mixed derivatives не измерены, higher-order остаток неизвестен, сумма модулей диагональных членов не является physical bound. Две width-гипотезы при 1.5 дают gain 91.8107/91.8092 млн м и v 5.67724/5.67757 м/с; при 2 — gain 138.6927/138.6892 млн м и v 14.9153/14.9161 м/с. Их близость не ограничивает общую ошибку, которую обе модели могут разделять.

При ρ=.03125 gain247.269 м, derivative+5noise envelope371.656 м: gain/envelope=.665. Это погружение в эмпирическую model uncertainty; 247 м всё же больше scalar profile noise. Приρ=.5 gain3911.66 м против envelope5884.68 м. Приρ=2^-10/2^-11 gains24.589/21.556 м лишь немного выше 5noise17.631 м, поэтому actual >5noise строже четверти прогноза. Certificate не обещает actual improvement. Строка 1.25 в first-study сохраняет admitted=false.

## Все 16 сравнения на одинаковых матрицах

Fine/coarse/noise/domain совпадают. E46 — прежнее relative-block objective; E47 — явные двухблочные constraints и independent affine certificate. Радиусы здесь задают offline comparison, а не разрешают восемь физических попыток.

| Метод | ρ | Admitted | Fine gain p, м | Coarse gain p, м | Fine v, м/с | Coarse v, м/с | Gap / причина |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E46 | 8.0 | True | 1182049573.78 | 1181951510.78 | 1.26972370952 | 1.25344833187 | нет E47 certificate |
| E47 | 8.0 | True | 1182049573.78 | 1181951510.78 | 1.26972370997 | 1.25344833209 | 5.32233602133e-08 |
| E46 | 4.0 | True | 593672821.811 | 593614442.739 | 1.30829056953 | 1.29836952136 | нет E47 certificate |
| E47 | 4.0 | True | 593672817.595 | 593614438.523 | 1.30828980908 | 1.29836875506 | 3.49976219788e-08 |
| E46 | 2.0 | True | 251968064.672 | 251940629.181 | 1.21460174174 | 1.20961639702 | нет E47 certificate |
| E47 | 2.0 | True | 251968064.679 | 251940629.188 | 1.21460174319 | 1.20961640821 | 6.74561230219e-10 |
| E46 | 1.0 | True | 10694306.6492 | 10685606.2307 | 1.92185333452 | 1.9201228294 | нет E47 certificate |
| E47 | 1.0 | True | 10694305.6464 | 10685605.2279 | 1.92185320277 | 1.92012269782 | 1.52088916585e-11 |
| E46 | 0.5 | False | -133587138.242 | -133586139.882 | 1.95141027679 | 1.95149243696 | no-robust-two-block-prediction |
| E47 | 0.5 | True | 3911.66062832 | 18.5231399536 | 19.5174212499 | 19.5166033717 | 1.11243793938e-09 |
| E46 | 0.03125 | False | -16169165.1059 | -16168782.6712 | 41.1860900323 | 41.186176383 | no-robust-two-block-prediction |
| E47 | 0.03125 | True | 247.269415855 | 18.5231089592 | 42.7030405112 | 42.7030179703 | 1.54071878753e-09 |
| E46 | 0.0009765625 | False | -505155.082816 | -505143.14153 | 47.266743966 | 47.2667471655 | no-robust-two-block-prediction |
| E47 | 0.0009765625 | True | 24.5886600018 | 18.5231399536 | 47.3112200883 | 47.3112201669 | 1.6939632836e-09 |
| E46 | 0.00048828125 | False | -252576.480432 | -252570.509868 | 47.3749869233 | 47.3749885262 | no-robust-two-block-prediction |
| E47 | 0.00048828125 | True | 21.5562200546 | 18.5231399536 | 47.3971913295 | 47.397191374 | 1.69862646194e-09 |

В больших box прогнозы позиции E46/E47 практически совпадают: общего доказанного физического выигрыша здесь нет. В малых box старое objective жертвует открытой позицией ради скорости; constraints E47 соблюдают исходные prediction gates. Wall/CPU сохранены в JSON: proposal+audit, первый E46 включает импорты, остальные calls тёплые, один BLAS thread. Это не независимое сравнение cold стоимости каждого solver.

## Измеренная ошибка прежнего Broyden surrogate

Сравнение выполнено на том же case6 с независимыми full observed columns. Rel error = ||Bsurrogate−Bobserved||/||Bobserved|| отдельно по трёхмерным блокам; cosine показывает направление. На потерянный исторический центр эти величины не переносятся.

| Ось | Rel error p | Rel error v | Abs error p, м/норм.ось | Abs error v, м/с/норм.ось | Fine/coarse rel p | Fine/coarse rel v | Cos p / v |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 2.3718923915 | 2.30070247085 | 592738426.097 | 81.8474448902 | 5.58811529215e-05 | 4.79225960605e-05 | -0.180938603092 / -0.618407432781 |
| 1 | 0.574678926809 | 2.99304679646 | 146134654.53 | 24.3072316853 | 1.92589401916e-05 | 7.63451241042e-05 | 0.885818556775 / -0.322389797488 |
| 2 | 0.438961109958 | 0.46489474756 | 179845889.466 | 21.8173577187 | 2.81368559014e-07 | 2.72331443208e-07 | 0.999858852266 / 0.999688108384 |
| 3 | 382.413956764 | 0.184352438157 | 62340005.7108 | 19.5452716888 | 6.91239097296e-06 | 8.00865268447e-06 | -0.446743251807 / 0.983801663112 |
| 4 | 1015.05166197 | 0.434470835957 | 158347132.94 | 41.994288556 | 7.14596717305e-06 | 8.68745052253e-06 | -0.141064267143 / 0.915018995597 |
| 5 | 7464.80768232 | 1.17772634651 | 109714304.58 | 16.5318515775 | 1.0784553155e-06 | 2.57894843648e-07 | -0.812548172526 / 0.989440487427 |
| 6 | 44.8063295421 | 0.134870780989 | 19346437.58 | 24.9251563394 | 1.26148471768e-05 | 1.55883033052e-05 | -0.801515853724 / 0.992252494848 |

Good Broyden сохраняет последнюю секущую, но одна секущая не идентифицирует семь физических столбцов и может перераспределить дефект в физически отсутствующие зависимости. Fine/coarse обновляются одной H-to-H секущей и коррелированы; их согласие вдоль неё не является двумя независимыми свидетельствами. E47 начинает с полного observed stencil, сохраняет endpoint support и проверяет обучение. Rejected/unresolved secant сохраняет minimal validation plan и durable stop; автоматический полный refresh не назначается. Physical rank остаётся null.

## Actual admission и durable stop

Actual T2 обязан быть complete и eligible, с reserve>0 и mass residual<=1e-6 кг. Для каждого открытого блока требуется либо исходное закрытие (p<=10 м, v<=1e-4 м/с), либо одновременно строгое улучшение >5noise и >=25% положительного fine forecast. Здесь четверть прогноза: 36677753.96687746 м и 11.397803050710255 м/с. Это два отдельных условия, не сумма quarterforecast+5noise. Уже закрытый блок должен остаться закрытым. Никакой допуск не ослаблен.

T2 fail сохраняет original first-error/raw evidence и не запускает T3. T2 pass допускает независимый полный T3 с frozen actual T2 cutoff/mass. Accepted center меняется лишь после complete passing pair, прежних geometry/eligibility/mass/native проверок и согласия всех native boundaries профилей (10 м,1e-4 м/с,1e-6 кг с исходными exact-inclusive проверками). T3 не копируется из T2 и не заменяется старым E45 certificate. Signed forecast defect измеряется по обоим блокам; conditional nonlinearity diagnosis не объявляется доказанной причиной.

После первой candidate T2 и условной T3 опыт завершается durable stop. При отказе сохраняется конкретная причина; successful pair даёт first-experiment-complete. Автоматического второго кандидата, refresh или рестарта нет. Passing pair не означает orbit closure. Для будущей numerical closure остаётся обязательным исходный unreset forward-arrival confirmation от actual полного forward state.

## Стоимость, raw custody и ресурсы

Статический exact-word plan содержит 4398 forward ladder segments плюс 1 reverse arc:4399 новых дуг T2 и ещё 4399 только при допускающем T2. Старые case6/7 дают исходную пару/model под original identity. Departure controls и ignition epochs изменены; exact forward reuse для нового кандидата не разрешён. Partial case37 и solver6 остаются unconsumed и не переименовываются. Max normalized расстояние до raw case37: 2.6230261599196525.

| Измеренная операция | Wall,с | CPU,с | RSS bytes | Логические raw bytes |
| --- | --- | --- | --- | --- |
| E46 case6 T2 | 458.99000087499735 | 455.46400300000005 | 1393868800 | 734088501 |
| E46 case7 T3 | 508.0004267910008 | 499.8610579999995 | 1473724416 | 745342230 |
| Real cold seed02, native=0 | 174.31942558299488 | 168.19457 | 1854324736 | не измерено отдельно |

Пара case6/7: wall 966.9904276659981 с, CPU 955.3250609999996 с, 1479430731 logical bytes в 52794 файлах. Другая свежая case0/1 заняла около 1010 с. Ориентир propagation примерно 16–17 мин при полном successful T2/T3. Дополнительно измерены 174.319 с cold seed assembly; raw Q auditors, preflight, final coldcheck, hashing/durability и owner startup/cleanup стоят ещё времени. Общая будущая стоимость заранее не измерена: обещать весь запуск за 17 мин нельзя.

RSS старых observations — process-lifetime high-water mark к seal, не независимый пик профиля. 1.854GB real-seed — измеренный максимум отдельного cold assembly, не RAM limit. Лимит памяти/времени не установлен; SPICE/ephemeris query count unavailable, значение не выдумывается. Эти оценки — evidence для решения пользователя, не quota, timeout или новый лимит исследования. Старые raw bytes и claims не перезаписываются.

## Что требуется перед отдельным запуском

Root завершает final source freeze, portable+live full Make, source/API review, same-generation fixed+dynamic native qualification, final cold saved/real-seed checks и новый Q. Квалифицированный one-shot owner должен подтвердить независимость дочернего процесса от UI coalition, точные argv/runtime, start/exit evidence и cleanup; постоянного расписания/launch-on-load нет. После Q создаётся точный final launch plan, а отдельное подтверждение пользователя связывается с Q и proposal. До этого документ не разрешает ни первой дуги, ни claim. Молчание не является подтверждением.

## Проверяемые источники и полный proposal ledger

| Артефакт | SHA256 |
| --- | --- |
| [input](/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460/observed-e46.json) | `88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63` |
| [proposal](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-02/proposal/proposal.json) | `c674db2c89fd4bb10bd3ea154b3c3e4f0460c048b3279c0a24bec18ccf7b9ebc` |
| [comparison](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-02/comparison.json) | `9c6b9e17955a01997a02421e8838719208ee9aef25c4f0e3ade031f48b4a525a` |
| [cold_sequence](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-02/result.json) | `9f76ba0a9be6c653a230b67418eb105ef7e39c7b2aac6a2f16a5574e7b7a1d2c` |
| [study](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/first-study.json) | `4134e5e345dbfbe942f6fbedbed30d37da52a9ef563c1cfd2f16a37931adf7ea` |
| [screening](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/first-proposal-screening.json) | `d72aa9098df27777f168be0d4118ed4214d75e9bcef1f12fd3c56453364c0f0d` |
| [real_seed](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/real-seed-02/result.json) | `db9f5c1441c4bfd0136af6b07c2975170e73ee6ee419a7fdfa65521f0ed31e44` |
| [costs](/Users/agrudin/ariadna/e47-implementation-20261229/custody/historical-observation-cost-v2.json) | `65d844673473fac080a06a13dfaeb43bc9136a36c320b5373365cd1fd5fae6b6` |
| [prefix](/Users/agrudin/ariadna/e47-implementation-20261229/custody/prefix-summary.json) | `3ac76cfd5532b03a94bec8bfa6168b3fe03b799874600849732a110bf6cff4d8` |
| [broyden](/Users/agrudin/ariadna/e46-convergence-analysis-20261229/full_refresh_results.json) | `2c7adfe745e525dd9fa9fac3bcfb2ce073ae863012ee33df2cf152434a5609e7` |
| [static_plan](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-static-plan.json) | `80eb8826b7f6d2425c26cacc06d1b097184296784d2cf2af7e94c4711425e279` |

| Файл atomic proposal directory | Bytes | SHA256 |
| --- | --- | --- |
| [proposal.json](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-02/proposal/proposal.json) | 40812 | `c674db2c89fd4bb10bd3ea154b3c3e4f0460c048b3279c0a24bec18ccf7b9ebc` |
| [return-00000000.json](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-02/proposal/return-00000000.json) | 649 | `e93f47f40341b91cb99c351c34351e5f90f197eb8695c9f1d680fe507728145a` |
| [return-00000001.json](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-02/proposal/return-00000001.json) | 661 | `4cd7809beed9903d98e46a9955f024cee78941489fd04c4a3db04e89b3f6a0c4` |

Вся atomic directory proposal.json + return-*.json должна сохраняться byte-for-byte, чтобы её можно было восстановить вне checkout и выполнить standalone coldcheck с точной inventory. Checker связывает exact source/runtime identity; measured base HEAD проверяется как valid ancestor после descendant metadata publication. Обновление HEAD не выдаётся за наличие новых исходников в base commit. [JSON](first-experiment-draft.json) содержит полные operands, certificate,16 comparison,7 measured Broyden columns и original costs. Первый cold seed failure и прежние версии остаются в своих внешних каталогах.
