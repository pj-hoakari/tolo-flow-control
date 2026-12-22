from __future__ import annotations

import statistics
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import Enum
from typing import Protocol

from ..domain import EdgeID, Graph, NodeID
from ..domain.element_state import (
    ElementState,
    ElementStates,
    Judgement,
    PunctureBasis,
    Series,
    StagnationBasis,
)
from ..domain.enums import CurrentDirection, DirectionConstraint
from ..domain.observations import Observations
from .config import ResolvedConfig
from .diagnostics import (
    EvidenceSource,
    HighStagnationEvidence,
    PartialCombinedTrigger,
    PunctureEvidence,
    QueuedEvidence,
    QueueDiversityEvidence,
    QueueExpiredEvidence,
    SkippedJudgements,
    SurgeEvidence,
    TriggerEvidence,
)
from .state import (
    ArcWatchState,
    DetectionState,
    QueuedTrigger,
    QueuedTriggerKind,
    RetriggerEntry,
    WarmupState,
)

# 急増とパンクで流量の平均を比べる下限。絶対値の下限を持たず、流量がすべて 0 のときだけ
# 急増なし・パンクでないとする（hoakari-root ADR-0168）
EPSILON_FLOW = 0.0
# 急増の傾きで、点の時刻がすべて同じとみなす時刻の分散（分²）。流量の単位とは無関係
_EPSILON_TIME_VARIANCE = 1e-6

_TARGET_PREFIX_EDGE = "edge:"
_TARGET_PREFIX_NODE = "node:"

# evaluate_cooldown の watched_edges 既定値（パラメータ既定式での呼び出しを避ける）
_NO_WATCHED_EDGES: frozenset[EdgeID] = frozenset()


class EventKind(str, Enum):
    DANGER_FLAG_UP = "DANGER_FLAG_UP"
    DANGER_FLAG_DOWN = "DANGER_FLAG_DOWN"
    DIRECTION_SWITCH = "DIRECTION_SWITCH"
    ADD_EDGE = "ADD_EDGE"
    ADD_NODE = "ADD_NODE"
    DISABLE = "DISABLE"
    ENABLE = "ENABLE"
    SCHEDULED_INFLOW = "SCHEDULED_INFLOW"
    SCHEDULED_ATTR_CHANGE = "SCHEDULED_ATTR_CHANGE"
    # 観測点構成の変更（追加・故障・交換）。受信対象はウォームアップを再開始し、
    # 当該リクエストでは履歴統計を使わず参照値フォールバックへ切替える
    SENSOR_SET_CHANGED = "SENSOR_SET_CHANGED"


@dataclass(frozen=True)
class Event:
    """
    ``"edge:<edge_id>"``: アーク対象
    ``"node:<node_id>"``: ノード対象
    """

    kind: EventKind
    target_id: str
    occurred_at: datetime
    # イベント付帯情報（例: SCHEDULED_INFLOW.expected_count）。None = 付帯情報なし
    params: tuple[tuple[str, object], ...] | None = None


@dataclass(frozen=True)
class MetricTriggerDetectionResult:
    triggered_edges: tuple[EdgeID, ...]
    fired_triggers: tuple[FiredTrigger, ...]
    evidences: tuple[TriggerEvidence, ...]
    new_state: DetectionState
    warnings: tuple[PartialCombinedTrigger, ...] = ()
    skipped: tuple[SkippedJudgements, ...] = ()


@dataclass(frozen=True)
class _StagnationEval:
    # 停滞警戒 (a) の評価結果
    established: bool  # 両条件（p90 欠損時は (a).2 のみ）が M 分以上継続
    watch_since: datetime | None  # 条件継続の計時開始時刻（条件が破れれば None）
    percentile_breached: bool  # (a).1
    delta_breached: bool  # (a).2
    last_held_at: datetime | None = None


_NOT_EVALUATED = _StagnationEval(False, None, False, False)


def detect_metric_triggers(
    graph: Graph,
    observations: Observations,
    element_states: ElementStates,
    previous_state: DetectionState,
    server_time: datetime,
    config: ResolvedConfig,
) -> MetricTriggerDetectionResult:
    triggered_edges: list[EdgeID] = []
    fired_triggers: list[FiredTrigger] = []
    evidences: list[TriggerEvidence] = []
    warnings: list[PartialCombinedTrigger] = []
    skipped_by_edge: list[SkippedJudgements] = []
    new_watch_states: list[ArcWatchState] = []

    for edge in graph.enabled_edges():
        # ウォームアップ中の対象はトリガー判定を停止
        if previous_state.is_in_warmup(_edge_target_key(edge.edge_id), server_time):
            continue

        state = element_states[edge.edge_id]
        line = state.surge_line()
        zero_flow = line is not None and statistics.mean(v for _, v in line) <= EPSILON_FLOW
        surge_rate = None if line is None or zero_flow else _slope_percent_per_min(line)
        surge_threshold = config.surge_rate_threshold_percent_per_min
        surge_breached = surge_rate is not None and surge_rate > surge_threshold

        basis = state.stagnation_basis()
        if basis is not None and basis.baseline <= 0.0:
            # 基準停滞量 0 では (a).2 の比が定まらないため判定不能（ADR-0168）
            basis = None
        carried = _unexpired_watch(
            previous_state.watch_state_of(edge.edge_id),
            server_time,
            timedelta(minutes=config.high_stagnation_duration_min),
        )
        if basis is not None:
            stag = _evaluate_stagnation(
                basis,
                config.beta,
                _resumed_watch_since(
                    carried,
                    server_time,
                    state.stale_after,
                    timedelta(seconds=edge.time_resolution_s),
                ),
                config.high_stagnation_duration_min,
                server_time,
            )
        elif carried is not None and not state.out_of_scope:
            stag = _StagnationEval(
                False,
                carried.stagnation_watch_since,
                carried.percentile_breached,
                carried.delta_breached,
                carried.stagnation_last_held_at,
            )
        else:
            stag = _NOT_EVALUATED

        skipped: set[Judgement] = set()
        if surge_rate is None and not zero_flow:
            skipped.add(Judgement.SURGE)
        if basis is None:
            skipped.add(Judgement.HIGH_STAGNATION)
        if skipped:
            skipped.add(Judgement.COMBINED)
            if stag.established or surge_breached:
                held = Judgement.HIGH_STAGNATION if stag.established else Judgement.SURGE
                warnings.append(PartialCombinedTrigger(edge_id=edge.edge_id, held=held))
        elif zero_flow and stag.established:
            warnings.append(
                PartialCombinedTrigger(
                    edge_id=edge.edge_id, held=Judgement.HIGH_STAGNATION, reason="zero_flow"
                )
            )

        if basis is not None and surge_rate is not None and stag.established and surge_breached:
            fired_triggers.append(
                FiredTrigger(
                    kind=QueuedTriggerKind.HIGH_STAGNATION,
                    fired_at=server_time,
                    origin_edge_id=edge.edge_id,
                    snapshot_ref=observations.snapshot_ref,
                )
            )
            triggered_edges.append(edge.edge_id)
            evidences.append(
                HighStagnationEvidence(
                    edge_id=edge.edge_id,
                    occurred_at=server_time,
                    stagnation=basis.current,
                    percentile_threshold=basis.p90,
                    duration_min=config.high_stagnation_duration_min,
                )
            )
            evidences.append(
                SurgeEvidence(
                    edge_id=edge.edge_id,
                    occurred_at=server_time,
                    rate_percent_per_min=surge_rate,
                    threshold_percent_per_min=surge_threshold,
                )
            )
            # 発火 → クールタイム開始のため警戒状態はリセット（保持しない）
        else:
            next_watch = _build_watch_state(edge.edge_id, stag, surge_breached)
            if next_watch is not None:
                new_watch_states.append(next_watch)

        # ── パンクトリガー (d)（前処理 P・独立） ──
        if config.puncture_trigger_enabled:
            puncture = state.puncture_basis()
            dwell_ratio = None if puncture is None else _puncture_dwell_ratio(puncture)
            kappa = config.puncture_dwell_ratio_threshold
            if puncture is None:
                skipped.add(Judgement.PUNCTURE)
            elif dwell_ratio is not None and dwell_ratio >= kappa:
                fired_triggers.append(
                    FiredTrigger(
                        kind=QueuedTriggerKind.PUNCTURE,
                        fired_at=server_time,
                        origin_edge_id=edge.edge_id,
                        snapshot_ref=observations.snapshot_ref,
                    )
                )
                if edge.edge_id not in triggered_edges:
                    triggered_edges.append(edge.edge_id)
                evidences.append(
                    PunctureEvidence(
                        edge_id=edge.edge_id,
                        occurred_at=server_time,
                        flow=puncture.flow,
                        flow_p90=puncture.flow_p90,
                        dwell_ratio=dwell_ratio,
                        dwell_ratio_threshold=kappa,
                    )
                )

        if skipped and not state.out_of_scope:
            skipped_by_edge.append(
                SkippedJudgements(edge_id=edge.edge_id, judgements=frozenset(skipped))
            )

    new_state = replace(previous_state, arc_watch_states=tuple(new_watch_states))

    return MetricTriggerDetectionResult(
        triggered_edges=tuple(triggered_edges),
        fired_triggers=tuple(fired_triggers),
        evidences=tuple(evidences),
        new_state=new_state,
        warnings=tuple(warnings),
        skipped=tuple(skipped_by_edge),
    )


def _slope_percent_per_min(series: Series) -> float | None:
    # 最小二乗フィットの傾きを自己平均で正規化した変化率 %/分。算出不能なら None
    if len(series) < 2:
        return None
    (first_time, _) = series[0]
    xs = [(t - first_time).total_seconds() / 60.0 for (t, _) in series]
    ys = [v for (_, v) in series]
    x_mean = statistics.mean(xs)
    y_mean = statistics.mean(ys)
    num = sum((x - x_mean) * (y - y_mean) for (x, y) in zip(xs, ys, strict=True))
    den = sum((x - x_mean) ** 2 for x in xs)
    if den < _EPSILON_TIME_VARIANCE:
        return None
    return (num / den / y_mean) * 100.0


def _evaluate_stagnation(
    basis: StagnationBasis,
    beta: float,
    resumed_watch_since: datetime | None,
    high_stagnation_duration_min: float,
    server_time: datetime,
) -> _StagnationEval:
    stagnation = basis.current
    # (a).1: 観測停滞量が p90 以上（p90 欠損時は縮退で省略）
    percentile_breached = basis.p90 is not None and stagnation >= basis.p90
    # (a).2: 相対増分が基準停滞量比で beta 以上。分母に epsilon_0 を足さない（ADR-0168）
    # 基準停滞量 0 は呼び出し側で判定不能として除いている
    delta_breached = (stagnation - basis.recent) / basis.baseline >= beta

    condition_now = (
        (percentile_breached and delta_breached) if basis.p90 is not None else delta_breached
    )
    if not condition_now:
        # 条件が破れたら計時をリセット（フラグは診断用に返す）
        return _StagnationEval(False, None, percentile_breached, delta_breached)

    # 条件継続中：前サイクルから計時を引き継ぐ
    watch_since = server_time if resumed_watch_since is None else resumed_watch_since
    elapsed_minutes = (server_time - watch_since).total_seconds() / 60.0
    established = elapsed_minutes >= high_stagnation_duration_min
    return _StagnationEval(
        established, watch_since, percentile_breached, delta_breached, server_time
    )


def _unexpired_watch(
    previous_watch: ArcWatchState | None,
    server_time: datetime,
    evidence_limit: timedelta,
) -> ArcWatchState | None:
    if previous_watch is None:
        return None
    last_held_at = previous_watch.stagnation_last_held_at
    if last_held_at is not None and server_time - last_held_at > evidence_limit:
        return None
    return previous_watch


def _resumed_watch_since(
    carried: ArcWatchState | None,
    server_time: datetime,
    consecutive_within: timedelta,
    expected_interval: timedelta,
) -> datetime | None:
    if carried is None:
        return None
    watch_since = carried.stagnation_watch_since
    last_held_at = carried.stagnation_last_held_at
    if watch_since is None or last_held_at is None:
        return None
    gap = server_time - last_held_at
    if gap > consecutive_within:
        return watch_since + max(gap - expected_interval, timedelta(0))
    return watch_since


def _build_watch_state(
    edge_id: EdgeID,
    stag: _StagnationEval,
    surge_breached: bool,
) -> ArcWatchState | None:
    if not (
        stag.percentile_breached
        or stag.delta_breached
        or stag.watch_since is not None
        or surge_breached
    ):
        return None
    return ArcWatchState(
        edge_id=edge_id,
        percentile_breached=stag.percentile_breached,
        delta_breached=stag.delta_breached,
        stagnation_watch_since=stag.watch_since,
        stagnation_last_held_at=stag.last_held_at,
        surge_breached=surge_breached,
    )


def _puncture_dwell_ratio(basis: PunctureBasis) -> float | None:
    if basis.flow <= EPSILON_FLOW or basis.flow < basis.flow_p90:
        return None
    return basis.stagnation / basis.flow / basis.free_flow_dwell_min


@dataclass(frozen=True)
class ManualTriggerDetectionResult:
    triggered_edges: tuple[EdgeID, ...]
    triggered_nodes: tuple[NodeID, ...]


def detect_manual_triggers(
    events: tuple[Event, ...],
) -> ManualTriggerDetectionResult:
    triggered_edges: list[EdgeID] = []
    triggered_nodes: list[NodeID] = []
    seen_edges: set[EdgeID] = set()
    seen_nodes: set[NodeID] = set()

    for event in events:
        if event.kind != EventKind.DANGER_FLAG_UP:
            continue
        if event.target_id.startswith(_TARGET_PREFIX_EDGE):
            edge_id = EdgeID(event.target_id[len(_TARGET_PREFIX_EDGE) :])
            if edge_id not in seen_edges:
                seen_edges.add(edge_id)
                triggered_edges.append(edge_id)
        elif event.target_id.startswith(_TARGET_PREFIX_NODE):
            node_id = NodeID(event.target_id[len(_TARGET_PREFIX_NODE) :])
            if node_id not in seen_nodes:
                seen_nodes.add(node_id)
                triggered_nodes.append(node_id)

    return ManualTriggerDetectionResult(
        triggered_edges=tuple(triggered_edges),
        triggered_nodes=tuple(triggered_nodes),
    )


class VerdictHint(str, Enum):
    TRIGGERED = "TRIGGERED"
    QUEUED = "QUEUED"
    SKIPPED_COOLDOWN = "SKIPPED_COOLDOWN"
    SKIPPED_WARMUP = "SKIPPED_WARMUP"
    NO_TRIGGER = "NO_TRIGGER"


@dataclass(frozen=True)
class FiredTrigger:
    kind: QueuedTriggerKind
    fired_at: datetime
    origin_edge_id: EdgeID | None = None
    origin_node_id: NodeID | None = None
    snapshot_ref: str | None = None  # 検出時の観測スナップショット識別子


@dataclass(frozen=True)
class CooldownDecision:
    verdict: VerdictHint
    triggered_edges: tuple[EdgeID, ...]
    triggered_nodes: tuple[NodeID, ...]
    new_state: DetectionState
    evidences: tuple[TriggerEvidence, ...] = ()
    # 発火副作用（cooldown_until 更新・キュー消化）を含まない遷移候補
    # 発火しない verdict では new_state と等価
    abort_state: DetectionState | None = None


def evaluate_cooldown(
    previous_state: DetectionState,
    fired_triggers: tuple[FiredTrigger, ...],
    server_time: datetime,
    config: ResolvedConfig,
    watched_edges: frozenset[EdgeID] = _NO_WATCHED_EDGES,
) -> CooldownDecision:
    # watched_edges: 現時点で停滞警戒（パーセンタイル超過または相対増分超過）を満たすエッジ集合（鮮度ガード用）
    danger_triggers = tuple(t for t in fired_triggers if t.kind == QueuedTriggerKind.DANGER)
    normal_triggers = tuple(t for t in fired_triggers if t.kind != QueuedTriggerKind.DANGER)
    queued = _queued_evidences(previous_state.trigger_queue)

    cooldown_until = previous_state.cooldown_until
    if cooldown_until is not None and server_time < cooldown_until:
        if danger_triggers:
            # 危険フラグはクールタイム中でも即時発火
            # abort: 発火副作用なし（cooldown・キュー据え置き，危険フラグはキューに積まない）
            decision = _fire(
                previous_state,
                server_time,
                config,
                previous_state.trigger_queue,
                fired_triggers,
                evidences=queued,
            )
            return replace(decision, abort_state=previous_state)
        if normal_triggers:
            merged_queue = merge_into_queue(previous_state.trigger_queue, normal_triggers)
            diverse_edges = _diverse_queue_edges(merged_queue, previous_state, config)
            if len(diverse_edges) > config.queue_diversity_threshold:
                decision = _fire(
                    previous_state,
                    server_time,
                    config,
                    merged_queue,
                    evidences=(
                        QueueDiversityEvidence(
                            occurred_at=server_time,
                            distinct_origin_count=len(diverse_edges),
                            diversity_threshold=config.queue_diversity_threshold,
                        ),
                        *queued,
                    ),
                )
                # abort: キュー追加は副作用でない（消化はしない）・cooldown 据え置き
                abort = replace(previous_state, trigger_queue=merged_queue)
                return replace(decision, abort_state=abort)
            queued_state = replace(previous_state, trigger_queue=merged_queue)
            return CooldownDecision(
                VerdictHint.QUEUED, (), (), queued_state, queued, abort_state=queued_state
            )
        # クールタイム中，トリガーなし
        return CooldownDecision(
            VerdictHint.SKIPPED_COOLDOWN,
            (),
            (),
            previous_state,
            queued,
            abort_state=previous_state,
        )

    # クールタイム外，新規トリガーがあれば発火（キュー残も統合）
    if fired_triggers:
        # abort: 発火トリガーはキューに積まない（再キューは finalize の責務）・cooldown 据え置き
        decision = _fire(
            previous_state,
            server_time,
            config,
            previous_state.trigger_queue,
            fired_triggers,
            evidences=queued,
        )
        return replace(decision, abort_state=previous_state)

    # 新規トリガーなし・キュー残あり → 鮮度ガード付きの統合発火
    if previous_state.trigger_queue:
        if _queue_fresh(previous_state.trigger_queue, watched_edges, server_time, config):
            # abort: キュー消化しない・cooldown 据え置き
            decision = _fire(
                previous_state,
                server_time,
                config,
                previous_state.trigger_queue,
                evidences=queued,
            )
            return replace(decision, abort_state=previous_state)
        # 鮮度切れ → キューを破棄し QUEUE_EXPIRED を記録して未検出
        # 破棄は発火副作用ではないため abort も同じく破棄済み
        dropped_state = replace(previous_state, trigger_queue=())
        expired_evidence = QueueExpiredEvidence(
            occurred_at=server_time,
            dropped_count=len(previous_state.trigger_queue),
        )
        return CooldownDecision(
            VerdictHint.NO_TRIGGER,
            (),
            (),
            dropped_state,
            (expired_evidence,),
            abort_state=dropped_state,
        )

    return CooldownDecision(
        VerdictHint.NO_TRIGGER, (), (), previous_state, abort_state=previous_state
    )


def one_way_review_edges(
    graph: Graph,
    element_states: ElementStates,
    state: DetectionState,
    watched_edges: frozenset[EdgeID],
    server_time: datetime,
) -> tuple[EdgeID, ...]:
    if state.cooldown_until is not None and server_time < state.cooldown_until:
        return ()
    return tuple(
        edge.edge_id
        for edge in graph.enabled_edges()
        if edge.direction_constraint is DirectionConstraint.BIDIRECTIONAL_PRIOR
        and edge.current_direction is not CurrentDirection.BIDIRECTIONAL
        and edge.may_change_direction()
        and edge.capacity_hint is not None
        and edge.edge_id not in watched_edges
        and not state.is_in_warmup(f"edge:{edge.edge_id.value}", server_time)
        and _fits_both_ways(element_states[edge.edge_id], edge.capacity_hint)
    )


def _fits_both_ways(state: ElementState, capacity: float) -> bool:
    line = state.surge_line()
    return line is not None and 2.0 * statistics.mean(v for _, v in line) <= capacity


def fire_one_way_review(
    state: DetectionState, server_time: datetime, config: ResolvedConfig
) -> DetectionState:
    cooldown_until = server_time + timedelta(minutes=config.cooldown_duration_min)
    return replace(state, cooldown_until=cooldown_until, trigger_queue=())


def _fire(
    previous_state: DetectionState,
    server_time: datetime,
    config: ResolvedConfig,
    *origin_sources: tuple[_TriggerOrigin, ...],
    evidences: tuple[TriggerEvidence, ...] = (),
) -> CooldownDecision:
    triggered_edges = _distinct_origin_edges(origin_sources)
    triggered_nodes = _distinct_origin_nodes(origin_sources)
    cooldown_until = server_time + timedelta(minutes=config.cooldown_duration_min)
    new_state = replace(previous_state, cooldown_until=cooldown_until, trigger_queue=())
    return CooldownDecision(
        VerdictHint.TRIGGERED, triggered_edges, triggered_nodes, new_state, evidences
    )


def _queued_evidences(queue: tuple[QueuedTrigger, ...]) -> tuple[QueuedEvidence, ...]:
    return tuple(
        QueuedEvidence(
            source=EvidenceSource(entry.kind.value),
            occurred_at=entry.last_fired_at,
            edge_id=entry.origin_edge_id,
            node_id=entry.origin_node_id,
        )
        for entry in queue
    )


def _queue_fresh(
    queue: tuple[QueuedTrigger, ...],
    watched_edges: frozenset[EdgeID],
    server_time: datetime,
    config: ResolvedConfig,
) -> bool:
    # 鮮度ガード
    # X 分は queue_freshness_min、未設定なら cooldown_duration_min / 2
    if not queue:
        return False
    x_min = (
        config.queue_freshness_min
        if config.queue_freshness_min is not None
        else config.cooldown_duration_min / 2.0
    )
    latest_fired = max(entry.last_fired_at for entry in queue)
    if server_time - latest_fired <= timedelta(minutes=x_min):
        return True
    # キュー対象アークのいずれかが現時点で停滞警戒（パーセンタイル超過または相対増分超過）を満たすか
    return any(
        entry.origin_edge_id in watched_edges for entry in queue if entry.origin_edge_id is not None
    )


def merge_into_queue(
    queue: tuple[QueuedTrigger, ...],
    triggers: tuple[FiredTrigger, ...],
) -> tuple[QueuedTrigger, ...]:
    merged: list[QueuedTrigger] = list(queue)
    for trigger in triggers:
        index = _find_same_route(merged, trigger)
        if index is None:
            merged.append(
                QueuedTrigger(
                    kind=trigger.kind,
                    first_fired_at=trigger.fired_at,
                    last_fired_at=trigger.fired_at,
                    origin_edge_id=trigger.origin_edge_id,
                    origin_node_id=trigger.origin_node_id,
                    snapshot_ref=trigger.snapshot_ref,
                )
            )
        else:
            existing = merged[index]
            merged[index] = QueuedTrigger(
                kind=existing.kind,
                first_fired_at=existing.first_fired_at,
                last_fired_at=trigger.fired_at,
                origin_edge_id=existing.origin_edge_id,
                origin_node_id=existing.origin_node_id,
                snapshot_ref=trigger.snapshot_ref,  # last_fired_at と整合
            )
    return tuple(merged)


def _find_same_route(queue: list[QueuedTrigger], trigger: FiredTrigger) -> int | None:
    for index, entry in enumerate(queue):
        if (
            entry.origin_edge_id == trigger.origin_edge_id
            and entry.origin_node_id == trigger.origin_node_id
        ):
            return index
    return None


def _diverse_queue_edges(
    queue: tuple[QueuedTrigger, ...],
    state: DetectionState,
    config: ResolvedConfig,
) -> set[EdgeID]:
    cooldown = timedelta(minutes=config.cooldown_duration_min)
    return {
        item.origin_edge_id
        for item in queue
        if item.origin_edge_id is not None
        and (
            (entry := state.retrigger_entry_of(item.origin_edge_id)) is None
            or entry.last_fired_at is None
            or item.first_fired_at - entry.last_fired_at >= cooldown
        )
    }


# origin_edge_id / origin_node_id を持つトリガー (QueuedTrigger / FiredTrigger) の共通形
class _TriggerOrigin(Protocol):
    @property
    def origin_edge_id(self) -> EdgeID | None: ...
    @property
    def origin_node_id(self) -> NodeID | None: ...


def _distinct_origin_edges(
    origin_sources: tuple[tuple[_TriggerOrigin, ...], ...],
) -> tuple[EdgeID, ...]:
    seen: set[EdgeID] = set()
    ordered: list[EdgeID] = []
    for source in origin_sources:
        for item in source:
            edge_id = item.origin_edge_id
            if edge_id is not None and edge_id not in seen:
                seen.add(edge_id)
                ordered.append(edge_id)
    return tuple(ordered)


def _distinct_origin_nodes(
    origin_sources: tuple[tuple[_TriggerOrigin, ...], ...],
) -> tuple[NodeID, ...]:
    seen: set[NodeID] = set()
    ordered: list[NodeID] = []
    for source in origin_sources:
        for item in source:
            node_id = item.origin_node_id
            if node_id is not None and node_id not in seen:
                seen.add(node_id)
                ordered.append(node_id)
    return tuple(ordered)


def _edge_target_key(edge_id: EdgeID) -> str:
    return f"{_TARGET_PREFIX_EDGE}{edge_id.value}"


def _node_target_key(node_id: NodeID) -> str:
    return f"{_TARGET_PREFIX_NODE}{node_id.value}"


# 新規登場／有効化／観測点構成変更でウォームアップを開始するイベント種別
_WARMUP_EVENT_KINDS = (
    EventKind.ENABLE,
    EventKind.ADD_EDGE,
    EventKind.ADD_NODE,
    EventKind.SENSOR_SET_CHANGED,
)


def apply_warmup_events(
    previous_state: DetectionState,
    events: tuple[Event, ...],
    server_time: datetime,
    config: ResolvedConfig,
) -> DetectionState:
    # ENABLE/ADD_* を受けた対象に server_time + warmup_duration を設定
    # DISABLE を受けた対象は warmup エントリを削除
    warmup_until = server_time + timedelta(minutes=config.warmup_duration_min)
    warmup_map = {w.target_key: w.until for w in previous_state.warmup_states}
    for event in events:
        if event.kind in _WARMUP_EVENT_KINDS:
            warmup_map[event.target_id] = warmup_until
        elif event.kind == EventKind.DISABLE:
            _ = warmup_map.pop(event.target_id, None)

    if warmup_map == {w.target_key: w.until for w in previous_state.warmup_states}:
        return previous_state

    warmup_states = tuple(
        WarmupState(target_key=key, until=until) for key, until in warmup_map.items()
    )
    return replace(previous_state, warmup_states=warmup_states)


# 状態変化としてクールタイムをリセットするスケジュールイベント種別
_SCHEDULED_EVENT_KINDS = (
    EventKind.SCHEDULED_INFLOW,
    EventKind.SCHEDULED_ATTR_CHANGE,
)


def apply_scheduled_events(
    previous_state: DetectionState,
    events: tuple[Event, ...],
) -> DetectionState:
    # スケジュールイベントはクールタイムをリセットする，キューは保持
    has_scheduled = any(event.kind in _SCHEDULED_EVENT_KINDS for event in events)
    if not has_scheduled or previous_state.cooldown_until is None:
        return previous_state
    return replace(previous_state, cooldown_until=None)


def all_targets_in_warmup(
    state: DetectionState,
    graph: Graph,
    server_time: datetime,
) -> bool:
    # 有効なアーク・ノード全対象がウォームアップ中か
    # 対象ゼロは False
    target_keys = [_edge_target_key(e.edge_id) for e in graph.enabled_edges()]
    target_keys += [_node_target_key(n.node_id) for n in graph.enabled_nodes()]
    if not target_keys:
        return False
    return all(state.is_in_warmup(key, server_time) for key in target_keys)


def has_danger_event(events: tuple[Event, ...]) -> bool:
    return any(event.kind == EventKind.DANGER_FLAG_UP for event in events)


def update_retrigger_counts(
    previous_counts: tuple[RetriggerEntry, ...],
    graph: Graph,
    normal_trigger_edges: tuple[EdgeID, ...],
    watch_states: tuple[ArcWatchState, ...],
    server_time: datetime,
    config: ResolvedConfig,
) -> tuple[RetriggerEntry, ...]:
    # 再発火カウントのリセット
    # 手動トリガーはカウント対象外
    fired_edges = list(dict.fromkeys(normal_trigger_edges))  # 出現順・重複排除
    fired_set = set(fired_edges)
    watched = {
        watch.edge_id for watch in watch_states if watch.percentile_breached or watch.delta_breached
    }
    enabled_edges = {edge.edge_id for edge in graph.enabled_edges()}

    entries: dict[EdgeID, RetriggerEntry] = {}
    for entry in previous_counts:
        edge_id = entry.edge_id
        if edge_id not in enabled_edges:
            # グラフ削除／無効化 → エントリ削除
            continue

        fired_this_cycle = edge_id in fired_set
        different_origin = bool(fired_set - {edge_id})

        if different_origin and not fired_this_cycle:
            # 別アーク起点発火 → 当該アークのカウントをリセット
            entries[edge_id] = RetriggerEntry(edge_id=edge_id, last_fired_at=entry.last_fired_at)
        elif not fired_this_cycle and edge_id not in watched:
            quiet_cycles = entry.quiet_cycles + 1
            if quiet_cycles >= config.retrigger_reset_quiet_cycles:
                # 連続沈静化 → リセット
                entries[edge_id] = RetriggerEntry(
                    edge_id=edge_id, last_fired_at=entry.last_fired_at
                )
            else:
                entries[edge_id] = RetriggerEntry(
                    edge_id=edge_id,
                    count=entry.count,
                    quiet_cycles=quiet_cycles,
                    last_fired_at=entry.last_fired_at,
                )
        elif fired_this_cycle:
            entries[edge_id] = RetriggerEntry(
                edge_id=edge_id,
                count=entry.count + 1,
                quiet_cycles=0,
                last_fired_at=server_time,
            )
        else:
            # 発火せず警戒中かつ別起点発火なし → カウント維持
            entries[edge_id] = entry

    # 初回発火のアーク（既存エントリなし）は count=1 で登録
    for edge_id in fired_edges:
        if edge_id in entries or edge_id not in enabled_edges:
            continue
        entries[edge_id] = RetriggerEntry(
            edge_id=edge_id, count=1, quiet_cycles=0, last_fired_at=server_time
        )

    return tuple(entries.values())


def apply_danger_flag_down(
    previous_state: DetectionState,
    events: tuple[Event, ...],
) -> DetectionState:
    # DANGER_FLAG_DOWN を受けたアークの既存の再発火カウントリセット
    # 立ち下げ自体は発火扱いとしない
    # クールタイムリセットも行わない
    cleared_edges = {
        EdgeID(event.target_id[len(_TARGET_PREFIX_EDGE) :])
        for event in events
        if event.kind == EventKind.DANGER_FLAG_DOWN
        and event.target_id.startswith(_TARGET_PREFIX_EDGE)
    }
    if not cleared_edges:
        return previous_state

    changed = False
    updated: list[RetriggerEntry] = []
    for entry in previous_state.arc_retrigger_counts:
        if entry.edge_id in cleared_edges and (entry.count or entry.quiet_cycles):
            updated.append(RetriggerEntry(edge_id=entry.edge_id, last_fired_at=entry.last_fired_at))
            changed = True
        else:
            updated.append(entry)

    if not changed:
        return previous_state
    return replace(previous_state, arc_retrigger_counts=tuple(updated))
