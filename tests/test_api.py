"""トップレベル公開 API およびコンポーネント再エクスポートの単体テスト."""

import itertools
import random
import xml.etree.ElementTree as ET

import pytest

import mazecraft
from mazecraft.core import Maze, RectGrid
from mazecraft.errors import NoPathError, UnknownAlgorithmError
from mazecraft.renderers import SvgRenderer, SvgStyle, TextRenderer

_SVG_NS = "{http://www.w3.org/2000/svg}"


def _count_undirected_edges(grid: RectGrid) -> int:
    """RectGrid 内の無向通路エッジ総数を数える."""
    return sum(len(grid.linked_neighbors(cell)) for cell in grid.cells()) // 2


def test_top_level_exports_available() -> None:
    """設計仕様のファサード関数および主要コンポーネントがトップレベルから参照できることを確認する."""
    expected_symbols = [
        "__version__",
        "generate",
        "solve",
        "render_svg",
        "render_text",
        "list_algorithms",
        "Coord",
        "Grid",
        "RectGrid",
        "Maze",
        "AlgorithmInfo",
        "Generator",
        "BacktrackerGenerator",
        "KruskalGenerator",
        "get_generator",
        "register_generator",
        "Solver",
        "ShortestPathSolver",
        "LineCap",
        "LineJoin",
        "Renderer",
        "SvgRenderer",
        "SvgStyle",
        "TextRenderer",
        "MazecraftError",
        "UnknownAlgorithmError",
        "NoPathError",
    ]
    for symbol in expected_symbols:
        assert hasattr(mazecraft, symbol), f"mazecraft.{symbol} が未公開です"
        assert symbol in mazecraft.__all__


@pytest.mark.parametrize("algorithm", ["dfs", "kruskal"])
def test_generate_creates_perfect_maze(algorithm: str) -> None:
    """各アルゴリズムで生成された迷路が完全迷路かつ正しいメタデータを持つことを確認する."""
    maze = mazecraft.generate(6, 5, algorithm=algorithm, seed=42)
    path = mazecraft.solve(maze)

    assert maze.grid.width == 6
    assert maze.grid.height == 5
    assert maze.algorithm == algorithm
    assert maze.seed == 42
    assert maze.start == (0, 0)
    assert maze.goal == (5, 4)
    # 完全迷路（木構造）は辺数 = 頂点数 - 1
    assert _count_undirected_edges(maze.grid) == 6 * 5 - 1
    assert path[0] == maze.start
    assert path[-1] == maze.goal


def test_generate_is_deterministic_and_does_not_mutate_global_rng() -> None:
    """同一シードで同一迷路を再現し、グローバル乱数状態を変更しないことを確認する."""
    random.seed(999)
    state_before = random.getstate()

    maze_a = mazecraft.generate(8, 7, algorithm="dfs", seed=12345)
    maze_b = mazecraft.generate(8, 7, algorithm="dfs", seed=12345)

    assert random.getstate() == state_before
    assert mazecraft.render_text(maze_a) == mazecraft.render_text(maze_b)


def test_generate_supports_custom_start_goal_and_1x1() -> None:
    """カスタム start/goal 指定および 1x1 境界サイズで正常に生成できることを確認する."""
    custom_maze = mazecraft.generate(4, 3, seed=7, start=(1, 0), goal=(2, 2))
    tiny_maze = mazecraft.generate(1, 1, seed=7)

    assert custom_maze.start == (1, 0)
    assert custom_maze.goal == (2, 2)
    assert tiny_maze.start == (0, 0)
    assert tiny_maze.goal == (0, 0)
    assert mazecraft.solve(tiny_maze) == [(0, 0)]


def test_generate_validation_errors() -> None:
    """不正サイズ・範囲外座標・未登録アルゴリズムで適切な例外が送出されることを確認する."""
    with pytest.raises(ValueError):
        mazecraft.generate(0, 5)
    with pytest.raises(ValueError):
        mazecraft.generate(5, -1)
    with pytest.raises(ValueError):
        mazecraft.generate(3, 3, start=(3, 0))
    with pytest.raises(ValueError):
        mazecraft.generate(3, 3, goal=(0, 3))
    with pytest.raises(UnknownAlgorithmError):
        mazecraft.generate(3, 3, algorithm="nonexistent")


def test_solve_override_start_goal_and_errors() -> None:
    """solve の座標上書き、範囲外エラー、経路なしエラーを検証する."""
    maze = mazecraft.generate(5, 5, algorithm="kruskal", seed=10)
    path = mazecraft.solve(maze, start=(0, 4), goal=(4, 0))

    assert path[0] == (0, 4)
    assert path[-1] == (4, 0)
    for current, nxt in itertools.pairwise(path):
        assert maze.grid.is_linked(current, nxt)

    with pytest.raises(ValueError):
        mazecraft.solve(maze, start=(-1, 0))

    # 通路を一切掘っていないグリッドでは経路が存在せず NoPathError となる
    unlinked_maze = Maze(RectGrid(2, 2), algorithm="manual")
    with pytest.raises(NoPathError):
        mazecraft.solve(unlinked_maze)


def test_render_svg_matches_renderer_and_supports_solution() -> None:
    """render_svg が SvgRenderer と一致し、スタイルと解答経路を反映することを確認する."""
    maze = mazecraft.generate(4, 4, seed=21)
    solution = mazecraft.solve(maze)
    style = SvgStyle(cell_size=20.0, background_color=None, solution_dasharray="4 2")

    svg = mazecraft.render_svg(maze, style=style, solution=solution)
    expected = SvgRenderer(style=style).render(maze, solution=solution)
    root = ET.fromstring(svg)

    assert svg == expected
    assert root.tag == f"{_SVG_NS}svg"
    assert root.find(f"{_SVG_NS}rect") is None
    polyline = root.find(f"{_SVG_NS}polyline")
    assert polyline is not None
    assert polyline.attrib["stroke-dasharray"] == "4 2"


def test_render_text_matches_renderer_and_supports_solution() -> None:
    """render_text が TextRenderer のデフォルト描画と一致し、解答経路を描画することを確認する."""
    maze = mazecraft.generate(4, 3, seed=99)
    solution = mazecraft.solve(maze)

    plain = mazecraft.render_text(maze)
    solved = mazecraft.render_text(maze, solution=solution)

    assert plain == TextRenderer().render(maze)
    assert solved == TextRenderer().render(maze, solution=solution)
    assert "·" not in plain
    assert "·" in solved


def test_render_rejects_out_of_bounds_solution() -> None:
    """render_svg / render_text が範囲外座標を含む solution を拒否することを確認する."""
    maze = mazecraft.generate(2, 2, seed=1)

    with pytest.raises(ValueError):
        mazecraft.render_svg(maze, solution=[(0, 0), (2, 0)])
    with pytest.raises(ValueError):
        mazecraft.render_text(maze, solution=[(0, 0), (0, 2)])


def test_generate_default_seed_and_default_render_svg() -> None:
    """seed=None のデフォルト生成とデフォルト render_svg の基本動作を確認する."""
    random.seed(77)
    state_before = random.getstate()

    maze = mazecraft.generate(4, 3)
    svg = mazecraft.render_svg(maze)

    assert random.getstate() == state_before
    assert maze.seed is None
    assert maze.algorithm == "dfs"
    assert svg == SvgRenderer().render(maze)


def test_list_algorithms_returns_sorted_names() -> None:
    """トップレベル list_algorithms が登録アルゴリズム名の昇順文字列リストを返すことを確認する."""
    names = mazecraft.list_algorithms()

    assert names == sorted(names)
    assert all(isinstance(name, str) for name in names)
    assert "dfs" in names
    assert "kruskal" in names
