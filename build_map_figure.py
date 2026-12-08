"""
Построение карты условий.

Карта отвечает на вопрос работы. Она указывает, при каких сочетаниях остроты
угрожающей среды и прочности союзных гарантий пересмотр девятой статьи
оказывается решающим, а при каких безразличным.

Изображаются четыре вещи. Области фазовых режимов при сохранении нынешнего
положения. Граница срыва при сохранении и та же граница при пересмотре.
Полоса между ними, где пересмотр переводит систему через порог. Предел
прочности гарантий, правее которого граница срыва не достигается вовсе.

Полоса вычисляется на сгущённой решётке, полученной билинейным восполнением
расчётных узлов средствами numpy, без сторонних пакетов. Сгущение относится к изображению, а не к расчёту, и введено
затем, чтобы очертание полосы не зависело от шага исходной решётки.

Выноски и словесные пояснения размещены в поле, свободном от изолиний, и на
содержание не налагаются.

Запуск из корня хранилища.

    python build_map_figure.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import figstyle as fs

THREAT = np.round(np.arange(0.70, 1.86, 0.115), 3)
TRUST = np.round(np.arange(0.35, 1.66, 0.13), 3)
CACHE = Path("map_grid.json")

REFINE = 481          # узлов сгущённой решётки по каждой оси


def compute() -> dict:
    """Расчёт решётки. Обращения к вычислительному ядру не изменены."""
    import build_map as bm
    from engine.influence import build_influence
    from engine.markov import MARKOV
    from engine.measurement.inputs import build_inputs
    from engine.measurement.loaders import load_agents, load_observations
    from engine.simulator import Simulator
    from engine.synthesis import phase_thresholds

    agents = load_agents("data/agents.csv")
    obs = load_observations("data/observations.csv", agents)
    inputs = build_inputs(agents, obs, bm.HISTORY)
    influence = build_influence(agents, obs, "data/relations.csv")
    sim = Simulator(agents, influence)

    keep = np.zeros((len(THREAT), len(TRUST)))
    rev = np.zeros_like(keep)
    for i, th in enumerate(THREAT):
        for j, tr in enumerate(TRUST):
            typ = bm.scaled_typical(inputs.typical, float(th), float(tr))
            k = sim.run(bm.PROJECTION, inputs.initial,
                        bm.ScenarioErosion(inputs, False),
                        inputs.incident_at, typ)
            r = sim.run(bm.PROJECTION, inputs.initial,
                        bm.ScenarioErosion(inputs, True),
                        inputs.incident_at, typ)
            n = k.years.index(max(bm.PROJECTION))
            keep[i, j] = k.tension[n]
            rev[i, j] = r.tension[n]
        print(f"  острота {th:.3f} посчитана")
    th_ = phase_thresholds(MARKOV)
    return {"keep": keep.tolist(), "rev": rev.tolist(),
            "s12": float(th_["S1->S2"]), "s23": float(th_["S2->S3"])}


def _refine(z, th, tr, n):
    """Билинейное восполнение решётки средствами numpy, без сторонних пакетов."""
    thf = np.linspace(th.min(), th.max(), n)
    trf = np.linspace(tr.min(), tr.max(), n)
    tmp = np.empty((len(th), n))
    for i in range(len(th)):
        tmp[i] = np.interp(trf, tr, z[i])
    out = np.empty((n, n))
    for j in range(n):
        out[:, j] = np.interp(thf, th, tmp[:, j])
    return out, thf, trf


def _crossing(col, axis, level):
    for i in range(len(col) - 1):
        a, b = col[i], col[i + 1]
        if (a - level) * (b - level) <= 0 and a != b:
            t = (level - a) / (b - a)
            return float(axis[i] + t * (axis[i + 1] - axis[i]))
    return None


def report(keep, rev, s23) -> dict:
    """Величины, подлежащие приведению в примечании к рисунку."""
    diff = rev - keep
    widths, last = [], None
    for j, tr in enumerate(TRUST):
        ck = _crossing(keep[:, j], THREAT, s23)
        cr = _crossing(rev[:, j], THREAT, s23)
        if ck is not None and cr is not None:
            widths.append(ck - cr)
            last = float(tr)
    return dict(diff_min=float(diff.min()), diff_max=float(diff.max()),
                sign_stable=bool((diff > 0).all()),
                width_min=float(min(widths)) if widths else None,
                width_max=float(max(widths)) if widths else None,
                trust_last=last)


def draw_map(keep, rev, s12, s23, name="figure_map") -> dict:
    fig, ax = plt.subplots(figsize=(fs.WIDTH, 5.0))

    kf, thf, trf = _refine(keep, THREAT, TRUST, REFINE)
    rf, _, _ = _refine(rev, THREAT, TRUST, REFINE)

    ax.contourf(trf, thf, kf, levels=[-1.0, s12, s23, 2.0],
                colors=[fs.FILL_S1, fs.FILL_S2, fs.FILL_S3])
    band = np.where((kf < s23) & (rf >= s23), 1.0, 0.0)
    ax.contourf(trf, thf, band, levels=[0.5, 1.5], colors=[fs.FILL_BAND])
    ax.contourf(trf, thf, band, levels=[0.5, 1.5], colors="none",
                hatches=["////"])
    ax.contour(trf, thf, kf, levels=[s23], colors=fs.KEEP["color"],
               linewidths=fs.KEEP["linewidth"], linestyles="solid")
    ax.contour(trf, thf, rf, levels=[s23], colors=fs.REVISE["color"],
               linewidths=fs.REVISE["linewidth"],
               linestyles=[fs.REVISE["linestyle"]])
    ax.contour(trf, thf, kf, levels=[s12], colors=fs.INK,
               linewidths=fs.THRESHOLD_LOW["linewidth"],
               linestyles=[fs.THRESHOLD_LOW["linestyle"]])

    rep = report(keep, rev, s23)

    # точки нестабильности, вычисленные пересечения границы по столбцам
    for j, tr in enumerate(TRUST):
        for arr, fill in ((keep, fs.KEEP["color"]), (rev, "white")):
            c = _crossing(arr[:, j], THREAT, s23)
            if c is not None:
                ax.plot([tr], [c], marker="o", linestyle="none",
                        markersize=5.0, markerfacecolor=fill,
                        markeredgecolor=fs.KEEP["color"] if fill != "white"
                        else fs.REVISE["color"], markeredgewidth=1.2,
                        zorder=6)


    # предел, правее которого граница срыва не достигается вовсе
    limit = None
    for j in range(len(TRUST) - 1, -1, -1):
        if _crossing(rev[:, j], THREAT, s23) is not None:
            limit = float(TRUST[j])
            break
    if limit is not None:
        ax.axvline(limit, **fs.AUX)
        ax.annotate("дальше вправо срыв недостижим",
                    xy=(limit + 0.02, 1.53),
                    fontsize=fs.FONT_ANNOT, ha="left", va="bottom",
                    color=fs.INK)

    # выноски уведены в поле ниже изолиний, содержания не пересекают
    ax.annotate("порог срыва, если статья 9 сохранена", xy=(0.404, 1.462),
                xytext=(0.78, 1.33), fontsize=fs.FONT_ANNOT,
                ha="left", va="center", color=fs.INK,
                arrowprops=dict(arrowstyle="-", linewidth=0.55, color=fs.INK,
                                shrinkB=2))
    ax.annotate("тот же порог, если статья 9 пересмотрена", xy=(0.437, 1.372),
                xytext=(0.78, 1.17), fontsize=fs.FONT_ANNOT,
                ha="left", va="center", color=fs.INK,
                arrowprops=dict(arrowstyle="-", linewidth=0.55, color=fs.INK,
                                shrinkB=2))
    ax.annotate("Полоса между линиями есть единственное место, где пересмотр\n"
                "статьи 9 меняет исход. Правее штриховой черты срыв недостижим\n"
                "ни при сохранении статьи, ни при её пересмотре.",
                xy=(0.363, 1.07), fontsize=fs.FONT_ANNOT, ha="left", va="top",
                color=fs.INK, linespacing=1.4)

    ax.set_xlabel("Прочность американских союзных гарантий, где 1,0 равно уровню 2001-2019 годов")
    ax.set_ylabel("Острота внешней обстановки,\nгде 1,0 равно уровню 2001-2019 годов")
    ax.set_xlim(TRUST.min(), TRUST.max())
    ax.set_ylim(THREAT.min(), THREAT.max())
    xt, yt = np.arange(0.4, 1.7, 0.2), np.arange(0.8, 1.9, 0.2)
    ax.set_xticks(xt); ax.set_yticks(yt)
    ax.set_xticklabels([fs.ru(v, 1) for v in xt])
    ax.set_yticklabels([fs.ru(v, 1) for v in yt])

    handles = [
        Patch(facecolor=fs.FILL_S1, edgecolor=fs.INK, linewidth=0.6,
              label="устойчивый баланс"),
        Patch(facecolor=fs.FILL_S2, edgecolor=fs.INK, linewidth=0.6,
              label="холодная конфронтация"),
        Patch(facecolor=fs.FILL_S3, edgecolor=fs.INK, linewidth=0.6,
              label="каскадная дестабилизация"),
        Patch(facecolor=fs.FILL_BAND, edgecolor=fs.INK, linewidth=0.6,
              hatch="////", label="полоса, где пересмотр меняет исход"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=5.0,
               markerfacecolor=fs.KEEP["color"], markeredgecolor=fs.KEEP["color"],
               label="точки срыва при сохранении статьи 9"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=5.0,
               markerfacecolor="white", markeredgecolor=fs.REVISE["color"],
               label="они же при пересмотре статьи 9"),
        Line2D([0], [0], **fs.THRESHOLD_LOW,
               label="порог холодной конфронтации"),
        Line2D([0], [0], **fs.AUX, label="предел, дальше срыв недостижим"),
    ]
    fs.legend(ax, below=True, ncol=2, handles=handles)
    fs.frame(ax, grid=False)
    fs.save(fig, name)
    return rep


def main() -> None:
    fs.setup()
    if CACHE.exists():
        data = json.loads(CACHE.read_text(encoding="utf-8"))
        print("решётка взята из сохранённой")
    else:
        data = compute()
        CACHE.write_text(json.dumps(data), encoding="utf-8")

    keep = np.array(data["keep"])
    rev = np.array(data["rev"])
    rep = draw_map(keep, rev, data["s12"], data["s23"])

    print()
    print("величины для примечания к рисунку")
    print(f"  разность от {fs.ru(rep['diff_min'], 4)} "
          f"до {fs.ru(rep['diff_max'], 4)}")
    print(f"  знак разности положителен во всех узлах: {rep['sign_stable']}")
    if rep["width_min"] is not None:
        print(f"  сдвиг границы от {fs.ru(rep['width_min'], 3)} "
              f"до {fs.ru(rep['width_max'], 3)} в единицах остроты среды")
        print(f"  граница достигается при прочности гарантий "
              f"до {fs.ru(rep['trust_last'], 2)} включительно")


if __name__ == "__main__":
    main()
