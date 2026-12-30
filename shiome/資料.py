"""資料表を読み、年と国をそろえた配列にする。"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

from .設定 import 根, 読む

置場 = 根 / "資料"


@dataclass(frozen=True)
class 事案:
    年: int
    月: int | None
    行為国: str
    対象国: str
    水準: int
    件数: int
    系列: str
    確度: str


@dataclass(frozen=True)
class 試行:
    番号: int
    日付: date
    名称: str
    領域: str
    経路: str
    番人: str
    同意要: bool
    首相: str
    改憲派首相: bool
    政権: str
    成立: bool
    確認: str


@dataclass(frozen=True)
class 資料集:
    国: tuple[str, ...]
    年: np.ndarray
    敵対: np.ndarray          # 年×国、欠測は nan
    敵対_広義: np.ndarray     # 確認の済まない事案も含む
    旧符号: np.ndarray        # 版0.9.0
    国力: np.ndarray
    駐留: np.ndarray
    関係: np.ndarray          # 源×先の段階
    主敵: tuple[str, ...]
    保証国: tuple[str, ...]
    保証型: tuple[str, ...]   # 条約、関係法、均衡（供給国を散らす）、なし（自国が保証の源）
    軍事支出: np.ndarray
    兵器輸入: np.ndarray      # 保証国（均衡の国では最大の供給国）の割合
    演習: np.ndarray          # 保証国との定例大演習の回数
    敵対演習: np.ndarray      # 主敵の側の演習の回数（北朝鮮だけ）
    親近感: np.ndarray        # 主敵に親しみを感じる人の割合（日本だけ）
    守り手: np.ndarray        # 武力行使の制限を守る仕組みの段階、0から3
    解除数: np.ndarray        # 閉じた一覧の五つの制限のうち外れたもの
    域外約束: np.ndarray      # 域外での武力行使を含む約束の相手の数
    反対: np.ndarray          # 直近の主要な措置に反対した人の割合
    解除の段: tuple[tuple[int | None, int | None], ...]   # 制限ごとに、外れた年と、留保も外れた年。空は観測の前、または留保が残る
    事案: tuple[事案, ...]
    試行: tuple[試行, ...]
    公船: dict[tuple[int, int], tuple[float, float]]            # 接続水域の日数、領海侵入の日数
    国会: dict[tuple[int, int], tuple[int, ...]]

    def 列(self, 国: str) -> int:
        return self.国.index(国)


def _表(名: str, 置場: Path) -> list[dict[str, str]]:
    with (置場 / 名).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _数(文: str) -> float:
    return float(文) if 文 else float("nan")


def 開く(置場: Path = 置場) -> 資料集:
    期間 = 読む()["期間"]
    国表 = _表("国.csv", 置場)
    国 = tuple(r["符号"] for r in 国表)
    年 = np.arange(期間["開始"], 期間["観測終了"] + 1)
    観測 = _表("観測.csv", 置場)

    def 面(指標: str) -> np.ndarray:
        値 = np.full((len(年), len(国)), np.nan)
        for r in 観測:
            t = int(r["年"]) - 期間["開始"]
            if r["指標"] == 指標 and 0 <= t < len(年):
                値[t, 国.index(r["国"])] = float(r["値"])
        return 値

    関係 = np.zeros((len(国), len(国)), dtype=int)
    for r in _表("関係.csv", 置場):
        関係[国.index(r["源"]), 国.index(r["先"])] = int(r["段階"])

    return 資料集(
        国=国, 年=年, 敵対=面("敵対水準"), 敵対_広義=面("敵対水準_広義"), 旧符号=面("旧符号"),
        国力=面("国力"), 駐留=面("米軍駐留"), 関係=関係,
        主敵=tuple(r["主敵"] for r in 国表), 保証国=tuple(r["保証国"] for r in 国表), 保証型=tuple(r["保証型"] for r in 国表),
        **{名: 面(名) for 名 in ("軍事支出", "兵器輸入", "演習", "敵対演習", "親近感", "守り手", "解除数", "域外約束", "反対")},
        解除の段=tuple((int(r["外れた年"]) if r["外れた年"] else None, int(r["留保が外れた年"]) if r["留保が外れた年"] else None) for r in _表("解除の段.csv", 置場)),
        事案=tuple(
            事案(int(r["年"]), int(r["月"]) if r["月"] else None, r["行為国"], r["対象国"], int(r["水準"]), int(r["件数"]), r["系列"], r["確度"])
            for r in _表("事案.csv", 置場)
        ),
        試行=tuple(
            試行(int(r["番号"]), date.fromisoformat(r["日付"]), r["名称"], r["領域"], r["経路"], r["番人"], r["同意要"] == "1",
                 r["首相"], r["改憲派首相"] == "1", r["政権"], r["結果"] == "成立", r["確認"])
            for r in _表("試行.csv", 置場)
        ),
        公船={(int(r["年"]), int(r["月"])): (_数(r["接続水域日数"]), _数(r["領海侵入日数"])) for r in _表("公船.csv", 置場)},
        国会={(int(r["年"]), int(r["月"])): tuple(int(r[k]) for k in 国会列) for r in _表("国会.csv", 置場)},
    )


国会列 = ("政府発言", "政府_継続", "政府_継続_広義", "政府_脅威", "政府_両方", "他発言", "他_継続")
