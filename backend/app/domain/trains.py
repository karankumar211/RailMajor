from pydantic import Field, model_validator
from .infrastructure import Contract, Direction, ID, Positive, Seconds, TrainClass
from typing import Literal


class Stop(Contract):
    station: ID
    platform: ID
    arrival: Seconds
    departure: Seconds

    @model_validator(mode="after")
    def times(self):
        if self.departure < self.arrival:
            raise ValueError("Negative dwell")
        return self


class Train(Contract):
    id: ID
    number: ID
    name: str
    train_class: TrainClass
    direction: Direction
    origin: ID
    destination: ID
    route: tuple[ID, ...] = Field(min_length=1)
    stops: tuple[Stop, ...] = Field(min_length=2)
    release: Seconds
    initial_delay: Seconds
    max_speed_kmh: Positive
    priority_weight: Positive
    assumed_passengers: int | None = Field(default=None, ge=0, strict=True)
    length_m: Positive | None = None
    compatible_platforms: tuple[ID, ...] = Field(min_length=1)
    initial_position: ID
    lifecycle: Literal["PENDING", "AT_STATION", "RUNNING", "COMPLETED"] = "PENDING"
