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


@register("venue-egress-hall-surge")
def build() -> Scenario:
    built = graph_builder.venue()
    hot = frozenset({EdgeID("e_hallA_j2")})
    obs, hist = build_consistent_observations_and_history(
        built.graph,
        (
            ODSpec(NodeID("hallA"), NodeID("out"), 30.0, surge=True),
            ODSpec(NodeID("hallB"), NodeID("out"), 8.0),
        ),
        stagnation_edges=hot,
        eta=0.03,
    )
    return make_scenario(
        "venue-egress-hall-surge",
        "退場のピークで hallA から出口へ向かう流れが e_hallA_j2 に集中して発火し、"
        "j1 側へ回る e_j1_hallA と e_j1_j2 に流れを配分する",
        built,
        obs,
        hist,
        previous_state=established_watch_state(hot),
    )
