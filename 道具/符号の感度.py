"""誰の符号を採るかで結論が変わるかを見る。三者の列を一つの水準で置き換え、資料を作り直して地図と場面を計算する。

    python 道具/符号の感度.py      # 結果/符号の感度.csv
"""
from __future__ import annotations

import csv
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

import numpy as np

根 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(根))

from shiome import 動き, 実験, 統合, 資料
from shiome.模擬 import 条件, 模型
from shiome.設定 import 読む

者 = ("著者", "模型一", "模型二", "素案")
案 = {**{名: (lambda v, i=i: v[i]) for i, 名 in enumerate(者)}, "最低": lambda v: min(v[:3]), "最高": lambda v: max(v[:3]), "中央値": lambda v: sorted(v[:3])[1]}


def 表(経路: Path) -> list[dict[str, str]]:
    with 経路.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def 差し替えた資料(選: Callable[[list[int]], int], 置場: Path) -> 資料.資料集:
    """選は、著者・模型一・模型二・素案の水準から一つを決める関数。"""
    for 名 in ("原資料", "道具", "shiome", "資料"):
        shutil.copytree(根 / 名, 置場 / 名)
    shutil.copy(根 / "設定.toml", 置場)
    行 = 表(根 / "原資料" / "符号化者.csv")
    with (置場 / "原資料" / "符号化者.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, 行[0])
        w.writeheader()
        w.writerows({**r, **dict.fromkeys(者[:3], 選([int(r[k]) for k in 者]))} for r in 行)
    subprocess.run([sys.executable, str(置場 / "道具" / "資料作成.py")], check=True, capture_output=True)
    return 資料.開く(置場 / "資料")


def 計算(資: 資料.資料集) -> list:
    設 = 読む()
    模 = 模型.作る(資)
    点, _ = 動き.推定(模, 2, np.random.default_rng(設["反復"]["種"]))
    _, _, 平均, 最小, 最大, 脅威, 保証, *_ = 実験.図の要約(模, 点)
    始 = 模.回顧(点)[1]
    年 = []
    for 倍 in 実験.場面表().values():
        for 改 in (None, 設["実験"]["改正の年"]):
            超 = np.flatnonzero(模.実験(始, 条件.一定(設["実験"]["最長年数"], *倍, 改), 点).緊張[0] >= 統合.境界()[1])
            年.append(int(超[0]) + 1 if len(超) else "")
    return [*(f"{v:.4f}" for v in (平均, 最小, 最大, -脅威 / 保証)), *年]


if __name__ == "__main__":
    見出し = ["符号", "改正の差", "差の最小", "差の最大", "脅威と保証の比", *(f"{名}・改正{改}" for 名 in 実験.場面表() for 改 in ("なし", "あり"))]
    with (根 / "結果" / "符号の感度.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(見出し)
        for 名, 選 in 案.items():
            with tempfile.TemporaryDirectory() as 置場:
                w.writerow([名, *計算(差し替えた資料(選, Path(置場)))])
