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


@register("stadium-egress-stair-strict")
def build() -> Scenario:
    built = graph_builder.stadium()
    hot = frozenset({EdgeID("e_egress_stair")})
    obs, hist = build_consistent_observations_and_history(
        built.graph,
        (
            ODSpec(NodeID("bowl"), NodeID("east_exit"), 30.0, surge=True),
            ODSpec(NodeID("bowl"), NodeID("north_gate"), 10.0),
            ODSpec(NodeID("bowl"), NodeID("south_gate"), 9.0),
        ),
        stagnation_edges=hot,
        eta=0.03,
        route_vector_only=False,
    )
    return make_scenario(
        "stadium-egress-stair-strict",
        "退場のピークで細い常設階段 e_egress_stair に急増と停滞が起き、厳密モードで入場向きのまま"
        "残った可変コンコース e_concourse の一方通行の解除を提案する",
        built,
        obs,
        hist,
        previous_state=established_watch_state(hot),
        configs=strict_configs(),
    )
