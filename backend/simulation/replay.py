"""Version 1 local extension. An arrive event explicitly names the allocated track."""
from app.services.twin.reducer import reduce_event
from app.domain.events import Event, TransitionError
from app.services.dispatch.movement import compatible


class LocalView:
    """Memoize the immutable input digest over one run."""
    def __init__(self,s):
        self.fingerprint = s.fingerprint
        self.trains, self.arcs, self.resources = s.trains, s.arcs, s.resources
        self.disruptions, self.config = s.disruptions, s.config


def transition(s, state, e):
    if e.kind=="arrive":
        i = next(i for i,t in enumerate(s.trains) if t.id==e.payload.train_id)
        pos,t = state.positions[i],s.trains[i]
        r = next(r for r in s.resources if r.id==e.payload.resource_id)
        if (pos.lifecycle!="RUNNING" or r.station!=t.stops[pos.stop_index+1].station
                or r.kind not in ("loop","platform") or not compatible(t,r,t.direction)):
            raise TransitionError("UNAUTHORIZED_LANDING")
        if pos.next_resource!=r.id:
            positions = list(state.positions)
            positions[i] = pos.model_copy(update={"next_resource":r.id})
            state = state.model_copy(update={"positions":tuple(positions)})
    return reduce_event(s,state,e)


def replay(s,journal):
    view = LocalView(s)
    state = None
    for row in journal:
        state = transition(view,state,Event.model_validate(row))
    return state
