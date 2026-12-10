"""最短経路ソルバー（ShortestPathSolver / BFS）の単体テスト."""

import random
from collections.abc import Hashable
from itertools import pairwise

import pytest

from mazecraft.core import Grid, RectGrid
from mazecraft.errors import NoPathError
from mazecraft.generators import BacktrackerGenerator, Generator, KruskalGenerator
from mazecraft.solvers import ShortestPathSolver


def _assert_valid_path[CellT: Hashable](
    grid: Grid[CellT],
    path: list[CellT],
    start: CellT,
    goal: CellT,
) -> None:
    """経路が始点・終点・単純路性・隣接接続性をすべて満たすことを検証する."""
    assert path[0] == start
    assert path[-1] == goal
    assert len(path) == len(set(path))
    for current, nxt in pairwise(path):
        assert grid.is_linked(current, nxt)


def test_solver_same_start_and_goal_returns_single_cell() -> None:
    """start と goal が同一セルの場合、そのセル1要素のリストを返すことを確認する."""
    grid = RectGrid(1, 1)
    solver = ShortestPathSolver()

    path = solver.solve(grid, (0, 0), (0, 0))

    assert path == [(0, 0)]


def test_solver_directly_linked_neighbors() -> None:
    """start と goal が直接隣接接続されている場合、2要素の最短経路を返すことを確認する."""
    grid = RectGrid(2, 1)
    grid.link((0, 0), (1, 0))
    solver = ShortestPathSolver()

    path = solver.solve(grid, (0, 0), (1, 0))

    assert path == [(0, 0), (1, 0)]


def test_solver_linear_corridor() -> None:
    """分岐のない直線通路で始点から終点までの全セル列を順に返すことを確認する."""
    grid = RectGrid(4, 1)
    grid.link((0, 0), (1, 0))
    grid.link((1, 0), (2, 0))
    grid.link((2, 0), (3, 0))
    solver = ShortestPathSolver()

    path = solver.solve(grid, (0, 0), (3, 0))

    assert path == [(0, 0), (1, 0), (2, 0), (3, 0)]


def test_solver_finds_shortest_path_in_braided_maze_with_loop() -> None:
    """ループを含むブレイド迷路で迂回路に流されず最短経路を選択することを確認する."""
    grid = RectGrid(3, 3)
    # 短い経路: (2,0) -> (1,0) -> (0,0) (長さ 3)
    grid.link((0, 0), (1, 0))
    grid.link((1, 0), (2, 0))
    # 長い迂回路: (2,0) -> (2,1) -> (2,2) -> (1,2) -> (0,2) -> (0,1) -> (0,0) (長さ 7)
    # (2,0) の linked_neighbors は下 (2,1) が左 (1,0) より先頭のため、DFS では長経路になる
    grid.link((0, 0), (0, 1))
    grid.link((0, 1), (0, 2))
    grid.link((0, 2), (1, 2))
    grid.link((1, 2), (2, 2))
    grid.link((2, 2), (2, 1))
    grid.link((2, 1), (2, 0))
    solver = ShortestPathSolver()

    path = solver.solve(grid, (2, 0), (0, 0))

    assert path == [(2, 0), (1, 0), (0, 0)]


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
def test_solver_solves_generated_perfect_maze(generator: Generator) -> None:
    """各生成器で作った完全迷路の左上から右下まで妥当な経路を解けることを確認する."""
    grid = RectGrid(12, 10)
    generator.generate(grid, rng=random.Random(2026))
    solver = ShortestPathSolver()
    start = (0, 0)
    goal = (11, 9)

    path = solver.solve(grid, start, goal)

    _assert_valid_path(grid, path, start, goal)


def test_solver_unreachable_raises_no_path_error() -> None:
    """未接続セルをゴールに指定した場合に NoPathError を送出することを確認する."""
    grid = RectGrid(3, 1)
    grid.link((0, 0), (1, 0))
    solver = ShortestPathSolver()

    with pytest.raises(NoPathError):
        solver.solve(grid, (0, 0), (2, 0))


def test_solver_unreachable_with_cycle_terminates_and_raises_no_path_error() -> None:
    """閉路を含む連結成分から到達不能セルへ探索しても無限ループせず NoPathError になることを確認する."""
    grid = RectGrid(3, 2)
    # 左側 2x2 に 4 セルの閉路を形成し、右端 (2, 0) は孤立させる
    grid.link((0, 0), (1, 0))
    grid.link((1, 0), (1, 1))
    grid.link((1, 1), (0, 1))
    grid.link((0, 1), (0, 0))
    solver = ShortestPathSolver()

    with pytest.raises(NoPathError):
        solver.solve(grid, (0, 0), (2, 0))


@pytest.mark.parametrize(
    ("start", "goal"),
    [
        ((-1, 0), (1, 1)),  # start のみ範囲外
        ((0, 0), (3, 1)),  # goal のみ範囲外
        ((5, 5), (0, 0)),  # start 範囲外（別パターン）
        ((5, 5), (5, 5)),  # start == goal かつ両方範囲外
    ],
)
def test_solver_out_of_bounds_raises_value_error(
    start: tuple[int, int],
    goal: tuple[int, int],
) -> None:
    """start または goal が範囲外の場合に ValueError を送出することを確認する."""
    grid = RectGrid(2, 2)
    solver = ShortestPathSolver()

    with pytest.raises(ValueError):
        solver.solve(grid, start, goal)


def test_solver_empty_grid_raises_value_error(empty_graph_grid: Grid[str]) -> None:
    """空グリッドに対して solve を呼んだ場合に ValueError を送出することを確認する."""
    solver = ShortestPathSolver()

    with pytest.raises(ValueError):
        solver.solve(empty_graph_grid, "A", "A")


def test_solver_works_with_custom_abstract_grid(
    braided_graph_grid: Grid[str],
) -> None:
    """RectGrid 以外の任意 Grid[str] でもループ付きグラフの最短経路を求めることを確認する."""
    solver = ShortestPathSolver()

    path = solver.solve(braided_graph_grid, "A", "E")

    assert path == ["A", "C", "E"]
