"""INFEASIBLE 時の二段フォールバック（方向固定 LP → 前回結果コピー）"""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from flow_control.detour_routing import DetourResult
from flow_control.domain import (
    ArcFlow,
    ArcHistoryStat,
    ArcStagnation,
    Boundary,
    BoundaryDirection,
    CurrentDirection,
    DirectionConstraint,
    Edge,
    EdgeID,
    FlowDirection,
    Graph,
    HistoryDigest,
    Node,
    NodeID,
    NodeKind,
    Observations,
    ObservationType,
)
from flow_control.domain.element_state import assess_elements
from flow_control.forecasting import ForecastResult, ODDemand
from flow_control.forecasting.sensitivity import ArcFlowSensitivity
from flow_control.forecasting.validation import NodeConfidence
from flow_control.optimization import (
    DirectionProposal,
    ImportanceDirection,
    ObjectiveValues,
    OptimizationMode,
    OptimizationResult,
    ProposedDirection,
    ResolvedConfig,
    RouteImportance,
    SolverStatus,
)
from flow_control.optimization import optimize as optimize_with_states

_OBS_AT = datetime(2026, 6, 18, tzinfo=UTC)
_N1, _N2 = NodeID("n1"), NodeID("n2")
_E1 = EdgeID("e1")


def optimize(graph, observations, forecast_result, detour_result, history_digest, **kwargs):
    return optimize_with_states(
        graph,
        observations,
        forecast_result,
        detour_result,
        history_digest,
        element_states=assess_elements(
            graph, observations, history_digest, observations.observed_at
        ),
        **kwargs,
    )


def _graph_oneway() -> Graph:
    # 2 境界ノードを一方通行で結ぶ。n2→n1 が存在せず境界連結性を満たせない
    return Graph(
        nodes=(
            Node(
                _N1,
                NodeKind.GOAL,
                boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
                enabled=True,
            ),
            Node(
                _N2,
                NodeKind.GOAL,
                boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
                enabled=True,
            ),
        ),
        edges=(
            Edge(
                _E1,
                _N1,
                _N2,
                DirectionConstraint.LEGAL_FIXED_A_TO_B,
                CurrentDirection.A_TO_B,
                enabled=True,
                observation_type=ObservationType.VECTOR,
            ),
        ),
    )


def _forecast(origin: NodeID, destination: NodeID) -> ForecastResult:
    return ForecastResult(
        od_matrix=(ODDemand(origin, destination, 5.0),),
        node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
        arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
    )


def _history() -> HistoryDigest:
    return HistoryDigest(arc_stats=(ArcHistoryStat(_E1, baseline_stagnation=10.0),))


def _previous() -> OptimizationResult:
    return OptimizationResult(
        route_importance=(RouteImportance(_E1, ImportanceDirection.A_TO_B, 0.7),),
        direction_proposal=(DirectionProposal(_E1, ProposedDirection.A_TO_B),),
        objective_values=ObjectiveValues(tau_star=1.0, throughput=5.0),
        solver_status=SolverStatus.OPTIMAL,
    )


def test_infeasible_then_lp_relaxation_keeps_current_directions():
    # 境界連結性で MILP は INFEASIBLE。方向固定 LP は需要 n1→n2 を流せて可解
    obs = Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),))
    previous = _previous()
    result = optimize(
        _graph_oneway(),
        obs,
        _forecast(_N1, _N2),
        DetourResult(),
        _history(),
        previous_result=previous,
        config=ResolvedConfig(optimization_mode=OptimizationMode.STRICT),
        seed=1,
        time_limit=30.0,
    )
    assert result.optimization_result.solver_status == SolverStatus.INFEASIBLE
    # 劣化経路の新提案であり、前回結果への差し戻しではない
    assert result.constraint_report.degraded_mode
    assert not result.constraint_report.fallback_to_previous
    # 方向変更は提案しない＝現状維持（KEEP のみ）を明示出力する
    proposals = result.optimization_result.direction_proposal
    assert proposals
    assert all(p.change_type.value == "KEEP" for p in proposals)
    assert len(result.optimization_result.route_importance) == 1


def test_infeasible_lp_also_infeasible_copies_previous():
    # 需要 n2→n1 は一方通行のため固定 LP でも流せず、前回結果を全体コピーする
    obs = Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),))
    previous = _previous()
    result = optimize(
        _graph_oneway(),
        obs,
        _forecast(_N2, _N1),
        DetourResult(),
        _history(),
        previous_result=previous,
        config=ResolvedConfig(optimization_mode=OptimizationMode.STRICT),
        seed=1,
        time_limit=30.0,
    )
    assert result.optimization_result.solver_status == SolverStatus.INFEASIBLE
    # 前回結果への差し戻し（劣化モードかつ差し戻しの両方が立つ）
    assert result.constraint_report.fallback_to_previous
    assert result.constraint_report.degraded_mode
    # 前回の重要度・方向提案がそのままコピーされる
    assert result.optimization_result.route_importance == previous.route_importance
    assert result.optimization_result.direction_proposal == previous.direction_proposal


def test_infeasible_no_previous_returns_empty_proposals():
    obs = Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),))
    result = optimize(
        _graph_oneway(),
        obs,
        _forecast(_N2, _N1),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(optimization_mode=OptimizationMode.STRICT),
        seed=1,
        time_limit=30.0,
    )
    assert result.optimization_result.solver_status == SolverStatus.INFEASIBLE
    assert result.optimization_result.route_importance == ()
    assert result.optimization_result.direction_proposal == ()


def _graph_narrow_corridor(capacity: float) -> Graph:
    # n1(境界) --e1(低容量)--> n2(境界)。双方向だが e1 の容量が需要に足りない
    return Graph(
        nodes=(
            Node(
                _N1,
                NodeKind.GOAL,
                boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
                enabled=True,
            ),
            Node(
                _N2,
                NodeKind.GOAL,
                boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
                enabled=True,
            ),
        ),
        edges=(
            Edge(
                _E1,
                _N1,
                _N2,
                DirectionConstraint.BIDIRECTIONAL_PRIOR,
                CurrentDirection.BIDIRECTIONAL,
                enabled=True,
                observation_type=ObservationType.VECTOR,
                capacity_hint=capacity,
            ),
        ),
    )


def _danger_corridor(danger_flow_capacity: float) -> Graph:
    corridor = _graph_narrow_corridor(capacity=100.0)
    edge = replace(corridor.edges[0], danger_flag=True, danger_flow_capacity=danger_flow_capacity)
    return replace(corridor, edges=(edge,))


def _overflow_result(graph: Graph):
    return optimize(
        graph,
        Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),)),
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, 50.0),),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )


def test_unavoidable_capacity_hint_overflow_keeps_the_lightweight_solution():
    result = _overflow_result(_graph_narrow_corridor(capacity=5.0))

    opt = result.optimization_result
    assert opt.solver_status == SolverStatus.LIGHTWEIGHT
    assert result.constraint_report.relaxed_capacity_hints == (_E1,)
    assert result.constraint_report.lp_fallback is None
    assert not result.constraint_report.degraded_mode
    assert any(ri.importance > 0.0 for ri in opt.route_importance)
    assert opt.objective_values.tau_star < 1.0


def test_danger_capacity_overflow_falls_back_with_slack_not_empty():
    corridor = _graph_narrow_corridor(capacity=100.0)
    edge = replace(corridor.edges[0], danger_flag=True, danger_flow_capacity=5.0)
    result = _overflow_result(replace(corridor, edges=(edge,)))

    opt = result.optimization_result
    assert opt.solver_status == SolverStatus.INFEASIBLE
    assert result.constraint_report.degraded_mode
    assert result.constraint_report.relaxed_capacity_hints == ()
    assert not result.constraint_report.fallback_to_previous
    assert any(ri.importance > 0.0 for ri in opt.route_importance)


@pytest.mark.parametrize(
    ("graph", "overload"),
    [(_graph_narrow_corridor(capacity=5.0), False), (_danger_corridor(5.0), True)],
    ids=["capacity-hint", "danger-flow-capacity"],
)
def test_only_danger_capacity_overflow_proposes_overload_limit(graph, overload):
    from flow_control.optimization import RestrictionAction, RestrictionReason

    obs = Observations(
        observed_at=_OBS_AT,
        arc_flows=(ArcFlow(_E1, FlowDirection.A_TO_B, 20.0),),
        arc_stagnations=(ArcStagnation(_E1, 30.0),),
    )
    result = optimize(
        graph,
        obs,
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, 50.0),),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(restriction_proposal_enabled=True, tau_danger_threshold=1.5),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )
    rp = result.optimization_result.restriction_proposal
    assert (
        any(
            p.edge_id == _E1
            and p.action == RestrictionAction.LIMIT
            and p.reason == RestrictionReason.OVERLOAD
            and p.limit_value == 5.0
            and p.limit_ratio == 0.25
            for p in rp
        )
        == overload
    )


def test_capacity_overflow_no_limit_when_restriction_disabled():
    """機能2 が無効なら過需要でも LIMIT は出ない（ノーハーム既定の維持）。"""
    obs = Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),))
    result = optimize(
        _graph_narrow_corridor(capacity=5.0),
        obs,
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, 50.0),),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )
    assert result.optimization_result.restriction_proposal == ()


def test_capacity_slack_not_used_when_feasible():
    """容量内に収まる需要ではスラックが立たず、通常解（LIGHTWEIGHT）で返る。"""
    obs = Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),))
    result = optimize(
        _graph_narrow_corridor(capacity=100.0),
        obs,
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, 50.0),),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )
    assert result.optimization_result.solver_status == SolverStatus.LIGHTWEIGHT
    assert not result.constraint_report.fallback_to_previous


def test_relaxed_capacity_hint_resumes_a_previous_overload_limit():
    from flow_control.optimization import (
        RestrictionAction,
        RestrictionProposal,
        RestrictionReason,
    )

    previous = OptimizationResult(
        restriction_proposal=(
            RestrictionProposal(_E1, RestrictionAction.LIMIT, 5.0, RestrictionReason.OVERLOAD),
        ),
        solver_status=SolverStatus.LIGHTWEIGHT,
    )
    result = optimize(
        _graph_narrow_corridor(capacity=5.0),
        Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),)),
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, 50.0),),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=previous,
        config=ResolvedConfig(restriction_proposal_enabled=True, tau_danger_threshold=100.0),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )

    assert result.constraint_report.relaxed_capacity_hints == (_E1,)
    assert [
        (p.edge_id, p.action, p.reason) for p in result.optimization_result.restriction_proposal
    ] == [(_E1, RestrictionAction.RESUME, RestrictionReason.OVERLOAD)]


@pytest.mark.parametrize("demand", [50.0, 70.0])
def test_scalar_edge_raises_the_hint_past_the_puncture_without_overload_limits(demand):
    from flow_control.domain import ArcScalarFlow
    from flow_control.optimization import RestrictionReason

    corridor = _graph_narrow_corridor(capacity=60.0)
    edge = replace(corridor.edges[0], observation_type=ObservationType.SCALAR)
    result = optimize(
        replace(corridor, edges=(edge,)),
        Observations(
            observed_at=_OBS_AT,
            arc_scalar_flows=(ArcScalarFlow(_E1, 20.0),),
            arc_stagnations=(ArcStagnation(_E1, 30.0),),
        ),
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, demand),),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(restriction_proposal_enabled=True, tau_danger_threshold=100.0),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )

    assert result.optimization_result.solver_status == SolverStatus.LIGHTWEIGHT
    assert result.constraint_report.relaxed_capacity_hints == (_E1,)
    overloads = [
        p.limit_value
        for p in result.optimization_result.restriction_proposal
        if p.reason == RestrictionReason.OVERLOAD
    ]
    assert overloads == []


@pytest.mark.parametrize(
    "graph",
    [_graph_narrow_corridor(capacity=5.0), _danger_corridor(5.0)],
    ids=["relaxed-hint", "degraded"],
)
def test_overload_limit_is_not_proposed_without_the_danger_threshold(graph):
    result = optimize(
        graph,
        Observations(
            observed_at=_OBS_AT,
            arc_flows=(ArcFlow(_E1, FlowDirection.A_TO_B, 20.0),),
            arc_stagnations=(ArcStagnation(_E1, 30.0),),
        ),
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, 50.0),),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(restriction_proposal_enabled=True),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )

    assert result.optimization_result.restriction_proposal == ()


def _two_way_result(graph: Graph):
    return optimize(
        graph,
        Observations(observed_at=_OBS_AT, arc_stagnations=(ArcStagnation(_E1, 30.0),)),
        ForecastResult(
            od_matrix=(ODDemand(_N1, _N2, 3.0), ODDemand(_N2, _N1, 3.0)),
            node_confidence=(NodeConfidence(_N1, 1.0), NodeConfidence(_N2, 1.0)),
            arc_flow_sensitivity=(ArcFlowSensitivity(_E1, 0.5),),
        ),
        DetourResult(),
        _history(),
        previous_result=None,
        config=ResolvedConfig(restriction_proposal_enabled=True, tau_danger_threshold=1.5),
        seed=1,
        time_limit=30.0,
        triggered_edges=(_E1,),
    )


def test_danger_flow_capacity_bounds_the_sum_of_both_directions():
    from flow_control.optimization import RestrictionAction, RestrictionReason

    result = _two_way_result(_danger_corridor(5.0))

    assert result.optimization_result.solver_status == SolverStatus.INFEASIBLE
    assert result.constraint_report.degraded_mode
    assert [
        (p.edge_id, p.action, p.limit_value, p.reason)
        for p in result.optimization_result.restriction_proposal
    ] == [(_E1, RestrictionAction.LIMIT, 5.0, RestrictionReason.OVERLOAD)]


def test_danger_flow_capacity_admits_both_directions_within_the_sum():
    result = _two_way_result(_danger_corridor(6.0))

    assert result.optimization_result.solver_status == SolverStatus.LIGHTWEIGHT
    assert not result.constraint_report.degraded_mode
