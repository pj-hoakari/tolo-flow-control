from __future__ import annotations

from dataclasses import replace

from flow_control.domain import EdgeID, NodeID
from flow_control.domain.enums import CurrentDirection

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

HALL = EdgeID("e_j1_hallA")
CAPACITY = 40.0


def _venue(current: CurrentDirection) -> BuiltGraph:
    built = graph_builder.venue()
    edges = tuple(
        replace(edge, capacity_hint=CAPACITY, current_direction=current)
        if edge.edge_id == HALL
        else edge
        for edge in built.graph.edges
    )
    return replace(built, graph=replace(built.graph, edges=edges))


def _ods(entering: float, leaving: float, *, surge: bool) -> tuple[ODSpec, ...]:
    return (
        ODSpec(NodeID("in"), NodeID("hallA"), entering, surge=surge),
        ODSpec(NodeID("hallA"), NodeID("in"), leaving),
    )


@register("venue-hall-counterflow-convert")
def build_convert() -> Scenario:
    built = _venue(CurrentDirection.BIDIRECTIONAL)
    hot = frozenset({HALL})
    obs, hist = build_consistent_observations_and_history(
        built.graph, _ods(30.0, 15.0, surge=True), stagnation_edges=hot, eta=0.03
    )
    return make_scenario(
        "venue-hall-counterflow-convert",
        "hallA へ入る流れが急増し、出てくる流れとすれ違う e_j1_hallA（容量ヒント 40）が混んで発火する。"
        "少ない側の出る流れを e_hallA_j2 へ回して、e_j1_hallA を入る向きの一方通行にする",
        built,
        obs,
        hist,
        previous_state=established_watch_state(hot),
    )


@register("venue-hall-oneway-release")
def build_release() -> Scenario:
    built = _venue(CurrentDirection.A_TO_B)
    obs, hist = build_consistent_observations_and_history(
        built.graph, _ods(10.0, 5.0, surge=False), eta=0.03
    )
    return make_scenario(
        "venue-hall-oneway-release",
        "一方通行にした e_j1_hallA の流れが容量ヒントの半分以下に下がり、混雑もないので、"
        "両通行に戻す（クールタイムが明けたあとの見直し）",
        built,
        obs,
        hist,
        expect_trigger=False,
    )


@register("venue-hall-oneway-keep")
def build_keep() -> Scenario:
    built = _venue(CurrentDirection.A_TO_B)
    obs, hist = build_consistent_observations_and_history(
        built.graph, _ods(30.0, 15.0, surge=False), eta=0.03
    )
    return make_scenario(
        "venue-hall-oneway-keep",
        "一方通行にした e_j1_hallA の流れが容量ヒントの半分を超えているので、"
        "両通行に戻すと容量を超えうるとして一方通行のままにする",
        built,
        obs,
        hist,
        expect_trigger=False,
    )
