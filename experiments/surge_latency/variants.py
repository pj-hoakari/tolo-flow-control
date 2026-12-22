from __future__ import annotations

import itertools
import math
import random
import statistics
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta

from devtools.timeline import runner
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


def residual_floor_rate(
    series: Series, resolution_min: float | None = None, k: float = 1.0
) -> float | None:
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
    return rate - k * se / y_mean * 100.0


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


def held_rate(series: Series, hold_min: float) -> float | None:
    # 新しい設定値の案: 急増が hold_min 分続いたときだけ超過とみなす。
    # 窓の終わりを直近 hold_min 分の観測時刻ずつずらし、急増の値の最小を返す
    rate = _slope(series)
    if rate is None:
        return None
    last = series[-1][0]
    rates = [rate]
    for end, _ in series[:-1]:
        if end < last - timedelta(minutes=hold_min):
            continue
        earlier = tuple(p for p in series if p[0] <= end)
        if len(earlier) < 2 or statistics.mean(v for _, v in earlier) <= triggers.EPSILON_FLOW:
            return None
        before = _slope(earlier)
        if before is None:
            return None
        rates.append(before)
    return min(rates)


def _surge_hold(hold_min: float) -> Callable[[], None]:
    def install() -> None:
        triggers._slope_percent_per_min = lambda series: held_rate(series, hold_min)

    return install


def _theta(theta: float) -> Callable[[], None]:
    # 既存の θ を上げた場合と同じ判定になるよう、急増の値を 5/θ 倍する
    def install() -> None:
        triggers._slope_percent_per_min = lambda series: (
            None if (rate := _slope(series)) is None else rate * 5.0 / theta
        )

    return install


def _residual_k(k: float) -> Callable[[], None]:
    def install() -> None:
        triggers._slope_percent_per_min = lambda series: residual_floor_rate(series, 1.0, k)

    return install


def _flow_floor(floor: float) -> Callable[[], None]:
    # 新しい設定値の案: 窓の平均流量が floor 人/分に満たない辺は急増を判定しない。
    # 絶対量の下限なので、利得に対する不変性（ADR-0168）とは両立しない
    def install() -> None:
        triggers._slope_percent_per_min = lambda series: (
            None if statistics.mean(v for _, v in series) < floor else _slope(series)
        )

    return install


def relative_noise(series: Series) -> float | None:
    # 1 点ごとの揺れの大きさを平均で割る。隣り合う点の差の MAD から推定するので、
    # 傾きに引きずられない。流量と停滞を同じ倍率で変えても値は変わらない
    values = [v for _, v in series]
    mean = statistics.mean(values)
    if mean <= triggers.EPSILON_FLOW or len(values) < 4:
        return None
    diffs = [b - a for a, b in itertools.pairwise(values)]
    center = statistics.median(diffs)
    mad = statistics.median(abs(d - center) for d in diffs)
    return 1.4826 * mad / math.sqrt(2.0) / mean


def _noise_gate(limit: float) -> Callable[[], None]:
    # 新しい設定値の案: 揺れの大きさが limit を超える窓では急増を判定しない
    def install() -> None:
        def gated(series: Series) -> float | None:
            noise = relative_noise(series)
            return None if noise is None or noise > limit else _slope(series)

        triggers._slope_percent_per_min = gated

    return install


_SHARE: dict[int, float] = {}


def _share_gate(floor: float) -> Callable[[], None]:
    # 新しい設定値の案: 会場で平均流量が最も多い辺に対する比が floor に満たない辺は
    # 急増を判定しない。全辺に共通の倍率では比が変わらない
    def install() -> None:
        assess = handler.assess_elements

        def assess_with_share(*args, **kwargs):
            states = assess(*args, **kwargs)
            means = {
                edge: statistics.mean(v for _, v in state.line)
                for edge, state in states.items()
                if state.line
            }
            top = max(means.values(), default=0.0)
            _SHARE.clear()
            for edge, state in states.items():
                if edge in means and top > 0.0:
                    _SHARE[id(state.line)] = means[edge] / top
            return states

        handler.assess_elements = assess_with_share
        triggers._slope_percent_per_min = lambda series: (
            None if _SHARE.get(id(series), 1.0) < floor else _slope(series)
        )

    return install


def _gained_count(count: int, gain: float, rng: random.Random) -> int:
    # 観測点のゲイン: 1 人を gain 回数える。1 未満なら取りこぼし（二項）、
    # 1 を超えれば一部を二重に数える。期待値は count × gain
    whole = int(gain)
    extra = gain - whole
    return whole * count + sum(rng.random() < extra for _ in range(count))


def _with_gain(gain: float, inner: Callable[[], None]) -> Callable[[], None]:
    # 検証用: すべての観測点のライン通過とエリア内検知人数に同じゲインを掛ける。
    # 同じ観測点の 2 つの量はゲインがほぼ等しい（要件 v0 §2.3.2）ので同じ値にする
    def install() -> None:
        inner()
        measure = runner._measure

        def measure_with_gain(spec, *args, **kwargs):
            m = measure(spec, *args, **kwargs)
            rng = random.Random(f"{spec.seed}|gain|{m.point_id}|{m.end_us}")
            return replace(
                m,
                count_in=_gained_count(m.count_in, gain, rng),
                count_out=_gained_count(m.count_out, gain, rng),
                detected=m.detected * gain,
            )

        runner._measure = measure_with_gain

    return install


GAINS = (0.5, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0)


VARIANTS: dict[str, Callable[[], None]] = {
    "noise-gate-0.6": _noise_gate(0.6),
    "noise-gate-0.7": _noise_gate(0.7),
    "noise-gate-0.8": _noise_gate(0.8),
    "noise-gate-0.9": _noise_gate(0.9),
    "noise-gate-1.0": _noise_gate(1.0),
    "share-gate-0.25": _share_gate(0.25),
    "share-gate-0.35": _share_gate(0.35),
    "share-gate-0.5": _share_gate(0.5),
    "flow-floor-2": _flow_floor(2.0),
    "flow-floor-3": _flow_floor(3.0),
    "surge-hold-1": _surge_hold(1.0),
    "surge-hold-2": _surge_hold(2.0),
    "surge-hold-3": _surge_hold(3.0),
    "surge-hold-4": _surge_hold(4.0),
    "theta-6": _theta(6.0),
    "theta-7": _theta(7.0),
    "residual-floor-resolution-1.25se": _residual_k(1.25),
    "residual-floor-resolution-1.5se": _residual_k(1.5),
    "residual-floor-resolution-2se": _residual_k(2.0),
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
VARIANTS.update(
    {
        f"{name}@g{gain}": _with_gain(gain, VARIANTS[name])
        for name in ("base", "flow-floor-3")
        for gain in GAINS
    }
)
