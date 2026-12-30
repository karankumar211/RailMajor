from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

ID = Annotated[str, Field(pattern=r"^[A-Za-z0-9_.-]{1,100}$")]
Seconds = Annotated[int, Field(strict=True, ge=0)]
Positive = Annotated[int, Field(strict=True, gt=0)]
Direction = Literal["UP", "DOWN"]
TrainClass = Literal["Rajdhani", "Express", "Passenger", "Freight"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class Interval(Contract):
    start: Seconds
    end: Seconds

    @model_validator(mode="after")
    def positive(self):
        if self.end <= self.start:
            raise ValueError("Interval requires start < end")
        return self


class Station(Contract):
    id: ID
    name: str
    min_dwell: Seconds


class Resource(Contract):
    id: ID
    kind: Literal["block", "platform", "loop", "junction"]
    station: ID | None = None
    capacity: Positive = 1
    directions: tuple[Direction, ...] = ("UP", "DOWN")
    length_m: Positive
    speed_kmh: Positive
    headway: Seconds
    can_hold: bool = False
    compatible: tuple[TrainClass, ...] = ("Rajdhani", "Express", "Passenger", "Freight")

    @model_validator(mode="after")
    def shape(self):
        if (self.kind == "block") != (self.station is None):
            raise ValueError("Only block resources span stations")
        if not self.directions or not self.compatible or len(set(self.directions)) != len(self.directions):
            raise ValueError("Invalid resource permissions")
        if self.kind == "block" and len(self.directions) == 2 and self.capacity != 1:
            raise ValueError("Shared bidirectional block must be exclusive")
        return self


class Arc(Contract):
    id: ID
    source: ID
    target: ID
    direction: Direction
    block: ID


class JunctionGroup(Contract):
    id: ID
    junction: ID
    incompatible_arcs: tuple[ID, ...] = Field(min_length=2)
