from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from flow_control.detection.state import ArcWatchState, DetectionState, WarmupState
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
    TagReference,
)
from flow_control.domain.element_state import HistoryTier, Judgement, ObservationState
from flow_control.rpc.codec import decode_response, encode_response
from flow_control.service import (
    EventContext,
    EventTerm,
    Request,
    ResolvedConfig,
    Response,
    TenantContext,
    Verdict,
    handle_request,
)
from flow_control.service.diagnostics import (
    ElementStateRecord,
    FallbackKind,
    Warning,
    WarningCode,
)

NOW = datetime(2026, 11, 3, 10, 0, tzinfo=UTC)
E = EdgeID("e")
ESTABLISHED = ArcHistoryStat(E, p90_stagnation=5.0, baseline_stagnation=5.0)
SURGING_LINE = tuple((NOW - timedelta(minutes=10 - i), 10.0 * i) for i in range(10))
FRESH = timedelta(0)
STAGNATION_WINDOW = ((NOW - timedelta(minutes=2), 5.0), (NOW - timedelta(minutes=1), 5.0))


def _graph() -> Graph:
    a, b = NodeID("a"), NodeID("b")
    boundary = Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True)
    return Graph(
        nodes=(
            Node(a, NodeKind.GOAL, True, boundary=boundary),
            Node(b, NodeKind.GOAL, True, boundary=boundary),
        ),
        edges=(
            Edge(
                E,
                a,
                b,
                DirectionConstraint.BIDIRECTIONAL_PRIOR,
                CurrentDirection.BIDIRECTIONAL,
                True,
                ObservationType.VECTOR,
            ),
        ),
    )


def _request(
    *,
    stat: ArcHistoryStat | None = ESTABLISHED,
    flow_window: tuple[tuple[datetime, float], ...] = SURGING_LINE,
    stagnation_window: tuple[tuple[datetime, float], ...] = STAGNATION_WINDOW,
    flag: ConfidenceFlag = ConfidenceFlag.OK,
    observed_ago: timedelta = FRESH,
    observed: bool = True,
) -> Request:
    observations = Observations(observed_at=NOW - observed_ago)
    if observed:
        observations = replace(
            observations,
            arc_flows=(ArcFlow(E, FlowDirection.A_TO_B, 100.0, confidence_flag=flag),),
            arc_stagnations=(ArcStagnation(E, 15.0, confidence_flag=flag),),
        )
    return Request(
        request_id="degraded-1",
        tenant_context=TenantContext("tenant-1"),
        event_context=EventContext(EventTerm.LONG),
        graph=_graph(),
        observations=observations,
        history_digest=HistoryDigest(
            arc_stats=() if stat is None else (stat,),
            window_series=(
                ArcWindowSeries(E, flow_samples=flow_window, stagnation_samples=stagnation_window),
            ),
        ),
        detection_state=DetectionState(
            arc_watch_states=(
                ArcWatchState(
                    E,
                    percentile_breached=True,
                    delta_breached=True,
                    stagnation_watch_since=NOW - timedelta(minutes=6),
                    stagnation_last_held_at=NOW - timedelta(minutes=1),
                ),
            )
        ),
        references=Reference(),
        config=ResolvedConfig(surge_rate_threshold_percent_per_min=10.0),
        server_time=NOW,
    )


def _partial(held: str) -> Warning:
    return Warning(WarningCode.PARTIAL_COMBINED_TRIGGER, (("edge_id", "e"), ("held", held)))


def _record(
    observation: ObservationState, history: HistoryTier, line_points: int, *skipped: Judgement
) -> tuple[ElementStateRecord, ...]:
    return (ElementStateRecord("edge:e", observation, history, line_points, skipped),)


OK, ESTABLISHED_TIER = ObservationState.OK, HistoryTier.ESTABLISHED
UNDETERMINABLE = (Judgement.SURGE, Judgement.HIGH_STAGNATION, Judgement.COMBINED)
NO_SURGE = (Judgement.SURGE, Judgement.COMBINED)


@pytest.mark.parametrize(
    ("request_", "verdict", "warnings", "records"),
    [
        pytest.param(_request(), Verdict.OPTIMIZED, (), (), id="ok-line-established"),
        pytest.param(
            _request(stat=ArcHistoryStat(E, available_span_hours=2.0)),
            Verdict.OPTIMIZED,
            (),
            _record(OK, HistoryTier.SHORT, 11),
            id="history-short",
        ),
        pytest.param(
            _request(stat=None),
            Verdict.OPTIMIZED,
            (),
            _record(OK, HistoryTier.WINDOW_ONLY, 11),
            id="window-only",
        ),
        pytest.param(
            _request(flow_window=(), stagnation_window=()),
            Verdict.SKIPPED_NO_TRIGGER,
            (_partial("HIGH_STAGNATION"),),
            _record(OK, ESTABLISHED_TIER, 1, *NO_SURGE),
            id="window-empty",
        ),
        pytest.param(
            _request(stat=None, flow_window=(), stagnation_window=()),
            Verdict.SKIPPED_NO_TRIGGER,
            (),
            _record(OK, HistoryTier.NONE, 1, *UNDETERMINABLE),
            id="no-history",
        ),
        pytest.param(
            _request(flow_window=()),
            Verdict.SKIPPED_NO_TRIGGER,
            (_partial("HIGH_STAGNATION"),),
            _record(OK, ESTABLISHED_TIER, 1, *NO_SURGE),
            id="line-sparse",
        ),
        pytest.param(
            _request(flag=ConfidenceFlag.HOLD),
            Verdict.SKIPPED_NO_TRIGGER,
            (),
            _record(ObservationState.HOLD, ESTABLISHED_TIER, 11, *UNDETERMINABLE),
            id="hold",
        ),
        pytest.param(
            _request(flag=ConfidenceFlag.INVALID),
            Verdict.SKIPPED_NO_TRIGGER,
            (),
            _record(ObservationState.INVALID, ESTABLISHED_TIER, 10),
            id="invalid",
        ),
        pytest.param(
            _request(observed=False),
            Verdict.SKIPPED_NO_TRIGGER,
            (),
            _record(ObservationState.UNOBSERVED, ESTABLISHED_TIER, 10),
            id="unobserved",
        ),
        pytest.param(
            _request(observed_ago=timedelta(minutes=10)),
            Verdict.SKIPPED_NO_TRIGGER,
            (),
            _record(ObservationState.STALE, ESTABLISHED_TIER, 11, *UNDETERMINABLE),
            id="stale",
        ),
    ],
)
def test_element_state_decides_the_combined_trigger(request_, verdict, warnings, records):
    response = handle_request(request_)

    assert response.verdict is verdict
    assert response.diagnostics.warnings == warnings
    assert response.diagnostics.element_states == records


def test_surge_held_while_stagnation_is_undeterminable_is_warned():
    response = handle_request(_request(stat=None, stagnation_window=()))

    assert response.verdict is Verdict.SKIPPED_NO_TRIGGER
    assert response.diagnostics.warnings == (_partial("SURGE"),)
    assert response.diagnostics.element_states == _record(
        OK, HistoryTier.NONE, 11, Judgement.HIGH_STAGNATION, Judgement.COMBINED
    )


def _zero_flow_request(stagnation: float) -> Request:
    request = _request(flow_window=tuple((t, 0.0) for t, _ in SURGING_LINE))
    return replace(
        request,
        observations=replace(
            request.observations,
            arc_flows=(ArcFlow(E, FlowDirection.A_TO_B, 0.0),),
            arc_stagnations=(ArcStagnation(E, stagnation),),
        ),
    )


def test_quiet_zero_flow_route_is_no_surge_and_records_nothing():
    response = handle_request(_zero_flow_request(stagnation=5.0))

    assert response.verdict is Verdict.SKIPPED_NO_TRIGGER
    assert response.diagnostics.warnings == ()
    assert response.diagnostics.element_states == ()


def test_zero_flow_route_with_stagnation_held_warns_with_the_reason_and_does_not_fire():
    response = handle_request(_zero_flow_request(stagnation=15.0))

    assert response.verdict is Verdict.SKIPPED_NO_TRIGGER
    assert response.diagnostics.warnings == (
        Warning(
            WarningCode.PARTIAL_COMBINED_TRIGGER,
            (("edge_id", "e"), ("held", "HIGH_STAGNATION"), ("reason", "zero_flow")),
        ),
    )
    assert response.diagnostics.element_states == ()


def test_stagnation_without_surge_is_calm_not_undeterminable():
    flat_line = tuple((t, 50.0) for t, _ in SURGING_LINE)
    request = _request(flow_window=flat_line)
    request = replace(
        request,
        observations=replace(
            request.observations, arc_flows=(ArcFlow(E, FlowDirection.A_TO_B, 50.0),)
        ),
    )

    response = handle_request(request)

    assert response.verdict is Verdict.SKIPPED_NO_TRIGGER
    assert response.diagnostics.warnings == ()
    assert response.diagnostics.element_states == ()


SENSOR_SET_CHANGED = Event(EventKind.SENSOR_SET_CHANGED, "edge:e", NOW)
DANGER = Event(EventKind.DANGER_FLAG_UP, "edge:e", NOW)


def _shortened_warmup_targets(response: Response) -> tuple[tuple[str, ...], ...]:
    return tuple(
        item.affected_targets
        for item in response.diagnostics.fallbacks_applied
        if item.kind is FallbackKind.WARMUP_SHORTENED
    )


def _over_the_wire(response: Response) -> Response:
    return decode_response(encode_response(response))


@pytest.mark.parametrize(
    ("history_hours", "warmup_min", "expected_min", "shortened"),
    [
        pytest.param(2.0, 60.0, 15.0, True, id="short-history-shortens-the-default"),
        pytest.param(2.0, 15.0, 15.0, False, id="setting-equal-to-the-cap-is-kept"),
        pytest.param(2.0, 10.0, 10.0, False, id="shorter-setting-is-kept"),
        pytest.param(4.0, 60.0, 60.0, False, id="four-hours-is-not-short"),
    ],
)
def test_warmup_after_a_sensor_set_change_follows_the_available_history(
    history_hours, warmup_min, expected_min, shortened
):
    request = replace(
        _request(),
        event_context=EventContext(EventTerm.LONG, available_history_hours=history_hours),
        events=(SENSOR_SET_CHANGED,),
    )
    request = replace(request, config=replace(request.config, warmup_duration_min=warmup_min))

    response = handle_request(request)

    assert response.updated_detection_state.warmup_states == (
        WarmupState("edge:e", NOW + timedelta(minutes=expected_min), shortened),
    )
    assert _shortened_warmup_targets(response) == ((("edge:e",),) if shortened else ())


def test_shortened_warmup_is_explained_in_every_cycle_until_it_ends():
    first = replace(
        _request(),
        event_context=EventContext(EventTerm.LONG, available_history_hours=3.9),
        events=(SENSOR_SET_CHANGED,),
    )
    state = _over_the_wire(handle_request(first)).updated_detection_state

    explained = {}
    for minutes in (14, 15):
        response = handle_request(
            replace(
                _request(),
                event_context=EventContext(EventTerm.LONG, available_history_hours=4.1),
                detection_state=state,
                server_time=NOW + timedelta(minutes=minutes),
            )
        )
        explained[minutes] = _shortened_warmup_targets(_over_the_wire(response))

    assert explained == {14: (("edge:e",),), 15: ()}


def test_restarted_warmup_with_enough_history_is_no_longer_explained_as_shortened():
    request = replace(
        _request(),
        event_context=EventContext(EventTerm.LONG, available_history_hours=4.0),
        detection_state=DetectionState(
            warmup_states=(WarmupState("edge:e", NOW + timedelta(minutes=5), shortened=True),)
        ),
        events=(SENSOR_SET_CHANGED,),
    )

    response = handle_request(request)

    assert _shortened_warmup_targets(response) == ()


def test_sensor_set_change_drops_the_history_statistics_of_the_route():
    request = replace(
        _request(stat=replace(ESTABLISHED, flow_sensitivity_eta=0.3)),
        event_context=EventContext(EventTerm.LONG, available_history_hours=100.0),
        events=(SENSOR_SET_CHANGED, DANGER),
    )

    response = handle_request(request)

    assert response.verdict is Verdict.OPTIMIZED
    assert [r.history for r in response.diagnostics.element_states] == [HistoryTier.WINDOW_ONLY]
    assert [(f.kind, f.affected_targets) for f in response.diagnostics.fallbacks_applied] == [
        (FallbackKind.DEFAULT_ETA_USED, ("e",))
    ]


@pytest.mark.parametrize(
    ("span_hours", "expected"),
    [
        pytest.param(2.0, FallbackKind.REFERENCE_USED, id="short-history-prefers-the-reference"),
        pytest.param(None, None, id="established-history-keeps-its-own-eta"),
    ],
)
def test_short_history_takes_eta_from_the_reference(span_hours, expected):
    request = _request(
        stat=replace(ESTABLISHED, flow_sensitivity_eta=0.3, available_span_hours=span_hours)
    )
    request = replace(
        request,
        graph=replace(
            request.graph, edges=(replace(request.graph.edges[0], attribute_tags=("wide",)),)
        ),
        references=Reference(
            by_attribute_tag=(TagReference("wide", eta_typical=0.8, sample_count=5),)
        ),
        events=(DANGER,),
    )

    response = handle_request(request)

    assert response.verdict is Verdict.OPTIMIZED
    assert [
        f.kind for f in response.diagnostics.fallbacks_applied if f.affected_targets == ("e",)
    ] == ([] if expected is None else [expected])
