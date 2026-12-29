"""国会での政府発言。継続を述べる定型と脅威への言及が、措置の時期に偏るかを測る。

対象は、専守防衛・集団的自衛権・反撃能力・敵基地攻撃・武器輸出三原則・防衛装備移転三原則の
いずれかを含む発言の全数。継続定型は、これらの語と同じ文の中にある場合だけを数える。
"""
from __future__ import annotations

import csv
from dataclasses import dataclass

import numpy as np
from scipy.stats import spearmanr

from .実験 import 区間
from .設定 import 根, 読む
from .資料 import 国会列, 資料集

関係領域 = {"集団的自衛", "武器輸出", "打撃力", "海外活動", "番人"}


@dataclass(frozen=True)
class 言説結果:
    指標: str
    窓内: float
    窓外: float
    差: float
    p値: float
    窓内発言: int
    窓外発言: int


def 月次(資: 資料集) -> tuple[np.ndarray, np.ndarray]:
    """月×列の発言数（会期外は0）と、各月の (年, 月)。"""
    期 = 読む()["期間"]
    月 = np.array([(y, m) for y in range(期["開始"], 期["観測終了"] + 1) for m in range(1, 12 + 1)])
    値 = np.array([資.国会.get((int(y), int(m)), (0,) * len(国会列)) for y, m in 月])
    return 値, 月


def 検定(資: 資料集, 分子: str, 分母: str = "政府発言") -> 言説結果:
    """措置の月から窓後か月までの発言と、それ以外の発言を比べる。帰無は日取りの巡回ずらし。"""
    値, 月 = 月次(資)
    a, n = 値[:, 国会列.index(分子)], 値[:, 国会列.index(分母)]
    後 = 読む()["言説"]["窓後"]
    起点 = {(x.日付.year - int(月[0, 0])) * 12 + x.日付.month - 1 for x in 資.試行 if x.成立 and x.領域 in 関係領域}
    内 = np.zeros(len(n), dtype=bool)
    for k in 起点:
        内[k:k + 後 + 1] = True

    def 差(窓: np.ndarray) -> float:
        return a[窓].sum() / n[窓].sum() - a[~窓].sum() / n[~窓].sum()

    観 = 差(内)
    帰無 = np.array([差(np.roll(内, s)) for s in range(1, len(n))])
    p = (1 + (np.abs(帰無) >= abs(観)).sum()) / (1 + len(帰無))
    return 言説結果(分子, a[内].sum() / n[内].sum(), a[~内].sum() / n[~内].sum(), 観, float(p), int(n[内].sum()), int(n[~内].sum()))


def 年別(資: 資料集) -> list[tuple[int, int, float, float]]:
    """年、政府発言数、継続定型の割合、脅威への言及の割合。"""
    値, 月 = 月次(資)
    出 = []
    for y in np.unique(月[:, 0]):
        行 = 値[月[:, 0] == y].sum(axis=0)
        n = 行[国会列.index("政府発言")]
        出.append((int(y), int(n), 行[国会列.index("政府_継続")] / n, 行[国会列.index("政府_脅威")] / n))
    return 出


def 傾向(資: 資料集) -> list[tuple[str, float, float]]:
    """年と割合の順位相関。"""
    年, _, 継, 脅 = zip(*年別(資))
    return [(名, *map(float, spearmanr(年, x))) for 名, x in (("継続定型", 継), ("脅威", 脅))]


def 語別() -> list[tuple[str, int, int, float]]:
    """語ごとの政府発言数、継続定型を伴う数、その割合（全期間）。"""
    with (根 / "資料" / "国会_語別.csv").open(encoding="utf-8") as f:
        行 = list(csv.DictReader(f))
    出 = []
    for 語 in dict.fromkeys(r["語"] for r in 行):
        n = sum(int(r["政府発言"]) for r in 行 if r["語"] == 語)
        k = sum(int(r["継続定型"]) for r in 行 if r["語"] == 語)
        出.append((語, n, k, k / n))
    return 出


def 前期の検査() -> dict[str, float]:
    """1980–2000年の「専守防衛」。解釈を広げた年に継続の定型が増えるという、集める前に記した予想を確かめる（事前登録.md）。"""
    拡張 = 読む()["言説"]["前期の拡張年"]
    with (根 / "資料" / "国会_前期.csv").open(encoding="utf-8") as f:
        表 = {名: np.array([int(v) for v in 列]) for 名, *列 in zip(*csv.reader(f))}
    n, k, 内 = 表["政府発言"], 表["政府_継続"], np.isin(表["年"], 拡張)
    差 = lambda 窓: k[窓].sum() / n[窓].sum() - k[~窓].sum() / n[~窓].sum()
    帰無 = np.array([差(np.roll(内, s)) for s in range(1, len(n))])
    return {"拡張の年": float(k[内].sum() / n[内].sum()), "ほかの年": float(k[~内].sum() / n[~内].sum()), "差": float(差(内)), "p": float((1 + (帰無 >= 差(内)).sum()) / (1 + len(帰無)))}


def 規則の精度(資: 資料集) -> dict[str, float | list[float]]:
    """継続定型の規則を、標本80件の著者の判定と照らす。補正した割合は、規則の誤りをならした継続の発言の割合。"""
    with (根 / "資料" / "言説標本.csv").open(encoding="utf-8") as f:
        規, 著 = np.array([[int(r[k]) for k in ("規則", "著者")] for r in csv.DictReader(f)]).T
    値, _ = 月次(資)
    割合 = 値[:, 国会列.index("政府_継続")].sum() / 値[:, 国会列.index("政府発言")].sum()
    当, 外 = 著[規 == 1], 著[規 == 0]
    反復 = 読む()["反復"]
    rng = np.random.default_rng(反復["種"])
    引 = lambda v: rng.choice(v, (反復["再標本"], len(v))).mean(axis=1)
    return {"適合率": float(当.mean()), "見落とし率": float(外.mean()), "標本": len(著), "規則の割合": float(割合),
            "補正した割合": float(割合 * 当.mean() + (1 - 割合) * 外.mean()), "区間": [float(v) for v in 区間(割合 * 引(当) + (1 - 割合) * 引(外))]}
