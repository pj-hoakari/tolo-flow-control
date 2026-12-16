from datetime import timedelta

from devtools.scenarios import get_scenario
from flow_control.optimization.results import DirectionChangeType
from flow_control.service import (
    EventContext,
    EventTerm,
    Request,
    ResolvedConfig,
    TenantContext,
    Verdict,
    handle_request,
)
from flow_control.service.diagnostics import TriggerEvidenceSource


def _request(name: str) -> Request:
    scenario = get_scenario(name)
    return Request(
        request_id=name,
        tenant_context=TenantContext("tenant-1"),
        event_context=EventContext(EventTerm.LONG),
        graph=scenario.graph,
        observations=scenario.observations,
        history_digest=scenario.history_digest,
        detection_state=scenario.previous_state,
        references=scenario.references,
        config=ResolvedConfig(),
        server_time=scenario.server_time,
    )


def test_calm_cycle_releases_a_one_way_route_and_starts_cooldown() -> None:
    request = _request("venue-hall-oneway-release")

    response = handle_request(request)

    assert response.verdict is Verdict.OPTIMIZED
    assert response.optimization_result is not None
    released = [
        p.edge_id.value
        for p in response.optimization_result.direction_proposal
        if p.change_type is DirectionChangeType.RELEASE_ONEWAY
    ]
    assert released == ["e_j1_hallA"]
    reviews = [
        e
        for e in response.diagnostics.trigger_evidences
        if e.source is TriggerEvidenceSource.ONE_WAY_REVIEW
    ]
    assert [e.edge_id for e in reviews] == ["e_j1_hallA"]
    state = response.updated_detection_state
    assert state.cooldown_until == request.server_time + timedelta(
        minutes=request.config.cooldown_duration_min
    )
    assert state.consecutive_skip_count == 0


def test_calm_cycle_keeps_a_busy_one_way_route_without_cooldown() -> None:
    request = _request("venue-hall-oneway-keep")

    response = handle_request(request)

    assert response.verdict is Verdict.SKIPPED_NO_TRIGGER
    assert response.optimization_result is None
    assert response.updated_detection_state.cooldown_until is None
