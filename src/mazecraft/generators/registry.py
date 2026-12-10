"""迷路生成アルゴリズムの登録・検索・一覧取得レジストリ."""

from mazecraft.errors import UnknownAlgorithmError
from mazecraft.generators.base import AlgorithmInfo, Generator

_REGISTRY: dict[str, Generator] = {}


def register_generator(generator: Generator, *, overwrite: bool = False) -> None:
    """生成アルゴリズムをレジストリに登録する.

    Args:
        generator: 登録する Generator 実装。
        overwrite: 同名登録済みの場合に上書きを許可するか。

    Raises:
        ValueError: アルゴリズム名が空、または既に登録済みで overwrite が False の場合。
    """
    if not generator.name.strip():
        raise ValueError("アルゴリズム名は空文字にできません")
    if not overwrite and generator.name in _REGISTRY:
        raise ValueError(f"アルゴリズム '{generator.name}' は既に登録されています")
    _REGISTRY[generator.name] = generator


def get_generator(name: str) -> Generator:
    """名前に対応する生成アルゴリズムを取得する.

    Args:
        name: アルゴリズム識別名。

    Returns:
        登録済みの Generator。

    Raises:
        UnknownAlgorithmError: 指定名が未登録の場合。
    """
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        raise UnknownAlgorithmError(f"未登録のアルゴリズムです: {name}") from exc


def list_algorithms() -> list[AlgorithmInfo]:
    """登録済みアルゴリズム情報を名前昇順で返す.

    Returns:
        名前昇順にソートされた AlgorithmInfo のリスト。
    """
    return [
        AlgorithmInfo(name=generator.name, description=generator.description)
        for _, generator in sorted(_REGISTRY.items())
    ]
