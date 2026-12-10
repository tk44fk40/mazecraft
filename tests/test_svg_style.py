"""SvgStyle データクラスの単体テスト."""

import dataclasses
import math

import pytest

from mazecraft.renderers import LineCap, LineJoin, SvgStyle


def test_svg_style_default_values() -> None:
    """SvgStyle の全フィールドが設計仕様のデフォルト値と一致することを確認する."""
    style = SvgStyle()

    assert style.cell_size == 24.0
    assert style.wall_width == 2.0
    assert style.wall_color == "#111111"
    assert style.background_color == "#ffffff"
    assert style.padding == 16.0
    assert style.line_cap == "round"
    assert style.line_join == "round"
    assert style.open_entrances is True
    assert style.solution_color == "#e63946"
    assert style.solution_width is None
    assert style.solution_dasharray is None


def test_svg_style_is_frozen() -> None:
    """SvgStyle が不変（frozen）データクラスであることを確認する."""
    style = SvgStyle()

    with pytest.raises(dataclasses.FrozenInstanceError):
        style.cell_size = 30.0  # type: ignore[misc]


def test_svg_style_allows_zero_padding_and_all_cap_join_variants() -> None:
    """padding=0.0 および全 line_cap / line_join バリエーションが受理されることを確認する."""
    caps: tuple[LineCap, ...] = ("round", "square", "butt")
    joins: tuple[LineJoin, ...] = ("round", "miter", "bevel")

    for cap, join in zip(caps, joins, strict=True):
        style = SvgStyle(padding=0.0, line_cap=cap, line_join=join)
        assert style.padding == 0.0
        assert style.line_cap == cap
        assert style.line_join == join


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cell_size": 0.0},
        {"cell_size": -10.0},
        {"cell_size": math.nan},
        {"cell_size": math.inf},
        {"cell_size": True},
        {"wall_width": 0.0},
        {"wall_width": -1.0},
        {"wall_width": math.inf},
        {"wall_width": True},
        {"padding": -0.1},
        {"padding": math.nan},
        {"padding": math.inf},
        {"padding": False},
        {"solution_width": 0.0},
        {"solution_width": -2.0},
        {"solution_width": math.inf},
        {"solution_width": True},
        {"line_cap": "invalid"},
        {"line_join": "invalid"},
    ],
)
def test_svg_style_invalid_parameters_raise_value_error(
    kwargs: dict[str, object],
) -> None:
    """範囲外・非有限・bool・不正なスタイル値に対して ValueError を送出することを確認する."""
    with pytest.raises(ValueError):
        SvgStyle(**kwargs)  # type: ignore[arg-type]
