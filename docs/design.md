# mazecraft 設計仕様書（v0.1）

## 1. プロジェクト概要・目的

`mazecraft` は、カスタマイズ可能な迷路の生成・解法・描画を行う軽量な Python ライブラリ兼 CLI ツールです。

- **主用途**: 印刷・観賞・配布用のビジュアル迷路生成（SVG を主出力）
- **利用形態**: Python ライブラリと CLI ツールを同等に重視
- **初期ターゲット（v0.1）**: 2D 正方形グリッドの迷路生成・最短経路探索・SVG/テキスト描画の最小限かつ拡張しやすいパイプラインを完成させる

---

## 2. 設計原則

1. **ランタイム完全ゼロ依存**: コア機能・CLI ともに Python 3.12+ の標準ライブラリのみで動作する。
2. **疎結合なコンポーネント設計**: データ構造（`Grid` / `Maze`）・生成（`Generator`）・解法（`Solver`）・描画（`Renderer`）を明確に分離し、将来の多角形/円形グリッド・新アルゴリズム・PNG 等出力形式の追加を容易にする。
3. **二層 API**: 内部はコンポーネント指向で構築し、トップレベルに利用頻度の高い操作をまとめた薄いファサード関数を提供する。
4. **決定論的再現性**: 各ジェネレーター内で `random.Random(seed)` を局所利用し、同一シード・同一パラメータで必ず同一の迷路を再現する（グローバル乱数状態を変更しない）。

---

## 3. アーキテクチャ & パッケージ構成

```mermaid
flowchart LR
    CLI["cli / __main__"] --> Facade["mazecraft (__init__)"]
    Facade --> Core["core (Grid, RectGrid, Maze)"]
    Facade --> Gen["generators (Registry, DFS, Kruskal)"]
    Facade --> Sol["solvers (BFS)"]
    Facade --> Ren["renderers (SVG, Text)"]
    Gen --> Core
    Sol --> Core
    Ren --> Core
```

### ディレクトリ構成（`src/` レイアウト）

```text
src/mazecraft/
├── __init__.py          # トップレベル公開 API（ファサード）
├── __main__.py          # python -m mazecraft エントリーポイント
├── cli.py               # サブコマンド型 CLI（argparse）
├── errors.py            # カスタム例外階層（MazecraftError 等）
├── core/
│   ├── __init__.py
│   ├── types.py         # Coord 等の型定義
│   ├── grid.py          # Grid 抽象プロトコル / RectGrid
│   └── maze.py          # Maze データモデル
├── generators/
│   ├── __init__.py
│   ├── base.py          # Generator プロトコル / 基底定義
│   ├── registry.py      # アルゴリズム登録・検索・一覧取得
│   ├── backtracker.py   # Recursive Backtracker (dfs)
│   └── kruskal.py       # Randomized Kruskal (kruskal)
├── solvers/
│   ├── __init__.py
│   ├── base.py          # Solver プロトコル
│   └── bfs.py           # ShortestPathSolver (BFS)
└── renderers/
    ├── __init__.py
    ├── base.py          # Renderer プロトコル
    ├── svg.py           # SvgRenderer / SvgStyle
    └── text.py          # TextRenderer（Unicode 罫線）
tests/                   # pytest テストスイート
```

---

## 4. データモデル・コア仕様

### 4.1 座標系・型定義
- `type Coord = tuple[int, int]`
- `(x, y)` 形式を採用（`x`: 横/列 `0 <= x < width`、`y`: 縦/行 `0 <= y < height`、左上を `(0, 0)` とする）。SVG 座標系および CLI の `--width` / `--height` と一致させる。

### 4.2 `Grid[CellT]`（抽象インターフェース）
将来の六角形・三角形・円形グリッド対応を見据え、迷路の接続関係をグラフとして抽象化する。

- `cells() -> Sequence[CellT]`: グリッド内の全セルを返す
- `neighbors(cell: CellT) -> Sequence[CellT]`: 隣接セル一覧を返す（接続の有無は問わない）
- `link(a: CellT, b: CellT) -> None`: 隣接する2セル間を通路で接続する（無向）
- `unlink(a: CellT, b: CellT) -> None`: 2セル間の接続を解除する
- `is_linked(a: CellT, b: CellT) -> bool`: 2セル間が接続されているか判定する
- `linked_neighbors(cell: CellT) -> Sequence[CellT]`: 通路で繋がっている隣接セル一覧を返す

### 4.3 `RectGrid`（2D 正方形グリッド）
- `RectGrid(width: int, height: int)`
  - `width < 1` または `height < 1` の場合は `ValueError` を送出。
  - 内部的に隣接関係（上下左右4近傍）とセル間接続を管理。
  - 境界判定ヘルパー（`contains(coord)`, `is_boundary(coord)` 等）を提供。

### 4.4 `Maze`
- 生成済みの迷路とメタデータを保持するデータモデル（dataclass）:
  - `grid: RectGrid`（将来的には `Grid[Any]` へ一般化可能）
  - `algorithm: str`
  - `seed: int | None`
  - `start: Coord`（デフォルト: `(0, 0)`）
  - `goal: Coord`（デフォルト: `(width - 1, height - 1)`）
- `start` / `goal` がグリッド範囲外の場合は `ValueError` を送出。

### 4.5 例外階層（`errors.py`）
- `MazecraftError(Exception)`: ライブラリ基底例外
- `UnknownAlgorithmError(MazecraftError, KeyError)`: 未登録アルゴリズム名指定時
- `NoPathError(MazecraftError)`: スタートからゴールへの経路が存在しない場合

---

## 5. 生成アルゴリズム（Generators）

### 5.1 インターフェース & レジストリ
- `Generator` プロトコル:
  - `name: str`（識別名）
  - `description: str`（CLI 一覧表示用の簡潔な説明）
  - `generate(self, grid: Grid[CellT], *, rng: random.Random) -> None`: 渡されたグリッドに通路を掘る
- レジストリ:
  - `register_generator(...)` / `get_generator(name: str)` / `list_algorithms() -> list[AlgorithmInfo]`
  - CLI と高レベル API はともにレジストリを参照し、新アルゴリズム追加時の変更箇所を最小化する。

### 5.2 v0.1 実装アルゴリズム
1. **`dfs`**（Recursive Backtracker）
   - 特徴: 長く曲がりくねった一本道が多く、見栄えの良い定番迷路を生成。
   - 実装方針: Python の再帰上限（`RecursionError`）を避けるため、明示的スタックを用いた反復実装とする。
2. **`kruskal`**（Randomized Kruskal）
   - 特徴: 全体が均質で、短い行き止まりや分岐がバランス良く分布する迷路を生成。
   - 実装方針: 全隣接エッジをシャッフルし、Union-Find（素集合データ構造）で閉路を作らないエッジを順に結合する。

---

## 6. 解法（Solvers）

- **`ShortestPathSolver`**:
  - 幅優先探索（BFS）により `start` から `goal` への最短経路を `list[Coord]`（始点・終点を含む）として返す。
  - 完全迷路だけでなく、将来のブレイド迷路（ループあり）でも最短経路を保証する。
  - 到達不能な場合は `NoPathError` を送出する。

---

## 7. 描画（Renderers）

### 7.1 `SvgStyle`（dataclass）

| フィールド | 型 | デフォルト値 | 説明 |
| :--- | :--- | :--- | :--- |
| `cell_size` | `float` | `24.0` | 1マスの幅・高さ |
| `wall_width` | `float` | `2.0` | 壁線の太さ |
| `wall_color` | `str` | `"#111111"` | 壁線の色 |
| `background_color` | `str \| None` | `"#ffffff"` | 背景色（`None` で背景なし・透過） |
| `padding` | `float` | `16.0` | 外周余白 |
| `line_cap` | `Literal["round", "square", "butt"]` | `"round"` | 線端形状 |
| `line_join` | `Literal["round", "miter", "bevel"]` | `"round"` | 線結合形状 |
| `open_entrances` | `bool` | `True` | 外周上にある `start`/`goal` の外周壁を1辺開口 |
| `solution_color` | `str` | `"#e63946"` | 解答ラインの色 |
| `solution_width` | `float \| None` | `None` | 解答ライン太さ（`None` 時は `cell_size * 0.25`） |
| `solution_dasharray` | `str \| None` | `None` | 解答ラインの破線パターン（例: `"6 4"`） |

### 7.2 `SvgRenderer` 仕様
- **SVG 構造**: 標準ライブラリ `xml.etree.ElementTree` を用いて妥当な XML / SVG 1.1 を生成（`xmlns`, `width`, `height`, `viewBox` を設定）。
- **壁描画と最適化**: 隣接する同一直線上の壁セグメントをマージして描画し、SVG ファイルサイズを小さく・角の継ぎ目を綺麗に保つ。
- **外周開口ルール（`open_entrances=True`）**:
  - `start` が外周に接している場合、`左 → 上 → 右 → 下` の優先順で最初に見つかる外周辺を開口する（左上 `(0, 0)` は左辺が開口）。
  - `goal` が外周に接している場合、`右 → 下 → 左 → 上` の優先順で最初に見つかる外周辺を開口する（右下 `(w-1, h-1)` は右辺が開口）。
  - 内側セルが指定されている場合は開口しない。
- **解答ライン**: `solution` が渡された場合、経路上の各セル中心座標を結ぶ `<polyline>` を描画する。

### 7.3 `TextRenderer` 仕様
- Unicode ボックス罫線文字（`┌`, `─`, `┬`, `┐`, `│`, `├`, `┼`, `┤`, `└`, `┴`, `┘` 等）を用いて 2D 迷路を端末確認用テキストとして出力する。
- `solution` が渡された場合は通路中央に経路マーカー（例: `·` / `*`）を表示できる。

---

## 8. 公開 API 仕様（二層構造）

### 高レベル API（`mazecraft` トップレベル）
```python
def generate(
    width: int,
    height: int,
    *,
    algorithm: str = "dfs",
    seed: int | None = None,
    start: Coord | None = None,
    goal: Coord | None = None,
) -> Maze: ...


def solve(
    maze: Maze,
    *,
    start: Coord | None = None,
    goal: Coord | None = None,
) -> list[Coord]: ...


def render_svg(
    maze: Maze,
    *,
    style: SvgStyle | None = None,
    solution: Sequence[Coord] | None = None,
) -> str: ...


def render_text(
    maze: Maze,
    *,
    solution: Sequence[Coord] | None = None,
) -> str: ...


def list_algorithms() -> list[str]: ...
```

### コンポーネント API
`RectGrid`, `Maze`, `BacktrackerGenerator`, `KruskalGenerator`, `ShortestPathSolver`, `SvgRenderer`, `SvgStyle`, `TextRenderer` 等を直接インポート・拡張利用可能。

---

## 9. CLI 仕様（サブコマンド型）

エントリーポイント: `mazecraft`（および `python -m mazecraft`）

### `mazecraft generate`
迷路を生成して SVG またはテキストを出力する。

```bash
mazecraft generate -w 20 -H 15 -a dfs --seed 42 --solve -o maze.svg
mazecraft generate -w 10 -H 10 --format text --solve
```

- `-w, --width <int>`: 幅（デフォルト: `20`）
- `-H, --height <int>`: 高さ（デフォルト: `20`）
- `-a, --algorithm <name>`: アルゴリズム名（デフォルト: `dfs`）
- `--seed <int>`: 乱数シード
- `--solve`: 最短経路を解答ラインとして重ね描き
- `--format <svg|text>`: 出力形式（デフォルト: `svg`）
- `-o, --output <path>`: 出力ファイルパス（省略時は標準出力）
- SVG スタイル系オプション:
  - `--cell-size <float>`
  - `--wall-width <float>`
  - `--wall-color <str>`
  - `--bg-color <str>`（`"none"` 指定で透過）
  - `--padding <float>`
  - `--line-cap <round|square|butt>`
  - `--line-join <round|miter|bevel>`
  - `--open-entrances` / `--no-open-entrances`
  - `--solution-color <str>`
  - `--solution-width <float>`
  - `--solution-dasharray <str>`

### `mazecraft list-algorithms`
登録済みアルゴリズムの名前と説明を一覧表示する。

---

## 10. 開発環境・品質基準

- **Python**: `>=3.12`
- **パッケージ管理・ビルド**: `uv` + `hatchling`（`src/` レイアウト）
- **静的解析・フォーマット**:
  - `ruff`（lint: `E, W, F, I, B, UP, D, RUF`、Google スタイル Docstring、日本語向け `D415` および `RUF001-003` 除外）
  - `basedpyright`（`typeCheckingMode = "standard"`、`include = ["src", "tests"]`）
- **テスト**: `pytest` + `pytest-cov`
  - 生成迷路の数学的性質（連結性・木構造/閉路なし・シード再現性）、最短経路の正当性、SVG XML 妥当性、CLI 引数・出力の E2E テストを実施。

---

## 11. 将来ロードマップ（v0.2 以降）

- **アルゴリズム拡充**: Randomized Prim, Recursive Division, Wilson, Aldous-Broder, Eller, Binary Tree, Sidewinder 等
- **加工・解析機能**: ブレイド化（ループ追加）、マスク/任意形状切り抜き、距離マップ算出・最遠点ゴール自動決定、難易度メトリクス
- **描画・出力拡充**: プリセットテーマ（`classic`, `blueprint`, `dark` 等）、距離グラデーション/ヒートマップ、印刷用紙サイズ（A4/Letter・mm単位）、PNG（オプション依存）/ JSON 出力
- **グリッド拡張**: 六角形・三角形・極座標（円形）グリッド
