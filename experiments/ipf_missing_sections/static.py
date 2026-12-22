from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

import sections  # noqa: E402

from devtools import pipeline, scenario_base  # noqa: E402
from devtools import scenarios as catalog  # noqa: E402
from flow_control.forecasting import forecaster  # noqa: E402

build_scenario = scenario_base.build_consistent_observations_and_history


def _l1(a: dict, b: dict) -> float:
    return sum(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in a.keys() | b.keys())


def main() -> None:
    truths: list[dict] = []

    def capture(graph, od_flows, *args, **kwargs):
        truth: dict = {}
        for od in od_flows:
            key = (od.origin.value, od.destination.value)
            truth[key] = truth.get(key, 0.0) + od.rate
        truths.append(truth)
        return build_scenario(graph, od_flows, *args, **kwargs)

    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("devtools.scenarios") and hasattr(
            module, "build_consistent_observations_and_history"
        ):
            module.build_consistent_observations_and_history = capture
    print("| scenario | sections | truth | " + " | ".join(sections.ARMS) + " |")
    print("|" + "---|" * (3 + len(sections.ARMS)))
    for name in sorted(catalog.SCENARIOS):
        truths.clear()
        scenario = catalog.get_scenario(name)
        if not truths:
            continue
        cells = []
        for arm in sections.ARMS:
            counts = dict.fromkeys(sections.COUNTS, 0)
            patched = sections.patched(forecaster.estimate_od, arm, counts)
            with mock.patch.object(forecaster, "estimate_od", patched):
                result = pipeline.forecast(
                    graph=scenario.graph,
                    observations=scenario.observations,
                    history_digest=scenario.history_digest,
                    references=scenario.references,
                    triggered_edges=(),
                    config=scenario.configs.forecasting,
                    mode=pipeline.decide_mode(scenario),
                )
            od = {(o.origin.value, o.destination.value): o.demand for o in result.od_matrix}
            cells.append(f"{_l1(od, truths[-1]):.2f}")
        kind = "".join(k for k, v in counts.items() if v)
        total = sum(truths[-1].values())
        print(f"| {name} | {kind} | {total:.1f} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
