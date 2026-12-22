from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import ExitStack
from dataclasses import dataclass, field, replace
from itertools import pairwise
from pathlib import Path
from typing import Any
from unittest import mock

os.environ.setdefault("EXPERIMENT_CONFIG", "production")
ROOT = Path(__file__).resolve().parents[2]
for extra in (
    ROOT,
    ROOT / "experiments" / "degraded_operation" / "gain",
    ROOT / "experiments" / "burst_noise",
):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from _common import load_scenario  # noqa: E402
from _noise import OCC_D_60S  # noqa: E402
from downstream_noise import perturb  # noqa: E402

from devtools import graph_builder, pipeline  # noqa: E402
from devtools.scenario_base import DEFAULT_TIME  # noqa: E402
from devtools.scenarios._school import school_gathering_od_specs  # noqa: E402
from devtools.timeline import catalog, runner  # noqa: E402
from devtools.timeline.spec import CyclePolicy, RunSpec, split_devices  # noqa: E402
from flow_control.detour_routing import route_detour  # noqa: E402
from flow_control.domain.element_state import assess_elements  # noqa: E402
from flow_control.domain.enums import FlowDirection, Mode, NodeKind  # noqa: E402
from flow_control.domain.graph import EdgeID, Graph, NodeID  # noqa: E402
from flow_control.domain.observations import ArcFlow, ConfidenceFlag, Observations  # noqa: E402
from flow_control.forecasting import demand as demand_module  # noqa: E402
from flow_control.forecasting import forecaster as forecaster_module  # noqa: E402
from flow_control.forecasting import od as od_module  # noqa: E402
from flow_control.forecasting.od import ODDemand  # noqa: E402
from flow_control.optimization import optimize  # noqa: E402
from flow_control.rpc.codec import decode_request  # noqa: E402
from flow_control.service import handler  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"
CACHE = ROOT / "_devout" / "od_stability"
PROBE_TRIGGER = {"venue": (EdgeID("e_j1_hallA"),), "school": (EdgeID("e_north_stairs_f5_6"),)}
OPT_BUDGET_S = 120.0
PROPOSAL_WINDOW_MIN = (30.0, 60.0)
GAIN_LO, GAIN_HI = 0.6, 1.5
TREND_SPREAD_MIN = math.sqrt(sum((t - 2.5) ** 2 for t in range(6)))

Pair = str


@dataclass
class Cycle:
    t_min: float
    verdict: str
    od: dict[Pair, float]
    truth: dict[Pair, float]
    flow_total: float
    probe_ri: dict[str, float] | None = None
    probe_oracle_all: dict[str, float] | None = None
    probe_oracle_in: dict[str, float] | None = None
    fire_ri: dict[str, float] | None = None
    fire_oracle_all: dict[str, float] | None = None
    fire_oracle_in: dict[str, float] | None = None
    fire_directions: int | None = None


@dataclass
class Run:
    scenario: str
    seed: int
    arm: str
    boundary_pairs: frozenset[Pair]
    cycles: list[Cycle] = field(default_factory=list)
    fires: list[float] = field(default_factory=list)


def minute_of(observations: Observations) -> float:
    return (observations.observed_at - DEFAULT_TIME).total_seconds() / 60.0


def truth_od(spec: RunSpec, minute: float) -> dict[Pair, float]:
    out: dict[Pair, float] = {}
    for d in spec.demands:
        key = f"{d.origin}>{d.destination}"
        out[key] = out.get(key, 0.0) + d.rate * d.shape.at(minute)
    return out


def boundary_pairs(graph: Graph) -> frozenset[Pair]:
    ids = [n.node_id.value for n in graph.boundary_nodes()]
    return frozenset(f"{a}>{b}" for a in ids for b in ids if a != b)


def _wrap_forecast(
    stack: ExitStack, transform: Callable[..., Observations] | None = None, **overrides: Any
) -> None:
    original = handler.forecast

    def wrapped(
        graph, observations, history_digest, references, triggered_edges, config, mode=None
    ):
        if transform is not None:
            observations = transform(graph, observations, config)
        return original(
            graph,
            observations,
            history_digest,
            references,
            triggered_edges,
            replace(config, **overrides),
            mode,
        )

    stack.enter_context(mock.patch.object(handler, "forecast", wrapped))


def _occupancy_delta(value: float | None) -> Callable[..., Observations]:
    def transform(graph, observations, config):
        return replace(
            observations,
            node_occupancies=tuple(
                replace(o, occupancy_delta=value) for o in observations.node_occupancies
            ),
        )

    return transform


def _imputed_as_observed(graph, observations, config):
    result = demand_module.compute_node_demand_result(graph, observations, config)
    flows = {f.edge_id.value: f for f in result.imputed_flows}
    added = []
    for edge_id in result.imputed_arcs:
        edge = graph.edge_of(edge_id)
        flow = flows.get(edge_id.value)
        if flow is None:
            added.append(ArcFlow(edge_id, FlowDirection.A_TO_B, 0.0))
            continue
        direction = (
            FlowDirection.A_TO_B if flow.from_node == edge.endpoint_a else FlowDirection.B_TO_A
        )
        added.append(ArcFlow(edge_id, direction, flow.rate))
    return replace(observations, arc_flows=observations.arc_flows + tuple(added))


def _boundary_to_boundary(stack: ExitStack) -> None:
    exclude, ipf = od_module._exclude_invalid_pairs, od_module._ipf

    def exclude_self_only(od, boundary_ids, is_open_mode):
        return exclude(od, set(), is_open_mode)

    def ipf_all_pairs(graph, production, absorption, boundary_ids, config, *, is_open_mode):
        return ipf(graph, production, absorption, set(), config, is_open_mode=is_open_mode)

    stack.enter_context(mock.patch.object(od_module, "_exclude_invalid_pairs", exclude_self_only))
    stack.enter_context(mock.patch.object(od_module, "_ipf", ipf_all_pairs))


def _oracle_stay(stack: ExitStack, spec: RunSpec) -> None:
    clock = {"minute": 0.0}
    original_forecast = handler.forecast

    def timed(graph, observations, *args, **kwargs):
        clock["minute"] = minute_of(observations)
        return original_forecast(graph, observations, *args, **kwargs)

    staying, marginals = demand_module._staying_demand, od_module._od_marginals

    def true_stay(node, gross_in, gross_out, occupancy, config):
        if node.kind != NodeKind.GOAL_TRANSIT_MIXED:
            return staying(node, gross_in, gross_out, occupancy, config)
        return sum(
            d.rate * d.shape.at(clock["minute"])
            for d in spec.demands
            if d.destination == node.node_id.value
        )

    def regenerating_mixed(graph, observations, node_demands, *, is_open_mode, has_flow):
        production, absorption = marginals(
            graph, observations, node_demands, is_open_mode=is_open_mode, has_flow=has_flow
        )
        kinds = {n.node_id: n.kind for n in graph.enabled_nodes()}
        for d in node_demands:
            if kinds[d.node_id] == NodeKind.GOAL_TRANSIT_MIXED and d.production > 0.0:
                production[d.node_id] = d.production
        return production, absorption

    stack.enter_context(mock.patch.object(handler, "forecast", timed))
    stack.enter_context(mock.patch.object(demand_module, "_staying_demand", true_stay))
    stack.enter_context(mock.patch.object(od_module, "_od_marginals", regenerating_mixed))


def _mixed_nodes(graph: Graph) -> set[NodeID]:
    return {n.node_id for n in graph.enabled_nodes() if n.kind == NodeKind.GOAL_TRANSIT_MIXED}


def _dead_end_as_goal(stack: ExitStack) -> None:
    original = handler.forecast

    def wrapped(graph, *args, **kwargs):
        degree = Counter(end for e in graph.enabled_edges() for end in (e.endpoint_a, e.endpoint_b))
        nodes = tuple(
            replace(n, kind=NodeKind.GOAL)
            if n.kind == NodeKind.GOAL_TRANSIT_MIXED and degree[n.node_id] == 1
            else n
            for n in graph.nodes
        )
        return original(replace(graph, nodes=nodes), *args, **kwargs)

    stack.enter_context(mock.patch.object(handler, "forecast", wrapped))


def _mixed_net_from_occupancy(stack: ExitStack, *, capped_by_flows: bool = False) -> None:
    original = forecaster_module.compute_node_demand_result

    def production(d, delta: float) -> float:
        net_out = -delta
        if capped_by_flows:
            net_out = min(net_out, d.gross_out - d.gross_in)
        return max(0.0, d.staying + net_out)

    def wrapped(graph, observations, config):
        result = original(graph, observations, config)
        mixed = _mixed_nodes(graph)
        delta = {
            o.node_id: o.occupancy_delta
            for o in observations.node_occupancies
            if o.confidence_flag != ConfidenceFlag.INVALID and o.occupancy_delta is not None
        }
        return replace(
            result,
            node_demand=tuple(
                replace(d, production=production(d, delta[d.node_id]))
                if d.node_id in mixed and d.node_id in delta
                else d
                for d in result.node_demand
            ),
        )

    stack.enter_context(mock.patch.object(forecaster_module, "compute_node_demand_result", wrapped))


def _no_mixed_origin(stack: ExitStack) -> None:
    marginals = od_module._od_marginals

    def wrapped(graph, observations, node_demands, *, is_open_mode, has_flow):
        production, absorption = marginals(
            graph, observations, node_demands, is_open_mode=is_open_mode, has_flow=has_flow
        )
        if is_open_mode and has_flow:
            mixed = _mixed_nodes(graph)
            production = {k: v for k, v in production.items() if k not in mixed}
        return production, absorption

    stack.enter_context(mock.patch.object(od_module, "_od_marginals", wrapped))


def _camera_off(stack: ExitStack) -> None:
    stack.enter_context(mock.patch.dict(runner.FLOW_C_30S, dict.fromkeys(runner.FLOW_C_30S, 0.0)))
    stack.enter_context(mock.patch.dict(runner.OCC_D_30S, dict.fromkeys(runner.OCC_D_30S, 0.0)))


def _crowd_regular(stack: ExitStack) -> None:
    original = runner._crossings
    stack.enter_context(
        mock.patch.object(
            runner, "_crossings", lambda spec, i, d: original(replace(spec, noise=None), i, d)
        )
    )


SWITCHES: dict[str, Callable[[ExitStack, RunSpec], None]] = {
    "docc_exact": lambda s, spec: _wrap_forecast(s, _occupancy_delta(0.0)),
    "docc_absent": lambda s, spec: _wrap_forecast(s, _occupancy_delta(None)),
    "b2b": lambda s, spec: _boundary_to_boundary(s),
    "imputed_forward": lambda s, spec: _wrap_forecast(s, _imputed_as_observed),
    "no_cut": lambda s, spec: _wrap_forecast(s, delta_min_fraction=0.0),
    "mixed_net": lambda s, spec: _mixed_net_from_occupancy(s),
    "mixed_min": lambda s, spec: _mixed_net_from_occupancy(s, capped_by_flows=True),
    "no_mixed_origin": lambda s, spec: _no_mixed_origin(s),
    "dead_end": lambda s, spec: _dead_end_as_goal(s),
    "oracle_stay": _oracle_stay,
    "camera_off": lambda s, spec: _camera_off(s),
    "crowd_regular": lambda s, spec: _crowd_regular(s),
}


def apply_arm(stack: ExitStack, arm: str, spec: RunSpec) -> None:
    for name in filter(None, arm.split("+")):
        if name not in ("base", "dev4"):
            SWITCHES[name](stack, spec)


def _ri(result) -> dict[str, float]:
    return {
        f"{r.edge_id.value}:{r.direction.value}": r.importance
        for r in result.optimization_result.route_importance
    }


def _od_tuple(od: dict[Pair, float]) -> tuple[ODDemand, ...]:
    return tuple(
        ODDemand(NodeID(k.split(">")[0]), NodeID(k.split(">")[1]), v)
        for k, v in od.items()
        if v > 0
    )


def l1(a: dict[str, float] | None, b: dict[str, float] | None) -> float | None:
    if a is None or b is None:
        return None
    return sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in a.keys() | b.keys())


def simulate(scenario: str, seed: int, arm: str, *, proposals: bool) -> Run:
    spec = replace(catalog.SCENARIOS[scenario].run_spec(seed), demand_probe=True)
    if "dev4" in arm.split("+"):
        anchors = tuple(a for device in spec.devices for a in device.anchors)
        spec = replace(spec, devices=split_devices(anchors, 4), policy=CyclePolicy.FIXED_INTERVAL)
    graph = graph_builder.get_preset(spec.preset).graph
    b2b = boundary_pairs(graph)
    run = Run(scenario, seed, arm, b2b)
    trigger = PROBE_TRIGGER.get(spec.preset, ())
    state: dict[str, Any] = {}

    with ExitStack() as stack:
        apply_arm(stack, arm, spec)
        original_optimize = handler.optimize

        def capturing(*args, **kwargs):
            state["fire"] = (args, kwargs)
            return original_optimize(*args, **kwargs)

        original_record = runner._record

        def recording(now_us, response):
            record = original_record(now_us, response)
            state["record"] = record
            return record

        def probe(request):
            decoded = decode_request(request)
            mode = Mode.OPEN if decoded.graph.boundary_nodes() else Mode.CLOSED
            element_states = assess_elements(
                decoded.graph,
                decoded.observations,
                decoded.history_digest,
                decoded.server_time,
                stale_after_resolutions=decoded.config.stale_observation_resolutions,
                stale_floor_s=decoded.config.stale_observation_floor_s,
            )
            fr = handler.forecast(
                decoded.graph,
                decoded.observations,
                decoded.history_digest,
                decoded.references,
                (),
                handler._forecast_config(decoded.config),
                mode,
                element_states=element_states,
            )
            od = {f"{x.origin.value}>{x.destination.value}": x.demand for x in fr.od_matrix}
            minute = minute_of(decoded.observations)
            truth = truth_od(spec, minute)
            truth_in = {k: v for k, v in truth.items() if k not in b2b}
            record = state.pop("record")
            cycle = Cycle(
                t_min=record["t_min"],
                verdict=record["verdict"],
                od=od,
                truth=truth,
                flow_total=sum(f.flow_rate for f in decoded.observations.arc_flows),
            )
            if proposals and PROPOSAL_WINDOW_MIN[0] <= record["t_min"] < PROPOSAL_WINDOW_MIN[1]:
                detour = route_detour(
                    decoded.graph, trigger, fr, handler._detour_config(decoded.config), mode
                )

                def propose(forecast_result):
                    return _ri(
                        optimize(
                            decoded.graph,
                            decoded.observations,
                            forecast_result,
                            detour,
                            decoded.history_digest,
                            None,
                            handler._optimization_config(decoded.config),
                            decoded.config.solver_seed,
                            OPT_BUDGET_S,
                            mode,
                            element_states=element_states,
                            triggered_edges=trigger,
                        )
                    )

                cycle.probe_ri = propose(fr)
                cycle.probe_oracle_all = propose(replace(fr, od_matrix=_od_tuple(truth)))
                cycle.probe_oracle_in = (
                    cycle.probe_oracle_all
                    if truth_in == truth
                    else propose(replace(fr, od_matrix=_od_tuple(truth_in)))
                )
            fire = state.pop("fire", None)
            if (
                fire is not None
                and record["verdict"] == "OPTIMIZED"
                and fire[0][1].observed_at == decoded.observations.observed_at
            ):
                args, kwargs = fire
                fr_fire = args[2]

                def refire(od_matrix):
                    patched = (*args[:2], replace(fr_fire, od_matrix=od_matrix), *args[3:])
                    return _ri(original_optimize(*patched, **kwargs))

                cycle.fire_ri = record["route_importance"]
                cycle.fire_directions = record["direction_changes"]
                cycle.fire_oracle_all = refire(_od_tuple(truth))
                cycle.fire_oracle_in = (
                    cycle.fire_oracle_all if truth_in == truth else refire(_od_tuple(truth_in))
                )
            run.cycles.append(cycle)
            return od

        stack.enter_context(mock.patch.object(handler, "optimize", capturing))
        stack.enter_context(mock.patch.object(runner, "_record", recording))
        stack.enter_context(mock.patch.object(runner, "_probe", probe))
        result = runner.simulate(spec)
    assert len(run.cycles) == len(result.records), "one probe per recorded cycle"
    run.fires = [r["t_min"] for r in result.records if r["verdict"] == "OPTIMIZED"]
    return run


def _cv(values: list[float]) -> float | None:
    mean = statistics.fmean(values)
    if len(values) < 2 or mean <= 1e-6:
        return None
    return statistics.pstdev(values) / mean


def _mean(values: Iterable[float | None]) -> float | None:
    kept = [v for v in values if v is not None]
    return statistics.fmean(kept) if kept else None


def run_metrics(run: Run) -> dict[str, Any]:
    cycles = run.cycles
    b2b = run.boundary_pairs

    def missing(c: Cycle, scope: Callable[[Pair], bool]) -> float:
        return sum(max(0.0, v - c.od.get(k, 0.0)) for k, v in c.truth.items() if scope(k))

    def spurious(c: Cycle) -> float:
        return sum(max(0.0, v - c.truth.get(k, 0.0)) for k, v in c.od.items())

    totals = [sum(c.od.values()) for c in cycles]
    mean_total = statistics.fmean(totals) if totals else 0.0
    pairs = list(pairwise(cycles))
    fires = [c for c in cycles if c.fire_ri is not None]
    return {
        "scenario": run.scenario,
        "seed": run.seed,
        "arm": run.arm,
        "cycles": len(cycles),
        "fires": run.fires,
        "od_total": mean_total,
        "truth_in": _mean(sum(v for k, v in c.truth.items() if k not in b2b) for c in cycles),
        "truth_b2b": _mean(sum(v for k, v in c.truth.items() if k in b2b) for c in cycles),
        "missing_in": _mean(missing(c, lambda k: k not in b2b) for c in cycles),
        "missing_b2b": _mean(missing(c, lambda k: k in b2b) for c in cycles),
        "spurious": _mean(spurious(c) for c in cycles),
        "churn": (
            _mean(l1(a.od, b.od) for a, b in pairs) / mean_total if mean_total > 1e-9 else None
        ),
        "set_change": _mean(float(a.od.keys() != b.od.keys()) for a, b in pairs),
        "cv_ratio": (
            _cv(totals) / flow_cv
            if (flow_cv := _cv([c.flow_total for c in cycles])) and _cv(totals) is not None
            else None
        ),
        "probe_ri_l1": _mean(l1(a.probe_ri, b.probe_ri) for a, b in pairs),
        "probe_vs_oracle_all": _mean(l1(c.probe_ri, c.probe_oracle_all) for c in cycles),
        "probe_vs_oracle_in": _mean(l1(c.probe_ri, c.probe_oracle_in) for c in cycles),
        "oracle_all_ri_l1": _mean(l1(a.probe_oracle_all, b.probe_oracle_all) for a, b in pairs),
        "fire_vs_oracle_all": _mean(l1(c.fire_ri, c.fire_oracle_all) for c in fires),
        "fire_vs_oracle_in": _mean(l1(c.fire_ri, c.fire_oracle_in) for c in fires),
        "fire_ri_l1": _mean(l1(a.fire_ri, b.fire_ri) for a, b in pairwise(fires)),
        "fire_od_commodities": _mean(len(c.od) for c in fires),
        "fire_od_total": _mean(sum(c.od.values()) for c in fires),
        "fire_truth_total": _mean(sum(c.truth.values()) for c in fires),
        "fire_directions": _mean(c.fire_directions for c in fires),
        "first_fire_ri": fires[0].fire_ri if fires else None,
        "fire_examples": [
            {
                "t": c.t_min,
                "od": _round(c.od),
                "ri": _round(c.fire_ri),
                "oracle_all": _round(c.fire_oracle_all),
            }
            for c in fires[:2]
        ],
    }


def _round(d: dict[str, float] | None) -> dict[str, float] | None:
    return None if d is None else {k: round(v, 2) for k, v in sorted(d.items())}


def _cache_path(job: tuple[str, int, str, bool]) -> Path:
    scenario, seed, arm, proposals = job
    return CACHE / f"{scenario}__{arm}__s{seed}__p{int(proposals)}.json"


def _task(job: tuple[str, int, str, bool]) -> dict[str, Any]:
    scenario, seed, arm, proposals = job
    metrics = run_metrics(simulate(scenario, seed, arm, proposals=proposals))
    _cache_path(job).write_text(json.dumps(metrics))
    return metrics


def _silence_solver() -> None:
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)


def run_jobs(jobs: list[tuple[str, int, str, bool]], workers: int = 10) -> list[dict[str, Any]]:
    CACHE.mkdir(parents=True, exist_ok=True)
    done = {
        job: json.loads(_cache_path(job).read_text()) for job in jobs if _cache_path(job).exists()
    }
    todo = [job for job in jobs if job not in done]
    print(f"{len(done)} cached, {len(todo)} to run", file=sys.stderr, flush=True)
    with ProcessPoolExecutor(max_workers=workers, initializer=_silence_solver) as pool:
        futures = {pool.submit(_task, job): job for job in todo}
        for index, future in enumerate(as_completed(futures), 1):
            done[futures[future]] = future.result()
            print(f"{index}/{len(todo)} {futures[future]}", file=sys.stderr, flush=True)
    return [done[job] for job in jobs]


AGG_KEYS = (
    "od_total",
    "truth_in",
    "truth_b2b",
    "missing_in",
    "missing_b2b",
    "spurious",
    "churn",
    "set_change",
    "cv_ratio",
    "probe_ri_l1",
    "probe_vs_oracle_all",
    "probe_vs_oracle_in",
    "oracle_all_ri_l1",
    "fire_vs_oracle_all",
    "fire_vs_oracle_in",
    "fire_ri_l1",
    "fire_od_commodities",
    "fire_od_total",
    "fire_truth_total",
    "fire_directions",
)


def aggregate(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault((row["scenario"], row["arm"]), []).append(row)
    out = []
    for (scenario, arm), items in groups.items():
        agg = {"scenario": scenario, "arm": arm, "runs": len(items)}
        for key in AGG_KEYS:
            agg[key] = _mean(item[key] for item in items)
        agg["fires"] = {item["seed"]: item["fires"] for item in items}
        firsts = [item["first_fire_ri"] for item in items if item.get("first_fire_ri")]
        agg["seed_spread"] = _mean(l1(a, b) for i, a in enumerate(firsts) for b in firsts[i + 1 :])
        out.append(agg)
    return out


def fire_time_mismatches(agg: list[dict[str, Any]]) -> list[str]:
    reference = {a["scenario"]: a["fires"] for a in agg if a["arm"] == "base"}
    return [
        f"{a['scenario']} {a['arm']}"
        for a in agg
        if a["scenario"] in reference and a["fires"] != reference[a["scenario"]]
    ]


ONE_SHOT_STAIRCASE = {
    "school-north-stair-peak": "north",
    "school-south-stair-peak": "south",
    "school-north-stair-maintenance": "north",
}


def _with_trend_noise(scenario, rng: random.Random):
    obs = scenario.observations
    return replace(
        scenario,
        observations=replace(
            obs,
            node_occupancies=tuple(
                n
                if n.occupancy_delta is None or n.occupancy is None
                else replace(
                    n,
                    occupancy_delta=n.occupancy_delta
                    + rng.gauss(0.0, 1.0)
                    * OCC_D_60S["p5"]
                    * math.sqrt(max(n.occupancy, 1.0))
                    / TREND_SPREAD_MIN,
                )
                for n in obs.node_occupancies
            ),
        ),
    )


def _with_point_gains(scenario, rng: random.Random):
    obs = scenario.observations

    def gain() -> float:
        return math.exp(rng.uniform(math.log(GAIN_LO), math.log(GAIN_HI)))

    edge_gain = {f.edge_id: gain() for f in obs.arc_flows}
    return replace(
        scenario,
        observations=replace(
            obs,
            arc_flows=tuple(
                replace(f, flow_rate=f.flow_rate * edge_gain[f.edge_id]) for f in obs.arc_flows
            ),
            node_occupancies=tuple(
                replace(
                    n,
                    occupancy=None if n.occupancy is None else n.occupancy * g,
                    occupancy_delta=None if n.occupancy_delta is None else n.occupancy_delta * g,
                )
                for n in obs.node_occupancies
                for g in (gain(),)
            ),
        ),
    )


ONE_SHOT_DRAWN = ("noise", "gain", "tiny")
PERTURBATIONS = {
    "clean": lambda scenario, rng: scenario,
    "noise": lambda scenario, rng: _with_trend_noise(perturb(scenario, "p5", "none", rng), rng),
    "gain": _with_point_gains,
    "tiny": lambda scenario, rng: perturb(scenario, "tiny", "none", rng),
}


def one_shot(name: str, arm: str, perturbation: str = "clean", seed: int = 0) -> dict[str, Any]:
    rng = random.Random(f"{name}|{perturbation}|{seed}")
    scenario = PERTURBATIONS[perturbation](load_scenario(name), rng)
    truth = {
        f"{od.origin.value}>{od.destination.value}": od.rate
        for od in school_gathering_od_specs(staircase=ONE_SHOT_STAIRCASE[name])
    }
    state: dict[str, Any] = {}
    with ExitStack() as stack:
        apply_arm(stack, arm, None)
        original_optimize = pipeline.optimize

        def capturing(**kwargs):
            state["kwargs"] = kwargs
            return original_optimize(**kwargs)

        stack.enter_context(mock.patch.object(pipeline, "forecast", handler.forecast))
        stack.enter_context(mock.patch.object(pipeline, "optimize", capturing))
        run = pipeline.run_pipeline(scenario, force=True)
        kwargs = state["kwargs"]
        oracle_fr = replace(kwargs["forecast_result"], od_matrix=_od_tuple(truth))
        oracle = _ri(original_optimize(**{**kwargs, "forecast_result": oracle_fr}))
    od = {f"{x.origin.value}>{x.destination.value}": x.demand for x in run.forecast.od_matrix}
    ri = _ri(run.optimization)
    return {
        "scenario": name,
        "arm": arm,
        "perturbation": perturbation,
        "seed": seed,
        "od_l1": l1(od, truth),
        "truth_total": sum(truth.values()),
        "ri_vs_oracle": l1(ri, oracle),
        "od": _round(od),
        "ri": _round(ri),
        "oracle": _round(oracle),
    }


def _one_shot_task(job: tuple[str, str, int | None]) -> dict[str, Any]:
    return one_shot(*job)


def one_shot_table(names: Iterable[str], arms: Iterable[str], seeds: int) -> list[dict[str, Any]]:
    jobs = [(n, a, "clean", 0) for n in names for a in arms]
    jobs += [
        (n, a, p, s) for n in names for a in arms for p in ONE_SHOT_DRAWN for s in range(seeds)
    ]
    with ProcessPoolExecutor(max_workers=10, initializer=_silence_solver) as pool:
        rows = list(pool.map(_one_shot_task, jobs))
    out = []
    for name in names:
        for arm in arms:
            mine = [r for r in rows if (r["scenario"], r["arm"]) == (name, arm)]
            clean = next(r for r in mine if r["perturbation"] == "clean")
            row = {
                "scenario": name,
                "arm": arm,
                "truth_total": clean["truth_total"],
                "clean_od_l1": clean["od_l1"],
                "clean_ri_vs_oracle": clean["ri_vs_oracle"],
            }
            for kind in ONE_SHOT_DRAWN:
                drawn = [r for r in mine if r["perturbation"] == kind]
                row[f"{kind}_od_l1"] = _mean(r["od_l1"] for r in drawn)
                row[f"{kind}_ri_vs_oracle"] = _mean(r["ri_vs_oracle"] for r in drawn)
                row[f"{kind}_ri_vs_clean"] = _mean(l1(r["ri"], clean["ri"]) for r in drawn)
            out.append(row)
    return out


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def md_table(header: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)
