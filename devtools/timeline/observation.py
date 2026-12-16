from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from google.protobuf import json_format
from google.protobuf.timestamp_pb2 import Timestamp

from flow_control.rpc.generated.tolo.flow.v1 import flow_pb2 as pb

from ..scenario_base import DEFAULT_TIME

US = 1_000_000
MINUTE_US = 60 * US
OBSERVATION_WINDOW_US = MINUTE_US
MAX_HOLD_US = 15 * MINUTE_US
OCCUPANCY_TREND_SPAN_US = 5 * MINUTE_US
HISTORY_WINDOW_US = 30 * MINUTE_US
MIN_ARC_HISTORY_SPAN_US = 4 * 60 * MINUTE_US
MIN_FLOW_SENSITIVITY_SAMPLES = 12
EPOCH_US = int(DEFAULT_TIME.timestamp()) * US

OK, HOLD, INVALID = "OK", "HOLD", "INVALID"
_FLAGS = {
    OK: pb.CONFIDENCE_FLAG_OK,
    HOLD: pb.CONFIDENCE_FLAG_HOLD,
    INVALID: pb.CONFIDENCE_FLAG_INVALID,
}


def timestamp(at_us: int) -> Timestamp:
    total = EPOCH_US + at_us
    return Timestamp(seconds=total // US, nanos=(total % US) * 1000)


@dataclass(frozen=True)
class Mapping:
    point_id: str
    anchor: str


@dataclass(frozen=True)
class Measurement:
    point_id: str
    start_us: int
    end_us: int
    count_in: int
    count_out: int
    detected: float

    def rate(self, count: int) -> float:
        minutes = (self.end_us - self.start_us) / MINUTE_US
        return 0.0 if minutes <= 0 else count / minutes


@dataclass(frozen=True)
class RouteScore:
    route_id: str
    forward: float
    backward: float
    stagnation: float | None
    same_sensor_flow: bool


@dataclass(frozen=True)
class PointScore:
    point_id: str
    people: float | None
    delta: float | None


@dataclass(frozen=True)
class Snapshot:
    window_start_us: int
    window_end_us: int
    routes: dict[str, tuple[str, RouteScore]]
    points: dict[str, tuple[str, PointScore]]
    resolutions_us: dict[str, int]

    def ok_routes(self) -> list[RouteScore]:
        return [score for flag, score in self.routes.values() if flag == OK]


@dataclass
class _Reading:
    latest: Measurement
    detected: list[float] = field(default_factory=list)
    trend: list[tuple[int, float]] = field(default_factory=list)


def _people_trend(samples: list[tuple[int, float]]) -> float | None:
    if len(samples) < 2:
        return None
    first = min(at for at, _ in samples)
    last = max(at for at, _ in samples)
    if last - first < OCCUPANCY_TREND_SPAN_US / 2:
        return None
    count = len(samples)
    mean_at = sum((at - first) / MINUTE_US for at, _ in samples) / count
    mean_people = sum(people for _, people in samples) / count
    covariance = variance = 0.0
    for at, people in samples:
        offset = (at - first) / MINUTE_US - mean_at
        covariance += offset * (people - mean_people)
        variance += offset * offset
    return covariance / variance


def compose_snapshot(
    now_us: int, measurements: Sequence[Measurement], mappings: Sequence[Mapping]
) -> Snapshot:
    window_start = now_us - OBSERVATION_WINDOW_US
    readings: dict[str, _Reading] = {}
    for m in sorted(measurements, key=lambda m: m.end_us):
        if now_us - m.end_us > MAX_HOLD_US:
            continue
        reading = readings.setdefault(m.point_id, _Reading(latest=m))
        if m.end_us > reading.latest.end_us:
            reading.latest = m
        if now_us - m.end_us < OCCUPANCY_TREND_SPAN_US:
            reading.trend.append((m.end_us, m.detected))
        if m.end_us > window_start:
            reading.detected.append(m.detected)

    fresh: dict[str, list[tuple[float, float, float, float | None]]] = {}
    held: dict[str, list[tuple[float, float, float, float | None]]] = {}
    sensors: dict[str, set[str]] = {}
    resolutions: dict[str, int] = {}
    for mapping in mappings:
        anchor = mapping.anchor
        fresh.setdefault(anchor, [])
        held.setdefault(anchor, [])
        sensors.setdefault(anchor, set()).add(mapping.point_id)
        reading = readings.get(mapping.point_id)
        if reading is None:
            continue
        latest = reading.latest
        resolutions[anchor] = max(resolutions.get(anchor, 0), latest.end_us - latest.start_us)
        trend = _people_trend(reading.trend)
        if latest.end_us > window_start:
            detected = sum(reading.detected) / len(reading.detected)
            fresh[anchor].append(
                (latest.rate(latest.count_in), latest.rate(latest.count_out), detected, trend)
            )
        else:
            held[anchor].append(
                (
                    latest.rate(latest.count_in),
                    latest.rate(latest.count_out),
                    latest.detected,
                    trend,
                )
            )

    routes: dict[str, tuple[str, RouteScore]] = {}
    points: dict[str, tuple[str, PointScore]] = {}
    for anchor in sorted(fresh):
        kind, target = anchor.split(":", 1)
        scores = fresh[anchor] or held[anchor]
        flag = OK if fresh[anchor] else HOLD if held[anchor] else INVALID
        if flag == INVALID:
            forward = backward = 0.0
            detected: float | None = None
            delta: float | None = None
        else:
            count = len(scores)
            forward = sum(s[0] for s in scores) / count
            backward = sum(s[1] for s in scores) / count
            detected = sum(s[2] for s in scores) / count
            trends = [s[3] for s in scores if s[3] is not None]
            delta = sum(trends) / len(trends) if trends else None
        if kind == "edge":
            routes[target] = (
                flag,
                RouteScore(
                    target,
                    forward,
                    backward,
                    detected,
                    detected is not None and len(sensors[anchor]) == 1,
                ),
            )
        else:
            points[target] = (flag, PointScore(target, detected, delta))
    return Snapshot(window_start, now_us, routes, points, resolutions)


def bucket(value: float) -> float:
    if value <= 0:
        return 0.0
    return 2 * 1.02 ** math.ceil(math.log(value) / math.log(1.02)) / 2.02


@dataclass
class _Regression:
    count: int = 0
    stagnation: float = 0.0
    flow: float = 0.0
    flow_square: float = 0.0
    flow_stagnation: float = 0.0

    def add(self, stagnation: float, flow: float, count: int = 1) -> None:
        self.count += count
        self.stagnation += stagnation
        self.flow += flow
        self.flow_square += flow * flow
        self.flow_stagnation += flow * stagnation

    def eta(self) -> float | None:
        if self.count < MIN_FLOW_SENSITIVITY_SAMPLES:
            return None
        n = float(self.count)
        flow_variance = n * self.flow_square - self.flow * self.flow
        if flow_variance <= 1e-9 * n * self.flow_square:
            return None
        covariance = n * self.flow_stagnation - self.flow * self.stagnation
        eta = -covariance / flow_variance
        return eta if eta > 0 else None


@dataclass
class _ArcAggregate:
    first_start_us: int
    last_end_us: int
    stagnation_buckets: dict[float, int] = field(default_factory=dict)
    flow: _Regression = field(default_factory=_Regression)
    same_sensor: _Regression = field(default_factory=_Regression)
    cells: dict[tuple[float, float | None], int] = field(default_factory=dict)

    def add(self, snapshot: Snapshot, score: RouteScore, stagnation: float) -> None:
        self.first_start_us = min(self.first_start_us, snapshot.window_start_us)
        self.last_end_us = max(self.last_end_us, snapshot.window_end_us)
        key = bucket(stagnation)
        self.stagnation_buckets[key] = self.stagnation_buckets.get(key, 0) + 1
        flow = score.forward + score.backward
        self.flow.add(stagnation, flow)
        if score.same_sensor_flow:
            self.same_sensor.add(stagnation, flow)
        cell = (bucket(flow), bucket(stagnation / flow) if flow > 0 else None)
        self.cells[cell] = self.cells.get(cell, 0) + 1

    def p90_stagnation(self) -> float:
        return _quantile_bucket(self.stagnation_buckets, 0.9)

    def eta(self) -> float | None:
        if self.same_sensor.count >= MIN_FLOW_SENSITIVITY_SAMPLES:
            return self.same_sensor.eta()
        return self.flow.eta()

    def flow_dwell(self) -> tuple[float, float | None]:
        flows: dict[float, int] = {}
        for (flow, _), n in self.cells.items():
            flows[flow] = flows.get(flow, 0) + n
        p25, p75 = _quantile_bucket(flows, 0.25), _quantile_bucket(flows, 0.75)
        band: dict[float, int] = {}
        for (flow, dwell), n in self.cells.items():
            if dwell is not None and p25 <= flow <= p75:
                band[dwell] = band.get(dwell, 0) + n
        return _quantile_bucket(flows, 0.9), _quantile_bucket(band, 0.5) if band else None


def _quantile_bucket(counts: dict[float, int], share: float) -> float:
    total = sum(counts.values())
    cumulative = 0
    for key in sorted(counts):
        cumulative += counts[key]
        if cumulative >= share * total:
            return key
    raise ValueError("empty bucket table")


@dataclass
class Outcome:
    server_time_us: int
    verdict: int
    detection_state: str
    optimization_result: str | None


@dataclass
class ObservationStore:
    measurements: list[Measurement] = field(default_factory=list)
    snapshots: list[Snapshot] = field(default_factory=list)
    arcs: dict[str, _ArcAggregate] = field(default_factory=dict)
    earliest_start_us: int | None = None
    latest_outcome: Outcome | None = None

    def record(self, measurement: Measurement) -> None:
        self.measurements.append(measurement)

    def window_measurements(self, now_us: int) -> list[Measurement]:
        self.measurements = [m for m in self.measurements if m.end_us >= now_us - MAX_HOLD_US]
        return self.measurements

    def history(self, now_us: int) -> list[Snapshot]:
        return [s for s in self.snapshots if s.window_end_us > now_us - HISTORY_WINDOW_US]

    def available_history_hours(self, now_us: int) -> float:
        if self.earliest_start_us is None:
            return 0.0
        return (now_us - self.earliest_start_us) / (60 * MINUTE_US)

    def save_snapshot(self, snapshot: Snapshot) -> None:
        self.snapshots = [*self.history(snapshot.window_end_us), snapshot]
        if self.earliest_start_us is None:
            self.earliest_start_us = snapshot.window_start_us
        else:
            self.earliest_start_us = min(self.earliest_start_us, snapshot.window_start_us)
        for score in snapshot.ok_routes():
            if score.stagnation is None:
                continue
            arc = self.arcs.setdefault(
                score.route_id, _ArcAggregate(snapshot.window_start_us, snapshot.window_end_us)
            )
            arc.add(snapshot, score, score.stagnation)


def history_digest(
    store: ObservationStore, history: Sequence[Snapshot], edge_ids: Sequence[str]
) -> pb.HistoryDigest:
    edges = set(edge_ids)
    digest = pb.HistoryDigest()
    established = 0
    for route_id in sorted(store.arcs):
        if route_id not in edges:
            continue
        arc = store.arcs[route_id]
        span_us = arc.last_end_us - arc.first_start_us
        stat = pb.ArcHistoryStat(edge_id=route_id, available_span_hours=span_us / (60 * MINUTE_US))
        if span_us >= MIN_ARC_HISTORY_SPAN_US:
            flow_p90, free_flow_dwell = arc.flow_dwell()
            stat.flow_p90 = flow_p90
            if free_flow_dwell is not None:
                stat.free_flow_dwell_min = free_flow_dwell
            stat.p90_stagnation = arc.p90_stagnation()
            stat.baseline_stagnation = arc.flow.stagnation / arc.flow.count
            eta = arc.eta()
            if eta is not None:
                stat.flow_sensitivity_eta = eta
            established += 1
        digest.arc_stats.append(stat)
    if edges:
        digest.completeness = established / len(edges)

    series: dict[str, pb.ArcWindowSeries] = {}
    for snapshot in history:
        at = timestamp(snapshot.window_end_us)
        for score in snapshot.ok_routes():
            if score.route_id not in edges:
                continue
            arc_series = series.get(score.route_id)
            if arc_series is None:
                arc_series = digest.window_series.add(edge_id=score.route_id)
                series[score.route_id] = arc_series
            arc_series.flow_samples.add(at=at, value=score.forward + score.backward)
            if score.stagnation is not None:
                arc_series.stagnation_samples.add(at=at, value=score.stagnation)
    return digest


def observations(snapshot: Snapshot, snapshot_ref: str) -> pb.Observations:
    result = pb.Observations(
        observed_at=timestamp(snapshot.window_end_us), snapshot_ref=snapshot_ref
    )
    for flag in (OK, HOLD, INVALID):
        for route_flag, score in snapshot.routes.values():
            if route_flag != flag:
                continue
            confidence = _FLAGS[flag]
            result.arc_flows.add(
                edge_id=score.route_id,
                direction=pb.FLOW_DIRECTION_A_TO_B,
                flow_rate=score.forward,
                confidence_flag=confidence,
            )
            result.arc_flows.add(
                edge_id=score.route_id,
                direction=pb.FLOW_DIRECTION_B_TO_A,
                flow_rate=score.backward,
                confidence_flag=confidence,
            )
            if score.stagnation is not None:
                result.arc_stagnations.add(
                    edge_id=score.route_id,
                    stagnation=score.stagnation,
                    derivation=pb.STAGNATION_DERIVATION_BASIC,
                    same_sensor_flow=score.same_sensor_flow,
                    confidence_flag=confidence,
                )
    for flag in (OK, HOLD, INVALID):
        for point_flag, score in snapshot.points.values():
            if point_flag != flag:
                continue
            occupancy = result.node_occupancies.add(
                node_id=score.point_id, same_sensor_arrival=False, confidence_flag=_FLAGS[flag]
            )
            if score.people is not None:
                occupancy.occupancy = score.people
            if score.delta is not None and flag != HOLD:
                occupancy.occupancy_delta = score.delta
    return result


def default_flow_config() -> pb.ResolvedConfig:
    return pb.ResolvedConfig(
        surge_rate_threshold_percent_per_min=5,
        high_stagnation_duration_min=5,
        beta=1,
        min_window_samples=5,
        cooldown_duration_min=60,
        warmup_duration_min=60,
        retrigger_warning_threshold=3,
        retrigger_reset_quiet_cycles=3,
        queue_diversity_threshold=3,
        optimization_mode=pb.OPTIMIZATION_MODE_LIGHTWEIGHT,
        local_radius_hops=2,
        max_trigger_zones=4,
        restriction_proposal_enabled=False,
        puncture_trigger_enabled=False,
        forecasting_budget_sec=30,
        detour_budget_sec=30,
        lightweight_opt_budget_sec=120,
        milp_time_limit_sec=600,
        max_consecutive_skips=3,
        solver_seed=0,
        epsilon=1e-3,
        epsilon_0=1e-6,
        big_m_factor=1,
        confidence_weight_floor=0.5,
        mip_rel_gap=0,
        gravity_alpha=1,
        ipf_max_iter=50,
        ipf_tolerance=1e-6,
        min_reference_sample_count=5,
        k_shortest_paths=3,
        fallback_eta=0.25,
        scalar_direction_enabled=False,
        k_shortest_paths_auto=False,
        k_shortest_paths_max=3,
        phase_feedback_enabled=False,
        phase_feedback_candidates=0,
        full_weight_hours=0,
        eta_mixing_ratio=0,
        throughput_weights=pb.ThroughputWeights(trigger_origin=1, detour_path=1, operator_set=1),
        two_stage_optimization=False,
        backoff_enabled=False,
        improvement_threshold=0,
        backoff_max_factor=1,
        delta_objective_enabled=False,
        node_detour_enabled=False,
        milp_boundary_control_enabled=False,
        scheduled_inflow_prior_enabled=False,
        log_tenant_id=False,
        delta_min_fraction=0.01,
        stale_observation_resolutions=2,
        stale_observation_floor_s=60,
        puncture_dwell_ratio_threshold=1.5,
    )


def optimize_request(
    *,
    sequence: int,
    now_us: int,
    graph: pb.Graph,
    snapshot: Snapshot,
    digest: pb.HistoryDigest,
    available_history_hours: float,
    previous: Outcome | None,
    config: pb.ResolvedConfig,
) -> pb.OptimizeRequest:
    window_us = snapshot.window_end_us - snapshot.window_start_us
    request_graph = pb.Graph()
    request_graph.CopyFrom(graph)
    for node in request_graph.nodes:
        node.time_resolution_s = (
            max(snapshot.resolutions_us.get(f"node:{node.node_id}", 0), window_us) // US
        )
    for edge in request_graph.edges:
        edge.time_resolution_s = (
            max(snapshot.resolutions_us.get(f"edge:{edge.edge_id}", 0), window_us) // US
        )
    state = pb.DetectionState()
    previous_result: pb.OptimizationResult | None = None
    if previous is not None:
        json_format.Parse(previous.detection_state, state, ignore_unknown_fields=True)
        if previous.optimization_result is not None:
            previous_result = json_format.Parse(
                previous.optimization_result, pb.OptimizationResult(), ignore_unknown_fields=True
            )
    request = pb.OptimizeRequest(
        request_id=f"req-{sequence}",
        schema_version="request/1",
        event_id="evt-timeline",
        tenant_context=pb.TenantContext(tenant_id="tenant-timeline"),
        event_context=pb.EventContext(
            term=pb.EVENT_TERM_SHORT, available_history_hours=available_history_hours
        ),
        graph=request_graph,
        observations=observations(snapshot, f"snap-{sequence}"),
        history_digest=digest,
        detection_state=state,
        references=pb.Reference(),
        config=config,
        server_time=timestamp(now_us),
    )
    if previous_result is not None:
        request.previous_result.CopyFrom(previous_result)
    return request


def outcome_of(now_us: int, response: pb.OptimizeResponse) -> Outcome:
    return Outcome(
        server_time_us=now_us,
        verdict=response.verdict,
        detection_state=json_format.MessageToJson(response.updated_detection_state),
        optimization_result=json_format.MessageToJson(response.optimization_result)
        if response.HasField("optimization_result")
        else None,
    )
