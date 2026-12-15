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
from ._strict import strict_configs


@register("reversible-corridor-release-strict")
def build() -> Scenario:
    built = graph_builder.flex_corridor()
    hot = frozenset({EdgeID("e_service")})
    obs, hist = build_consistent_observations_and_history(
        built.graph,
        (ODSpec(NodeID("hall"), NodeID("lobby"), 25.0, surge=True),),
        stagnation_edges=hot,
        eta=0.02,
    )
    return make_scenario(
        "reversible-corridor-release-strict",
        "退場が細い常設退出路 e_service に集中して発火し、厳密モードで入場向きの可変通路 e_flex の"
        "一方通行の解除を提案する",
        built,
        obs,
        hist,
        previous_state=established_watch_state(hot),
        configs=strict_configs(),
    )
