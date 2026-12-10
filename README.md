# mazecraft

カスタマイズ可能な 2D 迷路の生成・最短経路探索・SVG / Unicode テキスト描画を行う軽量な Python ライブラリ兼 CLI ツールです。

## 主な特徴

- **ランタイム完全ゼロ依存**: Python 3.12 以降の標準ライブラリのみで動作します。
- **印刷・観賞向けの SVG 1.1 出力**: 壁セグメントの自動結合、外周入口/出口の開口制御、背景透過、解答ライン重ね描きに対応します。
- **端末確認用の Unicode 罫線テキスト出力**: 罫線文字と解答マーカーで迷路を素早く確認できます。
- **決定論的再現性**: `random.Random(seed)` を局所利用するため、グローバル乱数状態を変更せず同一シードで同一迷路を再現します。
- **二層 API と拡張性**: 手軽に使えるトップレベル関数と、`Grid` / `Generator` / `Solver` / `Renderer` の疎結合コンポーネント API の両方を備えています。

## 動作要件

- Python `>= 3.12`

## インストール

リポジトリをクローンしてローカル環境へインストールします。

```bash
# uv を利用する場合（推奨・開発依存も含めて同期）
uv sync --python 3.12

# pip を利用する場合
pip install .
```

## クイックスタート（CLI）

インストール後は `mazecraft` コマンドまたは `python -m mazecraft` で実行できます（`uv sync` 直後は `uv run mazecraft ...` でも実行可能です）。バージョン確認は `mazecraft --version` を使用します。

### 登録済みアルゴリズム一覧の表示

```bash
mazecraft list-algorithms
```

出力例:

```text
dfs      Recursive Backtracker（深さ優先探索による長い通路の迷路）
kruskal  Randomized Kruskal（Union-Find による均質な迷路）
```

### 迷路の生成と出力

```bash
# 20x15 の SVG 迷路を解答ライン付きでファイル出力
mazecraft generate -w 20 -H 15 -a dfs --seed 42 --solve -o maze.svg

# 背景透過・破線解答ライン・外周壁開口なしで SVG 出力
mazecraft generate -w 16 -H 12 -a kruskal --seed 7 --solve \
  --bg-color none --solution-dasharray "6 4" --no-open-entrances -o custom.svg

# Unicode ボックス罫線テキストを標準出力へ表示
mazecraft generate -w 5 -H 3 --format text --seed 42 --solve
```

テキスト出力例（`mazecraft generate -w 5 -H 3 --format text --seed 42 --solve`）:

```text
╶───────────────────┐
  ·   ·   ·   ·   · │
╷   ┌───┬───────┐   │
│   │   │       │ · │
│   │   ╵   ╷   ╵   ╵
│   │       │     ·  
└───┴───────┴───────╴
```

### `mazecraft generate` 主なオプション

| オプション | 既定値 | 説明 |
| :--- | :--- | :--- |
| `-w`, `--width <int>` | `20` | 迷路の幅（1 以上の整数） |
| `-H`, `--height <int>` | `20` | 迷路の高さ（1 以上の整数） |
| `-a`, `--algorithm <name>` | `dfs` | 生成アルゴリズム識別名（`dfs`, `kruskal` 等） |
| `--seed <int>` | なし | 乱数シード |
| `--solve` | 無効 | 最短経路を解答ラインとして重ね描き |
| `--format <svg\|text>` | `svg` | 出力形式 |
| `-o`, `--output <path>` | 標準出力 | 出力ファイルパス（UTF-8） |
| `--cell-size <float>` | `24.0` | 1 マスの幅・高さ（SVG 用） |
| `--wall-width <float>` | `2.0` | 壁線の太さ（SVG 用） |
| `--wall-color <str>` | `#111111` | 壁線の色（SVG 用） |
| `--bg-color <str>` | `#ffffff` | 背景色（SVG 用、`none` 指定で透過・大小文字不問） |
| `--padding <float>` | `16.0` | 外周余白（SVG 用） |
| `--line-cap <round\|square\|butt>` | `round` | 線端形状（SVG 用） |
| `--line-join <round\|miter\|bevel>` | `round` | 線結合形状（SVG 用） |
| `--open-entrances` / `--no-open-entrances` | 有効 | 外周上にある `start`/`goal` の外周壁を 1 辺開口（SVG・テキスト両対応） |
| `--solution-color <str>` | `#e63946` | 解答ラインの色（SVG 用） |
| `--solution-width <float>` | `cell_size * 0.25` | 解答ラインの太さ（SVG 用） |
| `--solution-dasharray <str>` | なし | 解答ラインの破線パターン（SVG 用、例: `"6 4"`） |

## Python API の使い方

### 高レベル API（ファサード）

座標系は `(x, y)`（左上 `(0, 0)`、右下 `(width - 1, height - 1)`）で統一されています。

```python
from pathlib import Path

import mazecraft

# 利用可能なアルゴリズム一覧を取得
print(mazecraft.list_algorithms())  # ['dfs', 'kruskal']

# 迷路の生成と最短経路探索
maze = mazecraft.generate(20, 15, algorithm="dfs", seed=42)
solution = mazecraft.solve(maze)

# SVG 文字列を生成して保存
style = mazecraft.SvgStyle(
    cell_size=24.0,
    wall_width=2.0,
    background_color=None,  # 透過背景
    solution_color="#e63946",
    solution_dasharray="6 4",
)
svg = mazecraft.render_svg(maze, style=style, solution=solution)
Path("maze.svg").write_text(svg, encoding="utf-8")

# Unicode テキストとして描画
print(mazecraft.render_text(maze, solution=solution))
```

### コンポーネント API（直接利用・カスタマイズ）

内部コンポーネントを直接組み合わせて詳細設定や独自拡張を行えます。

```python
import random

from mazecraft import (
    KruskalGenerator,
    Maze,
    RectGrid,
    ShortestPathSolver,
    TextRenderer,
)

grid = RectGrid(10, 6)
KruskalGenerator().generate(grid, rng=random.Random(123))

maze = Maze(grid=grid, algorithm="kruskal", seed=123, start=(0, 0), goal=(9, 5))
path = ShortestPathSolver().solve(maze.grid, maze.start, maze.goal)

renderer = TextRenderer(open_entrances=False, solution_marker="*")
print(renderer.render(maze, solution=path))
```

## 開発・品質検証

```bash
uv run ruff check .
uv run ruff format --check .
uv run basedpyright
uv run pytest -v --cov=mazecraft --cov-report=term-missing
```

## ドキュメント

- 設計仕様書: [docs/design.md](./docs/design.md)
- 開発ルール: [AGENTS.md](./AGENTS.md)

## ライセンス

[Apache License 2.0](./LICENSE)
