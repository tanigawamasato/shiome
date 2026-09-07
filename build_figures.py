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
    ax.set_ylabel("Доля случаев, выведенных\nиз-под действия нормы")
    fs.note(ax, "норма не слабеет постепенно, а стоит неизменной,\n"
                "пока очередное решение не выводит из-под неё отдельный\n"
                "случай, после чего снова стоит",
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
    ax.annotate("отложенный отрезок,\nне показанный модели",
                xy=((CUTOFF + max(ys)) / 2, lo + 0.024), fontsize=fs.FONT_ANNOT,
                ha="center", va="bottom", color=fs.INK)
    ax.annotate("отсечка наблюдений", xy=(CUTOFF - 0.3, s12 + 0.012),
                rotation=90, fontsize=fs.FONT_ANNOT, ha="right", va="bottom",
                color=fs.INK)

    anchor = full[k]
    ax.plot([CUTOFF, max(ys)], [anchor, anchor], **fs.AUX,
            label="удержание значения отсечки")
    ax.plot(ys, full, **fs.KEEP, label="прогон при наблюдениях")
    ax.plot(ys[k:], blind[k:], **fs.REVISE,
            label="прогон без наблюдений после отсечки")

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
    ax.set_ylabel("Системное напряжение")
    fs.note(ax, "прогон без наблюдений уходит вверх, тогда как действительная\n"
                "траектория остаётся в прежних пределах",
            xy=(0.02, 0.985))
    fs.legend(ax, below=True, ncol=3)
    fs.frame(ax)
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
    ax.annotate("нулевая черта", xy=(len(diff) * 0.5, 0), xytext=(0, -14),
                textcoords="offset points", ha="center",
                fontsize=fs.FONT_ANNOT, color=fs.INK)

    ax.set_xlim(-1, len(diff))
    ax.set_ylim(-top * 0.16, top)
    ax.set_xticks([])
    yt = np.arange(0, top, 0.005)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t, 3) for t in yt])
    ax.set_xlabel(f"Узлы посчитанной области, {len(diff)} штук, "
                  "упорядоченные по величине разности")
    ax.set_ylabel("Насколько пересмотр повышает\nнапряжение против сохранения")
    fs.note(ax, "знак разности не меняется ни в одном узле посчитанной области,\n"
                "вследствие чего направление действия пересмотра определяется\n"
                "данными, а не выбором неизвестных величин",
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
    ax.plot(up[:, 0], up[:, 1], **fs.KEEP, label="повышение остроты")
    ax.plot(down[:, 0], down[:, 1], **fs.REVISE, label="понижение остроты")

    lo = float(min(up[:, 1].min(), down[:, 1].min()))
    hi = float(max(up[:, 1].max(), down[:, 1].max()))
    span = hi - lo
    ax.annotate("граница срыва\nв каскадную дестабилизацию",
                xy=(up[0, 0] + span * 0.08, s23 + span * 0.06),
                fontsize=fs.FONT_ANNOT, ha="left", va="bottom", color=fs.INK)

    ax.set_xlim(up[:, 0].min(), up[:, 0].max())
    ax.set_ylim(lo - span * 0.10, hi + span * 0.62)
    ax.set_xlabel("Острота угрожающей среды относительно наблюдаемого уровня")
    ax.set_ylabel("Системное напряжение")
    xt = np.arange(1.35, 1.76, 0.05)
    ax.set_xticks(xt)
    ax.set_xticklabels([ru(t) for t in xt])
    yt = np.arange(0.64, 0.72, 0.01)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t) for t in yt])
    fs.note(ax, "проверка объявлена прежде расчёта вместе с условием\n"
                "непрохождения. Дороги совпадают, петля не образуется,\n"
                "система возвращается там же, где сорвалась",
            xy=(0.02, 0.985))
    fs.legend(ax, loc="lower right")
    fs.frame(ax)
    fs.save(fig, name)


def draw_scenarios(years, keep, revise, back, s23, name="figure_scenarios"):
    """
    Три сценария на горизонте прогноза.

    Сохранение нынешнего положения нормы, её пересмотр и встречное движение,
    при котором Япония понижает нормативную эрозию до уровня, предшествующего
    переосмыслению права на коллективную самооборону. Прочие условия во всех
    трёх сценариях тождественны, отчего расхождение траекторий отражает
    единственное различие между ними.
    """
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 4.3))
    ys = list(years)

    ax.axhline(s23, **fs.THRESHOLD)
    ax.annotate("граница срыва в каскадную дестабилизацию",
                xy=(max(ys) - 0.3, s23 - 0.005), fontsize=fs.FONT_ANNOT,
                ha="right", va="top", color=fs.INK)

    ax.plot(ys, keep, **fs.KEEP, label="сохранение нынешнего положения")
    ax.plot(ys, revise, **fs.REVISE, label="пересмотр девятой статьи")
    ax.plot(ys, back, **fs.AUX, label="встречное движение")

    lo = min(min(keep), min(revise), min(back))
    ax.set_xlim(min(ys), max(ys))
    ax.set_ylim(lo - 0.012, s23 + 0.014)
    ax.set_xticks(range(min(ys), max(ys) + 1, 2))
    yt = np.arange(0.44, s23 + 0.02, 0.04)
    ax.set_yticks(yt)
    ax.set_yticklabels([ru(t) for t in yt])
    ax.set_xlabel("Год")
    ax.set_ylabel("Системное напряжение")
    ax.annotate("", xy=(max(ys) - 0.5, back[-1]),
                xytext=(max(ys) - 0.5, revise[-1]),
                arrowprops=dict(arrowstyle="<->", linewidth=0.7, color=fs.INK))
    ax.annotate("расхождение\nтрёх сценариев",
                xy=(max(ys) - 0.9, (back[-1] + revise[-1]) / 2),
                xytext=(-6, 26), textcoords="offset points",
                fontsize=fs.FONT_ANNOT, ha="right", va="center", color=fs.INK)
    fs.legend(ax, below=True, ncol=3)
    fs.frame(ax)
    fig.text(0.5, -0.10,
             "все три сценария остаются ниже границы срыва, расходясь между "
             "собою существенно менее,\nчем каждый из них отстоит от этой "
             "границы",
             ha="center", va="top", fontsize=fs.FONT_NOTE, color=fs.INK)
    fs.save(fig, name)


# --- обращения к вычислительному ядру -------------------------------------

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
    from test_reversal import ReversalErosion
    ip = build_inputs(agents, obs, bm.HISTORY)
    sc = {n: sim.run(bm.PROJECTION, ip.initial, src, ip.incident_at, ip.typical)
          for n, src in (("keep", bm.ScenarioErosion(ip, False)),
                         ("rev", bm.ScenarioErosion(ip, True)),
                         ("back", ReversalErosion(ip, False)))}
    yr = list(sc["keep"].years)
    j = yr.index(bm.LAST_OBSERVED)
    draw_scenarios(yr[j:], list(sc["keep"].tension)[j:],
                   list(sc["rev"].tension)[j:], list(sc["back"].tension)[j:],
                   th["S2->S3"])

    h = json.loads(Path("hysteresis.json").read_text(encoding="utf-8"))
    draw_hysteresis([[x[0], x[1]] for x in h["up"]],
                    [[x[0], x[1]] for x in h["down"]], h["s23"])


if __name__ == "__main__":
    main()
