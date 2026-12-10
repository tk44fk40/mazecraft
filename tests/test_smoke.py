"""パッケージ基盤・例外階層・CLI のスモークテスト."""

import pytest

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
    assert str(UnknownAlgorithmError("未登録: foo")) == "未登録: foo"


def test_cli_list_algorithms_smoke(capsys: pytest.CaptureFixture[str]) -> None:
    """CLI の list-algorithms サブコマンドが正常終了し登録アルゴリズムを出力することを確認する."""
    exit_code = main(["list-algorithms"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "dfs" in captured.out
    assert "kruskal" in captured.out
