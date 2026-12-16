# シナリオテストの結果の記録

ブランチ feat/one-way-proposals-by-capacity-and-release のコミット 7be65b3 の時点で、単発シナリオと timeline の全シナリオを回した結果である。
変更の前後を比べたり評価に使ったりするために置いている。
各シナリオが何を確かめるかは `devtools/scenario_catalog.md` にある。

| ファイル | 作ったコマンド | 内容 |
| --- | --- | --- |
| `single/index.json` | `uv run python -m devtools run-all --no-images --label one-way-single` | 単発シナリオ 41 件の数値の要約（判定、根拠、需要推定、迂回、最適化の結果） |
| `timeline/summary.json`、`timeline/summary.md` | `uv run python -m devtools timeline run-all --label one-way-proposals` | timeline 74 件の指標（発火、誤発火、遅れ、再発火、重要度の揺れ、需要の揺れ、explained、採用した向きの変更） |

## 比べ方

変更のあとに同じコマンドで結果を取り、このファイルと比べる。

```sh
uv run python -m devtools run-all --no-images --label after
uv run python -m devtools compare experiments/scenario_results/single/index.json after

uv run python -m devtools timeline run-all --label after
uv run python -m devtools timeline compare experiments/scenario_results/timeline/summary.json after
uv run python -m devtools catalog --timeline _devout/history/after/summary.json
```

単発シナリオの `compare` は、結果の項目（判定、ソルバー、τ*、throughput、OD、フォールバック）に差があると `CHANGED` を表示し、終了コード 1 を返す。
記録のあとに足したシナリオと外したシナリオは、`compare` は比べない。
`catalog --timeline` は記録にないシナリオを `not in summary` と表示し、基準にはかけない。
`catalog --timeline` は timeline の結果を `devtools/scenario_catalog.md` の合否の基準 C1〜C5 で検査し、既知でない違反があると終了コード 1 を返す。
所要時間（ミリ秒）は壁時計の値で、実行した計算機と、同時に動いていた処理に左右される。
この記録の timeline は 10 並列で回し、計算機が混んでいたので、所要時間は比べる基準にならない。

結果を更新するときは、上の 2 つのコマンドで取り直し、`_devout/history/<label>/` の中身をこのフォルダに写して、冒頭のコミットを書き換える。
