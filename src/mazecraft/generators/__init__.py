"""迷路生成アルゴリズムおよびレジストリサブパッケージ."""

from mazecraft.generators.backtracker import BacktrackerGenerator
from mazecraft.generators.base import AlgorithmInfo, Generator
from mazecraft.generators.kruskal import KruskalGenerator
from mazecraft.generators.registry import (
    get_generator,
    list_algorithms,
    register_generator,
)

register_generator(BacktrackerGenerator())
register_generator(KruskalGenerator())

__all__ = [
    "AlgorithmInfo",
    "BacktrackerGenerator",
    "Generator",
    "KruskalGenerator",
    "get_generator",
    "list_algorithms",
    "register_generator",
]
