"""国から国への影響の行列。重み＝関係の段階×源の国力。どちらも表から決まり、人が割り当てる値はない。

段階は閉じた四段（接触なし、接触、領土係争、国家性の否認）で、主敵との組は一段上げる。
国力は CINC をその年の最大の国で割ったもので、小国の行動も見られているため下限を置く。
資料の終わった年は最後の値を使う。
"""
from __future__ import annotations

import numpy as np

from .設定 import 読む
from .資料 import 資料集


def 段階の重み(資: 資料集) -> np.ndarray:
    """源×先。"""
    最高 = 読む()["影響"]["最高段階"]
    段 = 資.関係.copy()
    for 先, 敵 in enumerate(資.主敵):
        段[資.列(敵), 先] += 1
    np.fill_diagonal(段, 0)
    return np.minimum(段, 最高) / 最高


def 国力の重み(資: 資料集) -> np.ndarray:
    """年×国。"""
    値 = 資.国力.copy()
    for t in range(1, len(値)):
        値[t] = np.where(np.isfinite(値[t]), 値[t], 値[t - 1])
    下 = 読む()["影響"]["国力の下限"]
    return 下 + (1 - 下) * 値 / 値.max(axis=1, keepdims=True)


def 行列(資: 資料集) -> np.ndarray:
    """年×源×先。"""
    return 国力の重み(資)[:, :, None] * 段階の重み(資)


def 重要度(W: np.ndarray) -> np.ndarray:
    """国の重要度＝出ていく重みの和を、全体で割ったもの。"""
    出 = W.sum(axis=-1)
    return 出 / 出.sum(axis=-1, keepdims=True)
