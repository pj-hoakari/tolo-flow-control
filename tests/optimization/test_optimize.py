"""統合・ゴールデンテスト（手計算例の再現含む）"""

import time
from dataclasses import replace
from datetime import UTC

import pytest

import flow_control.optimization.optimizer as optimizer_module
from flow_control.detour_routing import DetourPath, DetourResult, DetourSet
from flow_control.domain import (
    ArcFlow,
    ConfidenceFlag,
    FlowDirection,
    Mode,
    Observations,
)
from flow_control.domain.element_state import assess_elements
from flow_control.optimization import (
    ImportanceDirection,
    OptimizationMode,
    Phase2Status,
    ProposedDirection,
    ResolvedConfig,
    SolverStatus,
)
from flow_control.optimization import optimize as optimize_with_states
from flow_control.optimization.model import ArcSolution, PhaseResult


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


def _importance_of(opt_result, edge_value):
    return [ri for ri in opt_result.route_importance if ri.edge_id.value == edge_value]


def test_worked_example_reproduces_golden_values(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
    config,
):
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=config,
        seed=1,
        time_limit=30.0,
    )
    opt = result.optimization_result

    assert opt.solver_status == SolverStatus.OPTIMAL
    assert result.solver_stats.phase2_status == Phase2Status.OPTIMAL
    # τ* = (30 - 0.5*12) / (10 + ε0) ≈ 2.4、スループット = f_e12 + f_e23 + f_e13 = 24
    # （正規化の分母にゼロ除算回避の ε0 を含むため厳密には 2.4 のわずか下）
    assert opt.objective_values.tau_star == pytest.approx(2.4, abs=1e-3)
    assert opt.objective_values.throughput == pytest.approx(24.0, abs=1e-6)

    # 重要度（迂回候補加重あり・既定）: 起点 e12 の再誘導対象量 12 が
    # 迂回路 e13→e23 へ加算され、迂回路を構成するエッジが誘導対象として現れる
    (e12,) = _importance_of(opt, "e12")
    (e13,) = _importance_of(opt, "e13")
    e23 = {ri.direction: ri.importance for ri in _importance_of(opt, "e23")}
    assert e12.importance == pytest.approx(0.5, abs=1e-3)
    assert e13.importance == pytest.approx(0.5, abs=1e-3)
    assert e23 == {
        ImportanceDirection.A_TO_B: pytest.approx(0.5, abs=1e-3),
        ImportanceDirection.B_TO_A: pytest.approx(0.5, abs=1e-3),
    }
    assert e12.direction == ImportanceDirection.A_TO_B
    assert e13.direction == ImportanceDirection.A_TO_B

    # 採用迂回パス: 加重割当を受けた e13→e23 が起点 e12 の迂回としてパス出力される
    assert len(opt.detour_paths) == 1
    assert opt.detour_paths[0].origin_edge_id.value == "e12"
    assert tuple(e.value for e in opt.detour_paths[0].edge_ids) == ("e13", "e23")
    assert opt.detour_paths[0].confidence == pytest.approx(1.0)
    assert result.detour_paths_used == 0

    # 方向提案は全エッジ双方向のまま
    for dp in opt.direction_proposal:
        assert dp.proposed_direction == ProposedDirection.BIDIRECTIONAL
        assert dp.confidence == 1.0

    assert result.constraint_report.local_reachability_satisfied
    assert result.constraint_report.boundary_reachability_satisfied
    assert not result.constraint_report.fallback_to_previous
    assert opt.solved_at == worked_example_observations.observed_at
    assert opt.seed == 1


def test_worked_example_importance_without_detour_emphasis(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
):
    # 迂回候補加重を無効化すると素の正規化 w = f_e / max f_e に戻る
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(
            optimization_mode=OptimizationMode.STRICT,
            detour_importance_weight=0.0,
        ),
        seed=1,
        time_limit=30.0,
    )
    opt = result.optimization_result

    (e12,) = _importance_of(opt, "e12")
    (e23,) = _importance_of(opt, "e23")
    assert e12.importance == pytest.approx(1.0, abs=1e-3)
    assert e23.importance == pytest.approx(1.0, abs=1e-3)
    assert _importance_of(opt, "e13") == []


def test_strict_phases_share_remaining_deadline(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
    monkeypatch,
):
    clock = [100.0]
    limits = []

    def monotonic() -> float:
        return clock[0]

    def solution(built) -> ArcSolution:
        return ArcSolution(
            flow={arc.key: 0.0 for arc in built.arc_model.arcs},
            direction={arc.key: 1 for arc in built.arc_model.arcs},
            tau=0.0,
        )

    def phase1(built, time_limit, _seed, _mip_rel_gap=0.0):
        limits.append(("phase1", time_limit))
        clock[0] += 2.0
        return PhaseResult(SolverStatus.OPTIMAL, solution(built), 0.0)

    def phase2(built, _tau_star, _throughput_arcs, _epsilon, time_limit, _seed, _mip_rel_gap=0.0):
        limits.append(("phase2", time_limit))
        return PhaseResult(SolverStatus.OPTIMAL, solution(built), 0.0)

    monkeypatch.setattr(time, "monotonic", monotonic)
    monkeypatch.setattr(optimizer_module, "solve_phase1", phase1)
    monkeypatch.setattr(optimizer_module, "solve_phase2", phase2)
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(optimization_mode=OptimizationMode.STRICT),
        seed=1,
        time_limit=10.0,
    )

    assert result.optimization_result.solver_status is SolverStatus.OPTIMAL
    assert limits == [("phase1", 10.0), ("phase2", 8.0)]


def test_strict_fallback_receives_remaining_deadline(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
    monkeypatch,
):
    clock = [100.0]
    fallback_limits = []

    def monotonic() -> float:
        return clock[0]

    def phase1(_built, _time_limit, _seed, _mip_rel_gap=0.0):
        clock[0] += 3.0
        return PhaseResult(SolverStatus.INFEASIBLE, None, 0.0)

    def fallback(*args, **_kwargs):
        fallback_limits.append(args[8])
        return optimizer_module._empty_result(
            SolverStatus.INFEASIBLE, worked_example_observations.observed_at, 1, 0
        )

    monkeypatch.setattr(time, "monotonic", monotonic)
    monkeypatch.setattr(optimizer_module, "solve_phase1", phase1)
    monkeypatch.setattr(optimizer_module, "_fallback", fallback)
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(optimization_mode=OptimizationMode.STRICT),
        seed=1,
        time_limit=10.0,
    )

    assert result.optimization_result.solver_status is SolverStatus.INFEASIBLE
    assert fallback_limits == [7.0]


def test_big_m_factor_does_not_change_solution(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
):
    # 非循環制約により、Big-M を大きくしても解は循環で膨張しない
    # （Big-M は厳密モード MILP の z 制約でのみ使われる。基本モードの配分 LP は
    #   バイナリゼロで Big-M 自体を持たない）
    from flow_control.optimization import OptimizationMode, ResolvedConfig

    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(optimization_mode=OptimizationMode.STRICT, big_m_factor=100.0),
        seed=1,
        time_limit=30.0,
    )
    assert result.optimization_result.objective_values.tau_star == pytest.approx(2.4, abs=1e-3)
    assert result.optimization_result.objective_values.throughput == pytest.approx(24.0, abs=1e-6)


def test_lightweight_residual_tau_is_conservative(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
):
    """基本モードの近似残留 τ は厳密最小値（2.4）以上＝循環による人工解が出ない。

    配分 LP はバイナリゼロの min-cost 透過配分なので、τ を直接最小化する厳密
    モードより残留 τ は大きくなりうるが、下回る（フローを循環で水増しして
    停滞を見かけ上排出する）ことはない。
    """
    from flow_control.optimization import ResolvedConfig

    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
    )
    assert result.optimization_result.solver_status == SolverStatus.LIGHTWEIGHT
    assert result.optimization_result.objective_values.tau_star >= 2.4 - 1e-3


def test_phase2_skipped_when_no_throughput_targets(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_history,
    config,
):
    # 迂回路・オペレータ指定ルートが無ければ Phase 2 はスキップされる
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        DetourResult(),  # P = ∅
        worked_example_history,
        previous_result=None,
        config=config,
        seed=1,
        time_limit=30.0,
    )
    assert result.solver_stats.phase2_status == Phase2Status.SKIPPED
    # Phase 1 単独でも τ* は変わらない
    assert result.optimization_result.objective_values.tau_star == pytest.approx(2.4, abs=1e-3)
    # スループット対象集合が空のときは 0 ではなく None（対象なし）を報告する
    assert result.optimization_result.objective_values.throughput is None
    assert result.solver_stats.throughput is None


def test_deterministic_across_runs(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
    config,
):
    results = [
        optimize(
            worked_example_graph,
            worked_example_observations,
            worked_example_forecast,
            worked_example_detour,
            worked_example_history,
            previous_result=None,
            config=config,
            seed=7,
            time_limit=30.0,
        ).optimization_result
        for _ in range(3)
    ]
    assert results[0] == results[1] == results[2]


def test_closed_mode_has_no_boundary_control(
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
    config,
):
    # 境界ノードを持たないグラフ（Closed モード）では境界制御を出さない
    from flow_control.domain import (
        CurrentDirection,
        DirectionConstraint,
        Edge,
        EdgeID,
        Graph,
        Node,
        NodeID,
        NodeKind,
        ObservationType,
    )

    n1, n2, n3 = NodeID("n1"), NodeID("n2"), NodeID("n3")

    def mk(eid, a, b):
        return Edge(
            EdgeID(eid),
            a,
            b,
            DirectionConstraint.BIDIRECTIONAL_PRIOR,
            CurrentDirection.BIDIRECTIONAL,
            True,
            ObservationType.VECTOR,
        )

    closed_graph = Graph(
        nodes=(
            Node(n1, NodeKind.GOAL, enabled=True),
            Node(n2, NodeKind.TRANSIT_ONLY, enabled=True),
            Node(n3, NodeKind.GOAL, enabled=True),
        ),
        edges=(mk("e12", n1, n2), mk("e23", n2, n3), mk("e13", n1, n3)),
    )
    result = optimize(
        closed_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=config,
        seed=1,
        time_limit=30.0,
        mode=Mode.CLOSED,
    )
    assert result.optimization_result.boundary_control == ()
    # Closed モードでも τ 最適化は成立する
    assert result.optimization_result.solver_status == SolverStatus.OPTIMAL


def test_lightweight_is_default_and_reports_baseline_stats(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
):
    """設計 v0 の既定は current 方向を使う軽量配分である。"""
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
        triggered_edges=(),
        triggered_nodes=(),
    )

    assert result.optimization_result.solver_status == SolverStatus.LIGHTWEIGHT
    assert result.solver_stats.phase1_status == SolverStatus.LIGHTWEIGHT
    assert result.solver_stats.assign_lp_ms >= 0
    assert result.solver_stats.greedy_iterations == 0
    assert result.solver_stats.zones_processed == 0
    # phase1_ms は互換フィールドとして「構築＋配分 LP 求解の合計」を格納する
    assert result.solver_stats.phase1_ms == (
        result.solver_stats.build_ms + result.solver_stats.assign_lp_ms
    )
    assert not result.solver_stats.greedy_truncated
    assert ResolvedConfig().optimization_mode == OptimizationMode.LIGHTWEIGHT


def test_lightweight_zone_greedy_processes_trigger_zone(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
):
    """トリガーがあればゾーンが構成される。容量のヒントがなければ一方通行化の候補はない。"""
    from flow_control.domain import EdgeID

    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
        triggered_edges=(EdgeID("e12"),),
        triggered_nodes=(),
    )

    assert result.optimization_result.solver_status == SolverStatus.LIGHTWEIGHT
    assert result.solver_stats.zones_processed == 1
    assert result.solver_stats.greedy_iterations == 0
    assert not result.solver_stats.localization_capped
    # 候補が採用されない場合はベースライン（近似残留 τ）に一致する
    assert result.optimization_result.objective_values.tau_star >= 0.0
    assert result.constraint_report.local_reachability_satisfied


def test_zone_net_supply_folds_crossing_flows():
    """横断アークの固定フローが純供給へ正しい符号で畳み込まれる。"""
    from flow_control.domain import (
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        EdgeID,
        Graph,
        Node,
        NodeID,
        NodeKind,
        ObservationType,
    )
    from flow_control.optimization.arcs import build_arc_model
    from flow_control.optimization.model import Commodity
    from flow_control.optimization.optimizer import _zone_net_supply

    def node(name, boundary=False):
        return Node(
            node_id=NodeID(name),
            kind=NodeKind.GOAL if boundary else NodeKind.TRANSIT_ONLY,
            boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True) if boundary else None,
            enabled=True,
        )

    def edge(name, a, b):
        return Edge(
            edge_id=EdgeID(name),
            endpoint_a=NodeID(a),
            endpoint_b=NodeID(b),
            direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
            current_direction=CurrentDirection.BIDIRECTIONAL,
            enabled=True,
            observation_type=ObservationType.VECTOR,
        )

    # a - b - c の鎖。ゾーンは {b, c}（エッジ e_bc のみ）。e_ab は横断アーク
    graph = Graph(
        nodes=(node("a", boundary=True), node("b"), node("c", boundary=True)),
        edges=(edge("e_ab", "a", "b"), edge("e_bc", "b", "c")),
    )
    arc_model = build_arc_model(graph)
    commodities = (Commodity(index=0, origin=NodeID("b"), destination=NodeID("c"), demand=4.0),)
    # ベースライン: a→b に 3.0 流入（横断）
    flow = {"e_ab|A_TO_B": 3.0}
    supply = _zone_net_supply(
        arc_model,
        commodities,
        frozenset({EdgeID("e_bc")}),
        frozenset({NodeID("b"), NodeID("c")}),
        flow,
    )
    # b: OD 起点 +4.0、横断流入 +3.0 → 7.0。c: OD 終点 −4.0
    assert supply[NodeID("b")] == 7.0
    assert supply[NodeID("c")] == -4.0


def test_demand_all_cut_is_diagnosed(
    worked_example_graph,
    worked_example_observations,
    worked_example_detour,
    worked_example_history,
):
    """総需要が 0 で OD が全カットされたことが統計に顕在化する。"""
    from flow_control.domain import NodeID
    from flow_control.forecasting import ForecastResult, ODDemand

    tiny = ForecastResult(
        od_matrix=(ODDemand(NodeID("n1"), NodeID("n3"), 0.0),),
    )
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        tiny,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
    )
    st = result.solver_stats
    assert st.od_pairs_input == 1
    assert st.commodities_used == 0
    assert st.demand_all_cut
    # 需要が全カットされた解は全エッジで重要度 0（実質空の提案）
    assert all(ri.importance == 0.0 for ri in result.optimization_result.route_importance)


def test_demand_diagnostics_on_normal_run(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
):
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
    )
    st = result.solver_stats
    assert st.od_pairs_input > 0
    assert st.commodities_used > 0
    assert not st.demand_all_cut


def test_lightweight_budget_exhaustion_returns_timeout(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
):
    from flow_control.domain import EdgeID

    result = optimize(
        worked_example_graph,
        worked_example_observations,
        worked_example_forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        # ベースラインの構築＋求解だけで確実に使い切る極小予算
        time_limit=1e-6,
        triggered_edges=(EdgeID("e12"),),
        triggered_nodes=(),
    )

    assert result.optimization_result.solver_status == SolverStatus.TIMEOUT
    assert not result.optimization_result.route_importance


def test_congestion_increment_spreads_across_equal_cost_parallel_routes():
    """等コストの並列ルートがあるとき配分が 1 本へ集中せず分散する。"""
    from datetime import datetime

    from flow_control.domain import (
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        EdgeID,
        Graph,
        HistoryDigest,
        Node,
        NodeID,
        NodeKind,
        Observations,
        ObservationType,
    )
    from flow_control.forecasting import ForecastResult, ODDemand

    def node(name, kind=NodeKind.TRANSIT_ONLY, boundary=False):
        return Node(
            NodeID(name),
            kind,
            boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True) if boundary else None,
            enabled=True,
        )

    def edge(eid, a, b):
        return Edge(
            edge_id=EdgeID(eid),
            endpoint_a=NodeID(a),
            endpoint_b=NodeID(b),
            direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
            current_direction=CurrentDirection.BIDIRECTIONAL,
            enabled=True,
            observation_type=ObservationType.VECTOR,
        )

    # src -(north)- dst と src -(south)- dst の完全に等コストな 2 経路
    graph = Graph(
        nodes=(
            node("src", NodeKind.GOAL, boundary=True),
            node("north"),
            node("south"),
            node("dst", NodeKind.GOAL, boundary=True),
        ),
        edges=(
            edge("e_n_in", "src", "north"),
            edge("e_n_out", "north", "dst"),
            edge("e_s_in", "src", "south"),
            edge("e_s_out", "south", "dst"),
        ),
    )
    forecast = ForecastResult(od_matrix=(ODDemand(NodeID("src"), NodeID("dst"), 30.0),))
    observations = Observations(observed_at=datetime(2026, 6, 18, tzinfo=UTC))

    def run(increment: float, detour: DetourResult | None = None):
        return optimize(
            graph,
            observations,
            forecast,
            detour or DetourResult(),
            HistoryDigest(),
            previous_result=None,
            config=ResolvedConfig(congestion_increment=increment),
            seed=1,
            time_limit=30.0,
        )

    spread = run(0.2)
    concentrated = run(0.0)

    def used(result) -> set[str]:
        return {
            ri.edge_id.value
            for ri in result.optimization_result.route_importance
            if ri.importance > 0.0
        }

    # 逓増ありでは両系統が使われる
    assert {"e_n_in", "e_n_out", "e_s_in", "e_s_out"} <= used(spread)
    # 逓増なしでは片系統のみ（min-cost はタイブレークで 1 本に寄せる）
    assert len(used(concentrated)) < 4

    around_north_in = DetourResult(
        detour_sets=(
            DetourSet(
                EdgeID("e_n_in"),
                (NodeID("src"), NodeID("north")),
                (
                    DetourPath((EdgeID("e_n_in"),), 1.0, True),
                    DetourPath(
                        (EdgeID("e_s_in"), EdgeID("e_s_out"), EdgeID("e_n_out")), 3.0, False
                    ),
                ),
                1,
            ),
        )
    )
    assert run(0.2, around_north_in).detour_paths_used == 1
    assert run(0.0, around_north_in).detour_paths_used == 0


@pytest.mark.parametrize(("through", "local"), [(60.0, 10.0), (120.0, 40.0), (200.0, 40.0)])
def test_route_importance_does_not_depend_on_the_order_of_the_od_entries(through, local):
    from datetime import datetime

    from devtools import graph_builder
    from flow_control.domain import HistoryDigest, NodeID, Observations
    from flow_control.forecasting import ForecastResult, ODDemand

    graph = graph_builder.get_preset("venue").graph
    od = (
        ODDemand(NodeID("in"), NodeID("out"), through),
        ODDemand(NodeID("in"), NodeID("hallA"), local),
        ODDemand(NodeID("hallB"), NodeID("out"), local / 2),
    )

    def importance(od_matrix):
        result = optimize(
            graph,
            Observations(observed_at=datetime(2026, 6, 18, tzinfo=UTC)),
            ForecastResult(od_matrix=od_matrix),
            DetourResult(),
            HistoryDigest(),
            previous_result=None,
            config=ResolvedConfig(),
            seed=1,
            time_limit=30.0,
        )
        return {
            (ri.edge_id.value, ri.direction): ri.importance
            for ri in result.optimization_result.route_importance
        }

    forward = importance(od)
    backward = importance(od[::-1])
    assert forward.keys() == backward.keys()
    for key, value in forward.items():
        assert backward[key] == pytest.approx(value, abs=1e-4), key


def test_lightweight_solves_when_demand_exceeds_stagnation_on_every_edge(
    worked_example_graph, worked_example_detour, observed_at
):
    from flow_control.domain import (
        ArcHistoryStat,
        ArcStagnation,
        EdgeID,
        HistoryDigest,
        NodeID,
        Observations,
    )
    from flow_control.forecasting import ForecastResult, ODDemand
    from flow_control.forecasting.sensitivity import ArcFlowSensitivity

    edges = tuple(EdgeID(e) for e in ("e12", "e23", "e13"))
    observations = Observations(
        observed_at=observed_at,
        arc_stagnations=tuple(ArcStagnation(e, 1.0) for e in edges),
    )
    history = HistoryDigest(
        arc_stats=tuple(ArcHistoryStat(e, baseline_stagnation=1.0) for e in edges)
    )
    forecast = ForecastResult(
        od_matrix=(ODDemand(NodeID("n1"), NodeID("n3"), 12.0),),
        arc_flow_sensitivity=tuple(ArcFlowSensitivity(e, 1.0) for e in edges),
    )

    result = optimize(
        worked_example_graph,
        observations,
        forecast,
        worked_example_detour,
        history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
    )

    opt = result.optimization_result
    assert opt.solver_status == SolverStatus.LIGHTWEIGHT
    assert opt.objective_values.throughput == pytest.approx(12.0, abs=1e-6)


def test_lightweight_residual_tau_clips_overdrained_edge_to_zero(observed_at):
    from flow_control.domain import (
        ArcHistoryStat,
        ArcStagnation,
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        EdgeID,
        Graph,
        HistoryDigest,
        Node,
        NodeID,
        NodeKind,
        Observations,
        ObservationType,
    )
    from flow_control.forecasting import ForecastResult, ODDemand
    from flow_control.forecasting.sensitivity import ArcFlowSensitivity

    n1, n2, e1 = NodeID("n1"), NodeID("n2"), EdgeID("e1")
    graph = Graph(
        nodes=(
            Node(
                n1,
                NodeKind.GOAL,
                boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
                enabled=True,
            ),
            Node(n2, NodeKind.GOAL, enabled=True),
        ),
        edges=(
            Edge(
                edge_id=e1,
                endpoint_a=n1,
                endpoint_b=n2,
                direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
                current_direction=CurrentDirection.BIDIRECTIONAL,
                enabled=True,
                observation_type=ObservationType.VECTOR,
            ),
        ),
    )
    observations = Observations(observed_at=observed_at, arc_stagnations=(ArcStagnation(e1, 1.0),))
    history = HistoryDigest(arc_stats=(ArcHistoryStat(e1, baseline_stagnation=1.0),))
    forecast = ForecastResult(
        od_matrix=(ODDemand(n1, n2, 12.0),),
        arc_flow_sensitivity=(ArcFlowSensitivity(e1, 1.0),),
    )

    result = optimize(
        graph,
        observations,
        forecast,
        DetourResult(),
        history,
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
    )

    opt = result.optimization_result
    assert opt.solver_status == SolverStatus.LIGHTWEIGHT
    assert opt.objective_values.tau_star == pytest.approx(0.0, abs=1e-6)


def test_restriction_judges_the_observed_stagnation_not_the_flow_routed_through_it(observed_at):
    from flow_control.domain import (
        ArcHistoryStat,
        ArcStagnation,
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        EdgeID,
        Graph,
        HistoryDigest,
        Node,
        NodeID,
        NodeKind,
        Observations,
        ObservationType,
    )
    from flow_control.forecasting import ForecastResult, ODDemand
    from flow_control.forecasting.sensitivity import ArcFlowSensitivity
    from flow_control.optimization import RestrictionReason

    n1, n2, e1 = NodeID("n1"), NodeID("n2"), EdgeID("e1")
    graph = Graph(
        nodes=(
            Node(
                n1,
                NodeKind.GOAL,
                boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
                enabled=True,
            ),
            Node(n2, NodeKind.GOAL, enabled=True),
        ),
        edges=(
            Edge(
                edge_id=e1,
                endpoint_a=n1,
                endpoint_b=n2,
                direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
                current_direction=CurrentDirection.BIDIRECTIONAL,
                enabled=True,
                observation_type=ObservationType.VECTOR,
            ),
        ),
    )

    result = optimize(
        graph,
        Observations(observed_at=observed_at, arc_stagnations=(ArcStagnation(e1, 3.0),)),
        ForecastResult(
            od_matrix=(ODDemand(n1, n2, 12.0),),
            arc_flow_sensitivity=(ArcFlowSensitivity(e1, 1.0),),
        ),
        DetourResult(),
        HistoryDigest(arc_stats=(ArcHistoryStat(e1, baseline_stagnation=1.0),)),
        previous_result=None,
        config=ResolvedConfig(restriction_proposal_enabled=True, tau_danger_threshold=2.0),
        seed=1,
        time_limit=30.0,
        triggered_edges=(e1,),
    )

    assert [(p.edge_id, p.reason) for p in result.optimization_result.restriction_proposal] == [
        (e1, RestrictionReason.RESIDUAL_TAU)
    ]


def test_any_invalid_record_withdraws_the_whole_edge_from_optimization(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
    worked_example_history,
    config,
):
    hot, *others = worked_example_observations.arc_stagnations

    def solve(observations: Observations):
        result = optimize(
            worked_example_graph,
            observations,
            worked_example_forecast,
            worked_example_detour,
            worked_example_history,
            previous_result=None,
            config=config,
            seed=1,
            time_limit=30.0,
            mode=Mode.OPEN,
        )
        return result.solver_stats.tau_star, result.optimization_result.route_importance

    observed = solve(worked_example_observations)
    unobserved = solve(replace(worked_example_observations, arc_stagnations=tuple(others)))
    mixed = solve(
        replace(
            worked_example_observations,
            arc_flows=(
                ArcFlow(hot.edge_id, FlowDirection.A_TO_B, 9.0),
                ArcFlow(hot.edge_id, FlowDirection.B_TO_A, 0.0, ConfidenceFlag.INVALID),
            ),
        )
    )

    assert mixed == unobserved
    assert mixed != observed


def test_restriction_leaves_out_people_the_observed_flow_explains(observed_at):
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
    from flow_control.forecasting import ForecastResult, ODDemand
    from flow_control.forecasting.sensitivity import ArcFlowSensitivity

    n1, n2, e1 = NodeID("n1"), NodeID("n2"), EdgeID("e1")
    graph = Graph(
        nodes=(
            Node(
                n1,
                NodeKind.GOAL,
                boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True),
                enabled=True,
            ),
            Node(n2, NodeKind.GOAL, enabled=True),
        ),
        edges=(
            Edge(
                edge_id=e1,
                endpoint_a=n1,
                endpoint_b=n2,
                direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
                current_direction=CurrentDirection.BIDIRECTIONAL,
                enabled=True,
                observation_type=ObservationType.VECTOR,
            ),
        ),
    )

    result = optimize(
        graph,
        Observations(
            observed_at=observed_at,
            arc_flows=(ArcFlow(e1, FlowDirection.A_TO_B, 12.0),),
            arc_stagnations=(ArcStagnation(e1, 3.0),),
        ),
        ForecastResult(
            od_matrix=(ODDemand(n1, n2, 12.0),),
            arc_flow_sensitivity=(ArcFlowSensitivity(e1, 1.0),),
        ),
        DetourResult(),
        HistoryDigest(
            arc_stats=(ArcHistoryStat(e1, baseline_stagnation=1.0, free_flow_dwell_min=0.25),)
        ),
        previous_result=None,
        config=ResolvedConfig(restriction_proposal_enabled=True, tau_danger_threshold=2.0),
        seed=1,
        time_limit=30.0,
        triggered_edges=(e1,),
    )

    assert result.optimization_result.restriction_proposal == ()


def test_spread_moves_flow_off_a_stagnated_route(observed_at):
    from flow_control.domain import (
        ArcHistoryStat,
        ArcStagnation,
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        EdgeID,
        Graph,
        HistoryDigest,
        Node,
        NodeID,
        NodeKind,
        Observations,
        ObservationType,
    )
    from flow_control.forecasting import ForecastResult, ODDemand
    from flow_control.forecasting.sensitivity import ArcFlowSensitivity

    def node(name, kind=NodeKind.TRANSIT_ONLY, boundary=False):
        return Node(
            NodeID(name),
            kind,
            boundary=Boundary(BoundaryDirection.ENTRY_AND_EXIT, active=True) if boundary else None,
            enabled=True,
        )

    def edge(eid, a, b):
        return Edge(
            edge_id=EdgeID(eid),
            endpoint_a=NodeID(a),
            endpoint_b=NodeID(b),
            direction_constraint=DirectionConstraint.BIDIRECTIONAL_PRIOR,
            current_direction=CurrentDirection.BIDIRECTIONAL,
            enabled=True,
            observation_type=ObservationType.VECTOR,
        )

    graph = Graph(
        nodes=(
            node("src", NodeKind.GOAL, boundary=True),
            node("north"),
            node("south"),
            node("dst", NodeKind.GOAL, boundary=True),
        ),
        edges=(
            edge("e_n_in", "src", "north"),
            edge("e_n_out", "north", "dst"),
            edge("e_s_in", "src", "south"),
            edge("e_s_out", "south", "dst"),
        ),
    )
    stagnated = EdgeID("e_n_in")

    result = optimize(
        graph,
        Observations(observed_at=observed_at, arc_stagnations=(ArcStagnation(stagnated, 12.0),)),
        ForecastResult(
            od_matrix=(ODDemand(NodeID("src"), NodeID("dst"), 30.0),),
            arc_flow_sensitivity=(ArcFlowSensitivity(stagnated, 0.25),),
        ),
        DetourResult(),
        HistoryDigest(arc_stats=(ArcHistoryStat(stagnated, baseline_stagnation=3.0),)),
        previous_result=None,
        config=ResolvedConfig(),
        seed=1,
        time_limit=30.0,
        triggered_edges=(stagnated,),
    )

    importance = {
        ri.edge_id.value: ri.importance for ri in result.optimization_result.route_importance
    }
    assert importance["e_s_in"] > 0.1


def _two_cycles(entry: str | None, exit_: str | None):
    from flow_control.domain import (
        Boundary,
        BoundaryDirection,
        CurrentDirection,
        DirectionConstraint,
        Edge,
        EdgeID,
        Graph,
        Node,
        NodeID,
        NodeKind,
        ObservationType,
    )
    from flow_control.optimization.arcs import build_arc_model

    def node(name):
        boundary = None
        if name == entry:
            boundary = Boundary(BoundaryDirection.ENTRY, active=True)
        if name == exit_:
            boundary = Boundary(BoundaryDirection.EXIT, active=True)
        return Node(NodeID(name), NodeKind.GOAL, enabled=True, boundary=boundary)

    def edge(name, a, b, oneway=False):
        return Edge(
            edge_id=EdgeID(name),
            endpoint_a=NodeID(a),
            endpoint_b=NodeID(b),
            direction_constraint=(
                DirectionConstraint.LEGAL_FIXED_A_TO_B
                if oneway
                else DirectionConstraint.BIDIRECTIONAL_PRIOR
            ),
            current_direction=CurrentDirection.A_TO_B if oneway else CurrentDirection.BIDIRECTIONAL,
            enabled=True,
            observation_type=ObservationType.VECTOR,
        )

    graph = Graph(
        nodes=tuple(node(n) for n in ("a", "b", "c", "d")),
        edges=(edge("e_ab", "a", "b"), edge("e_bc", "b", "c", oneway=True), edge("e_cd", "c", "d")),
    )
    arc_model = build_arc_model(graph)
    direction = {arc.key: 1 for arc in arc_model.arcs}
    direction["e_bc|B_TO_A"] = 0
    return arc_model, ArcSolution(direction=direction, flow={}, tau=0.0)


def test_boundary_reachability_checks_exits_downstream_and_entries_upstream():
    ok, solution = _two_cycles(entry="a", exit_="d")
    assert optimizer_module._boundary_reachability_ok(ok, solution)
    reversed_roles, solution = _two_cycles(entry="d", exit_="a")
    assert not optimizer_module._boundary_reachability_ok(reversed_roles, solution)


def test_boundary_reachability_skips_an_empty_side():
    entry_only, solution = _two_cycles(entry="a", exit_=None)
    assert optimizer_module._boundary_reachability_ok(entry_only, solution)
    exit_only, solution = _two_cycles(entry=None, exit_="d")
    assert optimizer_module._boundary_reachability_ok(exit_only, solution)
    stranded_exit, solution = _two_cycles(entry=None, exit_="a")
    assert not optimizer_module._boundary_reachability_ok(stranded_exit, solution)


@pytest.mark.parametrize("scale", [0.01, 1.0, 100.0])
def test_commodity_cut_is_a_fraction_of_total_demand(
    scale,
    worked_example_graph,
    worked_example_observations,
    worked_example_detour,
    worked_example_history,
):
    from flow_control.domain import NodeID
    from flow_control.forecasting import ForecastResult, ODDemand

    forecast = ForecastResult(
        od_matrix=(
            ODDemand(NodeID("n1"), NodeID("n3"), 9.9 * scale),
            ODDemand(NodeID("n3"), NodeID("n1"), 0.1 * scale),
        ),
    )
    result = optimize(
        worked_example_graph,
        worked_example_observations,
        forecast,
        worked_example_detour,
        worked_example_history,
        previous_result=None,
        config=ResolvedConfig(delta_min_fraction=0.05),
        seed=1,
        time_limit=30.0,
    )
    assert result.solver_stats.od_pairs_input == 2
    assert result.solver_stats.commodities_used == 1


def test_baseline_stagnation_order_in_tau(
    worked_example_graph,
    worked_example_observations,
    worked_example_forecast,
    worked_example_detour,
):
    from flow_control.domain import ArcHistoryStat, ArcWindowSeries, HistoryDigest

    def tau(history):
        result = optimize(
            worked_example_graph,
            worked_example_observations,
            worked_example_forecast,
            worked_example_detour,
            history,
            previous_result=None,
            config=ResolvedConfig(),
            seed=1,
            time_limit=30.0,
        )
        return result.optimization_result.objective_values.tau_star

    def from_history(values):
        return HistoryDigest(
            arc_stats=tuple(ArcHistoryStat(e, baseline_stagnation=v) for e, v in values.items())
        )

    observed_at = worked_example_observations.observed_at
    observed = {s.edge_id: s.stagnation for s in worked_example_observations.arc_stagnations}
    baselines = dict(zip(observed, (10.0, 8.0, 4.0), strict=True))
    window = HistoryDigest(
        window_series=tuple(
            ArcWindowSeries(e, stagnation_samples=((observed_at, v - 1.0), (observed_at, v + 1.0)))
            for e, v in baselines.items()
        )
    )

    assert tau(window) == pytest.approx(tau(from_history(baselines)))
    assert tau(HistoryDigest()) == pytest.approx(tau(from_history(observed)))
    assert tau(HistoryDigest()) != pytest.approx(tau(from_history(baselines)))
