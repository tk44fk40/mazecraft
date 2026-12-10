"""迷路描画（レンダラー）のプロトコル定義."""

from collections.abc import Sequence
from typing import Protocol

from mazecraft.core.maze import Maze
from mazecraft.core.types import Coord


class Renderer(Protocol):
    """迷路を文字列形式へ描画するレンダラープロトコル."""

    def render(
        self,
        maze: Maze,
        *,
        solution: Sequence[Coord] | None = None,
    ) -> str:
        """迷路を描画して文字列として返す.

        Args:
            maze: 描画対象の迷路データ。
            solution: 重ね描きする解答経路の座標列。省略時は描画しない。

        Returns:
            描画結果の文字列。

        Raises:
            ValueError: solution にグリッド範囲外の座標が含まれる場合。
        """
        ...
