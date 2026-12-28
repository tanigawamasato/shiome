"""十の国の行動を一つの緊張 τ にまとめ、三つの局面の確率へ渡す（論文1.3節、付録Б）。

τ = Φ( b·(物質の跡の平均) + b·(知覚の圧) − b )。b は、物質と知覚の二つの回路が同じ重さを持ち、
すべての入力が中央にあるとき τ が 1/2 になるという二つの条件から決まる。残る自由は傾きだけである。
"""
from __future__ import annotations

from functools import cache

import numpy as np
from scipy.special import expit

from .設定 import 読む

局面名 = ("安定した均衡", "冷たい対立", "連鎖的不安定化")


def 知覚(z: np.ndarray) -> np.ndarray:
    """脅威、不信、浸食の等分。当てはまらない入力は除き、残りで分ける。…×国。"""
    向 = np.stack([z[..., 0], 1 - z[..., 1], z[..., 2]], axis=-1)
    有 = np.isfinite(向)
    return np.where(有, 向, 0).sum(axis=-1) / 有.sum(axis=-1)


def 記憶(跡: np.ndarray, 行動: np.ndarray) -> np.ndarray:
    """三つの成分の跡。強まるときと弱まるときで忘れる速さが違う。"""
    λ = np.array(読む()["記憶"]["忘却"])
    残 = np.where(行動 >= 跡, λ[:, 0], λ[:, 1])
    return 残 * 跡 + (1 - 残) * 行動


def 緊張(跡: np.ndarray, 圧: np.ndarray) -> np.ndarray:
    傾 = 読む()["統合"]["傾き"]
    return expit(傾 / 2 * (跡.mean(axis=-1) + 圧 - 1))


def 移行(τ: np.ndarray) -> np.ndarray:
    """…×局面×局面。隣の局面へは移りやすく、一つ飛びには移りにくい。"""
    設 = 読む()["局面"]
    return _移行(np.asarray(τ, dtype=float), 設["遠さの減衰"], 設["下限"])


def _移行(τ: np.ndarray, 減衰: float, 下限: float) -> np.ndarray:
    引力 = np.stack([1 - τ, 1 - np.abs(2 * τ - 1), τ], axis=-1) + 下限
    番 = np.arange(len(局面名))
    P = 引力[..., None, :] * 減衰 ** np.abs(番[:, None] - 番)
    return P / P.sum(axis=-1, keepdims=True)


def 境界() -> tuple[float, float]:
    """定常分布で最も多い局面が入れ替わる τ。行列から導かれ、割り当てた値ではない。"""
    設 = 読む()["局面"]
    return _境界(設["遠さの減衰"], 設["下限"], 設["境界の格子"], 設["定常の段数"])


@cache
def _境界(減衰: float, 下限: float, 格子: int, 段数: int) -> tuple[float, float]:
    τ = np.linspace(0, 1, 格子)
    π = np.linalg.matrix_power(_移行(τ, 減衰, 下限), 段数)[:, 0]
    return tuple(float((τ[k] + τ[k + 1]) / 2) for k in np.flatnonzero(np.diff(π.argmax(axis=-1))))
