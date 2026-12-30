"""観測を三つの入力変数に変える。脅威の知覚 z1、同盟国への信頼 z2、規範の浸食 z3。いずれも0から1。

指標は学位論文2.2節の一覧に従い、一つの変数の中では等しい割合で足す。
    z1  主敵の軍事支出が二国の合計に占める割合（平年からの偏差）、その年の最高の敵対水準、中国への親近感（日本）、米韓演習（北朝鮮）
    z2  保証国との演習の回数と、兵器輸入に占める割合（いずれも平年からの偏差）
    z3  規範の守り手の段階、外された制限の数、域外での武力行使を含む約束の数。世論の反対が深さを抑える
国に当てはまらない変数は nan のまま渡し、値を作らない。
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, replace

import numpy as np

from .設定 import 読む
from .資料 import 資料集


@dataclass(frozen=True)
class 入力集:
    年: np.ndarray
    z: np.ndarray            # 年×国×3
    平年: np.ndarray         # 国×3、基準期間の中央値
    指標: dict[str, np.ndarray]


def 平年と幅(系列: np.ndarray, 基準: np.ndarray) -> tuple[float, float]:
    """基準期間の中央値と、四分位範囲の半分。四分位が重なる系列では標準偏差を使う。"""
    x = [float(v) for v in 系列[基準] if np.isfinite(v)]
    if len(x) < 読む()["測定"]["最低観測数"]:
        return np.nan, np.nan
    下, 中, 上 = statistics.quantiles(x)
    return 中, (上 - 下) / 2 or statistics.pstdev(x)


def 偏差(系列: np.ndarray, 基準: np.ndarray) -> np.ndarray:
    """平年を 1/2、平年から幅一つ分の上下を 1 と 0 とする尺度。動かない系列は 1/2 に置く。"""
    中, 幅 = 平年と幅(系列, 基準)
    if np.isnan(中):
        return np.full_like(系列, np.nan)
    if 幅 == 0:
        return np.where(np.isfinite(系列), 1 / 2, np.nan)
    return (1 + np.clip((系列 - 中) / 幅, -1, 1)) / 2


def 据置(系列: np.ndarray, 年数: int) -> np.ndarray:
    """資料の末尾が欠けている列に、最後の観測値を年数の分だけ置く。途中の欠けは埋めない。"""
    出 = 系列.copy()
    for i in range(出.shape[1]):
        有 = np.flatnonzero(np.isfinite(出[:, i]))
        if len(有):
            出[有[-1] + 1:有[-1] + 1 + 年数, i] = 出[有[-1], i]
    return 出


def 等分(*面: np.ndarray) -> np.ndarray:
    """観測のある指標だけで平均を取る。すべて欠けていれば nan。"""
    積 = np.stack(面)
    有 = np.isfinite(積)
    return np.divide(np.where(有, 積, 0).sum(axis=0), 有.sum(axis=0), out=np.full(積.shape[1:], np.nan), where=有.any(axis=0))


def 二段で数える(資: 資料集) -> 資料集:
    """制限の解除を二段で数えた資料。留保つきで外れたら一部、留保も外れたら残り。日本だけに当たる。"""
    設 = 読む()["二段の数え方"]
    日, 数, 反 = 資.列("jpn"), 資.解除数.copy(), 資.反対.copy()
    数[:, 日] = sum(設["留保つき"] * (資.年 >= (外 or 資.年[0])) + (1 - 設["留保つき"]) * (資.年 >= (留 or np.inf)) for 外, 留 in 資.解除の段)
    反[資.年 == 設["反対の年"], 日] = 設["反対"]
    return replace(資, 解除数=数, 反対=反)


def 入力(資: 資料集) -> 入力集:
    設 = 読む()["測定"]
    基準 = 資.年 <= 設["基準期間の終わり"]
    形 = 資.敵対.shape
    列ごと = lambda 面: np.column_stack([偏差(面[:, i], 基準) for i in range(形[1])])
    敵 = np.array([資.国.index(c) for c in 資.主敵])

    支出, 輸入 = (据置(面, 設["据置の年数"]) for 面 in (資.軍事支出, 資.兵器輸入))
    相手 = 支出[:, 敵]
    指 = {
        "軍事支出の割合": 列ごと(相手 / (相手 + 支出)),
        "敵対水準": 資.敵対 / 設["敵対水準の最高"],
        "親近感": 1 - 資.親近感 / 100,
        "敵対演習": 列ごと(資.敵対演習),
        "保証国との演習": 列ごと(資.演習),
        "兵器輸入": 列ごと(輸入),
        "守り手": 1 - 資.守り手 / 設["守り手の段階の最高"],
        "制限の解除": 資.解除数 / 設["制限の総数"],
        "域外の約束": 資.域外約束 / (形[1] - 1),
    }
    z1 = 等分(指["軍事支出の割合"], 指["敵対水準"], 指["親近感"], 指["敵対演習"])
    z2 = np.where([t != "なし" for t in 資.保証型], 等分(指["保証国との演習"], 指["兵器輸入"]), np.nan)
    抑制 = 1 - 設["反対の上限"] * np.nan_to_num(資.反対 / 100)
    z3 = 等分(指["守り手"], 指["制限の解除"], 指["域外の約束"]) * 抑制
    z = np.stack([z1, z2, z3], axis=-1)
    有 = np.isfinite(z[基準]).any(axis=0)
    平年 = np.full(z.shape[1:], np.nan)
    平年[有] = np.nanmedian(z[基準][:, 有], axis=0)
    return 入力集(資.年, z, 平年, 指)
