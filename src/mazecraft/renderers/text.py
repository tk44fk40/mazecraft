"""Unicode ボックス罫線を用いたテキスト迷路レンダラー."""

from collections.abc import Sequence

from mazecraft.core.maze import Maze
from mazecraft.core.types import Coord
from mazecraft.renderers._rect import (
    WallEdge,
    compute_open_edges,
    has_horizontal_wall,
    has_vertical_wall,
    validate_solution,
)

# 格子点の 4 方向壁ビットマスク（bit0=上, bit1=右, bit2=下, bit3=左）に対応する罫線文字
_BOX_CHARS: tuple[str, ...] = (
    " ",  # 0000: なし
    "╵",  # 0001: 上
    "╶",  # 0010: 右
    "└",  # 0011: 上・右
    "╷",  # 0100: 下
    "│",  # 0101: 上・下
    "┌",  # 0110: 右・下
    "├",  # 0111: 上・右・下
    "╴",  # 1000: 左
    "┘",  # 1001: 上・左
    "─",  # 1010: 右・左
    "┴",  # 1011: 上・右・左
    "┐",  # 1100: 下・左
    "┤",  # 1101: 上・下・左
    "┬",  # 1110: 右・下・左
    "┼",  # 1111: 全方向
)


class TextRenderer:
    """2D 迷路を Unicode ボックス罫線テキストとして描画するレンダラー."""

    def __init__(
        self,
        *,
        open_entrances: bool = True,
        solution_marker: str = "·",
    ) -> None:
        """テキストレンダラーを初期化する.

        Args:
            open_entrances: 外周上の start/goal の外周壁を1辺開口するか。
            solution_marker: 解答経路セルの中央に表示する印刷可能な1文字マーカー
                （等幅表示のため半角1文字を推奨）。

        Raises:
            ValueError: solution_marker が印刷可能な1文字でない場合。
        """
        if len(solution_marker) != 1 or not solution_marker.isprintable():
            raise ValueError(
                f"solution_marker は印刷可能な1文字である必要があります: "
                f"{solution_marker!r}"
            )
        self._open_entrances: bool = open_entrances
        self._solution_marker: str = solution_marker

    def render(
        self,
        maze: Maze,
        *,
        solution: Sequence[Coord] | None = None,
    ) -> str:
        """迷路を Unicode 罫線テキストとして描画する.

        Args:
            maze: 描画対象の迷路データ。
            solution: 重ね描きする解答経路の座標列。省略時は描画しない。

        Returns:
            改行区切りのテキスト迷路文字列。

        Raises:
            ValueError: solution にグリッド範囲外の座標が含まれる場合。
        """
        solution_set = set(validate_solution(maze, solution))
        open_edges = compute_open_edges(maze, open_entrances=self._open_entrances)
        height = maze.grid.height

        lines: list[str] = []
        for y in range(height):
            lines.append(self._render_wall_row(maze, y, open_edges))
            lines.append(self._render_cell_row(maze, y, open_edges, solution_set))
        lines.append(self._render_wall_row(maze, height, open_edges))
        return "\n".join(lines)

    def _render_wall_row(
        self,
        maze: Maze,
        gy: int,
        open_edges: set[WallEdge],
    ) -> str:
        """指定した水平格子線 gy の罫線行を構築する.

        Args:
            maze: 描画対象の迷路データ。
            gy: 水平格子線インデックス（0 <= gy <= height）。
            open_edges: 開口対象の外周辺集合。

        Returns:
            格子点と水平壁からなる 1 行分の文字列。
        """
        width = maze.grid.width
        parts: list[str] = []
        for gx in range(width + 1):
            parts.append(self._junction_char(maze, gx, gy, open_edges))
            if gx < width:
                parts.append(
                    "───" if has_horizontal_wall(maze, gx, gy, open_edges) else "   "
                )
        return "".join(parts)

    def _render_cell_row(
        self,
        maze: Maze,
        y: int,
        open_edges: set[WallEdge],
        solution_set: set[Coord],
    ) -> str:
        """指定したセル行 y の縦壁とセル内部を構築する.

        Args:
            maze: 描画対象の迷路データ。
            y: 行インデックス（0 <= y < height）。
            open_edges: 開口対象の外周辺集合。
            solution_set: 解答経路に含まれるセル座標集合。

        Returns:
            縦壁とセル内容からなる 1 行分の文字列。
        """
        width = maze.grid.width
        parts: list[str] = []
        for x in range(width):
            parts.append("│" if has_vertical_wall(maze, x, y, open_edges) else " ")
            if (x, y) in solution_set:
                parts.append(f" {self._solution_marker} ")
            else:
                parts.append("   ")
        parts.append("│" if has_vertical_wall(maze, width, y, open_edges) else " ")
        return "".join(parts)

    def _junction_char(
        self,
        maze: Maze,
        gx: int,
        gy: int,
        open_edges: set[WallEdge],
    ) -> str:
        """格子点 (gx, gy) の周囲 4 方向の壁有無から罫線文字を選択する.

        Args:
            maze: 描画対象の迷路データ。
            gx: 垂直格子線インデックス（0 <= gx <= width）。
            gy: 水平格子線インデックス（0 <= gy <= height）。
            open_edges: 開口対象の外周辺集合。

        Returns:
            対応する Unicode ボックス罫線文字（1文字）。
        """
        width = maze.grid.width
        height = maze.grid.height
        mask = 0
        if gy > 0 and has_vertical_wall(maze, gx, gy - 1, open_edges):
            mask |= 1
        if gx < width and has_horizontal_wall(maze, gx, gy, open_edges):
            mask |= 2
        if gy < height and has_vertical_wall(maze, gx, gy, open_edges):
            mask |= 4
        if gx > 0 and has_horizontal_wall(maze, gx - 1, gy, open_edges):
            mask |= 8
        return _BOX_CHARS[mask]
