import hashlib
import json
from typing import Literal
from pydantic import Field, model_validator
from .disruptions import Disruption
from .infrastructure import Arc, Contract, ID, JunctionGroup, Positive, Resource, Seconds, Station
from .trains import Train

Family = Literal["normal", "single", "compound", "congestion", "opposing", "maintenance"]


class Configuration(Contract):
    seed: int = Field(default=42, strict=True, ge=0, le=2**63 - 1)
    family: Family = "normal"
    horizon: Positive = 86400
    headway: Seconds = 180
    dwell: Seconds = 60
    spacing: Positive = 300
    block_speed_kmh: Positive = 130
    platform_length_m: Positive = 900
    station_speed_kmh: Positive = 30
    junction_length_m: Positive = 100
    priorities: tuple[Positive, Positive, Positive, Positive] = (4, 3, 2, 1)
    passenger_estimates: tuple[Seconds, Seconds, Seconds, Seconds] = (1200, 1500, 850, 0)


def index(items):
    result = {item.id: item for item in items}
    if len(result) != len(items):
        raise ValueError("Duplicate identifier")
    return result


class Scenario(Contract):
    schema_version: Literal["2.0"] = "2.0"
    generator_version: Literal["corridor-1"] = "corridor-1"
    epoch: Literal["2025-01-01T08:00:00Z"] = "2025-01-01T08:00:00Z"
    start: Literal[0] = 0
    config: Configuration
    stations: tuple[Station, ...] = Field(min_length=2)
    resources: tuple[Resource, ...] = Field(min_length=1)
    arcs: tuple[Arc, ...] = Field(min_length=1)
    groups: tuple[JunctionGroup, ...] = ()
    trains: tuple[Train, ...] = Field(min_length=1)
    disruptions: tuple[Disruption, ...] = ()

    @model_validator(mode="after")
    def references(self):
        index(self.stations + self.resources + self.arcs + self.groups + self.trains + self.disruptions)
        stations, resources, arcs, trains = map(index, (self.stations, self.resources, self.arcs, self.trains))
        horizon = self.config.horizon
        for r in self.resources:
            if r.station is not None and r.station not in stations:
                raise ValueError("Unknown station")
        spans = {}
        for a in self.arcs:
            r = resources.get(a.block)
            if not r or r.kind != "block" or a.direction not in r.directions:
                raise ValueError("Invalid physical block or direction")
            if a.source == a.target or a.source not in stations or a.target not in stations:
                raise ValueError("Invalid arc endpoints")
            span = (a.source, a.target) if a.direction == "DOWN" else (a.target, a.source)
            if spans.setdefault(a.block, span) != span:
                raise ValueError("Block reused across different spans")
        for group in self.groups:
            j = resources.get(group.junction)
            if not j or j.kind != "junction" or len(set(group.incompatible_arcs)) != len(group.incompatible_arcs):
                raise ValueError("Invalid junction group")
            for key in group.incompatible_arcs:
                if key not in arcs or j.station not in (arcs[key].source, arcs[key].target):
                    raise ValueError("Invalid junction arc")
        for t in self.trains:
            if (len(t.stops) != len(t.route) + 1 or t.origin != t.stops[0].station
                    or t.destination != t.stops[-1].station or t.initial_position not in resources
                    or t.release > horizon or t.stops[-1].departure > horizon):
                raise ValueError("Invalid train endpoints, position or horizon")
            if len(set(t.compatible_platforms)) != len(t.compatible_platforms):
                raise ValueError("Duplicate platform permission")
            if t.initial_position not in t.compatible_platforms and t.initial_position not in {
                arcs[a].block for a in t.route if a in arcs
            }:
                raise ValueError("Initial position outside train route")
            for key in t.compatible_platforms:
                r = resources.get(key)
                if not r or r.kind not in ("platform", "loop") or t.train_class not in r.compatible or t.direction not in r.directions:
                    raise ValueError("Invalid compatible platform")
            for stop in t.stops:
                if stop.platform not in t.compatible_platforms or resources[stop.platform].station != stop.station:
                    raise ValueError("Invalid platform at stop")
            for key, left, right in zip(t.route, t.stops, t.stops[1:]):
                a = arcs.get(key)
                if not a or (a.source, a.target) != (left.station, right.station) or left.departure >= right.arrival:
                    raise ValueError("Discontinuous route or nonpositive traversal")
        for d in self.disruptions:
            if d.end > horizon:
                raise ValueError("Disruption exceeds horizon")
            if d.kind == "initial_delay":
                if d.target not in trains or d.start != 0 or trains[d.target].initial_delay != d.end:
                    raise ValueError("Invalid initial train delay")
                continue
            r = resources.get(d.target)
            if not r or (d.kind in ("track_closure", "speed_limit", "weather") and r.kind != "block"):
                raise ValueError("Invalid affected resource")
            if d.kind == "platform_unavailable" and r.kind not in ("platform", "loop"):
                raise ValueError("Expected platform or loop")
            if d.capacity is not None and d.capacity >= r.capacity:
                raise ValueError("Capacity must decrease")
        return self

    def graph(self):
        import networkx as nx
        graph = nx.MultiDiGraph()
        graph.add_nodes_from(s.id for s in self.stations)
        for a in self.arcs:
            graph.add_edge(a.source, a.target, key=a.id, block=a.block, direction=a.direction)
        return graph

    def canonical(self):
        return json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")

    @property
    def fingerprint(self):
        return hashlib.sha256(self.canonical()).hexdigest()


class Exchange(Contract):
    scenario: Scenario
    fingerprint: str = Field(pattern="^[0-9a-f]{64}$")

    @model_validator(mode="before")
    @classmethod
    def require_versions(cls, data):
        if isinstance(data, dict) and isinstance(data.get("scenario"), dict):
            if not {"schema_version", "generator_version"} <= data["scenario"].keys():
                raise ValueError("Explicit schema and generator versions required")
        return data

    @model_validator(mode="after")
    def verify(self):
        if self.scenario.fingerprint != self.fingerprint:
            raise ValueError("Scenario fingerprint mismatch")
        return self
