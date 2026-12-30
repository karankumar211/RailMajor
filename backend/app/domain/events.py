from typing import Literal
from pydantic import model_validator
from .infrastructure import Contract, ID, Seconds


class Movement(Contract):
    train_id: ID
    resource_id: ID


class Event(Contract):
    scenario_id: ID
    event_id: ID
    expected_version: Seconds
    time: Seconds
    kind: Literal["initialize", "advance", "release", "enter", "exit", "arrive", "depart",
                  "hold_start", "hold_end", "complete"]
    source: Literal["synthetic", "observation"] = "synthetic"
    payload: Movement | None = None

    @model_validator(mode="after")
    def shape(self):
        clock = self.kind in {"initialize", "advance"}
        if clock != (self.payload is None) or (clock and self.source != "synthetic"):
            raise ValueError("Only movement events carry a train and physical resource")
        return self


class TransitionError(ValueError):
    def __init__(self, code: str, status=422, **details):
        self.code = code
        self.status = status
        self.details = details
        super().__init__(code)
