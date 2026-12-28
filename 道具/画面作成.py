"""模型の表を書き出し、原型と写しを一枚の頁にまとめる。計算は頁の中で行う。

    python 道具/画面作成.py            # 画面/shiome.html を作る
    python 道具/画面作成.py --表       # 表だけを標準出力へ
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

根 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(根))

from shiome import 制御, 動き, 影響, 統合, 実験, 資料      # noqa: E402
from shiome.模擬 import 模型                                 # noqa: E402
from shiome.設定 import 読む                                 # noqa: E402

露名 = {"aus": "Австралия", "chn": "Китай", "idn": "Индонезия", "ind": "Индия", "jpn": "Япония",
      "kor": "Республика Корея", "phl": "Филиппины", "prk": "КНДР", "twn": "Тайвань", "usa": "США"}


def 表() -> dict:
    設 = 読む()
    資 = 資料.開く()
    模 = 模型.作る(資)
    点, 群 = 動き.推定(模, 設["反復"]["再標本"], np.random.default_rng(設["反復"]["種"]))
    組 = lambda 母: np.stack([母.脅威の戻り, 母.信頼の戻り, 母.伝達], axis=1)
    格, 幅, _, 前, 後 = 制御._道具()
    無 = lambda a: [[None if np.isnan(v) else round(float(v), 6) for v in 行] for 行 in a]
    return {
        "国": list(資.国), "国名": [露名[c] for c in 資.国], "年": 資.年.tolist(),
        "観測": [無(z) for z in 模.入.z], "平年": 無(模.入.平年), "観測水準": 無(資.敵対),
        "段階の重み": 影響.段階の重み(資).round(8).tolist(), "国力の重み": 影響.国力の重み(資).round(8).tolist(),
        "格子": len(格), "幅": float(幅), "前件": 前.tolist(), "後件": 後.tolist(),
        "忘却": 設["記憶"]["忘却"], "傾き": 設["統合"]["傾き"], "観測の重み": 設["動き"]["観測の重み"], "成分": 模.成分.tolist(),
        "局面": {"減衰": 設["局面"]["遠さの減衰"], "下限": 設["局面"]["下限"], "初期": 設["局面"]["初期分布"]}, "境界": 統合.境界(),
        "改正国": 資.列("jpn"), "改正後の浸食": 設["実験"]["改正後の浸食"],
        "母": 組(点)[0].round(6).tolist(), "群": 組(群)[: 設["表示"]["画面の組"]].round(4).tolist(),
        "母の幅": [[float(v) for v in 実験.区間(組(群)[:, k])] for k in range(3)],
        "盲検": [round(値, 4) for _, 値 in 実験.盲検(模, 点)],
        "軸": [a.round(4).tolist() for a in 実験.軸()],
    }


if __name__ == "__main__":
    文 = json.dumps(表(), ensure_ascii=False, separators=(",", ":"))
    if "--表" in sys.argv:
        print(文)
    else:
        場 = 根 / "画面"
        頁 = (場 / "原型.html").read_text(encoding="utf-8")
        写 = (場 / "模型.js").read_text(encoding="utf-8")
        (場 / "shiome.html").write_text(頁.replace("/*写し*/", 写).replace("/*表*/", 文), encoding="utf-8")
        print((場 / "shiome.html").stat().st_size)
