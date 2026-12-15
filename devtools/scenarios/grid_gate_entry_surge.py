from __future__ import annotations

from flow_control.domain import EdgeID, NodeID

from .. import graph_builder
from ..scenario_base import (
    ODSpec,
    Scenario,
    build_consistent_observations_and_history,
    established_watch_state,
    make_scenario,
)
from ._registry import register


@register("grid-gate-entry-surge")
def build() -> Scenario:
    built = graph_builder.grid(3, 4)
    hot = frozenset({EdgeID("e0")})
    obs, hist = build_consistent_observations_and_history(
        built.graph,
        (
            ODSpec(NodeID("n0_0"), NodeID("n2_3"), 30.0, surge=True),
            ODSpec(NodeID("n2_0"), NodeID("n0_3"), 10.0),
            ODSpec(NodeID("n0_3"), NodeID("n2_0"), 8.0),
        ),
        stagnation_edges=hot,
        eta=0.03,
    )
    return make_scenario(
        "grid-gate-entry-surge",
        "四隅に入退出点を持つ 12 ノードの格子の会場で、入口 n0_0 から入る流れが e0 に集中して発火し、"
        "並行する e1 へ迂回させる",
        built,
        obs,
        hist,
        previous_state=established_watch_state(hot),
    )
