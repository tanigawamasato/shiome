"""日本の措置の前後で、周囲の行動が変わったか（月次）。

帰無分布は、措置の日取りを間隔ごと時間軸上でずらして作る。月次系列の自己相関と
措置の固まり方は保たれるので、単純な並べ替えのように有意さを水増ししない。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .設定 import 読む
from .資料 import 資料集


@dataclass(frozen=True)
class 応答結果:
    系列: str
    窓: int
    措置数: int
    前: float
    後: float
    差: float
    下: float
    上: float
    p値: float


def _月(年: int, 月: int) -> int:
    return 年 * 12 + 月 - 1


def _差(y: np.ndarray, 位置: np.ndarray, 窓: int) -> tuple[float, float]:
    """措置の月を除く、直前と直後の窓の平均。欠測は飛ばす。"""
    前 = np.stack([y[(位置 - k) % len(y)] for k in range(1, 窓 + 1)])
    後 = np.stack([y[(位置 + k) % len(y)] for k in range(1, 窓 + 1)])
    return float(np.nanmean(前)), float(np.nanmean(後))


def 検定(名: str, y: np.ndarray, 位置: np.ndarray, 窓: int) -> 応答結果:
    内 = 位置[(位置 >= 窓) & (位置 + 窓 < len(y))]
    前, 後 = _差(y, 内, 窓)
    帰無 = np.array([np.subtract(*reversed(_差(y, (内 + s) % len(y), 窓))) for s in range(1, len(y))])
    差 = 後 - 前
    下, 上 = np.quantile(帰無, 読む()["表示"]["区間"])
    p = (1 + (np.abs(帰無) >= abs(差)).sum()) / (1 + len(帰無))
    return 応答結果(名, 窓, len(内), 前, 後, 差, float(下), float(上), float(p))


def 事案系列(資: 資料集, 行為国: set[str], 始: int, 終: int) -> np.ndarray:
    y = np.zeros(_月(終, 12) - _月(始, 1) + 1)
    for x in 資.事案:
        if x.対象国 == "jpn" and x.行為国 in 行為国 and x.月 and 始 <= x.年 <= 終:
            y[_月(x.年, x.月) - _月(始, 1)] += x.件数
    return y


def 措置位置(資: 資料集, 始年: int, 始月: int, 長: int) -> np.ndarray:
    """成立した措置のあった月。同じ月の複数件は一度だけ数える。"""
    m = {_月(a.日付.year, a.日付.month) - _月(始年, 始月) for a in 資.試行 if a.成立}
    return np.array(sorted(k for k in m if 0 <= k < 長))


def 全検定(資: 資料集) -> list[応答結果]:
    期 = 読む()["期間"]
    始, 終 = 期["開始"], 期["測定切替"] - 1
    系列 = {
        "中国から日本への事案（MID 5.01）": (事案系列(資, {"chn"}, 始, 終), 始, 1),
        "中国・北朝鮮・韓国から日本への事案（MID 5.01）": (事案系列(資, {"chn", "prk", "kor"}, 始, 終), 始, 1),
    }
    鍵 = sorted(資.公船)
    if [_月(*k) for k in 鍵] != list(range(_月(*鍵[0]), _月(*鍵[-1]) + 1)):
        raise ValueError("公船の月次系列に抜けがある")
    系列["尖閣の接続水域に公船がいた日数（海上保安庁）"] = (np.array([資.公船[k][0] for k in 鍵]), *鍵[0])
    系列["尖閣の領海に公船が侵入した日数（海上保安庁）"] = (np.array([資.公船[k][1] for k in 鍵]), *鍵[0])
    出 = []
    for 名, (y, 年, 月) in 系列.items():
        if "接続水域" in 名:
            日 = np.arange(len(y))
            有 = np.isfinite(y)
            y = y - np.polyval(np.polyfit(日[有], y[有], 1), 日)      # 右肩上がりの傾向を除く
            名 += "、傾向除去"
        出 += [検定(名, y, 措置位置(資, 年, 月, len(y)), 窓) for 窓 in 読む()["応答"]["窓"]]
    return 出
