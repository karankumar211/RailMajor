from app.domain.events import TransitionError
from app.domain.state import ResourceState, Occupant, Diagnostic


def restrictions(resource, active, occupants=(), last=None):
    capacity, speed, factor = resource.capacity, resource.speed_kmh, 100
    for d in active:
        if d.kind in {"track_closure", "platform_unavailable", "maintenance"}:
            capacity = 0
        if d.capacity is not None:
            capacity = min(capacity, d.capacity)
        if d.speed_kmh is not None:
            speed = min(speed, d.speed_kmh)
        if d.runtime_percent is not None:
            factor = max(factor, d.runtime_percent)
    return ResourceState(resource_id=resource.id, nominal_capacity=resource.capacity,
                         effective_capacity=capacity, speed_kmh=speed, runtime_percent=factor,
                         disruptions=tuple(d.id for d in active), occupants=occupants,
                         count=len(occupants), available=len(occupants) < capacity, last_release=last,
                         occupied_restricted=bool(occupants and active))


def registry(scenario, previous, event, old=None, new=None):
    active = tuple(d for d in scenario.disruptions if d.start <= event.time < d.end)
    affected = {}
    for d in active:
        affected.setdefault(d.target, []).append(d)
    states, issues = [], []
    for r in scenario.resources:
        prior = previous.get(r.id)
        occupants = prior.occupants if prior else ()
        last = prior.last_release if prior else None
        if r.id == old:
            tid = event.payload.train_id
            prior_entry = next((o for o in occupants if o.train_id == tid), None)
            if not prior_entry:
                raise TransitionError("NOT_OCCUPIED")
            occupants = tuple(o for o in occupants if o.train_id != tid)
            last = prior_entry.model_copy(update={"released": event.time})
        effects = affected.get(r.id, ())
        if r.id == new:
            before = restrictions(r, effects, occupants, last)
            if not before.available and event.source == "synthetic":
                raise TransitionError("NO_CAPACITY", resource_id=r.id)
            occupants += (Occupant(train_id=event.payload.train_id, entered=event.time, source=event.source),)
        if prior and r.id not in (old, new) and prior.disruptions == tuple(d.id for d in effects):
            state = prior
        else:
            state = restrictions(r, effects, occupants, last)
        if state.count > state.effective_capacity:
            issues.append(Diagnostic(code="OVER_CAPACITY", resource_id=r.id, event_id=event.event_id,
                                     train_ids=tuple(o.train_id for o in occupants)))
        states.append(state)
    return tuple(states), active, tuple(issues)
