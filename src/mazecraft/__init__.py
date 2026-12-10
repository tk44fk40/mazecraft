"""mazecraft パッケージのトップレベル公開インターフェース."""

import random
from collections.abc import Sequence

from mazecraft.core import Coord, Grid, Maze, RectGrid
from mazecraft.errors import MazecraftError, NoPathError, UnknownAlgorithmError
from mazecraft.generators import (
    AlgorithmInfo,
    BacktrackerGenerator,
    Generator,
    KruskalGenerator,
    get_generator,
    register_generator,
)
from mazecraft.generators import (
    list_algorithms as _list_algorithm_infos,
)
from mazecraft.renderers import (
    LineCap,
    LineJoin,
    Renderer,
    SvgRenderer,
    SvgStyle,
    TextRenderer,
)
from mazecraft.solvers import ShortestPathSolver, Solver

__version__ = "0.1.0"


def generate(
    width: int,
    height: int,
    *,
    algorithm: str = "dfs",
    seed: int | None = None,
    start: Coord | None = None,
    goal: Coord | None = None,
) -> Maze:
    """指定サイズとアルゴリズムで 2D 迷路を生成する.

    Args:
        width: グリッドの幅（1 以上の整数）。
        height: グリッドの高さ（1 以上の整数）。
        algorithm: 使用する生成アルゴリズム識別名。デフォルトは "dfs"。
        seed: 乱数シード。同一シードで同一迷路を再現する。
        start: スタート座標。省略時は (0, 0)。
        goal: ゴール座標。省略時は (width - 1, height - 1)。

    Returns:
        生成済みの Maze インスタンス。

    Raises:
        ValueError: width / height が 1 未満、または start / goal が範囲外の場合。
        UnknownAlgorithmError: 指定した algorithm が未登録の場合。
    """
    generator = get_generator(algorithm)
    grid = RectGrid(width, height)
    maze = Maze(
        grid=grid,
        algorithm=generator.name,
        seed=seed,
        start=start,
        goal=goal,
    )
    generator.generate(grid, rng=random.Random(seed))
    return maze


def solve(
    maze: Maze,
    *,
    start: Coord | None = None,
    goal: Coord | None = None,
) -> list[Coord]:
    """迷路の start から goal への最短経路を探索する.

    Args:
        maze: 探索対象の Maze インスタンス。
        start: 探索開始座標。省略時は maze.start を使用する。
        goal: 探索終了座標。省略時は maze.goal を使用する。

    Returns:
        始点から終点までの最短経路座標リスト。

    Raises:
        ValueError: start または goal がグリッド範囲外の場合。
        NoPathError: start から goal への経路が存在しない場合。
    """
    resolved_start = maze.start if start is None else start
    resolved_goal = maze.goal if goal is None else goal
    return ShortestPathSolver().solve(maze.grid, resolved_start, resolved_goal)


def render_svg(
    maze: Maze,
    *,
    style: SvgStyle | None = None,
    solution: Sequence[Coord] | None = None,
) -> str:
    """迷路を SVG 1.1 文字列として描画する.

    Args:
        maze: 描画対象の Maze インスタンス。
        style: SVG スタイル設定。省略時はデフォルトの SvgStyle を使用する。
        solution: 重ね描きする解答経路の座標列。省略時は描画しない。

    Returns:
        妥当な SVG 1.1 XML 文字列。

    Raises:
        ValueError: solution にグリッド範囲外の座標が含まれる場合。
    """
    return SvgRenderer(style=style).render(maze, solution=solution)


def render_text(
    maze: Maze,
    *,
    solution: Sequence[Coord] | None = None,
) -> str:
    """迷路を Unicode ボックス罫線テキストとして描画する.

    Args:
        maze: 描画対象の Maze インスタンス。
        solution: 重ね描きする解答経路の座標列。省略時は描画しない。

    Returns:
        改行区切りのテキスト迷路文字列。

    Raises:
        ValueError: solution にグリッド範囲外の座標が含まれる場合。
    """
    return TextRenderer().render(maze, solution=solution)


def list_algorithms() -> list[str]:
    """登録済み生成アルゴリズム識別名を名前昇順で返す.

    Returns:
        アルゴリズム識別名のリスト。
    """
    return [info.name for info in _list_algorithm_infos()]


__all__ = [
    "AlgorithmInfo",
    "BacktrackerGenerator",
    "Coord",
    "Generator",
    "Grid",
    "KruskalGenerator",
    "LineCap",
    "LineJoin",
    "Maze",
    "MazecraftError",
    "NoPathError",
    "RectGrid",
    "Renderer",
    "ShortestPathSolver",
    "Solver",
    "SvgRenderer",
    "SvgStyle",
    "TextRenderer",
    "UnknownAlgorithmError",
    "__version__",
    "generate",
    "get_generator",
    "list_algorithms",
    "register_generator",
    "render_svg",
    "render_text",
    "solve",
]
