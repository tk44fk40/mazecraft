"""テストスイート共通のフィクスチャおよびカスタムグリッド定義."""

from collections.abc import Sequence

import pytest

from mazecraft.core import Grid


class _GraphGrid:
    """テスト用の非正方形カスタムグラフグリッド実装（Grid[str] 適合）."""

    def __init__(self, adjacency: dict[str, list[str]]) -> None:
        """隣接リストから無向グラフグリッドを初期化する."""
        self._cells: tuple[str, ...] = tuple(adjacency.keys())
        self._neighbors: dict[str, tuple[str, ...]] = {
            node: tuple(nbrs) for node, nbrs in adjacency.items()
        }
        self._links: dict[str, set[str]] = {node: set() for node in self._cells}

    def cells(self) -> Sequence[str]:
        """全ノードを登録順で返す."""
        return self._cells

    def neighbors(self, cell: str) -> Sequence[str]:
        """指定ノードの隣接ノード一覧を返す."""
        if cell not in self._neighbors:
            raise ValueError(f"Unknown cell: {cell}")
        return self._neighbors[cell]

    def link(self, a: str, b: str) -> None:
        """隣接する2ノードを無向接続する."""
        if a not in self._neighbors or b not in self._neighbors[a]:
            raise ValueError(f"Cells are not adjacent: {a}, {b}")
        self._links[a].add(b)
        self._links[b].add(a)

    def unlink(self, a: str, b: str) -> None:
        """隣接する2ノードの接続を解除する."""
        if a not in self._neighbors or b not in self._neighbors[a]:
            raise ValueError(f"Cells are not adjacent: {a}, {b}")
        self._links[a].discard(b)
        self._links[b].discard(a)

    def is_linked(self, a: str, b: str) -> bool:
        """2ノード間が接続されているか判定する."""
        if a not in self._neighbors or b not in self._neighbors:
            raise ValueError(f"Unknown cell: {a} or {b}")
        return b in self._links[a]

    def linked_neighbors(self, cell: str) -> Sequence[str]:
        """指定ノードと接続済みの隣接ノードを隣接定義順で返す."""
        if cell not in self._neighbors:
            raise ValueError(f"Unknown cell: {cell}")
        return [nbr for nbr in self._neighbors[cell] if nbr in self._links[cell]]


@pytest.fixture
def empty_graph_grid() -> Grid[str]:
    """セル数 0 の空グラフグリッドを返す."""
    return _GraphGrid({})


@pytest.fixture
def disconnected_graph_grid() -> Grid[str]:
    """2つの連結成分（A-B-C と D-E）からなる非連結グラフグリッドを返す."""
    return _GraphGrid(
        {
            "A": ["B", "C"],
            "B": ["A", "C"],
            "C": ["A", "B"],
            "D": ["E"],
            "E": ["D"],
        }
    )


@pytest.fixture
def sample_graph_grid() -> Grid[str]:
    """正方形グリッド以外の一般グラフ（4頂点ダイヤ構造）を返す."""
    return _GraphGrid(
        {
            "A": ["B", "C"],
            "B": ["A", "C", "D"],
            "C": ["A", "B", "D"],
            "D": ["B", "C"],
        }
    )


@pytest.fixture
def braided_graph_grid() -> Grid[str]:
    """長短2経路を持つループ付き一般グラフ（長経路 A-B-D-E が探索先頭）を返す."""
    graph = _GraphGrid(
        {
            "A": ["B", "C"],
            "B": ["A", "D"],
            "C": ["A", "E"],
            "D": ["B", "E"],
            "E": ["C", "D"],
        }
    )
    # 長経路 (4ノード): A -> B -> D -> E（隣接順で B が先頭）
    graph.link("A", "B")
    graph.link("B", "D")
    graph.link("D", "E")
    # 短経路 (3ノード): A -> C -> E
    graph.link("A", "C")
    graph.link("C", "E")
    return graph
