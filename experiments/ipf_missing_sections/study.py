from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "od_pair_swap"))

import sections  # noqa: E402
import swap  # noqa: E402
from swap import h  # noqa: E402

from flow_control.forecasting import forecaster  # noqa: E402

SCHOOL = (
    "school-steady-noise",
    "school-spread-k1-per-report",
    "school-relay-k1-per-report",
    "school-simultaneous-spread-k1-per-report",
)


def _task(job: tuple[str, int, str]) -> dict:
    scenario, seed, arm = job
    counts = dict.fromkeys(sections.COUNTS, 0)
    kept: dict = {}
    scope, _, rest = arm.partition("+")
    with ExitStack() as stack:
        stack.enter_context(
            mock.patch.object(
                forecaster,
                "estimate_od",
                sections.patched(forecaster.estimate_od, scope, counts),
            )
        )
        real_simulate = h.simulate

        def simulate(*args, **kwargs):
            kept["run"] = real_simulate(*args, **kwargs)
            return kept["run"]

        stack.enter_context(mock.patch.object(h, "simulate", simulate))
        row = swap._task((scenario, seed, rest or "base"))
    metrics = h.run_metrics(kept["run"])
    row["arm"] = arm
    row["estimations"] = counts
    row["missing_od"] = metrics["missing_in"]
    row["spurious_od"] = metrics["spurious"]
    row["fire_vs_oracle"] = metrics["fire_vs_oracle_all"]
    return row


def main() -> None:
    seeds = [int(s) for s in sys.argv[1].split(",")]
    scenarios = sys.argv[2].split(",") if sys.argv[2] else SCHOOL
    arms = sys.argv[3].split(",")
    label = sys.argv[4]
    jobs = [(s, seed, a) for s in scenarios for a in arms for seed in seeds]
    with ProcessPoolExecutor(max_workers=4, initializer=h._silence_solver) as pool:
        rows = list(pool.map(_task, jobs))
    path = HERE / "results" / f"{label}.json"
    path.write_text(json.dumps(rows))


if __name__ == "__main__":
    main()
