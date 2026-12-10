import mazecraft
from mazecraft.cli import main
from mazecraft.errors import MazecraftError, NoPathError, UnknownAlgorithmError


def test_package_version() -> None:
    assert mazecraft.__version__ == "0.1.0"


def test_error_hierarchy() -> None:
    assert issubclass(UnknownAlgorithmError, MazecraftError)
    assert issubclass(UnknownAlgorithmError, KeyError)
    assert issubclass(NoPathError, MazecraftError)


def test_cli_placeholder() -> None:
    assert main([]) == 0
