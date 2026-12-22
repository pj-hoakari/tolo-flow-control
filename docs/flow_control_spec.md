# Flow Control 入出力仕様

package: `tolo.flow.v1`
実現するコンテキスト: flow_control_context.md（ドメイン定義 flow_control_domain.md）
役割: 危険箇所のリスクを下げる大局的な誘導提案の生成。ステートレス
呼び出し元は観測のみ（観測が ACL として翻訳・オーケストレート）
呼び出しは Service Gateway を経由しない直接の同期 RPC（補足「呼び出し経路と認可」）

## RPC 一覧

| RPC | 説明（ユビキタス言語） | 呼び出し元 | 認可 | 関連ドメインイベント |
|---|---|---|---|---|
| Optimize | 観測が Flow の型へ変換したグラフ・観測値と、履歴の要約・検知状態・手動介入・参照値・解決済みの設定値を受け取り、トリガー評価と近似最適化を行い、判定・提案（ルートの重要度・方向・通行制限・迂回経路・境界制御）・更新後の検知状態・フィードバック値・診断を返す | 観測のみ | インフラ層の到達制御（Service Gateway 非経由。補足参照） | SurgeTriggered／HighStagnationTriggered／PunctureTriggered／ScheduleTriggered／DangerFlagRaised・Lowered／WatchStateEntered／TriggerEnqueued／QueueMergedFired・QueueDiscarded／Optimized／WeightedRoutesComputed／DirectionProposed／BoundaryControlProposed／RestrictionProposed／OptimizationSkipped／FeedbackEmitted |

ステートレスのため RPC は 1 つ
発生したドメインイベントは応答（`verdict`・`optimization_result`・`updated_detection_state`・`diagnostics`）として表現し、永続化は観測が行う。対応は flow_control_context.md に示す

## proto 定義

proto の原本は tolo-flow-control の `proto/tolo/flow/v1/flow.proto` とし、ORAS の成果物 `ghcr.io/pj-hoakari/tolo-flow-control-proto` で配布する。
Observation はこの成果物を取得して Go のコードを生成する。
本書は最上位のメッセージと判定だけを写し、下位のメッセージ（グラフ、観測値、履歴の要約、検知状態、提案、設定値など）の定義は原本に従う。
原本は共有カーネル（`tolo.kernel.v1`）を import しない。

```proto
syntax = "proto3";
package tolo.flow.v1;

service FlowControlService {
  rpc Optimize(OptimizeRequest) returns (OptimizeResponse);
}

message OptimizeRequest {
  optional string request_id = 1;
  optional string schema_version = 2;
  optional string event_id = 3;
  TenantContext tenant_context = 4;
  Graph graph = 5;
  Observations observations = 6;
  HistoryDigest history_digest = 7;
  DetectionState detection_state = 8;
  Reference references = 9;
  optional OptimizationResult previous_result = 10;
  repeated Event events = 11;
  ResolvedConfig config = 12;
  google.protobuf.Timestamp server_time = 13;
  EventContext event_context = 14;
}

message OptimizeResponse {
  optional string request_id = 1;
  optional Verdict verdict = 2;
  DetectionState updated_detection_state = 3;
  FeedbackValues feedback_values = 4;
  Diagnostics diagnostics = 5;
  optional OptimizationResult optimization_result = 6;
  int64 elapsed_ms = 7;
}

enum Verdict {
  VERDICT_UNSPECIFIED = 0;
  VERDICT_OPTIMIZED = 1;
  VERDICT_QUEUED = 2;
  VERDICT_SKIPPED_NO_TRIGGER = 3;
  VERDICT_SKIPPED_COOLDOWN = 4;
  VERDICT_SKIPPED_WARMUP = 5;
  VERDICT_SKIPPED_TIME = 6;
  VERDICT_ERROR_SIZE_EXCEEDED = 7;
  VERDICT_ERROR_INVALID_INPUT = 8;
}
```

### 要求の各フィールド

| フィールド | 内容 | 用意する側 |
|---|---|---|
| `request_id`・`schema_version`・`server_time` | 要求の識別、スキーマの版（`request/1`）、判定に使う現在時刻 | 観測 |
| `event_id`・`tenant_context`・`event_context` | 最適化の単位となるイベントとテナント（`tenant_id`）、イベントの性質を表す区分（`term`）と使える履歴の時間 | 観測 |
| `graph` | Flow 独自のグラフ（ノードとエッジ）。グラフ編集から取得した現在の版を、観測が変換する | 観測（所有はグラフ編集） |
| `observations` | エッジの流量・停滞量とノードの滞留量。観測スナップショットのスコアを、観測が変換する | 観測 |
| `history_digest` | 同一イベントの過去の観測値から事前に計算した統計と時系列 | 観測 |
| `detection_state` | 前回の応答の `updated_detection_state` | 観測（構造は Flow が所有） |
| `references` | 他テナント由来の参照値（コールドスタート用） | 観測（生成は参照値集約） |
| `previous_result` | 直前の `OPTIMIZED` の判定の最適化結果。観測が渡さない条件は `design/flow_control/flow_control_external_integration_v0.md` §3.2.8 | 観測 |
| `events` | 手動介入と予定（危険フラグの上げ下げ、予定された流入など） | 観測 |
| `config` | 判定と最適化の設定値。外部でマージした最終値を受け取り、Flow はマージしない。求解モード（軽量／厳密）もここで指定する | 観測 |

### 判定（Verdict）

| 値 | 意味 |
|---|---|
| `VERDICT_OPTIMIZED` | 最適化を実行し、提案を生成した |
| `VERDICT_QUEUED` | トリガーを検出したが、クールタイム中のためキューに積んだ |
| `VERDICT_SKIPPED_NO_TRIGGER` | トリガーを検出せず、クールタイム外だった |
| `VERDICT_SKIPPED_COOLDOWN` | トリガーを検出せず、クールタイム中だった |
| `VERDICT_SKIPPED_WARMUP` | 対象がウォームアップ中で、手動トリガーもなかった |
| `VERDICT_SKIPPED_TIME` | 計算時間の上限を超えたため打ち切った |
| `VERDICT_ERROR_SIZE_EXCEEDED` | グラフの規模が上限（ノード 20、エッジ 100）を超えた |
| `VERDICT_ERROR_INVALID_INPUT` | 入力が不整合だった（テナント ID の不一致など） |

## 補足

- 呼び出し経路と認可: 本サービスへの呼び出しは Service Gateway を経由しない（service_gateway.md の例外。Auth・Edge Bridge Service に並ぶ）
  リクエストとレスポンスがグラフと履歴を同梱する最重量のペイロードであり、Service Gateway は認証・認可以外の処理をこのペイロードに加えないため、型付き委譲によるデコードと再シリアライズを毎サイクル行わない
  Observation 以外から到達できないことはインフラ層で保証する（Compose 環境はネットワーク構成、Cloud Run 環境は ingress 制限と Observation の実行 SA への Invoker IAM。service_transport.md）。本サービスはワークロード資格情報と内部JWTを要求しない
  テナント境界は `tenant_id`／`event_id` の必須受領（下記の検証点）と、強制点を観測に集約する現行の分担で維持する
  監査相関のため、呼び出し元は W3C Trace Context（`traceparent`）をリクエストメタデータで伝搬する
- 不変条件の検証点: `event_id`、`tenant_context.tenant_id`、`event_context.term` はいずれも必須（欠落と `EVENT_TERM_UNSPECIFIED` は `invalid_argument`）、グラフ・検知状態・履歴の要約は毎回受領（保持しない）
  観測・履歴の要約・イベント・設定（`throughput_target_edges`／`throughput_max_per_edge`）がグラフにない ID を参照する要求も `invalid_argument` を返す（ADR-0154）
- 履歴の同梱方式の採用理由: 本サービスを純関数に保ち、リクエスト完結（再現性・テスト容易性）とテナント保護境界の強制点を観測1箇所に維持するため
  観測の永続化層（PostgreSQL の時系列テーブル。Observation）は観測コンテキスト内部の実装詳細であり、本サービスは直接参照しない
- 履歴の要約（`history_digest`）の統計と時系列は観測が事前に計算する。時系列窓の期間はイベントの観測設定値（観測が保持する `ObservationSettings.history_window_days`。既定 30 日）に従い観測が決める。履歴が短いときの縮退は、利用できる履歴の長さと観測要素ごとの履歴の状態で決め、イベントの期間区分では決めない（ADR-0131）
- `event_context.term` はイベントの性質（短期＝会期が数日に満たないイベント、長期＝会期が数日以上にわたるイベント）を表し、観測がイベント種別から決める。履歴がどれだけたまっているかは `event_context.available_history_hours` だけで表す。本サービスは `term` を縮退の判定に使わない（ADR-0131）
- 設定値（`config`）の取得元は未確定であり実装フェーズで確定する。それまで観測は既定値を渡す
- 悉皆でないスコア（共有カーネルの `exhaustive = false`）は、観測が本サービスへ渡さない（Observation）。本サービスの入力は悉皆計測のスコアに限り、型は悉皆性の欄を持たない
  悉皆でないスコアは容量ヒントとの比較とポイント間の大小比較に使えず、許されるのは履歴パーセンタイルによる高停滞判定だけである。この用途で本サービスが使う必要が生じたときに、悉皆性の欄を足す
- エッジの容量ヒント（`Edge.capacity_hint`）は配分の上限で、方向変更可（`Edge.direction_changeable`）とは独立に入る。一方通行化と解除の提案の対象は、方向変更可で容量ヒントを持つエッジに限る（ADR-0170、ADR-0178）。`direction_changeable` の欄の番号は原本の proto で定める
- 応答の `feedback_values` は、判定が `optimized` のときだけ設定する。ほかの判定では設定しない（ADR-0156）
- 目的の優先順（1. 最大停滞量の近似最小化、2. 優劣つかない範囲でのスループット最大化）と安全要件の非緩和は実装制約である。応答の `optimization_result.objective_values` は両目的の値を返す
- 改善データは同一テナント内または匿名化済み参照値のみ（`references` にテナント識別子は含まれない）
- 提案の宛先はスタッフのみ（Operation の配送で開＝Realtime／閉＝Notification。観測の `GetEventOverview` でも参照できる）。ゲストへ直接配信されない
- 本サービスの型は観測の外へ出ない。提案とフィードバック値は観測が Operation の型へ、参照値は観測が Reference Aggregation の型から本サービスの型へ変換する（Observation）
- 危険度（Risk Level）は内部概念のため応答に含めない
- 入出力の型は原本の proto が定め、本仕様は最上位の構造と判定の意味を定める。数理定式化は実装フェーズで確定する
