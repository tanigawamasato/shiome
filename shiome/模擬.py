"""十か国を一年ずつ動かす。論文1.3節の順序をそのまま踏む。

    入力 z → 各国の判断（制御）→ 緊張 τ と局面（統合）→ 影響の行列を通じて翌年の入力へ
他国の行動は、その国の平年の行動からのずれだけが伝わる。どの国も平年どおりなら、誰の入力も動かない。
脅威へは行動の三成分（既定は等分）が、信頼へは最も重い源の言説が伝わる。観測のある年は、模型の値と観測を混ぜる。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import 影響, 制御, 統合
from .測定 import 入力, 入力集
from .設定 import 読む
from .資料 import 資料集


@dataclass(frozen=True)
class 母数:
    """動きの強さ。どれも一つの値か、走行ごとの列。"""
    脅威の戻り: np.ndarray
    信頼の戻り: np.ndarray
    伝達: np.ndarray

    @classmethod
    def 既定(cls) -> 母数:
        設 = 読む()["動き"]
        return cls(*(np.array([設[k]]) for k in ("脅威の戻り", "信頼の戻り", "伝達")))

    def 倍(self, 脅威, 信頼, 伝達) -> 母数:
        return 母数(np.clip(self.脅威の戻り * 脅威, 0, 1), np.clip(self.信頼の戻り * 信頼, 0, 1), self.伝達 * 伝達)

    def 並べる(self, 数: int) -> 母数:
        """組ごとに同じ値を数だけ続ける。"""
        return 母数(*(np.repeat(x, 数) for x in (self.脅威の戻り, self.信頼の戻り, self.伝達)))


@dataclass(frozen=True)
class 条件:
    """観測の終わった翌年からの外からの設定。年ごとの倍率は平年の値に掛かる。"""
    脅威: np.ndarray            # 走行×年数
    保証: np.ndarray            # 走行×年数
    改正の年: int | None = None  # 何年目か。None は改正なし
    浸食: float | None = None    # その年からの日本の浸食。None は設定の「改正後の浸食」
    不安: np.ndarray | None = None   # 走行×国。条文が変わったこと自体を受けて、平年の脅威の知覚が増す割合

    @classmethod
    def 一定(cls, 年数: int, 脅威=1.0, 保証=1.0, 改正の年: int | None = None) -> 条件:
        列 = lambda x: np.broadcast_to(np.atleast_1d(np.asarray(x, dtype=float))[:, None], (np.size(x), 年数))
        return cls(列(脅威), 列(保証), 改正の年)


@dataclass(frozen=True)
class 経路:
    年: np.ndarray
    緊張: np.ndarray        # 走行×年
    局面: np.ndarray        # 走行×年×3
    入力: np.ndarray        # 走行×年×国×3
    行動: np.ndarray        # 走行×年×国×3

    @property
    def 優勢(self) -> np.ndarray:
        return self.局面.argmax(axis=-1)


@dataclass(frozen=True)
class 状態:
    """ある年を終えた複合体。次の一年はここから始まる。"""
    z: np.ndarray           # 走行×国×3
    跡: np.ndarray          # 走行×3
    局面: np.ndarray        # 走行×3


@dataclass(frozen=True)
class 模型:
    資: 資料集
    入: 入力集
    W: np.ndarray           # 年×源×先
    平年行動: np.ndarray     # 国×3
    成分: np.ndarray         # 3、他国の脅威の知覚へ伝わる行動の割合

    @classmethod
    def 作る(cls, 資: 資料集, 成分: tuple[float, ...] | None = None) -> 模型:
        入 = 入力(資)
        分 = np.array(読む()["動き"]["伝わる成分"] if 成分 is None else 成分, dtype=float)
        return cls(資, 入, 影響.行列(資), 制御.判断(入.平年), 分 / 分.sum())

    def _一年(self, z: np.ndarray, 跡: np.ndarray | None, π: np.ndarray, W: np.ndarray) -> tuple:
        """入力から行動、緊張、局面まで。"""
        行 = 制御.判断(z)
        w = 影響.重要度(W)
        集 = np.einsum("n,rnk->rk", w, 行)
        跡 = 集 if 跡 is None else 統合.記憶(跡, 集)
        τ = 統合.緊張(跡, 統合.知覚(z) @ w)
        return 行, 跡, τ, np.einsum("ri,rij->rj", π, 統合.移行(τ))

    def _翌年(self, z: np.ndarray, 行: np.ndarray, W: np.ndarray, 平: np.ndarray, 母: 母数) -> np.ndarray:
        """他国の行動のずれが伝わり、脅威と信頼は平年へ少し戻る。浸食は自分からは動かない。"""
        ずれ = 行 - self.平年行動
        次 = z.copy()
        次[..., 0] += 母.伝達[:, None] * 脅威の信号(W, ずれ, self.成分) - 母.脅威の戻り[:, None] * (z[..., 0] - 平[..., 0])
        次[..., 1] += 母.信頼の戻り[:, None] * (平[..., 1] - z[..., 1]) - 母.伝達[:, None] * 信頼の信号(W, ずれ)
        return np.clip(次, 0, 1)

    def 回顧(self, 母: 母数, 締切: int | None = None, 観測: np.ndarray | None = None) -> tuple[経路, 状態]:
        """観測期間を通す。締切より後の年の観測は渡さない。返す状態は、最後の年の翌年の入力を持つ。"""
        設 = 読む()
        観 = self.入.z if 観測 is None else 観測
        重 = np.array([設["動き"]["観測の重み"]] * 2 + [1.0])       # 浸食は日付のある決定なので観測をそのまま使う
        走 = len(母.伝達)
        z = np.broadcast_to(np.where(np.isfinite(観[0]), 観[0], self.入.平年), (走, *観.shape[1:])).copy()
        跡, π = None, np.broadcast_to(設["局面"]["初期分布"], (走, len(統合.局面名)))
        記 = []
        for t, 年 in enumerate(self.資.年):
            if t and (締切 is None or 年 <= 締切):
                z = np.where(np.isfinite(観[t]), (1 - 重) * z + 重 * np.nan_to_num(観[t]), z)
            行, 跡, τ, π = self._一年(z, 跡, π, self.W[t])
            記.append((τ, π, z, 行))
            z = self._翌年(z, 行, self.W[t], self.入.平年, 母)
        return 経路(self.資.年, *(np.stack(列, axis=1) for 列 in zip(*記))), 状態(z, 跡, π)

    def 実験(self, 始: 状態, 条: 条件, 母: 母数) -> 経路:
        """始の状態から、条件の年数だけ先へ進む。影響の行列は最後の観測年のものを使う。"""
        設 = 読む()["実験"]
        走, 年数 = max(len(母.伝達), len(条.脅威)), 条.脅威.shape[1]
        広 = lambda a: np.broadcast_to(a, (走, *a.shape[1:]))
        z, 跡, π, W, 日 = 広(始.z).copy(), 広(始.跡), 広(始.局面), self.W[-1], self.資.列("jpn")
        記 = []
        for k in range(年数):
            if 条.改正の年 is not None and k + 1 >= 条.改正の年:
                z[:, 日, 2] = 設["改正後の浸食"] if 条.浸食 is None else 条.浸食
            行, 跡, τ, π = self._一年(z, 跡, π, W)
            記.append((τ, π, z, 行))
            増 = 1 + 条.不安 if 条.不安 is not None and k + 2 >= 条.改正の年 else 1.0      # この年の環境は翌年の入力に現れる
            平 = np.stack([np.clip(self.入.平年[:, 0] * 条.脅威[:, k, None] * 増, 0, 1), np.clip(self.入.平年[:, 1] * 条.保証[:, k, None], 0, 1)], axis=-1)
            z = self._翌年(z, 行, W, 平, 母)
        return 経路(self.資.年[-1] + 1 + np.arange(年数), *(np.stack(列, axis=1) for 列 in zip(*記)))


def 脅威の信号(W: np.ndarray, ずれ: np.ndarray, 成分: np.ndarray) -> np.ndarray:
    """各国が受け取る、他国の行動のずれの重み付きの和。…×国。"""
    return (ずれ @ 成分) @ W


def 信頼の信号(W: np.ndarray, ずれ: np.ndarray) -> np.ndarray:
    """最も重い源の言説のずれ。"""
    return ずれ[..., W.argmax(axis=0), 1]
