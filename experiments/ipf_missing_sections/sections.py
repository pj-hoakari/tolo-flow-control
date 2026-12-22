from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import replace

from flow_control.domain.enums import ObservationType
from flow_control.forecasting import demand as demand_module
from flow_control.forecasting import od as od_module

MAX_STEPS = 1000


def known_flows(graph, observations, config, *, imputed: bool):
    flows = dict(od_module._directed_flows(graph, observations))
    known = {edge_id for edge_id, _ in flows}
    if imputed:
        result = demand_module.compute_node_demand_result(graph, observations, config)
        known |= {e.value for e in result.imputed_arcs}
        for f in result.imputed_flows:
            flows[(f.edge_id.value, f.from_node)] = od_module._DirectedFlow(
                f.from_node, f.to_node, f.rate
            )
    return flows, known


def missing_edges(graph, known):
    return [
        e
        for e in graph.enabled_edges()
        if e.observation_type == ObservationType.VECTOR and e.edge_id.value not in known
    ]


def section_nodes(graph, flows, missing):
    nodes = graph.enabled_nodes()
    ids = {n.node_id for n in nodes}
    adjacency = defaultdict(list)
    for e in missing:
        if e.endpoint_a in ids and e.endpoint_b in ids:
            adjacency[e.endpoint_a].append(e.endpoint_b)
            adjacency[e.endpoint_b].append(e.endpoint_a)
    in_count, out_count = od_module._io_counts(nodes, flows)
    seen, out = set(), []
    for n in nodes:
        v = n.node_id
        if v in seen:
            continue
        if v not in adjacency:
            if not od_module._is_decidable(n, in_count[v], out_count[v]):
                out.append({v: {v: 0}})
            continue
        hops = {v: {}}
        queue = deque([v])
        while queue:
            for w in adjacency[queue.popleft()]:
                if w not in hops:
                    hops[w] = {}
                    queue.append(w)
        seen |= hops.keys()
        out.append({w: od_module._hop_distances(adjacency, w) for w in hops})
    return out


def section_split(section, flows, production, absorption, config):
    rows = {("arc", *k): (f.destination, f.rate) for k, f in flows.items() if f.rate > 0}
    rows = {k: v for k, v in rows.items() if v[0] in section}
    rows |= {("node", v): (v, production[v]) for v in section if production.get(v, 0) > 0}
    cols = {("arc", *k): (f.source, f.rate) for k, f in flows.items() if f.rate > 0}
    cols = {k: v for k, v in cols.items() if v[0] in section}
    cols |= {("node", v): (v, absorption[v]) for v in section if absorption.get(v, 0) > 0}
    matrix = {
        (r, c): 1.0 / (section[rv][cv] + 1) ** config.gravity_alpha
        for r, (rv, _) in rows.items()
        for c, (cv, _) in cols.items()
        if r != c or r[0] == "arc"
    }
    for _ in range(config.ipf_max_iter):
        delta = 0.0
        for axis, target in ((0, rows), (1, cols)):
            total = defaultdict(float)
            for key, value in matrix.items():
                total[key[axis]] += value
            for key, value in matrix.items():
                scaled = value * target[key[axis]][1] / total[key[axis]] if value > 0 else 0.0
                delta = max(delta, abs(scaled - value))
                matrix[key] = scaled
        if delta < config.ipf_tolerance:
            break
    total = defaultdict(float)
    for (r, _), value in matrix.items():
        total[r] += value
    split = defaultdict(list)
    for (r, c), value in matrix.items():
        split[r].append((c, value / max(total[r], rows[r][1])))
    return split


def estimate(graph, observations, node_demands, config, *, is_open_mode, imputed):
    flows, known = known_flows(graph, observations, config, imputed=imputed)
    production, absorption = od_module._od_marginals(
        graph, observations, node_demands, is_open_mode=is_open_mode, has_flow=True
    )
    if not production or not absorption:
        return ()
    split, inside = {}, set()
    for section in section_nodes(graph, flows, missing_edges(graph, known)):
        split |= section_split(section, flows, production, absorption, config)
        inside |= section.keys()
    out_split = od_module._out_split_with_edge(flows)
    gross_in = {d.node_id: d.gross_in for d in node_demands}

    def outside(v, *, born: bool):
        rho = 0.0
        if not born and gross_in.get(v, 0) > 0:
            rho = min(1.0, absorption.get(v, 0.0) / gross_in[v])
            yield ("node", v), rho
        for edge_id, _, share in out_split.get(v, ()):
            yield ("arc", edge_id, v), (1.0 - rho) * share

    od = defaultdict(float)
    for source, amount in production.items():
        pending = {("node", source): amount}
        for _ in range(MAX_STEPS):
            nxt = defaultdict(float)
            for key, moving in pending.items():
                born = key[0] == "node"
                at = key[1] if born else flows[key[1:]].destination
                exits = split.get(key, ()) if at in inside else outside(at, born=born)
                for exit_key, share in exits:
                    if exit_key[0] == "node":
                        od[(source, exit_key[1])] += moving * share
                    else:
                        nxt[exit_key] += moving * share
            pending = {k: v for k, v in nxt.items() if v > config.ipf_tolerance}
            if not pending:
                break
    od = od_module._cut_small_od(od_module._exclude_self_pairs(od), config.delta_min_fraction)
    return od_module._to_od_matrix(od, node_demands)


def patched(real_estimate, arm: str, counts: dict[str, int]):
    def run(graph, observations, node_demands, config, *, is_open_mode, imputed_arcs=()):
        result = real_estimate(
            graph,
            observations,
            node_demands,
            config,
            is_open_mode=is_open_mode,
            imputed_arcs=imputed_arcs,
        )
        flows = od_module._directed_flows(graph, observations)
        if not flows or not any(od_module._missing_observation_by_node(graph, flows).values()):
            counts["no_missing"] += 1
            return result
        known = {e for e, _ in flows} | {e.value for e in imputed_arcs}
        counts["missing_left" if missing_edges(graph, known) else "all_imputed"] += 1
        if arm == "whole":
            return result
        if arm.startswith("scale"):
            factor = float(arm.removeprefix("scale"))
            return replace(
                result,
                od_matrix=tuple(replace(x, demand=x.demand * factor) for x in result.od_matrix),
            )
        od = estimate(
            graph,
            observations,
            node_demands,
            config,
            is_open_mode=is_open_mode,
            imputed=arm == "sections",
        )
        return replace(result, od_matrix=od)

    return run


COUNTS = ("no_missing", "all_imputed", "missing_left")
ARMS = ("whole", "sections", "sections_raw")
