"""SVG 形式の迷路レンダラーおよびスタイル定義."""

import math
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from mazecraft.core.maze import Maze
from mazecraft.core.types import Coord
from mazecraft.renderers._rect import (
    WallEdge,
    compute_open_edges,
    has_horizontal_wall,
    has_vertical_wall,
    validate_solution,
)

type LineCap = Literal["round", "square", "butt"]
type LineJoin = Literal["round", "miter", "bevel"]

_SVG_NS = "http://www.w3.org/2000/svg"
_VALID_LINE_CAPS: frozenset[str] = frozenset({"round", "square", "butt"})
_VALID_LINE_JOINS: frozenset[str] = frozenset({"round", "miter", "bevel"})


def _format_number(value: float) -> str:
    """SVG 属性向けに末尾の不要なゼロを除いた数値文字列へ整形する.

    Args:
        value: 整形対象の非負有限浮動小数点数。

    Returns:
        整形済みの数値文字列。
    """
    return f"{value + 0.0:.6f}".rstrip("0").rstrip(".")


def _require_positive_finite(name: str, value: float) -> None:
    """数値が bool 以外の正の有限数であることを検証する.

    Args:
        name: パラメータ名。
        value: 検証対象の値。

    Raises:
        ValueError: bool、非有限数、または 0 以下の場合。
    """
    if isinstance(value, bool) or not math.isfinite(value) or value <= 0.0:
        raise ValueError(f"{name} は正の有限数である必要があります: {value!r}")


@dataclass(frozen=True, slots=True)
class SvgStyle:
    """SVG 描画のスタイル設定."""

    cell_size: float = 24.0
    wall_width: float = 2.0
    wall_color: str = "#111111"
    background_color: str | None = "#ffffff"
    padding: float = 16.0
    line_cap: LineCap = "round"
    line_join: LineJoin = "round"
    open_entrances: bool = True
    solution_color: str = "#e63946"
    solution_width: float | None = None
    solution_dasharray: str | None = None

    def __post_init__(self) -> None:
        """スタイル値の妥当性を検証する.

        Raises:
            ValueError: 数値パラメータが範囲外・非有限・bool、または
                line_cap / line_join が不正な値の場合。
        """
        _require_positive_finite("cell_size", self.cell_size)
        _require_positive_finite("wall_width", self.wall_width)
        if (
            isinstance(self.padding, bool)
            or not math.isfinite(self.padding)
            or self.padding < 0.0
        ):
            raise ValueError(
                f"padding は 0 以上の有限数である必要があります: {self.padding!r}"
            )
        if self.solution_width is not None:
            _require_positive_finite("solution_width", self.solution_width)
        if self.line_cap not in _VALID_LINE_CAPS:
            raise ValueError(
                f"line_cap は {sorted(_VALID_LINE_CAPS)} のいずれかである必要があります: "
                f"{self.line_cap!r}"
            )
        if self.line_join not in _VALID_LINE_JOINS:
            raise ValueError(
                f"line_join は {sorted(_VALID_LINE_JOINS)} のいずれかである必要があります: "
                f"{self.line_join!r}"
            )


class SvgRenderer:
    """2D 迷路を SVG 1.1 文字列として描画するレンダラー."""

    def __init__(self, style: SvgStyle | None = None) -> None:
        """SVG レンダラーを初期化する.

        Args:
            style: SVG スタイル設定。省略時はデフォルトの SvgStyle を使用する。
        """
        self._style: SvgStyle = SvgStyle() if style is None else style

    @property
    def style(self) -> SvgStyle:
        """現在の SVG スタイル設定を返す."""
        return self._style

    def render(
        self,
        maze: Maze,
        *,
        solution: Sequence[Coord] | None = None,
    ) -> str:
        """迷路を SVG 1.1 XML 文字列として描画する.

        Args:
            maze: 描画対象の迷路データ。
            solution: 重ね描きする解答経路の座標列。省略時は描画しない。

        Returns:
            妥当な SVG 1.1 文字列。

        Raises:
            ValueError: solution にグリッド範囲外の座標が含まれる場合。
        """
        solution_coords = validate_solution(maze, solution)
        style = self._style
        total_width = maze.grid.width * style.cell_size + style.padding * 2.0
        total_height = maze.grid.height * style.cell_size + style.padding * 2.0
        width_str = _format_number(total_width)
        height_str = _format_number(total_height)

        root = ET.Element(
            "svg",
            {
                "xmlns": _SVG_NS,
                "width": width_str,
                "height": height_str,
                "viewBox": f"0 0 {width_str} {height_str}",
            },
        )
        if style.background_color is not None:
            ET.SubElement(
                root,
                "rect",
                {
                    "x": "0",
                    "y": "0",
                    "width": width_str,
                    "height": height_str,
                    "fill": style.background_color,
                },
            )
        if solution_coords:
            self._append_solution(root, solution_coords)
        self._append_walls(root, maze)
        return ET.tostring(root, encoding="unicode")

    def _append_solution(
        self,
        root: ET.Element,
        solution_coords: list[Coord],
    ) -> None:
        """解答経路の <polyline> 要素を SVG ルートへ追加する.

        Args:
            root: 追加先の SVG ルート要素。
            solution_coords: 検証済みの解答座標列。
        """
        style = self._style
        solution_width = (
            style.cell_size * 0.25
            if style.solution_width is None
            else style.solution_width
        )
        points = " ".join(
            f"{_format_number(style.padding + (x + 0.5) * style.cell_size)},"
            f"{_format_number(style.padding + (y + 0.5) * style.cell_size)}"
            for x, y in solution_coords
        )
        attrs: dict[str, str] = {
            "points": points,
            "fill": "none",
            "stroke": style.solution_color,
            "stroke-width": _format_number(solution_width),
            "stroke-linecap": style.line_cap,
            "stroke-linejoin": style.line_join,
        }
        if style.solution_dasharray is not None:
            attrs["stroke-dasharray"] = style.solution_dasharray
        ET.SubElement(root, "polyline", attrs)

    def _append_walls(self, root: ET.Element, maze: Maze) -> None:
        """同一直線上の壁を結合した <g>/<line> 要素群を SVG ルートへ追加する.

        Args:
            root: 追加先の SVG ルート要素。
            maze: 描画対象の迷路データ。
        """
        style = self._style
        open_edges = compute_open_edges(maze, open_entrances=style.open_entrances)
        wall_group = ET.SubElement(
            root,
            "g",
            {
                "fill": "none",
                "stroke": style.wall_color,
                "stroke-width": _format_number(style.wall_width),
                "stroke-linecap": style.line_cap,
                "stroke-linejoin": style.line_join,
            },
        )
        for gx1, gy1, gx2, gy2 in self._collect_merged_wall_segments(maze, open_edges):
            ET.SubElement(
                wall_group,
                "line",
                {
                    "x1": _format_number(style.padding + gx1 * style.cell_size),
                    "y1": _format_number(style.padding + gy1 * style.cell_size),
                    "x2": _format_number(style.padding + gx2 * style.cell_size),
                    "y2": _format_number(style.padding + gy2 * style.cell_size),
                },
            )

    def _collect_merged_wall_segments(
        self,
        maze: Maze,
        open_edges: set[WallEdge],
    ) -> list[tuple[int, int, int, int]]:
        """水平・垂直の連続する壁セグメントを格子座標で結合して収集する.

        Args:
            maze: 描画対象の迷路データ。
            open_edges: 開口対象の外周辺集合。

        Returns:
            結合済み壁セグメント (gx1, gy1, gx2, gy2) のリスト。
        """
        width = maze.grid.width
        height = maze.grid.height
        segments: list[tuple[int, int, int, int]] = []

        for y in range(height + 1):
            run_start: int | None = None
            for x in range(width):
                if has_horizontal_wall(maze, x, y, open_edges):
                    if run_start is None:
                        run_start = x
                elif run_start is not None:
                    segments.append((run_start, y, x, y))
                    run_start = None
            if run_start is not None:
                segments.append((run_start, y, width, y))

        for x in range(width + 1):
            run_start = None
            for y in range(height):
                if has_vertical_wall(maze, x, y, open_edges):
                    if run_start is None:
                        run_start = y
                elif run_start is not None:
                    segments.append((x, run_start, x, y))
                    run_start = None
            if run_start is not None:
                segments.append((x, run_start, x, height))

        return segments
