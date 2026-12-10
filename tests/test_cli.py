"""CLI サブコマンド（list-algorithms / generate 基本動作・異常系・E2E）のテスト."""

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import mazecraft
from mazecraft import cli
from mazecraft.cli import build_parser, main
from mazecraft.generators import BacktrackerGenerator, list_algorithms
from mazecraft.generators import registry as generator_registry

_SVG_NS = "{http://www.w3.org/2000/svg}"


def test_build_parser_version(capsys: pytest.CaptureFixture[str]) -> None:
    """--version オプションがバージョン文字列を出力し終了コード 0 で終了することを確認する."""
    parser = build_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--version"])
    captured = capsys.readouterr()

    assert exc_info.value.code == 0
    assert mazecraft.__version__ in captured.out


def test_main_without_subcommand_exits_with_code_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """サブコマンド未指定時に argparse が終了コード 2 で終了することを確認する."""
    with pytest.raises(SystemExit) as exc_info:
        main([])
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert captured.err != ""


def test_list_algorithms_outputs_names_and_descriptions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """list-algorithms が登録アルゴリズム名と説明を標準出力へ出力することを確認する."""
    exit_code = main(["list-algorithms"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    lines = [line for line in captured.out.splitlines() if line.strip()]
    expected_infos = list_algorithms()
    assert len(lines) == len(expected_infos)
    for info in expected_infos:
        assert any(
            line.startswith(info.name) and info.description in line for line in lines
        )


def test_list_algorithms_empty_registry(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """登録アルゴリズムが空でも list-algorithms が例外なく正常終了することを確認する."""
    monkeypatch.setattr(cli, "list_algorithm_infos", lambda: [])

    exit_code = main(["list-algorithms"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.out == ""
    assert captured.err == ""


def test_generate_defaults_produce_20x20_svg(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """引数省略時の generate が既定サイズ 20x20 の SVG（512x512）を出力することを確認する."""
    exit_code = main(["generate"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    root = ET.fromstring(captured.out.strip())
    # 20 * 24 + 16 * 2 = 512
    assert root.tag == f"{_SVG_NS}svg"
    assert root.attrib["width"] == "512"
    assert root.attrib["height"] == "512"


def test_generate_svg_to_stdout_with_seed_is_reproducible(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """generate のデフォルト SVG 標準出力が妥当な XML でシード再現性を持つことを確認する."""
    code_1 = main(["generate", "-w", "5", "-H", "4", "-a", "dfs", "--seed", "42"])
    out_1 = capsys.readouterr().out
    code_2 = main(["generate", "-w", "5", "-H", "4", "-a", "dfs", "--seed", "42"])
    out_2 = capsys.readouterr().out

    assert code_1 == 0
    assert code_2 == 0
    assert out_1 == out_2
    root = ET.fromstring(out_1.strip())
    assert root.tag == f"{_SVG_NS}svg"
    assert root.find(f"{_SVG_NS}polyline") is None


def test_generate_svg_to_file_with_solve(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """-o 指定時にファイルへ UTF-8 出力され、--solve で解答ラインが含まれることを確認する."""
    output_file = tmp_path / "maze.svg"

    exit_code = main(
        [
            "generate",
            "-w",
            "6",
            "-H",
            "5",
            "-a",
            "kruskal",
            "--seed",
            "7",
            "--solve",
            "-o",
            str(output_file),
        ]
    )
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.out == ""
    assert captured.err == ""
    assert output_file.exists()
    content = output_file.read_text(encoding="utf-8")
    root = ET.fromstring(content.strip())
    assert root.tag == f"{_SVG_NS}svg"
    assert root.find(f"{_SVG_NS}polyline") is not None


def test_generate_text_to_stdout_and_file_with_solve(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--format text の標準出力およびファイル出力で Unicode 罫線と解答マーカーが出ることを確認する."""
    output_file = tmp_path / "maze.txt"

    code_stdout = main(
        ["generate", "-w", "4", "-H", "3", "--format", "text", "--seed", "3", "--solve"]
    )
    stdout_text = capsys.readouterr().out
    code_file = main(
        [
            "generate",
            "-w",
            "4",
            "-H",
            "3",
            "--format",
            "text",
            "--seed",
            "3",
            "--solve",
            "-o",
            str(output_file),
        ]
    )

    assert code_stdout == 0
    assert code_file == 0
    assert "·" in stdout_text
    assert "┌" in stdout_text or "─" in stdout_text
    assert output_file.read_text(encoding="utf-8") == stdout_text


@pytest.mark.parametrize(
    "argv",
    [
        ["generate", "-w", "0", "-H", "5"],
        ["generate", "-w", "5", "-H", "0"],
        ["generate", "-a", "unknown_algo"],
        ["generate", "--cell-size", "0"],
        ["generate", "--wall-width", "-1"],
        ["generate", "--padding", "-2"],
        ["generate", "--solution-width", "0"],
    ],
)
def test_generate_domain_errors_return_1(
    argv: list[str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """不正なサイズ・アルゴリズム・スタイル値に対して stderr 出力＋終了コード 1 を返すことを確認する."""
    exit_code = main(argv)
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert captured.err.strip() != ""


def test_generate_io_error_returns_1(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """存在しない親ディレクトリへの書き出し時に stderr 出力＋終了コード 1 を返すことを確認する."""
    missing_path = tmp_path / "no_such_dir" / "maze.svg"

    exit_code = main(["generate", "-w", "3", "-H", "3", "-o", str(missing_path)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert captured.err.strip() != ""


def test_generate_unknown_algorithm_error_message_has_no_extra_quotes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """未登録アルゴリズム指定時の stderr メッセージに余分な引用符が付かないことを確認する."""
    exit_code = main(["generate", "-a", "unknown_algo"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.err.strip() == "エラー: 未登録のアルゴリズムです: unknown_algo"


def test_custom_registered_generator_usable_via_cli(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """レジストリへ動的登録したカスタムアルゴリズムが CLI からそのまま利用できることを確認する."""

    class _CustomGenerator(BacktrackerGenerator):
        name = "custom_demo"
        description = "CLI 結合確認用のカスタム生成器"

    monkeypatch.setitem(generator_registry._REGISTRY, "custom_demo", _CustomGenerator())

    list_code = main(["list-algorithms"])
    list_out = capsys.readouterr().out
    gen_code = main(
        ["generate", "-w", "3", "-H", "3", "-a", "custom_demo", "--seed", "1"]
    )
    gen_out = capsys.readouterr().out

    assert list_code == 0
    assert "custom_demo" in list_out
    assert "CLI 結合確認用のカスタム生成器" in list_out
    assert gen_code == 0
    assert ET.fromstring(gen_out.strip()).tag == f"{_SVG_NS}svg"


def test_python_module_entrypoint_e2e() -> None:
    """python -m mazecraft 経由で CLI が正常実行できることを E2E 検証する."""
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "mazecraft",
            "generate",
            "-w",
            "3",
            "-H",
            "3",
            "--seed",
            "1",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0
    assert completed.stderr == ""
    root = ET.fromstring(completed.stdout.strip())
    assert root.tag == f"{_SVG_NS}svg"
