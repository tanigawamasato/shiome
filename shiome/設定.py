"""設定表の読み込み。数値の仮定はすべて設定.toml にあり、コードは持たない。"""
from __future__ import annotations

import tomllib
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from typing import Any, Iterator

根 = Path(__file__).resolve().parent.parent


@cache
def 読む(経路: Path = 根 / "設定.toml") -> dict[str, dict[str, Any]]:
    with 経路.open("rb") as f:
        表 = tomllib.load(f)
    欠落 = [節 for 節, 値 in 表.items() if not 値.get("由来")]
    if 欠落:
        raise ValueError(f"由来のない節: {欠落}")
    return 表


@contextmanager
def 差し替え(節: str, 名: str, 値: Any) -> Iterator[None]:
    """感度の検査のあいだだけ、設定の値を一つ替える。"""
    表 = 読む()[節]
    元, 表[名] = 表[名], 値
    try:
        yield
    finally:
        表[名] = 元
