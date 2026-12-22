"""RequestHandler / Orchestration implementation specified in design v0."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace
from datetime import datetime

from ..detection import DetectionResult, VerdictHint, detect
from ..detection.config import ResolvedConfig as DetectionConfig
from ..detection.diagnostics import (
    DangerEvidence,
    HighStagnationEvidence,
    PunctureEvidence,
    QueuedEvidence,
    QueueDiversityEvidence,
    QueueExpiredEvidence,
    SurgeEvidence,
)
from ..detection.diagnostics import TriggerEvidence as DetectionEvidence
from ..detection.state import DetectionState
from ..detection.triggers import EventKind, merge_into_queue
from ..detour_routing import route_detour
from ..detour_routing.config import ResolvedConfig as DetourConfig
from ..domain.element_state import (
    SHORT_HISTORY_HOURS,
    ElementStates,
    HistoryTier,
    Judgement,
    assess_elements,
)
from ..domain.enums import Mode
from ..domain.history import HistoryDigest
from ..forecasting import FallbackReport, forecast
from ..forecasting.config import ResolvedConfig as ForecastConfig
from ..optimization import optimize
from ..optimization.config import OptimizationMode as ModuleOptimizationMode
from ..optimization.config import ResolvedConfig as OptimizationConfig
from ..optimization.results import (
    DirectionChangeType,
    LpFallback,
    OptimizationResult,
    OptimizeResult,
    SolverStatus,
)
from .config import OptimizationMode
from .config import ResolvedConfig as ServiceConfig
from .diagnostics import (
    Diagnostics,
    ElementStateRecord,
    FallbackKind,
    FallbackRecord,
    StepKind,
    StepRecord,
    StepStatus,
    TriggerEvidence,
    TriggerEvidenceSource,
    Warning,
    WarningCode,
)
from .feedback import FeedbackValues
from .feedback_extractor import extract_feedback
from .messages import REQUEST_SCHEMA_VERSION, Request, Response
from .verdict import Verdict

BUFFER_SEC = 60.0
RPC_MARGIN_SEC = 5.0
MIN_OPT_BUDGET = 30.0
SHORT_HISTORY_WARMUP_MIN = 15.0


@dataclass(frozen=True)
class GraphSizeLimit:
    nodes: int
    edges: int


DEFAULT_GRAPH_SIZE_LIMIT = GraphSizeLimit(nodes=20, edges=100)


def handle_request(
    req: Request,
    *,
    deadline: float | None = None,
    graph_size_limit: GraphSizeLimit = DEFAULT_GRAPH_SIZE_LIMIT,
) -> Response:
    """Run one stateless Detection → Forecasting → Detour → Optimization cycle."""
    started = time.monotonic()
    validation_errors = _validation_errors(req)
    if validation_errors:
        return _response(
            req,
            Verdict.ERROR_INVALID_INPUT,
            req.detection_state,
            started,
            diagnostics=Diagnostics(
                steps_executed=(_step(StepKind.VALIDATION, started, StepStatus.FAILED),)
            ),
        )
    if (
        len(req.graph.nodes) > graph_size_limit.nodes
        or len(req.graph.edges) > graph_size_limit.edges
    ):
        return _response(
            req,
            Verdict.ERROR_SIZE_EXCEEDED,
            req.detection_state,
            started,
            diagnostics=Diagnostics(
                steps_executed=(_step(StepKind.VALIDATION, started, StepStatus.FAILED),)
            ),
        )

    req = replace(req, history_digest=_without_sensor_set_changed_stats(req))
    mode = Mode.OPEN if req.graph.boundary_nodes() else Mode.CLOSED
    steps = [_step(StepKind.VALIDATION, started), _step(StepKind.MODE_DECISION, started)]
    detection_started = time.monotonic()
    element_states = assess_elements(
        req.graph,
        req.observations,
        req.history_digest,
        req.server_time,
        stale_after_resolutions=req.config.stale_observation_resolutions,
        stale_floor_s=req.config.stale_observation_floor_s,
    )
    detection = detect(
        req.graph,
        req.observations,
        element_states,
        req.detection_state,
        req.events,
        _warmup_shortened(_detection_config(req.config), req.event_context.available_history_hours),
        req.server_time,
    )
    steps.append(_step(StepKind.DETECTION, detection_started))
    diagnostics = Diagnostics(
        mode=mode,
        warnings=_detection_warnings(detection),
        trigger_evidences=tuple(_trigger_evidence(item) for item in detection.evidences),
        element_states=_element_state_records(element_states, detection),
    )

    early_verdict = _verdict_of(detection.verdict_hint)
    review_only = detection.review_state is not None
    if early_verdict is not None and not review_only:
        return _response(
            req,
            early_verdict,
            finalize_detection_state(detection, early_verdict, req),
            started,
            diagnostics=replace(diagnostics, steps_executed=tuple(steps)),
        )

    final_retry = req.detection_state.consecutive_skip_count >= req.config.max_consecutive_skips
    opt_cap = (
        req.config.lightweight_opt_budget_sec
        if req.config.optimization_mode.value == "LIGHTWEIGHT"
        else req.config.milp_time_limit_sec
    )
    cycle_budget = (
        req.config.forecasting_budget_sec + req.config.detour_budget_sec + opt_cap + BUFFER_SEC
    )
    if final_retry:
        cycle_budget *= 2
    service_deadline = started + cycle_budget
    cycle_deadline = min(service_deadline, deadline) if deadline is not None else service_deadline
    rpc_limited = deadline is not None and deadline < service_deadline

    if time.monotonic() >= cycle_deadline:
        return _skipped_time_response(req, detection, diagnostics, steps, started, final_retry)

    forecast_started = time.monotonic()
    forecast_result = forecast(
        req.graph,
        detection.effective_snapshot,
        req.history_digest,
        req.references,
        detection.triggered_edges,
        _forecast_config(req.config),
        mode,
        frozenset(e for e, state in element_states.items() if state.history is HistoryTier.SHORT),
    )
    steps.append(_step(StepKind.FORECASTING, forecast_started))
    diagnostics = replace(
        diagnostics, fallbacks_applied=_eta_fallback_records(forecast_result.fallback_usage)
    )
    if time.monotonic() >= cycle_deadline:
        return _skipped_time_response(req, detection, diagnostics, steps, started, final_retry)

    detour_started = time.monotonic()
    detour_result = route_detour(
        req.graph, detection.triggered_edges, forecast_result, _detour_config(req.config), mode
    )
    steps.append(_step(StepKind.DETOUR, detour_started))
    if time.monotonic() >= cycle_deadline:
        return _skipped_time_response(req, detection, diagnostics, steps, started, final_retry)

    now = time.monotonic()
    remaining = service_deadline - now - BUFFER_SEC
    if deadline is not None:
        remaining = min(remaining, deadline - now - RPC_MARGIN_SEC)
    if remaining <= 0.0:
        return _skipped_time_response(req, detection, diagnostics, steps, started, final_retry)
    opt_cap_limit = opt_cap * (2 if final_retry else 1)
    if rpc_limited:
        opt_budget = min(remaining, opt_cap_limit)
    else:
        opt_budget = min(max(MIN_OPT_BUDGET, remaining), opt_cap_limit)
    if opt_budget <= 0.0:
        return _skipped_time_response(req, detection, diagnostics, steps, started, final_retry)

    optimization_started = time.monotonic()
    optimize_result = optimize(
        req.graph,
        detection.effective_snapshot,
        forecast_result,
        detour_result,
        req.history_digest,
        req.previous_result,
        _optimization_config(req.config),
        req.config.solver_seed,
        opt_budget,
        mode,
        triggered_edges=detection.triggered_edges,
        triggered_nodes=detection.triggered_nodes,
        review_edges=detection.review_edges,
    )
    timed_out = optimize_result.optimization_result.solver_status is SolverStatus.TIMEOUT
    steps.append(
        _step(
            StepKind.OPTIMIZATION,
            optimization_started,
            StepStatus.FAILED if timed_out else StepStatus.OK,
        )
    )
    if timed_out or time.monotonic() >= cycle_deadline:
        return _skipped_time_response(req, detection, diagnostics, steps, started, final_retry)

    released = tuple(
        proposal.edge_id.value
        for proposal in optimize_result.optimization_result.direction_proposal
        if proposal.change_type is DirectionChangeType.RELEASE_ONEWAY
        and proposal.edge_id in detection.review_edges
    )
    if review_only and not released:
        return _response(
            req,
            Verdict.SKIPPED_NO_TRIGGER,
            detection.new_state,
            started,
            diagnostics=replace(diagnostics, steps_executed=tuple(steps)),
        )
    diagnostics = replace(
        diagnostics,
        trigger_evidences=diagnostics.trigger_evidences
        + tuple(
            TriggerEvidence(TriggerEvidenceSource.ONE_WAY_REVIEW, req.server_time, edge_id=edge_id)
            for edge_id in released
        ),
    )

    feedback_started = time.monotonic()
    feedback = extract_feedback(
        forecast_result,
        detour_result,
        optimize_result,
        req.previous_result,
        req.graph,
        detection.effective_snapshot,
        req.history_digest,
        req.config,
        mode,
    )
    steps.append(_step(StepKind.FEEDBACK, feedback_started))
    state = (
        replace(detection.review_state, consecutive_skip_count=0)
        if detection.review_state is not None
        else finalize_detection_state(detection, Verdict.OPTIMIZED, req)
    )
    return _response(
        req,
        Verdict.OPTIMIZED,
        state,
        started,
        feedback=feedback,
        optimization_result=optimize_result.optimization_result,
        diagnostics=replace(
            diagnostics,
            fallbacks_applied=diagnostics.fallbacks_applied
            + _fallback_records(optimize_result, req.config.optimization_mode)
            + _localization_fallback_records(optimize_result, req.config),
            steps_executed=tuple(steps),
        ),
    )


def finalize_detection_state(
    det: DetectionResult, verdict: Verdict, req: Request
) -> DetectionState:
    """Commit Detection's transition candidate according to module design §4.9."""
    if verdict is Verdict.OPTIMIZED:
        return replace(det.new_state, consecutive_skip_count=0)
    if verdict is not Verdict.SKIPPED_TIME:
        return det.new_state
    if req.detection_state.consecutive_skip_count >= req.config.max_consecutive_skips:
        return replace(det.abort_state, trigger_queue=(), consecutive_skip_count=0)
    return replace(
        det.abort_state,
        trigger_queue=merge_into_queue(det.abort_state.trigger_queue, det.fired_triggers),
        consecutive_skip_count=req.detection_state.consecutive_skip_count + 1,
    )


def _response(
    req: Request,
    verdict: Verdict,
    state: DetectionState,
    started: float,
    *,
    diagnostics: Diagnostics,
    feedback: FeedbackValues | None = None,
    optimization_result: OptimizationResult | None = None,
) -> Response:
    if verdict not in (Verdict.ERROR_INVALID_INPUT, Verdict.ERROR_SIZE_EXCEEDED):
        diagnostics = replace(
            diagnostics,
            warnings=diagnostics.warnings
            + _retrigger_warnings(state, req.config.retrigger_warning_threshold),
            fallbacks_applied=diagnostics.fallbacks_applied
            + _warmup_fallback_records(state, req.server_time),
        )
    return Response(
        request_id=req.request_id,
        verdict=verdict,
        updated_detection_state=state,
        feedback_values=feedback,
        diagnostics=diagnostics,
        optimization_result=optimization_result,
        elapsed_ms=int((time.monotonic() - started) * 1000),
    )


def _skipped_time_response(
    req: Request,
    detection: DetectionResult,
    diagnostics: Diagnostics,
    steps: list[StepRecord],
    started: float,
    final_retry: bool,
) -> Response:
    if detection.review_state is not None:
        return _response(
            req,
            Verdict.SKIPPED_NO_TRIGGER,
            detection.new_state,
            started,
            diagnostics=replace(diagnostics, steps_executed=tuple(steps)),
        )
    warnings = diagnostics.warnings
    if final_retry:
        warnings += (Warning(WarningCode.SOLVER_GIVEUP),)
    return _response(
        req,
        Verdict.SKIPPED_TIME,
        finalize_detection_state(detection, Verdict.SKIPPED_TIME, req),
        started,
        diagnostics=replace(diagnostics, warnings=warnings, steps_executed=tuple(steps)),
    )


def _step(step: StepKind, started: float, status: StepStatus = StepStatus.OK) -> StepRecord:
    return StepRecord(step=step, elapsed_ms=int((time.monotonic() - started) * 1000), status=status)


def _verdict_of(hint: VerdictHint) -> Verdict | None:
    return {
        VerdictHint.QUEUED: Verdict.QUEUED,
        VerdictHint.SKIPPED_COOLDOWN: Verdict.SKIPPED_COOLDOWN,
        VerdictHint.SKIPPED_WARMUP: Verdict.SKIPPED_WARMUP,
        VerdictHint.NO_TRIGGER: Verdict.SKIPPED_NO_TRIGGER,
    }.get(hint)


def _detection_warnings(det: DetectionResult) -> tuple[Warning, ...]:
    return tuple(
        Warning(
            WarningCode.PARTIAL_COMBINED_TRIGGER,
            (("edge_id", item.edge_id.value), ("held", item.held.value))
            + ((("reason", item.reason),) if item.reason is not None else ()),
        )
        for item in det.warnings
    ) + tuple(
        Warning(WarningCode.QUEUE_EXPIRED, (("dropped_count", item.dropped_count),))
        for item in det.evidences
        if isinstance(item, QueueExpiredEvidence)
    )


def _trigger_evidence(item: DetectionEvidence) -> TriggerEvidence:
    source = TriggerEvidenceSource(item.source.value)
    match item:
        case SurgeEvidence():
            return TriggerEvidence(
                source,
                item.occurred_at,
                edge_id=item.edge_id.value,
                metric_value=item.rate_percent_per_min,
                threshold_value=item.threshold_percent_per_min,
            )
        case HighStagnationEvidence():
            return TriggerEvidence(
                source,
                item.occurred_at,
                edge_id=item.edge_id.value,
                metric_value=item.stagnation,
                threshold_value=item.percentile_threshold,
                duration_min=item.duration_min,
            )
        case PunctureEvidence():
            return TriggerEvidence(
                source,
                item.occurred_at,
                edge_id=item.edge_id.value,
                metric_value=item.dwell_ratio,
                threshold_value=item.dwell_ratio_threshold,
            )
        case DangerEvidence():
            return TriggerEvidence(
                source,
                item.occurred_at,
                edge_id=None if item.edge_id is None else item.edge_id.value,
                node_id=None if item.node_id is None else item.node_id.value,
            )
        case QueueDiversityEvidence():
            return TriggerEvidence(
                source,
                item.occurred_at,
                metric_value=float(item.distinct_origin_count),
                threshold_value=float(item.diversity_threshold),
            )
        case QueueExpiredEvidence():
            return TriggerEvidence(source, item.occurred_at, metric_value=float(item.dropped_count))
        case QueuedEvidence():
            return TriggerEvidence(
                source,
                item.occurred_at,
                edge_id=None if item.edge_id is None else item.edge_id.value,
                node_id=None if item.node_id is None else item.node_id.value,
                queued=True,
            )


def _retrigger_warnings(state: DetectionState, threshold: int) -> tuple[Warning, ...]:
    return tuple(
        Warning(
            WarningCode.RETRIGGER,
            (("edge_id", entry.edge_id.value), ("count", entry.count), ("threshold", threshold)),
        )
        for entry in state.arc_retrigger_counts
        if entry.count > threshold
    )


def _eta_fallback_records(usage: FallbackReport) -> tuple[FallbackRecord, ...]:
    return tuple(
        FallbackRecord(kind, reason, tuple(edge_id.value for edge_id in edges))
        for kind, reason, edges in (
            (
                FallbackKind.REFERENCE_USED,
                "flow sensitivity eta from attribute-tag reference values",
                usage.used_reference_edges,
            ),
            (
                FallbackKind.DEFAULT_ETA_USED,
                "flow sensitivity eta from config fallback_eta",
                usage.used_default_edges,
            ),
        )
        if edges
    )


def _warmup_fallback_records(
    state: DetectionState, server_time: datetime
) -> tuple[FallbackRecord, ...]:
    targets = tuple(
        w.target_key for w in state.warmup_states if w.shortened and server_time < w.until
    )
    if not targets:
        return ()
    reason = (
        f"warmup shortened to {SHORT_HISTORY_WARMUP_MIN:g} minutes; "
        f"started with less than {SHORT_HISTORY_HOURS:g} hours of event history"
    )
    return (FallbackRecord(FallbackKind.WARMUP_SHORTENED, reason, targets),)


def _localization_fallback_records(
    result: OptimizeResult, cfg: ServiceConfig
) -> tuple[FallbackRecord, ...]:
    if not result.solver_stats.localization_capped:
        return ()
    reason = f"more than max_trigger_zones={cfg.max_trigger_zones} zones; most severe processed"
    return (FallbackRecord(FallbackKind.LOCALIZATION_CAPPED, reason),)


_FALLBACK_REASONS = {
    LpFallback.SLACK_LP: "current-direction slack LP",
    LpFallback.PREVIOUS_RESULT: "previous result copied",
    LpFallback.NO_RESULT: "no previous result to copy",
}


def _fallback_records(result: OptimizeResult, mode: OptimizationMode) -> tuple[FallbackRecord, ...]:
    stage = result.constraint_report.lp_fallback
    relaxed = result.constraint_report.relaxed_capacity_hints
    if stage is None and relaxed:
        edges = ", ".join(e.value for e in relaxed)
        reason = f"capacity_hint raised to the unavoidable flow on {edges}"
        return (FallbackRecord(FallbackKind.INFEASIBLE_LP_RELAXED, reason),)
    if stage is None:
        return ()
    reason = _FALLBACK_REASONS[stage]
    held = FallbackRecord(FallbackKind.DIRECTION_PROPOSAL_HELD, reason)
    if mode is OptimizationMode.LIGHTWEIGHT:
        return (FallbackRecord(FallbackKind.LP_INFEASIBLE_HELD, reason), held)
    if stage is LpFallback.SLACK_LP:
        return (FallbackRecord(FallbackKind.INFEASIBLE_LP_RELAXED, reason), held)
    return (held,)


def _element_state_records(
    states: ElementStates, det: DetectionResult
) -> tuple[ElementStateRecord, ...]:
    skipped = {item.edge_id: item.judgements for item in det.skipped}
    return tuple(
        ElementStateRecord(
            target_key=f"edge:{state.edge_id.value}",
            observation=state.observation,
            history=state.history,
            line_points=state.line_points,
            skipped=tuple(j for j in Judgement if j in skipped.get(state.edge_id, ())),
        )
        for state in states.values()
        if not state.nominal or state.edge_id in skipped
    )


def _validation_errors(req: Request) -> tuple[str, ...]:
    errors: list[str] = []
    if (
        req.schema_version != REQUEST_SCHEMA_VERSION
        or not req.request_id
        or not req.tenant_context.tenant_id
    ):
        errors.append("request metadata")
    node_ids = [node.node_id for node in req.graph.nodes]
    edge_ids = [edge.edge_id for edge in req.graph.edges]
    node_set, edge_set = set(node_ids), set(edge_ids)
    if len(node_set) != len(node_ids) or len(edge_set) != len(edge_ids):
        errors.append("duplicate graph id")
    if any(
        edge.endpoint_a not in node_set or edge.endpoint_b not in node_set
        for edge in req.graph.edges
    ):
        errors.append("edge endpoint")
    cfg = req.config
    positive = (
        cfg.forecasting_budget_sec,
        cfg.detour_budget_sec,
        cfg.lightweight_opt_budget_sec,
        cfg.milp_time_limit_sec,
        cfg.puncture_dwell_ratio_threshold,
        cfg.stale_observation_resolutions,
        cfg.stale_observation_floor_s,
    )
    if (
        cfg.cooldown_duration_min < 10
        or any(not math.isfinite(value) or value <= 0 for value in positive)
        or cfg.max_consecutive_skips < 1
        or not 0 <= cfg.confidence_weight_floor <= 1
        or cfg.k_shortest_paths < 1
        or cfg.local_radius_hops < 1
        or cfg.max_trigger_zones < 1
    ):
        errors.append("config range")
    return tuple(errors)


def _without_sensor_set_changed_stats(req: Request) -> HistoryDigest:
    changed = {e.target_id for e in req.events if e.kind is EventKind.SENSOR_SET_CHANGED}
    digest = req.history_digest
    return replace(
        digest,
        arc_stats=tuple(s for s in digest.arc_stats if f"edge:{s.edge_id.value}" not in changed),
    )


def _warmup_shortened(cfg: DetectionConfig, available_history_hours: float) -> DetectionConfig:
    if (
        available_history_hours >= SHORT_HISTORY_HOURS
        or cfg.warmup_duration_min <= SHORT_HISTORY_WARMUP_MIN
    ):
        return cfg
    return replace(cfg, warmup_duration_min=SHORT_HISTORY_WARMUP_MIN, warmup_shortened=True)


def _detection_config(cfg: ServiceConfig) -> DetectionConfig:
    return DetectionConfig(
        surge_rate_threshold_percent_per_min=cfg.surge_rate_threshold_percent_per_min,
        high_stagnation_duration_min=cfg.high_stagnation_duration_min,
        beta=cfg.beta,
        cooldown_duration_min=cfg.cooldown_duration_min,
        queue_diversity_threshold=cfg.queue_diversity_threshold,
        queue_freshness_min=cfg.queue_freshness_min,
        warmup_duration_min=cfg.warmup_duration_min,
        retrigger_reset_quiet_cycles=cfg.retrigger_reset_quiet_cycles,
        max_consecutive_skips=cfg.max_consecutive_skips,
        puncture_trigger_enabled=cfg.puncture_trigger_enabled,
        puncture_dwell_ratio_threshold=cfg.puncture_dwell_ratio_threshold,
        epsilon_0=cfg.epsilon_0,
    )


def _forecast_config(cfg: ServiceConfig) -> ForecastConfig:
    return ForecastConfig(
        min_reference_sample_count=cfg.min_reference_sample_count,
        fallback_eta=cfg.fallback_eta,
        gravity_alpha=cfg.gravity_alpha,
        delta_min_fraction=cfg.delta_min_fraction,
        transit_time_prior_sec=cfg.transit_time_prior_sec,
        dwell_time_prior_sec=cfg.dwell_time_prior_sec,
        ipf_max_iter=cfg.ipf_max_iter,
        ipf_tolerance=cfg.ipf_tolerance,
        epsilon_0=cfg.epsilon_0,
    )


def _detour_config(cfg: ServiceConfig) -> DetourConfig:
    return DetourConfig(k_shortest=cfg.k_shortest_paths)


def _optimization_config(cfg: ServiceConfig) -> OptimizationConfig:
    return OptimizationConfig(
        optimization_mode=ModuleOptimizationMode(cfg.optimization_mode.value),
        local_radius_hops=cfg.local_radius_hops,
        max_trigger_zones=cfg.max_trigger_zones,
        lightweight_opt_budget_sec=cfg.lightweight_opt_budget_sec,
        restriction_proposal_enabled=cfg.restriction_proposal_enabled,
        tau_danger_threshold=cfg.tau_danger_threshold,
        solver_seed=cfg.solver_seed,
        milp_time_limit_sec=cfg.milp_time_limit_sec,
        epsilon=cfg.epsilon,
        epsilon_0=cfg.epsilon_0,
        big_m_factor=cfg.big_m_factor,
        delta_min_fraction=cfg.delta_min_fraction,
        confidence_weight_floor=cfg.confidence_weight_floor,
        throughput_target_edges=cfg.throughput_target_edges,
        mip_rel_gap=cfg.mip_rel_gap,
    )
