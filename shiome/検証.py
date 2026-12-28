"""符号化の一致度。"""
from __future__ import annotations

import numpy as np


def 重み付き一致度(甲: np.ndarray, 乙: np.ndarray, 段数: int) -> float:
    """二次重みの Cohen のκ。"""
    観 = np.zeros((段数, 段数))
    np.add.at(観, (甲, 乙), 1)
    観 /= 観.sum()
    期 = np.outer(観.sum(axis=1), 観.sum(axis=0))
    k = np.arange(段数)
    重 = (k[:, None] - k[None, :]) ** 2
    return float(1 - (重 * 観).sum() / (重 * 期).sum())
