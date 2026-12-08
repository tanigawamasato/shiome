"""
Построение рисунка о функциях принадлежности.

Рисунок изображает первый шаг нечёткого вывода, а именно обращение
числового значения переменной в степени принадлежности трём лингвистическим
термам. Величины берутся из самого движка, а не задаются отдельно, вследствие
чего изображение не может разойтись с расчётом.

Запуск из корня хранилища.

    python build_figure2.py

Печатает величины и записывает изображение в двух видах, растровом для
вставки в текст и векторном на случай изменения размера.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

from engine.fuzzy_agent import JAPAN
from engine.measurement.compose import compose_var
from engine.measurement.indicators import Var
from engine.measurement.loaders import load_agents, load_observations

YEAR = 2022
AGENT = "jpn"

rcParams["font.family"] = "monospace"
rcParams["font.monospace"] = ["Liberation Mono", "DejaVu Sans Mono"]
rcParams["font.size"] = 9
rcParams["axes.linewidth"] = 0.8

TERMS = (
    ("low", "Низкий (Low)", ":", "0.15"),
    ("med", "Средний (Medium)", "--", "0.35"),
    ("high", "Высокий (High)", "-", "0.05"),
)


def main() -> None:
    agents = load_agents("data/agents.csv")
    obs = load_observations("data/observations.csv", agents)
    z = compose_var(Var.THREAT, agents[AGENT], YEAR, obs).value
    deg = JAPAN.fuzzify(z, 0.5, 0.5)["z1"]

    print(f"восприятие угрозы, {AGENT} {YEAR}: {z:.3f}")
    for key, _, _, _ in TERMS:
        print(f"  {key:5} {deg[key]:.3f}")
    c, s = JAPAN.mf_params("z1", "med")
    print(f"  центры 0, 0.5, 1 при единой ширине {s:.4f}")

    x = np.linspace(0.0, 1.0, 600)
    fig, ax = plt.subplots(figsize=(7.4, 3.6), dpi=200)

    for key, label, style, color in TERMS:
        cc, ss = JAPAN.mf_params("z1", key)
        y = np.exp(-((x - cc) ** 2) / (2.0 * ss * ss))
        ax.plot(x, y, style, color=color, linewidth=1.4, label=label)
        ax.fill_between(x, 0, y, color=color, alpha=0.07, linewidth=0)

    ax.axvline(z, color="0.2", linewidth=1.0, linestyle=(0, (4, 3)))
    ax.annotate(f"Япония {YEAR}\nz = {z:.3f}".replace(".", ","),
                xy=(z, 1.055), xytext=(z + 0.012, 1.055),
                va="top", ha="left", fontsize=8.5)

    order = sorted(TERMS, key=lambda t: -deg[t[0]])
    offsets = ((-0.21, 0.13), (-0.23, -0.03), (-0.25, 0.09))
    for (key, _, _, color), (dx, dy) in zip(order, offsets):
        mu = deg[key]
        ax.plot([z], [mu], "o", color="0.25", markersize=5,
                markerfacecolor="0.55", markeredgewidth=0.8)
        ax.annotate(f"$\\mu_{{{key}}}$ = {mu:.3f}".replace(".", ","),
                    xy=(z, mu), xytext=(z + dx, mu + dy),
                    fontsize=8.5, ha="left", va="center",
                    arrowprops=dict(arrowstyle="-", linewidth=0.7,
                                    color="0.4", shrinkA=0, shrinkB=3))

    ax.set_xlim(0, 1)
    ax.set_ylim(-0.03, 1.12)
    ax.set_xlabel("Восприятие угрозы, приведённое к отрезку от 0 до 1")
    ax.set_ylabel("Насколько значение подходит\nпод каждое из трёх описаний")
    ax.set_xticks(np.arange(0, 1.01, 0.1))
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.set_xticklabels([f"{v:.1f}".replace(".", ",")
                        for v in np.arange(0, 1.01, 0.1)])
    ax.set_yticklabels([f"{v:.1f}".replace(".", ",")
                        for v in np.arange(0, 1.01, 0.2)])
    ax.grid(True, linestyle=":", linewidth=0.5, color="0.8")
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", frameon=True, fancybox=False,
              edgecolor="0.5", fontsize=8.5)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    fig.tight_layout()
    ax.annotate("筆者作成", xy=(0.988, 0.02), xycoords="axes fraction",
                fontsize=7.0, ha="right", va="bottom", color="#1a1a1a",
                fontname="Noto Sans Mono CJK JP", zorder=20,
                bbox=dict(boxstyle="square,pad=0.32", facecolor="white",
                          edgecolor="#1a1a1a", linewidth=0.5))

    fig.savefig("figure2.png", bbox_inches="tight")
    fig.savefig("figure2.svg", bbox_inches="tight")
    print("записано figure2.png и figure2.svg")


if __name__ == "__main__":
    main()
