from __future__ import annotations

import statistics
from collections import Counter
from itertools import pairwise
from typing import Any

from .runner import RunResult

TOLERANCE_MIN = 1.0
GATE_VERDICTS = frozenset({"QUEUED", "SKIPPED_COOLDOWN", "SKIPPED_WARMUP", "SKIPPED_TIME"})


def explains_itself(record: dict[str, Any]) -> bool:
    verdict = record["verdict"]
    if verdict == "OPTIMIZED":
        return bool(record["evidences"])
    if verdict == "SKIPPED_NO_TRIGGER":
        return True
    if verdict == "SKIPPED_COOLDOWN" and record["queue"] == 0:
        return True
    if verdict in GATE_VERDICTS:
        return bool(record["evidences"] or record["warnings"])
    return False


def _review_only(record: dict[str, Any]) -> bool:
    return not record["fired_edges"] and any(
        evidence["source"] == "ONE_WAY_REVIEW" for evidence in record["evidences"]
    )


def _cv(values: list[float]) -> float | None:
    mean = statistics.fmean(values)
    if len(values) < 2 or mean <= 1e-6:
        return None
    return statistics.pstdev(values) / mean


def _l1(a: dict[str, float], b: dict[str, float]) -> float:
    return sum(abs(a.get(key, 0.0) - b.get(key, 0.0)) for key in a.keys() | b.keys())


def run_metrics(result: RunResult) -> dict[str, Any]:
    spec = result.spec
    records = result.records
    fired = [r for r in records if r["verdict"] == "OPTIMIZED" and not _review_only(r)]
    fires = [r["t_min"] for r in fired]
    onset = spec.onset_min
    delay = masked = None
    if onset is not None:
        after = [t for t in fires if t >= onset]
        delay = after[0] - onset if after else None
        before = [r for r in records if r["t_min"] < onset]
        cooldown = before[-1]["cooldown_until_min"] if before else None
        masked = cooldown is not None and cooldown > onset
    l1 = [_l1(a["route_importance"], b["route_importance"]) for a, b in pairwise(fired)]
    demand_totals = [sum(row.values()) for row in result.probe_od]
    flow_totals = [sum(row.values()) for row in result.probe_flows]
    demand_cv = _cv(demand_totals) if demand_totals else None
    flow_cv = _cv(flow_totals) if flow_totals else None
    verdicts = Counter(r["verdict"] for r in records)
    unexplained = Counter(r["verdict"] for r in records if not explains_itself(r))
    return {
        "scenario": spec.name,
        "seed": spec.seed,
        "cycles": len(records),
        "cycles_per_min": len(records) / spec.duration_min,
        "fire_times": fires,
        "fired_edges": [r["fired_edges"] for r in fired],
        "pre_start_fires": len(result.pre_start_fires),
        "false_fires": len(fires) if onset is None else sum(1 for t in fires if t < onset),
        "detection_delay_min": delay,
        "masked_by_cooldown": masked,
        "refire_intervals_min": [b - a for a, b in pairwise(fires)],
        "proposals_per_hour": len(fires) / (spec.duration_min / 60.0),
        "route_importance_l1": statistics.fmean(l1) if l1 else None,
        "route_importance_l1_n": len(l1),
        "probe_demand_total_mean": statistics.fmean(demand_totals) if demand_totals else None,
        "probe_flow_total_mean": statistics.fmean(flow_totals) if flow_totals else None,
        "probe_demand_cv": demand_cv,
        "probe_flow_cv": flow_cv,
        "demand_cv_ratio": demand_cv / flow_cv if demand_cv is not None and flow_cv else None,
        "probe_cycles": len(result.probe_od),
        "explained_share": 1.0 - sum(unexplained.values()) / len(records) if records else None,
        "verdicts": dict(sorted(verdicts.items())),
        "unexplained": dict(sorted(unexplained.items())),
        "first_cycle_p90_edges": result.first_cycle_p90_edges,
        "direction_events": [
            f"{r['t_min']:.1f} {event}" for r in records for event in r.get("direction_events", ())
        ],
        "wall_s": result.wall_s,
    }


def fire_time_mismatches(a: list[float], b: list[float]) -> int:
    i = j = matched = 0
    while i < len(a) and j < len(b):
        if abs(a[i] - b[j]) <= TOLERANCE_MIN:
            matched += 1
            i += 1
            j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    return len(a) + len(b) - 2 * matched


def _quantile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[int(share * (len(ordered) - 1))]


def aggregate(
    runs: dict[str, list[dict[str, Any]]],
    references: dict[str, tuple[str, ...]],
    falsifies: dict[str, str],
) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for name, unordered in runs.items():
        items = sorted(unordered, key=lambda m: m["seed"])
        delays = [m["detection_delay_min"] for m in items if m["detection_delay_min"] is not None]
        onset_runs = [m for m in items if m["masked_by_cooldown"] is not None]
        refires = [v for m in items for v in m["refire_intervals_min"]]
        l1 = [m["route_importance_l1"] for m in items if m["route_importance_l1"] is not None]
        ratios = [m["demand_cv_ratio"] for m in items if m["demand_cv_ratio"] is not None]
        demand_means = [m["probe_demand_total_mean"] for m in items if m["probe_cycles"]]
        flow_means = [m["probe_flow_total_mean"] for m in items if m["probe_cycles"]]
        verdicts: Counter[str] = Counter()
        unexplained: Counter[str] = Counter()
        for m in items:
            verdicts.update(m["verdicts"])
            unexplained.update(m["unexplained"])
        row: dict[str, Any] = {
            "falsifies": falsifies[name],
            "runs": len(items),
            "seeds": [m["seed"] for m in items],
            "cycles_per_min": statistics.fmean(m["cycles_per_min"] for m in items),
            "fires_per_run": statistics.fmean(len(m["fire_times"]) for m in items),
            "fire_times": [m["fire_times"] for m in items],
            "false_fires": sum(m["false_fires"] for m in items),
            "pre_start_fires": sum(m["pre_start_fires"] for m in items),
            "delay_median_min": statistics.median(delays) if delays else None,
            "delay_p10_min": _quantile(delays, 0.1) if delays else None,
            "delay_p90_min": _quantile(delays, 0.9) if delays else None,
            "misses": len(onset_runs) - len(delays) if onset_runs else None,
            "masked_by_cooldown": sum(1 for m in onset_runs if m["masked_by_cooldown"]),
            "refire_min_min": min(refires) if refires else None,
            "refire_median_min": statistics.median(refires) if refires else None,
            "proposals_per_hour": statistics.fmean(m["proposals_per_hour"] for m in items),
            "route_importance_l1": statistics.fmean(l1) if l1 else None,
            "route_importance_l1_n": sum(m["route_importance_l1_n"] for m in items),
            "demand_cv_ratio": statistics.fmean(ratios) if ratios else None,
            "demand_cv_ratio_n": len(ratios),
            "probe_demand_total_mean": statistics.fmean(demand_means) if demand_means else None,
            "probe_flow_total_mean": statistics.fmean(flow_means) if flow_means else None,
            "explained_share": statistics.fmean(m["explained_share"] for m in items),
            "verdicts": dict(sorted(verdicts.items())),
            "unexplained": dict(sorted(unexplained.items())),
            "first_cycle_p90_edges": [m["first_cycle_p90_edges"] for m in items],
            "direction_events": [m["direction_events"] for m in items],
            "wall_s": sum(m["wall_s"] for m in items),
            "invariance_mismatches": None,
            "invariance": {},
        }
        out[name] = row
    for name, row in out.items():
        for reference in references[name]:
            if reference not in out:
                continue
            base = {m["seed"]: m["fire_times"] for m in runs[reference]}
            row["invariance"][reference] = [
                fire_time_mismatches(base[m["seed"]], m["fire_times"])
                for m in sorted(runs[name], key=lambda m: m["seed"])
                if m["seed"] in base
            ]
        if row["invariance"]:
            row["invariance_mismatches"] = sum(next(iter(row["invariance"].values())))
    return out


def _invariance(row: dict[str, Any]) -> str:
    if not row["invariance"]:
        return "-"
    return "<br>".join(
        f"{sum(per_seed)} vs {reference.removeprefix('venue-persist-')}"
        for reference, per_seed in row["invariance"].items()
    )


def _demand(row: dict[str, Any]) -> str:
    if row["probe_demand_total_mean"] is None:
        return "-"
    return (
        f"{_fmt(row['demand_cv_ratio'])} ({row['demand_cv_ratio_n']})"
        f" [{row['probe_demand_total_mean']:.2f} / {row['probe_flow_total_mean']:.1f}]"
    )


def _fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _delay(row: dict[str, Any]) -> str:
    if row["misses"] is None:
        return "-"
    if row["delay_median_min"] is None:
        return f"miss {row['misses']}/{row['runs']}"
    cell = f"{row['delay_median_min']:.1f} [{row['delay_p10_min']:.1f}-{row['delay_p90_min']:.1f}]"
    if row["misses"]:
        cell += f" miss {row['misses']}/{row['runs']}"
    if row["masked_by_cooldown"]:
        cell += f" masked {row['masked_by_cooldown']}"
    return cell


def markdown(summary: dict[str, Any]) -> str:
    rows = summary["scenarios"]
    header = (
        "| scenario | prop | runs | cycles/min | fires/run | false fires | pre-start fires "
        "| delay min (median [p10-p90]) | refire min / median | proposals/h "
        "| invariance mismatches | RI L1 (n) | demand CV ratio (n) [OD / flow per min] "
        "| explained |"
    )
    lines = [
        f"# timeline run-all: {summary['label']}",
        "",
        (
            f"Measured on {summary['created_at']}. Wall time {summary['wall_s']:.0f} s "
            f"with {summary['workers']} workers. Definitions in `devtools/timeline/README.md`."
        ),
        "",
        header,
        "|" + "---|" * 14,
    ]
    for name, row in rows.items():
        refire = (
            "-"
            if row["refire_min_min"] is None
            else f"{row['refire_min_min']:.1f} / {row['refire_median_min']:.1f}"
        )
        lines.append(
            "| "
            + " | ".join(
                [
                    name,
                    row["falsifies"],
                    str(row["runs"]),
                    _fmt(row["cycles_per_min"], 1),
                    _fmt(row["fires_per_run"], 1),
                    str(row["false_fires"]),
                    str(row["pre_start_fires"]),
                    _delay(row),
                    refire,
                    _fmt(row["proposals_per_hour"]),
                    _invariance(row),
                    f"{_fmt(row['route_importance_l1'])} ({row['route_importance_l1_n']})",
                    _demand(row),
                    _fmt(row["explained_share"]),
                ]
            )
            + " |"
        )
    lines += ["", "## Verdicts per scenario (all seeds), unexplained in brackets", ""]
    for name, row in rows.items():
        cells = ", ".join(
            f"{verdict} {count}"
            + (f" [{row['unexplained'][verdict]}]" if verdict in row["unexplained"] else "")
            for verdict, count in row["verdicts"].items()
        )
        lines.append(f"- {name}: {cells}")
    lines += ["", "## Fire times per seed (minutes from t=0)", ""]
    for name, row in rows.items():
        times = "; ".join(
            f"s{seed}: " + (", ".join(f"{t:.1f}" for t in fires) or "none")
            for seed, fires in zip(row["seeds"], row["fire_times"], strict=True)
        )
        extra = "".join(
            f" (vs {reference}: {per_seed})" for reference, per_seed in row["invariance"].items()
        )
        lines.append(f"- {name}{extra}: {times}")
    directed = {
        name: row["direction_events"]
        for name, row in rows.items()
        if any(row.get("direction_events", ()))
    }
    if directed:
        lines += ["", "## Adopted direction changes per seed (minutes from t=0)", ""]
        for name, per_seed in directed.items():
            cells = "; ".join(
                f"s{seed}: " + (", ".join(events) or "none")
                for seed, events in zip(rows[name]["seeds"], per_seed, strict=True)
            )
            lines.append(f"- {name}: {cells}")
    return "\n".join(lines) + "\n"


NUMERIC_KEYS = (
    "cycles_per_min",
    "fires_per_run",
    "false_fires",
    "pre_start_fires",
    "delay_median_min",
    "misses",
    "masked_by_cooldown",
    "refire_min_min",
    "refire_median_min",
    "proposals_per_hour",
    "invariance_mismatches",
    "route_importance_l1",
    "demand_cv_ratio",
    "explained_share",
)


def compare(base: dict[str, Any], against: dict[str, Any]) -> list[str]:
    lines = []
    names = list(dict.fromkeys([*base["scenarios"], *against["scenarios"]]))
    for name in names:
        a, b = base["scenarios"].get(name), against["scenarios"].get(name)
        if a is None or b is None:
            lines.append(f"{name}: only in {'against' if a is None else 'base'}")
            continue
        changes = []
        for key in NUMERIC_KEYS:
            x, y = a.get(key), b.get(key)
            if x == y:
                continue
            if isinstance(x, int | float) and isinstance(y, int | float):
                changes.append(f"{key} {_fmt(x)} -> {_fmt(y)} ({y - x:+.2f})")
            else:
                changes.append(f"{key} {_fmt(x)} -> {_fmt(y)}")
        lines.append(f"{name}: " + ("; ".join(changes) if changes else "no change"))
    return lines
