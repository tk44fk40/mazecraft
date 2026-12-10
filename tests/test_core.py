"""コアデータ構造（RectGrid / Maze）の単体テスト."""

import pytest

from mazecraft.core import Coord, Maze, RectGrid


def test_rect_grid_dimensions_and_cells_order() -> None:
    """RectGrid のサイズ属性と cells() の走査順序（y 昇順 → x 昇順）を確認する."""
    grid = RectGrid(3, 2)

    cells = grid.cells()

    assert grid.width == 3
    assert grid.height == 2
    assert cells == (
        (0, 0),
        (1, 0),
        (2, 0),
        (0, 1),
        (1, 1),
        (2, 1),
    )


def test_rect_grid_1x1_boundary_case() -> None:
    """最小サイズ 1x1 グリッドでの隣接・境界判定の境界値挙動を確認する."""
    grid = RectGrid(1, 1)

    assert grid.cells() == ((0, 0),)
    assert grid.neighbors((0, 0)) == []
    assert grid.linked_neighbors((0, 0)) == []
    assert grid.contains((0, 0)) is True
    assert grid.is_boundary((0, 0)) is True


@pytest.mark.parametrize(("width", "height"), [(0, 1), (1, 0), (-2, 3), (3, -1)])
def test_rect_grid_invalid_size_raises_value_error(width: int, height: int) -> None:
    """width または height が 1 未満の場合に ValueError を送出することを確認する."""
    with pytest.raises(ValueError):
        RectGrid(width, height)


def test_rect_grid_contains_and_is_boundary() -> None:
    """範囲内判定 contains と4辺・内側・範囲外の is_boundary 判定を確認する."""
    grid = RectGrid(3, 3)

    assert grid.contains((0, 0)) is True
    assert grid.contains((2, 2)) is True
    assert grid.contains((-1, 0)) is False
    assert grid.contains((0, -1)) is False
    assert grid.contains((3, 0)) is False
    assert grid.contains((0, 3)) is False

    # 四隅・各辺上は外周、中央 (1, 1) のみ内側
    assert grid.is_boundary((0, 0)) is True
    assert grid.is_boundary((1, 0)) is True
    assert grid.is_boundary((2, 1)) is True
    assert grid.is_boundary((1, 2)) is True
    assert grid.is_boundary((1, 1)) is False

    with pytest.raises(ValueError):
        grid.is_boundary((3, 1))


def test_rect_grid_neighbors_ordering() -> None:
    """角・辺・中央セルの neighbors が上・右・下・左の決定論的順序で返ることを確認する."""
    grid = RectGrid(3, 3)

    corner = grid.neighbors((0, 0))
    edge = grid.neighbors((1, 0))
    center = grid.neighbors((1, 1))

    assert corner == [(1, 0), (0, 1)]
    assert edge == [(2, 0), (1, 1), (0, 0)]
    assert center == [(1, 0), (2, 1), (1, 2), (0, 1)]


def test_rect_grid_link_unlink_and_is_linked() -> None:
    """link / unlink の無向性・冪等性および is_linked / linked_neighbors の連動を確認する."""
    grid = RectGrid(3, 3)
    a: Coord = (1, 1)
    b: Coord = (2, 1)

    assert grid.is_linked(a, b) is False
    assert grid.is_linked(b, a) is False

    # 同一ペアへの重複 link は冪等であること
    grid.link(a, b)
    grid.link(a, b)

    assert grid.is_linked(a, b) is True
    assert grid.is_linked(b, a) is True
    assert grid.linked_neighbors(a) == [b]
    assert grid.linked_neighbors(b) == [a]

    # 未接続状態での unlink は例外を出さず何もしないこと
    grid.unlink(a, b)
    grid.unlink(a, b)

    assert grid.is_linked(a, b) is False
    assert grid.is_linked(b, a) is False
    assert grid.linked_neighbors(a) == []
    assert grid.linked_neighbors(b) == []


def test_rect_grid_linked_neighbors_keeps_deterministic_order() -> None:
    """接続順に依らず linked_neighbors が上・右・下・左の決定論的順序で返ることを確認する."""
    grid = RectGrid(3, 3)

    # 左 → 上 の逆順で接続しても 上 → 左 の順で返ること
    grid.link((1, 1), (0, 1))
    grid.link((1, 1), (1, 0))

    assert grid.linked_neighbors((1, 1)) == [(1, 0), (0, 1)]


def test_rect_grid_is_linked_non_adjacent_in_bounds_returns_false() -> None:
    """範囲内の非隣接セル・同一セルに対する is_linked が False を返すことを確認する."""
    grid = RectGrid(3, 3)

    assert grid.is_linked((0, 0), (2, 2)) is False
    assert grid.is_linked((1, 1), (1, 1)) is False


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ((0, 0), (1, 1)),  # 斜め（非4近傍）
        ((0, 0), (2, 0)),  # 2マス離れ
        ((1, 1), (1, 1)),  # 同一セル
        ((-1, 0), (0, 0)),  # 始点が範囲外
        ((2, 2), (3, 2)),  # 終点が範囲外
    ],
)
def test_rect_grid_link_and_unlink_invalid_pairs_raise_value_error(
    a: Coord,
    b: Coord,
) -> None:
    """非隣接または範囲外セルペアへの link / unlink が ValueError になることを確認する."""
    grid = RectGrid(3, 3)

    with pytest.raises(ValueError):
        grid.link(a, b)

    with pytest.raises(ValueError):
        grid.unlink(a, b)


def test_rect_grid_out_of_bounds_queries_raise_value_error() -> None:
    """範囲外セルへの参照系メソッドがすべて ValueError を送出することを確認する."""
    grid = RectGrid(2, 2)

    with pytest.raises(ValueError):
        grid.neighbors((2, 0))

    with pytest.raises(ValueError):
        grid.linked_neighbors((0, -1))

    with pytest.raises(ValueError):
        grid.is_linked((-1, 0), (0, 0))

    with pytest.raises(ValueError):
        grid.is_linked((0, 0), (2, 0))


def test_maze_defaults_and_custom_metadata() -> None:
    """Maze のデフォルト start/goal（左上〜右下）と明示指定メタデータの保持を確認する."""
    grid = RectGrid(4, 3)

    default_maze = Maze(grid=grid, algorithm="dfs")
    custom_maze = Maze(
        grid=grid,
        algorithm="kruskal",
        seed=42,
        start=(1, 0),
        goal=(2, 2),
    )

    assert default_maze.grid is grid
    assert default_maze.algorithm == "dfs"
    assert default_maze.seed is None
    assert default_maze.start == (0, 0)
    assert default_maze.goal == (3, 2)

    assert custom_maze.algorithm == "kruskal"
    assert custom_maze.seed == 42
    assert custom_maze.start == (1, 0)
    assert custom_maze.goal == (2, 2)


def test_maze_1x1_default_start_and_goal() -> None:
    """1x1 グリッドではデフォルトの start と goal がともに (0, 0) になることを確認する."""
    grid = RectGrid(1, 1)

    maze = Maze(grid=grid, algorithm="dfs")

    assert maze.start == (0, 0)
    assert maze.goal == (0, 0)


@pytest.mark.parametrize(
    ("start", "goal"),
    [
        ((-1, 0), (2, 2)),
        ((3, 0), (2, 2)),
        ((0, 0), (3, 2)),
        ((0, 0), (0, -1)),
    ],
)
def test_maze_out_of_bounds_start_or_goal_raises_value_error(
    start: Coord,
    goal: Coord,
) -> None:
    """start または goal がグリッド範囲外の場合に ValueError を送出することを確認する."""
    grid = RectGrid(3, 3)

    with pytest.raises(ValueError):
        Maze(grid=grid, algorithm="dfs", start=start, goal=goal)
