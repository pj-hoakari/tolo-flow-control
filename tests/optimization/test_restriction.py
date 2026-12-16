"""機能2 の残留評価と Detour 不足ゲート（純関数）"""

import pytest

from flow_control.domain import EdgeID
from flow_control.optimization.model import MilpInputs
from flow_control.optimization.restriction import (
    assess_residual,
    close_preserves_connectivity,
    compute_limit_value,
    evaluate_detour_gate,
    select_feeder_candidates,
)
from flow_control.optimization.results import RestrictionProposal

_E_HOT = EdgeID("e_hot")
_E_SCALAR = EdgeID("e_scalar")
_E_D1 = EdgeID("e_d1")
_E_D2 = EdgeID("e_d2")

_ARC_KEYS = {
    _E_HOT: ("e_hot|A_TO_B",),
    _E_SCALAR: ("e_scalar|A_TO_B",),
    _E_D1: ("e_d1|A_TO_B",),
    _E_D2: ("e_d2|A_TO_B",),
}


def _inputs(
    *,
    s_obs: dict[EdgeID, float] | None = None,
    s_bar: dict[EdgeID, float] | None = None,
    eta: dict[EdgeID, float] | None = None,
    v_obs: dict[EdgeID, float] | None = None,
    free_flow_dwell: dict[EdgeID, float] | None = None,
) -> MilpInputs:
    return MilpInputs(
        s_obs=s_obs if s_obs is not None else {_E_HOT: 30.0, _E_D1: 10.0, _E_D2: 10.0},
        v_obs=v_obs if v_obs is not None else {},
        s_bar=s_bar if s_bar is not None else {_E_HOT: 10.0, _E_D1: 10.0, _E_D2: 10.0},
        free_flow_dwell=free_flow_dwell if free_flow_dwell is not None else {},
        eta=eta if eta is not None else {_E_HOT: 0.5, _E_D1: 0.5, _E_D2: 0.5},
        c_e={},
        capacity_hint={_E_SCALAR: 50.0},
        sigma={_E_SCALAR: 10.0},
        scalar_edges=frozenset({_E_SCALAR}),
        edge_danger_flow_capacity={},
        node_danger_capacity={},
        big_m=1000.0,
        epsilon=1e-3,
        epsilon_0=1e-6,
    )


def test_residual_fires_on_tau_exceeded():
    got = assess_residual(
        _inputs(),
        zone_edges=frozenset({_E_HOT}),
        tau_zone=3.0,
        flow={},
        arc_keys_of_edge=_ARC_KEYS,
        undrainable=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert got.residual
    assert got.tau_exceeded
    assert not got.puncture_residual
    assert not got.undrainable_present


def test_residual_quiet_when_below_threshold():
    got = assess_residual(
        _inputs(),
        zone_edges=frozenset({_E_HOT}),
        tau_zone=1.0,
        flow={},
        arc_keys_of_edge=_ARC_KEYS,
        undrainable=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert not got.residual


def test_residual_fires_on_puncture_overflow():
    # スカラー上限 max(0, 50-10)=40 に対しフロー 45 → パンク残留
    got = assess_residual(
        _inputs(),
        zone_edges=frozenset({_E_SCALAR}),
        tau_zone=0.0,
        flow={"e_scalar|A_TO_B": 45.0},
        arc_keys_of_edge=_ARC_KEYS,
        undrainable=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert got.residual
    assert got.puncture_residual
    assert got.puncture_edges == (_E_SCALAR,)


def test_residual_ignores_puncture_within_limit():
    got = assess_residual(
        _inputs(),
        zone_edges=frozenset({_E_SCALAR}),
        tau_zone=0.0,
        flow={"e_scalar|A_TO_B": 35.0},
        arc_keys_of_edge=_ARC_KEYS,
        undrainable=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert not got.residual


def test_residual_fires_on_undrainable_in_zone():
    got = assess_residual(
        _inputs(),
        zone_edges=frozenset({_E_HOT}),
        tau_zone=0.0,
        flow={},
        arc_keys_of_edge=_ARC_KEYS,
        undrainable=frozenset({_E_HOT}),
        tau_danger_threshold=2.0,
    )
    assert got.residual
    assert got.undrainable_present
    assert got.undrainable_edges == (_E_HOT,)


def test_gate_structural_shortage_when_k_small():
    got = evaluate_detour_gate(
        _inputs(),
        detour_edges=frozenset({_E_D1}),
        k_effective=1,
        flow={"e_d1|A_TO_B": 20.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert got.insufficient
    assert got.structural_shortage


def test_gate_unused_when_detour_carries_no_flow():
    got = evaluate_detour_gate(
        _inputs(),
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        flow={},  # どちらの迂回路も使われていない
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert got.insufficient
    assert got.unused
    assert got.used_ratio == pytest.approx(0.0)


def test_gate_sufficient_when_detour_used_and_safe():
    got = evaluate_detour_gate(
        _inputs(),
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        # 観測停滞 10 → 正規化 1.0 で閾値以下
        flow={"e_d1|A_TO_B": 18.0, "e_d2|A_TO_B": 18.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert not got.insufficient
    assert got.used_ratio == pytest.approx(1.0)


def test_gate_endangered_when_detour_stagnates():
    # 迂回路は使われているが観測停滞が閾値超（10 → 1.0 ... 閾値 0.5 で超過）
    got = evaluate_detour_gate(
        _inputs(),
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        flow={"e_d1|A_TO_B": 2.0, "e_d2|A_TO_B": 2.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=0.5,
    )
    assert got.insufficient
    assert got.detour_endangered
    assert set(got.endangered_edges) == {_E_D1, _E_D2}


def test_gate_endangered_by_observed_stagnation_even_when_the_detour_carries_flow():
    got = evaluate_detour_gate(
        _inputs(s_obs={_E_HOT: 30.0, _E_D1: 30.0, _E_D2: 10.0}),
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        flow={"e_d1|A_TO_B": 60.0, "e_d2|A_TO_B": 60.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert got.detour_endangered
    assert got.endangered_edges == (_E_D1,)


def test_gate_ignores_people_the_detour_flow_explains():
    got = evaluate_detour_gate(
        _inputs(
            s_obs={_E_HOT: 30.0, _E_D1: 30.0, _E_D2: 10.0},
            v_obs={_E_D1: 60.0},
            free_flow_dwell={_E_D1: 0.5},
        ),
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        flow={"e_d1|A_TO_B": 60.0, "e_d2|A_TO_B": 60.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert not got.detour_endangered


def test_gate_endangered_when_detour_is_triggered_or_watched():
    got = evaluate_detour_gate(
        _inputs(),
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        flow={"e_d1|A_TO_B": 18.0, "e_d2|A_TO_B": 18.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset({_E_D1}),
        watched_edges=frozenset({_E_D2}),
        tau_danger_threshold=2.0,
    )
    assert got.insufficient
    assert got.detour_endangered
    assert set(got.endangered_edges) == {_E_D1, _E_D2}


def test_gate_skips_stagnation_term_without_observation():
    # 停滞観測のない迂回エッジは正規化停滞を評価しない（幻の停滞を作らない）
    inputs = _inputs(s_obs={_E_HOT: 30.0}, s_bar={_E_HOT: 10.0}, eta={_E_HOT: 0.5})
    got = evaluate_detour_gate(
        inputs,
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        flow={"e_d1|A_TO_B": 5.0, "e_d2|A_TO_B": 5.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=0.1,
    )
    assert not got.detour_endangered
    assert not got.insufficient


# --- limit_value / 候補選定 / CLOSE 可否 -------------------------------------


def _chain_arc_model(
    *, oneway_middle: bool = False, boundaries: bool = True, entry_exit_split: bool = False
):
    """b0 - n1 - n2 - b3 の鎖（両端が入退出点。entry_exit_split で b0 を入場専用、b3 を退場専用に）"""
    from flow_control.domain import (
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        Graph,
        Node,
        NodeKind,
        ObservationType,
    )
    from flow_control.domain import NodeID as NID
    from flow_control.optimization.arcs import build_arc_model

    names = ["b0", "n1", "n2", "b3"]
    directions = {
        "b0": BoundaryDirection.ENTRY if entry_exit_split else BoundaryDirection.ENTRY_AND_EXIT,
        "b3": BoundaryDirection.EXIT if entry_exit_split else BoundaryDirection.ENTRY_AND_EXIT,
    }
    nodes = tuple(
        Node(
            node_id=NID(n),
            kind=NodeKind.GOAL if (boundaries and n in directions) else NodeKind.TRANSIT_ONLY,
            boundary=Boundary(directions[n], active=True)
            if boundaries and n in directions
            else None,
            enabled=True,
        )
        for n in names
    )
    edges = []
    for i in range(len(names) - 1):
        middle = i == 1
        edges.append(
            Edge(
                edge_id=EdgeID(f"e{i}"),
                endpoint_a=NID(names[i]),
                endpoint_b=NID(names[i + 1]),
                direction_constraint=(
                    DirectionConstraint.LEGAL_FIXED_A_TO_B
                    if (middle and oneway_middle)
                    else DirectionConstraint.BIDIRECTIONAL_PRIOR
                ),
                current_direction=(
                    CurrentDirection.A_TO_B
                    if (middle and oneway_middle)
                    else CurrentDirection.BIDIRECTIONAL
                ),
                enabled=True,
                observation_type=ObservationType.VECTOR,
            )
        )
    return build_arc_model(Graph(nodes=nodes, edges=tuple(edges)))


def _all_directions(arc_model) -> dict[str, int]:
    return {arc.key: 1 for arc in arc_model.arcs}


def test_limit_value_prefers_measured_outflow():
    got = compute_limit_value(_inputs(), _E_HOT, outflow_average=12.5)
    assert got.value == pytest.approx(12.5)
    assert got.confidence == 1.0
    assert not got.derived_from_drain_bound


def test_limit_value_falls_back_to_drain_bound_with_low_confidence():
    # ラインなし: s_obs/η = 30/0.5 = 60、低信頼
    got = compute_limit_value(_inputs(), _E_HOT, outflow_average=None)
    assert got.value == pytest.approx(60.0)
    assert got.confidence < 1.0
    assert got.derived_from_drain_bound


def test_limit_value_none_when_no_basis():
    got = compute_limit_value(_inputs(s_obs={}, eta={}), _E_HOT, outflow_average=None)
    assert got.value is None


def test_feeder_candidates_ranked_by_contribution_then_importance():
    arc_model = _chain_arc_model()
    # e1 が危険。上流は n1（e0 の head）
    flow = {"e0|A_TO_B": 20.0, "e1|A_TO_B": 20.0, "e2|A_TO_B": 20.0}
    got = select_feeder_candidates(
        arc_model,
        danger_edges=frozenset({EdgeID("e1")}),
        flow=flow,
        importance={EdgeID("e0"): 0.2},
        zone_edges=frozenset({EdgeID("e0"), EdgeID("e1"), EdgeID("e2")}),
    )
    # 上流フィーダは e0（危険エッジ自身と下流 e2 は除外）
    assert got == (EdgeID("e0"),)


def test_close_rejected_when_it_breaks_boundary_reachability():
    arc_model = _chain_arc_model(entry_exit_split=True)
    # 鎖の中央 e1 を閉じると b0 側と b3 側が分断される
    assert not close_preserves_connectivity(
        arc_model,
        closed_edge=EdgeID("e1"),
        direction=_all_directions(arc_model),
        is_open=True,
    )


def test_close_allowed_when_each_side_keeps_an_entry_and_an_exit():
    arc_model = _chain_arc_model()
    assert close_preserves_connectivity(
        arc_model,
        closed_edge=EdgeID("e1"),
        direction=_all_directions(arc_model),
        is_open=True,
    )


def _two_cycles_arc_model(entry: str, exit_: str):
    from flow_control.domain import (
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        Graph,
        Node,
        NodeKind,
        ObservationType,
    )
    from flow_control.domain import NodeID as NID
    from flow_control.optimization.arcs import build_arc_model

    def node(name):
        boundary = None
        if name == entry:
            boundary = Boundary(BoundaryDirection.ENTRY, active=True)
        if name == exit_:
            boundary = Boundary(BoundaryDirection.EXIT, active=True)
        return Node(NID(name), NodeKind.GOAL, enabled=True, boundary=boundary)

    def edge(eid, a, b):
        return Edge(
            edge_id=EdgeID(eid),
            endpoint_a=NID(a),
            endpoint_b=NID(b),
            direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
            current_direction=CurrentDirection.BIDIRECTIONAL,
            enabled=True,
            observation_type=ObservationType.VECTOR,
        )

    graph = Graph(
        nodes=tuple(node(n) for n in ("a", "b", "c", "d")),
        edges=(edge("e_ab", "a", "b"), edge("e_bc", "b", "c"), edge("e_cd", "c", "d")),
    )
    arc_model = build_arc_model(graph)
    direction = _all_directions(arc_model)
    direction["e_bc|B_TO_A"] = 0
    return arc_model, direction


def test_close_checks_exit_downstream_and_entry_upstream():
    arc_model, direction = _two_cycles_arc_model(entry="a", exit_="d")
    assert close_preserves_connectivity(
        arc_model, closed_edge=EdgeID("none"), direction=direction, is_open=True
    )
    swapped, direction = _two_cycles_arc_model(entry="d", exit_="a")
    assert not close_preserves_connectivity(
        swapped, closed_edge=EdgeID("none"), direction=direction, is_open=True
    )


def test_close_rejected_in_closed_mode_when_component_splits():
    arc_model = _chain_arc_model(boundaries=False)
    assert not close_preserves_connectivity(
        arc_model,
        closed_edge=EdgeID("e1"),
        direction=_all_directions(arc_model),
        is_open=False,
    )


def test_close_allowed_when_parallel_route_remains():
    """並行ルートがあり、閉鎖してもどのノードも孤立しないなら CLOSE 可。"""
    from flow_control.domain import (
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        Graph,
        Node,
        NodeKind,
        ObservationType,
    )
    from flow_control.domain import NodeID as NID
    from flow_control.optimization.arcs import build_arc_model

    # b0 と b2 を結ぶ 2 本の並行エッジ（多重辺）
    nodes = (
        Node(
            NID("b0"),
            NodeKind.GOAL,
            boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
            enabled=True,
        ),
        Node(
            NID("b2"),
            NodeKind.GOAL,
            boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
            enabled=True,
        ),
    )

    def edge(eid, a, b):
        return Edge(
            edge_id=EdgeID(eid),
            endpoint_a=NID(a),
            endpoint_b=NID(b),
            direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
            current_direction=CurrentDirection.BIDIRECTIONAL,
            enabled=True,
            observation_type=ObservationType.VECTOR,
        )

    graph = Graph(nodes=nodes, edges=(edge("e0", "b0", "b2"), edge("e1", "b0", "b2")))
    arc_model = build_arc_model(graph)
    # e0 を閉じても e1 が残るため連結性は保たれる
    assert close_preserves_connectivity(
        arc_model,
        closed_edge=EdgeID("e0"),
        direction=_all_directions(arc_model),
        is_open=True,
    )
    # 両方は閉じられない（e1 も閉じる想定なら不可）
    assert not close_preserves_connectivity(
        arc_model,
        closed_edge=EdgeID("e0"),
        direction={
            key: (0 if key.startswith("e1|") else value)
            for key, value in _all_directions(arc_model).items()
        },
        is_open=True,
    )


# --- 提案組み立て / RESUME ---------------------------------------------------


def test_build_restriction_downgrades_close_to_limit_when_connectivity_breaks():
    from flow_control.optimization.restriction import build_restriction_proposals
    from flow_control.optimization.results import RestrictionAction

    arc_model = _chain_arc_model()
    residual = assess_residual(
        _inputs(s_obs={EdgeID("e1"): 30.0}, s_bar={EdgeID("e1"): 10.0}, eta={EdgeID("e1"): 0.5}),
        zone_edges=frozenset({EdgeID("e0"), EdgeID("e1"), EdgeID("e2")}),
        tau_zone=3.0,
        flow={},
        arc_keys_of_edge={},
        undrainable=frozenset(),
        tau_danger_threshold=1.0,
    )
    gate = evaluate_detour_gate(
        _inputs(),
        detour_edges=frozenset(),
        k_effective=0,
        flow={},
        arc_keys_of_edge={},
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=1.0,
    )
    got = build_restriction_proposals(
        arc_model,
        _inputs(s_obs={EdgeID("e0"): 20.0}, eta={EdgeID("e0"): 0.5}),
        residual=residual,
        gate=gate,
        danger_edges=frozenset({EdgeID("e1")}),
        zone_edges=frozenset({EdgeID("e0"), EdgeID("e1"), EdgeID("e2")}),
        flow={"e0|A_TO_B": 20.0, "e1|A_TO_B": 20.0},
        direction=_all_directions(arc_model),
        importance={},
        outflow_averages={},
        is_open=True,
    )
    # 鎖の上流 e0 は閉じるとノードが孤立するため CLOSE 不可 → LIMIT へ格下げ
    assert len(got) == 1
    assert got[0].edge_id == EdgeID("e0")
    assert got[0].action == RestrictionAction.LIMIT
    assert got[0].limit_value == pytest.approx(40.0)  # s_obs/η = 20/0.5


def _limit_on_feeder(
    *, gain: float, outflow_average: float | None, v_obs: dict[EdgeID, float]
) -> tuple[RestrictionProposal, ...]:
    from flow_control.optimization.restriction import build_restriction_proposals

    arc_model = _chain_arc_model()
    zone = frozenset({EdgeID("e0"), EdgeID("e1"), EdgeID("e2")})
    inputs = _inputs(
        s_obs={EdgeID("e0"): 20.0 * gain, EdgeID("e1"): 30.0},
        s_bar={EdgeID("e0"): 10.0 * gain, EdgeID("e1"): 10.0},
        eta={EdgeID("e0"): 0.5, EdgeID("e1"): 0.5},
        v_obs={edge: value * gain for edge, value in v_obs.items()},
    )
    residual = assess_residual(
        inputs,
        zone_edges=zone,
        tau_zone=3.0,
        flow={},
        arc_keys_of_edge={},
        undrainable=frozenset(),
        tau_danger_threshold=1.0,
    )
    gate = evaluate_detour_gate(
        inputs,
        detour_edges=frozenset(),
        k_effective=0,
        flow={},
        arc_keys_of_edge={},
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=1.0,
    )
    return build_restriction_proposals(
        arc_model,
        inputs,
        residual=residual,
        gate=gate,
        danger_edges=frozenset({EdgeID("e1")}),
        zone_edges=zone,
        flow={"e0|A_TO_B": 20.0, "e1|A_TO_B": 20.0},
        direction=_all_directions(arc_model),
        importance={},
        outflow_averages={} if outflow_average is None else {EdgeID("e0"): outflow_average * gain},
        is_open=True,
    )


@pytest.mark.parametrize("gain", [0.5, 1.0, 2.0])
@pytest.mark.parametrize(
    ("outflow_average", "base_limit", "ratio"),
    [(12.0, 12.0, 0.75), (None, 40.0, 2.5)],
    ids=["measured_outflow", "drain_bound"],
)
def test_limit_ratio_cancels_the_gain_of_the_restricted_edge(
    gain: float, outflow_average: float | None, base_limit: float, ratio: float
):
    from flow_control.optimization.results import RestrictionAction

    v_obs = {EdgeID("e0"): 16.0, EdgeID("e1"): 40.0}
    scaled = _limit_on_feeder(gain=gain, outflow_average=outflow_average, v_obs=v_obs)

    assert [(p.edge_id, p.action) for p in scaled] == [(EdgeID("e0"), RestrictionAction.LIMIT)]
    assert scaled[0].limit_value == pytest.approx(gain * base_limit)
    assert scaled[0].limit_ratio == pytest.approx(ratio)


@pytest.mark.parametrize(
    "v_obs",
    [{}, {EdgeID("e0"): 0.0, EdgeID("e1"): 40.0}],
    ids=["unobserved", "zero_flow"],
)
def test_limit_ratio_absent_without_observed_flow_on_the_restricted_edge(
    v_obs: dict[EdgeID, float],
):
    got = _limit_on_feeder(gain=1.0, outflow_average=12.0, v_obs=v_obs)

    assert got[0].limit_value == pytest.approx(12.0)
    assert got[0].limit_ratio is None


def test_build_restriction_quiet_when_gate_closed():
    from flow_control.optimization.restriction import build_restriction_proposals

    arc_model = _chain_arc_model()
    residual = assess_residual(
        _inputs(),
        zone_edges=frozenset({EdgeID("e1")}),
        tau_zone=3.0,
        flow={},
        arc_keys_of_edge={},
        undrainable=frozenset(),
        tau_danger_threshold=1.0,
    )
    # 迂回が足りている（k=2・使用中・安全）ならゲートは開かない
    gate = evaluate_detour_gate(
        _inputs(),
        detour_edges=frozenset({_E_D1, _E_D2}),
        k_effective=2,
        flow={"e_d1|A_TO_B": 18.0, "e_d2|A_TO_B": 18.0},
        arc_keys_of_edge=_ARC_KEYS,
        triggered_edges=frozenset(),
        watched_edges=frozenset(),
        tau_danger_threshold=2.0,
    )
    assert not gate.insufficient
    got = build_restriction_proposals(
        arc_model,
        _inputs(),
        residual=residual,
        gate=gate,
        danger_edges=frozenset({EdgeID("e1")}),
        zone_edges=frozenset({EdgeID("e0"), EdgeID("e1")}),
        flow={},
        direction=_all_directions(arc_model),
        importance={},
        outflow_averages={},
        is_open=True,
    )
    assert got == ()


def test_resume_released_when_no_longer_restricted():
    from flow_control.optimization.restriction import build_resume_proposals
    from flow_control.optimization.results import (
        OptimizationResult,
        RestrictionAction,
        RestrictionProposal,
        RestrictionReason,
    )

    previous = OptimizationResult(
        restriction_proposal=(
            RestrictionProposal(
                edge_id=EdgeID("e0"),
                action=RestrictionAction.LIMIT,
                limit_value=10.0,
                reason=RestrictionReason.RESIDUAL_TAU,
            ),
            RestrictionProposal(
                edge_id=EdgeID("e9"),
                action=RestrictionAction.CLOSE,
                limit_value=None,
                reason=RestrictionReason.PUNCTURE,
            ),
        )
    )
    got = build_resume_proposals(previous, still_restricted=frozenset({EdgeID("e0")}))
    # e0 はまだ制限中なので RESUME しない。e9 のみ解除
    assert [p.edge_id.value for p in got] == ["e9"]
    assert got[0].action == RestrictionAction.RESUME


def test_resume_empty_without_previous():
    from flow_control.optimization.restriction import build_resume_proposals

    assert build_resume_proposals(None, still_restricted=frozenset()) == ()


def test_measured_outflow_and_its_ratio_sum_both_directions_of_the_restricted_edge():
    from datetime import UTC, datetime, timedelta

    from flow_control.domain import (
        CurrentDirection,
        DirectionConstraint,
        Edge,
        FlowDirection,
        Graph,
        NodeID,
        ObservationType,
    )
    from flow_control.domain.history import ArcWindowSeries, HistoryDigest
    from flow_control.optimization.optimizer import _outflow_averages

    edge = Edge(
        EdgeID("e0"),
        NodeID("b0"),
        NodeID("n1"),
        DirectionConstraint.BIDIRECTIONAL_PRIOR,
        CurrentDirection.BIDIRECTIONAL,
        True,
        ObservationType.VECTOR,
    )
    times = tuple(datetime(2026, 7, 20, tzinfo=UTC) + timedelta(minutes=i) for i in range(3))
    history = HistoryDigest(
        window_series=(
            ArcWindowSeries(
                EdgeID("e0"),
                directional_flow_samples=(
                    (FlowDirection.A_TO_B, tuple((t, 10.0) for t in times)),
                    (FlowDirection.B_TO_A, tuple((t, 2.0) for t in times)),
                ),
            ),
        )
    )

    outflow = _outflow_averages(history, Graph(edges=(edge,)))[EdgeID("e0")]
    got = _limit_on_feeder(
        gain=1.0, outflow_average=outflow, v_obs={EdgeID("e0"): 12.0, EdgeID("e1"): 40.0}
    )

    assert got[0].limit_value == pytest.approx(12.0)
    assert got[0].limit_ratio == pytest.approx(1.0)
