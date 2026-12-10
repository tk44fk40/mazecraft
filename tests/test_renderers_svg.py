"""SVG レンダラー（SvgRenderer）の単体テスト."""

import random
import xml.etree.ElementTree as ET

import pytest

from mazecraft.core import Maze, RectGrid
from mazecraft.generators import BacktrackerGenerator
from mazecraft.renderers import Renderer, SvgRenderer, SvgStyle
from mazecraft.solvers import ShortestPathSolver

SVG_NS = "http://www.w3.org/2000/svg"
NS = {"svg": SVG_NS}


def _parse_svg(svg_text: str) -> ET.Element:
    """SVG 文字列を XML としてパースしルート要素を返す."""
    return ET.fromstring(svg_text)


def _extract_wall_segments(
    root: ET.Element,
) -> set[tuple[float, float, float, float]]:
    """壁グループ内の全 <line> 要素を (x1, y1, x2, y2) の集合として抽出する."""
    return {
        (
            float(line.attrib["x1"]),
            float(line.attrib["y1"]),
            float(line.attrib["x2"]),
            float(line.attrib["y2"]),
        )
        for line in root.findall("svg:g/svg:line", NS)
    }


def _make_open_3x3_maze(
    *,
    start: tuple[int, int] = (0, 0),
    goal: tuple[int, int] = (2, 2),
) -> Maze:
    """内部壁が存在しない 3x3 迷路を生成する（外周開口テスト用）."""
    grid = RectGrid(3, 3)
    for y in range(3):
        for x in range(3):
            if x + 1 < 3:
                grid.link((x, y), (x + 1, y))
            if y + 1 < 3:
                grid.link((x, y), (x, y + 1))
    return Maze(grid=grid, algorithm="custom", seed=None, start=start, goal=goal)


def test_svg_renderer_produces_valid_svg_root_and_dimensions() -> None:
    """妥当な SVG 1.1 ルート要素とサイズ属性が計算通りに生成されることを確認する."""
    maze = Maze(grid=RectGrid(4, 3), algorithm="custom")
    style = SvgStyle(cell_size=20.0, padding=10.0)
    renderer = SvgRenderer(style=style)

    root = _parse_svg(renderer.render(maze))

    assert renderer.style == style
    assert root.tag == f"{{{SVG_NS}}}svg"
    # width = 4*20 + 2*10 = 100, height = 3*20 + 2*10 = 80
    assert root.attrib["width"] == "100"
    assert root.attrib["height"] == "80"
    assert root.attrib["viewBox"] == "0 0 100 80"


def test_svg_renderer_applies_style_and_background_rect() -> None:
    """背景 rect と壁グループのスタイル属性および padding オフセットが反映されることを確認する."""
    maze = Maze(grid=RectGrid(1, 1), algorithm="custom")
    style = SvgStyle(
        cell_size=20.0,
        wall_width=3.5,
        wall_color="#223344",
        background_color="#f5f5f5",
        padding=5.0,
        line_cap="butt",
        line_join="bevel",
        open_entrances=False,
    )
    root = _parse_svg(SvgRenderer(style=style).render(maze))
    rect = root.find("svg:rect", NS)
    wall_group = root.find("svg:g", NS)

    assert rect is not None
    assert (rect.attrib["x"], rect.attrib["y"]) == ("0", "0")
    assert (rect.attrib["width"], rect.attrib["height"]) == ("30", "30")
    assert rect.attrib["fill"] == "#f5f5f5"
    assert wall_group is not None
    assert wall_group.attrib["stroke"] == "#223344"
    assert wall_group.attrib["stroke-width"] == "3.5"
    assert wall_group.attrib["stroke-linecap"] == "butt"
    assert wall_group.attrib["stroke-linejoin"] == "bevel"
    assert wall_group.attrib["fill"] == "none"
    # padding=5, cell_size=20 の 1x1 ボックス座標 (5,5)-(25,25)
    assert _extract_wall_segments(root) == {
        (5.0, 5.0, 25.0, 5.0),
        (5.0, 25.0, 25.0, 25.0),
        (5.0, 5.0, 5.0, 25.0),
        (25.0, 5.0, 25.0, 25.0),
    }


def test_svg_renderer_transparent_background_omits_rect() -> None:
    """background_color=None のとき背景 <rect> が出力されないことを確認する."""
    maze = Maze(grid=RectGrid(2, 2), algorithm="custom")
    root = _parse_svg(SvgRenderer(style=SvgStyle(background_color=None)).render(maze))

    assert root.find("svg:rect", NS) is None


def test_svg_renderer_merges_and_splits_internal_wall_segments() -> None:
    """連続する壁が1本にマージされ、通路で分断される内部壁は正しく分割されることを確認する."""
    grid = RectGrid(3, 2)
    # 上段・下段を横連結し、中央列 (1,0)-(1,1) のみ縦連結する
    # -> 内部水平壁 y=10 は x=0..10 と x=20..30 の2本に分割される
    grid.link((0, 0), (1, 0))
    grid.link((1, 0), (2, 0))
    grid.link((0, 1), (1, 1))
    grid.link((1, 1), (2, 1))
    grid.link((1, 0), (1, 1))
    maze = Maze(grid=grid, algorithm="custom")
    style = SvgStyle(cell_size=10.0, padding=0.0, open_entrances=False)

    root = _parse_svg(SvgRenderer(style=style).render(maze))

    assert _extract_wall_segments(root) == {
        (0.0, 0.0, 30.0, 0.0),  # 上外周（3マス結合）
        (0.0, 20.0, 30.0, 20.0),  # 下外周（3マス結合）
        (0.0, 0.0, 0.0, 20.0),  # 左外周（2マス結合）
        (30.0, 0.0, 30.0, 20.0),  # 右外周（2マス結合）
        (0.0, 10.0, 10.0, 10.0),  # 内部水平壁（左側）
        (20.0, 10.0, 30.0, 10.0),  # 内部水平壁（右側）
    }


_TOP_FULL = (0.0, 0.0, 30.0, 0.0)
_BOTTOM_FULL = (0.0, 30.0, 30.0, 30.0)
_LEFT_FULL = (0.0, 0.0, 0.0, 30.0)
_RIGHT_FULL = (30.0, 0.0, 30.0, 30.0)
_CENTER_H_OPEN = {
    (0.0, 0.0, 10.0, 0.0),
    (20.0, 0.0, 30.0, 0.0),
    (0.0, 30.0, 10.0, 30.0),
    (20.0, 30.0, 30.0, 30.0),
    _LEFT_FULL,
    _RIGHT_FULL,
}


@pytest.mark.parametrize(
    ("start", "goal", "expected_segments"),
    [
        # デフォルト: start=(0,0) 左辺優先 / goal=(2,2) 右辺優先
        (
            (0, 0),
            (2, 2),
            {_TOP_FULL, _BOTTOM_FULL, (0.0, 10.0, 0.0, 30.0), (30.0, 0.0, 30.0, 20.0)},
        ),
        # start=(1,0) 上辺のみ / goal=(1,2) 下辺のみ
        ((1, 0), (1, 2), _CENTER_H_OPEN),
        # start=(2,0) 上辺 > 右辺 / goal=(0,2) 下辺 > 左辺
        (
            (2, 0),
            (0, 2),
            {(0.0, 0.0, 20.0, 0.0), (10.0, 30.0, 30.0, 30.0), _LEFT_FULL, _RIGHT_FULL},
        ),
        # start=(2,2) 右辺 > 下辺 / goal=(0,0) 左辺 > 上辺
        (
            (2, 2),
            (0, 0),
            {_TOP_FULL, _BOTTOM_FULL, (0.0, 10.0, 0.0, 30.0), (30.0, 0.0, 30.0, 20.0)},
        ),
        # start=(1,2) 下辺のみ / goal=(1,0) 上辺のみ
        ((1, 2), (1, 0), _CENTER_H_OPEN),
        # 内側セル同士: 外周は一切開口しない
        ((1, 1), (1, 1), {_TOP_FULL, _BOTTOM_FULL, _LEFT_FULL, _RIGHT_FULL}),
    ],
)
def test_svg_renderer_open_entrances_priority_and_interior(
    start: tuple[int, int],
    goal: tuple[int, int],
    expected_segments: set[tuple[float, float, float, float]],
) -> None:
    """start/goal の外周開口優先順位および内側セル非開口を確認する."""
    maze = _make_open_3x3_maze(start=start, goal=goal)
    style = SvgStyle(cell_size=10.0, padding=0.0, open_entrances=True)

    root = _parse_svg(SvgRenderer(style=style).render(maze))

    assert _extract_wall_segments(root) == expected_segments


def test_svg_renderer_1x1_maze_open_entrances_and_single_point_solution() -> None:
    """1x1 迷路で左右開口と 1 点のみの解答 polyline が描画されることを確認する."""
    maze = Maze(grid=RectGrid(1, 1), algorithm="custom")
    style = SvgStyle(cell_size=10.0, padding=0.0, open_entrances=True)

    root = _parse_svg(SvgRenderer(style=style).render(maze, solution=((0, 0),)))
    polyline = root.find("svg:polyline", NS)

    assert _extract_wall_segments(root) == {
        (0.0, 0.0, 10.0, 0.0),
        (0.0, 10.0, 10.0, 10.0),
    }
    assert polyline is not None
    assert polyline.attrib["points"] == "5,5"


def test_svg_renderer_draws_solution_polyline_and_layer_order() -> None:
    """解答経路がセル中心を結ぶ <polyline> として背景と壁の間に描画されることを確認する."""
    grid = RectGrid(2, 2)
    grid.link((0, 0), (1, 0))
    grid.link((1, 0), (1, 1))
    maze = Maze(grid=grid, algorithm="custom")
    style = SvgStyle(
        cell_size=20.0,
        padding=10.0,
        line_cap="square",
        line_join="miter",
        solution_color="#00aa55",
        solution_dasharray="4 2",
    )

    root = _parse_svg(
        SvgRenderer(style=style).render(maze, solution=[(0, 0), (1, 0), (1, 1)])
    )
    polyline = root.find("svg:polyline", NS)

    assert [child.tag for child in root] == [
        f"{{{SVG_NS}}}rect",
        f"{{{SVG_NS}}}polyline",
        f"{{{SVG_NS}}}g",
    ]
    assert polyline is not None
    assert polyline.attrib["points"] == "20,20 40,20 40,40"
    assert polyline.attrib["stroke"] == "#00aa55"
    assert polyline.attrib["stroke-width"] == "5"
    assert polyline.attrib["stroke-dasharray"] == "4 2"
    assert polyline.attrib["stroke-linecap"] == "square"
    assert polyline.attrib["stroke-linejoin"] == "miter"
    assert polyline.attrib["fill"] == "none"


def test_svg_renderer_solution_explicit_width_and_no_dasharray() -> None:
    """solution_width 明示時と solution_dasharray=None 時の属性を確認する."""
    maze = Maze(grid=RectGrid(2, 1), algorithm="custom")
    style = SvgStyle(cell_size=20.0, padding=0.0, solution_width=7.5)

    root = _parse_svg(SvgRenderer(style=style).render(maze, solution=[(0, 0), (1, 0)]))
    polyline = root.find("svg:polyline", NS)

    assert polyline is not None
    assert polyline.attrib["stroke-width"] == "7.5"
    assert "stroke-dasharray" not in polyline.attrib


@pytest.mark.parametrize("solution", [None, []])
def test_svg_renderer_omits_polyline_when_solution_absent_or_empty(
    solution: list[tuple[int, int]] | None,
) -> None:
    """solution が None または空シーケンスの場合に <polyline> を出力しないことを確認する."""
    maze = Maze(grid=RectGrid(2, 2), algorithm="custom")

    root = _parse_svg(SvgRenderer().render(maze, solution=solution))

    assert root.find("svg:polyline", NS) is None


def test_svg_renderer_out_of_bounds_solution_raises_value_error() -> None:
    """solution にグリッド範囲外の座標が含まれる場合 ValueError を送出することを確認する."""
    maze = Maze(grid=RectGrid(2, 2), algorithm="custom")

    with pytest.raises(ValueError):
        SvgRenderer().render(maze, solution=[(0, 0), (2, 0)])


def test_svg_renderer_protocol_conformance_and_generated_maze() -> None:
    """SvgRenderer が Renderer プロトコルを満たし生成済み迷路を描画できることを確認する."""
    grid = RectGrid(8, 6)
    BacktrackerGenerator().generate(grid, rng=random.Random(42))
    maze = Maze(grid=grid, algorithm="dfs", seed=42)
    solution = ShortestPathSolver().solve(grid, maze.start, maze.goal)
    renderer: Renderer = SvgRenderer()

    root = _parse_svg(renderer.render(maze, solution=solution))

    assert root.tag == f"{{{SVG_NS}}}svg"
    assert root.find("svg:polyline", NS) is not None
    assert len(root.findall("svg:g/svg:line", NS)) > 0
