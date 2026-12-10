"""mazecraft の CLI エントリーポイント."""

from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:
    """CLI のメインエントリーポイント（Phase 4 で本実装予定）.

    Args:
        argv: コマンドライン引数のシーケンス。省略時は sys.argv[1:] を参照予定。

    Returns:
        プロセス終了コード。
    """
    _ = argv
    return 0
