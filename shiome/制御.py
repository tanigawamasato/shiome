"""一つの国の判断。三つの入力から、軍事支出・言説・制度の三つの増分を出すマムダニ型のファジィ推論。

27の規則は一つずつ割り当てず、三つの構成から生まれる。軍事支出は脅威と不信、言説は脅威と浸食、制度は三つすべて。
後件の段階は、構成に入る入力の段階の平均を丸めたもの（端数1/2は偶数へ）。集約は最小、合成は最大、値は重心。
"""
from __future__ import annotations

from functools import cache
from itertools import product

import numpy as np

from .設定 import 読む

段階 = (0, 1, 2)                                   # 低、中、高
構成 = {"軍事支出": (0, 1), "言説": (0, 2), "制度": (0, 1, 2)}   # 入力の番号。信頼は不信に裏返して使う


@cache
def _道具() -> tuple[np.ndarray, float, np.ndarray, np.ndarray, np.ndarray]:
    """格子、項の幅、出力の所属度、規則の前件、規則の後件。幅は隣り合う項が半分で重なる条件から決まる。"""
    格 = np.linspace(0, 1, 読む()["制御"]["格子"])
    幅 = 1 / 4 / np.sqrt(2 * np.log(2))
    前 = np.array(list(product(段階, repeat=3)))
    段 = 前.copy()
    段[:, 1] = 段階[-1] - 前[:, 1]
    後 = np.stack([np.round(段[:, list(入)].mean(axis=1)).astype(int) for 入 in 構成.values()], axis=1)
    return 格, 幅, 所属度(格, 幅), 前, 後


def 所属度(x: np.ndarray, 幅: float) -> np.ndarray:
    """中心が 0、1/2、1 のガウス型。最後の軸が項。"""
    return np.exp(-((np.asarray(x)[..., None] - np.array(段階) / 2) ** 2) / (2 * 幅**2))


def 判断(z: np.ndarray) -> np.ndarray:
    """…×3 の入力から …×3 の増分。当てはまらない入力（nan）は尺度の中央に置く。"""
    格, 幅, 出, 前, 後 = _道具()
    μ = 所属度(np.where(np.isfinite(z), z, 1 / 2), 幅)
    重 = np.minimum.reduce([μ[..., k, :][..., 前[:, k]] for k in range(前.shape[1])])
    結 = []
    for j in range(後.shape[1]):
        高 = np.stack([重[..., 後[:, j] == 段].max(axis=-1) for 段 in 段階], axis=-1)
        面 = np.minimum(高[..., None, :], 出).max(axis=-1)
        結.append((面 @ 格) / 面.sum(axis=-1))
    return np.stack(結, axis=-1)


def 規則表() -> tuple[np.ndarray, np.ndarray]:
    return _道具()[-2:]
