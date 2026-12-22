from __future__ import annotations

import bisect
import heapq
import math
import random
import time
from collections.abc import Mapping as Lookup
from dataclasses import dataclass, field, replace
from typing import Any

from google.protobuf.timestamp_pb2 import Timestamp

from flow_control.domain import Graph
from flow_control.domain.element_state import assess_elements
from flow_control.domain.enums import CurrentDirection, FlowDirection, Mode
from flow_control.forecasting import forecast
from flow_control.rpc.codec import decode_request, encode_response
from flow_control.rpc.generated.tolo.flow.v1 import flow_pb2 as pb
from flow_control.service.handler import _forecast_config, handle_request

from .. import graph_builder
from ..scenarios._observation import _graph
from .observation import (
    MINUTE_US,
    US,
    Mapping,
    Measurement,
    ObservationStore,
    compose_snapshot,
    default_flow_config,
    history_digest,
    optimize_request,
    outcome_of,
    timestamp,
)
from .spec import BAND_TRANSIT_S, CyclePolicy, Demand, Device, RunSpec, Truth, build_truth

FLOW_C_30S = {"cont": 0.0, "p3": 0.55, "p5": 0.79, "p10": 1.72}
OCC_D_30S = {"cont": 0.0, "p3": 0.094, "p5": 0.16, "p10": 0.42}
_STEP_S = 1.0
_DIRECTIONS = (FlowDirection.A_TO_B, FlowDirection.B_TO_A)


@dataclass
class RunResult:
    spec: RunSpec
    records: list[dict[str, Any]] = field(default_factory=list)
    pre_start_fires: list[float] = field(default_factory=list)
    probe_od: list[dict[str, float]] = field(default_factory=list)
    probe_flows: list[dict[str, float]] = field(default_factory=list)
    first_cycle_p90_edges: int | None = None
    wall_s: float = 0.0


def _crossings(spec: RunSpec, index: int, demand: Demand) -> list[int]:
    rng = random.Random(f"{spec.seed}|crowd|{index}")
    start_s = -spec.history_min * 60.0
    steps = int((spec.history_min + spec.duration_min) * 60.0 / _STEP_S)
    out: list[int] = []
    cumulative = 0.0
    threshold = rng.expovariate(1.0) if spec.noise else 1.0
    for step in range(steps):
        t0 = start_s + step * _STEP_S
        expected = demand.rate * demand.shape.at((t0 + _STEP_S / 2) / 60.0) / 60.0 * _STEP_S
        while cumulative + expected >= threshold and expected > 0:
            fraction = (threshold - cumulative) / expected
            out.append(round((t0 + fraction * _STEP_S) * US))
            threshold += rng.expovariate(1.0) if spec.noise else 1.0
        cumulative += expected
    return out


def _count(crossings: list[int], start_us: int, end_us: int) -> int:
    return bisect.bisect_right(crossings, end_us) - bisect.bisect_right(crossings, start_us)


def _noisy_count(count: int, rate: float, coefficient: float, rng: random.Random) -> int:
    scale = coefficient / math.sqrt(max(rate, 1.0))
    return max(0, round(count * (1.0 + scale * rng.gauss(0.0, 1.0))))


def _measure(
    spec: RunSpec,
    truth: Truth,
    crossings: dict[tuple[str, FlowDirection], list[int]],
    point_id: str,
    anchor: str,
    start_us: int,
    end_us: int,
    queued: float = 0.0,
) -> Measurement:
    kind, target = anchor.split(":", 1)
    minute = (start_us + end_us) / 2 / MINUTE_US
    period_s = (end_us - start_us) / US
    rng = random.Random(f"{spec.seed}|camera|{anchor}|{end_us}")
    if kind == "node":
        people = truth.node_at(target, minute)
        if spec.noise:
            scale = OCC_D_30S[spec.noise] / math.sqrt(max(people, 1e-6))
            people = max(0.0, people * (1.0 + scale * rng.gauss(0.0, 1.0)))
        return Measurement(point_id, start_us, end_us, 0, 0, people)
    counts = [_count(crossings[(target, d)], start_us, end_us) for d in _DIRECTIONS]
    rates = [truth.rate(target, d, minute) for d in _DIRECTIONS]
    moving = sum(counts) / period_s * BAND_TRANSIT_S
    standing = truth.edge_standing_at(target, minute) + queued
    if not spec.noise:
        return Measurement(point_id, start_us, end_us, counts[0], counts[1], standing + moving)
    flow_c = FLOW_C_30S[spec.noise]
    noisy = [_noisy_count(c, r, flow_c, rng) for c, r in zip(counts, rates, strict=True)]
    true_moving = sum(rates) / 60.0 * BAND_TRANSIT_S
    scale = OCC_D_30S[spec.noise] / math.sqrt(max(true_moving, 1e-6))
    detected = standing + max(0.0, moving * (1.0 + scale * rng.gauss(0.0, 1.0)))
    return Measurement(point_id, start_us, end_us, noisy[0], noisy[1], detected)


def _reports(spec: RunSpec, device: Device) -> list[tuple[int, int]]:
    start_us = round(-spec.history_min * MINUTE_US)
    end_us = round(spec.duration_min * MINUTE_US)
    period_us = round(device.period_s * US)
    rng = random.Random(f"{spec.seed}|jitter|{device.device_id}")
    out = []
    window_end = start_us + round(device.offset_s * US) + period_us
    while window_end <= end_us:
        arrival = window_end + round(rng.uniform(0.0, device.jitter_s) * US)
        out.append((arrival, window_end))
        window_end += period_us
    return out


def _cycle_times(spec: RunSpec) -> list[int]:
    start_us = round(-spec.history_min * MINUTE_US)
    end_us = round(spec.duration_min * MINUTE_US)
    step = round(spec.interval_s * US)
    return list(range(start_us + step, end_us + 1, step))


def _name(enum: Any, value: int, prefix: str) -> str:
    return enum.Name(value).removeprefix(prefix)


def _fired_edges(response: pb.OptimizeResponse, now: Timestamp) -> list[str]:
    edges = {path.origin_edge_id for path in response.optimization_result.detour_paths}
    edges |= {
        entry.edge_id
        for entry in response.updated_detection_state.arc_retrigger_counts
        if entry.HasField("last_fired_at") and entry.last_fired_at == now
    }
    return sorted(edges)


def _record(now_us: int, response: pb.OptimizeResponse) -> dict[str, Any]:
    verdict = _name(pb.Verdict, response.verdict, "VERDICT_")
    diagnostics = response.diagnostics
    result = response.optimization_result
    state = response.updated_detection_state
    summary = response.feedback_values.forecast_summary
    return {
        "t_min": now_us / MINUTE_US,
        "verdict": verdict,
        "fired_edges": _fired_edges(response, timestamp(now_us)),
        "evidences": [
            {
                "source": _name(pb.TriggerEvidenceSource, e.source, "TRIGGER_EVIDENCE_SOURCE_"),
                "target": e.edge_id or e.node_id,
            }
            for e in diagnostics.trigger_evidences
        ],
        "warnings": [_name(pb.WarningCode, w.code, "WARNING_CODE_") for w in diagnostics.warnings],
        "last_step": _name(pb.StepKind, diagnostics.steps_executed[-1].step, "STEP_KIND_")
        if diagnostics.steps_executed
        else None,
        "element_states": [
            "{} obs={} hist={} skipped={}".format(
                s.target_key,
                _name(pb.ObservationState, s.observation, "OBSERVATION_STATE_"),
                _name(pb.HistoryTier, s.history, "HISTORY_TIER_"),
                ",".join(_name(pb.Judgement, j, "JUDGEMENT_") for j in s.skipped),
            )
            for s in diagnostics.element_states
        ],
        "element_states_skipping": sum(1 for s in diagnostics.element_states if s.skipped),
        "route_importance": {
            f"{r.edge_id}:{_name(pb.ImportanceDirection, r.direction, 'IMPORTANCE_DIRECTION_')}": r.importance
            for r in result.route_importance
        },
        "direction_changes": sum(
            1 for d in result.direction_proposal if d.change_type != pb.DIRECTION_CHANGE_TYPE_KEEP
        ),
        "restrictions": len(result.restriction_proposal),
        "boundary_controls": len(result.boundary_control),
        "node_production_total": sum(n.production for n in summary.node_demand),
        "cooldown_until_min": (
            (state.cooldown_until.ToMicroseconds() - timestamp(0).ToMicroseconds()) / MINUTE_US
            if state.HasField("cooldown_until")
            else None
        ),
        "queue": len(state.trigger_queue),
    }


def _probe(request: pb.OptimizeRequest) -> dict[str, float]:
    decoded = decode_request(request)
    mode = Mode.OPEN if decoded.graph.boundary_nodes() else Mode.CLOSED
    result = forecast(
        decoded.graph,
        decoded.observations,
        decoded.history_digest,
        decoded.references,
        (),
        _forecast_config(decoded.config),
        mode,
        element_states=assess_elements(
            decoded.graph,
            decoded.observations,
            decoded.history_digest,
            decoded.server_time,
            stale_after_resolutions=decoded.config.stale_observation_resolutions,
            stale_floor_s=decoded.config.stale_observation_floor_s,
        ),
    )
    return {f"{od.origin.value}>{od.destination.value}": od.demand for od in result.od_matrix}


class _Regimes:
    def __init__(self, spec: RunSpec, graph: Graph) -> None:
        self.spec: RunSpec = spec
        self.graph: Graph = graph
        self.starts: list[int] = [-(2**62)]
        self.truths: list[Truth] = [build_truth(graph, spec)]
        self.backlog: dict[str, tuple[list[int], list[int]]] = {}

    def truth_at(self, at_us: float) -> Truth:
        return self.truths[bisect.bisect_right(self.starts, at_us) - 1]

    def switch(self, at_us: int, directions: dict[str, CurrentDirection]) -> None:
        edges = tuple(
            replace(
                edge, current_direction=directions.get(edge.edge_id.value, edge.current_direction)
            )
            for edge in self.graph.edges
        )
        self.graph = replace(self.graph, edges=edges)
        self.starts.append(at_us)
        self.truths.append(build_truth(self.graph, self.spec))

    def assign(
        self,
        crossings: dict[tuple[str, FlowDirection], list[int]],
        streams: list[list[int]],
    ) -> None:
        bounds = [*self.starts[1:], 2**62]
        parts = [
            (path, stream[bisect.bisect_left(stream, start) : bisect.bisect_left(stream, end)])
            for stream, index in zip(streams, range(len(streams)), strict=True)
            for start, end, truth in zip(self.starts, bounds, self.truths, strict=True)
            for path in (truth.paths[index],)
        ]
        delayed = [list(times) for _, times in parts]
        self.backlog = {}
        for edge_id, capacity in self.spec.capacities.items():
            arrivals = sorted(
                (at, number, offset)
                for number, (path, _) in enumerate(parts)
                if any(arc[0] == edge_id for arc in path)
                for offset, at in enumerate(delayed[number])
            )
            gap = MINUTE_US / capacity
            last = -math.inf
            departures: list[int] = []
            for at, number, offset in arrivals:
                last = max(at, last + gap)
                departures.append(round(last))
                delayed[number][offset] = departures[-1]
            self.backlog[edge_id] = ([at for at, _, _ in arrivals], sorted(departures))
        for key in crossings:
            crossings[key] = []
        for number, (path, times) in enumerate(parts):
            current = times
            for arc in path:
                if arc[0] in self.spec.capacities:
                    current = delayed[number]
                if arc in crossings:
                    crossings[arc].extend(current)
        for times in crossings.values():
            times.sort()

    def queued(self, edge_id: str, at_us: float) -> float:
        if edge_id not in self.backlog:
            return 0.0
        arrivals, departures = self.backlog[edge_id]
        return float(bisect.bisect_right(arrivals, at_us) - bisect.bisect_right(departures, at_us))


def _with_capacities(graph: Graph, capacities: Lookup[str, float]) -> Graph:
    return replace(
        graph,
        edges=tuple(
            replace(edge, capacity_hint=capacities[edge.edge_id.value])
            if edge.edge_id.value in capacities
            else edge
            for edge in graph.edges
        ),
    )


def _direction_events(response: pb.OptimizeResponse) -> dict[str, CurrentDirection]:
    return {
        d.edge_id: CurrentDirection(
            _name(pb.ProposedDirection, d.proposed_direction, "PROPOSED_DIRECTION_")
        )
        for d in response.optimization_result.direction_proposal
        if d.change_type != pb.DIRECTION_CHANGE_TYPE_KEEP
    }


def simulate(spec: RunSpec) -> RunResult:
    started = time.perf_counter()
    built = graph_builder.get_preset(spec.preset)
    graph = _with_capacities(built.graph, spec.capacities)
    regimes = _Regimes(spec, graph)
    graph_pb = _graph(graph)
    for edge in graph_pb.edges:
        edge.observation_type = pb.OBSERVATION_TYPE_VECTOR
    edge_ids = [edge.edge_id for edge in graph_pb.edges]
    config = default_flow_config()
    for key, value in spec.config.items():
        setattr(config, key, value)

    anchors = sorted({anchor for device in spec.devices for anchor in device.anchors})
    crossings: dict[tuple[str, FlowDirection], list[int]] = {
        (anchor.split(":", 1)[1], direction): []
        for anchor in anchors
        if anchor.startswith("edge:")
        for direction in _DIRECTIONS
    }
    streams = [_crossings(spec, index, demand) for index, demand in enumerate(spec.demands)]
    regimes.assign(crossings, streams)
    mappings = [
        Mapping(f"{device.device_id}/{anchor}", anchor)
        for device in spec.devices
        for anchor in device.anchors
    ]

    events: list[tuple[int, int, int, Device | None]] = []
    for order, device in enumerate(spec.devices):
        for arrival, window_end in _reports(spec, device):
            events.append((arrival, order, window_end, device))
    per_report = spec.policy is CyclePolicy.PER_REPORT
    if not per_report:
        events.extend((at, len(spec.devices), 0, None) for at in _cycle_times(spec))
    heapq.heapify(events)

    store = ObservationStore()
    result = RunResult(spec=spec)
    sequence = 0
    while events:
        now, _, window_end, device = heapq.heappop(events)
        if device is not None:
            window_start = window_end - round(device.period_s * US)
            for anchor in device.anchors:
                kind, target = anchor.split(":", 1)
                mid = (window_start + window_end) / 2
                store.record(
                    _measure(
                        spec,
                        regimes.truth_at(mid),
                        crossings,
                        f"{device.device_id}/{anchor}",
                        anchor,
                        window_start,
                        window_end,
                        regimes.queued(target, mid) if kind == "edge" else 0.0,
                    )
                )
            if not per_report:
                continue
        sequence += 1
        snapshot = compose_snapshot(now, store.window_measurements(now), mappings)
        digest = history_digest(store, store.history(now), edge_ids)
        hours = store.available_history_hours(now)
        store.save_snapshot(snapshot)
        request = optimize_request(
            sequence=sequence,
            now_us=now,
            graph=graph_pb,
            snapshot=snapshot,
            digest=digest,
            available_history_hours=hours,
            previous=store.latest_outcome,
            config=config,
        )
        response = encode_response(handle_request(decode_request(request)))
        store.latest_outcome = outcome_of(now, response)
        switched = _direction_events(response) if spec.adopt_directions else {}
        if switched:
            regimes.switch(now, switched)
            regimes.assign(crossings, streams)
            graph_pb = _graph(regimes.graph)
            for edge, domain_edge in zip(graph_pb.edges, regimes.graph.edges, strict=True):
                edge.observation_type = pb.OBSERVATION_TYPE_VECTOR
                edge.current_direction = getattr(
                    pb, f"CURRENT_DIRECTION_{domain_edge.current_direction.value}"
                )
        if now < 0:
            if response.verdict == pb.VERDICT_OPTIMIZED:
                result.pre_start_fires.append(now / MINUTE_US)
            continue
        if result.first_cycle_p90_edges is None:
            result.first_cycle_p90_edges = sum(
                1 for stat in digest.arc_stats if stat.HasField("p90_stagnation")
            )
        result.records.append(_record(now, response))
        result.records[-1]["direction_events"] = [
            f"{edge_id}:{direction.value}" for edge_id, direction in sorted(switched.items())
        ]
        if spec.demand_probe:
            result.probe_od.append(_probe(request))
            result.probe_flows.append(
                {score.route_id: score.forward + score.backward for score in snapshot.ok_routes()}
            )
            result.records[-1]["probe_od_total"] = sum(result.probe_od[-1].values())
            result.records[-1]["probe_flow_total"] = sum(result.probe_flows[-1].values())
    result.wall_s = time.perf_counter() - started
    return result
