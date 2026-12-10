"""迷路解法（ソルバー）のプロトコル定義."""

from collections.abc import Hashable
from typing import Protocol

from mazecraft.core.grid import Grid


class Solver(Protocol):
    """迷路の経路探索ソルバープロトコル."""

    def solve[CellT: Hashable](
        self,
        grid: Grid[CellT],
        start: CellT,
        goal: CellT,
    ) -> list[CellT]:
        """Start から goal への経路を探索する.

        Args:
            grid: 探索対象のグリッド。
            start: スタートセル。
            goal: ゴールセル。

        Returns:
            start から goal までのセル列（始点・終点を含む）。

        Raises:
            ValueError: start または goal がグリッド内に存在しない場合。
            NoPathError: start から goal への経路が存在しない場合。
        """
        ...
