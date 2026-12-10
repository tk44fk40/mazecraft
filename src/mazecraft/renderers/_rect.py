"""矩形グリッド（RectGrid）レンダラー向けの共通壁・開口ヘルパー."""

from collections.abc import Sequence
from typing import Literal

from mazecraft.core.maze import Maze
from mazecraft.core.types import Coord

type WallEdge = tuple[Literal["h", "v"], int, int]


def validate_solution(
    maze: Maze,
    solution: Sequence[Coord] | None,
) -> list[Coord]:
    """解答経路の座標列を検証しリストとして返す.

    Args:
        maze: 対象迷路データ。
        solution: 検証する座標列。None の場合は空リストを返す。

    Returns:
        範囲内であることが確認された座標リスト。

    Raises:
        ValueError: グリッド範囲外の座標が含まれる場合。
    """
    if solution is None:
        return []
    coords = list(solution)
    for coord in coords:
        if not maze.grid.contains(coord):
            raise ValueError(
                f"solution 座標 {coord} はグリッド範囲外です "
                f"(width={maze.grid.width}, height={maze.grid.height})"
            )
    return coords


def compute_open_edges(
    maze: Maze,
    *,
    open_entrances: bool,
) -> set[WallEdge]:
    """外周開口ルールに基づき開口すべき外周単位壁の集合を算出する.

    start が外周上にある場合は「左 -> 上 -> 右 -> 下」、
    goal が外周上にある場合は「右 -> 下 -> 左 -> 上」の優先順で
    最初に見つかる外周辺を 1 辺開口する。

    Args:
        maze: 対象迷路データ。
        open_entrances: 外周開口を有効にするか。

    Returns:
        開口対象の単位壁 (orientation, x, y) の集合。
    """
    if not open_entrances:
        return set()

    width = maze.grid.width
    height = maze.grid.height
    open_edges: set[WallEdge] = set()

    sx, sy = maze.start
    if sx == 0:
        open_edges.add(("v", 0, sy))
    elif sy == 0:
        open_edges.add(("h", sx, 0))
    elif sx == width - 1:
        open_edges.add(("v", width, sy))
    elif sy == height - 1:
        open_edges.add(("h", sx, height))

    gx, gy = maze.goal
    if gx == width - 1:
        open_edges.add(("v", width, gy))
    elif gy == height - 1:
        open_edges.add(("h", gx, height))
    elif gx == 0:
        open_edges.add(("v", 0, gy))
    elif gy == 0:
        open_edges.add(("h", gx, 0))

    return open_edges


def has_horizontal_wall(
    maze: Maze,
    x: int,
    y: int,
    open_edges: set[WallEdge],
) -> bool:
    """グリッド格子線上の水平単位壁 (x, y) が存在するか判定する.

    Args:
        maze: 対象迷路データ。
        x: 列インデックス（0 <= x < width）。
        y: 水平格子線インデックス（0 <= y <= height）。
        open_edges: 開口対象の外周辺集合。

    Returns:
        壁が存在すれば True、開口または通路接続されていれば False。
    """
    if y == 0 or y == maze.grid.height:
        return ("h", x, y) not in open_edges
    return not maze.grid.is_linked((x, y - 1), (x, y))


def has_vertical_wall(
    maze: Maze,
    x: int,
    y: int,
    open_edges: set[WallEdge],
) -> bool:
    """グリッド格子線上の垂直単位壁 (x, y) が存在するか判定する.

    Args:
        maze: 対象迷路データ。
        x: 垂直格子線インデックス（0 <= x <= width）。
        y: 行インデックス（0 <= y < height）。
        open_edges: 開口対象の外周辺集合。

    Returns:
        壁が存在すれば True、開口または通路接続されていれば False。
    """
    if x == 0 or x == maze.grid.width:
        return ("v", x, y) not in open_edges
    return not maze.grid.is_linked((x - 1, y), (x, y))
