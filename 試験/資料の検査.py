"""資料表が自分の規則を守っているか。"""
import csv
import json
import subprocess
import sys

import numpy as np
import pytest

from shiome import 実行記録, 資料
from shiome.設定 import 根, 読む


@pytest.fixture(scope="module")
def 資():
    return 資料.開く()


def 表(名):
    with (根 / "資料" / 名).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def 検_出来事に出典がある():
    for r in 表("出来事.csv"):
        assert int(r["水準"]) == 0 or (r["出典"].strip() and r["判定根拠"].strip()), r["日付"]


def 検_割れた符号にはすべて裁定がある():
    def 原(名):
        with (根 / "原資料" / 名).open(encoding="utf-8") as f:
            return {r["番号"]: r for r in csv.DictReader(f)}

    符号, 裁定, 出来事 = 原("符号化者.csv"), 原("不一致の裁定.csv"), {r["番号"]: r for r in 表("出来事.csv")}
    三者 = {番: {r["初回"], r["模型一"], r["模型二"]} for 番, r in 符号.items()}
    assert set(裁定) == {番 for 番, 値 in 三者.items() if len(値) > 1}
    assert all(r["理由"].strip() for r in 裁定.values())
    for 番, 値 in 三者.items():
        assert 出来事[番]["水準"] == (裁定[番]["水準"] if 番 in 裁定 else min(値)), 番


def 検_作業メモが残っていない():
    for 経路 in (根 / "資料").glob("*.csv"):
        文 = 経路.read_text(encoding="utf-8")
        assert not any(語 in 文 for 語 in ("review_notes", "я это пропустил", "TODO", "КОНФЛИКТ")), 経路.name


def 検_年次値は事案の最高水準に等しい(資):
    最高 = {}
    for x in 資.事案:
        if x.確度 != "要確認":
            for 国 in (x.行為国, x.対象国):
                最高[国, x.年] = max(最高.get((国, x.年), 0), x.水準)
    for t, i in np.argwhere(np.isfinite(資.敵対)):
        assert 資.敵対[t, i] == 最高.get((資.国[i], int(資.年[t])), 0)


def 検_独自符号化の年に根拠のない0を置かない(資):
    切替 = 読む()["期間"]["測定切替"]
    根拠 = {(国, int(r["日付"][:4])) for r in 表("出来事.csv") for 国 in (r["国甲"], r["国乙"]) if r["水準"] == "0"}
    for t, i in np.argwhere(資.敵対 == 0):
        assert 資.年[t] < 切替 or (資.国[i], int(資.年[t])) in 根拠


def 検_公船の年計が版090の年計と合う(資):
    with (根 / "原資料" / "旧観測.csv").open(encoding="utf-8") as f:
        年計 = {int(r["year"]): float(r["value"]) for r in csv.DictReader(f) if r["key"] == "senkaku_days"}
    for 年 in range(2013, 2026):
        assert sum(v[0] for (y, _), v in 資.公船.items() if y == 年) == 年計[年], 年


def 検_国会の総数が収集時の総数と合う(資):
    和 = np.sum(list(資.国会.values()), axis=0)
    assert 和.tolist() == [4307, 664, 1061, 575, 164, 9251, 509]


def 検_前期の総数が検索の件数と合う():
    行 = 表("国会_前期.csv")
    assert [int(r["年"]) for r in 行] == list(range(1980, 2001))
    assert sum(int(r["政府発言"]) + int(r["他発言"]) for r in 行) == 2947
    assert all(int(r["政府_継続_問われた"]) <= min(int(r["政府_継続"]), int(r["政府_問われた"])) for r in 行)


def 検_試行の番号と日付(資):
    assert [a.番号 for a in 資.試行] == list(range(1, len(資.試行) + 1))
    assert {a.成立 for a in 資.試行} == {True, False}
    assert all(読む()["期間"]["開始"] <= a.日付.year <= 読む()["期間"]["観測終了"] for a in 資.試行)


def 検_資料表は原資料から作り直しても同じ(tmp_path):
    前 = {p.name: p.read_bytes() for p in (根 / "資料").glob("*.csv")}
    subprocess.run([sys.executable, str(根 / "道具" / "資料作成.py")], check=True, capture_output=True)
    後 = {p.name: p.read_bytes() for p in (根 / "資料").glob("*.csv")}
    assert 前 == 後


def 検_保存した結果は今の資料と設定とコードから出たもの():
    記録 = json.loads((根 / "結果" / "実行記録.json").read_text(encoding="utf-8"))
    assert 記録["指紋"] == 実行記録.作る()["指紋"]
