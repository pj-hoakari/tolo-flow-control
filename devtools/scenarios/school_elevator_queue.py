"""校舎: 1階のエレベーター前の列が伸び、6階へ向かう人を階段へ分けるケース。

school の容量のヒントはエレベーターが 36 で、6 階へ向かう 28 人/分を運べてしまい、
配分が階段へ動かない。このシナリオではエレベーターの各区間の容量のヒントを
12 人/分に下げる。12 は実測ではなく仮に置いた値である。
"""

from __future__ import annotations

from dataclasses import replace

from flow_control.domain import EdgeID, Graph, NodeID

from .. import graph_builder
from ..graph_builder import BuiltGraph
from ..scenario_base import (
    ODSpec,
    Scenario,
    build_consistent_observations_and_history,
    established_watch_state,
    make_scenario,
)
from ._registry import register

ELEVATOR_F1 = EdgeID("e_vertical_elevator_f1_2")
# 仮の値。校舎のエレベーターの定員と往復時間から決めた値ではない。
ELEVATOR_CAPACITY_HINT = 12.0


def _school_with_elevator_capacity(capacity: float) -> BuiltGraph:
    built = graph_builder.school()
    edges = tuple(
        replace(edge, capacity_hint=capacity)
        if edge.edge_id.value.startswith("e_vertical_elevator_")
        else edge
        for edge in built.graph.edges
    )
    return BuiltGraph(graph=Graph(nodes=built.graph.nodes, edges=edges), positions=built.positions)


def _elevator_path(floor: int, *, from_entrance: bool = False) -> tuple[EdgeID, ...]:
    edges: list[EdgeID] = []
    if from_entrance:
        edges.append(EdgeID("e_entrance_hall_f1"))
    edges.extend(EdgeID(f"e_vertical_elevator_f{level}_{level + 1}") for level in range(floor, 6))
    edges.append(EdgeID("e_hall_f6_goal"))
    return tuple(edges)


def _unobserved() -> frozenset[EdgeID]:
    # 1階のエレベーターの乗り口（f1_2）だけを観測し、ほかのエレベーター区間と
    # ホール―踊り場の廊下は観測しない。
    return frozenset(
        EdgeID(edge.edge_id.value)
        for edge in graph_builder.school().graph.edges
        if edge.edge_id.value.startswith(("e_hall_north_landing_", "e_hall_south_landing_"))
        or (
            edge.edge_id.value.startswith("e_vertical_elevator_")
            and edge.edge_id.value != ELEVATOR_F1.value
        )
    )


@register("school-elevator-queue")
def build() -> Scenario:
    built = _school_with_elevator_capacity(ELEVATOR_CAPACITY_HINT)
    goal = NodeID("floor6_goal")
    od = (
        ODSpec(
            NodeID("entrance"), goal, 24.0, surge=True, path=_elevator_path(1, from_entrance=True)
        ),
        ODSpec(NodeID("elevator_hall_f2"), goal, 2.0, path=_elevator_path(2)),
        ODSpec(NodeID("elevator_hall_f3"), goal, 2.0, path=_elevator_path(3)),
    )
    hot = frozenset({ELEVATOR_F1})
    observations, history = build_consistent_observations_and_history(
        built.graph,
        od,
        stagnation_edges=hot,
        unobserved_edges=_unobserved(),
        eta=0.03,
    )
    return make_scenario(
        "school-elevator-queue",
        "1階入口から6階のイベントへ向かう人がエレベーター（容量のヒント 12）に集まり、乗り口の列が伸びる。階段へ分ける",
        built,
        observations,
        history,
        previous_state=established_watch_state(hot),
    )
