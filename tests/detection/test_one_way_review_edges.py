import statistics
from dataclasses import replace
from datetime import timedelta

import pytest

from devtools.scenarios import get_scenario
from flow_control.detection.state import WarmupState
from flow_control.detection.triggers import one_way_review_edges
from flow_control.domain import EdgeID
from flow_control.domain.element_state import assess_elements

HALL = EdgeID("e_j1_hallA")


@pytest.fixture
def scenario():
    return get_scenario("venue-hall-oneway-release")


def _states(scenario, graph=None):
    return assess_elements(
        graph or scenario.graph,
        scenario.observations,
        scenario.history_digest,
        scenario.server_time,
    )


def _with_capacity(scenario, capacity):
    edges = tuple(
        replace(edge, capacity_hint=capacity) if edge.edge_id == HALL else edge
        for edge in scenario.graph.edges
    )
    return replace(scenario.graph, edges=edges)


def _review(scenario, *, graph=None, state=None, watched=None):
    graph = graph or scenario.graph
    return one_way_review_edges(
        graph,
        _states(scenario, graph),
        state or scenario.previous_state,
        watched or frozenset(),
        scenario.server_time,
    )


def test_calm_one_way_route_under_half_capacity_is_reviewed(scenario) -> None:
    assert _review(scenario) == (HALL,)


def test_route_is_not_reviewed_during_cooldown(scenario) -> None:
    state = replace(
        scenario.previous_state, cooldown_until=scenario.server_time + timedelta(minutes=1)
    )
    assert _review(scenario, state=state) == ()


def test_watched_route_is_not_reviewed(scenario) -> None:
    assert _review(scenario, watched=frozenset({HALL})) == ()


def test_route_in_warmup_is_not_reviewed(scenario) -> None:
    warmup = WarmupState("edge:e_j1_hallA", scenario.server_time + timedelta(minutes=1))
    state = replace(scenario.previous_state, warmup_states=(warmup,))
    assert _review(scenario, state=state) == ()


def test_route_without_capacity_hint_is_not_reviewed(scenario) -> None:
    assert _review(scenario, graph=_with_capacity(scenario, None)) == ()


def _with_direction_changeable(scenario, changeable):
    edges = tuple(
        replace(edge, direction_changeable=changeable) if edge.edge_id == HALL else edge
        for edge in scenario.graph.edges
    )
    return replace(scenario.graph, edges=edges)


def test_route_that_is_not_direction_changeable_is_not_reviewed(scenario) -> None:
    # 容量ヒントがあっても、方向変更可でないルートは解除の候補にしない（ADR-0178）
    assert _review(scenario, graph=_with_direction_changeable(scenario, False)) == ()


@pytest.mark.parametrize("changeable", [True, None], ids=["changeable", "unset"])
def test_direction_changeable_or_unset_route_is_reviewed(scenario, changeable) -> None:
    # 未設定は、欄を送らない観測との互換のため方向変更可として扱う
    assert _review(scenario, graph=_with_direction_changeable(scenario, changeable)) == (HALL,)


def test_review_compares_twice_the_window_mean_flow_with_capacity(scenario) -> None:
    line = _states(scenario)[HALL].surge_line()
    assert line is not None
    mean = statistics.mean(v for _, v in line)

    assert _review(scenario, graph=_with_capacity(scenario, 2.0 * mean)) == (HALL,)
    assert _review(scenario, graph=_with_capacity(scenario, 2.0 * mean - 0.01)) == ()
