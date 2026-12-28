"""第9条の制約を動かそうとした試行の登録簿と、成否を説明する規則の比較。

成功例だけを数えると、どの説明も当たって見える。登録簿は不成立の試行を含み、
各規則は結果を見ずに決まる列だけから予測を出す。
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import numpy as np
from scipy.stats import hypergeom

from .設定 import 読む
from .資料 import 資料集, 試行


@dataclass(frozen=True)
class 規則成績:
    規則: str
    的中: int
    件数: int
    均衡正解率: float
    p値: float
    表: tuple[tuple[int, int], tuple[int, int]]     # (予測成立, 予測不成立) × (成立, 不成立)


def _直前圧力(資: 資料集) -> Callable[[試行], bool]:
    """直前12か月に日本へ向けられた事案の数が、同じ系列の期間の中央値以上か。"""
    切替 = 読む()["期間"]["測定切替"]
    月計: Counter[int] = Counter()
    for x in 資.事案:
        if x.対象国 == "jpn" and x.確度 != "要確認" and x.月:
            月計[x.年 * 12 + x.月] += x.件数

    def 年計(d: date) -> int:
        m = d.year * 12 + d.month
        return sum(月計[k] for k in range(m - 12, m))

    同期 = {後: [年計(a.日付) for a in 資.試行 if (a.日付.year >= 切替) == 後] for 後 in (False, True)}
    中央 = {後: float(np.median(v)) for 後, v in 同期.items()}
    return lambda a: 年計(a.日付) >= 中央[a.日付.year >= 切替]


def 規則表(資: 資料集) -> dict[str, Callable[[試行], bool]]:
    """規則の名と、成立を予測する条件。"""
    return {
        "番人": lambda a: not a.同意要,
        "条文に触れない": lambda a: a.経路 != "条文改正",
        "外圧": _直前圧力(資),
        "指導者": lambda a: a.改憲派首相,
        "政党": lambda a: a.政権 == "自民",
    }


def 評価(名: str, 予測: np.ndarray, 成立: np.ndarray) -> 規則成績:
    """均衡正解率と、予測と結果が無関係なときの片側の正確確率。"""
    a, b = int((予測 & 成立).sum()), int((予測 & ~成立).sum())
    c, d = int((~予測 & 成立).sum()), int((~予測 & ~成立).sum())
    率 = (a / (a + c) + d / (b + d)) / 2
    p = float(hypergeom.sf(a - 1, len(成立), a + c, a + b))
    return 規則成績(名, a + d, len(成立), 率, p, ((a, b), (c, d)))


def 比較(資: 資料集) -> list[規則成績]:
    成立 = np.array([a.成立 for a in 資.試行])
    return [評価(名, np.array([条件(a) for a in 資.試行]), 成立) for 名, 条件 in 規則表(資).items()]


def 内訳(資: 資料集, 列: str) -> list[tuple[str, int, int]]:
    """列の値ごとの成立数と試行数。"""
    全 = Counter(str(getattr(a, 列)) for a in 資.試行)
    成 = Counter(str(getattr(a, 列)) for a in 資.試行 if a.成立)
    return sorted(((k, 成[k], n) for k, n in 全.items()), key=lambda r: (-r[2], r[0]))
