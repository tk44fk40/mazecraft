"""Randomized Kruskal（Union-Find）による迷路生成アルゴリズム."""

import random
from collections.abc import Hashable, Sequence

from mazecraft.core.grid import Grid


class _UnionFind[CellT: Hashable]:
    """経路圧縮およびランク結合を用いた素集合データ構造."""

    def __init__(self, elements: Sequence[CellT]) -> None:
        """全要素を個別の単集合として初期化する.

        Args:
            elements: 管理対象の要素シーケンス。
        """
        self._parent: dict[CellT, CellT] = {elem: elem for elem in elements}
        self._rank: dict[CellT, int] = dict.fromkeys(elements, 0)

    def find(self, item: CellT) -> CellT:
        """要素が属する集合の代表元を反復経路圧縮で返す.

        Args:
            item: 検索対象の要素。

        Returns:
            代表元の要素。
        """
        root = item
        while self._parent[root] != root:
            root = self._parent[root]

        current = item
        while self._parent[current] != root:
            nxt = self._parent[current]
            self._parent[current] = root
            current = nxt
        return root

    def union(self, a: CellT, b: CellT) -> bool:
        """2要素の集合を統合する.

        Args:
            a: 要素1。
            b: 要素2。

        Returns:
            異なる集合を新たに統合した場合は True、既に同集合なら False。
        """
        root_a = self.find(a)
        root_b = self.find(b)
        if root_a == root_b:
            return False

        rank_a = self._rank[root_a]
        rank_b = self._rank[root_b]
        if rank_a < rank_b:
            self._parent[root_a] = root_b
        elif rank_a > rank_b:
            self._parent[root_b] = root_a
        else:
            self._parent[root_b] = root_a
            self._rank[root_a] = rank_a + 1
        return True


class KruskalGenerator:
    """Randomized Kruskal（Union-Find を用いた均質構造）迷路生成器."""

    name: str = "kruskal"
    description: str = "Randomized Kruskal（Union-Find による均質な迷路）"

    def generate[CellT: Hashable](
        self,
        grid: Grid[CellT],
        *,
        rng: random.Random,
    ) -> None:
        """全隣接エッジをシャッフルし Union-Find で閉路を避けつつ完全迷路を生成する.

        Args:
            grid: 通路を掘る対象グリッド。
            rng: 再現性確保のための局所乱数生成器。
        """
        cells = grid.cells()
        if len(cells) <= 1:
            return

        cell_index: dict[CellT, int] = {cell: idx for idx, cell in enumerate(cells)}
        edges: list[tuple[CellT, CellT]] = [
            (cell, neighbor)
            for cell in cells
            for neighbor in grid.neighbors(cell)
            if cell_index[cell] < cell_index[neighbor]
        ]
        rng.shuffle(edges)

        union_find = _UnionFind(cells)
        target_edges = len(cells) - 1
        linked_edges = 0
        for a, b in edges:
            if union_find.union(a, b):
                grid.link(a, b)
                linked_edges += 1
                if linked_edges == target_edges:
                    break
