# 大域フローコントロールコンテキスト 入出力整理

ドメイン定義: flow_control_domain.md
デプロイ単位: flow_control_spec.md
ステートレスのため、RPC は Optimize の1つだけである。ドメインイベントは応答の中で表現し、永続化は観測が行う

## ドメインイベント↔入出力 対応

| ドメインイベント | 応答での表現 |
|---|---|
| SurgeTriggered／HighStagnationTriggered／PunctureTriggered | `diagnostics.trigger_evidences`（`source` が種類を示す） |
| ScheduleTriggered | 要求側の `events`（予定された流入・属性変更）が契機。応答で一対一に対応するフィールドはない |
| DangerFlagRaised／DangerFlagLowered | 要求側の `events`（`EVENT_KIND_DANGER_FLAG_UP`／`DOWN`）が契機。発火は `diagnostics.trigger_evidences`（`TRIGGER_EVIDENCE_SOURCE_DANGER`） |
| WatchStateEntered | `updated_detection_state.arc_watch_states` |
| TriggerEnqueued | `updated_detection_state.trigger_queue` への追加（`VERDICT_QUEUED`） |
| QueueMergedFired／QueueDiscarded | `updated_detection_state.trigger_queue` からの除去。統合の根拠は `diagnostics.trigger_evidences`（`QUEUE_DIVERSITY` と、キューのエントリごとの積んだトリガーの種類。エントリの `queued` は true）。破棄は `QUEUE_EXPIRED` |
| Optimized | `VERDICT_OPTIMIZED`。トリガーのないサイクルで一方通行の見直しが解除を採ったときも含み、解除したルートごとに `diagnostics.trigger_evidences` へ `TRIGGER_EVIDENCE_SOURCE_ONE_WAY_REVIEW` を記録する（ADR-0170） |
| WeightedRoutesComputed | `optimization_result.route_importance` |
| DirectionProposed | `optimization_result.direction_proposal` |
| BoundaryControlProposed | `optimization_result.boundary_control` |
| RestrictionProposed | `optimization_result.restriction_proposal` |
| OptimizationSkipped | `VERDICT_SKIPPED_*`。エラー（`VERDICT_ERROR_*`）もイベントとしてはスキップに含める |
| FeedbackEmitted | `feedback_values` |

迂回経路の提案（`optimization_result.detour_paths`）に対応するドメインイベントはない

## スタッフ→システム接点（現場誘導）

DangerFlagToggledByOperator／ScheduleEventRegistered／CongestionManuallyReported は観測の ManualInterventionService が受け付け、`OptimizeRequest.events` に変換して同梱される。危険フラグは立っている間、`OptimizeRequest.graph` のエッジとノードの `danger_flag` と容量の上限としても渡す。混雑の手動報告に対応する `events` の種類は未確定であり実装フェーズで確定する（観測コンテキスト）

RouteDirectionSetByOperator（スタッフが採ったルートの向き）は観測の ManualInterventionService.SetRouteDirection が受け付けて保存し、`events` ではなく、`OptimizeRequest.graph` のエッジの現在の向き（`current_direction`）として渡す（ADR-0170）

容量ヒント（`Edge.capacity_hint`）は、方向変更可かどうかによらず観測が入れる。値はグラフで入れた値、危険フラグを立てた時点の流量の最小の順に観測が決め、どちらもないときは、方向変更可のルートではイベントで最初に得た流量の自己 P90 の 2 倍、方向変更可でないルートでは停滞警戒の条件が成り立っていたサイクルの通過量から求めた値とする。方向変更可（`Edge.direction_changeable`）はグラフのルートの方向変更可を写し、一方通行化と解除の候補を決める（ADR-0172、ADR-0178）

通行制限の提案（機能2）は、観測設定値で有効にしたイベントでだけ使う。観測は `config.restriction_proposal_enabled` を true、`config.tau_danger_threshold` を 1.5 とし、`history_digest.window_series` に `directional_flow_samples` を入れる（ADR-0173）

RouteRestrictionSetByOperator（スタッフが閉じたルート）は観測の ManualInterventionService.SetRouteRestriction が受け付けて保存し、機能2 を有効にしたかどうかによらず `OptimizeRequest.graph` のエッジを `enabled = false` として渡す。Flow へ送る開閉が変わったときは、`events` に `DISABLE` か `ENABLE` を 1 回入れる（ADR-0173）

## 他コンテキストとの接点

| 接点 | 対応 |
|---|---|
| 入力（グラフ・スコア・検知状態） | Flow 独自の型（`Graph`・`Observations`）と DetectionState。観測が共有カーネルの型（shared_kernel_context.md）から変換して受け渡す |
| 参照値（コールドスタート） | `OptimizeRequest.references`（生成は参照値集約。観測が参照値集約の型から変換する。参照値集約コンテキスト） |
| 提案の配信 | 観測が Operation の型へ変換し、Operation.RequestProposalDelivery へ（スタッフ間コミュニケーションコンテキスト） |
| フィードバック値の蓄積 | 観測が Operation の型へ変換し、Operation.RecordFeedbackValues へ |
