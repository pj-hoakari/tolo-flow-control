from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import flow_control.service.handler as handler_module
from devtools.scenarios import get_scenario
from flow_control.detection.triggers import Event, EventKind
from flow_control.domain.graph import EdgeID
from flow_control.optimization import SolverStatus, optimize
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


def test_triggered_cycle_records_the_review_evidence_of_a_released_route() -> None:
    request = _request("venue-hall-oneway-release")
    request = replace(
        request, events=(Event(EventKind.DANGER_FLAG_UP, "edge:e_hallB_j2", request.server_time),)
    )

    response = handle_request(request)

    assert response.verdict is Verdict.OPTIMIZED
    sources = {(e.source, e.edge_id) for e in response.diagnostics.trigger_evidences}
    assert (TriggerEvidenceSource.DANGER, "e_hallB_j2") in sources
    assert (TriggerEvidenceSource.ONE_WAY_REVIEW, "e_j1_hallA") in sources


def test_review_only_timeout_skips_without_requeue(monkeypatch) -> None:
    def fake_optimize(*_args, **_kwargs):
        return SimpleNamespace(
            optimization_result=SimpleNamespace(solver_status=SolverStatus.TIMEOUT)
        )

    monkeypatch.setattr(handler_module, "optimize", fake_optimize)
    request = _request("venue-hall-oneway-release")

    response = handle_request(request)

    assert response.verdict is Verdict.SKIPPED_NO_TRIGGER
    assert response.updated_detection_state.trigger_queue == ()
    assert response.updated_detection_state.cooldown_until is None


def test_review_only_cycle_skips_a_release_outside_the_review_edges(monkeypatch) -> None:
    real_optimize = optimize

    def optimize_releasing_another_route(*args, **kwargs):
        result = real_optimize(*args, **kwargs)
        proposals = tuple(
            replace(p, edge_id=EdgeID("e_hallB_j2"))
            for p in result.optimization_result.direction_proposal
        )
        return replace(
            result,
            optimization_result=replace(result.optimization_result, direction_proposal=proposals),
        )

    monkeypatch.setattr(handler_module, "optimize", optimize_releasing_another_route)
    request = _request("venue-hall-oneway-release")

    response = handle_request(request)

    assert response.verdict is Verdict.SKIPPED_NO_TRIGGER
    assert response.updated_detection_state.cooldown_until is None
