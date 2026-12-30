"""論文2.3節の計算。過去での検査、条件の地図、三つの場面、経路への依存、感度。

比べるのは常に条件の差であり、緊張の絶対値ではない。年数は1年から10年まで、一年ごとに出す。
"""
from __future__ import annotations

from dataclasses import replace
from itertools import product

import numpy as np
from scipy.stats import spearmanr

from . import 制御, 統合
from .模擬 import 条件, 母数, 模型, 状態
from .設定 import 差し替え, 読む
from .資料 import 資料集

成分 = ("軍事支出", "言説", "制度")


def 区間(x: np.ndarray, axis: int = 0) -> tuple[np.ndarray, np.ndarray]:
    return tuple(np.quantile(x, 読む()["表示"]["区間"], axis=axis))


# ── 過去での検査 ──────────────────────────────────────────

def 国ごとの一致(模: 模型, 母: 母数) -> list[list]:
    """行動の強さ（三成分の長さ）と敵対水準の順位相関。

    敵対水準は脅威の知覚にも入るので、同じ年どうしの相関は整合を示すだけである。
    そこで、その年の観測をまだ受け取っていない段階の行動との相関と、前年の敵対水準との相関を並べる。
    """
    敵, 年 = 模.資.敵対, 模.資.年
    動 = 模.回顧(母)[0].行動[0]
    強 = np.linalg.norm(動, axis=-1)
    先 = np.array([np.linalg.norm(模.回顧(母, 締切=int(年[t - 1]))[0].行動[0, t], axis=-1) for t in range(1, len(年))])

    def 相関(x: np.ndarray, y: np.ndarray) -> float:
        有 = np.isfinite(x) & np.isfinite(y)
        return float(spearmanr(x[有], y[有])[0])

    出 = [[国, 相関(強[:, i], 敵[:, i]), 相関(先[:, i], 敵[1:, i]), 相関(敵[:-1, i], 敵[1:, i]),
          *(相関(動[:, i, k], 敵[:, i]) for k in range(len(成分))), int(np.isfinite(敵[:, i]).sum())] for i, 国 in enumerate(模.資.国)]
    平 = lambda x: x.ravel()
    全 = ["全体", 相関(平(強), 平(敵)), 相関(平(先), 平(敵[1:])), 相関(平(敵[:-1]), 平(敵[1:])),
          *(相関(平(動[..., k]), 平(敵)) for k in range(len(成分))), int(np.isfinite(敵).sum())]
    差 = ["全体（一年差）", 相関(平(np.diff(強, axis=0)), 平(np.diff(敵, axis=0))), *[float("nan")] * (2 + len(成分)), int(np.isfinite(np.diff(敵, axis=0)).sum())]
    return 出 + [全, 差]


def 盲検(模: 模型, 母: 母数) -> list[list]:
    """基準期間の後の観測を渡さずに走らせ、最後の値が続くとした場合と比べる。"""
    終 = 読む()["測定"]["基準期間の終わり"]
    全, 盲 = 模.回顧(母)[0].緊張[0], 模.回顧(母, 締切=終)[0].緊張[0]
    後 = 模.資.年 > 終
    止 = 全[模.資.年 == 終][0]
    return [["模型", float(np.sqrt(np.mean((盲[後] - 全[後]) ** 2)))], ["最後の値が続く", float(np.sqrt(np.mean((止 - 全[後]) ** 2)))]]


def 入替検査(模: 模型, 母: 母数, rng: np.random.Generator) -> np.ndarray:
    """年の順序を混ぜた観測で走らせ、正しい順序の緊張との相関を集める。順序に意味がなければ相関は高いままになる。"""
    正 = 模.回顧(母)[0].緊張[0]
    観 = 模.入.z
    return np.array([np.corrcoef(正, 模.回顧(母, 観測=観[rng.permutation(len(観))])[0].緊張[0])[0, 1] for _ in range(読む()["反復"]["入替"])])


# ── 条件の地図 ────────────────────────────────────────────

def 軸() -> tuple[np.ndarray, np.ndarray]:
    設 = 読む()["実験"]
    return tuple(np.linspace(*設[k], 設["格子"]) for k in ("脅威の幅", "保証の幅"))


def _格子(脅: np.ndarray, 保: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return tuple(x.ravel() for x in np.meshgrid(脅, 保, indexing="ij"))


def 地図(模: 模型, 始: 状態, 母: 母数, 改正: bool, 年数: int | None = None) -> np.ndarray:
    """脅威×保証×年の緊張。母は一組。"""
    設 = 読む()["実験"]
    脅, 保 = 軸()
    条 = 条件.一定(年数 or 設["最長年数"], *_格子(脅, 保), 設["改正の年"] if 改正 else None)
    return 模.実験(始, 条, 母).緊張.reshape(len(脅), len(保), -1)


def 境界の脅威(脅: np.ndarray, 列: np.ndarray) -> float:
    """緊張が第3局面の境界を越える脅威の倍率（線形補間）。範囲の中で越えなければ nan。"""
    界 = 統合.境界()[1]
    上 = np.flatnonzero((列[:-1] < 界) & (列[1:] >= 界))
    return float(np.interp(界, 列[上[0]:上[0] + 2], 脅[上[0]:上[0] + 2])) if len(上) else float("nan")


def 勾配(模: 模型, 始: 状態, 母: 母数) -> tuple[float, float]:
    """倍率1の近くで、緊張が脅威と保証の倍率にどれだけ動くか（最長年数の後）。"""
    設 = 読む()["実験"]
    幅 = 設["微分の幅"]
    点 = np.array([[1 + 幅, 1], [1 - 幅, 1], [1, 1 + 幅], [1, 1 - 幅]])
    τ = 模.実験(始, 条件.一定(設["最長年数"], *点.T), 母).緊張[:, -1]
    return float((τ[0] - τ[1]) / (2 * 幅)), float((τ[2] - τ[3]) / (2 * 幅))


# ── 場面 ─────────────────────────────────────────────────

def 場面表() -> dict[str, tuple[float, float]]:
    """名前 → 脅威と保証の倍率。"""
    return {名: tuple(値) for 名, 値 in 読む()["場面"].items() if 名 != "由来"}


def 危機と回復(模: 模型, 始: 状態, 母: 母数) -> tuple[np.ndarray, np.ndarray]:
    """危機の年数だけ環境を悪くし、平年へ戻す。規範の浸食は改正後の高さに残す。対照は危機のない同じ年数。走行×年。"""
    設 = 読む()["実験"]
    n = 設["危機の年数"] + 設["危機の後の年数"]
    脅, 保 = (np.where(np.arange(n) < 設["危機の年数"], 倍, 1.0)[None] for 倍 in 設["危機の倍率"])
    return tuple(模.実験(始, 条, 母).緊張 for 条 in (条件(脅, 保, 設["改正の年"]), 条件.一定(n, 改正の年=設["改正の年"])))


def 不安の格子(模: 模型, 始: 状態, 母: 母数, 国々: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
    """条文が変わったこと自体に隣国が不安を覚えるとしたら。改正がないときとの緊張の差を、不安の強さごとに返す（最長年数の後）。母は一組。"""
    設 = 読む()["実験"]
    強 = np.linspace(0, 設["不安の上限"], 設["不安の格子"])
    不安 = 強[:, None] * np.isin(模.資.国, 国々)
    条 = 条件.一定(設["最長年数"], np.ones(len(強)), np.ones(len(強)), 設["改正の年"])
    τ = 模.実験(始, replace(条, 不安=不安), 母).緊張[:, -1]
    return 強, τ - 模.実験(始, 条件.一定(設["最長年数"]), 母).緊張[0, -1]


def 同じ重さ(模: 模型, 始: 状態, 母: 母数) -> tuple[float, float]:
    """改正と同じだけ緊張を高める、脅威の増し分と保証の弱まり。"""
    設 = 読む()["実験"]
    的 = 模.実験(始, 条件.一定(設["最長年数"], 改正の年=設["改正の年"]), 母).緊張[0, -1]
    脅 = np.linspace(1, 設["脅威の幅"][1], 設["不安の格子"])
    保 = np.linspace(1, 設["保証の幅"][0], 設["不安の格子"])
    端 = lambda a, b: 模.実験(始, 条件.一定(設["最長年数"], a, b), 母).緊張[:, -1]
    return float(np.interp(的, 端(脅, np.ones_like(脅)), 脅)) - 1, 1 - float(np.interp(的, 端(np.ones_like(保), 保), 保))


def 往復(模: 模型, 始: 状態, 母: 母数) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """弱い保証のもとで脅威を一段ずつ上げ、同じ段で下げる。各段の終わりの緊張（上り、下り）。"""
    設 = 読む()["実験"]
    脅, _ = 軸()
    段 = np.concatenate([脅, 脅[::-1]])
    列 = np.repeat(段, 設["最長年数"])[None]
    τ = 模.実験(始, 条件(列, np.full_like(列, 設["往復の保証"])), 母).緊張[0, 設["最長年数"] - 1::設["最長年数"]]
    return 脅, τ[:len(脅)], τ[len(脅):][::-1]


# ── 感度 ─────────────────────────────────────────────────

def 改正の差(模: 模型, 母: 母数, 倍率: tuple[float, float] = (1.0, 1.0)) -> np.ndarray:
    """改正ありと改正なしの緊張の差。組×年。"""
    設 = 読む()["実験"]
    _, 始 = 模.回顧(母)
    有, 無 = (模.実験(始, 条件.一定(設["最長年数"], *倍率, 年), 母).緊張 for 年 in (設["改正の年"], None))
    return 有 - 無


def 組合せ(模: 模型, 母: 母数) -> list[list]:
    """動きの三つの値をそれぞれ下、中、上に動かした27組での、改正の差。"""
    下, 上 = 読む()["実験"]["戻りの幅"]
    return [[*倍, float(改正の差(模, 母.倍(*倍))[0, -1])] for 倍 in product((下, 1.0, 上), repeat=3)]


def 図の要約(模: 模型, 母: 母数) -> list[float]:
    """地図を一行にする。脅威と保証に沿った緊張の幅、改正の差（平均、最小、最大）、二つの勾配、平年の保証での境界（維持、改正）。"""
    _, 始 = 模.回顧(母)
    維, 改 = (地図(模, 始, 母, 改正)[..., -1] for 改正 in (False, True))
    脅, 保 = 軸()
    中 = len(保) // 2
    差 = 改 - 維
    return [float(np.ptp(維, axis=0).mean()), float(np.ptp(維, axis=1).mean()), float(差.mean()), float(差.min()), float(差.max()),
            *勾配(模, 始, 母), 境界の脅威(脅, 維[:, 中]), 境界の脅威(脅, 改[:, 中])]


def 設定の感度(資: 資料集, 母: 母数) -> list[list]:
    """資料から決まらない設定を一つずつ替え、地図の要約がどう変わるか。動きの三つの値は推定のまま置く。"""
    出 = []
    for 節, 名, 値 in 読む()["感度"]["表"]:
        with 差し替え(節, 名, 値):
            出.append([f"{節}・{名}", str(値), 統合.境界()[1], *図の要約(模型.作る(資), 母)])
    return 出


def 保証のない国の検査(模: 模型, 母: 母数, 値: float) -> 模型:
    """版0.9.0 と同じく、保証国を持たない中国と米国にも信頼の値を置いた模型。地図の形がここから生じたかを調べる。"""
    z, 平 = 模.入.z.copy(), 模.入.平年.copy()
    無 = np.array([t == "なし" for t in 模.資.保証型])
    z[:, 無, 1], 平[無, 1] = 値, 値
    return replace(模, 入=replace(模.入, z=z, 平年=平), 平年行動=制御.判断(平))
