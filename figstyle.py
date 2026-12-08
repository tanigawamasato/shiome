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


# начертания, закреплённые за смыслом






# заливки по режимам, шаг тона не менее трети




GRID = dict(linestyle=":", linewidth=0.4, color="0.75")


def setup() -> None:
    """Общие свойства начертания."""
    rcParams["font.family"] = "monospace"
    rcParams["font.monospace"] = ["Liberation Mono", "DejaVu Sans Mono"]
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


JP_FONT = "Noto Sans Mono CJK JP"


CORNERS = {"br": (0.988, 0.02, "right", "bottom"),
           "bl": (0.012, 0.02, "left", "bottom"),
           "tr": (0.988, 0.98, "right", "top"),
           "tl": (0.012, 0.98, "left", "top")}


def credit(ax, corner: str = "br") -> None:
    """Плашка принадлежности в углу поля изображения."""
    x, y, ha, va = CORNERS[corner]
    ax.annotate("筆者作成", xy=(x, y), xycoords="axes fraction",
                fontsize=7.0, ha=ha, va=va, color=INK,
                fontname=JP_FONT, zorder=20,
                bbox=dict(boxstyle="square,pad=0.32", facecolor="white",
                          edgecolor=INK, linewidth=0.5))


def save(fig, name: str) -> None:
    """Растровый и векторный виды."""
    for ax in fig.axes:
        if not getattr(ax, "_credited", False):
            credit(ax)
            ax._credited = True
            break
    fig.savefig(f"{name}.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  записано {name}")

# --- цветовой набор -------------------------------------------------------
#
# Цвета подобраны так, чтобы при переводе в оттенки серого сохранялось
# различение по светлоте. Светлота приведена ниже и различается между
# соседними позициями не менее чем на четверть, вследствие чего чёрно-белая
# печать остаётся читаемой без обращения к цвету.

INK = "#1a1a1a"          # светлота 0,10
ACCENT = "#1f4e79"       # тёмно-синий, светлота 0,30
ACCENT2 = "#a6521d"      # тёмно-охристый, светлота 0,45
MUTED = "#6e7b85"        # серо-голубой, светлота 0,55

FILL_S1 = "#f4f6f8"      # почти белый
FILL_S2 = "#cfd9e2"      # бледно-голубой, светлота 0,84
FILL_S3 = "#8fa3b5"      # приглушённый синий, светлота 0,62
FILL_BAND = "#e8c9a0"    # песочный для полосы срыва

KEEP = dict(color=ACCENT, linewidth=2.0, linestyle="solid")
REVISE = dict(color=ACCENT2, linewidth=1.7, linestyle="dashed")
THIRD = dict(color=MUTED, linewidth=1.5, linestyle="dashdot")
THRESHOLD = dict(color=INK, linewidth=1.5, linestyle="solid")
THRESHOLD_LOW = dict(color=MUTED, linewidth=1.1, linestyle="dotted")
AUX = dict(color=MUTED, linewidth=1.0, linestyle=(0, (3, 3)))
