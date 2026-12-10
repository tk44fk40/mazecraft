"""Recursive Backtracker（深さ優先探索）による迷路生成アルゴリズム."""

import random
from collections.abc import Hashable

from mazecraft.core.grid import Grid


class BacktrackerGenerator:
    """Recursive Backtracker（反復スタックによる深さ優先探索）迷路生成器."""

    name: str = "dfs"
    description: str = "Recursive Backtracker（深さ優先探索による長い通路の迷路）"

    def generate[CellT: Hashable](
        self,
        grid: Grid[CellT],
        *,
        rng: random.Random,
    ) -> None:
        """明示的スタックを用いた深さ優先探索で完全迷路を生成する.

        Args:
            grid: 通路を掘る対象グリッド。
            rng: 再現性確保のための局所乱数生成器。
        """
        cells = grid.cells()
        if not cells:
            return

        visited: set[CellT] = set()
        while len(visited) < len(cells):
            candidates = (
                cells if not visited else [c for c in cells if c not in visited]
            )
            start = rng.choice(candidates)
            visited.add(start)
            stack: list[CellT] = [start]

            while stack:
                current = stack[-1]
                unvisited = [
                    neighbor
                    for neighbor in grid.neighbors(current)
                    if neighbor not in visited
                ]
                if not unvisited:
                    stack.pop()
                    continue

                nxt = rng.choice(unvisited)
                grid.link(current, nxt)
                visited.add(nxt)
                stack.append(nxt)
