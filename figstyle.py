"""
Единый образец оформления расчётных рисунков.

Правила собраны в одном месте, чтобы серия оставалась единообразной при
всякой правке. Всякий рисунок работы обращается к настоящему набору и
собственных начертаний не заводит.

Правила таковы.

Гарнитура и кегль одни на всю серию. Ширина изображения одна, высота
меняется по надобности. Цвет не применяется вовсе, и тон линии тоже не
несёт различения, поскольку при печати тонкие светлые линии пропадают.
Все линии чёрные, различаются они начертанием. Заливки различаются тоном
с шагом не менее трети либо штриховкой.

Одна и та же величина получает одно начертание во всех рисунках. Сценарий
сохранения изображается сплошной линией, сценарий пересмотра штриховой,
верхний порог режима тонкой сплошной, нижний точечной, вспомогательные
построения штрихпунктирными.

Полупрозрачность не применяется. Рисунок строится в прямоугольной рамке,
две стороны которой служат осями.

Словесные выводы ставятся в отведённое для них поле, свободное от линий.
Поле это создаётся запасом по вертикали, а не наложением текста на
содержание.

Десятичный разделитель запятая.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import rcParams

WIDTH = 7.4          # 165 мм, на всю ширину полосы набора
DPI = 300

FONT = 9.0
FONT_LEGEND = 8.4
FONT_NOTE = 8.6
FONT_ANNOT = 8.4

INK = "black"

# начертания, закреплённые за смыслом
KEEP = dict(color=INK, linewidth=1.4, linestyle="solid")
REVISE = dict(color=INK, linewidth=1.2, linestyle=(0, (5, 2.5)))
THRESHOLD = dict(color=INK, linewidth=0.9, linestyle="solid")
THRESHOLD_LOW = dict(color=INK, linewidth=0.9, linestyle=(0, (1.2, 1.8)))
AUX = dict(color=INK, linewidth=0.8, linestyle=(0, (6, 2, 1.2, 2)))

# заливки по режимам, шаг тона не менее трети
FILL_S1 = "#ffffff"
FILL_S2 = "#dcdcdc"
FILL_S3 = "#9e9e9e"

GRID = dict(linestyle=":", linewidth=0.4, color="0.75")


def setup() -> None:
    """Общие свойства начертания."""
    rcParams["font.family"] = "DejaVu Sans"
    rcParams["font.size"] = FONT
    rcParams["axes.linewidth"] = 0.8
    rcParams["axes.edgecolor"] = INK
    rcParams["xtick.color"] = INK
    rcParams["ytick.color"] = INK
    rcParams["text.color"] = INK
    rcParams["axes.labelcolor"] = INK
    rcParams["xtick.direction"] = "in"
    rcParams["ytick.direction"] = "in"
    rcParams["hatch.linewidth"] = 0.55
    rcParams["hatch.color"] = INK
    rcParams["figure.dpi"] = DPI
    rcParams["svg.fonttype"] = "none"
    rcParams["pdf.fonttype"] = 42


def ru(v: float, n: int = 2) -> str:
    """Число с запятой в качестве десятичного разделителя."""
    return f"{v:.{n}f}".replace(".", ",")


def frame(ax, grid: bool = True) -> None:
    """Прямоугольная рамка, сетка под содержанием."""
    if grid:
        ax.grid(True, **GRID)
        ax.set_axisbelow(True)
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_linewidth(0.8)
        ax.spines[side].set_color(INK)


def legend(ax, below: bool = False, ncol: int = 1, **kw):
    """Легенда единого вида. Ниже оси, когда поле изображения занято."""
    if below:
        kw.setdefault("loc", "upper center")
        kw.setdefault("bbox_to_anchor", (0.5, -0.16))
        kw.setdefault("ncol", ncol)
    return ax.legend(fontsize=FONT_LEGEND, frameon=True, edgecolor=INK,
                     framealpha=1.0, handlelength=2.8, **kw)


def note(ax, text: str, xy=(0.02, 0.97), ha: str = "left") -> None:
    """Словесный вывод в отведённом поле."""
    ax.annotate(text, xy=xy, xycoords="axes fraction", fontsize=FONT_NOTE,
                ha=ha, va="top", color=INK)


def save(fig, name: str) -> None:
    """Растровый и векторный виды."""
    fig.savefig(f"{name}.png", bbox_inches="tight")
    fig.savefig(f"{name}.svg", bbox_inches="tight")
    fig.savefig(f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print(f"  записано {name}")
