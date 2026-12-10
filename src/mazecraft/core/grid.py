"""迷路のグリッド抽象プロトコルおよび2D正方形グリッド実装."""

from collections.abc import Hashable, Sequence
from typing import Protocol

from mazecraft.core.types import Coord

_CARDINAL_OFFSETS: tuple[tuple[int, int], ...] = (
    (0, -1),  # 上
    (1, 0),  # 右
    (0, 1),  # 下
    (-1, 0),  # 左
)


class Grid[CellT: Hashable](Protocol):
    """迷路のセル集合と無向接続関係を表現する抽象グリッドプロトコル."""

    def cells(self) -> Sequence[CellT]:
        """グリッド内の全セルを決定論的順序で返す.

        Returns:
            全セルのシーケンス。
        """
        ...

    def neighbors(self, cell: CellT) -> Sequence[CellT]:
        """指定セルの隣接セル一覧（接続有無を問わない）を決定論的順序で返す.

        Args:
            cell: 対象セル。

        Returns:
            隣接セルのシーケンス。

        Raises:
            ValueError: cell がグリッド範囲外の場合。
        """
        ...

    def link(self, a: CellT, b: CellT) -> None:
        """隣接する2セル間を通路で無向接続する.

        Args:
            a: 接続元セル。
            b: 接続先セル。

        Raises:
            ValueError: セルが範囲外または隣接していない場合。
        """
        ...

    def unlink(self, a: CellT, b: CellT) -> None:
        """隣接する2セル間の接続を無向解除する.

        未接続の場合は何も行わない。

        Args:
            a: 対象セル1。
            b: 対象セル2。

        Raises:
            ValueError: セルが範囲外または隣接していない場合。
        """
        ...

    def is_linked(self, a: CellT, b: CellT) -> bool:
        """2セル間が通路で接続されているか判定する.

        Args:
            a: 対象セル1。
            b: 対象セル2。

        Returns:
            接続されていれば True、そうでなければ False。

        Raises:
            ValueError: いずれかのセルがグリッド範囲外の場合。
        """
        ...

    def linked_neighbors(self, cell: CellT) -> Sequence[CellT]:
        """指定セルと通路で接続されている隣接セル一覧を決定論的順序で返す.

        Args:
            cell: 対象セル。

        Returns:
            接続済み隣接セルのシーケンス。

        Raises:
            ValueError: cell がグリッド範囲外の場合。
        """
        ...


class RectGrid:
    """2D正方形グリッド（4近傍・無向グラフ実装）."""

    def __init__(self, width: int, height: int) -> None:
        """指定サイズの2D正方形グリッドを初期化する.

        Args:
            width: グリッドの幅（1以上）。
            height: グリッドの高さ（1以上）。

        Raises:
            ValueError: width または height が 1 未満の場合。
        """
        if width < 1 or height < 1:
            raise ValueError(
                f"width と height は 1 以上である必要があります: "
                f"width={width}, height={height}"
            )
        self._width: int = width
        self._height: int = height
        self._cells: tuple[Coord, ...] = tuple(
            (x, y) for y in range(height) for x in range(width)
        )
        self._links: dict[Coord, set[Coord]] = {cell: set() for cell in self._cells}

    @property
    def width(self) -> int:
        """グリッドの幅（列数）を返す."""
        return self._width

    @property
    def height(self) -> int:
        """グリッドの高さ（行数）を返す."""
        return self._height

    def contains(self, coord: Coord) -> bool:
        """指定座標がグリッド範囲内か判定する.

        Args:
            coord: 判定する (x, y) 座標。

        Returns:
            範囲内なら True、範囲外なら False。
        """
        x, y = coord
        return 0 <= x < self._width and 0 <= y < self._height

    def is_boundary(self, coord: Coord) -> bool:
        """指定座標がグリッド外周上にあるか判定する.

        Args:
            coord: 判定する (x, y) 座標。

        Returns:
            外周上なら True、内側なら False。

        Raises:
            ValueError: coord がグリッド範囲外の場合。
        """
        self._require_in_bounds(coord)
        x, y = coord
        return x == 0 or x == self._width - 1 or y == 0 or y == self._height - 1

    def cells(self) -> tuple[Coord, ...]:
        """グリッド内の全セルを y 昇順・x 昇順で返す.

        Returns:
            全セル座標のタプル。
        """
        return self._cells

    def neighbors(self, cell: Coord) -> list[Coord]:
        """指定セルの上下左右（4近傍）の隣接セル一覧を返す.

        Args:
            cell: 対象セル座標。

        Returns:
            範囲内に存在する隣接セル座標のリスト（上・右・下・左の順）。

        Raises:
            ValueError: cell がグリッド範囲外の場合。
        """
        self._require_in_bounds(cell)
        x, y = cell
        result: list[Coord] = []
        for dx, dy in _CARDINAL_OFFSETS:
            candidate = (x + dx, y + dy)
            if self.contains(candidate):
                result.append(candidate)
        return result

    def link(self, a: Coord, b: Coord) -> None:
        """隣接する2セル間を通路で無向接続する.

        Args:
            a: 接続元セル座標。
            b: 接続先セル座標。

        Raises:
            ValueError: セルが範囲外または4近傍で隣接していない場合。
        """
        self._require_adjacent(a, b)
        self._links[a].add(b)
        self._links[b].add(a)

    def unlink(self, a: Coord, b: Coord) -> None:
        """隣接する2セル間の接続を無向解除する.

        未接続の場合は何も行わない。

        Args:
            a: 対象セル座標1。
            b: 対象セル座標2。

        Raises:
            ValueError: セルが範囲外または4近傍で隣接していない場合。
        """
        self._require_adjacent(a, b)
        self._links[a].discard(b)
        self._links[b].discard(a)

    def is_linked(self, a: Coord, b: Coord) -> bool:
        """2セル間が通路で接続されているか判定する.

        Args:
            a: 対象セル座標1。
            b: 対象セル座標2。

        Returns:
            接続されていれば True、そうでなければ False。

        Raises:
            ValueError: いずれかのセルがグリッド範囲外の場合。
        """
        self._require_in_bounds(a)
        self._require_in_bounds(b)
        return b in self._links[a]

    def linked_neighbors(self, cell: Coord) -> list[Coord]:
        """指定セルと通路で接続されている隣接セル一覧を返す.

        Args:
            cell: 対象セル座標。

        Returns:
            接続済み隣接セル座標のリスト（上・右・下・左の順）。

        Raises:
            ValueError: cell がグリッド範囲外の場合。
        """
        neighbors = self.neighbors(cell)
        linked = self._links[cell]
        return [neighbor for neighbor in neighbors if neighbor in linked]

    def _require_in_bounds(self, coord: Coord) -> None:
        """座標がグリッド範囲内であることを検証する.

        Args:
            coord: 検証する (x, y) 座標。

        Raises:
            ValueError: 座標がグリッド範囲外の場合。
        """
        if not self.contains(coord):
            raise ValueError(
                f"座標 {coord} はグリッド範囲外です "
                f"(width={self._width}, height={self._height})"
            )

    def _require_adjacent(self, a: Coord, b: Coord) -> None:
        """2セルが範囲内かつ4近傍で隣接していることを検証する.

        Args:
            a: セル座標1。
            b: セル座標2。

        Raises:
            ValueError: セルが範囲外または隣接していない場合。
        """
        self._require_in_bounds(a)
        self._require_in_bounds(b)
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1:
            raise ValueError(f"セル {a} と {b} は4近傍で隣接していません")
