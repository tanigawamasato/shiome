"""どの資料・設定・コードから結果が出たかを、指紋とともに残す。"""
from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path

import numpy
import scipy

from . import 版
from .設定 import 根


def 指紋(経路: Path) -> str:
    return hashlib.sha256(経路.read_bytes()).hexdigest()


def 作る() -> dict:
    対象 = [根 / "設定.toml", *sorted((根 / "資料").glob("*.csv")), *sorted((根 / "shiome").glob("*.py"))]
    表 = {str(p.relative_to(根)): 指紋(p) for p in 対象}
    総 = hashlib.sha256(json.dumps(表, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"実行番号": 総[:12], "版": 版, "Python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__, "指紋": 表}
