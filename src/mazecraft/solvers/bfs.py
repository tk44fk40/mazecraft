"""幅優先探索（BFS）による最短経路ソルバー."""

from collections import deque
from collections.abc import Hashable

from mazecraft.core.grid import Grid
from mazecraft.errors import NoPathError


def _reconstruct_path[CellT: Hashable](
    parents: dict[CellT, CellT | None],
    goal: CellT,
) -> list[CellT]:
    """親マップからゴールまでの経路を始点順リストとして復元する.

    Args:
        parents: 各セルから探索元の親セルへの辞書。
        goal: 終点セル。

    Returns:
        始点から終点までのセルリスト。
    """
    path: list[CellT] = []
    current: CellT | None = goal
    while current is not None:
        path.append(current)
        current = parents[current]
    path.reverse()
    return path


class ShortestPathSolver:
    """幅優先探索（BFS）により最短経路を求めるソルバー."""

    def solve[CellT: Hashable](
        self,
        grid: Grid[CellT],
        start: CellT,
        goal: CellT,
    ) -> list[CellT]:
        """BFS により start から goal への最短経路を探索する.

        Args:
            grid: 探索対象のグリッド。
            start: スタートセル。
            goal: ゴールセル。

        Returns:
            start から goal までの最短経路セル列（始点・終点を含む）。

        Raises:
            ValueError: start または goal がグリッド内に存在しない場合。
            NoPathError: start から goal への経路が存在しない場合。
        """
        directly_linked = grid.is_linked(start, goal)
        if start == goal:
            return [start]
        if directly_linked:
            return [start, goal]

        queue: deque[CellT] = deque([start])
        parents: dict[CellT, CellT | None] = {start: None}

        while queue:
            current = queue.popleft()
            for neighbor in grid.linked_neighbors(current):
                if neighbor in parents:
                    continue
                parents[neighbor] = current
                if neighbor == goal:
                    return _reconstruct_path(parents, goal)
                queue.append(neighbor)

        raise NoPathError(f"経路が見つかりません: {start!r} -> {goal!r}")
