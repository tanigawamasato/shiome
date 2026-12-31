"""版0.9.0 で見つかった六つの欠陥が戻っていないか、式が定義どおりか。"""
import ast
from dataclasses import replace
from itertools import permutations

import numpy as np
import pytest

from shiome import 動き, 制御, 実験, 影響, 応答, 検証, 測定, 統合, 試行, 資料
from shiome.模擬 import 条件, 母数, 模型
from shiome.設定 import 差し替え, 根, 読む


@pytest.fixture(scope="module")
def 模():
    return 模型.作る(資料.開く())


# 欠陥1　国力資料が2022年で終わり、その先の影響が消えた
def 検_影響はどの年も失われない(模):
    assert (模.W.sum(axis=(1, 2)) > 0).all()
    assert np.allclose(影響.重要度(模.W).sum(axis=1), 1)


# 欠陥2　平年どおりの行動でも脅威が毎年上がった
def 検_どの国も平年どおりなら誰の入力も動かない(模):
    平 = 模.入.平年[None]
    for 伝 in (0.1, 1.0):
        母 = 母数(np.array([0.2]), np.array([0.4]), np.array([伝]))
        assert np.allclose(模._翌年(平, 模.平年行動[None], 模.W[-1], 模.入.平年, 母), 平, equal_nan=True)


# 欠陥3　日本の変化が隣国に届かなかった
def 検_日本の改正は隣国の脅威の知覚に届く(模):
    母 = 母数.既定()
    _, 始 = 模.回顧(母)
    有, 無 = (模.実験(始, 条件.一定(10, 改正の年=年), 母) for 年 in (2, None))
    日 = 模.資.列("jpn")
    届く = [i for i in range(len(模.資.国)) if 模.W[-1][日, i] > 0]
    差 = (有.入力 - 無.入力)[0, -1, :, 0]
    assert 届く and (差[届く] > 0).all()


def 検_不安と浸食の指定は既定の答えを変えず向きも正しい(模):
    母 = 母数.既定()
    _, 始 = 模.回顧(母)
    末 = lambda 条: 模.実験(始, 条, 母).緊張[0, -1]
    無, 有 = 条件.一定(10), 条件.一定(10, 改正の年=2)
    零 = np.zeros((1, len(模.資.国)))
    assert 末(replace(有, 不安=零)) == 末(有) and 末(replace(有, 浸食=読む()["実験"]["改正後の浸食"])) == 末(有)
    強, 差 = 実験.不安の格子(模, 始, 母, ("chn", "kor"))
    assert np.isclose(差[0], 末(有) - 末(無)) and (np.diff(差) >= -1e-9).all()
    assert 末(replace(有, 浸食=0.0)) < 末(無) < 末(有)


# 欠陥4　確かめる量が入力にも入っていた
def 検_締切のあとの観測は結果に入らない(模):
    母 = 母数.既定()
    別 = 模.入.z.copy()
    別[模.資.年 > 2019] = 0.9
    甲, 乙 = (模.回顧(母, 締切=2019, 観測=z)[0].緊張 for z in (模.入.z, 別))
    assert np.array_equal(甲, 乙)


# 欠陥5　保証国を持たない国にも信頼を当て、信頼が0へ沈んだ
def 検_当てはまらない変数は数に入らない(模):
    for i, 型 in enumerate(模.資.保証型):
        assert np.isnan(模.入.z[:, i, 1]).all() == (型 == "なし")
    z = np.array([[0.8, np.nan, 0.2]])
    assert 統合.知覚(z)[0] == pytest.approx(0.5)
    路, _ = 模.回顧(母数.既定())
    信 = 路.入力[0, :, :, 1]
    有 = np.isfinite(信).all(axis=0)
    assert (信[:, 有].mean(axis=0) > 0.2).all()


# 欠陥6　数値の仮定がコードの中に隠れていた
def 検_コードに数値の仮定がない():
    許 = {-2, -1, 0, 1, 2, 3, 4, 12, 100}      # 添字、半分、等分、百分率、分散の式、一年の月数
    for 経路 in sorted((根 / "shiome").glob("*.py")):
        木 = ast.parse(経路.read_text(encoding="utf-8"))
        切 = {id(節) for 片 in ast.walk(木) if isinstance(片, ast.Slice) for 節 in ast.walk(片)}      # 文字列や列を切る長さ
        for 節 in ast.walk(木):
            if id(節) not in 切 and isinstance(節, ast.Constant) and isinstance(節.value, (int, float)) and not isinstance(節.value, bool):
                assert 節.value in 許, f"{経路.name}:{節.lineno} {節.value}"


def 検_判断は脅威に押され信頼に抑えられる():
    軸 = np.linspace(0, 1, 21)
    中 = np.full_like(軸, 0.5)
    脅 = 制御.判断(np.stack([軸, 中, 中], axis=-1))
    信 = 制御.判断(np.stack([中, 軸, 中], axis=-1))
    assert (np.diff(脅, axis=0) > -1e-3).all() and 脅[-1, 0] > 脅[0, 0]
    assert (np.diff(信[:, 0]) < 1e-3).all() and 信[-1, 0] < 信[0, 0]
    assert ((脅 >= 0) & (脅 <= 1)).all()


def 検_規則は27あり中央の入力は中央の答えを出す():
    前, 後 = 制御.規則表()
    assert len(前) == 27 and len({tuple(r) for r in 前}) == 27
    assert np.allclose(制御.判断(np.full(3, 0.5)), 0.5)
    assert 後[[tuple(r) for r in 前].index((2, 0, 2))].tolist() == [2, 2, 2]


def 検_緊張の両端と中央():
    assert 統合.緊張(np.full(3, 0.5), np.array(0.5)) == pytest.approx(0.5)
    assert 統合.緊張(np.ones(3), np.array(1.0)) > 0.95 and 統合.緊張(np.zeros(3), np.array(0.0)) < 0.05


def 検_局面の行列は確率で境界は対称():
    P = 統合.移行(np.linspace(0, 1, 11))
    assert np.allclose(P.sum(axis=-1), 1) and (P > 0).all()
    下, 上 = 統合.境界()
    assert 下 + 上 == pytest.approx(1) and 下 == pytest.approx(0.3237, abs=1e-3)


def 検_記憶は強まるときと弱まるときで違う():
    跡 = np.array([[0.5, 0.5, 0.5]])
    上, 下 = 統合.記憶(跡, np.ones((1, 3))) - 0.5, 0.5 - 統合.記憶(跡, np.zeros((1, 3)))
    assert 上[0, 0] == pytest.approx(下[0, 0]) and 上[0, 2] > 下[0, 2]


def 検_偏差の尺度():
    x = np.array([1.0, 2, 3, 4, 5, 100, np.nan])
    基 = np.array([1, 1, 1, 1, 1, 0, 0], dtype=bool)
    d = 測定.偏差(x, 基)
    assert d[2] == 0.5 and d[5] == 1 and np.isnan(d[6])
    assert (測定.偏差(np.full(7, 3.0), 基) == 0.5).all()


def 検_据置は末尾だけを埋める():
    x = np.array([[1.0], [np.nan], [3.0], [np.nan], [np.nan]])
    assert np.array_equal(測定.据置(x, 1), np.array([[1.0], [np.nan], [3.0], [3.0], [np.nan]]), equal_nan=True)


def 検_浸食は戻らず大きな段は2014年(模):
    z = 模.入.z[:, 模.資.列("jpn"), 2]
    差 = np.diff(z)
    assert 模.資.年[1:][差.argmax()] == 2014


def 検_二段で数えると2026年が段になり閉じた一覧では動かない(模):
    日 = 模.資.列("jpn")
    別 = 測定.入力(測定.二段で数える(模.資)).z[:, 日, 2]
    主 = 模.入.z[:, 日, 2]
    assert 主[-1] == 主[-2] and 別[-1] > 別[-2]
    assert (np.diff(別) >= -1e-12).all() and (別 <= 主 + 1e-12).all()


def 検_伸長する国は一つの指標だけが裏返る(模):
    国 = 模.資.列("chn")
    別 = 実験.伸長する国の検査(模, "chn")
    他 = np.arange(len(模.資.国)) != 国
    np.testing.assert_array_equal(別.入.z[:, 他], 模.入.z[:, 他])
    割, 敵 = (模.入.指標[k][:, 国] for k in ("軍事支出の割合", "敵対水準"))
    np.testing.assert_allclose(別.入.z[:, 国, 0], (1 - 割 + 敵) / 2)
    np.testing.assert_allclose(模.入.z[:, 国, 0], (割 + 敵) / 2)


def 検_動きの値を知っている人工の過去から取り戻す(模):
    真 = 母数(np.array([0.25]), np.array([0.5]), np.array([0.2]))
    rng = np.random.default_rng(8)
    z = 模.入.z.copy()
    z[0] = np.where(np.isfinite(z[0]), 模.入.平年, np.nan)
    for t in range(len(z) - 1):
        行 = 制御.判断(z[t])
        次 = 模._翌年(z[t][None], 行[None], 模.W[t], 模.入.平年, 真)[0]
        z[t + 1] = np.where(np.isfinite(模.入.平年), np.clip(次 + rng.normal(0, 0.08, 次.shape), 0, 1), np.nan)
    点, _ = 動き.推定(replace(模, 入=replace(模.入, z=z)), 2, rng)
    assert 点.脅威の戻り[0] == pytest.approx(0.25, abs=0.12) and 点.信頼の戻り[0] == pytest.approx(0.5, abs=0.15) and 点.伝達[0] == pytest.approx(0.2, abs=0.15)


def 検_同じ条件なら同じ経路で組をまとめても同じ(模):
    群 = 母数(np.array([0.2, 0.4]), np.array([0.4, 0.5]), np.array([0.1, 0.2]))
    条 = 条件.一定(10, 1.5, 0.67, 2)
    まとめ = 模.実験(模.回顧(群)[1], 条, 群).緊張
    for k in range(2):
        母 = 母数(群.脅威の戻り[[k]], 群.信頼の戻り[[k]], 群.伝達[[k]])
        assert np.allclose(模.実験(模.回顧(母)[1], 条, 母).緊張[0], まとめ[k])


def 検_短い年数の答えは長い年数の途中と同じ(模):
    母 = 母数.既定()
    _, 始 = 模.回顧(母)
    長 = 模.実験(始, 条件.一定(10, 1.2, 0.8, 2), 母).緊張
    for n in (4, 6, 7):
        assert np.allclose(模.実験(始, 条件.一定(n, 1.2, 0.8, 2), 母).緊張, 長[:, :n])


def 検_地図は脅威で上がり保証で下がる(模):
    母 = 母数.既定()
    図 = 実験.地図(模, 模.回顧(母)[1], 母, False)[..., -1]
    assert (np.diff(図, axis=0) > 0).all() and (np.diff(図, axis=1) < 0).all()


def 検_境界の位置は補間で出る():
    脅 = np.array([1.0, 1.5, 2.0])
    界 = 統合.境界()[1]
    assert 実験.境界の脅威(脅, np.array([界 - 0.2, 界 - 0.1, 界 + 0.1])) == pytest.approx(1.75)
    assert np.isnan(実験.境界の脅威(脅, np.array([0.1, 0.2, 0.3])))


def 検_設定の差し替えは元に戻る():
    前 = 読む()["統合"]["傾き"]
    with pytest.raises(RuntimeError), 差し替え("統合", "傾き", 前 + 1):
        assert 読む()["統合"]["傾き"] == 前 + 1
        raise RuntimeError
    assert 読む()["統合"]["傾き"] == 前


def 検_一致度の両端():
    x = np.array([0, 1, 2, 3, 3, 2, 1, 0])
    assert 検証.重み付き一致度(x, x, 4) == pytest.approx(1)
    assert 検証.重み付き一致度(x, 3 - x, 4) == pytest.approx(-1)
    assert 検証.重み付き一致度(x, x, 4, 重みあり=False) == pytest.approx(1)
    assert 検証.多者一致度(np.column_stack([x, x, x]), 4) == pytest.approx(1)


def 検_多者一致度は公刊例と一致する():
    """Fleiss (1971) の計算例。10件、14人、5区分で κ=0.210。"""
    数 = np.array([[0, 0, 0, 0, 14], [0, 2, 6, 4, 2], [0, 0, 3, 5, 6], [0, 3, 9, 2, 0], [2, 2, 8, 1, 1],
                   [7, 7, 0, 0, 0], [3, 2, 6, 3, 0], [2, 5, 3, 2, 2], [6, 5, 2, 1, 0], [0, 2, 2, 3, 7]])
    表 = np.array([np.repeat(np.arange(5), 行) for 行 in 数])
    assert 検証.多者一致度(表, 5) == pytest.approx(0.210, abs=5e-4)


def 検_正確確率は総当たりと一致する():
    成立 = np.array([1, 1, 0, 1, 0, 1], dtype=bool)
    予測 = np.array([1, 1, 0, 1, 1, 0], dtype=bool)
    観 = (予測 & 成立).sum()
    総 = [((予測 & np.array(q)).sum() >= 観) for q in permutations(成立)]
    assert 試行.評価("例", 予測, 成立).p値 == pytest.approx(np.mean(総))


def 検_応答は人工の跳ね上がりを見つけ静かな系列では見つけない():
    位置 = np.array([20, 57, 95, 140])
    rng = np.random.default_rng(2)
    静 = rng.poisson(3, 168).astype(float)
    跳 = 静.copy()
    for k in 位置:
        跳[k + 1:k + 4] += 6
    assert 応答.検定("跳", 跳, 位置, 3).p値 < 0.05
    assert 応答.検定("静", 静, 位置, 3).p値 > 0.05
