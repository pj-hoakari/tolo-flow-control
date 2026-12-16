# timeline: 観測サイクルを時間に沿って回す

`devtools run` はシナリオごとにリクエストを 1 回だけ送るので、クールタイム、再発火、検出の遅れ、端末の台数による違いを測れない。
`timeline` は真の人の流れから計測を作り、tolo-observation の観測サイクルと同じ手順でリクエストを組み立てて、`decode_request` → `handle_request` → `encode_response` に通す。
前回の応答の `updated_detection_state` と `optimization_result` は、Observation と同じく次のサイクルへ渡す。

```sh
uv run python -m devtools timeline list
uv run python -m devtools timeline run venue-persist-k4-per-report [--seed 0]
uv run python -m devtools timeline run-all --label <label>
uv run python -m devtools timeline compare <base> <against>
```

出力先は既定で `_devout/timeline/` である。
`runs/<シナリオ>/seed<n>.json` にサイクルごとの記録と指標を、`summary.json` と `summary.md` に全体の表を書く。
`run-all` は同じ表を `history/<label>/` にも残し、`compare` はラベルどうしの指標の差を表示する。

## データの形

| 型 | 内容 |
| --- | --- |
| `Demand` | 起点から終点への流れ（人/分）、経路、時間変化（`Shape`: flat、ramp、step、waves、exp、pulse、burst。`then` に別の `Shape` を置くと、2 つの倍率を掛けた値になる） |
| `Standing` | 辺またはノードに立ち止まる人数と、その立ち上がり |
| `Device` | 端末 ID、受け持つアンカー（`edge:<id>` または `node:<id>`）、報告の周期、オフセット、遅れの幅 |
| `CyclePolicy` | `PER_REPORT`（報告ごとにサイクル、現在の Observation）または `FIXED_INTERVAL`（一定間隔） |
| `RunSpec` | グラフのプリセット、上の各値、開始前の履歴の長さ、測る長さ、変化の始まり、揺れの有無と seed、設定の上書き、辺の容量（`capacities`）、提案した向きを採用するか（`adopt_directions`） |

通過は端末と無関係に、`Demand` ごとに人ごとの時刻として先に作る（揺れありは Poisson 過程、揺れなしは期待値の累積が整数をまたぐ時刻）。
各人は経路のすべての辺を同じ時刻に通る。
各端末はその通過を自分の 30 秒の窓で数える。
このため端末の台数とオフセットを変えても、同じ seed なら同じ人の流れを数える。
カメラの誤差は `experiments/burst_noise` の 30 秒の計測の係数（周期 3、5、10 秒）を使い、乱数は seed、アンカー、窓の終わりの時刻から決める。

開始前の履歴も同じループでサイクルを回して作る。
たとえば履歴 241 分なら t = −241 分から始め、そこで出た発火は `pre_start_fires` に数える。
4 時間の履歴は 241 分にする。
オフセットをずらした端末では最初のサイクルに計測が入らない辺があり、240 分では t = 0 の時点で期間が 4 時間に届かない辺が出るためである。
指標は t = 0 以降のサイクルだけで計算する。

## 容量と向きの採用

`capacities` に置いた辺は、容量ヒントをその値にして送る。
その辺は 2 方向の通過を合わせて容量（人/分）を超えないように先着順で通し、超えた人は列に並ぶ。
列に並んだ人数は、その辺の検知人数に立ち止まる人として足し、遅れた時刻をその辺とその先の辺の通過に使う。

`adopt_directions` を付けたシナリオは、応答の方向の提案のうち KEEP でないものを、そのサイクルの時刻からすぐ採用する。
採用したあとの通過は新しい向きで経路を選び直し（決めた経路が通れなければ向きに沿った最短の経路）、次のリクエストの辺の `current_direction` も新しい向きにする。

## Go から移した規則

対象は tolo-observation の origin/main（`60eea78`）である。

| 規則 | Go の場所 |
| --- | --- |
| 報告を記録したら、そのたびにサイクルを 1 回回す（受け付けた計測が 0 件のときを除く） | `internal/application/measurement_ingest.go`: `ReportMeasurements` |
| 窓は直近 1 分（`OBSERVATION_WINDOW` の既定）、`server_time` は窓の終わり | `cmd/server/main.go`: `defaultObservationWindow`、`observation_cycle.go`: `Run` |
| 窓の終わりから 15 分（`MaxHold`）より古い計測は読まない | `internal/domain/snapshot.go`: `NewSnapshot`、`MaxHold` |
| 流量は観測点ごとに最新の計測 1 件の率（件数 ÷ その計測の分） | `snapshot.go`: `NewSnapshot`、`measurement.go`: `RateIn`、`RateOut` |
| 検知人数は窓の中の計測の平均、窓に計測がなければ最新の値で HOLD | `snapshot.go`: `NewSnapshot`、`compose` |
| 計測が一つもない観測点は INVALID。辺には流量 0 の INVALID を送り、停滞は送らない | `snapshot.go`: `compose`、`flow_client.go`: `flowObservations` |
| 同じアンカーの複数のカメラは平均する（ADR-0134） | `snapshot.go`: `averageCameraScores` |
| ノードの占有の変化は直近 5 分の検知人数の回帰の傾き。点が 2 つ未満か幅が 2.5 分未満なら送らず、HOLD でも送らない（ADR-0135） | `snapshot.go`: `peopleTrend`、`flow_client.go`: `flowObservations` |
| `same_sensor_flow` は検知人数があり観測点が 1 つのとき真 | `snapshot.go`: `route` |
| 時間分解能は max(計測の長さ, 窓の長さ) | `flow_client.go`: `newOptimizeRequest` |
| 辺はすべて VECTOR、容量のヒントはそのまま | `flow_client.go`: `flowGraph` |
| 窓の系列は直近 30 分の保存済みスナップショット（`window_end` 順）。OK の辺だけを含み、今回のスナップショットは含まない | `observation_cycle.go`: `Run`、`snapshot.go`（db）: `ListSnapshotsEndingAfter`、`flow_client.go`: `flowHistoryDigest` |
| 辺の統計は保存したスナップショットのうち停滞のある辺から集計し、P90 は `arc_stagnation_bucket` の桶で累積 0.9 以上の最小の桶 | `internal/infra/db/snapshot.go`: `SaveSnapshot`、`SummarizeArcHistory`、`migrations/000001_init.up.sql` |
| 流量の P90 と自由流の滞在は流量と滞在の桶から求める | `db/snapshot.go`: `summarizeArcFlowDwell` |
| η は同じ観測点の標本が 12 以上ならその回帰、足りなければ全体の回帰 | `internal/domain/snapshot.go`: `FlowSensitivityEta`、`eta` |
| P90、基準、η、流量 P90 は期間が 4 時間以上のときだけ送り、`completeness` は確立した辺 ÷ 全辺 | `flow_client.go`: `flowHistoryDigest` |
| `available_history_hours` は最も古いスナップショットの窓の始まりからの時間 | `observation_cycle.go`: `availableHistory` |
| 前回の状態と結果は、判定にかかわらず最後に保存した結果から取る。結果がなければ `previous_result` を送らない。どちらも protojson で保存して読み直す | `observation_cycle.go`: `Run`、`flow_client.go`: `Optimize`、`newOptimizeRequest` |
| 設定は `defaultFlowConfig` をそのまま写す | `flow_client.go`: `defaultFlowConfig` |
| 期間は SHORT（イベント種別の既定） | `flow_client.go`: `flowEventTerm` |

## 簡略化したところ

- サイクルは一つずつ順に回す。重なったサイクルによる上書き（MER-456）や最適化中の RESOURCE_EXHAUSTED（MER-457）は扱わない。
- 端末の構成は途中で変わらないので、`SENSOR_SET_CHANGED` のイベントと、それに伴う履歴の切り捨ては起きない（`sensor_set.go`）。
- 観測点はすべて稼働中とし、ハートビートの途絶による OFFLINE と HOLD の延長（`HeartbeatLossHolds`）はない。
- QR の観測点はない。QR は Observations に入らない（`Exhaustive` が偽）ので、判定への影響はない。
- Go は辺の統計を 1 時間ごとの表に保存するが、ここでは辺ごとにまとめて持つ。集計は直近 30 日の表全体にかかるので、結果は変わらない。
- 報告は窓の終わりに届く。遅れは `Device.jitter_s` の一様乱数だけで、カタログではどれも 0 である。
- `request_id` とスナップショットの ID は乱数でなく連番にする。
- 一方通行の辺は移していない。どの辺も BIDIRECTIONAL_PRIOR で送る。venue と school には一方通行の辺がない。
- 人は経路の辺を同じ時刻に通り、辺から辺への移動にかかる時間はない。容量を置いた辺の列で遅れたときだけ、その先の辺を遅れた時刻に通る。容量を置く辺は経路ごとに 1 つまでとする。
- 検知人数の真の値は帯にいる歩行者（通過数 ÷ 30 秒 × 5 m ÷ 1.2 m/s）と立ち止まる人の和である。ノードは `node_people` と立ち止まる人の和である。

## 指標

| 指標 | 定義 |
| --- | --- |
| fires | t = 0 以降の OPTIMIZED の時刻。トリガーがなく、一方通行の見直し（ONE_WAY_REVIEW）だけで出た OPTIMIZED は数えない |
| false fires | 変化のないシナリオでは発火すべてを、変化のあるシナリオでは始まりより前の発火を数える |
| delay | 始まり以降の最初の発火 − 始まり。測る時間の中で発火しなければ miss。始まりの時点でクールタイム中なら masked |
| refire | 続けて起きた発火の間隔 |
| proposals/h | 発火数 ÷ 測った時間 |
| invariance mismatches | 同じ seed の比較先のシナリオとの発火時刻の食い違い。1 分以内の対を貪欲に組み、組めなかった発火を両側とも数える。比較先ごとに 1 行 |
| RI L1 | 続けて起きた OPTIMIZED どうしの経路の重要度（辺と向きごと）の差の絶対値の和の平均。括弧は対の数 |
| demand CV ratio | 変化のないシナリオで、サイクルごとの OD 需要の合計の変動係数 ÷ 観測した流量の合計の変動係数。丸括弧は run の数、角括弧は OD 需要の合計と流量の合計の平均（人/分） |
| explained | 応答が理由を自分で示すサイクルの割合 |
| direction events | `adopt_directions` のシナリオで採用した向きの変更の時刻と、辺と向き |

OD 需要は応答には出ない。
変化のないシナリオでは Forecasting が動かないので、`demand_probe` を付けたシナリオに限り、サイクルごとに同じリクエストで `forecast()` を別に呼んで求める。
これは測るための呼び出しで、応答には影響しない。

explained は次のとおり判定する。

- OPTIMIZED: `diagnostics.trigger_evidences` が 1 件以上ある。
- SKIPPED_NO_TRIGGER: 判定そのものが「条件を満たした対象がない」という理由なので、常に満たす。
- QUEUED、SKIPPED_COOLDOWN、SKIPPED_WARMUP、SKIPPED_TIME: 抑えた対象を `trigger_evidences` か `warnings` で 1 件以上示す。
- ただし、キューが空のままの SKIPPED_COOLDOWN は、抑えたトリガーがないので SKIPPED_NO_TRIGGER と同じく常に満たす。
- エラー: 満たさない。

指標のうち invariance mismatches、false fires、refire、explained、direction events には合否の基準（C1〜C5）がある。
基準の内容と既知の違反は `devtools/scenario_catalog.md` の「timeline の合否の基準」にあり、`uv run python -m devtools catalog --timeline <summary.json>` で結果を検査できる。

## カタログ

| シナリオ | 確かめる性質 | 内容 |
| --- | --- | --- |
| `venue-steady-noise` | P2、P3 | 変化なし、揺れあり、120 分 |
| `venue-steady-dwell` | P3 | `venue-steady-noise` に、hallA で終わる流れ（in→hallA）と hallA から始まる流れ（hallA→out）を 6 人/分ずつ足す。hallA の人数は一定のままで、留まる人が入れ替わる |
| `venue-surge-ramp4`、`venue-surge-step3` | 検出の遅れ | 30 分から hallA を通る流れが 15 分で 4 倍、または 3 倍の段差。始まりから 60 分を測る |
| `venue-surge-ramp4-hist15`、`-hist0` | P4 | 上の 4 倍を、開始前の履歴 15 分と 0 分で |
| `venue-persist-k{1,4}-{per-report,fixed30}[-clean]` | P1、P2 | 20 分から、hallA を通る流れが 15 分で 4 倍まで上がって元に戻る波を 30 分ごとに繰り返し、`e_j1_hallA` に 5 人が立ち止まる状態が 120 分続く。1 台と、オフセットをずらした 4 台。`-clean` は揺れなし |
| `venue-persist-k4-aligned-per-report[-clean]` | P1 | 上の 4 台をオフセットなしで。計測は 1 台のときと同じになり、違いはサイクルの回数だけになる |
| `venue-persist-plateau` | P2 | 波でなく、4 倍に上がったまま 120 分続く |
| `venue-growth-<cadence>` | P1 | 20 分から hallA を通る流れが毎分 6% の割合で 120 分増え続け（約 1300 倍）、`e_j1_hallA` に 5 人が立ち止まる。急増と停滞警戒がクールタイムの間も成り立ち続ける |
| `venue-worsen-<cadence>` | refire | `venue-persist-plateau` の流れと立ち止まりに加えて、52 分（最初の提案から約 20 分後）から 5 分で流れが 3 倍に、立ち止まる人が 25 人になる |
| `venue-mild-<cadence>` | P2 | 20 分から流れが毎分 6% の割合で 30 分だけ増え（約 6 倍）、5 人が立ち止まる。条件が成り立つのはクールタイムの前半だけである |
| `venue-growth-with-diversity-<cadence>`、`venue-worsen-with-diversity-<cadence>` | P1、P2 | 上の growth と worsen で、多様性しきい値を既定の 3 のままにする。`<cadence>` は `k1-per-report`、`k4-per-report`、`k4-fixed30` |
| `venue-growth-diversity1-<cadence>` | P1、P2 | 上の growth で、多様性しきい値を 1 にする。`<cadence>` は `k1-per-report` と `k4-per-report` |
| `venue-spread-diversity1-<cadence>` | refire | 20 分から hallB を通る流れが 15 分で 4 倍になり `e_j1_hallB` に 5 人が立ち止まる。45 分から hallA を通る流れも 15 分で 4 倍になり `e_j1_hallA` に 5 人が立ち止まる。多様性しきい値は 1。`<cadence>` は `k1-per-report` と `k4-per-report` |
| `venue-persist-plateau-hist15`、`-hist0` | P4 | 上の 4 倍と立ち止まりを、開始前の履歴 15 分と 0 分で。始まりから 60 分を測る |
| `venue-persist-plateau-cold5` | P4 | 履歴 0 分で、5 分から上の 4 倍と立ち止まりが始まる。窓がまだ短いうちの変化 |
| `venue-surge-ramp2-standing`、`venue-surge-slow45-standing` | 検出の遅れ | 30 分から hallA を通る流れが 15 分で 2 倍、または 45 分で 4 倍になり、同時に `e_j1_hallA` に 5 人が立ち止まる |
| `venue-standing-steady-flow` | P2 | 流れは変わらず、30 分から `e_j1_hallA` に 5 人が立ち止まる。流量が増えないので発火しないのが正しい |
| `venue-steady-low-p10` | P2 | 流れを 5/12 倍（hallA を通る流れが毎分 5 人）にし、揺れを周期 10 秒の係数にする |
| `venue-standing-steady-low-p10` | P2 | 上の少ない流れと揺れで、30 分から `e_j1_hallA` に 5 人が立ち止まる |
| `venue-standing-j1j2-steady-low-p10` | P2 | 上と同じで、立ち止まる辺を流れの最も少ない `e_j1_j2` にする |
| `venue-standing-j1j2-steady-low-p10-k4`、`-k4-aligned` | P1、P2 | 上を、オフセットをずらした 4 台と、オフセットなしの 4 台で |
| `venue-persist-plateau-k4`、`-k4-aligned` | P1 | `venue-persist-plateau` を、オフセットをずらした 4 台と、オフセットなしの 4 台で |
| `venue-steady-cold` | P2、P4 | 変化なしで、開始前の履歴 0 分 |
| `venue-steady-dip` | P2 | 30 分から 10 分だけ hallA を通る流れが 0.3 倍に下がって戻る |
| `venue-steady-bursts[-hist15]` | P2、P4 | 履歴の始まりから、hallA を通る流れが 15 分ごとに 3 分だけ 3 倍になる。履歴にも同じ波があるので発火しないのが正しい。`-hist15` は開始前の履歴 15 分 |
| `school-steady-noise` | P2、P3 | school で、北階段で 6 階へ上がり南階段で戻る流れ（MER-414） |
| `school-spread-<cadence>` | refire | school で、20 分から北の階段を上る流れが、45 分から南の階段を下る流れが 15 分で 4 倍になり、それぞれの 1 階と 2 階の間の階段に 5 人が立ち止まる。多様性しきい値は既定の 3。`<cadence>` は `k1-per-report` と `k4-per-report` |
| `school-relay-<cadence>` | P1、P2 | school で、20 分から北の階段を上る流れが、22 分から南の階段を下る流れが毎分 6% の割合で増え続け、それぞれの 1 階と 2 階の間の階段に 5 人が立ち止まる。2 組のルートが M + δ 分より短い間をおいて発火し、どちらも条件が続く。多様性しきい値は既定の 3。`<cadence>` は `k1-per-report` と `k4-per-report` |
| `school-simultaneous-spread-<cadence>` | refire | school で、20 分から北の階段を 1 階から 2 階へ上る流れが加わって 10 分で毎分 4 人から 40 人に増え、`e_north_stairs_f1_2` に 5 人が立ち止まる。どちらも 31 分で止む。55 分から南の階段を下る流れが 15 分で 4 倍になり、`e_south_stairs_f1_2` に 5 人が立ち止まる。85 分から、北の階段の 1 階から 2 階と、2 階から 5 階に同じ流れが加わり、`e_north_stairs_f1_2` と `e_north_stairs_f3_4` に 5 人が立ち止まる。最初の発火の起点の `e_north_stairs_f1_2` は南の即時の発火で始まり直したクールタイムの途中でまた混み、最後の発火から 60 分以上たってからキューにそろう。多様性しきい値は既定の 3。`<cadence>` は `k1-per-report` と `k4-per-report` |
| `venue-fill-drain[-clean]` | P3 | `venue-steady-noise` に、30 分から 10 分間 in→hallA を 6 人/分足して hallA に 60 人ためる。60 分から 10 分間 hallA→out を 6 人/分足して同じ 60 人をはけさせる |
| `ring-transfer[-clean]` | P3 | Closed モードの `closed-ring`。n0 と n3 の間を 10 人/分ずつ行き来する流れに、30 分から 10 分間 n0→n3 を 6 人/分、60 分から 10 分間 n3→n0 を 6 人/分足し、60 人を移す |

`<cadence>` は `k1-per-report`、`k4-per-report`、`k4-aligned-per-report`、`k4-fixed30`、`k4-fixed15` の 5 通りで、どれも `k1-per-report` と発火時刻を比べる。
`k4-fixed15` は 15 秒ごとにサイクルを回し、Observation を 2 つ動かしたときの近似とする。
growth、worsen、mild の組は多様性の条件が成り立たないようにする（`queue_diversity_threshold` を 99 にする）。
hot path の 4 辺がそろって条件を満たすとき、多様性の条件によらずに、ほかの規則で発火し直すかを測るためである。
