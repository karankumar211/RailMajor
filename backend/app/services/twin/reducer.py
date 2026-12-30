"""Database-free replayable transitions. No automatic timetable execution."""
from app.domain.events import Event, TransitionError
from app.domain.scenario import Scenario
from app.domain.state import Snapshot, Position, Timing
from .occupancy import registry


def require(condition, code="INVALID_TRANSITION"):
    if not condition:
        raise TransitionError(code)


def initial(train):
    require(train.lifecycle == "PENDING" and train.initial_position == train.stops[0].platform,
            "UNSUPPORTED_INITIAL_POSITION")
    return Position(train_id=train.id, lifecycle="NOT_RELEASED", resource_id=None,
                    next_resource=train.initial_position, release=train.release, delay=train.initial_delay,
                    times=tuple(Timing(station=s.station, scheduled_arrival=s.arrival,
                                       scheduled_departure=s.departure,
                                       predicted_arrival=s.arrival + train.initial_delay,
                                       predicted_departure=s.departure + train.initial_delay)
                                for s in train.stops))


def move(scenario, train, pos, event):
    kind, now, key = event.kind, event.time, event.payload.resource_id
    arcs = {a.id: a.block for a in scenario.arcs}
    resources = {r.id: r for r in scenario.resources}
    require(key in resources, "UNKNOWN_RESOURCE")
    i, old = pos.stop_index, pos.resource_id
    change = {}
    if kind in ("hold_start", "hold_end"):
        require(pos.lifecycle in ("WAITING", "DWELLING") and key == old and resources[key].can_hold)
        require((kind == "hold_start") == (pos.holding_since is None))
        return pos.model_copy(update={"holding_since": now if kind == "hold_start" else None})

    require(pos.holding_since is None, "HOLD_ACTIVE")
    if kind == "release":
        require(pos.lifecycle == "NOT_RELEASED" and key == pos.next_resource)
        require(now >= train.release + train.initial_delay, "BEFORE_RELEASE")
        change.update(lifecycle="WAITING", resource_id=key, next_resource=arcs[train.route[0]])
    elif kind in ("enter", "depart"):
        require(pos.lifecycle in ("WAITING", "DWELLING") and i < len(train.route))
        require(key == (old if kind == "depart" else pos.next_resource), "WRONG_RESOURCE")
        change.update(lifecycle="RUNNING", resource_id=pos.next_resource,
                      next_resource=train.stops[i + 1].platform)
    elif kind in ("exit", "arrive"):
        require(pos.lifecycle == "RUNNING")
        require(key == (old if kind == "exit" else pos.next_resource), "WRONG_RESOURCE")
        i += 1
        change.update(lifecycle="DWELLING", stop_index=i, resource_id=pos.next_resource,
                      next_resource=arcs[train.route[i]] if i < len(train.route) else None)
    else:
        require(kind == "complete" and pos.lifecycle == "DWELLING" and
                i == len(train.route) and key == old)
        change.update(lifecycle="COMPLETED", resource_id=None, next_resource=None)

    if kind != "release":
        arrival = kind in ("exit", "arrive")
        milestone = "arrival" if arrival else "departure"
        timings = list(pos.times)
        delay = max(0, now - getattr(timings[i], "scheduled_" + milestone))
        timings[i] = timings[i].model_copy(update={"actual_" + milestone: now})
        for j in range(i, len(timings)):
            row = timings[j]
            estimates = {"predicted_" + name: getattr(row, "scheduled_" + name) + delay
                         for name in ("arrival", "departure") if getattr(row, "actual_" + name) is None}
            timings[j] = row.model_copy(update=estimates)
        change.update(times=tuple(timings), delay=delay, delay_basis="MEASURED")
    return pos.model_copy(update=change)


def reduce_event(scenario: Scenario, previous: Snapshot | None, event: Event) -> Snapshot:
    digest = scenario.fingerprint
    if previous:
        require((event.scenario_id, digest) == (previous.scenario_id, previous.fingerprint), "CROSS_SCENARIO")
    version = previous.state_version if previous else 0
    if event.expected_version != version:
        raise TransitionError("STALE_VERSION", 409, current_version=version)
    require((previous.simulation_time if previous else 0) <= event.time <= scenario.config.horizon,
            "INVALID_TIME")
    require(event.time < scenario.config.horizon or event.kind == "advance", "HORIZON")
    old = new = None
    if previous is None:
        require(event.kind == "initialize" and event.time == 0, "INITIALIZATION_REQUIRED")
        positions = tuple(initial(t) for t in scenario.trains)
    else:
        require(event.kind != "initialize", "ALREADY_INITIALIZED")
        positions = previous.positions
        if event.payload:
            idx = next((i for i, t in enumerate(scenario.trains) if t.id == event.payload.train_id), None)
            require(idx is not None, "UNKNOWN_TRAIN")
            pos = positions[idx]
            changed = move(scenario, scenario.trains[idx], pos, event)
            positions = positions[:idx] + (changed,) + positions[idx + 1:]
            if pos.resource_id != changed.resource_id:
                old, new = pos.resource_id, changed.resource_id
    prior = {r.resource_id: r for r in previous.resources} if previous else {}
    if event.kind in ("arrive", "exit"):
        entry = next(o for o in prior[old].occupants if o.train_id == event.payload.train_id)
        require(event.time > entry.entered, "ZERO_BLOCK_DURATION")
    resources, active, issues = registry(scenario, prior, event, old, new)
    return Snapshot(scenario_id=event.scenario_id, fingerprint=digest, state_version=version + 1,
                    simulation_time=event.time, positions=positions, resources=resources,
                    active_disruptions=active, diagnostics=issues, last_event_id=event.event_id)


def replay(scenario, events, initial_snapshot=None):
    """With a starting snapshot, compute a read-only hypothetical branch."""
    state = initial_snapshot
    for event in events:
        state = reduce_event(scenario, state, event)
    return state
