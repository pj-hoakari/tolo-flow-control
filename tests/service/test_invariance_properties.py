import statistics
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from flow_control.detection import DetectionResult, detect
from flow_control.detection.diagnostics import (
    HighStagnationEvidence,
    PunctureEvidence,
    SurgeEvidence,
)
from flow_control.detection.state import ArcWatchState, DetectionState
from flow_control.detection.triggers import Event, EventKind
from flow_control.domain import (
    ArcFlow,
    ArcHistoryStat,
    ArcStagnation,
    ArcWindowSeries,
    Boundary,
    BoundaryDirection,
    ConfidenceFlag,
    CurrentDirection,
    DirectionConstraint,
    Edge,
    EdgeID,
    FlowDirection,
    Graph,
    HistoryDigest,
    Node,
    NodeID,
    NodeKind,
    Observations,
    ObservationType,
    Reference,
)
from flow_control.domain.element_state import (
    ElementStates,
    HistoryTier,
    Judgement,
    ObservationState,
    assess_elements,
)
from flow_control.domain.enums import Mode
from flow_control.forecasting import forecast
from flow_control.service import (
    EventContext,
    EventTerm,
    Request,
    ResolvedConfig,
    TenantContext,
    Verdict,
    handle_request,
)
from flow_control.service.diagnostics import WarningCode
from flow_control.service.handler import _detection_config, _forecast_config

NOW = datetime(2026, 11, 3, 10, 0, tzinfo=UTC)
EDGE_IDS = tuple(EdgeID(f"e{i}") for i in range(4))
PRODUCTION = ResolvedConfig(
    surge_rate_threshold_percent_per_min=5.0,
    high_stagnation_duration_min=5.0,
    beta=1.0,
    cooldown_duration_min=60.0,
    warmup_duration_min=60.0,
    retrigger_reset_quiet_cycles=3,
    queue_diversity_threshold=3,
    queue_freshness_min=None,
    max_consecutive_skips=3,
    stale_observation_resolutions=2.0,
    stale_observation_floor_s=60.0,
    puncture_trigger_enabled=False,
    puncture_dwell_ratio_threshold=1.5,
)

Series = tuple[tuple[datetime, float], ...]


@dataclass(frozen=True)
class Cell:
    observation: ObservationState
    continuous_line: bool
    history: HistoryTier


@dataclass(frozen=True)
class Route:
    cell: Cell
    flows: tuple[ArcFlow, ...]
    stagnations: tuple[ArcStagnation, ...]
    stat: ArcHistoryStat | None
    window: ArcWindowSeries
    watch: ArcWatchState | None


@dataclass(frozen=True)
class Gain:
    area: float
    line: float


CELLS = tuple(
    Cell(observation, continuous, history)
    for observation in ObservationState
    for continuous in (True, False)
    for history in HistoryTier
)
NOMINAL = Cell(ObservationState.OK, True, HistoryTier.ESTABLISHED)

counts = st.integers(0, 400).map(lambda n: n / 8)
positive_counts = st.integers(1, 400).map(lambda n: n / 8)
power_of_two_gains = st.integers(-40, 40).map(lambda n: 2.0**n)
point_gains = st.builds(Gain, area=power_of_two_gains, line=power_of_two_gains)


def _values(min_size: int, max_size: int) -> st.SearchStrategy[tuple[float, ...]]:
    return st.lists(counts, min_size=min_size, max_size=max_size).map(tuple)


def _series(values: tuple[float, ...], observed_at: datetime) -> Series:
    return tuple(
        (observed_at - timedelta(minutes=len(values) - i), value) for i, value in enumerate(values)
    )


@st.composite
def _stats(draw: st.DrawFn, edge_id: EdgeID, tier: HistoryTier) -> ArcHistoryStat | None:
    if tier in (HistoryTier.NONE, HistoryTier.WINDOW_ONLY):
        return None
    complete = ArcHistoryStat(
        edge_id,
        p90_stagnation=draw(counts),
        baseline_stagnation=draw(st.none() | counts),
        flow_sensitivity_eta=draw(st.none() | positive_counts),
        available_span_hours=draw(st.none() | st.floats(4.0, 100.0)),
        flow_p90=draw(counts),
        free_flow_dwell_min=draw(positive_counts),
    )
    if tier is HistoryTier.ESTABLISHED:
        return complete
    if draw(st.booleans()):
        return replace(complete, p90_stagnation=None)
    return replace(complete, available_span_hours=draw(st.floats(0.0, 3.9)))


@st.composite
def _routes(draw: st.DrawFn, edge_id: EdgeID, cell: Cell, observed_at: datetime) -> Route:
    unobserved = cell.observation is ObservationState.UNOBSERVED
    invalid = cell.observation is ObservationState.INVALID
    flag = {
        ObservationState.INVALID: ConfidenceFlag.INVALID,
        ObservationState.HOLD: ConfidenceFlag.HOLD,
    }.get(cell.observation, ConfidenceFlag.OK)
    current_points = 0 if unobserved or invalid else 1
    line_window = draw(
        _values(2 - current_points, 10) if cell.continuous_line else _values(0, 1 - current_points)
    )
    surging = draw(st.booleans())
    step = draw(positive_counts)
    if surging:
        line_window = tuple(step * i for i in range(len(line_window)))
    stagnation_window = draw(
        {
            HistoryTier.NONE: _values(0, 1),
            HistoryTier.WINDOW_ONLY: _values(2, 6),
        }.get(cell.history, _values(0, 6))
    )
    stat = draw(_stats(edge_id, cell.history))
    flow = line_window[-1] + step if surging and line_window else draw(counts)
    stagnation = draw(counts)
    if surging:
        levels = (
            *stagnation_window,
            stat and stat.p90_stagnation,
            stat and stat.baseline_stagnation,
        )
        stagnation += 2 * max(level or 0.0 for level in levels)
    watches = st.integers(1, 10).map(
        lambda minutes: ArcWatchState(
            edge_id,
            percentile_breached=True,
            delta_breached=True,
            stagnation_watch_since=NOW - timedelta(minutes=minutes),
            stagnation_last_held_at=NOW - timedelta(minutes=1),
        )
    )
    return Route(
        cell=cell,
        flows=()
        if unobserved
        else tuple(
            ArcFlow(edge_id, direction, rate, confidence_flag=flag)
            for direction, rate in zip(FlowDirection, (flow, draw(counts)), strict=True)
        ),
        stagnations=()
        if unobserved
        else (ArcStagnation(edge_id, stagnation, confidence_flag=flag),),
        stat=stat,
        window=ArcWindowSeries(
            edge_id,
            flow_samples=_series(line_window, observed_at),
            stagnation_samples=_series(stagnation_window, observed_at),
        ),
        watch=draw(watches if surging else st.none() | watches),
    )


def _graph() -> Graph:
    node_ids = tuple(NodeID(f"n{i}") for i in range(len(EDGE_IDS)))
    boundary = Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True)
    return Graph(
        nodes=tuple(
            Node(node_id, NodeKind.GOAL, True, boundary=boundary if i % 2 == 0 else None)
            for i, node_id in enumerate(node_ids)
        ),
        edges=tuple(
            Edge(
                edge_id,
                node_ids[i],
                node_ids[(i + 1) % len(node_ids)],
                DirectionConstraint.BIDIRECTIONAL_PRIOR,
                CurrentDirection.BIDIRECTIONAL,
                True,
                ObservationType.VECTOR,
            )
            for i, edge_id in enumerate(EDGE_IDS)
        ),
    )


@st.composite
def scenarios(
    draw: st.DrawFn, first: Cell | None = None, *, puncture_enabled: bool = False
) -> tuple[Request, tuple[Route, ...]]:
    stale = draw(st.booleans()) if first is None else first.observation is ObservationState.STALE
    observed_at = NOW - timedelta(minutes=draw(st.integers(2, 5)) if stale else 0)
    reachable = [
        cell
        for cell in CELLS
        if cell.observation in (ObservationState.UNOBSERVED, ObservationState.INVALID)
        or (cell.observation is ObservationState.STALE) == stale
    ]
    cells = st.sampled_from(reachable)
    if not stale:
        cells = st.just(NOMINAL) | cells
    routes = tuple(
        draw(_routes(edge_id, first if i == 0 and first is not None else draw(cells), observed_at))
        for i, edge_id in enumerate(EDGE_IDS)
    )
    request = Request(
        request_id="invariance",
        tenant_context=TenantContext("tenant"),
        event_context=EventContext(EventTerm.LONG, available_history_hours=100.0),
        graph=_graph(),
        observations=Observations(
            observed_at=observed_at,
            arc_flows=tuple(flow for route in routes for flow in route.flows),
            arc_stagnations=tuple(s for route in routes for s in route.stagnations),
        ),
        history_digest=HistoryDigest(
            arc_stats=tuple(route.stat for route in routes if route.stat is not None),
            window_series=tuple(route.window for route in routes),
        ),
        detection_state=DetectionState(
            cooldown_until=draw(st.none() | st.just(NOW + timedelta(minutes=30))),
            arc_watch_states=tuple(route.watch for route in routes if route.watch is not None),
        ),
        references=Reference(),
        config=replace(PRODUCTION, puncture_trigger_enabled=puncture_enabled),
        server_time=NOW,
    )
    return request, routes


requests = (scenarios() | scenarios(NOMINAL)).map(lambda scenario: scenario[0])


def _states(request: Request) -> ElementStates:
    return assess_elements(
        request.graph,
        request.observations,
        request.history_digest,
        request.server_time,
        stale_after_resolutions=request.config.stale_observation_resolutions,
        stale_floor_s=request.config.stale_observation_floor_s,
    )


def _detect(request: Request) -> DetectionResult:
    return detect(
        request.graph,
        request.observations,
        _states(request),
        request.detection_state,
        request.events,
        _detection_config(request.config),
        request.server_time,
    )


def _times(value: float | None, gain: float) -> float | None:
    return None if value is None else value * gain


def _scaled(request: Request, gains: dict[EdgeID, Gain]) -> Request:
    def samples(series: Series, gain: float) -> Series:
        return tuple((t, v * gain) for t, v in series)

    observations, digest = request.observations, request.history_digest
    return replace(
        request,
        observations=replace(
            observations,
            arc_flows=tuple(
                replace(f, flow_rate=f.flow_rate * gains[f.edge_id].line)
                for f in observations.arc_flows
            ),
            arc_stagnations=tuple(
                replace(s, stagnation=s.stagnation * gains[s.edge_id].area)
                for s in observations.arc_stagnations
            ),
        ),
        history_digest=replace(
            digest,
            arc_stats=tuple(
                replace(
                    s,
                    p90_stagnation=_times(s.p90_stagnation, gains[s.edge_id].area),
                    baseline_stagnation=_times(s.baseline_stagnation, gains[s.edge_id].area),
                    flow_p90=_times(s.flow_p90, gains[s.edge_id].line),
                    free_flow_dwell_min=_times(
                        s.free_flow_dwell_min, gains[s.edge_id].area / gains[s.edge_id].line
                    ),
                    flow_sensitivity_eta=_times(
                        s.flow_sensitivity_eta, gains[s.edge_id].area / gains[s.edge_id].line
                    ),
                )
                for s in digest.arc_stats
            ),
            window_series=tuple(
                replace(
                    w,
                    flow_samples=samples(w.flow_samples, gains[w.edge_id].line),
                    stagnation_samples=samples(w.stagnation_samples, gains[w.edge_id].area),
                )
                for w in digest.window_series
            ),
        ),
    )


def _judgements(result: DetectionResult) -> dict[str, object]:
    def state(value: DetectionState) -> tuple[object, ...]:
        return (
            value.cooldown_until,
            value.consecutive_skip_count,
            frozenset(value.trigger_queue),
            frozenset(value.arc_watch_states),
            frozenset(value.warmup_states),
            frozenset(value.arc_retrigger_counts),
        )

    return {
        "verdict": result.verdict_hint,
        "edges": frozenset(result.triggered_edges),
        "fired": frozenset(result.fired_triggers),
        "warnings": frozenset(result.warnings),
        "skipped": frozenset(result.skipped),
        "new_state": state(result.new_state),
        "abort_state": state(result.abort_state),
        "surge_rates": {
            e.edge_id: e.rate_percent_per_min
            for e in result.evidences
            if isinstance(e, SurgeEvidence)
        },
        "stagnation_fires": {
            e.edge_id for e in result.evidences if isinstance(e, HighStagnationEvidence)
        },
        "dwell_ratios": {
            e.edge_id: e.dwell_ratio for e in result.evidences if isinstance(e, PunctureEvidence)
        },
    }


@dataclass(frozen=True)
class Demand:
    od: dict[tuple[NodeID, NodeID], float]
    eta: dict[EdgeID, float]


def _demand(request: Request, detection: DetectionResult) -> Demand:
    result = forecast(
        request.graph,
        detection.effective_snapshot,
        request.history_digest,
        request.references,
        detection.triggered_edges,
        _forecast_config(request.config),
        Mode.OPEN,
        element_states=_states(request),
    )
    return Demand(
        od={(d.origin, d.destination): d.demand for d in result.od_matrix},
        eta={s.edge_id: s.eta for s in result.arc_flow_sensitivity},
    )


@given(requests, st.tuples(*(point_gains for _ in EDGE_IDS)))
def test_judgements_ignore_the_gain_of_each_observation_point(
    request_: Request, gains: tuple[Gain, ...]
):
    scaled = _scaled(request_, dict(zip(EDGE_IDS, gains, strict=True)))

    assert _judgements(_detect(scaled)) == _judgements(_detect(request_))


@given(scenarios(puncture_enabled=True), st.tuples(*(point_gains for _ in EDGE_IDS)))
def test_dwell_ratio_ignores_the_gain_of_each_observation_point(
    scenario: tuple[Request, tuple[Route, ...]], gains: tuple[Gain, ...]
):
    request, _ = scenario
    request = replace(request, config=replace(request.config, puncture_dwell_ratio_threshold=1e-9))
    scaled = _scaled(request, dict(zip(EDGE_IDS, gains, strict=True)))

    assert _judgements(_detect(scaled)) == _judgements(_detect(request))


@given(requests, st.tuples(*(power_of_two_gains for _ in EDGE_IDS)))
def test_eta_ignores_a_gain_shared_by_the_area_and_the_line(
    request_: Request, gains: tuple[float, ...]
):
    shared = {e: Gain(area=g, line=g) for e, g in zip(EDGE_IDS, gains, strict=True)}
    scaled = _scaled(request_, shared)

    assert _demand(scaled, _detect(scaled)).eta == _demand(request_, _detect(request_)).eta


@given(requests, st.data())
def test_detection_and_demand_ignore_the_order_of_the_input(request_: Request, data: st.DataObject):
    def shuffled[T](items: tuple[T, ...]) -> tuple[T, ...]:
        return tuple(data.draw(st.permutations(items)))

    graph, observations = request_.graph, request_.observations
    digest, state = request_.history_digest, request_.detection_state
    reordered = replace(
        request_,
        graph=replace(graph, nodes=shuffled(graph.nodes), edges=shuffled(graph.edges)),
        observations=replace(
            observations,
            arc_flows=shuffled(observations.arc_flows),
            arc_stagnations=shuffled(observations.arc_stagnations),
        ),
        history_digest=replace(
            digest,
            arc_stats=shuffled(digest.arc_stats),
            window_series=shuffled(digest.window_series),
        ),
        detection_state=replace(state, arc_watch_states=shuffled(state.arc_watch_states)),
    )
    before, after = _detect(request_), _detect(reordered)

    assert _judgements(after) == _judgements(before)
    demand, reordered_demand = _demand(request_, before), _demand(reordered, after)
    assert reordered_demand.od == pytest.approx(demand.od, rel=1e-9)
    assert reordered_demand.eta == demand.eta


def _undeterminable(route: Route, *, puncture_enabled: bool) -> frozenset[Judgement]:
    observation = route.cell.observation
    if observation in (ObservationState.UNOBSERVED, ObservationState.INVALID):
        return frozenset()
    window = [v for _, v in route.window.stagnation_samples]
    baseline = statistics.mean(window) if len(window) >= 2 else None
    if route.stat is not None and route.stat.baseline_stagnation is not None:
        baseline = route.stat.baseline_stagnation
    frozen = observation in (ObservationState.HOLD, ObservationState.STALE)
    surge = frozen or not route.cell.continuous_line
    stagnation = frozen or not baseline
    return frozenset(
        judgement
        for judgement, skipped in (
            (Judgement.SURGE, surge),
            (Judgement.HIGH_STAGNATION, stagnation),
            (Judgement.COMBINED, surge or stagnation),
            (Judgement.PUNCTURE, puncture_enabled and route.cell != NOMINAL),
        )
        if skipped
    )


def _assert_diagnosed(request: Request, routes: tuple[Route, ...]) -> Verdict:
    response = handle_request(request)

    skipped = {
        f"edge:{edge_id.value}": _undeterminable(
            route, puncture_enabled=request.config.puncture_trigger_enabled
        )
        for edge_id, route in zip(EDGE_IDS, routes, strict=True)
    }
    assert {
        r.target_key: (Cell(r.observation, r.line_points >= 2, r.history), frozenset(r.skipped))
        for r in response.diagnostics.element_states
    } == {
        key: (route.cell, skipped[key])
        for key, route in zip(skipped, routes, strict=True)
        if route.cell != NOMINAL or skipped[key]
    }
    for warning in response.diagnostics.warnings:
        if warning.code is WarningCode.PARTIAL_COMBINED_TRIGGER:
            context = dict(warning.context)
            assert (
                Judgement.COMBINED in skipped[f"edge:{context['edge_id']}"]
                or context["reason"] == "zero_flow"
            )
    return response.verdict


def _cell_id(cell: Cell) -> str:
    line = "CONTINUOUS" if cell.continuous_line else "SPARSE"
    return f"{cell.observation.value}-{line}-{cell.history.value}"


@pytest.mark.parametrize("cell", CELLS, ids=_cell_id)
@settings(max_examples=5, phases=(Phase.generate,))
@given(st.data(), st.booleans())
def test_every_cell_of_the_state_table_is_diagnosed(
    cell: Cell, data: st.DataObject, puncture_enabled: bool
):
    request, routes = data.draw(scenarios(cell, puncture_enabled=puncture_enabled))

    verdict = _assert_diagnosed(request, routes)

    assert verdict in {
        Verdict.OPTIMIZED,
        Verdict.QUEUED,
        Verdict.SKIPPED_COOLDOWN,
        Verdict.SKIPPED_NO_TRIGGER,
    }


@settings(max_examples=20, phases=(Phase.generate,))
@given(scenarios())
def test_a_danger_flag_is_optimized_in_any_combination_of_cells(
    scenario: tuple[Request, tuple[Route, ...]],
):
    request, routes = scenario
    danger = Event(EventKind.DANGER_FLAG_UP, f"edge:{EDGE_IDS[0].value}", NOW)

    assert _assert_diagnosed(replace(request, events=(danger,)), routes) is Verdict.OPTIMIZED
