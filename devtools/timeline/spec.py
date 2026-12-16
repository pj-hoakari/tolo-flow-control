from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from flow_control.domain import EdgeID, Graph, NodeID
from flow_control.domain.enums import FlowDirection

from ..scenario_base import _directed_adjacency, _path_from_edge_ids, _shortest_directed_path

BAND_TRANSIT_S = 5.0 / 1.2


@dataclass(frozen=True)
class Shape:
    kind: str = "flat"
    factor: float = 1.0
    onset_min: float = 0.0
    ramp_min: float = 0.0
    period_min: float = 0.0
    then: Shape | None = None

    def at(self, minute: float) -> float:
        return self._own(minute) * (1.0 if self.then is None else self.then.at(minute))

    def _own(self, minute: float) -> float:
        if self.kind == "pulse":
            return 1.0 if 0.0 <= minute - self.onset_min < self.period_min else 0.0
        if self.kind == "flat" or minute < self.onset_min:
            return 1.0
        if self.kind == "step":
            return self.factor
        if self.kind == "burst":
            elapsed = minute - self.onset_min
            if self.period_min:
                elapsed %= self.period_min
            return self.factor if elapsed < self.ramp_min else 1.0
        if self.kind in ("ramp", "waves", "exp"):
            elapsed = minute - self.onset_min
            if self.kind == "waves":
                elapsed %= self.period_min
            progress = min(1.0, elapsed / self.ramp_min)
            if self.kind == "exp":
                return self.factor**progress
            return 1.0 + (self.factor - 1.0) * progress
        raise ValueError(f"unknown shape kind: {self.kind}")


FLAT = Shape()


@dataclass(frozen=True)
class Demand:
    origin: str
    destination: str
    rate: float
    path: tuple[str, ...] | None = None
    shape: Shape = FLAT


@dataclass(frozen=True)
class Standing:
    target: str
    people: float
    onset_min: float = 0.0
    ramp_min: float = 5.0

    def at(self, minute: float) -> float:
        if minute < self.onset_min:
            return 0.0
        return self.people * min(1.0, (minute - self.onset_min) / self.ramp_min)


@dataclass(frozen=True)
class Device:
    device_id: str
    anchors: tuple[str, ...]
    period_s: float = 30.0
    offset_s: float = 0.0
    jitter_s: float = 0.0


class CyclePolicy(Enum):
    PER_REPORT = "PER_REPORT"
    FIXED_INTERVAL = "FIXED_INTERVAL"


@dataclass(frozen=True)
class RunSpec:
    name: str
    preset: str
    demands: tuple[Demand, ...]
    devices: tuple[Device, ...]
    node_people: Mapping[str, float] = field(default_factory=dict)
    standing: tuple[Standing, ...] = ()
    policy: CyclePolicy = CyclePolicy.PER_REPORT
    interval_s: float = 30.0
    history_min: float = 241.0
    duration_min: float = 120.0
    onset_min: float | None = None
    noise: str | None = "p5"
    seed: int = 0
    config: Mapping[str, float | int | bool] = field(default_factory=dict)
    demand_probe: bool = False
    capacities: Mapping[str, float] = field(default_factory=dict)
    adopt_directions: bool = False


@dataclass(frozen=True)
class Truth:
    arcs: Mapping[tuple[str, FlowDirection], tuple[tuple[float, Shape], ...]]
    edge_standing: Mapping[str, tuple[Standing, ...]]
    node_people: Mapping[str, float]
    node_standing: Mapping[str, tuple[Standing, ...]]
    paths: tuple[tuple[tuple[str, FlowDirection], ...], ...]

    def rate(self, edge_id: str, direction: FlowDirection, minute: float) -> float:
        return sum(
            rate * shape.at(minute) for rate, shape in self.arcs.get((edge_id, direction), ())
        )

    def edge_standing_at(self, edge_id: str, minute: float) -> float:
        return sum(item.at(minute) for item in self.edge_standing.get(edge_id, ()))

    def node_at(self, node_id: str, minute: float) -> float:
        extra = sum(item.at(minute) for item in self.node_standing.get(node_id, ()))
        return self.node_people.get(node_id, 0.0) + extra


def build_truth(graph: Graph, spec: RunSpec) -> Truth:
    adjacency = _directed_adjacency(graph, vector_only=False)
    arcs: dict[tuple[str, FlowDirection], list[tuple[float, Shape]]] = {}
    paths: list[tuple[tuple[str, FlowDirection], ...]] = []
    for demand in spec.demands:
        origin, destination = NodeID(demand.origin), NodeID(demand.destination)
        path = (
            None
            if demand.path is None
            else _path_from_edge_ids(
                graph, origin, destination, tuple(EdgeID(e) for e in demand.path)
            )
        )
        if path is None and (demand.path is None or spec.adopt_directions):
            path = _shortest_directed_path(adjacency, origin, destination)
        if path is None:
            raise ValueError(f"{spec.name}: no path {demand.origin}->{demand.destination}")
        paths.append(tuple((edge_id.value, direction) for edge_id, direction in path))
        for edge_id, direction in path:
            arcs.setdefault((edge_id.value, direction), []).append((demand.rate, demand.shape))
    edge_standing: dict[str, list[Standing]] = {}
    node_standing: dict[str, list[Standing]] = {}
    for item in spec.standing:
        kind, target = item.target.split(":", 1)
        (edge_standing if kind == "edge" else node_standing).setdefault(target, []).append(item)
    return Truth(
        arcs={key: tuple(value) for key, value in arcs.items()},
        edge_standing={key: tuple(value) for key, value in edge_standing.items()},
        node_people=dict(spec.node_people),
        node_standing={key: tuple(value) for key, value in node_standing.items()},
        paths=tuple(paths),
    )


def split_devices(
    anchors: tuple[str, ...], count: int, *, period_s: float = 30.0, staggered: bool = True
) -> tuple[Device, ...]:
    return tuple(
        Device(
            device_id=f"dev{index}",
            anchors=anchors[index::count],
            period_s=period_s,
            offset_s=period_s * index / count if staggered else 0.0,
        )
        for index in range(count)
    )
