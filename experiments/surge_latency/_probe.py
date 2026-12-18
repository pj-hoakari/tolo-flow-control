from __future__ import annotations

import statistics
import sys
from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from devtools.timeline.observation import EPOCH_US, MINUTE_US, US  # noqa: E402
from devtools.timeline.runner import RunResult, simulate  # noqa: E402
from devtools.timeline.spec import RunSpec  # noqa: E402
from flow_control.detection import detector, triggers  # noqa: E402

_EPOCH_S = EPOCH_US / US


@dataclass(frozen=True)
class Row:
    t_min: float
    edge: str
    tier: str
    observation: str
    line_points: int
    surge: float | None
    surge_on: bool
    current: float | None
    recent: float | None
    baseline: float | None
    p90: float | None
    p90_on: bool
    delta_on: bool
    condition_on: bool
    watch_since_min: float | None
    established: bool
    fired: bool


_rows: list[Row] = []
_original_detect = triggers.detect_metric_triggers


def _minute(at: Any) -> float:
    return (at.timestamp() - _EPOCH_S) / 60.0


def _recording_detect(graph, observations, element_states, previous_state, server_time, config):
    result = _original_detect(
        graph, observations, element_states, previous_state, server_time, config
    )
    fired = {t.origin_edge_id for t in result.fired_triggers}
    hold = timedelta(minutes=config.high_stagnation_duration_min)
    for edge in graph.enabled_edges():
        state = element_states[edge.edge_id]
        line = state.surge_line()
        zero = line is not None and statistics.mean(v for _, v in line) <= triggers.EPSILON_FLOW
        surge = None if line is None or zero else triggers._slope_percent_per_min(line)
        basis = state.stagnation_basis()
        if basis is not None and basis.baseline <= 0.0:
            # 基準停滞量 0 は判定不能（ADR-0168）
            basis = None
        stag = None
        if basis is not None:
            carried = triggers._unexpired_watch(
                previous_state.watch_state_of(edge.edge_id), server_time, hold
            )
            stag = triggers._evaluate_stagnation(
                basis,
                config.beta,
                triggers._resumed_watch_since(
                    carried,
                    server_time,
                    state.stale_after,
                    timedelta(seconds=edge.time_resolution_s),
                ),
                config.high_stagnation_duration_min,
                server_time,
            )
        _rows.append(
            Row(
                t_min=_minute(server_time),
                edge=edge.edge_id.value,
                tier=state.history.value,
                observation=state.observation.value,
                line_points=state.line_points,
                surge=surge,
                surge_on=surge is not None and surge > config.surge_rate_threshold_percent_per_min,
                current=None if basis is None else basis.current,
                recent=None if basis is None else basis.recent,
                baseline=None if basis is None else basis.baseline,
                p90=None if basis is None else basis.p90,
                p90_on=bool(stag and stag.percentile_breached),
                delta_on=bool(stag and stag.delta_breached),
                condition_on=bool(
                    stag and stag.delta_breached and (basis.p90 is None or stag.percentile_breached)
                ),
                watch_since_min=None
                if stag is None or stag.watch_since is None
                else _minute(stag.watch_since),
                established=bool(stag and stag.established),
                fired=edge.edge_id in fired,
            )
        )
    return result


detector.detect_metric_triggers = _recording_detect


def probe(spec: RunSpec) -> tuple[RunResult, list[Row]]:
    _rows.clear()
    result = simulate(spec)
    rows = [r for r in _rows if r.t_min >= 0]
    _rows.clear()
    return result, rows


def rows_json(rows: list[Row]) -> list[dict[str, Any]]:
    return [asdict(r) for r in rows]


__all__ = ["MINUTE_US", "Row", "probe", "rows_json"]
