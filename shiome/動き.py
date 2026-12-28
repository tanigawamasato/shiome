"""動きの三つの値（脅威の戻り、信頼の戻り、伝達）を観測から推定する。

模型の式をそのまま観測の一年差に当てる。
    脅威(t+1) − 平年 = (1 − 戻り)·(脅威(t) − 平年) + 伝達·脅威の信号(t)
    信頼(t+1) − 平年 = (1 − 戻り)·(信頼(t) − 平年) − 伝達·信頼の信号(t)
伝達は論文と同じく二つの式に共通とし、二つの式は誤差の分散で重みづける。年を単位に重みを引き直して不確かさを出す。
"""
from __future__ import annotations

import numpy as np

from . import 制御
from .模擬 import 母数, 模型, 信頼の信号, 脅威の信号


def _行(模: 模型) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """説明変数（年の行×3）、目的変数、年の番号、式の番号。"""
    観, 平 = 模.入.z, 模.入.平年
    ずれ = 制御.判断(np.where(np.isfinite(観), 観, 平)) - 模.平年行動
    X, y, 年, 式 = [], [], [], []
    for t in range(len(観) - 1):
        信号 = (脅威の信号(模.W[t], ずれ[t], 模.成分), -信頼の信号(模.W[t], ずれ[t]))
        for k, s in enumerate(信号):
            今, 次 = 観[t, :, k] - 平[:, k], 観[t + 1, :, k] - 平[:, k]
            有 = np.isfinite(今 + 次)
            行 = np.zeros((有.sum(), 3))
            行[:, k], 行[:, 2] = 今[有], s[有]
            X.append(行), y.append(次[有]), 年.append(np.full(有.sum(), t)), 式.append(np.full(有.sum(), k))
    return np.vstack(X), np.concatenate(y), np.concatenate(年), np.concatenate(式)


def _解く(X: np.ndarray, y: np.ndarray, w: np.ndarray, 式: np.ndarray) -> np.ndarray:
    for _ in range(2):        # 一度目は等しい重み、二度目は式ごとの誤差の分散で割る
        β = np.linalg.solve((X * w[:, None]).T @ X, (X * w[:, None]).T @ y)
        残 = y - X @ β
        w = w / np.array([np.average(残[式 == k] ** 2, weights=w[式 == k]) for k in (0, 1)])[式]
    return β


def 推定(模: 模型, 数: int, rng: np.random.Generator) -> tuple[母数, 母数]:
    """点推定と、年を再標本した組。戻りは0と1の間、伝達は0以上に収める。"""
    X, y, 年, 式 = _行(模)
    点 = _解く(X, y, np.ones(len(y)), 式)
    群 = np.array([_解く(X, y, rng.exponential(size=年.max() + 1)[年], 式) for _ in range(数)])
    直 = lambda β: 母数(np.clip(1 - β[..., 0], 0, 1), np.clip(1 - β[..., 1], 0, 1), np.maximum(β[..., 2], 0))
    return 直(点[None]), 直(群)
