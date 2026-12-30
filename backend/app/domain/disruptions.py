from typing import Literal
from pydantic import model_validator
from .infrastructure import ID, Interval, Positive, Seconds


class Disruption(Interval):
    id: ID
    target: ID
    kind: Literal["initial_delay", "track_closure", "platform_unavailable",
                  "maintenance", "speed_limit", "weather", "capacity_reduction"]
    severity: Positive = 1
    speed_kmh: Positive | None = None
    runtime_percent: Positive | None = None
    capacity: Seconds | None = None

    @model_validator(mode="after")
    def parameters(self):
        for kind, value in (("speed_limit", self.speed_kmh), ("weather", self.runtime_percent),
                            ("capacity_reduction", self.capacity)):
            if (self.kind == kind) != (value is not None):
                raise ValueError(f"Invalid parameters for {self.kind}")
        if self.runtime_percent is not None and self.runtime_percent < 100:
            raise ValueError("Weather slowdown must be at least 100 percent")
        return self
