"""原資料から解析用の表を作る。原資料は書き換えない。

    python 道具/資料作成.py
"""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

根 = Path(__file__).resolve().parent.parent
原, 出力 = 根 / "原資料", 根 / "資料"
国字 = dict(U="usa", C="chn", T="twn", N="prk", K="kor", J="jpn", I="ind", P="phl", D="idn", A="aus")
級 = {"a": 1, "b": 2, "c": 3}
切替年, 国力終年 = 2015, 2022
引継ぎ = {"arms_share": "兵器輸入", "exercises": "演習", "ceiling": "守り手", "categories": "解除数"}
段の指標 = {"反対", "域外約束"}
関係段階 = {"none": 0, "contact": 1, "dispute": 2, "sovereignty": 3}


def 読む(名: str) -> list[dict[str, str]]:
    with (原 / 名).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def 書く(名: str, 見出し: str, 行) -> None:
    with (出力 / 名).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(見出し.split())
        w.writerows(行)


def 事案列(文: str):
    """「JN 12c 21b2」は日本から北朝鮮へ、通算12か月目に水準3、21か月目に水準2が2件。"""
    for 塊 in 文.strip().split("|"):
        組, *月列 = 塊.split()
        for 項 in 月列:
            通算, 字, 件 = re.fullmatch(r"(\d+)([abc])(\d*)", 項).groups()
            年差, 月差 = divmod(int(通算) - 1, 12)
            yield 2001 + 年差, 月差 + 1, 国字[組[0]], 国字[組[1]], 級[字], int(件 or 1)


def 日付分解(文: str) -> tuple[int, str]:
    部 = 文.split("-")
    return int(部[0]), str(int(部[1])) if len(部) > 1 and len(部[1]) == 2 else ""


符号 = {int(r["行"]): r for r in 読む("符号_行為別.csv")}
出来事 = []
for 番, r in enumerate(読む("旧出来事.csv"), 1):
    if 番 in 符号:
        s = 符号[番]
        出来事.append([r["date"], r["agent_a"], r["agent_b"], int(s["水準"]), s["区分"], s["判定根拠"], r["action"], r["description"], r["source"], r["url"], s["確度"]])
    elif r["event_type"] == "confirmed_zero":
        出来事.append([r["date"], r["agent_a"], r["agent_b"], 0, "不在確認", "再検索で事案なし", "", r["description"], r["source"], r["url"], "確認"])
# 番号は一度付けたら動かさない。後から加えた記録は原資料に番号を持つ。
追加 = [(int(r["番号"] or 0), [r["日付"], r["国甲"], r["国乙"], int(r["水準"]), r["区分"], r["判定根拠"], r["行為"], r["記述"], r["出典"], r["URL"], r["確度"]]) for r in 読む("追加出来事.csv")]
日付順 = lambda r: (r[0], r[1], r[2])
番号付き = [[番, *r] for 番, r in enumerate(sorted(出来事 + [r for 番, r in 追加 if not 番], key=日付順), 1)] + [[番, *r] for 番, r in 追加 if 番]
訂正 = {int(r["番号"]): r for r in 読む("記述の訂正.csv")}
裁定 = {int(r["番号"]): r for r in 読む("不一致の裁定.csv")}      # 三者の符号が割れた記録の最終判定
for r in 番号付き:
    if r[0] in 訂正:
        r[8] = 訂正[r[0]]["記述"]
        r[10] = "; ".join(filter(None, (r[10], 訂正[r[0]]["URL"])))
    if r[0] in 裁定:
        d = 裁定[r[0]]
        r[4:7] = int(d["水準"]), d["区分"], d["判定根拠"]
番号付き.sort(key=lambda r: 日付順(r[1:]))
書く("出来事.csv", "番号 日付 国甲 国乙 水準 区分 判定根拠 行為 記述 出典 URL 確度", 番号付き)
出来事 = [r[1:] for r in 番号付き]

事案 = [[年, 月, 甲, 乙, 水, 件, "MID 5.01", "確認"] for 年, 月, 甲, 乙, 水, 件 in 事案列((原 / "事案列.txt").read_text(encoding="utf-8"))]
for r in 出来事:
    年, 月 = 日付分解(r[0])
    if r[3] > 0:
        事案.append([年, 月, r[1], r[2], r[3], 1, "独自", r[10]])
事案.sort(key=lambda r: (r[0], int(r[1] or 0), r[2], r[3], r[4]))
書く("事案.csv", "年 月 行為国 対象国 水準 件数 系列 確度", 事案)

最高: dict[tuple[str, int], int] = {(国, 年): 0 for 国 in 国字.values() for 年 in range(2001, 切替年)}
広義: dict[tuple[str, int], int] = defaultdict(int)
for r in 出来事:
    if r[4] == "不在確認":
        for 国 in r[1:3]:
            最高.setdefault((国, int(r[0][:4])), 0)
for r in 出来事:
    if r[3] == 0 and r[4] == "対象外" and r[10] == "確認" and "外交" in r[5]:
        for 国 in r[1:3]:
            最高.setdefault((国, int(r[0][:4])), 0)      # 記録はあるが軍事行動に当たらない年
for 年, _, 甲, 乙, 水, _, _, 確度 in 事案:
    for 国 in (甲, 乙):
        広義[国, 年] = max(広義[国, 年], 水)
        if 確度 != "要確認":
            最高[国, 年] = max(最高.get((国, 年), 0), 水)

観測 = [[国, 年, "敵対水準", 値, "MID 5.01" if 年 < 切替年 else "独自"] for (国, 年), 値 in 最高.items()]
観測 += [[国, 年, "敵対水準_広義", max(値, 最高.get((国, 年), 0)), "MID 5.01" if 年 < 切替年 else "独自"] for (国, 年), 値 in 広義.items()]
観測 += [[国, 年, "敵対水準_広義", 0, "MID 5.01" if 年 < 切替年 else "独自"] for (国, 年), 値 in 最高.items() if (国, 年) not in 広義]
for r in 読む("旧観測.csv"):
    国, 年, 値 = r["agent"], int(r["year"]), r["value"]
    if r["key"] == "milex":
        観測.append([国, 年, "軍事支出", 値, "SIPRI Milex"])
    elif r["key"] == "cinc" and 年 <= 国力終年:
        観測.append([国, 年, "国力", 値, "COW NMC 7.0"])
    elif r["key"] == "incidents":
        観測.append([国, 年, "旧符号", int(float(値)), "版0.9.0"])
    elif r["key"] in 引継ぎ:
        観測.append([国, 年, 引継ぎ[r["key"]], 値, r["source"]])
        if r["key"] == "exercises":
            観測.append(["prk", 年, "敵対演習", 値, r["source"]])      # 米韓演習は北朝鮮にとって圧力の指標になる（論文 表7）
for r in 読む("追加系列.csv"):
    観測.append([r["国"], int(r["年"]), r["指標"], r["値"], r["出典"]])
    if r["指標"] == "演習":
        観測.append(["prk", int(r["年"]), "敵対演習", r["値"], r["出典"]])
for 国, 指標 in {(r["国"], r["指標"]) for r in 読む("追加系列.csv") if r["指標"] in 段の指標}:
    段 = {int(r["年"]): (r["値"], r["出典"]) for r in 読む("追加系列.csv") if (r["国"], r["指標"]) == (国, 指標)}
    for 年 in range(min(段), 2027):                   # 次の観測まで値が続く
        値, 典 = 段[max(y for y in 段 if y <= 年)]
        観測.append([国, 年, 指標, 値, 典])
for r in 読む("駐留_四半期.csv"):
    if int(r["年"]) >= 2000 and (r["四半期"] == "3" or r["年"] == "2026"):
        観測.append([r["国"], int(r["年"]), "米軍駐留", r["人数"], "troopdata 1.1.0"])
観測 = sorted({(r[0], r[1], r[2]): r for r in 観測}.values(), key=lambda r: (r[2], r[0], r[1]))
書く("観測.csv", "国 年 指標 値 出典", 観測)

書く("関係.csv", "源 先 段階 根拠", [[r["source"], r["target"], 関係段階[r["kind"]], r["note"]] for r in 読む("旧関係.csv")])
書く("符号化.csv", "単位 著者 模型1 模型2", [list(r.values()) for r in 読む("旧符号化.csv")])


def 月分解(札: str) -> tuple[int, int]:
    """海上保安庁の月別資料の札。h は平成、R は令和。"""
    元号, 年, 月 = re.fullmatch(r"([hR])(\d*)_(\d+)", 札).groups()
    return ({"h": 1988, "R": 2018}[元号] + int(年 or 1), int(月))


# 平成26年2月の資料は画像だけなので、版0.9.0 の年計243日から残り11か月を引いて接続水域の日数だけを補う。
公船 = {}
for 塊 in (原 / "公船_月列.txt").read_text(encoding="utf-8").strip().split(";"):
    札, *値 = 塊.split()
    公船[月分解(札)] = ["" if v == "?" else int(v) for v in 値]
公船[2014, 2][0] = 243 - sum(v[0] for (年, 月), v in 公船.items() if 年 == 2014 and 月 != 2)
書く("公船.csv", "年 月 接続水域日数 接続水域隻数 領海侵入日数 領海侵入隻数", [[*k, *v] for k, v in sorted(公船.items())])

国会 = [塊.split() for 塊 in (原 / "国会_月列.txt").read_text(encoding="utf-8").strip().split(";")]
書く("国会.csv", "年 月 政府発言 政府_継続 政府_継続_広義 政府_脅威 政府_両方 他発言 他_継続", [[2000 + int(r[0][:2]), int(r[0][2:]), *r[1:]] for r in 国会])

語 = "専守防衛 集団的自衛権 反撃能力 敵基地攻撃 武器輸出三原則 防衛装備移転三原則".split()
語別 = [塊.split() for 塊 in (原 / "国会_語別年列.txt").read_text(encoding="utf-8").strip().split(";")]
書く("国会_語別.csv", "年 語 政府発言 継続定型", [[2000 + int(r[0]), w, r[1 + i], r[7 + i]] for r in 語別 for i, w in enumerate(語)])

前期 = 読む("国会_前期.csv")
書く("国会_前期.csv", " ".join(前期[0]), [list(r.values()) for r in 前期])

# 模型の読解が規則と食い違った標本。基準は「方針・解釈・枠内の継続を述べているか」。著者の列は著者が自分で付けた判定。
読解の訂正 = {"116604304X00920070514_045": 0, "119313950X02420170606_111": 0, "118603815X00820140606_130": 0, "117403815X00220100311_200": 1, "118605254X00920140318_057": 1, "118005254X03020120726_041": 1, "118315254X00320130201_045": 1, "118005261X02420120418_217": 1, "118913950X02020150609_068": 1, "116605206X01420070427_180": 1, "118703968X00220141015_222": 1, "120813950X00820220412_163": 1, "121104376X01620230425_290": 1, "118903929X00720150605_023": 1}
標本 = [塊.split() for 塊 in (原 / "言説標本.txt").read_text(encoding="utf-8").strip().split(";")]
著者の判定 = {r["発言ID"]: r["著者"] for r in 読む("著者の判定.csv")}
書く("言説標本.csv", "発言ID URL 規則 模型 著者", [[i, "https://kokkai.ndl.go.jp/txt/" + i.replace("_", "/"), k, 読解の訂正.get(i, int(k)), 著者の判定[i]] for k, i in 標本])

if __name__ == "__main__":
    print(f"出来事 {len(出来事)}  事案 {len(事案)}  観測 {len(観測)}")
