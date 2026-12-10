"""CLI generate サブコマンドの描画スタイルおよび開口オプションのテスト."""

import xml.etree.ElementTree as ET

import pytest

from mazecraft.cli import main

_SVG_NS = "{http://www.w3.org/2000/svg}"


def test_generate_svg_style_options_applied(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """SVG スタイル系オプションが生成 XML の属性へ正しく反映されることを確認する."""
    exit_code = main(
        [
            "generate",
            "-w",
            "3",
            "-H",
            "2",
            "--seed",
            "5",
            "--solve",
            "--cell-size",
            "30",
            "--wall-width",
            "3.5",
            "--wall-color",
            "#222222",
            "--bg-color",
            "#fafafa",
            "--padding",
            "10",
            "--line-cap",
            "square",
            "--line-join",
            "bevel",
            "--solution-color",
            "#00aa00",
            "--solution-width",
            "4",
            "--solution-dasharray",
            "6 3",
        ]
    )
    captured = capsys.readouterr()

    assert exit_code == 0
    root = ET.fromstring(captured.out.strip())
    # width = 3 * 30 + 10 * 2 = 110, height = 2 * 30 + 10 * 2 = 80
    assert root.attrib["width"] == "110"
    assert root.attrib["height"] == "80"

    rect = root.find(f"{_SVG_NS}rect")
    assert rect is not None
    assert rect.attrib["fill"] == "#fafafa"

    wall_group = root.find(f"{_SVG_NS}g")
    assert wall_group is not None
    assert wall_group.attrib["stroke"] == "#222222"
    assert wall_group.attrib["stroke-width"] == "3.5"
    assert wall_group.attrib["stroke-linecap"] == "square"
    assert wall_group.attrib["stroke-linejoin"] == "bevel"

    polyline = root.find(f"{_SVG_NS}polyline")
    assert polyline is not None
    assert polyline.attrib["stroke"] == "#00aa00"
    assert polyline.attrib["stroke-width"] == "4"
    assert polyline.attrib["stroke-dasharray"] == "6 3"


@pytest.mark.parametrize("bg_value", ["none", "NONE", "None"])
def test_generate_bg_color_none_case_insensitive_omits_background(
    bg_value: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--bg-color none が大文字小文字を区別せず透過背景（rect なし）となることを確認する."""
    exit_code = main(
        ["generate", "-w", "2", "-H", "2", "--seed", "1", "--bg-color", bg_value]
    )
    captured = capsys.readouterr()

    assert exit_code == 0
    root = ET.fromstring(captured.out.strip())
    assert root.find(f"{_SVG_NS}rect") is None


def test_generate_svg_open_and_no_open_entrances(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """SVG 出力で --open-entrances / --no-open-entrances により外周壁開口が切り替わることを確認する."""
    code_open = main(
        ["generate", "-w", "1", "-H", "1", "--seed", "1", "--open-entrances"]
    )
    svg_open = capsys.readouterr().out
    code_closed = main(
        ["generate", "-w", "1", "-H", "1", "--seed", "1", "--no-open-entrances"]
    )
    svg_closed = capsys.readouterr().out

    assert code_open == 0
    assert code_closed == 0
    open_lines = ET.fromstring(svg_open.strip()).findall(f".//{_SVG_NS}line")
    closed_lines = ET.fromstring(svg_closed.strip()).findall(f".//{_SVG_NS}line")
    # 1x1 セルは開口ありで左右2辺が開き壁2本、開口なしで外周4辺すべて閉じ壁4本
    assert len(open_lines) == 2
    assert len(closed_lines) == 4


def test_generate_text_respects_no_open_entrances(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--format text でも --no-open-entrances が外周壁の閉鎖に反映されることを確認する."""
    code_open = main(
        ["generate", "-w", "1", "-H", "1", "--format", "text", "--open-entrances"]
    )
    text_open = capsys.readouterr().out.splitlines()
    code_closed = main(
        ["generate", "-w", "1", "-H", "1", "--format", "text", "--no-open-entrances"]
    )
    text_closed = capsys.readouterr().out.splitlines()

    assert code_open == 0
    assert code_closed == 0
    # 1x1 の中央セル行は開口ありで両端スペース、開口なしで両端 '│'
    assert text_open[1].startswith(" ") and text_open[1].endswith(" ")
    assert text_closed[1].startswith("│") and text_closed[1].endswith("│")
