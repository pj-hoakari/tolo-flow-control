# IPF を欠測の区間に限る変更の測定

調査日: 2026-12-22

需要推定は、観測のないアークが 1 本でもあるとグラフ全体を IPF で解く。
数理 v0 §10.2.2 と §10.4 は欠測の区間だけを IPF で解くと定めていた。
学校の場面で両者を比べ、仕様に実装を合わせるかどうかを決めた（MER-517）。
数値はすべてシミュレーションで求めた。

## 結論

実装は変えない。

- 平常時の学校では隣り合うサイクルの提案の重要度の差（L1）が 0.522 から 0.429 に下がった。ただし、この改善は OD が小さくなったことによる。全体の IPF の OD に一律 0.807 を掛け、合計を区間 IPF と同じ 0.923 人/分にするだけで、差は 0.423 まで下がった。
- `entrance>floor6_goal` の組が立つサイクルの割合は、どちらの方法でも 0.27（平常時）と 0.71（`school-relay`）で同じだった。入れ替わる量が減ったのは、立ったときの値が小さくなったためである。
- 急増の場面では OD が真値から遠ざかった。`school-relay` の OD の合計は 291 から 165 人/分に減り（真値は 14,430）、発火どうしの重要度の差は 9.31 から 9.45 に増えた。
- 発火の時刻、方向の提案、引き上げた容量ヒントはどの発火でも変わらなかった。timeline は通行制限の提案を無効にしているので、通行制限への影響は測っていない。

## 判定の基準

最初に比べる前に、次の基準を決めた。

1. 学校の timeline で、`probe_ri_l1`、`fire_ri_l1`、`swap` が下がるか同じで、`revert_changed` が増えない。
2. OD を空に近づけることで得た改善ではない。真値との差（`missing_od` と `spurious_od` の和）と、真値 OD の提案との差（`probe_vs_oracle`、`fire_vs_oracle`）が悪くならない。
3. 発火の時刻、シナリオのカタログの期待値、timeline の基準 C1〜C5 が悪くならない。
4. 観測のないアークがない場面の結果は 1 ビットも変わらない。

`school-relay` で `fire_ri_l1` と真値との差が増え、基準 1 と 2 を満たさなかった。
平常時の改善も `scale0.807` が同じだけ下げたので、基準 2 の「OD を空に近づけて得た改善」に当たる。
`src/` を変えないので、基準 3 のカタログと C1〜C5 は変更の前後で比べていない。
試作は観測のないアークがなければ今の関数の結果をそのまま返すので、基準 4 は作りから成り立つ。

## 比べた方法

| 方法 | 内容 |
|---|---|
| `whole` | 今の実装。観測のないアークか決定不能なノードが 1 つでもあれば、グラフ全体を IPF で解く |
| `sections` | 保存則で補完したアークを観測済みとして扱い（数理 v0 §10.1.2）、残った欠測のアークでつながるノードの組と、決定不能なノードをそれぞれ 1 つの区間とする。区間ごとに、入るアークと生成量を行、出るアークと吸収量を列として IPF で解き、ほかは前方伝播する |
| `sections_raw` | `sections` と同じで、補完したアークも欠測として扱う |
| `scale0.807` | `whole` の OD に一律 0.807 を掛ける。OD の大きさだけを変える対照 |

`sections` の OD は単発シナリオの 38 件のうち 30 件で `whole` と同じく真値に一致した（`results/static.md`）。答えが分かる場面で、試作が今の実装と同じ答えを出すことを確かめた。
残り 8 件では、`sections` は `high-stagnation`（真値との差が 22.45 から 0）と `grid-gate-entry-surge`（112.92 から 111.52）で真値に近づき、`stress-design-limit`（33.04 から 41.04）で遠ざかった。ほかの 5 件は `whole` と同じだった。

## 学校の結果

乱数の種 0〜4、揺れあり。値は種ごとの平均の平均である。全体は `results/school.md` にある。

| シナリオ | 方法 | OD 合計 | 真値との差 | `swap` | `probe_ri_l1` / `fire_ri_l1` | 真値 OD の提案との差 | `revert_changed` |
|---|---|---|---|---|---|---|---|
| `school-steady-noise` | `whole` | 1.144 | 39.99 | 1.614 | 0.522 / - | 7.107 | 0 / 300 |
| | `sections` | 0.923 | 39.87 | 1.301 | 0.429 / - | 7.146 | 0 / 300 |
| | `sections_raw` | 0.947 | 39.87 | 1.339 | 0.442 / - | 7.142 | 0 / 300 |
| | `scale0.807` | 0.923 | 39.90 | 1.302 | 0.423 / - | 7.131 | 0 / 300 |
| `school-relay` | `whole` | 291.0 | 14145.8 | 33.4 | - / 9.305 | 9.928 | 2 / 23 |
| | `sections` | 164.9 | 14265.5 | 27.2 | - / 9.449 | 9.956 | 2 / 23 |
| `school-spread` | `whole` | 3.905 | 123.57 | 2.635 | - / 8.841 | 10.509 | 0 / 19 |
| | `sections` | 3.031 | 123.62 | 1.889 | - / 8.817 | 10.527 | 0 / 19 |
| `school-simultaneous-spread` | `whole` | 0.644 | 106.40 | 0.784 | - / 7.609 | 10.688 | 0 / 15 |
| | `sections` | 0.399 | 106.20 | 0.541 | - / 7.609 | 10.702 | 0 / 15 |

シナリオ名の `-k1-per-report` は省いた。真値 OD の `probe_ri_l1` は 0.267 である。

## 差の出どころ

学校の timeline で観測のないアークは 17 本あり、測ったすべてのサイクルで保存則の補完が 17 本とも埋めた。
補完したあとに残るのは欠測ではなく、出入口が 2 本以上ずつあるエレベーターホールの、入口と出口の対応が決まらないことである。

`floor6_goal` に着いた人のうち、そこで終わる割合は「流入と流出の差 ÷ 流入」になる。
平常時は上りと下りが同じ量なので、この割合は小さい。
前方伝播では、残りの人は下りの流れに乗り、入口に戻った分は起点と終点が同じ組として除かれる。
種 0 では入口の生成量のうち入口に戻った分が、平常時は 25%、`school-relay` は 74% だった。
IPF では入口の生成量を `floor6_goal` の吸収量まで割り当てる。
このため前方伝播の値は小さくなる。

どちらの方法も同じ周辺量を使う。
組が立つかどうかは `floor6_goal` の吸収量が 0 かどうかで決まり、解き方では変わらない。
この入れ替わりは `experiments/od_pair_swap/rule_d_notes.md` で扱う。

## 限界

- timeline の学校の場面では補完したあとに欠測のアークが残らない。残る場面は揺れのない単発シナリオでだけ比べた。占有量変化が欠けて補完できない場面を時間に沿って回した測定はない。
- 発火は場面ごとに 15〜23 回しかない。
- 学校の OD の合計はどちらの方法でも真値の 4% に満たない。留まってから出ていく人を推定しない（ADR-0145）ためで、IPF の範囲では変わらない。

## 実行

```bash
uv run python experiments/ipf_missing_sections/static.py
uv run python experiments/ipf_missing_sections/study.py 0,1,2,3,4 school-steady-noise,school-relay-k1-per-report whole,sections,sections_raw school_a
uv run python experiments/ipf_missing_sections/study.py 0,1,2,3,4 school-spread-k1-per-report,school-simultaneous-spread-k1-per-report whole,sections,sections_raw school_b
uv run python experiments/ipf_missing_sections/study.py 0,1,2,3,4 school-steady-noise scale0.807 steady_scaled
uv run python experiments/ipf_missing_sections/analyze.py experiments/ipf_missing_sections/results/school_a.json experiments/ipf_missing_sections/results/school_b.json experiments/ipf_missing_sections/results/steady_scaled.json
```

develop（d830466）で測った。4 並列で、`static.py` は数秒、`steady_scaled` は約 3 分、`school_a` と `school_b` は合わせて約 25 分かかった（計算機を共有した状態）。
