"""Run with python -m streamlit run examples/payload_planning/app.py."""

import json
from dataclasses import asdict
from math import prod
from pathlib import Path

import streamlit as st
from examples.payload_planning.planner import (
    InputError,
    combinations_for,
    frontier,
    search,
)
from examples.payload_planning.view import diagram

st.set_page_config(page_title="Ариадна · Загрузка", layout="wide")
st.caption("НИТЬ АРИАДНЫ   /   M3.5   /   ПРОТОТИП")
st.title("Загрузка зонда")
st.write("Сравните запас топлива и состав приборов в свободной части отсека.")
sample = Path(__file__).with_name("reference.json").read_text(encoding="utf-8")
with st.expander("Исходные данные · JSON"):
    st.caption(
        "Позиции креплений заданы от нижнего угла отсека в метрах. Массы указаны в кг. Варианты перечислены в manifests."
    )
    raw = st.text_area("Сценарий", sample, height=360)
try:
    data = json.loads(raw)
    search(data, "reserve", 10000)
except ValueError as err:
    st.error(str(err))
    st.stop()
with st.sidebar:
    st.header("Параметры миссии")
    auto = st.checkbox(
        "Перебрать все наборы приборов",
        help="Заменяет заданные варианты всеми подмножествами приборов с максимальной заправкой. До 12 приборов.",
    )
    objectives = {
        "Ценность приборов": "science",
        "Запас зонда": "reserve",
        "Занятый объём": "volume",
    }
    objective = objectives[st.radio("Что максимизировать", list(objectives))]
    data["allowance_kg"] = st.number_input(
        "Лимит массы, кг", 0.0, value=float(data["allowance_kg"])
    )
    data["reserve_kg"] = st.number_input(
        "Минимальный остаток, кг", 0.0, value=float(data["reserve_kg"])
    )
    data["material"]["density_kg_m3"] = st.number_input(
        "Плотность, кг/м³", 0.0, value=float(data["material"]["density_kg_m3"])
    )
    data["required"] = st.multiselect(
        "Обязательные грузы", list(data["items"]), default=data["required"]
    )
    modes = {
        "activated": "Модуль активирован",
        "attached": "До активации",
        "transfer": "Перекачка",
        "separate": "Без передачи",
    }
    event = data["event"]
    event["mode"] = st.selectbox(
        "После отделения",
        list(modes),
        format_func=modes.get,
        index=list(modes).index(event["mode"]),
    )
    if event["mode"] == "transfer":
        event["connected"] = st.checkbox(
            "Есть совместимое соединение", event["connected"]
        )
        event["transfer_kg"] = st.number_input(
            "Передать зонду, кг", 0.0, value=float(event["transfer_kg"])
        )
    else:
        event["transfer_kg"] = event["loss_kg"] = 0
    event["consumed_kg"] = st.number_input(
        "Расход зонда, кг", 0.0, value=float(event["consumed_kg"])
    )
try:
    if auto:
        data["manifests"] = combinations_for(data)
    result = search(data, objective, 10000)
except InputError as err:
    st.error(str(err))
    st.stop()
st.caption(
    f"Проверено {result.examined} из {result.total} вариантов · Сравнение только по заданным загрузкам и креплениям."
)
if result.examined < result.total:
    st.warning("Перебор прерван. Оптимальность не установлена.")
if result.plans:
    selected = st.radio(
        "Вариант для просмотра · лучший среди проверенных стоит первым",
        [p.name for p in result.plans],
        horizontal=True,
        key=objective + str([p.name for p in result.plans]),
    )
    plan = next(p for p in result.plans if p.name == selected)
    cols = st.columns(4)
    for col, name, val in zip(
        cols,
        ("Масса груза", "Свободно", "Доступно зонду", "Заполнение"),
        (
            f"{plan.load_kg:g} кг",
            f"{plan.margin_kg:g} кг",
            f"{plan.stock.usable_kg:g} кг",
            f"{100 * plan.occupied_m3 / prod(data['bay_m']):.1f} %",
        ),
    ):
        col.metric(name, val)
    left, right = st.columns([2, 1])
    with left:
        st.plotly_chart(diagram(plan, data["bay_m"]), use_container_width=True)
    with right:
        st.subheader("При старте")
        for b in plan.placements:
            st.write(f"{b.name} · {b.mass_kg:g} кг")
        st.write(
            f"Жидкость · {plan.fluid_m3 * 1000:g} л из {data['capacity_m3'] * 1000:g} л"
        )
        st.caption(
            "Топливо зонда входит в массу груза. Носителю доступно 0 кг из этого запаса."
        )
        st.subheader("После отделения")
        st.write(f"С зондом · {plan.stock.probe_kg:g} кг жидкости")
        st.write(f"На носителе · {plan.stock.module_kg:g} кг жидкости")
        st.write(
            f"Расход и потери · {plan.stock.consumed_kg + plan.stock.lost_kg:g} кг"
        )
    st.subheader("Сравнение вариантов")
    front = frontier(result)
    st.table(
        [
            {
                "План": p.name,
                "Груз": ", ".join(b.name for b in p.placements),
                "Масса, кг": p.load_kg,
                "Зонду, кг": p.stock.usable_kg,
                "Баллы": p.score,
                "Парето¹": "✓" if p.name in front else "—",
            }
            for p in result.plans
        ]
    )
    st.caption(
        "¹ Нельзя улучшить запас или баллы без ухудшения второго показателя среди проверенных вариантов."
    )
else:
    st.warning("Среди проверенных вариантов нет допустимого.")
if len(result.rejected) > 12:
    st.caption("Показаны первые 12 отклонений. Полный список в JSON.")
for label, reason in result.rejected[:12]:
    translations = {
        "missing:": "обязательный груз отсутствует ·",
        "incompatible:": "несовместимы ·",
        "overweight": "перевес",
        "tank excess": "превышение вместимости",
        "reserve shortfall": "не хватает запаса",
        "no compatible connection": "нет совместимого соединения",
        "consumption exceeds usable reserve": "расход превышает доступный запас",
        "transfer exceeds source or receiver capacity": "недостаточно жидкости или места в приёмном баке",
        "overlap or clearance": "пересечение или недостаточный зазор",
        "launch load center offset exceeds limit by": "смещение центра масс превышает допуск на",
        "inconsistent fluid mass and volume": "масса и объём жидкости не согласованы",
        " kg": " кг",
    }
    for english, russian in translations.items():
        reason = reason.replace(english, russian)
    st.warning(f"{label} · {reason}")
st.download_button(
    "Скачать расчёт JSON",
    json.dumps(
        dict(inputs=data, objective=objective, result=asdict(result)),
        ensure_ascii=False,
        indent=2,
    ),
    file_name="payload.json",
    mime="application/json",
)
st.caption(
    "Условные материалы и геометрия. Центр масс рассчитан только для добавленного груза при старте. Динамика полёта и безопасность не проверяются."
)
