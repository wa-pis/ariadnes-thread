# E47: первый шаг ρ = 1,5 и полная кампания — новое поручение пользователя

Пользователь явно авторизовал полную физическую кампанию E47 после успешной квалификации; дополнительного подтверждения не требуется. Подготовлен конкретный первый кандидат на замороженных **181 production source files**. Холодные static/propose/check, сборка настоящего сохранённого seed через NativeBoundary/Store и искусственный OS-прогон владельца процесса прошли. **Полный Make: passed; distinct Q: pending; публикация HEAD/remote: pending; actual zero-arc native preflight: pending. Явная full-campaign user authorization дана; technical execution admission ещё не подразумевается.** Этот отчёт фиксирует уже данную пользовательскую авторизацию, но не подменяет технические qualification/publication/preflight gates и не утверждает выполненную дугу или claim. Численные улучшения ниже — прогнозы; retained-физический эксперимент E47 не выполнялся.

Точный [proposal](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/proposal/proposal.json): `e6fe742f8085ff043e01009b02b18f465a91334bc3a7ce68dc7c0d681e2b1fa3`. [First-proposal record](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/first-proposal.json): `482240ae6e2c5794aa9f0a06a5fecbb714812e2c17eeacdb0417d2d16412b624`. Digest всех 181 исходников: `5cf7123d737fd45e293f722a1b57cba6349876753cfeefbee50239e09565569e`. Measured base HEAD `6a08ca2d2bc2c85a9ae43b6b19fe7c1652d0d016` обозначает базу dirty working tree; новые файлы не приписываются этому старому commit. Финальная публикация должна сохранить точные source/runtime pins.

## Статус подготовки

| Проверка | Состояние |
| --- | --- |
| Authentic E46 prefix и observed 29-row input | saved-only проверен; complete=false, resume_authorized=false |
| Cold final03: static / propose / stdlib check | passed; научные импорты заблокированы в static/check |
| Real seed03: настоящий NativeBoundary/Store/frozen proposal | passed; native_dispatches=0; scientific_imports=[] |
| OS03: quit/relaunch, cancel, death, duplicates | 6 сценариев passed; общий owner.qualification принят холодно |
| Полный Make portable+live | завершён: passed |
| Новый distinct Q и публикация | pending / pending; старый E46 Q не переиспользуется |
| User campaign grant / точный launch plan | полная кампания авторизована; exact Q/proposal/plan binding и technical admission ещё требуются |
| Retained E47 integrations / claims при подготовке отчёта | 0 / 0; physical_validation=false |

## Исходный центр и семь управляющих величин

Сохранившиеся case6/7 E46 дают полный измеренный центр; шесть committed events и четыре принятые коррекции проверены без resume. Потерянный исторический центр около 8,26·10⁹ м с уже закрытой скоростью не реконструируется. Старая run authority потреблена; incomplete case37/solver6 сохранены и не повторяются. SI, SSB/J2000, TDB seconds since J2000; исходные силы, SPICE/kernel identities, geometry, eligibility и топливные проверки неизменны.

| Профиль | Позиция, м | Скорость, м/с | Mass residual, кг | Резерв, кг |
| --- | --- | --- | --- | --- |
| T2 / case6 | 8918743382.36 | 47.4835077194 | 1.63936419995e-10 | 159.933713197 |
| T3 / case7 | 8918743383.95 | 47.4835074319 | 2.53521648119e-10 | 159.933713197 |

Оба блока сейчас открыты. Исходные gates: позиция ≤10 м, скорость ≤10⁻⁴ м/с, масса ≤10⁻⁶ кг. Масштаб z — 1° для пяти углов и 10 с для двух длительностей; ||z||∞≤1,5. Десятичные SI значения предназначены для чтения; полные binary64 words и source pointers сохранены в JSON.

| Ось / единица | Центр SI | Кандидат SI | Представленная Δ SI | Кандидат hex |
| --- | --- | --- | --- | --- |
| 0 Азимут отправления (rad) | 0.165668923054 | 0.189701650277 | 0.0240327272232 | `0x1.84824c7f80fa5p-3` |
| 1 Угол места отправления (rad) | 0.122173047749 | 0.148352986529 | 0.0261799387799 | `0x1.2fd3b0cb3fe78p-3` |
| 2 Длительность отправления (s) | 2774.51623796 | 2759.51623796 | -15 | `0x1.58f0850577bb1p+11` |
| 3 Азимут прибытия (rad) | -3.14158708912 | -3.11540715034 | 0.0261799387799 | `-0x1.8ec5a95839b04p+1` |
| 4 Угол места прибытия (rad) | -0.10336515014 | -0.104504277233 | -0.0011391270931 | `-0x1.ac0cad501ee7bp-4` |
| 5 Длительность прибытия (s) | 3139.1862352 | 3154.1862352 | 15 | `0x1.8a45f5a3868cep+11` |
| 6 Целевая фаза (rad) | 3.04665398007 | 3.02912807429 | -0.017525905779 | `0x1.83ba77ff3c44dp+1` |

Длительность отправления уменьшается на 15 с, прибытия увеличивается на 15 с; их сумма сохраняется. Domain feasible=true: analytic reserve 159.933713198 кг, represented reserve 159.933713197 кг; исходные массы 2000/500 кг. Time margins, с: [2759.516237974167, 83640.48376202583, 15737354.904673934, 3154.186235189438]; elevation margins, рад: [1.4224433402658454, 1.466292049561968]. Actual native admission повторно проверяет прежние физические условия.

## Аффинный прогноз, независимый сертификат и его пределы

| Величина | Fine | Coarse |
| --- | --- | --- |
| Позиция после шага, м | 8772032366.49 | 8772051328.2 |
| Улучшение позиции, м | 146711015.868 | 146692054.162 |
| Скорость после шага, м/с | 1.8922955166 | 1.88875256824 |
| Улучшение скорости, м/с | 45.5912122028 | 45.5947551512 |

Прогноз 1,8923 м/с существенно выше gate 10⁻⁴ м/с; ни один блок не объявлен закрытым. Profile noise p/v = [3.526253191292973, 8.276107502065576e-07]; 5noise = [17.631265956464865, 4.138053751032788e-06]. Fine/coarse разность векторов = [25518.363604496502, 0.003979753276860515]. Эмпирическая directional column envelope с 5noise = [27229.582141440893, 0.007640159576509136] (м, м/с). Это screening масштабы, а не строгие физические error bounds.

| Сертификат affine convex задачи | Значение |
| --- | --- |
| method | exact-rational-convex-box-lower-bound-v1 |
| passed | True |
| feasible | True |
| objective | 0.484479632789 |
| lower_bound | 0.484479632604 |
| gap | 1.85086432347e-10 |
| tolerance | 1e-07 |
| primal_violation | 0 |
| stationarity_inf | 1.923939964e-10 |
| complementarity_inf | 1.19726453911e-18 |

SLSQP сообщает status=0, success=True; calls=1052, iterations=133. Допуск задаёт независимый `exact-rational-convex-box-lower-bound-v1`, не флаг success. Для неотрицательных dual multipliers выпуклый Lagrangian даёт нижнюю границу через минимум своей касательной на trust box. Feasibility и gap пересчитываются Fraction-арифметикой по точным представленным operands; SciPy/NumPy не требуются для replay. Multipliers могут создаваться NNLS/HiGHS, но не служат непроверяемым oracle. Допуск gap 10⁻⁷ относится к безразмерному objective.

Сертификат доказывает численную точность этой представленной affine-задачи с её convex constraints. Он не доказывает точность Jacobian или propagation, physical rank, bounded curvature, глобальную сходимость либо физическое закрытие миссии. Raw x/jac/fun и status сохраняются до координатных/affine вычислений, включая nonfinite/overflow отказы; safe workview отказной квитанции не выдаётся за точку solver. После такого численного отказа нет dispatch или radius shrink.

## После закрытия скорости: caps и normal/null координаты

При двух открытых блоках относительный quadratic objective сопровождается отдельными convex constraints полезного fine/coarse прогресса по обоим блокам. Когда скорость закрыта, она удаляется из objective: минимизируется позиционная невязка, а оба скоростных прогноза явно ограничены исходным cap с noise margin. Симметричное правило действует при закрытой позиции. Это изменение численной политики, а не физических gates.

| Режим | Objective | Обязательные fine И coarse constraints |
| --- | --- | --- |
| p и v открыты | Relative-block quadratic по обоим открытым блокам | отдельные одинаковые caps для fine/coarse каждого блока; исходный Domain и trust box |
| v закрыта, p открыта | Только позиция | \|\|v_f\|\|, \|\|v_c\|\| ≤ 10⁻⁴−5noise_v; дополнительный directional uncertainty screen |
| p закрыта, v открыта | Только скорость | \|\|p_f\|\|, \|\|p_c\|\| ≤ 10−5noise_p; дополнительный directional uncertainty screen |

Для открытого блока caps задаются в gate-normalized units как `max(1, initial_norm − max(5noise, 4096ulp(initial_norm)))` отдельно для fine и coarse. Admission дополнительно требует fine closure либо строгое fine improvement >5noise; coarse обязан пройти свой cap и closure либо положительный progress. Это не требование максимизировать минимальный gain. Actual native T2 использует отдельные физические условия ниже.

При нынешнем noise численный скоростной cap был бы 9.5861946249e-05 м/с до добавления column envelope. Fine и coarse обязаны отдельно удовлетворять `norm + 5noise + Σu_axis·|z_axis| ≤ original gate`. Для позиции нынешние 5noise=17.6312659565 м больше 10 м: переносить этот noise на будущий position-closed режим и объявлять его допустимым нельзя. Неположительный cap или провал screen означают ненадёжную модель/необходимость validation, не доказанную физическую infeasibility и не разрешение ослабить gate. Текущий опыт остаётся joint-open; закрытый по скорости native-центр не выдумывается.

Чтобы stiff closed-block constraint оставался вычислимым, SVD fine матрицы закрытого блока выделяет до трёх численно resolved normal-направлений и дополняет basis до семи направлений. Resolved normal coordinates масштабируются через 1/max(1,σ), остальные через radius; все fine/coarse caps и Domain constraints затем применяются в полном семимерном пространстве. Это не замена задачи произвольной null-space проекцией и не удаление малых физических столбцов. Rank threshold и SVD diagnostics сохраняются; cold auditor проверяет mapping сохранённых transform words и весь proposal/certificate в исходных семи координатах. Аналитические stiff/scaling/closed-cap oracle tests покрывают оба симметричных режима.

Для сохранённого measured Jacobian gate-scaled condition ≈319.652323436; шесть численных singular values = 44609705.6156, 28294799.4437, 12628426.7846, 2130688.83415, 966069.889959, 139556.957184. Его velocity submatrix имеет три численных singular values [213.157278458432, 98.1297031599484, 58.32923139840452] м/с на нормированную ось и четырёхмерное algebraic null space. Это структура данной конечной разности при открытой скорости 47,48 м/с, не доказательство physical rank; `physical_rank=null`. Fine/coarse agreement также не ограничивает общую коррелированную ошибку модели.

## Actual native profiles неизменны

Оба зарегистрированных профиля используют Tudat RKDP87 (`rkdp_87`), relative tolerance 10⁻¹⁴ и абсолютные SI tolerances `[10⁻⁶ м]×3, [10⁻⁹ м/с]×3, 10⁻¹² кг`. Origin mode — `arc-start-constant-inertial`; публичные состояния остаются SSB/J2000. T3 сохраняет T2 tolerances и уменьшает только указанные initial/maximum steps.

| Профиль | Дуга | Initial step, с | Minimum, с | Maximum, с |
| --- | --- | --- | --- | --- |
| T2 | departure-burn (forward) | 0.0625 | 1e-08 | 1.875 |
| T2 | coast (forward) | 18.75 | 1e-05 | 5400 |
| T2 | arrival-burn (reverse) | -0.0625 | 1e-08 | 1.875 |
| T3 | departure-burn (forward) | 0.03125 | 1e-08 | 0.9375 |
| T3 | coast (forward) | 9.375 | 1e-05 | 2700 |
| T3 | arrival-burn (reverse) | -0.03125 | 1e-08 | 0.9375 |

В таблице указан signed initial step: actual reverse-arrival wrapper меняет его знак на отрицательный; minimum/maximum — положительные magnitudes. Registered forward-arrival recipes имеют initial +0,0625/+0,03125 с и сохраняются отдельно для последующего unreset confirmation, который не выполняется в первом pair. `assess_termination_on_minor_steps=false`; minimum-step handling — `throw_exception_below_minimum`; `accept_infinity_step=false`, `accept_nan_step=false`. Registered recipes и actual first-pair settings всех шести комбинаций сохранены в JSON и привязаны к неизменным source hashes профилей и reverse wrapper/audit. Обязательны прежние original-epoch/native endpoint receipts, независимая T3-проверка и все geometry/fuel/eligibility границы; новая численная политика не подменяет их solver certificate.

## Почему первым выбран ρ=1,5

ρ=1,5 сохраняет крупный совместный прогноз относительно эмпирической directional envelope и уменьшает измеренный диагональный curvature diagnostic по сравнению с ρ=2. Выбор не доказывает оптимальность или физическую безопасность; ρ=2 не объявлен неприемлемым. Это один информативный эксперимент, а не новый универсальный radius или исследовательская quota.

| ρ | Admitted | Affine gain p, м | Affine v, м/с | Gain/envelope p | Diag hypothesis gain p, м | Diag hypothesis v, м/с | Σ\|diag\| p / v |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.0 | True | 251968064.679 | 1.21460174319 | 6532.48242188 | 138689236.544 | 14.9160540312 | 217437919.408 / 40.5557368204 |
| 1.5 | True | 146711015.868 | 1.8922955166 | 5387.92755267 | 91809215.9251 | 5.67756539157 | 110816262.4 / 21.4879515188 |
| 1.25 | False | 79760141.4652 | 1.90707436221 | 3984.69300976 | 49180431.9461 | 1.78983067421 | 63784850.9211 / 13.3035868662 |
| 1.0 | True | 10694305.6464 | 1.92185320277 | 834.903044729 | -3683826.36016 | 1.32407912221 | 31049665.8272 / 7.34644267503 |
| 0.75 | True | 6048.40616345 | 9.8802859586 | 0.672873085364 | -7338049.67664 | 9.71542668215 | 16354757.4313 / 4.08606461915 |
| 0.5 | True | 3911.66062832 | 19.5174212499 | 0.664719777172 | -3106128.52478 | 19.559686967 | 7139718.01851 / 1.9015737078 |
| 0.03125 | True | 247.269415855 | 42.7030405112 | 0.665317634209 | -10836.1160164 | 42.7056219054 | 26995.7193772 / 0.00994557028695 |

На окончательном solver все семь offset words, admissions и convex certificates точно совпали с first-study; ρ=1,25 по-прежнему admitted=false. Старые proposal receipts не объявлены текущим форматом: cold audit честно отказывает из-за отсутствующего `numerical_trace`; все семь предложений пересчитаны и проверены в новом формате. SHA модели совпадает с прежним при прежнем compact JSON encoding; различие с project canonical SHA обусловлено только кодированием.

Свежие диагональные гипотезы пересчитаны из тех же 29 measured rows для точных окончательных candidate words. При ширинах 0,25/0,125 результат ρ=1,5: gain 91810674.5006 / 91809215.9251 м, конечная скорость 5.6772351215 / 5.67756539157 м/с. Компоненты шага достигают 6/12 measured half-widths. Mixed derivatives и higher-order остаток не измерены; ни близость двух widths, ни Σ|diag| не дают physical error bound. При ρ=0,03125 gain247,269 м меньше derivative+5noise envelope≈371,656 м: scalar noise сам по себе недостаточен для выбора первого опыта.

## Все восемь радиусов E46/E47 на одних matrices

Fine/coarse/noise/domain идентичны; это 16 offline proposal+audit сравнений, а не разрешение на восемь физических попыток. Старое E46 objective сохранено для replay. Большие box дают практически одинаковый позиционный прогноз: общего физического выигрыша E47 эти числа не доказывают. В малых box прежнее objective жертвует открытой позицией ради скорости, а E47 отдельно ограничивает каждый блок.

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

Wall/CPU каждого proposal+audit находятся в JSON; первый E46 включает импорты, последующие calls тёплые, BLAS ограничен одним thread для сопоставимости измерения. Это не cold benchmark стоимости каждого solver. Static gates малых radii не обещают actual improvement: их gain может быть меньше derivative uncertainty envelope.

## Все семь измеренных ошибок Broyden

Независимый full observed refresh относится к тому же case6 и исходным 29 rows; все 84 fine/coarse числа реконструированы точно. Rel error = ||B_surrogate−B_observed|| / ||B_observed|| отдельно по трём компонентам позиции и скорости. Cosine показывает направление; абсолютные ошибки приведены на нормированную ось z. На потерянный velocity-closed исторический центр эти измерения не переносятся.

| Ось | Rel error p | Rel error v | Abs p, м/ось | Abs v, м/с/ось | F/C rel p | F/C rel v | Cos p / v |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 2.3718923915 | 2.30070247085 | 592738426.097 | 81.8474448902 | 5.58811529215e-05 | 4.79225960605e-05 | -0.180938603092 / -0.618407432781 |
| 1 | 0.574678926809 | 2.99304679646 | 146134654.53 | 24.3072316853 | 1.92589401916e-05 | 7.63451241042e-05 | 0.885818556775 / -0.322389797488 |
| 2 | 0.438961109958 | 0.46489474756 | 179845889.466 | 21.8173577187 | 2.81368559014e-07 | 2.72331443208e-07 | 0.999858852266 / 0.999688108384 |
| 3 | 382.413956764 | 0.184352438157 | 62340005.7108 | 19.5452716888 | 6.91239097296e-06 | 8.00865268447e-06 | -0.446743251807 / 0.983801663112 |
| 4 | 1015.05166197 | 0.434470835957 | 158347132.94 | 41.994288556 | 7.14596717305e-06 | 8.68745052253e-06 | -0.141064267143 / 0.915018995597 |
| 5 | 7464.80768232 | 1.17772634651 | 109714304.58 | 16.5318515775 | 1.0784553155e-06 | 2.57894843648e-07 | -0.812548172526 / 0.989440487427 |
| 6 | 44.8063295421 | 0.134870780989 | 19346437.58 | 24.9251563394 | 1.26148471768e-05 | 1.55883033052e-05 | -0.801515853724 / 0.992252494848 |

Последняя good-Broyden секущая не идентифицирует семь физических столбцов: она может перераспределять дефект между столбцами и в зависимости, отсутствующие в физической branch support. Fine/coarse обновляются одной H-to-H секущей и потому коррелированы; их согласие не является двумя независимыми свидетельствами. E47 начинает с observed stencil, сохраняет endpoint support и проверяет accepted learning относительно исходной root envelope. Rejected/unresolved secant сохраняет minimal validation plan и durable stop; автоматического полного refresh нет. Physical rank остаётся null.

## Первый native опыт: неизменные actual gates и остановка

Actual T2 обязан быть complete/eligible, с положительным reserve и mass residual≤10⁻⁶ кг. Каждый открытый блок должен либо закрыться в исходный gate, либо одновременно показать строгое улучшение >5noise и ≥25% положительного fine forecast. Для выбранного шага quarter forecast = [36677753.96687746, 11.397803050710255] (м, м/с); 5noise = [17.631265956464865, 4.138053751032788e-06]. Это два отдельных условия, а не сумма quarterforecast+5noise. Уже закрытый блок обязан остаться закрытым.

Физический T2 rejection сохраняет rejection event и raw evidence, после чего T3 не запускается. Native failures сохраняют first-error там, где он был выпущен. T2 pass допускает независимо подготовленный полный T3 с frozen actual T2 cutoff/mass. Accepted center меняется лишь после passing pair, всех прежних geometry/eligibility/fuel/native проверок и согласия всех native boundaries T2/T3 по 10 м, 10⁻⁴ м/с, 10⁻⁶ кг с прежними exact-inclusive правилами. T3 не копируется из T2 и не заменяется прежним E45 certificate. Signed forecast defect измеряется по обоим блокам; curvature/model диагноз остаётся условным.

Frozen source181 сохраняет после первой candidate T2 и условной T3 durable local stop: конкретный отказ либо first-experiment-complete. Новое поручение supersedes этот stop как завершение всей кампании: после квалификации continuous entry следующий корректно допущенный episode продолжает итерации/проверки без повторного пользовательского согласования. Эти расширения пока не объявлены квалифицированными. Passing pair не означает orbit closure. Для последующего объявления numerical closure по-прежнему нужен unreset forward-arrival confirmation от actual полного forward state; здесь этот шаг не выполнен.

## Независимый владелец процесса: actual OS03

Проверен точный maintained one_shot.py, exact plist template и текущий runtime; затем настоящий common owner.qualification прошёл в холодном интерпретаторе с blocked NumPy/SciPy/TudatPy/SPICE. Полная production source inventory до/после одинакова. Синтетический LaunchServices/AppKit клиент закрылся и перезапустился; реальный Codex не закрывался. Наблюдатель имеет PPID1, worker — его ребёнок; обе libproc resource/jetsam coalitions совпадают у пары и отличаются от клиента и интерактивного приложения.

| Искусственный сценарий | Наблюдаемый результат |
| --- | --- |
| Client quit/relaunch | 27923 → 27948; observer/worker birth и PID сохранены; heartbeats продолжаются |
| Duplicate при занятой lease | отказ41 до потребления новой synthetic authority |
| Duplicate уже consumed authority | отказ42 после освобождения lease |
| Явная отмена | received SIGTERM15, target worker записан, raw wait status15 / returncode−15 |
| Worker death | pinned kill request SIGKILL9; raw wait9 / returncode−9 |
| Observer death | pinned kill request9; launchd завершил worker; exit receipt не выдуман; claim сохранён, lease освобождена |

Все шесть временных jobs отсутствуют: exact launchctl print return113 с текстом missing-service; bootout возвращал3 после их автоматического удаления. KeepAlive=false, RunAtLoad=false, LaunchOnlyOnce=true, trigger keys отсутствуют; запуск — только явный kickstart. Постоянные LaunchAgents не устанавливались, расписания и autorestart не включались. Run01 остаётся prototype; run02 common audit отказал из-за неверно ожидавшегося print rc3, исходные failure receipts сохранены; final run03 принят.

Q связывает static helper/template/runtime proof. Поздний concrete plan связывает свежую app identity, exact argv/cwd/output и Q/proposal; машиночитаемая привязка уже данного user grant связывает digest этого плана без повторного вопроса пользователю. Actual libproc birth/parent/coalitions и launchctl job PID/args/plist проверяются до lease и claim, не по env marker. Cold audit архивного результата использует сохранённые OS facts. Подтверждён scope app quit/relaunch; logout/reboot persistence не обещается. При смерти процессов возможен incomplete raw receipt; если claim уже выполнен, право остаётся consumed. Автоматического resume нет.

## Стоимость первого pair и что ещё не измерено

Новый exact-word candidate меняет departure controls и ignition epochs: exact forward reuse не разрешён. Статический план содержит 4398 forward ladder segments и одну reverse arrival arc — 4399 свежих дуг T2; ещё 4399 выполняются только после passing T2. Это структура первого candidate в уже авторизованной после квалификации кампании, не исследовательская quota. Incomplete старый case37 не повторяется; normalized L∞ расстояние выбранного шага до него 2.62302615992.

| Измеренная операция | Wall, с | CPU, с | RSS bytes | Logical raw bytes |
| --- | --- | --- | --- | --- |
| E46 case6 T2 | 458.990000875 | 455.464003 | 1393868800 | 734088501 |
| E46 case7 T3 | 508.000426791 | 499.861058 | 1473724416 | 745342230 |
| Real cold seed03, native=0 | 182.43674225 | 177.127782 | 1868627968 | не измерено отдельно |
| Cold final03 static | 0.0791533330048 | 0.077104 | 32522240 | см. полный ledger |
| Cold final03 propose | 0.367629833003 | 0.363546 | 77725696 | см. полный ledger |
| Cold final03 check | 0.0830197500036 | 0.080821 | 32587776 | см. полный ledger |

| Полные свежие observations E46 | N | Min wall, с | Median wall, с | Max wall, с | Median CPU, с |
| --- | --- | --- | --- | --- | --- |
| T2 | 21 | 445.314359 | 483.171053292 | 502.8489085 | 477.725632 |
| T3 | 4 | 508.000426791 | 522.385983937 | 545.553116916 | 516.1160005 |

Историческая case6/7 pair заняла wall966,9904 с (16,12 мин), CPU955,3251 с, 1 479 430 731 logical bytes в 52 794 файлах. Сумма cohort medians ≈1005,56 с (16,76 мин) относится к observation work; отдельно real cold seed03 занял 182,44 с. Дополнительные Q auditors, preflight, source/runtime/SPICE checks, hashing/durability, final coldcheck и owner startup/cleanup ещё стоят времени. Полная будущая стоимость invocation не измерена: обещать весь опыт за 17 минут нельзя.

RSS исторических observations — process-lifetime high-water mark к seal, не независимый профильный peak. 1,8686 GB real seed03 — максимум отдельного cold assembly, не RAM limit. Время/память не ограничены новой quota; SPICE/ephemeris query count unavailable и не выдумывается. Logical bytes — объём прежних raw, не гарантия размера нового результата. Ресурсные оценки служат контролю уже авторизованной кампании; они не требуют нового пользовательского подтверждения.

## Полный Make и дальнейшие ворота

| Поле полной проверки | Значение по сохранённым artifacts |
| --- | --- |
| Состояние | passed |
| Portable counts | {'deselected': 532, 'passed': 12606, 'pytest_elapsed_s': 8699.23, 'raw_summary': '12606 passed, 53 skipped, 532 deselected in 8699.23s (2:24:59)', 'skipped': 53} |
| Live counts | {'deselected': 12659, 'passed': 532, 'pytest_elapsed_s': 1243.69, 'raw_summary': '532 passed, 12659 deselected in 1243.69s (0:20:43)'} |
| Wall / CPU, с | 9970.224581916002 / 9730.907339 |
| Maximum RSS bytes | 1956102144 |
| Before/after source / Git-status identity | True |
| Immutable process/resource receipt | {'bytes': 386, 'path': '/Users/agrudin/ariadna/e47-implementation-20261229/qualification/result.json', 'sha256': 'b3ae8f6b588bbaf13861cf873e832028c932b0f02de9cc322ab371cf421df58e'} |

Actual полный Make принят вместе с frozen before/after identity и immutable resource receipts. Distinct Q, publication HEAD/remote и actual zero-arc native preflight принимаются только при наличии соответствующих artifacts в таблице ниже. Concrete one-shot launch plan и machine-readable authority должны связать уже данное явное user grant с exact Q/proposal/plan. Новое пользовательское подтверждение не требуется. Для продолжения за пределами frozen first-pair entry отдельно квалифицируется continuous strategy; её готовность не предполагается. Этот экземпляр отчёта сохранён вне checkout; прежние версии и исходные receipts сохранены.

## Новый Q, публикация и actual zero-arc native preflight

| Этап | Состояние | Сохранённое свидетельство |
| --- | --- | --- |
| Distinct qualification Q | pending | ожидается actual artifact; passed не предполагается |
| Publication HEAD / origin/dev | pending | ожидается actual artifact; passed не предполагается |
| Native preflight после публикации | pending | ожидается actual artifact; passed не предполагается |

Наличие descriptor Q само по себе не объявляется успешной native admission. Проверка actual preflight заново проходит maintained Q/native/clean-dev admission и связывает exact published HEAD, Q и proposal; число attempted_arcs должно быть 0. Публикация подтверждается сохранёнными successful git process receipts, raw HEAD/ls-remote stdout и точными committed Q bytes. Отсутствующие артефакты остаются pending. Отдельный повторный пользовательский launch confirmation не требуется: полная campaign grant уже дана. Machine-readable exact authority и technical admission всё ещё должны быть созданы/проверены.

## Новое поручение: историческая нелинейность и выбор первого шага

Проверены все507 manifest members исходного расследования,73 retained input members дополнительного velocity-constrained анализа и9 pinned corrected-oracle artifacts: mismatches=0. Существующие328 offline сравнений на7 центрах использованы; sweep не перезапускался. Дополнительный corrected conic oracle содержит350 строк; все84 fine/coarse matrix values и noise совпали с authenticated E47 input. Один observed центр остаётся velocity-open47,4835м/с; closed-speed historical J не восстановлен.

| Logged event / rho | Fine forecast gain p, м | Logged actual gain p, м | Forecast / actual v, м/с | Actual/predicted p / v |
| --- | --- | --- | --- | --- |
| 6 / 4.0 | 593672821.811054940 | -104750698.837854860 | 1.3082905695308444 / 131.4189012583553 | -0.17644516472 / -1.81775850163 |
| 7 / 2.0 | 251968064.67194080 | 99581831.651747230 | 1.214601741744979 / 31.98778479059199 | 0.395216083361 / 0.334905755850 |

Это scalar logs потерянного запуска: три копии controller excerpts проверены по прежним SHA256; original public JSONL здесь повторно не хешировались, утраченные raw не переаудированы. Исторические case37/38 не превращают current incomplete recovery case37 в завершённую observation. Exact исторические offsets и signed endpoint vectors отсутствуют; logged accepted case38 не становится новым authenticated seed E47. Radius4 ухудшил оба блока, radius2 дал полезный, но существенно меньший forecast gain. Скалярные разности норм не называются signed vector defects.

Сохраняется exact final03 rho1,5: среди семи ранее исследованных кандидатов это обоснованный информативный выбор с крупным joint signal и меньшим diagonal diagnostic, чемrho2. Приrho≤1 diagonal hypothesis ухудшает позицию; rho1,25 имеет numerical primal refusal. Нет доказательства физически лучшего radius. Cosine E47 rho1,5/rho2 directions=0.998713745109, normalized L∞ difference=0.62302615992. Их words различны; historical scalar error нельзя переносить quadratic scaling на новый шаг. Mixed curvature не измерена, empirical/diagonal screening не является physical bound.

Corrected robust conic cap1e−4 приrho4 даёт≈62 028км affine gain; первоначальный inner cap8e−5 давал48 614км приrho4 и187 965км приrho8. Разные cap/recipe не смешиваются. Fine-only B нарушает coarse speed; vector-preserving D сохраняет открытую47,48м/с скорость. Приrho≤0,25 speed cap недостижим affine; при0,5 robust minimum≈2,29307e−4 выше gate; приrho2 robust closure ухудшает позицию. Поэтому форсировать закрытие скорости за первый шаг не следует. Rho4 —16/32 measured coarse/fine widths и остаётся диагностической экстраполяцией.

## Узкое сравнение safeguards, damping, structure и measurement options

328 прежних строк сравнивали objectives/solvers/radii, а не learning policies. Дополнительно выполнен один заранее описанный retrospective replay на том же saved E45 initial bridge и четырёх authentic accepted H-to-H secants. Все четыре canonical legacy aggregate updates побитно совпали с сохранёнными fine/coarse matrices. Endpoint decomposition реконструирован отдельно; его aggregate отличается от canonical legacy не более3,912e−7 gate units. Case6 held-out errors уже известны исследователю: это retrospective benchmark, а не blinded prospective validation. Правила guard/damping/structure зафиксированы до scoring, на held-out target не настраивались.

| Метод / information comparator | Column Frobenius error p, м/ось | Column error v, м/с/ось | rho1,5 directional error p, м | rho1,5 directional error v, м/с | Applied alpha / scope |
| --- | --- | --- | --- | --- | --- |
| endpoint_unstructured_good | 668139451.824 | 103.951653652 | 840734592.982 | 134.117237578 | 1, 1, 1, 1 |
| endpoint_unstructured_guarded | 822008824.16 | 120.586482282 | 1599653490.04 | 226.203059557 | 0, 0, 0, 0 |
| endpoint_unstructured_damped | 822008784.947 | 120.586481431 | 1599653292.93 | 226.203053092 | 8.19328677731e-07, 3.7551098753e-19, 2.85759873206e-19, 1.50064639597e-18 |
| endpoint_structured_good | 586069742.329 | 82.2788992357 | 780957456.553 | 119.580012068 | 1, 1, 1, 1 |
| endpoint_structured_guarded | 821823747.965 | 118.104774353 | 1605318507.27 | 223.027178628 | 0, 0, 0, 0 |
| endpoint_structured_damped | 821823594.402 | 118.104751919 | 1605318056.17 | 223.02712539 | 4.5185439561e-07, 4.55461852841e-07, 2.06489408455e-18, 6.4554363727e-18 |
| frozen_initial | 822008824.16 | 120.586482282 | 1599653490.04 | 226.203059557 | retrospective_update_policy |
| legacy_aggregate_good | 668139451.824 | 103.951653652 | 840734592.982 | 134.117237578 | retrospective_update_policy |
| partial_0_to_4 | 118526521.979 | 27.0980922674 | 177792601.178 | 44.5555095714 | target-information hybrid; axes5/6 stale |
| directional_1.5 | 522435771.756 | 74.2530727963 | 1.65131501413e-07 | 3.24323775264e-14 | target-information one-direction fit; no validation outside that subspace |
| directional_2.0 | 507167407.836 | 72.1592073802 | 81536616.3625 | 9.36667552136 | target-information one-direction fit; no validation outside that subspace |
| full_observed | 0 | 0 | 0 | 0 | target-information full reference; zero error by construction |

Структурированный good update снижает all-column error относительно legacy, но оставляет большую directional ошибку: одного support исправления недостаточно. Fixed old-root guards отвергают все4 updates; максимально допустимое damping≈10⁻⁶ почти замораживает stale matrix. Этот guard означает необходимость validation, а не доказанную точность старого J: настоящая derivative curvature может выйти из прежней envelope. Это benchmark прежнего E41/E45 root, не симуляция нового production current-center root case6.

Partial0–4 comparator использует пять реально доступных в раннем partial refresh столбцов на том же case6;5/6 остаются явно stale. Directional comparators используют target directional action: почти нулевая ошибка на fitted direction является тождеством, не независимым успехом. На другом близком rho1,5/rho2 direction остаётся81,5–112,3млнм /9,37–13,05м/с error. Full observed reference имеет нулевую ошибку по определению. Эти information-consuming comparators не входят в held-out learning performance и не превращают one-dimensional measurement в полный7-column Jacobian. Полные left/right/group column errors, spectra и оба fixed-direction scores находятся в JSON benchmark; physical_rank=null.

Первый sandbox run сохранил nice-denial stderr и фактический nice0. Идентичный run02 проверен с nice19 и BLAS1; все12 policy score structures совпали. OS time: wall3,34с,user3,30с,sys0,02с,RSS36 634 624bytes. Никаких physical integrations/claims, source181 и exact final03 proposal не изменены. Это один узкий matrix replay, не повторение328 sweep.

## Авторизованная дальнейшая стратегия и техническая готовность

После qualified exact first T2 и условного genuine T3 passing pair является промежуточным результатом. Далее квалифицированный continuous entry должен продолжать accepted steps, необходимые probes, model validation и финальный unreset без новой команды пользователя. Numerical/certificate/scaling отказ сначала разрешается offline; generic refusal не вызывает blind halving или физический вывод. Actual signed endpoint/group defects и measured trust quality определяют смену направления, scale/radius и минимальную проверку. Root-envelope отказ может быть настоящей curvature; он требует cheapest scientifically adequate validation/subspace, а не автоматического28-probe refresh или финального science stop.

Directional held-out check или signed two-width stencil измеряет только выбранный subspace. Partial refresh сохраняет labels measured/surrogate/unknown и фиксирует неподдержанные оси. Full28 допустим при документированно неразрешённых relevant directions либо недостаточности более дешёвых проверок. Pure arrival-angle3/4/6 probe стоит одну reverse arc только при exact same-center/profile forward в том же новом native context. Seeded caches пусты и cross-context reuse=false; после rejected mixed step первоначальный accepted center может требовать нового full anchor. Unconditional one-arc cost не обещается.

При actual velocity closure работает position-only explicit F/C cap≤1e−4 с измеренным margin; симметрично для position closure. Неразрешимый margin требует response/noise validation, gates не ослабляются. Оба блока закрыты — genuine T3 и actual unreset forward-arrival orbit confirmation с исходными gates. Нет fixed iteration/time/refresh quotas. Допустимые завершения: подтверждённое замыкание, достоверный предел квалифицированного метода после предусмотренных проверок/альтернатив, ограничение физической постановки или неустранимый technical blocker. E46/consumed executions не повторяются.

User campaign authorization=true и additional_user_confirmation_required=false. Source181 technical snapshot остаётся first-pair entry; continuous validation executor, genuine E47 parent/alias/closed-parent bridge и последующая authority требуют отдельной технической квалификации, без нового разрешения пользователя. full_qualification_complete=false в этом экземпляре относится к полной непрерывной кампании; first_proposal_preparation_complete отдельно показывает завершённость exact first-proposal gates, когда появятся actual Make/Q/publication/preflight artifacts.

| Дополнительное свидетельство | SHA256 |
| --- | --- |
| [new user grant](/Users/agrudin/.codex/attachments/29b581a2-14d9-402f-bbbc-ac3ac6c872a8/Pasted text.txt) | 0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa |
| [campaign provenance review](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/campaign-steering-review-01/review.json) | 375ef7939d11d9d9e8350d5d2f437b3ee5cce0a0b01b075cacce760863e1587b |
| [learning benchmark run02](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/learning-policy-benchmark-01/run-02/results.json) | 4ce6821bfacc650da0a2584b99542302179538b93d6f6f8547c868d340dd4153 |
| [predeclared protocol](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/learning-policy-benchmark-01/protocol.json) | 7b514113b16e3151006f9ab5ef81065aea2546f425d62a336ccfa7f737d97888 |

## Точные источники и atomic proposal ledger

| Артефакт | SHA256 |
| --- | --- |
| [input](/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460/observed-e46.json) | `88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63` |
| [proposal](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/proposal/proposal.json) | `e6fe742f8085ff043e01009b02b18f465a91334bc3a7ce68dc7c0d681e2b1fa3` |
| [first_proposal](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/first-proposal.json) | `482240ae6e2c5794aa9f0a06a5fecbb714812e2c17eeacdb0417d2d16412b624` |
| [final_verification](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/verification.json) | `da01e40718abf4d621648c9345ae2899fb5dc1b30e09546663fb54fe9b77f5aa` |
| [fresh_study](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/first-study-verification.json) | `5b205bbffe66010952a378af5286169f3687912a3b1d35c067db078542e64463` |
| [comparison](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/comparison.json) | `63aad2175abd80cfaf7cc698b52f5c8753209d883498399cbd373c0ad0955e16` |
| [cold_sequence](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/result.json) | `cf6c61121a7bba064a8b373d4135d417415f70ef62e790f2b5d0a35112faa427` |
| [real_seed](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/real-seed-03/result.json) | `73d4d0148d85edcc6a0621e90bf81c4ac8632f159baf34676b2dd2d28c490049` |
| [lifecycle](/Users/agrudin/ariadna/e47-implementation-20261229/lifecycle/qualified-03/proof.json) | `da880cffe15f27b6d593c2ff1f97d4dece2d05fbc0ef99b6dffd7fa5cdff42a4` |
| [lifecycle_cold_audit](/Users/agrudin/ariadna/e47-implementation-20261229/lifecycle/qualified-03/cold-audit.json) | `c885cddfe51f1b6f3378a34bc9e9d207b4371608f0048981cf17cd106ab6c0f4` |
| [broyden](/Users/agrudin/ariadna/e46-convergence-analysis-20261229/full_refresh_results.json) | `2c7adfe745e525dd9fa9fac3bcfb2ce073ae863012ee33df2cf152434a5609e7` |
| [costs](/Users/agrudin/ariadna/e47-implementation-20261229/custody/historical-observation-cost-v2.json) | `65d844673473fac080a06a13dfaeb43bc9136a36c320b5373365cd1fd5fae6b6` |
| [prefix](/Users/agrudin/ariadna/e47-implementation-20261229/custody/prefix-summary.json) | `3ac76cfd5532b03a94bec8bfa6168b3fe03b799874600849732a110bf6cff4d8` |
| [source_profiles](/Users/agrudin/dev/my/ariadna/src/space_nav/research_precision_profiles.py) | `cbbd2dea6ea813f57781663fdf52ed9ce1c352e0a01c38206bc2c781049be140` |
| [source_optimizer](/Users/agrudin/dev/my/ariadna/src/space_nav/research_e47/optimization.py) | `0e4ca8c15e1edccf2c0261e50c6ee19757d0f89602806f5f1a2ee753cc4aa82e` |
| [source_owner](/Users/agrudin/dev/my/ariadna/src/space_nav/research_e47/owner.py) | `d8da57d560ea4b51dcf9e7490d5a7318b2cd87fdc151dcb89f28fca2a29a3c86` |
| [source_helper](/Users/agrudin/dev/my/ariadna/src/space_nav/research_e47/one_shot.py) | `4377f14cd96f3c063137270c3b67726a0cc7330125b4f038f19c5a9927cc8f15` |
| [source_reverse_flight](/Users/agrudin/dev/my/ariadna/src/space_nav/research_e38/flight.py) | `3218044f578d6ce528ff13d8e131dabee38c91f5b4dab5065182bfa31026a063` |
| [source_reverse_audit](/Users/agrudin/dev/my/ariadna/src/space_nav/research_e38/evidence.py) | `2f46738f4396d62138ff5bd11b6fe696db3a83a68a3fe418d0b81f6e3ed9b4e6` |

| Файл полной atomic directory | Bytes | SHA256 |
| --- | --- | --- |
| [proposal.json](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/proposal/proposal.json) | 41037 | `e6fe742f8085ff043e01009b02b18f465a91334bc3a7ce68dc7c0d681e2b1fa3` |
| [return-00000000.json](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/proposal/return-00000000.json) | 649 | `e93f47f40341b91cb99c351c34351e5f90f197eb8695c9f1d680fe507728145a` |
| [return-00000001.json](/Users/agrudin/ariadna/e47-implementation-20261229/optimization/cold-final-03/proposal/return-00000001.json) | 661 | `4cd7809beed9903d98e46a9955f024cee78941489fd04c4a3db04e89b3f6a0c4` |

Proposal.json и все return-*.json сохраняются вместе byte-for-byte; одна summary-строка не заменяет raw solver ledger. JSON отчёта содержит полные operands/certificates, 181 source pin, все 16 сравнений, семь Broyden columns, семь окончательно перепроверенных radii, native profile recipes и исходные resource receipts. Прежние numerical refusals, seed failure и OS02 failure сохранены отдельно; успех final03 их не стирает.
