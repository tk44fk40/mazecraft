"""パッケージ基盤・例外階層・CLI プレースホルダーのスモークテスト."""

import mazecraft
from mazecraft.cli import main
from mazecraft.errors import MazecraftError, NoPathError, UnknownAlgorithmError


def test_package_version() -> None:
    """パッケージバージョン文字列が v0.1.0 であることを確認する."""
    assert mazecraft.__version__ == "0.1.0"


def test_error_hierarchy() -> None:
    """カスタム例外が MazecraftError および標準例外を正しく継承することを確認する."""
    assert issubclass(UnknownAlgorithmError, MazecraftError)
    assert issubclass(UnknownAlgorithmError, KeyError)
    assert issubclass(NoPathError, MazecraftError)


def test_cli_placeholder() -> None:
    """CLI プレースホルダーが正常終了コード 0 を返すことを確認する."""
    assert main([]) == 0
