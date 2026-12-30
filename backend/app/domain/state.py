"""Canonical, immutable operational view. Time values are scenario seconds."""
from typing import Literal
import hashlib
import json
from pydantic import Field
from .infrastructure import Contract, ID, Seconds, Positive
from .disruptions import Disruption


class StateKey(Contract):
    scenario_id: ID
    fingerprint: str = Field(pattern="^[0-9a-f]{64}$")
    state_version: Seconds


class Timing(Contract):
    station: ID
    scheduled_arrival: Seconds
    scheduled_departure: Seconds
    predicted_arrival: Seconds | None = None
    predicted_departure: Seconds | None = None
    actual_arrival: Seconds | None = None
    actual_departure: Seconds | None = None


class Position(Contract):
    train_id: ID
    lifecycle: Literal["NOT_RELEASED", "WAITING", "RUNNING", "DWELLING", "COMPLETED"]
    resource_id: ID | None
    next_resource: ID | None
    stop_index: Seconds = 0
    release: Seconds
    delay: Seconds
    delay_basis: Literal["ESTIMATED", "MEASURED"] = "ESTIMATED"
    holding_since: Seconds | None = None
    times: tuple[Timing, ...]


class Occupant(Contract):
    train_id: ID
    entered: Seconds
    released: Seconds | None = None
    source: Literal["synthetic", "observation"]


class ResourceState(Contract):
    resource_id: ID
    nominal_capacity: Positive
    effective_capacity: Seconds
    speed_kmh: Positive
    runtime_percent: Positive
    disruptions: tuple[ID, ...]
    occupants: tuple[Occupant, ...]
    last_release: Occupant | None = None
    count: Seconds
    available: bool
    occupied_restricted: bool


class Diagnostic(Contract):
    code: ID
    resource_id: ID
    train_ids: tuple[ID, ...]
    event_id: ID


class Snapshot(StateKey):
    schema_version: Literal["twin-1"] = "twin-1"
    simulation_time: Seconds
    positions: tuple[Position, ...]
    resources: tuple[ResourceState, ...]
    active_disruptions: tuple[Disruption, ...]
    last_event_id: ID
    diagnostics: tuple[Diagnostic, ...] = ()

    @property
    def snapshot_fingerprint(self) -> str:
        # Storage keys can differ for equivalent imports.
        content = self.model_dump(mode="json", exclude={"scenario_id"})
        raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()
