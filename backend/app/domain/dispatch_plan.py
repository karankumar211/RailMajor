from typing import Literal
from pydantic import Field, model_validator
from .infrastructure import Contract, ID, Interval, Positive
from .state import StateKey
from .trains import Stop


class Occupation(Interval):
    resource_id: ID


class Boundary(Contract):
    resource_id: ID | None
    stop_index: int = Field(ge=0, strict=True)


class TrainPlan(Contract):
    train_id: ID
    status: Literal["COMPLETED", "DEFERRED", "HELD", "IN_PROGRESS", "ALREADY_COMPLETED"]
    boundary: Boundary | None = None
    selected_route: tuple[ID, ...]
    planned_stops: tuple[Stop, ...]
    occupations: tuple[Occupation, ...]
    holds: tuple[Occupation, ...] = ()

    @model_validator(mode="after")
    def ordered(self):
        if self.status == "COMPLETED" and not self.occupations:
            raise ValueError("Completed train requires occupations")
        if any(a.start > b.start for a, b in zip(self.occupations, self.occupations[1:])):
            raise ValueError("Occupations are out of order")
        return self


class Metric(Contract):
    name: ID
    value: float


class DispatchPlan(StateKey):
    horizon: Positive
    snapshot_fingerprint: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    policy_fingerprint: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    configuration_fingerprint: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")
    algorithm: ID
    generation_status: ID
    objectives: tuple[Metric, ...] = ()
    trains: tuple[TrainPlan, ...]
    validation_status: Literal["NOT_VALIDATED"] = "NOT_VALIDATED"

    @model_validator(mode="after")
    def unique_trains(self):
        if len({t.train_id for t in self.trains}) != len(self.trains):
            raise ValueError("Duplicate train plan")
        return self


class Violation(Contract):
    code: ID
    train_ids: tuple[ID, ...] = ()
    resource_ids: tuple[ID, ...] = ()
    interval: Interval | None = None
    explanation: str


class ValidationResult(StateKey):
    valid: bool
    violations: tuple[Violation, ...]

    @model_validator(mode="after")
    def consistent(self):
        if self.valid == bool(self.violations):
            raise ValueError("Validity disagrees with violations")
        return self
