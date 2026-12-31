# Численный отказ scoped01: минимальный кандидат

Автор review также реализовывал E47 optimization/scoped certificate; это не независимая проверка собственного кода. Отдельный scoped_math_review независимо подтвердил exact-rational decomposition исходного gap.

Фактический event1 — `numerical-error / uncertified-constrained-solution`, candidate/T3 отсутствуют. Это **не** restricted-subspace refusal и не authority на coverage-expansion. Радиус1.5, scope3/4/6 и cap0.125 остаются прежними.

Unmodified public `solve(model,baseline,domain,1.5)` вне checkout воспроизвёл фактический proposal полностью: 8 evaluations /7 iterations, feasible=True, gap1.816236565887532e−7 при tolerance1e−7. Почти весь gap — положительная complementarity: fine-position multiplier1815.2316809251295 × exact slack9.999995388133178e−11 =1.815230843764453e−7. Coarse-position term9.009955303079514e−11; restricted-box supporting correction1.0472659277091628e−11. SLSQP success не был принят за certificate.

Причина — внутренний численный отступ `SOLVER_INTERIOR=1e−10` в нормированных caps. Он оставил правильный primal point слишком далеко внутри активного cap для данного большого multiplier. У неизменённого public generator нет warmstart/interior/refinement arguments; новый повтор sameinputs воспроизводит отказ. Public auditor уже умеет проверять более точный подлинный raw return, но генерация такого return требует изменённого численного кода. Нельзя выдать кандидат из изменённого generator за результат прежнего source1839e.

Предлагается ровно одна maintained source change: `SOLVER_INTERIOR=1e−12` для исходно открытых блоков. `CLOSED_SOLVER_INTERIOR=1e−8`, physical caps, exact tolerance1e−7, objective, seven physical controls, Domain, measured scope/cap, progress/noise gates, raw custody и certificate formula не меняются. Это уменьшение только solver boundary cushion; original admissible set проверяется прежним exact auditor. Новый adaptive algorithm не добавляется.

На полном saved actual input кандидат дал genuine SLSQP return за9 evaluations/8 iterations: feasible=True, gap1.8173116526387276e−9, tolerance1e−7, admitted `certified-scoped-affine-proposal`. Fine predicted position gain17.64011263847351m, speed gain0.40823718820562065m/s; coarse gains17.64793634414673m и0.4082287228111876m/s. Position forecast лишь немного выше прежнего5noise17.631265956464864m. Это forecast, не физический прогресс. Сохранённая empirical column envelope ≈3.2398996125m /0.000107603008m/s не rigorous curvature bound. Inactive offsets строго0; active offsets внутри0.125; Domain feasible; positive represented reserve159.9337131971999kg. Global rho1.5 неизменён.

Проверки:

- Старый source: новые meaningful regression tests дали **2 failed,1 passed**; воспроизведены actual saved high-multiplier отказ и независимый scalar quadratic root oracle.
- Candidate source: **57 passed** (0.55s pytest;0.6942s wrapper), включая оба существующих optimizer/scope файла, новый saved-case regression, независимый80-digit Decimal root oracle, closed fine/coarse caps, exact inactive offsets, nonfinite/overflow custody, raw/cold tamper checks.
- Два отдельных `-IB` cold processes приняли полный actual-input candidate через кандидатный и исходный публичный auditor;0 NumPy/SciPy/TudatPy/SPICE imports, все raw return files byte-equal ledger. Каждый≈0.314s.
- Scoped Ruff check:0, `All checks passed!`.

Ограничение намеренно сохранено: постоянный margin1e−12 не гарантирует certificate для произвольно больших multipliers. Предварительно записанная аналитическая stress family с ещё более плоским position cap (epsilon1e−5) всё ещё честно отказывает с gap≈4.4998e−7; в этом случае нет dispatch/coverage/physics. Её результат сохранён, не скрыт и не используется для выбора физического шага. Exact certificate остаётся fail-closed.

Полный исходный model/custody input сохранён отдельно. Малый13.8KB test fixture — exact projection только численных operands из него, с SHA исходных event/return/seed files; fixture не заменяет production model.audit или физические evidence. Все попытки, RED, raw callbacks, prototype stress outputs и cold logs сохранены в этой новой внешней папке. Канонический checkout не изменён, native/ODE/claims не запускались. Кандидат требует review, интеграции и новой полной квалификации/публикации; никаких прав на реальное выполнение этим report не выдано.
