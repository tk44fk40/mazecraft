"""生成済み迷路とメタデータを保持するデータモデル."""

from dataclasses import dataclass

from mazecraft.core.grid import RectGrid
from mazecraft.core.types import Coord


@dataclass(init=False)
class Maze:
    """生成済み迷路とメタデータを保持するデータモデル."""

    grid: RectGrid
    algorithm: str
    seed: int | None
    start: Coord
    goal: Coord

    def __init__(
        self,
        grid: RectGrid,
        algorithm: str,
        seed: int | None = None,
        start: Coord | None = None,
        goal: Coord | None = None,
    ) -> None:
        """迷路データモデルを初期化する.

        Args:
            grid: 通路が構築された RectGrid。
            algorithm: 生成に使用したアルゴリズム名。
            seed: 使用した乱数シード。
            start: スタート座標。省略時は (0, 0)。
            goal: ゴール座標。省略時は (width - 1, height - 1)。

        Raises:
            ValueError: start または goal がグリッド範囲外の場合。
        """
        resolved_start: Coord = (0, 0) if start is None else start
        resolved_goal: Coord = (
            (grid.width - 1, grid.height - 1) if goal is None else goal
        )
        if not grid.contains(resolved_start):
            raise ValueError(f"start 座標がグリッド範囲外です: {resolved_start}")
        if not grid.contains(resolved_goal):
            raise ValueError(f"goal 座標がグリッド範囲外です: {resolved_goal}")

        self.grid = grid
        self.algorithm = algorithm
        self.seed = seed
        self.start = resolved_start
        self.goal = resolved_goal
