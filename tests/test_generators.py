"""迷路生成アルゴリズムおよびレジストリの単体テスト."""

import random
from collections import deque
from collections.abc import Hashable

import pytest

from mazecraft.core import Grid, RectGrid
from mazecraft.errors import UnknownAlgorithmError
from mazecraft.generators import (
    AlgorithmInfo,
    BacktrackerGenerator,
    Generator,
    KruskalGenerator,
    get_generator,
    list_algorithms,
    register_generator,
)
from mazecraft.generators import registry as registry_module


class _DummyGenerator:
    """レジストリ登録テスト用のダミー生成器."""

    name: str = "dummy"
    description: str = "テスト用ダミー生成器"

    def generate[CellT: Hashable](
        self,
        grid: Grid[CellT],
        *,
        rng: random.Random,
    ) -> None:
        """何もしないダミー生成処理."""
        _ = (grid, rng)


class _DummyGeneratorV2:
    """レジストリ上書きテスト用の同名ダミー生成器."""

    name: str = "dummy"
    description: str = "上書きテスト用ダミー生成器"

    def generate[CellT: Hashable](
        self,
        grid: Grid[CellT],
        *,
        rng: random.Random,
    ) -> None:
        """何もしないダミー生成処理."""
        _ = (grid, rng)


class _AlphaGenerator:
    """名前昇順ソート確認用（先頭配置）のダミー生成器."""

    name: str = "aaa"
    description: str = "ソート順確認用ダミー生成器"

    def generate[CellT: Hashable](
        self,
        grid: Grid[CellT],
        *,
        rng: random.Random,
    ) -> None:
        """何もしないダミー生成処理."""
        _ = (grid, rng)


class _BlankNameGenerator:
    """空名バリデーション確認用のダミー生成器."""

    name: str = "   "
    description: str = "空名テスト用生成器"

    def generate[CellT: Hashable](
        self,
        grid: Grid[CellT],
        *,
        rng: random.Random,
    ) -> None:
        """何もしないダミー生成処理."""
        _ = (grid, rng)


def _assert_perfect_maze[CellT: Hashable](grid: Grid[CellT]) -> None:
    """グリッドが連結かつ無向辺数 |V|-1 の完全迷路（全域木）であることを検証する."""
    all_cells = list(grid.cells())
    assert len(all_cells) >= 1

    # 全エッジの無向対称性と総辺数 (|V| - 1) を確認
    directed_edges = 0
    for cell in all_cells:
        for neighbor in grid.linked_neighbors(cell):
            assert grid.is_linked(cell, neighbor)
            assert grid.is_linked(neighbor, cell)
            directed_edges += 1

    assert directed_edges % 2 == 0
    assert directed_edges // 2 == len(all_cells) - 1

    # 始点セルから全セルへ到達可能（連結性）であることを BFS で確認
    visited: set[CellT] = {all_cells[0]}
    queue: deque[CellT] = deque([all_cells[0]])
    while queue:
        current = queue.popleft()
        for neighbor in grid.linked_neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    assert len(visited) == len(all_cells)


def test_builtin_algorithms_registered_and_sorted() -> None:
    """組み込みアルゴリズム dfs / kruskal が初期登録され昇順取得できることを確認する."""
    algorithms = list_algorithms()

    assert [info.name for info in algorithms] == ["dfs", "kruskal"]
    assert all(isinstance(info, AlgorithmInfo) for info in algorithms)
    assert all(len(info.description) > 0 for info in algorithms)
    assert isinstance(get_generator("dfs"), BacktrackerGenerator)
    assert isinstance(get_generator("kruskal"), KruskalGenerator)


def test_get_generator_unknown_raises_unknown_algorithm_error() -> None:
    """未登録アルゴリズム名を指定した場合に UnknownAlgorithmError になることを確認する."""
    with pytest.raises(UnknownAlgorithmError):
        get_generator("nonexistent")


def test_register_generator_and_overwrite(monkeypatch: pytest.MonkeyPatch) -> None:
    """カスタム登録・重複拒否・上書き許可・名前昇順ソート・空名拒否を確認する."""
    # グローバルレジストリを汚染しないようテスト中のみコピーへ差し替える
    monkeypatch.setattr(
        registry_module,
        "_REGISTRY",
        dict(registry_module._REGISTRY),
    )
    dummy = _DummyGenerator()
    dummy_v2 = _DummyGeneratorV2()

    register_generator(dummy)
    assert get_generator("dummy") is dummy

    with pytest.raises(ValueError):
        register_generator(dummy_v2)

    register_generator(dummy_v2, overwrite=True)
    assert get_generator("dummy") is dummy_v2

    # 後から辞書順最小の "aaa" を登録し、list_algorithms が昇順整列することを確認
    register_generator(_AlphaGenerator())
    assert [info.name for info in list_algorithms()] == [
        "aaa",
        "dfs",
        "dummy",
        "kruskal",
    ]

    with pytest.raises(ValueError):
        register_generator(_BlankNameGenerator())


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
@pytest.mark.parametrize(("width", "height"), [(1, 1), (1, 5), (5, 1), (10, 8)])
def test_generator_produces_perfect_maze(
    generator: Generator,
    width: int,
    height: int,
) -> None:
    """各生成器が境界サイズ（1x1・1行・1列）を含む全サイズで完全迷路を作ることを確認する."""
    grid = RectGrid(width, height)

    generator.generate(grid, rng=random.Random(42))

    _assert_perfect_maze(grid)


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
def test_generator_seed_reproducibility_and_variation(generator: Generator) -> None:
    """同一シードで完全同一の迷路を再現し、異なるシードでは別構造になることを確認する."""
    grid_a = RectGrid(10, 10)
    grid_b = RectGrid(10, 10)
    grid_c = RectGrid(10, 10)

    generator.generate(grid_a, rng=random.Random(1234))
    generator.generate(grid_b, rng=random.Random(1234))
    generator.generate(grid_c, rng=random.Random(5678))

    edges_a = {cell: grid_a.linked_neighbors(cell) for cell in grid_a.cells()}
    edges_b = {cell: grid_b.linked_neighbors(cell) for cell in grid_b.cells()}
    edges_c = {cell: grid_c.linked_neighbors(cell) for cell in grid_c.cells()}

    assert edges_a == edges_b
    assert edges_a != edges_c


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
def test_generator_does_not_mutate_global_random_state(generator: Generator) -> None:
    """迷路生成が Python グローバル乱数ジェネレーターの状態を変更しないことを確認する."""
    saved_state = random.getstate()
    try:
        random.seed(999)
        expected = [random.random() for _ in range(5)]

        random.seed(999)
        grid = RectGrid(8, 8)
        generator.generate(grid, rng=random.Random(7))
        actual = [random.random() for _ in range(5)]

        assert actual == expected
    finally:
        # テスト自体の random.seed() による他テストへの副作用を復元
        random.setstate(saved_state)


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
@pytest.mark.parametrize(("width", "height"), [(40, 40), (1, 2500)])
def test_generator_handles_large_grid_without_recursion_error(
    generator: Generator,
    width: int,
    height: int,
) -> None:
    """大規模・長大一本道（1x2500: 深さ > 再帰上限）でも RecursionError にならないことを確認する."""
    grid = RectGrid(width, height)

    generator.generate(grid, rng=random.Random(77))

    _assert_perfect_maze(grid)


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
def test_generator_handles_disconnected_graph(
    generator: Generator,
    disconnected_graph_grid: Grid[str],
) -> None:
    """2連結成分の非連結グラフで各成分に全域森（総辺数 |V|-2 = 3）を構築することを確認する."""
    generator.generate(disconnected_graph_grid, rng=random.Random(5))

    directed_edges = sum(
        len(disconnected_graph_grid.linked_neighbors(cell))
        for cell in disconnected_graph_grid.cells()
    )
    assert directed_edges // 2 == 3
    assert disconnected_graph_grid.is_linked("D", "E") is True


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
def test_generator_handles_empty_grid(
    generator: Generator,
    empty_graph_grid: Grid[str],
) -> None:
    """セル数 0 の空グリッドに対して例外を出さず安全に終了することを確認する."""
    generator.generate(empty_graph_grid, rng=random.Random(0))

    assert list(empty_graph_grid.cells()) == []


@pytest.mark.parametrize("generator", [BacktrackerGenerator(), KruskalGenerator()])
def test_generator_works_with_custom_abstract_grid(
    generator: Generator,
    sample_graph_grid: Grid[str],
) -> None:
    """RectGrid 以外の任意 Grid[str] 実装に対しても完全迷路を生成できることを確認する."""
    generator.generate(sample_graph_grid, rng=random.Random(11))

    _assert_perfect_maze(sample_graph_grid)
