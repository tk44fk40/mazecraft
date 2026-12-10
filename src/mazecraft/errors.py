"""mazecraft で送出するカスタム例外階層."""


class MazecraftError(Exception):
    """mazecraft ライブラリの基底例外."""


class UnknownAlgorithmError(MazecraftError, KeyError):
    """未登録の生成アルゴリズム名が指定された場合に送出される例外."""


class NoPathError(MazecraftError):
    """スタートからゴールへの経路が存在しない場合に送出される例外."""
