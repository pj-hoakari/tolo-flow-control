from __future__ import annotations

import json
import statistics
import sys
from itertools import groupby
from pathlib import Path

MEANS = (
    "od_total",
    "truth_total",
    "missing_od",
    "spurious_od",
    "set_change",
    "swap",
    "churn",
    "probe_ri_l1",
    "probe_oracle_ri_l1",
    "probe_vs_oracle",
    "fire_ri_l1",
    "fire_oracle_ri_l1",
    "fire_vs_oracle",
)


def _mean(values: list[float | None]) -> str:
    kept = [v for v in values if v is not None]
    return f"{statistics.fmean(kept):.3f}" if kept else "-"


def _calls(rows: list[dict], kind: str) -> str:
    calls = [c for r in rows for c in r["calls"] if c["kind"] == kind]
    if not calls:
        return "-"
    changed = sum(c["revert_changed"] for c in calls)
    nudged = sum(c["nudge_changed"] for c in calls)
    l1 = _mean([c["revert_l1"] for c in calls])
    return f"{changed}/{len(calls)} (L1 {l1}, nudge {nudged})"


def main() -> None:
    rows = [r for path in sys.argv[1:] for r in json.loads(Path(path).read_text())]
    rows.sort(key=lambda r: (r["scenario"], r["arm"], r["seed"]))
    header = ("scenario", "arm", "runs", *MEANS, "revert probe", "revert fire", "estimations")
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for (scenario, arm), group in groupby(rows, key=lambda r: (r["scenario"], r["arm"])):
        runs = list(group)
        counts = {k: sum(r["estimations"][k] for r in runs) for k in runs[0]["estimations"]}
        cells = [
            scenario,
            arm,
            str(len(runs)),
            *(_mean([r[m] for r in runs]) for m in MEANS),
            _calls(runs, "probe"),
            _calls(runs, "fire"),
            " ".join(f"{k}={v}" for k, v in counts.items() if v),
        ]
        print("| " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
