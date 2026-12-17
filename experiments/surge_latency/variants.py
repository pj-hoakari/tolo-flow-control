from __future__ import annotations

import math
import statistics
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta

from devtools.timeline.observation import default_flow_config
from flow_control.detection import triggers
from flow_control.domain.element_state import BaselineSource, Series
from flow_control.service import handler

HOLD = timedelta(minutes=default_flow_config().high_stagnation_duration_min)


def recent_over_older_rate(series: Series) -> float | None:
    split = series[-1][0] - HOLD
    recent = [(t, v) for t, v in series if t > split]
    older = [(t, v) for t, v in series if t <= split]
    if not recent or not older:
        return None
    older_mean = statistics.mean(v for _, v in older)
    recent_mean = statistics.mean(v for _, v in recent)
    if min(older_mean, recent_mean) <= triggers.EPSILON_FLOW:
        return 0.0
    origin = series[0][0]

    def center(points: list) -> float:
        return statistics.mean((t - origin).total_seconds() / 60.0 for t, _ in points)

    return math.log(recent_mean / older_mean) / (center(recent) - center(older)) * 100.0


_slope = triggers._slope_percent_per_min


def _span_min(series: Series) -> float:
    return (series[-1][0] - series[0][0]).total_seconds() / 60.0


def poisson_floor_rate(series: Series, k: float = 1.0) -> float | None:
    rate = _slope(series)
    if rate is None:
        return None
    mean = statistics.mean(v for _, v in series)
    span = _span_min(series)
    return rate - k * 100.0 * math.sqrt(12.0 / (mean * span)) / span


def residual_floor_rate(series: Series, resolution_min: float | None = None) -> float | None:
    rate = _slope(series)
    if rate is None or len(series) < 3:
        return rate
    origin = series[0][0]
    xs = [(t - origin).total_seconds() / 60.0 for t, _ in series]
    ys = [v for _, v in series]
    x_mean, y_mean = statistics.mean(xs), statistics.mean(ys)
    sxx = sum((x - x_mean) ** 2 for x in xs)
    slope = rate / 100.0 * y_mean
    residual = sum((y - y_mean - slope * (x - x_mean)) ** 2 for x, y in zip(xs, ys, strict=True))
    se = math.sqrt(residual / (len(xs) - 2) / sxx)
    if resolution_min is not None:
        se *= math.sqrt(len(xs) * resolution_min / (_span_min(series) + resolution_min))
    return rate - se / y_mean * 100.0


def _base() -> None:
    pass


def _surge_recent() -> None:
    triggers._slope_percent_per_min = recent_over_older_rate


def _hold_pause() -> None:
    resumed, evaluate = triggers._resumed_watch_since, triggers._evaluate_stagnation
    carried: list = [None]

    def remember(watch, server_time, within, interval):
        carried[0] = watch
        return resumed(watch, server_time, within, interval)

    def paused(basis, beta, since, hold_min, server_time):
        out = evaluate(basis, beta, since, hold_min, server_time)
        watch = carried[0]
        if out.watch_since is not None or watch is None or watch.stagnation_last_held_at is None:
            return out
        return replace(
            out,
            watch_since=watch.stagnation_watch_since,
            last_held_at=watch.stagnation_last_held_at,
        )

    triggers._resumed_watch_since = remember
    triggers._evaluate_stagnation = paused


def _segments() -> None:
    assess, evaluate = handler.assess_elements, triggers._evaluate_stagnation

    def segmented(graph, observations, history, server_time, **kwargs):
        states = assess(graph, observations, history, server_time, **kwargs)
        split = server_time - HOLD
        for edge_id, state in states.items():
            basis = state.stagnation
            if basis is None:
                continue
            window = history.window_series_of(edge_id)
            samples = window.stagnation_samples if window is not None else ()
            recent = [v for t, v in samples if t > split] + [basis.current]
            older = [v for t, v in samples if t <= split]
            older_mean = statistics.mean(older) if older else None
            long_term = basis.baseline if basis.baseline_source is BaselineSource.HISTORY else None
            reference = older_mean if older_mean is not None else long_term
            baseline = long_term if long_term is not None else older_mean
            states[edge_id] = replace(
                state,
                stagnation=None
                if reference is None or baseline is None
                else replace(
                    basis, current=statistics.mean(recent), recent=reference, baseline=baseline
                ),
            )
        return states

    def at_once(basis, beta, since, hold_min, server_time):
        return evaluate(basis, beta, since, 0.0, server_time)

    triggers._slope_percent_per_min = recent_over_older_rate
    handler.assess_elements = segmented
    triggers._evaluate_stagnation = at_once


def _surge_recent_hold_pause() -> None:
    _surge_recent()
    _hold_pause()


def _poisson_floor() -> None:
    triggers._slope_percent_per_min = poisson_floor_rate


def _poisson_floor_2() -> None:
    triggers._slope_percent_per_min = lambda series: poisson_floor_rate(series, 2.0)


def _residual_floor() -> None:
    triggers._slope_percent_per_min = residual_floor_rate


def _residual_floor_resolution() -> None:
    triggers._slope_percent_per_min = lambda series: residual_floor_rate(series, 1.0)


RESOLUTION = timedelta(minutes=1.0)


def confirmed_rate(series: Series) -> float | None:
    # 急増の値を、観測分解能 r だけ前の時点の窓でも確かめる。両方の小さいほうを返す
    rate = _slope(series)
    if rate is None:
        return None
    earlier = tuple(p for p in series if p[0] <= series[-1][0] - RESOLUTION)
    if len(earlier) < 2 or statistics.mean(v for _, v in earlier) <= triggers.EPSILON_FLOW:
        return None
    before = _slope(earlier)
    return None if before is None else min(rate, before)


def _surge_confirm() -> None:
    triggers._slope_percent_per_min = confirmed_rate


def confirmed_residual_rate(series: Series) -> float | None:
    rate = residual_floor_rate(series, 1.0)
    if rate is None:
        return None
    earlier = tuple(p for p in series if p[0] <= series[-1][0] - RESOLUTION)
    if len(earlier) < 2 or statistics.mean(v for _, v in earlier) <= triggers.EPSILON_FLOW:
        return None
    before = residual_floor_rate(earlier, 1.0)
    return None if before is None else min(rate, before)


def _confirm_residual() -> None:
    triggers._slope_percent_per_min = confirmed_residual_rate


VARIANTS: dict[str, Callable[[], None]] = {
    "surge-confirm-r+residual-floor-resolution": _confirm_residual,
    "surge-confirm-r": _surge_confirm,
    "base": _base,
    "surge-recent": _surge_recent,
    "hold-pause": _hold_pause,
    "surge-recent+hold-pause": _surge_recent_hold_pause,
    "segments": _segments,
    "poisson-floor": _poisson_floor,
    "poisson-floor-2se": _poisson_floor_2,
    "residual-floor": _residual_floor,
    "residual-floor-resolution": _residual_floor_resolution,
}
