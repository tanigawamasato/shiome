"""画面の中の計算（画面/模型.js）が Python の模型と同じ値を出すか。Node.js がなければ飛ばす。"""
import json
import shutil
import subprocess
import sys

import numpy as np
import pytest

from shiome import 資料
from shiome.模擬 import 条件, 母数, 模型
from shiome.設定 import 根

場面 = [(10, 1.0, 1.0, None), (10, 1.0, 1.0, 2), (4, 1.5, 0.67, 1), (6, 1.85, 0.5, 3), (10, 0.7, 1.65, None)]
母 = (0.2, 0.45, 0.11)

台本 = """
const {模型} = require(process.argv[1]);
let 文 = ""; process.stdin.on("data", d => 文 += d).on("end", () => {
  const {表, 場面, 母} = JSON.parse(文), 模 = new 模型(表), {路, 始} = 模.回顧(母);
  const 実 = 場面.map(([年数, 脅, 保, 改]) => 模.実験(始, {年数, 脅威: () => 脅, 保証: () => 保, 改正の年: 改}, 母));
  console.log(JSON.stringify({回: 路.map(x => [x.τ, ...x.π]), 実: 実.map(路 => 路.map(x => [x.τ, ...x.π, ...x.z.flat().map(v => v ?? -1), ...x.行.flat()]))}));
});
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js がない")
def 検_画面の計算は模型と同じ():
    表 = json.loads(subprocess.run([sys.executable, str(根 / "道具" / "画面作成.py"), "--表"], check=True, capture_output=True, encoding="utf-8").stdout)
    入 = json.dumps({"表": 表, "場面": 場面, "母": 母})
    出 = json.loads(subprocess.run(["node", "-e", 台本, str(根 / "画面" / "模型.js")], input=入, check=True, capture_output=True, encoding="utf-8").stdout)
    模 = 模型.作る(資料.開く())
    数 = 母数(*(np.array([v]) for v in 母))
    路, 始 = 模.回顧(数)
    assert np.allclose(np.array(出["回"]), np.column_stack([路.緊張[0], 路.局面[0]]), atol=1e-5)
    for (年数, 脅, 保, 改), 画 in zip(場面, 出["実"]):
        実 = 模.実験(始, 条件.一定(年数, 脅, 保, 改), 数)
        正 = np.column_stack([実.緊張[0], 実.局面[0], np.nan_to_num(実.入力[0].reshape(年数, -1), nan=-1), 実.行動[0].reshape(年数, -1)])
        assert np.allclose(np.array(画), 正, atol=1e-5)


def 検_頁は今の表と写しから作られている():
    頁 = (根 / "画面" / "shiome.html").read_text(encoding="utf-8")
    assert (根 / "画面" / "模型.js").read_text(encoding="utf-8") in 頁
    表 = subprocess.run([sys.executable, str(根 / "道具" / "画面作成.py"), "--表"], check=True, capture_output=True, encoding="utf-8").stdout.strip()
    assert 表 in 頁
