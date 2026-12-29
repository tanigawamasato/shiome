"""符号化の一致度。"""
from __future__ import annotations

from itertools import combinations

import numpy as np


def 重み付き一致度(甲: np.ndarray, 乙: np.ndarray, 段数: int, 重みあり: bool = True) -> float:
    """二次重みの Cohen のκ。重みなしなら、一段の違いも三段の違いも同じ不一致とみる。"""
    観 = np.zeros((段数, 段数))
    np.add.at(観, (甲, 乙), 1)
    観 /= 観.sum()
    期 = np.outer(観.sum(axis=1), 観.sum(axis=0))
    k = np.arange(段数)
    重 = (k[:, None] - k[None, :]) ** 2 if 重みあり else k[:, None] != k[None, :]
    return float(1 - (重 * 観).sum() / (重 * 期).sum())


def 多者一致度(表: np.ndarray, 段数: int) -> float:
    """Fleiss のκ。行は記録、列は符号化者。"""
    数 = (表[:, :, None] == np.arange(段数)).sum(axis=1)
    人 = 表.shape[1]
    観 = ((数 * (数 - 1)).sum(axis=1) / (人 * (人 - 1))).mean()
    期 = ((数.sum(axis=0) / 数.sum()) ** 2).sum()
    return float((観 - 期) / (1 - 期))


def 照合(表: np.ndarray, 者: tuple[str, ...], 段数: int, 回数: int, rng: np.random.Generator, 区間) -> list[list]:
    """組ごとの一致数とκ、最後の行に全員の一致数と Fleiss のκ。区間は記録を引き直して求める。"""
    引 = [表[rng.integers(len(表), size=len(表))] for _ in range(回数)]
    幅 = lambda 計: [float(v) for v in 区間(np.array([計(t) for t in 引]))]

    行 = []
    for i, j in combinations(range(表.shape[1]), 2):
        計 = lambda t, i=i, j=j: 重み付き一致度(t[:, i], t[:, j], 段数, 重みあり=False)
        行.append([f"{者[i]}-{者[j]}", int((表[:, i] == 表[:, j]).sum()), len(表), 計(表), *幅(計), 重み付き一致度(表[:, i], 表[:, j], 段数)])
    計 = lambda t: 多者一致度(t, 段数)
    行.append(["全員", int((表 == 表[:, :1]).all(axis=1).sum()), len(表), 計(表), *幅(計), ""])
    return 行
