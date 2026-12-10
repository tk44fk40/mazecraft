"""mazecraft の CLI エントリーポイント."""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from mazecraft import __version__, generate, render_svg, solve
from mazecraft.errors import MazecraftError
from mazecraft.generators import list_algorithms as list_algorithm_infos
from mazecraft.renderers import LineCap, LineJoin, SvgStyle, TextRenderer

_DEFAULT_STYLE = SvgStyle()
_LINE_CAP_MAP: dict[str, LineCap] = {
    "round": "round",
    "square": "square",
    "butt": "butt",
}
_LINE_JOIN_MAP: dict[str, LineJoin] = {
    "round": "round",
    "miter": "miter",
    "bevel": "bevel",
}


def build_parser() -> argparse.ArgumentParser:
    """CLI の引数パーサーを構築する.

    Returns:
        サブコマンド（generate / list-algorithms）を構成済みの ArgumentParser。
    """
    parser = argparse.ArgumentParser(
        prog="mazecraft",
        description="迷路の生成・解法・描画を行う CLI ツール",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_generate_subparser(subparsers)
    subparsers.add_parser(
        "list-algorithms",
        help="登録済みアルゴリズムの名前と説明を一覧表示する",
    )
    return parser


def _add_generate_subparser(
    subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]",
) -> None:
    """Generate サブコマンドの引数定義を追加する.

    Args:
        subparsers: サブコマンド登録先の SubParsersAction。
    """
    gen = subparsers.add_parser(
        "generate",
        help="迷路を生成して SVG またはテキスト形式で出力する",
    )
    gen.add_argument("-w", "--width", type=int, default=20, help="迷路の幅（既定: 20）")
    gen.add_argument(
        "-H", "--height", type=int, default=20, help="迷路の高さ（既定: 20）"
    )
    gen.add_argument(
        "-a",
        "--algorithm",
        type=str,
        default="dfs",
        help="生成アルゴリズム名（既定: dfs）",
    )
    gen.add_argument("--seed", type=int, default=None, help="乱数シード")
    gen.add_argument(
        "--solve",
        action="store_true",
        default=False,
        help="最短経路を解答ラインとして重ね描きする",
    )
    gen.add_argument(
        "--format",
        choices=("svg", "text"),
        default="svg",
        help="出力形式（既定: svg）",
    )
    gen.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="出力ファイルパス（省略時は標準出力）",
    )
    gen.add_argument(
        "--cell-size",
        type=float,
        default=_DEFAULT_STYLE.cell_size,
        help="1マスのサイズ（SVG 用）",
    )
    gen.add_argument(
        "--wall-width",
        type=float,
        default=_DEFAULT_STYLE.wall_width,
        help="壁線の太さ（SVG 用）",
    )
    gen.add_argument(
        "--wall-color",
        type=str,
        default=_DEFAULT_STYLE.wall_color,
        help="壁線の色（SVG 用）",
    )
    gen.add_argument(
        "--bg-color",
        type=str,
        default=_DEFAULT_STYLE.background_color,
        help='背景色（SVG 用、"none" 指定で透過）',
    )
    gen.add_argument(
        "--padding",
        type=float,
        default=_DEFAULT_STYLE.padding,
        help="外周余白（SVG 用）",
    )
    gen.add_argument(
        "--line-cap",
        choices=tuple(_LINE_CAP_MAP.keys()),
        default=_DEFAULT_STYLE.line_cap,
        help="線端形状（SVG 用）",
    )
    gen.add_argument(
        "--line-join",
        choices=tuple(_LINE_JOIN_MAP.keys()),
        default=_DEFAULT_STYLE.line_join,
        help="線結合形状（SVG 用）",
    )
    gen.add_argument(
        "--open-entrances",
        action=argparse.BooleanOptionalAction,
        default=_DEFAULT_STYLE.open_entrances,
        help="外周上にあるスタート/ゴールの外周壁を1辺開口する",
    )
    gen.add_argument(
        "--solution-color",
        type=str,
        default=_DEFAULT_STYLE.solution_color,
        help="解答ラインの色（SVG 用）",
    )
    gen.add_argument(
        "--solution-width",
        type=float,
        default=_DEFAULT_STYLE.solution_width,
        help="解答ラインの太さ（SVG 用）",
    )
    gen.add_argument(
        "--solution-dasharray",
        type=str,
        default=_DEFAULT_STYLE.solution_dasharray,
        help='解答ラインの破線パターン（SVG 用、例: "6 4"）',
    )


def _parse_background_color(value: str | None) -> str | None:
    """背景色指定文字列を SvgStyle 向けの値へ変換する.

    Args:
        value: CLI で指定された背景色文字列。

    Returns:
        透過指定（大文字小文字無視の "none"）または None の場合は None、それ以外はそのまま。
    """
    if value is None or value.lower() == "none":
        return None
    return value


def _handle_generate(args: argparse.Namespace) -> int:
    """迷路生成サブコマンド（generate）を実行して結果を出力する.

    Args:
        args: パース済みのコマンドライン引数。

    Returns:
        正常終了コード 0。

    Raises:
        ValueError: 迷路サイズやスタイル指定が不正な場合。
        MazecraftError: 未登録アルゴリズム指定や経路探索失敗などのドメインエラー。
        OSError: 出力ファイルへの書き込みに失敗した場合。
    """
    style: SvgStyle | None = None
    if args.format == "svg":
        style = SvgStyle(
            cell_size=args.cell_size,
            wall_width=args.wall_width,
            wall_color=args.wall_color,
            background_color=_parse_background_color(args.bg_color),
            padding=args.padding,
            line_cap=_LINE_CAP_MAP[args.line_cap],
            line_join=_LINE_JOIN_MAP[args.line_join],
            open_entrances=args.open_entrances,
            solution_color=args.solution_color,
            solution_width=args.solution_width,
            solution_dasharray=args.solution_dasharray,
        )

    maze = generate(
        width=args.width,
        height=args.height,
        algorithm=args.algorithm,
        seed=args.seed,
    )
    solution = solve(maze) if args.solve else None

    if style is not None:
        rendered = render_svg(maze, style=style, solution=solution)
    else:
        rendered = TextRenderer(open_entrances=args.open_entrances).render(
            maze,
            solution=solution,
        )

    output_path: Path | None = args.output
    if output_path is not None:
        output_path.write_text(f"{rendered}\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


def _handle_list_algorithms(args: argparse.Namespace) -> int:
    """登録済みアルゴリズムの名前と説明を一覧表示する.

    Args:
        args: パース済みのコマンドライン引数（未使用）。

    Returns:
        正常終了コード 0。
    """
    _ = args
    infos = list_algorithm_infos()
    max_width = max((len(info.name) for info in infos), default=0)
    for info in infos:
        print(f"{info.name:<{max_width}}  {info.description}")
    return 0


_COMMAND_HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    "generate": _handle_generate,
    "list-algorithms": _handle_list_algorithms,
}


def main(argv: Sequence[str] | None = None) -> int:
    """CLI のメインエントリーポイント.

    Args:
        argv: コマンドライン引数のシーケンス。省略時は sys.argv[1:] を参照する。

    Returns:
        プロセス終了コード（正常時 0、ドメインエラー・I/O エラー時 1）。
    """
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        return _COMMAND_HANDLERS[args.command](args)
    except (MazecraftError, ValueError, OSError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1
