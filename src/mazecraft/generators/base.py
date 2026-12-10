"""迷路生成アルゴリズムのプロトコルおよびメタ情報定義."""

import random
from collections.abc import Hashable
from dataclasses import dataclass
from typing import Protocol

from mazecraft.core.grid import Grid


@dataclass(frozen=True, slots=True)
class AlgorithmInfo:
    """登録済み生成アルゴリズムのメタ情報."""

    name: str
    description: str


class Generator(Protocol):
    """迷路生成アルゴリズムのプロトコル."""

    @property
    def name(self) -> str:
        """アルゴリズムの識別名を返す."""
        ...

    @property
    def description(self) -> str:
        """CLI 一覧表示用の簡潔な説明を返す."""
        ...

    def generate[CellT: Hashable](
        self,
        grid: Grid[CellT],
        *,
        rng: random.Random,
    ) -> None:
        """渡されたグリッドに迷路の通路を掘る.

        Args:
            grid: 通路を掘る対象グリッド。
            rng: 再現性確保のための局所乱数生成器。
        """
        ...
