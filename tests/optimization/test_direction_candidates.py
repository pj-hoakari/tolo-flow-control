from dataclasses import replace

import pytest

from devtools import graph_builder
from flow_control.domain import EdgeID
from flow_control.domain.enums import CurrentDirection, DirectionConstraint, FlowDirection
from flow_control.optimization.arcs import build_arc_model
from flow_control.optimization.optimizer import (
    _convert_candidates,
    _direction_candidates,
    _release_candidate,
)

HALL = EdgeID("e_j1_hallA")


def _model():
    return build_arc_model(graph_builder.venue().graph)


def _open(model):
    return {arc.key: 1 for arc in model.arcs}


def _flows(a_to_b, b_to_a):
    return {(HALL, FlowDirection.A_TO_B): a_to_b, (HALL, FlowDirection.B_TO_A): b_to_a}


def test_convert_closes_the_minor_direction() -> None:
    model = _model()
    (candidate,) = _convert_candidates(model, HALL, _open(model), _flows(30.0, 15.0), 40.0)
    closed = [arc.direction for arc in model.arcs_of_edge[HALL] if candidate[arc.key] == 0]
    assert closed == [FlowDirection.B_TO_A]


@pytest.mark.parametrize(
    ("a_to_b", "b_to_a", "capacity"),
    [(20.0, 20.0, 40.0), (30.0, 0.0, 40.0), (30.0, 15.0, None)],
    ids=["equal flows", "no counterflow", "no capacity hint"],
)
def test_convert_needs_a_minor_counterflow_and_a_capacity_hint(a_to_b, b_to_a, capacity) -> None:
    model = _model()
    assert _convert_candidates(model, HALL, _open(model), _flows(a_to_b, b_to_a), capacity) == ()


def test_convert_skips_a_route_that_is_not_direction_changeable() -> None:
    # 容量ヒントと対向流があっても、方向変更可でないルートは一方通行にしない（ADR-0178）
    graph = graph_builder.venue().graph
    edges = tuple(
        replace(edge, direction_changeable=False) if edge.edge_id == HALL else edge
        for edge in graph.edges
    )
    model = build_arc_model(replace(graph, edges=edges))
    assert _convert_candidates(model, HALL, _open(model), _flows(30.0, 15.0), 40.0) == ()


def test_convert_skips_a_route_already_one_way() -> None:
    model = _model()
    current = _open(model)
    current[
        next(a.key for a in model.arcs_of_edge[HALL] if a.direction is FlowDirection.B_TO_A)
    ] = 0
    assert _convert_candidates(model, HALL, current, _flows(30.0, 15.0), 40.0) == ()


def test_release_opens_both_directions_of_a_one_way_route() -> None:
    model = _model()
    current = _open(model)
    reverse = next(a.key for a in model.arcs_of_edge[HALL] if a.direction is FlowDirection.B_TO_A)
    current[reverse] = 0
    assert _release_candidate(model, HALL, current) == _open(model)
    assert _release_candidate(model, HALL, _open(model)) is None


def test_release_skips_a_route_that_is_one_way_by_constraint() -> None:
    graph = graph_builder.venue().graph
    edges = tuple(
        replace(
            e,
            direction_constraint=DirectionConstraint.ONEWAY_A_TO_B_PRIOR,
            current_direction=CurrentDirection.A_TO_B,
        )
        if e.edge_id == HALL
        else e
        for e in graph.edges
    )
    model = build_arc_model(replace(graph, edges=edges))
    current = {arc.key: 1 for arc in model.arcs}
    reverse = next(a.key for a in model.arcs_of_edge[HALL] if a.direction is FlowDirection.B_TO_A)
    current[reverse] = 0
    assert _release_candidate(model, HALL, current) is None


def test_rescue_never_reverses_a_route_that_is_one_way_by_constraint() -> None:
    graph = graph_builder.venue().graph
    edges = tuple(
        replace(
            e,
            direction_constraint=DirectionConstraint.ONEWAY_A_TO_B_PRIOR,
            current_direction=CurrentDirection.A_TO_B,
        )
        if e.edge_id == HALL
        else e
        for e in graph.edges
    )
    model = build_arc_model(replace(graph, edges=edges))
    current = {arc.key: model.alpha[arc.key] for arc in model.arcs}

    assert _direction_candidates(model, HALL, current) == ()
