from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

import swap
from swap import h

from flow_control.domain.enums import NodeKind
from flow_control.forecasting import demand as demand_module
from flow_control.service import handler

HERE = Path(__file__).resolve().parent
PAIR = "entrance>floor6_goal"
WINDOW_MIN = 5.0


def _net5(stack: ExitStack, spec) -> None:
    clock = {"minute": 0.0}
    history: dict[str, dict[float, float]] = {}
    real_forecast, real_staying = handler.forecast, demand_module._staying_demand

    def forecast(graph, observations, *args, **kwargs):
        clock["minute"] = h.minute_of(observations)
        return real_forecast(graph, observations, *args, **kwargs)

    def staying(node, gross_in, gross_out, occupancy, config):
        unobserved = occupancy is None or occupancy.occupancy_delta is None
        if node.kind != NodeKind.GOAL_TRANSIT_MIXED or not unobserved:
            return real_staying(node, gross_in, gross_out, occupancy, config)
        nets = history.setdefault(node.node_id.value, {})
        now = clock["minute"]
        nets[now] = gross_in - gross_out
        window = [v for t, v in nets.items() if now - WINDOW_MIN < t <= now]
        return max(0.0, sum(window) / len(window))

    stack.enter_context(mock.patch.object(handler, "forecast", forecast))
    stack.enter_context(mock.patch.object(demand_module, "_staying_demand", staying))


def _task(job: tuple[str, int, str]) -> dict:
    seed = job[1]
    h.SWITCHES["net5"] = _net5
    solved: list[dict] = []
    kept: dict = {}
    real_optimize, real_simulate = handler.optimize, h.simulate

    def optimize(*args, **kwargs):
        result = real_optimize(*args, **kwargs)
        restrictions, directions, relaxed = swap._proposal(result)
        solved.append(
            {
                "t": h.minute_of(args[1]),
                "od": swap._od(args[2]),
                "ri": h._ri(result),
                "restrictions": restrictions,
                "directions": directions,
                "relaxed": relaxed,
            }
        )
        return result

    def simulate(*args, **kwargs):
        kept["run"] = real_simulate(*args, **kwargs)
        return kept["run"]

    with (
        mock.patch.object(handler, "optimize", optimize),
        mock.patch.object(h, "simulate", simulate),
    ):
        row = swap._task(job)
    run = kept["run"]
    metrics = h.run_metrics(run)
    fires = []
    for cycle in run.cycles:
        if cycle.fire_ri is None:
            continue
        calls = [c for c in solved if abs(c["t"] - cycle.t_min) < 1e-6]
        own = next(c for c in calls if c["od"] == cycle.od)
        truth = next(c for c in calls if c["od"].keys() == cycle.truth.keys())
        fires.append(
            {
                "seed": seed,
                "t": cycle.t_min,
                "pair": cycle.od.get(PAIR, 0.0),
                "od_total": sum(cycle.od.values()),
                "truth_total": sum(cycle.truth.values()),
                "relaxed": len(own["relaxed"]),
                "truth_relaxed": len(truth["relaxed"]),
                "proposals": [own["restrictions"], own["directions"]],
                "truth_proposals": [truth["restrictions"], truth["directions"]],
                "ri_vs_truth": h.l1(own["ri"], truth["ri"]),
            }
        )
    row |= {
        "estimations": {},
        "missing_od": metrics["missing_in"],
        "spurious_od": metrics["spurious"],
        "fire_vs_oracle": metrics["fire_vs_oracle_all"],
        "fires": fires,
        "pair_series": [round(c.od.get(PAIR, 0.0), 2) for c in run.cycles],
    }
    return row


def main() -> None:
    seeds = [int(s) for s in sys.argv[1].split(",")]
    jobs = [
        (s, seed, a)
        for s in sys.argv[2].split(",")
        for a in sys.argv[3].split(",")
        for seed in seeds
    ]
    with ProcessPoolExecutor(max_workers=4, initializer=h._silence_solver) as pool:
        rows = list(pool.map(_task, jobs))
    (HERE / "results" / f"{sys.argv[4]}.json").write_text(json.dumps(rows))
    for row in rows:
        for f in row["fires"]:
            print(row["scenario"], row["arm"], json.dumps(f))


if __name__ == "__main__":
    main()
