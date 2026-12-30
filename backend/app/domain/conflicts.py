"""Immutable assessment contracts. Scenario 2.0 remains unchanged."""
from typing import Literal
from pydantic import Field, model_validator
from .infrastructure import Contract, Direction, ID, Positive, Seconds

Kind = Literal["BLOCK_CAPACITY", "OPPOSING_DIRECTION", "SAME_DIRECTION_OCCUPANCY", "HEADWAY",
               "PLATFORM_CAPACITY", "LOOP_CAPACITY", "JUNCTION_INCOMPATIBILITY", "TRACK_CLOSURE",
               "PLATFORM_UNAVAILABLE", "MAINTENANCE_WINDOW", "CAPACITY_REDUCTION",
               "ROUTE_INCONSISTENCY", "TIMING_INCONSISTENCY"]
Classification = Literal["observed", "projected", "hypothetical", "uncertain"]


class Use(Contract):
    train: ID
    resource: ID
    kind: Literal["block", "platform", "loop", "junction"]
    start: Seconds
    end: Seconds | None
    estimate: Seconds | None = None
    direction: Direction | None = None
    arc: ID | None = None
    movement: tuple[ID, ID] | None = None
    position: Seconds = 0
    source: Literal["observed", "scheduled", "projected", "hypothetical", "historical"] = "projected"
    demand: Positive = 1
    assumption: str = ""

    @model_validator(mode="after")
    def valid(self):
        if self.end is not None and self.estimate is not None:
            raise ValueError("Use either an exit or an estimate")
        if self.finish is not None and self.finish <= self.start:
            raise ValueError("Occupation must have positive duration")
        return self

    @property
    def finish(self):
        return self.end if self.end is not None else self.estimate


class Separation(Contract):
    resource: ID
    basis: Literal["entry", "exit"] = "exit"
    seconds: Seconds | None
    directions: tuple[Direction, Direction] | None = None


class Junction(Contract):
    resource: ID
    duration: Positive
    clearance: Seconds
    movements: tuple[tuple[ID, ID], ...] = Field(min_length=1)
    incompatible: tuple[tuple[tuple[ID, ID], tuple[ID, ID]], ...]


class Wait(Contract):
    train: ID
    resource: ID
    source: Literal["observed", "hypothetical"]


class Policy(Contract):
    headways: tuple[Separation, ...] = ()
    junctions: tuple[Junction, ...] = ()
    waits: tuple[Wait, ...] = ()
    critical: tuple[ID, ...] = ()
    observed_bonus: Seconds = 25
    closure_bonus: Seconds = 20
    critical_bonus: Seconds = 10
    urgency_window: Positive = 1800

    @model_validator(mode="after")
    def unique_rules(self):
        for rule in self.headways:
            peers = [x for x in self.headways if x.resource == rule.resource]
            if len(peers)>1 and (rule.directions is None or
                                len({x.directions for x in peers}) != len(peers)):
                raise ValueError("Use one rule or unique ordered direction pairs per resource")
        return self


class Gap(Contract):
    code: ID
    resource: ID | None = None
    train: ID | None = None


class Finding(Contract):
    kind: Kind
    resource: ID
    start: Seconds
    end: Seconds
    evidence: tuple[Use, ...]
    reason: ID
    related: tuple[ID, ...] = ()
    required: int
    value: int
    nominal_capacity: int | None = None
    capacity_excess: int | None = None
    headway_deficit: int | None = None


class Conflict(Finding):
    conflict_id: str
    occurrence: str
    scenario_id: ID
    scenario_fingerprint: str
    snapshot_fingerprint: str
    state_version: int
    train_ids: tuple[ID, ...]
    duration: Seconds
    continuing: bool
    source: Classification
    severity: int
    priority_impact: int
    time_until: Seconds
    explanation: str
    assumptions: tuple[str, ...]


class Projection(Contract):
    uses: tuple[Use, ...]
    gaps: tuple[Gap, ...]
    issues: tuple[Finding, ...]


class Dependencies(Contract):
    edges: tuple[tuple[str, str, str, str], ...]
    potential_cycles: tuple[tuple[str, ...], ...]
    unassessed: tuple[str, ...]


class Report(Contract):
    detector_version: Literal["conflicts-1"] = "conflicts-1"
    scenario_id: ID
    scenario_fingerprint: str
    state_version: int
    snapshot_fingerprint: str
    start: Seconds
    horizon: Seconds
    hypothetical: bool
    policy: Policy
    assumptions: tuple[str, ...]
    coverage: tuple[Gap, ...]
    intervals: tuple[Use, ...]
    conflicts: tuple[Conflict, ...]
    train_ids: tuple[ID, ...]
    dependencies: Dependencies

    def stale(self, state):
        return (self.scenario_id, self.state_version, self.snapshot_fingerprint) != (
            state.scenario_id, state.state_version, state.snapshot_fingerprint)
