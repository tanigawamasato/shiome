"""
Построение вспомогательных рисунков.

    Ступени нормативной эрозии Японии с указанием породившего акта.
    Траектория системного напряжения с порогами фазовых режимов.
    Устойчивость сценарной разности по всей посчитанной области.
    Исход проверки на гистерезис.

Величины берутся из самой модели. Оформление задаётся общим образцом и
здесь не переопределяется.

Словесные выводы вынесены в поле, свободное от линий. Поле создаётся
запасом по вертикали, отчего текст ни при каких данных не ложится на
содержание.

Запуск из корня хранилища.

    python build_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import figstyle as fs

YEARS = range(2001, 2026)
CUTOFF = 2019

# при всякой ступени указано, какой из показателей переменной сдвинулся,
# поскольку снятых запретов пять, а ступеней шесть, и без указания
# читатель сочтёт расхождение ошибкой
ACTS = {
    2008: "переопределено\nосвоение космоса",
    2013: "понижена ступень\nправового потолка",
    2014: "сняты запреты на коллективную\nсамооборону и экспорт",
    2015: "приняты внешние\nобязательства",
    2022: "снят запрет на средства\nпоражения территории",
    2025: "ослабло несогласие\nаудитории",
}

# смещения выносок в пунктах, подобраны так, чтобы подписи не пересекались
# между собой и не ложились на ступени
ACT_OFFSETS = {
    2008: (-4, 34),
    2013: (-62, 40),
    2014: (74, -30),
    2015: (58, 14),
    2022: (-74, 40),
    2025: (-52, 70),
}

ru = fs.ru


# --- построение по готовым величинам --------------------------------------

def draw_erosion(years, values, name="figure_erosion") -> None:
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 4.1))

    ax.step(years, values, where="post", **fs.KEEP)
    lookup = dict(zip(years, values))
    for y, text in ACTS.items():
        if y not in lookup:
            continue
        ax.plot([y], [lookup[y]], marker="o", linestyle="none", color=fs.INK,
                markersize=4.0, markerfacecolor="white", markeredgewidth=1.0)
        ax.annotate(text, xy=(y, lookup[y]), xytext=ACT_OFFSETS[y],
                    textcoords="offset points", fontsize=fs.FONT_ANNOT,
                    ha="center", va="center", color=fs.INK,
                    arrowprops=dict(arrowstyle="-", linewidth=0.55,
                                    color=fs.INK, shrinkB=4))

    top = max(values) * 2.05          # запас под поле словесного вывода
    ax.set_xlim(2000.4, 2025.8)
    ax.set_ylim(0.0, top)
    ax.set_xticks(range(2001, 2026, 3))
    yt = np.arange(0, top, 0.1)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t, 1) for t in yt])
    ax.set_xlabel("Год")
    ax.set_ylabel("Доля случаев, выведенных\nиз-под действия статьи 9")
    fs.note(ax, "Запрет ослабевает рывками: линия годами стоит на месте\n"
                "и поднимается в год принятия очередного решения",
            xy=(0.02, 0.985))
    fs.frame(ax)
    fs.save(fig, name)


def draw_tension(years, full, blind, s12, s23, name="figure_tension") -> None:
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 4.3))
    ys = list(years)
    k = ys.index(CUTOFF)
    lo, hi = 0.10, 0.80

    ax.axhspan(lo, s12, facecolor=fs.FILL_S1)
    ax.axhspan(s12, s23, facecolor=fs.FILL_S2)
    ax.axhspan(s23, hi, facecolor=fs.FILL_S3)
    ax.axhline(s12, **fs.THRESHOLD_LOW)
    ax.axhline(s23, **fs.THRESHOLD)

    # отложенный отрезок обозначен рамкой, а не штриховкой поверх содержания
    ax.plot([CUTOFF, CUTOFF], [lo, hi], **fs.AUX)
    ax.annotate("", xy=(CUTOFF, lo + 0.012), xytext=(max(ys), lo + 0.012),
                arrowprops=dict(arrowstyle="<->", linewidth=0.7, color=fs.INK))
    ax.annotate("годы, скрытые от модели\nради проверки",
                xy=((CUTOFF + max(ys)) / 2, lo + 0.024), fontsize=fs.FONT_ANNOT,
                ha="center", va="bottom", color=fs.INK)
    ax.annotate("здесь данные обрываются", xy=(CUTOFF - 0.3, s12 + 0.012),
                rotation=90, fontsize=fs.FONT_ANNOT, ha="right", va="bottom",
                color=fs.INK)

    anchor = full[k]
    ax.plot([CUTOFF, max(ys)], [anchor, anchor], **fs.AUX,
            label="простейший прогноз: всё остаётся как есть")
    ax.plot(ys, full, **fs.KEEP, label="расчёт при полных данных")
    ax.plot(ys[k:], blind[k:], **fs.REVISE,
            label="расчёт вслепую, после обрыва данных")

    ax.annotate("порог каскадной дестабилизации", xy=(2001.6, s23 + 0.008),
                fontsize=fs.FONT_ANNOT, ha="left", va="bottom", color=fs.INK)
    ax.annotate("порог холодной конфронтации", xy=(2001.6, s12 + 0.008),
                fontsize=fs.FONT_ANNOT, ha="left", va="bottom", color=fs.INK)

    ax.set_xlim(2001, 2025)
    ax.set_ylim(lo, hi)
    ax.set_xticks(range(2001, 2026, 3))
    yt = np.arange(0.1, 0.81, 0.1)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t, 1) for t in yt])
    ax.set_xlabel("Год")
    ax.set_ylabel("Напряжённость в регионе,\nсводная мера от 0 до 1")
    fs.note(ax, "Лишённый данных расчёт завышает напряжённость, тогда как\n"
                "действительный ход событий остаётся в прежних пределах",
            xy=(0.02, 0.985))
    fs.legend(ax, below=True, ncol=3)
    fs.frame(ax)
    fs.credit(ax, corner="bl")
    ax._credited = True
    fs.save(fig, name)


def draw_stability(keep, rev, name="figure_stability") -> None:
    """
    Устойчивость сравнительного суждения по всей посчитанной области.

    Прежняя редакция строилась на переборе трёх величин, задающих общий
    уровень напряжения. Величины эти входят в оба сопоставляемых прогона и
    при вычитании сокращаются, отчего совпадение полученных разностей
    свидетельствовало о свойстве самого вычитания, а не об устойчивости
    вывода. Настоящая редакция строится по всей решётке.
    """
    diff = np.sort((np.asarray(rev) - np.asarray(keep)).ravel())
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 4.1))

    x = np.arange(len(diff))
    ax.bar(x, diff, facecolor=fs.FILL_S2, edgecolor="none", width=1.0,
           zorder=2)
    ax.plot(x, diff, color=fs.INK, linewidth=0.9, zorder=3)
    ax.axhline(0, color=fs.INK, linewidth=1.2, zorder=4)

    top = float(diff.max()) * 1.85
    ax.annotate("ниже этой черты пересмотр снижал бы напряжённость", xy=(len(diff) * 0.5, 0), xytext=(0, -14),
                textcoords="offset points", ha="center",
                fontsize=fs.FONT_ANNOT, color=fs.INK)

    ax.set_xlim(-1, len(diff))
    ax.set_ylim(-top * 0.16, top)
    ax.set_xticks([])
    yt = np.arange(0, top, 0.005)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t, 3) for t in yt])
    ax.set_xlabel(f"Все {len(diff)} сочетаний внешних условий, "
                  "упорядоченные по величине разности")
    ax.set_ylabel("Насколько пересмотр статьи 9\nподнимает напряжённость")
    fs.note(ax, "Разность положительна во всех сочетаниях условий: направление\n"
                "действия пересмотра задано данными, а не подбором величин,\n"
                "измерению не поддающихся",
            xy=(0.02, 0.985))
    fs.frame(ax)
    fs.save(fig, name)
    print(f"    узлов {len(diff)}, знак положителен всюду: "
          f"{bool((diff > 0).all())}")


def draw_hysteresis(up, down, s23, name="figure_hysteresis") -> None:
    """
    Исход проверки на гистерезис.

    Проверка объявлена прежде расчёта вместе с условием непрохождения.
    Острота угрожающей среды повышалась малыми равными шагами до срыва
    системы в режим каскадной дестабилизации, после чего теми же шагами
    понижалась обратно, причём состояние передавалось от шага к шагу.
    Совпадение дорог означает, что система пороговая и прошлое на её
    поведение не влияет.
    """
    up = np.asarray(up, dtype=float)
    down = np.asarray(down, dtype=float)
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 4.3))

    ax.axhline(s23, **fs.THRESHOLD)
    ax.plot(up[:, 0], up[:, 1], **fs.KEEP, label="обстановка обостряется")
    ax.plot(down[:, 0], down[:, 1], **fs.REVISE, label="обстановка смягчается")

    lo = float(min(up[:, 1].min(), down[:, 1].min()))
    hi = float(max(up[:, 1].max(), down[:, 1].max()))
    span = hi - lo
    ax.annotate("порог, за которым начинается\nцепная дестабилизация",
                xy=(up[0, 0] + span * 0.08, s23 + span * 0.06),
                fontsize=fs.FONT_ANNOT, ha="left", va="bottom", color=fs.INK)

    ax.set_xlim(up[:, 0].min(), up[:, 0].max())
    ax.set_ylim(lo - span * 0.10, hi + span * 0.62)
    ax.set_xlabel("Острота внешней обстановки, где 1,0 равно уровню 2001-2019 годов")
    ax.set_ylabel("Напряжённость в регионе,\nсводная мера от 0 до 1")
    xt = np.arange(1.35, 1.76, 0.05)
    ax.set_xticks(xt)
    ax.set_xticklabels([ru(t) for t in xt])
    yt = np.arange(0.64, 0.72, 0.01)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t) for t in yt])
    fs.note(ax, "Путь вверх и путь вниз совпадают, петли нет: регион\n"
                "возвращается к прежнему состоянию там же, где его покинул",
            xy=(0.02, 0.985))
    fs.legend(ax, loc="lower right")
    fs.frame(ax)
    fs.save(fig, name)


def draw_scenarios(years, esc, ctrl, s23, name="figure_scenarios"):
    """
    Контрфактический опыт на обратимость.

    Система проводится через глубокое обострение при ослабленной гарантии,
    после чего условия принудительно смягчаются при сохранении накопленной
    нормативной эрозии. Контрольный прогон обострения не проходит. Совпадение
    двух траекторий к концу горизонта означает, что комплекс накопленного
    груза не несёт.
    """
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 4.4))
    ys = list(years)

    ax.axhline(s23, **fs.THRESHOLD)
    ax.annotate("порог цепной дестабилизации",
                xy=(ys[-1] - 0.4, s23 + 0.004), fontsize=fs.FONT_ANNOT,
                ha="right", va="bottom", color=fs.INK)

    ax.axvspan(2026, 2030, facecolor=fs.FILL_BAND, alpha=0.55, zorder=0)
    ax.annotate("обострение", xy=(2028, 0.437), fontsize=fs.FONT_ANNOT,
                ha="center", va="bottom", color=fs.INK)
    ax.annotate("условия возвращены к прежним", xy=(2038, 0.437),
                fontsize=fs.FONT_ANNOT, ha="center", va="bottom", color=fs.INK)

    ax.plot(ys, esc, **fs.KEEP, label="пять лет обострения, затем возврат условий")
    ax.plot(ys, ctrl, **fs.REVISE, label="для сравнения: обострения не было")

    ax.annotate("к концу срока обе линии сходятся:\nразница 4 тысячных доли шкалы",
                xy=(ys[-1] - 0.5, (esc[-1] + ctrl[-1]) / 2),
                xytext=(-14, 34), textcoords="offset points",
                fontsize=fs.FONT_ANNOT, ha="right", va="center", color=fs.INK,
                arrowprops=dict(arrowstyle="->", linewidth=0.8, color=fs.INK))

    ax.set_xlim(min(ys), max(ys))
    ax.set_ylim(0.42, s23 + 0.045)
    ax.set_xticks(range(2026, max(ys) + 1, 3))
    yt = np.arange(0.44, s23 + 0.04, 0.04)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t) for t in yt])
    ax.set_xlabel("Год")
    ax.set_ylabel("Напряжённость в регионе,\nсводная мера от 0 до 1")
    fs.legend(ax, below=True, ncol=2)
    fs.frame(ax)
    fig.text(0.5, -0.10,
             "После возврата условий регион опускается ниже порога за один "
             "год, а к концу срока\nприходит туда же, где оказался бы без "
             "всякого обострения: след обострения не сохраняется",
             ha="center", va="top", fontsize=fs.FONT_NOTE, color=fs.INK)
    fs.save(fig, name)


def draw_hysteresis(up, down, s23, name="figure_hysteresis") -> None:
    """
    Исход проверки на гистерезис.

    Проверка объявлена прежде расчёта вместе с условием непрохождения.
    Острота угрожающей среды повышалась малыми равными шагами до срыва
    системы в режим каскадной дестабилизации, после чего теми же шагами
    понижалась обратно, причём состояние передавалось от шага к шагу.
    Совпадение дорог означает, что система пороговая и прошлое на её
    поведение не влияет.
    """
    up = np.asarray(up, dtype=float)
    down = np.asarray(down, dtype=float)
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 4.3))

    ax.axhline(s23, **fs.THRESHOLD)
    ax.plot(up[:, 0], up[:, 1], **fs.KEEP, label="обстановка обостряется")
    ax.plot(down[:, 0], down[:, 1], **fs.REVISE, label="обстановка смягчается")

    lo = float(min(up[:, 1].min(), down[:, 1].min()))
    hi = float(max(up[:, 1].max(), down[:, 1].max()))
    span = hi - lo
    ax.annotate("порог, за которым начинается\nцепная дестабилизация",
                xy=(up[0, 0] + span * 0.08, s23 + span * 0.06),
                fontsize=fs.FONT_ANNOT, ha="left", va="bottom", color=fs.INK)

    ax.set_xlim(up[:, 0].min(), up[:, 0].max())
    ax.set_ylim(lo - span * 0.10, hi + span * 0.62)
    ax.set_xlabel("Острота внешней обстановки, где 1,0 равно уровню 2001-2019 годов")
    ax.set_ylabel("Напряжённость в регионе,\nсводная мера от 0 до 1")
    xt = np.arange(1.35, 1.76, 0.05)
    ax.set_xticks(xt)
    ax.set_xticklabels([ru(t) for t in xt])
    yt = np.arange(0.64, 0.72, 0.01)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t) for t in yt])
    fs.note(ax, "Путь вверх и путь вниз совпадают, петли нет: регион\n"
                "возвращается к прежнему состоянию там же, где его покинул",
            xy=(0.02, 0.985))
    fs.legend(ax, loc="lower right")
    fs.frame(ax)
    fs.save(fig, name)


def main() -> None:
    from engine.influence import build_influence
    from engine.markov import MARKOV
    from engine.measurement.inputs import build_inputs
    from engine.measurement.loaders import load_agents, load_observations
    from engine.simulator import ObservedErosion, Simulator
    from engine.synthesis import phase_thresholds

    fs.setup()

    agents = load_agents("data/agents.csv")
    obs = load_observations("data/observations.csv", agents)
    inputs = build_inputs(agents, obs, YEARS)
    influence = build_influence(agents, obs, "data/relations.csv")

    e = inputs.erosion["jpn"]
    ys = sorted(e)
    draw_erosion(ys, [e[y] for y in ys])

    sim = Simulator(agents, influence)
    full = sim.run(YEARS, inputs.initial, ObservedErosion(inputs),
                   inputs.incident_at, inputs.typical)
    blind = sim.run(YEARS, inputs.initial, ObservedErosion(inputs),
                    inputs.incident_at, inputs.typical, cutoff=CUTOFF)
    th = phase_thresholds(MARKOV)
    draw_tension(list(full.years), list(full.tension), list(blind.tension),
                 th["S1->S2"], th["S2->S3"])

    d = json.loads(Path("map_grid.json").read_text(encoding="utf-8"))
    draw_stability(np.array(d["keep"]), np.array(d["rev"]))

    import build_map as bm
    ip = build_inputs(agents, obs, bm.HISTORY)
    hist = sim.run(bm.HISTORY, ip.initial, bm.ScenarioErosion(ip, False),
                   ip.incident_at, ip.typical)
    st0 = {c: tuple(hist.agent_states[c][-1]) for c in hist.agent_states}
    esc = sim.run(range(2026, 2031), st0, bm.ScenarioErosion(ip, True),
                  ip.incident_at, bm.scaled_typical(ip.typical, 1.75, 0.50))
    st1 = {c: tuple(esc.agent_states[c][-1]) for c in esc.agent_states}
    back = sim.run(range(2031, 2046), st1, bm.ScenarioErosion(ip, True),
                   ip.incident_at, bm.scaled_typical(ip.typical, 1.00, 1.00))
    ctrl = sim.run(range(2026, 2046), st0, bm.ScenarioErosion(ip, True),
                   ip.incident_at, bm.scaled_typical(ip.typical, 1.00, 1.00))
    yy = list(esc.years) + list(back.years)
    tr_esc = list(esc.tension) + list(back.tension)
    draw_scenarios(yy, tr_esc, list(ctrl.tension), th["S2->S3"])

    h = json.loads(Path("hysteresis.json").read_text(encoding="utf-8"))
    draw_hysteresis([[x[0], x[1]] for x in h["up"]],
                    [[x[0], x[1]] for x in h["down"]], h["s23"])


if __name__ == "__main__":
    main()
