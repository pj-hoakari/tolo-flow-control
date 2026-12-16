from __future__ import annotations

import math
from dataclasses import dataclass, replace

from ..scenarios._school import school_gathering_od_specs
from .spec import FLAT, CyclePolicy, Demand, RunSpec, Shape, Standing, split_devices


@dataclass(frozen=True)
class TimelineScenario:
    name: str
    falsifies: str
    spec: RunSpec
    seeds: tuple[int, ...]
    references: tuple[str, ...] = ()

    def run_spec(self, seed: int) -> RunSpec:
        return replace(self.spec, seed=seed)


VENUE_ANCHORS = (
    "edge:e_hallA_j2",
    "edge:e_hallB_j2",
    "edge:e_in_j1",
    "edge:e_j1_hallA",
    "edge:e_j1_hallB",
    "edge:e_j1_j2",
    "edge:e_j2_out",
    "node:hallA",
    "node:hallB",
)
HOT_PATH = ("e_in_j1", "e_j1_hallA", "e_hallA_j2", "e_j2_out")
ONSET = 30.0
PERSIST_ONSET = 20.0
SEEDS_STEADY = tuple(range(5))
SEEDS_LATENCY = tuple(range(10))
SEEDS_PERSIST = tuple(range(10))


def _venue(
    name: str,
    *,
    hot: Shape = FLAT,
    hall_b: Shape = FLAT,
    standing: tuple[Standing, ...] = (),
    devices: int = 1,
    staggered: bool = True,
    policy: CyclePolicy = CyclePolicy.PER_REPORT,
    history_min: float = 241.0,
    duration_min: float = ONSET + 60.0,
    onset_min: float | None = ONSET,
    noise: str | None = "p5",
    probe: bool = False,
    scale: float = 1.0,
) -> RunSpec:
    return RunSpec(
        name=name,
        preset="venue",
        demands=(
            Demand("in", "out", 12.0 * scale, HOT_PATH, hot),
            Demand(
                "in",
                "out",
                8.0 * scale,
                ("e_in_j1", "e_j1_hallB", "e_hallB_j2", "e_j2_out"),
                hall_b,
            ),
            Demand("in", "out", 4.0 * scale, ("e_in_j1", "e_j1_j2", "e_j2_out")),
        ),
        devices=split_devices(VENUE_ANCHORS, devices, staggered=staggered),
        node_people={"hallA": 20.0, "hallB": 15.0},
        standing=standing,
        policy=policy,
        history_min=history_min,
        duration_min=duration_min,
        onset_min=onset_min,
        noise=noise,
        demand_probe=probe,
    )


def _school_steady(
    name: str,
    *,
    up_shape: Shape = FLAT,
    down_shape: Shape = FLAT,
    standing: tuple[Standing, ...] = (),
    devices: int = 1,
    duration_min: float = 120.0,
    onset_min: float | None = None,
    probe: bool = True,
) -> RunSpec:
    up = school_gathering_od_specs(staircase="north")
    down = school_gathering_od_specs(staircase="south")
    demands = tuple(
        Demand(
            od.origin.value,
            od.destination.value,
            od.rate,
            tuple(e.value for e in od.path or ()),
            up_shape,
        )
        for od in up
    ) + tuple(
        Demand(
            od.destination.value,
            od.origin.value,
            od.rate,
            tuple(e.value for e in reversed(od.path or ())),
            down_shape,
        )
        for od in down
    )
    anchors = (
        "edge:e_entrance_hall_f1",
        "edge:e_hall_f6_goal",
        *(f"edge:e_{side}_stairs_f{f}_{f + 1}" for side in ("north", "south") for f in range(1, 6)),
        *(f"node:elevator_hall_f{f}" for f in range(1, 7)),
    )
    return RunSpec(
        name=name,
        preset="school",
        demands=demands,
        devices=split_devices(anchors, devices),
        node_people={f"elevator_hall_f{f}": 5.0 for f in range(1, 7)},
        standing=standing,
        duration_min=duration_min,
        onset_min=onset_min,
        demand_probe=probe,
    )


DWELL_TURNOVER = (
    Demand("in", "hallA", 6.0, ("e_in_j1", "e_j1_hallA")),
    Demand("hallA", "out", 6.0, ("e_hallA_j2", "e_j2_out")),
)


def _with_dwell(spec: RunSpec) -> RunSpec:
    return replace(spec, demands=spec.demands + DWELL_TURNOVER)


FILL_ONSET = 30.0
DRAIN_ONSET = 60.0
TRANSFER_MIN = 10.0
TRANSFER_RATE = 6.0
TRANSFER_PEOPLE = TRANSFER_RATE * TRANSFER_MIN


def _transfer(origin: str, destination: str, path: tuple[str, ...], onset: float):
    return (
        Demand(
            origin, destination, TRANSFER_RATE, path, Shape("pulse", 1.0, onset, 0.0, TRANSFER_MIN)
        ),
        Standing(f"node:{origin}", -TRANSFER_PEOPLE, onset, TRANSFER_MIN),
        Standing(f"node:{destination}", TRANSFER_PEOPLE, onset, TRANSFER_MIN),
    )


def _venue_fill_drain(name: str, noise: str | None) -> RunSpec:
    fill_demand, _, fill_standing = _transfer("in", "hallA", ("e_in_j1", "e_j1_hallA"), FILL_ONSET)
    drain_demand, drain_standing, _ = _transfer(
        "hallA", "out", ("e_hallA_j2", "e_j2_out"), DRAIN_ONSET
    )
    spec = _venue(
        name,
        standing=(fill_standing, drain_standing),
        duration_min=DRAIN_ONSET + 30.0,
        onset_min=FILL_ONSET,
        noise=noise,
        probe=True,
    )
    return replace(spec, demands=(*spec.demands, fill_demand, drain_demand))


RING_ANCHORS = (*(f"edge:e{i}" for i in range(6)), "node:n0", "node:n3")
RING_OUT = ("e0", "e1", "e2")
RING_BACK = ("e3", "e4", "e5")


def _ring_transfer(name: str, noise: str | None) -> RunSpec:
    out_demand, *out_standing = _transfer("n0", "n3", RING_OUT, FILL_ONSET)
    back_demand, *back_standing = _transfer("n3", "n0", RING_BACK, DRAIN_ONSET)
    return RunSpec(
        name=name,
        preset="closed-ring",
        demands=(
            Demand("n0", "n3", 10.0, RING_OUT),
            Demand("n3", "n0", 10.0, RING_BACK),
            out_demand,
            back_demand,
        ),
        devices=split_devices(RING_ANCHORS, 1),
        node_people={"n0": 20.0 + TRANSFER_PEOPLE, "n3": 20.0},
        standing=(*out_standing, *back_standing),
        duration_min=DRAIN_ONSET + 30.0,
        onset_min=FILL_ONSET,
        noise=noise,
        demand_probe=True,
    )


RAMP4 = Shape("ramp", 4.0, ONSET, 15.0)
STEP3 = Shape("step", 3.0, ONSET)
PERSIST = Shape("waves", 4.0, PERSIST_ONSET, 15.0, 30.0)
PLATEAU = Shape("ramp", 4.0, PERSIST_ONSET, 15.0)
PERSIST_STANDING = (Standing("edge:e_j1_hallA", 5.0, PERSIST_ONSET, 5.0),)
SURGE_STANDING = (Standing("edge:e_j1_hallA", 5.0, ONSET, 5.0),)
COLD_ONSET = 5.0
RAMP2 = Shape("ramp", 2.0, ONSET, 15.0)
SLOW45 = Shape("ramp", 4.0, ONSET, 45.0)
BURSTS = Shape("burst", 3.0, -241.0, 3.0, 15.0)
DIP = Shape("burst", 0.3, ONSET, 10.0)


def _persist(
    name: str,
    *,
    devices: int,
    noise: str | None,
    policy: CyclePolicy = CyclePolicy.PER_REPORT,
    staggered: bool = True,
) -> RunSpec:
    return _venue(
        name,
        hot=PERSIST,
        standing=PERSIST_STANDING,
        devices=devices,
        staggered=staggered,
        policy=policy,
        duration_min=PERSIST_ONSET + 120.0,
        onset_min=PERSIST_ONSET,
        noise=noise,
    )


GROWTH = Shape("exp", math.exp(0.06 * 120.0), PERSIST_ONSET, 120.0)
WORSEN_ONSET = 52.0
WORSEN = replace(PLATEAU, then=Shape("ramp", 3.0, WORSEN_ONSET, 5.0))
WORSEN_STANDING = (*PERSIST_STANDING, Standing("edge:e_j1_hallA", 20.0, WORSEN_ONSET, 5.0))
MILD = Shape("exp", math.exp(0.06 * 30.0), PERSIST_ONSET, 30.0)
NO_DIVERSITY = 99
DEFAULT_DIVERSITY = 3
SPREAD_ONSET = 45.0
SPREAD_A = Shape("ramp", 4.0, SPREAD_ONSET, 15.0)
SPREAD_STANDING = (
    Standing("edge:e_j1_hallB", 5.0, PERSIST_ONSET, 5.0),
    Standing("edge:e_j1_hallA", 5.0, SPREAD_ONSET, 5.0),
)
RELAY_ONSET = 22.0
RELAY_B = Shape("exp", GROWTH.factor, RELAY_ONSET, 120.0)
CADENCES: tuple[tuple[str, int, bool, CyclePolicy, float], ...] = (
    ("k1-per-report", 1, True, CyclePolicy.PER_REPORT, 30.0),
    ("k4-per-report", 4, True, CyclePolicy.PER_REPORT, 30.0),
    ("k4-aligned-per-report", 4, False, CyclePolicy.PER_REPORT, 30.0),
    ("k4-fixed30", 4, True, CyclePolicy.FIXED_INTERVAL, 30.0),
    ("k4-fixed15", 4, True, CyclePolicy.FIXED_INTERVAL, 15.0),
)


def _held(
    prefix: str,
    falsifies: str,
    hot: Shape,
    standing: tuple[Standing, ...],
    duration_min: float,
    *,
    hall_b: Shape = FLAT,
    diversity: int = NO_DIVERSITY,
    cadences: tuple[tuple[str, int, bool, CyclePolicy, float], ...] = CADENCES,
) -> list[TimelineScenario]:
    reference = f"{prefix}-{CADENCES[0][0]}"
    return [
        TimelineScenario(
            f"{prefix}-{suffix}",
            falsifies,
            replace(
                _venue(
                    f"{prefix}-{suffix}",
                    hot=hot,
                    hall_b=hall_b,
                    standing=standing,
                    devices=devices,
                    staggered=staggered,
                    policy=policy,
                    duration_min=duration_min,
                    onset_min=PERSIST_ONSET,
                ),
                interval_s=interval_s,
                config={"queue_diversity_threshold": diversity},
            ),
            SEEDS_PERSIST,
            references=() if f"{prefix}-{suffix}" == reference else (reference,),
        )
        for suffix, devices, staggered, policy, interval_s in cadences
    ]


REVISIT_ONSET = 20.0
REVISIT_FIRST_MIN = 11.0
REVISIT_RELAY_ONSET = 55.0
REVISIT_SPREAD_ONSET = 85.0
REVISIT_RATE = 4.0
REVISIT_FACTOR = 10.0


def _north_extra(lower: int, upper: int, onset: float, length: float) -> Demand:
    return Demand(
        f"elevator_hall_f{lower}",
        f"elevator_hall_f{upper}",
        REVISIT_RATE,
        (
            f"e_hall_north_landing_f{lower}",
            *(f"e_north_stairs_f{f}_{f + 1}" for f in range(lower, upper)),
            f"e_hall_north_landing_f{upper}",
        ),
        Shape("ramp", REVISIT_FACTOR, onset, 10.0, then=Shape("pulse", 1.0, onset, 0.0, length)),
    )


def _school_simultaneous_spread(name: str, devices: int) -> RunSpec:
    spec = _school_steady(
        name,
        down_shape=Shape("ramp", 4.0, REVISIT_RELAY_ONSET, 15.0),
        standing=(
            Standing("edge:e_north_stairs_f1_2", 5.0, REVISIT_ONSET, 5.0),
            Standing("edge:e_north_stairs_f1_2", -5.0, REVISIT_ONSET + REVISIT_FIRST_MIN, 0.5),
            Standing("edge:e_south_stairs_f1_2", 5.0, REVISIT_RELAY_ONSET, 5.0),
            Standing("edge:e_north_stairs_f1_2", 5.0, REVISIT_SPREAD_ONSET, 5.0),
            Standing("edge:e_north_stairs_f3_4", 5.0, REVISIT_SPREAD_ONSET, 5.0),
        ),
        devices=devices,
        duration_min=REVISIT_SPREAD_ONSET + 60.0,
        onset_min=REVISIT_SPREAD_ONSET,
        probe=False,
    )
    return replace(
        spec,
        demands=(
            *spec.demands,
            _north_extra(1, 2, REVISIT_ONSET, REVISIT_FIRST_MIN),
            _north_extra(1, 2, REVISIT_SPREAD_ONSET, 60.0),
            _north_extra(2, 5, REVISIT_SPREAD_ONSET, 60.0),
        ),
    )


COUNTERFLOW_ONSET = 30.0
COUNTERFLOW_DECLINE = 75.0
COUNTERFLOW_CAPACITY = {"e_j1_hallA": 25.0}
COUNTERFLOW_SUSTAINED = Shape("step", 4.0, COUNTERFLOW_ONSET)
COUNTERFLOW_SURGE = replace(
    COUNTERFLOW_SUSTAINED, then=Shape("ramp", 1.0 / 4.0, COUNTERFLOW_DECLINE, 5.0)
)


def _venue_counterflow(
    name: str, *, surge: Shape, noise: str | None, duration_min: float = COUNTERFLOW_DECLINE + 90.0
) -> RunSpec:
    spec = _venue(
        name,
        hot=surge,
        duration_min=duration_min,
        onset_min=COUNTERFLOW_ONSET if surge is not FLAT else None,
        noise=noise,
        scale=0.5,
    )
    return replace(
        spec,
        demands=(*spec.demands, Demand("hallA", "in", 4.0, ("e_j1_hallA", "e_in_j1"), surge)),
        capacities=COUNTERFLOW_CAPACITY,
        adopt_directions=True,
    )


def _scenarios() -> list[TimelineScenario]:
    out = [
        TimelineScenario(
            "venue-steady-noise",
            "P2 P3",
            _venue("venue-steady-noise", duration_min=120.0, onset_min=None, probe=True),
            SEEDS_STEADY,
        ),
        TimelineScenario(
            "venue-steady-dwell",
            "P3",
            _with_dwell(
                _venue("venue-steady-dwell", duration_min=120.0, onset_min=None, probe=True)
            ),
            SEEDS_STEADY,
        ),
        TimelineScenario(
            "venue-surge-ramp4", "latency", _venue("venue-surge-ramp4", hot=RAMP4), SEEDS_LATENCY
        ),
        TimelineScenario(
            "venue-surge-step3", "latency", _venue("venue-surge-step3", hot=STEP3), SEEDS_LATENCY
        ),
        TimelineScenario(
            "venue-surge-ramp4-hist15",
            "P4",
            _venue("venue-surge-ramp4-hist15", hot=RAMP4, history_min=15.0),
            SEEDS_LATENCY,
        ),
        TimelineScenario(
            "venue-surge-ramp4-hist0",
            "P4",
            _venue("venue-surge-ramp4-hist0", hot=RAMP4, history_min=0.0),
            SEEDS_LATENCY,
        ),
    ]
    for noise, suffix, seeds in (("p5", "", SEEDS_PERSIST), (None, "-clean", (0,))):
        k1_report = f"venue-persist-k1-per-report{suffix}"
        k1_fixed = f"venue-persist-k1-fixed30{suffix}"
        k4_fixed = f"venue-persist-k4-fixed30{suffix}"
        prop = "P2" if suffix == "" else "P1"
        out += [
            TimelineScenario(k1_report, prop, _persist(k1_report, devices=1, noise=noise), seeds),
            TimelineScenario(
                f"venue-persist-k4-per-report{suffix}",
                "P1",
                _persist(f"venue-persist-k4-per-report{suffix}", devices=4, noise=noise),
                seeds,
                references=(k1_report, k4_fixed),
            ),
            TimelineScenario(
                f"venue-persist-k4-aligned-per-report{suffix}",
                "P1",
                _persist(
                    f"venue-persist-k4-aligned-per-report{suffix}",
                    devices=4,
                    staggered=False,
                    noise=noise,
                ),
                seeds,
                references=(k1_report,),
            ),
            TimelineScenario(
                k1_fixed,
                prop,
                _persist(k1_fixed, devices=1, policy=CyclePolicy.FIXED_INTERVAL, noise=noise),
                seeds,
            ),
            TimelineScenario(
                k4_fixed,
                "P1",
                _persist(k4_fixed, devices=4, policy=CyclePolicy.FIXED_INTERVAL, noise=noise),
                seeds,
                references=(k1_fixed,),
            ),
        ]
    out.append(
        TimelineScenario(
            "venue-persist-plateau",
            "P2",
            _venue(
                "venue-persist-plateau",
                hot=PLATEAU,
                standing=PERSIST_STANDING,
                duration_min=PERSIST_ONSET + 120.0,
                onset_min=PERSIST_ONSET,
            ),
            SEEDS_PERSIST,
        )
    )
    out += _held("venue-growth", "P1", GROWTH, PERSIST_STANDING, PERSIST_ONSET + 140.0)
    out += _held("venue-worsen", "refire", WORSEN, WORSEN_STANDING, PERSIST_ONSET + 120.0)
    out += _held("venue-mild", "P2", MILD, PERSIST_STANDING, PERSIST_ONSET + 120.0)
    out += _held(
        "venue-growth-with-diversity",
        "P1 P2",
        GROWTH,
        PERSIST_STANDING,
        PERSIST_ONSET + 140.0,
        diversity=DEFAULT_DIVERSITY,
        cadences=(CADENCES[0], CADENCES[1], CADENCES[3]),
    )
    out += _held(
        "venue-worsen-with-diversity",
        "refire",
        WORSEN,
        WORSEN_STANDING,
        PERSIST_ONSET + 120.0,
        diversity=DEFAULT_DIVERSITY,
        cadences=(CADENCES[0], CADENCES[1], CADENCES[3]),
    )
    out += _held(
        "venue-growth-diversity1",
        "P1 P2",
        GROWTH,
        PERSIST_STANDING,
        PERSIST_ONSET + 140.0,
        diversity=1,
        cadences=CADENCES[:2],
    )
    out += _held(
        "venue-spread-diversity1",
        "refire",
        SPREAD_A,
        SPREAD_STANDING,
        PERSIST_ONSET + 120.0,
        hall_b=PLATEAU,
        diversity=1,
        cadences=CADENCES[:2],
    )
    out += [
        TimelineScenario(
            f"venue-persist-plateau-hist{history:g}",
            "P4",
            _venue(
                f"venue-persist-plateau-hist{history:g}",
                hot=PLATEAU,
                standing=PERSIST_STANDING,
                history_min=history,
                duration_min=PERSIST_ONSET + 60.0,
                onset_min=PERSIST_ONSET,
            ),
            SEEDS_LATENCY,
        )
        for history in (15.0, 0.0)
    ]
    out += [
        TimelineScenario(
            "venue-persist-plateau-cold5",
            "P4",
            _venue(
                "venue-persist-plateau-cold5",
                hot=Shape("ramp", 4.0, COLD_ONSET, 15.0),
                standing=(Standing("edge:e_j1_hallA", 5.0, COLD_ONSET, 5.0),),
                history_min=0.0,
                duration_min=COLD_ONSET + 60.0,
                onset_min=COLD_ONSET,
            ),
            SEEDS_LATENCY,
        ),
        TimelineScenario(
            "venue-surge-ramp2-standing",
            "latency",
            _venue("venue-surge-ramp2-standing", hot=RAMP2, standing=SURGE_STANDING),
            SEEDS_LATENCY,
        ),
        TimelineScenario(
            "venue-surge-slow45-standing",
            "latency",
            _venue("venue-surge-slow45-standing", hot=SLOW45, standing=SURGE_STANDING),
            SEEDS_LATENCY,
        ),
        TimelineScenario(
            "venue-standing-steady-flow",
            "P2",
            _venue(
                "venue-standing-steady-flow",
                standing=SURGE_STANDING,
                duration_min=120.0,
                onset_min=None,
            ),
            SEEDS_STEADY,
        ),
        TimelineScenario(
            "venue-steady-low-p10",
            "P2",
            _venue(
                "venue-steady-low-p10",
                duration_min=120.0,
                onset_min=None,
                noise="p10",
                scale=5.0 / 12.0,
            ),
            SEEDS_STEADY,
        ),
        TimelineScenario(
            "venue-standing-steady-low-p10",
            "P2",
            _venue(
                "venue-standing-steady-low-p10",
                standing=SURGE_STANDING,
                duration_min=120.0,
                onset_min=None,
                noise="p10",
                scale=5.0 / 12.0,
            ),
            SEEDS_STEADY,
        ),
        TimelineScenario(
            "venue-standing-j1j2-steady-low-p10",
            "P2",
            _venue(
                "venue-standing-j1j2-steady-low-p10",
                standing=(Standing("edge:e_j1_j2", 5.0, ONSET, 5.0),),
                duration_min=120.0,
                onset_min=None,
                noise="p10",
                scale=5.0 / 12.0,
            ),
            SEEDS_STEADY,
        ),
        *(
            TimelineScenario(
                f"venue-standing-j1j2-steady-low-p10-{suffix}",
                "P1 P2",
                _venue(
                    f"venue-standing-j1j2-steady-low-p10-{suffix}",
                    standing=(Standing("edge:e_j1_j2", 5.0, ONSET, 5.0),),
                    devices=4,
                    staggered=staggered,
                    duration_min=120.0,
                    onset_min=None,
                    noise="p10",
                    scale=5.0 / 12.0,
                ),
                SEEDS_STEADY,
                references=("venue-standing-j1j2-steady-low-p10",),
            )
            for suffix, staggered in (("k4", True), ("k4-aligned", False))
        ),
        *(
            TimelineScenario(
                f"venue-persist-plateau-{suffix}",
                "P1",
                _venue(
                    f"venue-persist-plateau-{suffix}",
                    hot=PLATEAU,
                    standing=PERSIST_STANDING,
                    devices=4,
                    staggered=staggered,
                    duration_min=PERSIST_ONSET + 120.0,
                    onset_min=PERSIST_ONSET,
                ),
                SEEDS_PERSIST,
                references=("venue-persist-plateau",),
            )
            for suffix, staggered in (("k4", True), ("k4-aligned", False))
        ),
        TimelineScenario(
            "venue-steady-cold",
            "P2 P4",
            _venue("venue-steady-cold", history_min=0.0, duration_min=120.0, onset_min=None),
            SEEDS_STEADY,
        ),
        TimelineScenario(
            "venue-steady-dip",
            "P2",
            _venue("venue-steady-dip", hot=DIP, duration_min=120.0, onset_min=None),
            SEEDS_STEADY,
        ),
    ]
    out += [
        TimelineScenario(
            f"venue-steady-bursts{suffix}",
            "P2" if history > 240.0 else "P2 P4",
            _venue(
                f"venue-steady-bursts{suffix}",
                hot=BURSTS,
                history_min=history,
                duration_min=120.0,
                onset_min=None,
            ),
            SEEDS_STEADY,
        )
        for history, suffix in ((241.0, ""), (15.0, "-hist15"))
    ]
    out.append(
        TimelineScenario(
            "school-steady-noise", "P2 P3", _school_steady("school-steady-noise"), SEEDS_STEADY
        )
    )
    out += [
        TimelineScenario(
            f"school-spread-{suffix}",
            "refire",
            _school_steady(
                f"school-spread-{suffix}",
                up_shape=PLATEAU,
                down_shape=SPREAD_A,
                standing=(
                    Standing("edge:e_north_stairs_f1_2", 5.0, PERSIST_ONSET, 5.0),
                    Standing("edge:e_south_stairs_f1_2", 5.0, SPREAD_ONSET, 5.0),
                ),
                devices=devices,
                duration_min=PERSIST_ONSET + 120.0,
                onset_min=PERSIST_ONSET,
                probe=False,
            ),
            SEEDS_PERSIST,
            references=() if devices == 1 else ("school-spread-k1-per-report",),
        )
        for suffix, devices in (("k1-per-report", 1), ("k4-per-report", 4))
    ]
    out += [
        TimelineScenario(
            f"school-relay-{suffix}",
            "P1 P2",
            _school_steady(
                f"school-relay-{suffix}",
                up_shape=GROWTH,
                down_shape=RELAY_B,
                standing=(
                    Standing("edge:e_north_stairs_f1_2", 5.0, PERSIST_ONSET, 5.0),
                    Standing("edge:e_south_stairs_f1_2", 5.0, RELAY_ONSET, 5.0),
                ),
                devices=devices,
                duration_min=PERSIST_ONSET + 150.0,
                onset_min=PERSIST_ONSET,
                probe=False,
            ),
            SEEDS_PERSIST,
            references=() if devices == 1 else ("school-relay-k1-per-report",),
        )
        for suffix, devices in (("k1-per-report", 1), ("k4-per-report", 4))
    ]
    out += [
        TimelineScenario(
            f"school-simultaneous-spread-{suffix}",
            "refire",
            _school_simultaneous_spread(f"school-simultaneous-spread-{suffix}", devices),
            SEEDS_PERSIST,
            references=() if devices == 1 else ("school-simultaneous-spread-k1-per-report",),
        )
        for suffix, devices in (("k1-per-report", 1), ("k4-per-report", 4))
    ]
    for noise, suffix, seeds in (("p5", "", SEEDS_STEADY), (None, "-clean", (0,))):
        out += [
            TimelineScenario(
                f"venue-fill-drain{suffix}",
                "P3",
                _venue_fill_drain(f"venue-fill-drain{suffix}", noise),
                seeds,
            ),
            TimelineScenario(
                f"ring-transfer{suffix}",
                "P3",
                _ring_transfer(f"ring-transfer{suffix}", noise),
                seeds,
            ),
        ]
    out += [
        TimelineScenario(
            f"venue-counterflow-{suffix}",
            "R2",
            _venue_counterflow(
                f"venue-counterflow-{suffix}", surge=shape, noise="p5", duration_min=duration
            ),
            SEEDS_PERSIST,
        )
        for suffix, shape, duration in (
            ("surge", COUNTERFLOW_SURGE, COUNTERFLOW_DECLINE + 90.0),
            ("sustained", COUNTERFLOW_SUSTAINED, COUNTERFLOW_ONSET + 375.0),
        )
    ]
    out += [
        TimelineScenario(
            f"venue-counterflow-steady{suffix}",
            "P2 R2",
            _venue_counterflow(f"venue-counterflow-steady{suffix}", surge=FLAT, noise=noise),
            seeds,
        )
        for noise, suffix, seeds in (("p5", "", SEEDS_STEADY), (None, "-clean", (0,)))
    ]
    return out


SCENARIOS: dict[str, TimelineScenario] = {s.name: s for s in _scenarios()}
