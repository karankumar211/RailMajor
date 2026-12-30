from app.domain.events import Event
from app.services.twin.reducer import reduce_event
from .contracts import Evidence, digest


def check(a, history):
    s, state, plan = a.s, a.state, a.plan
    if state.fingerprint != s.fingerprint or (plan.scenario_id, plan.fingerprint) != (
            state.scenario_id, s.fingerprint):
        a.issue("scenario", "SCENARIO_MISMATCH", state.scenario_id, plan.scenario_id)
    if plan.policy_fingerprint and plan.policy_fingerprint!=digest(a.policy.model_dump()):
        a.issue("scenario","POLICY_MISMATCH",digest(a.policy.model_dump()),plan.policy_fingerprint)
    if plan.state_version != state.state_version:
        a.issue("state", "STALE_VERSION", state.state_version, plan.state_version)
    if plan.snapshot_fingerprint and plan.snapshot_fingerprint != state.snapshot_fingerprint:
        a.issue("state", "SNAPSHOT_MISMATCH", state.snapshot_fingerprint, plan.snapshot_fingerprint)
    if not a.now < a.end == plan.horizon <= s.config.horizon:
        a.issue("horizon", "INVALID_WINDOW", (a.now, s.config.horizon), (a.end, plan.horizon))
    ids = {t.id for t in s.trains}
    for key in sorted(ids.symmetric_difference(a.plans)):
        a.issue("completeness", "MISSING_TRAIN" if key in ids else "UNKNOWN_TRAIN",
                "exact train roster", key, train=key)
    for rule in a.policy.headways:
        if rule.resource not in a.resources or a.resources[rule.resource].kind=="junction":
            a.issue("scenario", "INVALID_HEADWAY_SCOPE", "non-junction resource", rule.resource)
    for j in a.specs.values():
        r = a.resources.get(j.resource)
        if (not r or r.kind != "junction" or any(
                i not in a.arcs or o not in a.arcs or a.arcs[i].target != r.station
                or a.arcs[o].source != r.station for i,o in j.movements)
                or any(m not in j.movements for pair in j.incompatible for m in pair)):
            a.issue("scenario", "INVALID_MAPPING", "connected movement references", j.resource)
    if (set(a.positions)!=ids or len(state.positions)!=len(ids)
            or {r.resource_id for r in state.resources}!=set(a.resources)
            or len(state.resources)!=len(a.resources)
            or any(p.stop_index>len(t.route) or len(p.times)!=len(t.stops)
                   for t in s.trains for p in [a.positions.get(t.id)] if p)):
        a.issue("state","INVALID_ROSTER","canonical registry","inconsistent")
    if not history and state.state_version == 1:
        history = (Event(scenario_id=state.scenario_id, event_id=state.last_event_id,
                         expected_version=0, time=0, kind="initialize"),)
    if not history or len(history) < state.state_version:
        a.issue("state", "MISSING_HISTORY", state.state_version, len(history), level="missing")
        a.issue("headway", "INCOMPLETE_CLEARANCE_HISTORY", "journal", "absent", level="missing")
        # Preserve known contradictory evidence even when the complete ledger is missing.
        trains = {t.id:t for t in s.trains}
        for r in state.resources:
            last = r.last_release
            if not last or last.released is None or last.train_id not in trains or r.resource_id not in a.resources:
                continue
            t = trains[last.train_id]
            directions = {a.arcs[x].direction for x in t.route if a.arcs[x].block==r.resource_id}
            if len(directions)<=1:
                a.uses.append(Evidence(train=t.id,resource=r.resource_id,start=last.entered,
                                       end=last.released,direction=next(iter(directions),t.direction),source="history"))
        return
    prior = None
    trains = {t.id:t for t in s.trains}
    try:
        for event in history:
            after = reduce_event(s, prior, event)
            if event.payload:
                key = event.payload.train_id
                p = next(p for p in prior.positions if p.train_id == key)
                q = next(p for p in after.positions if p.train_id == key)
                if p.resource_id and p.resource_id != q.resource_id:
                    r = next(r for r in prior.resources if r.resource_id == p.resource_id)
                    o = next(o for o in r.occupants if o.train_id == key)
                    t = trains[key]
                    if p.lifecycle=="DWELLING" and 0<p.stop_index<len(t.route):
                        station = t.stops[p.stop_index].station
                        for junction in s.resources:
                            if junction.kind!="junction" or junction.station!=station:
                                continue
                            spec = a.specs.get(junction.id)
                            pair = (t.route[p.stop_index-1],t.route[p.stop_index])
                            if not spec or spec.clearance is None or pair not in spec.movements:
                                a.issue("junction","UNKNOWN_PRIOR_MOVEMENT","clearance evidence",
                                        "missing",train=key,resource=junction.id,level="missing")
                            else:
                                a.uses.append(Evidence(train=key,resource=junction.id,start=o.entered,
                                                       end=o.entered+spec.duration,direction=t.direction,
                                                       movement=pair,source="history"))
                    direction = a.arcs[t.route[p.stop_index]].direction if p.lifecycle=="RUNNING" else t.direction
                    a.uses.append(Evidence(train=key, resource=p.resource_id, start=o.entered,
                                           end=event.time, direction=direction, source="history"))
            prior = after
        if prior != state:
            a.issue("state", "REPLAY_MISMATCH", prior.snapshot_fingerprint, state.snapshot_fingerprint)
    except ValueError as exc:
        a.issue("state", "INVALID_JOURNAL", "replayable events", str(exc))
