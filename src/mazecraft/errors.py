"""mazecraft で送出するカスタム例外階層."""


class MazecraftError(Exception):
    """mazecraft ライブラリの基底例外."""


class UnknownAlgorithmError(MazecraftError, KeyError):
    """未登録の生成アルゴリズム名が指定された場合に送出される例外."""

    def __str__(self) -> str:
        """KeyError 特有の余分な引用符を付けずにエラーメッセージを返す.

        Returns:
            整形済みのエラーメッセージ文字列。
        """
        return Exception.__str__(self)


class NoPathError(MazecraftError):
    """スタートからゴールへの経路が存在しない場合に送出される例外."""
