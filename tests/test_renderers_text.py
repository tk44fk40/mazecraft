"""テキストレンダラー（TextRenderer）の単体テスト."""

import random

import pytest

from mazecraft.core import Maze, RectGrid
from mazecraft.generators import KruskalGenerator
from mazecraft.renderers import Renderer, TextRenderer
from mazecraft.solvers import ShortestPathSolver


@pytest.mark.parametrize("marker", ["", "**", "abc", "\n", "\t"])
def test_text_renderer_invalid_solution_marker_raises_value_error(marker: str) -> None:
    """solution_marker が印刷可能な1文字でない場合に ValueError を送出することを確認する."""
    with pytest.raises(ValueError):
        TextRenderer(solution_marker=marker)


def test_text_renderer_1x1_closed_entrances() -> None:
    """1x1 迷路を open_entrances=False で完全閉鎖ボックスとして描画することを確認する."""
    maze = Maze(grid=RectGrid(1, 1), algorithm="custom")
    renderer = TextRenderer(open_entrances=False)

    rendered = renderer.render(maze)

    assert rendered == "\n".join(
        [
            "┌───┐",
            "│   │",
            "└───┘",
        ]
    )


def test_text_renderer_1x1_open_entrances() -> None:
    """1x1 迷路を open_entrances=True で左右開口および1点解答として描画することを確認する."""
    maze = Maze(grid=RectGrid(1, 1), algorithm="custom")
    renderer = TextRenderer(open_entrances=True)

    rendered = renderer.render(maze, solution=[(0, 0)])

    assert rendered == "\n".join(
        [
            "╶───╴",
            "  ·  ",
            "╶───╴",
        ]
    )


def test_text_renderer_open_cross_and_vertical_pass_junctions() -> None:
    """内部が完全開放された 2x2 グリッドで空白格子点と縦通し格子点を確認する."""
    grid = RectGrid(2, 2)
    grid.link((0, 0), (1, 0))
    grid.link((0, 1), (1, 1))
    grid.link((0, 0), (0, 1))
    grid.link((1, 0), (1, 1))
    maze = Maze(grid=grid, algorithm="custom")
    renderer = TextRenderer(open_entrances=False)

    rendered = renderer.render(maze)

    assert rendered == "\n".join(
        [
            "┌───────┐",
            "│       │",
            "│       │",
            "│       │",
            "└───────┘",
        ]
    )


def test_text_renderer_2x2_maze_box_drawing_and_solution() -> None:
    """2x2 迷路の罫線接続と解答経路マーカーが正確に描画されることを確認する."""
    grid = RectGrid(2, 2)
    # 経路: (0,0) -> (1,0) -> (1,1) と分岐 (0,0) -> (0,1)
    # (0,1) と (1,1) の間だけ内部縦壁が残る
    grid.link((0, 0), (1, 0))
    grid.link((1, 0), (1, 1))
    grid.link((0, 0), (0, 1))
    maze = Maze(grid=grid, algorithm="custom")
    renderer = TextRenderer(open_entrances=True)

    rendered = renderer.render(maze, solution=[(0, 0), (1, 0), (1, 1)])

    assert rendered == "\n".join(
        [
            "╶───────┐",
            "  ·   · │",
            "╷   ╷   ╵",
            "│   │ ·  ",
            "└───┴───╴",
        ]
    )


def test_text_renderer_3x3_all_wall_junction_characters() -> None:
    """内部壁がすべて残る 3x3 グリッドで ┼/┬/┴/├/┤ 罫線が描画されることを確認する."""
    maze = Maze(grid=RectGrid(3, 3), algorithm="custom")
    renderer = TextRenderer(open_entrances=False)

    rendered = renderer.render(maze)

    assert rendered == "\n".join(
        [
            "┌───┬───┬───┐",
            "│   │   │   │",
            "├───┼───┼───┤",
            "│   │   │   │",
            "├───┼───┼───┤",
            "│   │   │   │",
            "└───┴───┴───┘",
        ]
    )


def test_text_renderer_custom_solution_marker() -> None:
    """カスタム solution_marker が経路セル中央に反映されることを確認する."""
    grid = RectGrid(2, 1)
    grid.link((0, 0), (1, 0))
    maze = Maze(grid=grid, algorithm="custom")
    renderer = TextRenderer(open_entrances=False, solution_marker="*")

    rendered = renderer.render(maze, solution=[(0, 0), (1, 0)])

    assert rendered == "\n".join(
        [
            "┌───────┐",
            "│ *   * │",
            "└───────┘",
        ]
    )


@pytest.mark.parametrize("solution", [None, []])
def test_text_renderer_no_marker_when_solution_absent_or_empty(
    solution: list[tuple[int, int]] | None,
) -> None:
    """solution が None または空シーケンスの場合にマーカーが含まれないことを確認する."""
    maze = Maze(grid=RectGrid(2, 2), algorithm="custom")
    renderer = TextRenderer(solution_marker="*")

    rendered = renderer.render(maze, solution=solution)

    assert "*" not in rendered


def test_text_renderer_interior_start_goal_does_not_open_outer_walls() -> None:
    """start/goal が内側セルの場合、open_entrances=True でも外周が開口しないことを確認する."""
    grid = RectGrid(3, 3)
    maze = Maze(grid=grid, algorithm="custom", start=(1, 1), goal=(1, 1))
    open_rendered = TextRenderer(open_entrances=True).render(maze)
    closed_rendered = TextRenderer(open_entrances=False).render(maze)

    assert open_rendered == closed_rendered


def test_text_renderer_out_of_bounds_solution_raises_value_error() -> None:
    """solution に範囲外座標が含まれる場合 ValueError を送出することを確認する."""
    maze = Maze(grid=RectGrid(2, 2), algorithm="custom")
    renderer = TextRenderer()

    with pytest.raises(ValueError):
        renderer.render(maze, solution=[(-1, 0)])


def test_text_renderer_protocol_conformance_and_dimensions() -> None:
    """TextRenderer が Renderer プロトコルを満たし期待通りの行数・列数で出力することを確認する."""
    grid = RectGrid(7, 5)
    KruskalGenerator().generate(grid, rng=random.Random(99))
    maze = Maze(grid=grid, algorithm="kruskal", seed=99)
    solution = ShortestPathSolver().solve(grid, maze.start, maze.goal)
    renderer: Renderer = TextRenderer()

    rendered = renderer.render(maze, solution=solution)
    lines = rendered.splitlines()

    assert len(lines) == 2 * grid.height + 1
    assert all(len(line) == 4 * grid.width + 1 for line in lines)
    assert rendered.count("·") == len(solution)
