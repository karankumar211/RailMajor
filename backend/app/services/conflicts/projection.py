"""Build demand, never reserve capacity or move an authoritative train."""
from collections import defaultdict
from app.domain.conflicts import Use, Gap, Finding, Projection, Policy
from app.domain.dispatch_plan import DispatchPlan
from app.domain.scenario import Scenario
from app.domain.state import Snapshot
from .intervals import order


def traversal(train, block, start, disruptions, scheduled=0):
    """Fixed point for worst applicable restrictions over the expanded traversal."""
    speed = min(train.max_speed_kmh, block.speed_kmh)
    def seconds(kmh):
        return (18 * block.length_m + 5*kmh - 1) // (5*kmh)
    duration = max(scheduled, seconds(speed))
    while True:
        active = [d for d in disruptions if d.start < start + duration and start < d.end]
        limit = min([speed] + [d.speed_kmh for d in active if d.speed_kmh])
        factor = max([100] + [d.runtime_percent for d in active if d.runtime_percent])
        revised = (max(scheduled, seconds(limit)) * factor + 99) // 100
        if revised == duration:
            return duration
        duration = revised


def project(s: Scenario, state: Snapshot, horizon: int, plan: DispatchPlan | None = None,
            policy: Policy = Policy()) -> Projection:
    now = state.simulation_time
    if type(horizon) is not int or state.fingerprint != s.fingerprint or not now < horizon <= s.config.horizon:
        raise ValueError("Invalid scenario fingerprint or horizon")
    if plan and (plan.scenario_id != state.scenario_id or plan.fingerprint != state.fingerprint
                 or plan.state_version != state.state_version or not horizon <= plan.horizon <= s.config.horizon):
        raise ValueError("Plan must match scenario, state version and horizon")
    tracks = {r.id: r for r in s.resources}
    arcs = {a.id: a for a in s.arcs}
    dwell = {x.id: x.min_dwell for x in s.stations}
    positions = {p.train_id: p for p in state.positions}
    trains = {t.id: t for t in s.trains}
    proposed = {p.train_id: p for p in plan.trains} if plan else {}
    if set(proposed) - trains.keys() or positions.keys() != trains.keys():
        raise ValueError("Unknown train or inconsistent snapshot")
    limits = defaultdict(list)
    for d in s.disruptions:
        limits[d.target].append(d)
    uses, issues, gaps = [], [], []
    junctions = defaultdict(list)
    specs = {j.resource: j for j in policy.junctions}
    if len(specs) != len(policy.junctions):
        raise ValueError("Duplicate junction definition")
    for spec in specs.values():
        r = tracks.get(spec.resource)
        if not r or r.kind != "junction":
            raise ValueError("Unknown junction")
        for incoming, outgoing in spec.movements:
            if (incoming not in arcs or outgoing not in arcs or arcs[incoming].target != r.station
                    or arcs[outgoing].source != r.station):
                raise ValueError("Invalid junction movement")
        if any(m not in spec.movements for pair in spec.incompatible for m in pair):
            raise ValueError("Undefined incompatible movement")
    for r in s.resources:
        if r.kind == "junction":
            junctions[r.station].append(r.id)
            if r.id not in specs:
                gaps.append(Gap(code="MISSING_JUNCTION_MOVEMENTS", resource=r.id))
    if set(policy.critical) - tracks.keys():
        raise ValueError("Unknown critical resource")
    for rule in policy.headways:
        if rule.resource not in tracks:
            raise ValueError("Unknown separation resource")

    def add(u):
        if u.start < horizon and (u.finish is None or u.finish > now or u.source == "historical"):
            uses.append(u)

    def junction(t, i, arrival, source):
        if not 0 < i < len(t.route) or arrival >= horizon:
            return
        for rid in junctions[t.stops[i].station]:
            spec = specs.get(rid)
            pair = (t.route[i-1], t.route[i])
            if spec and pair in spec.movements:
                add(Use(train=t.id, resource=rid, kind="junction", start=arrival,
                        end=arrival + spec.duration, position=i, movement=pair, source=source,
                        assumption="arrival-anchored junction duration"))
            elif spec:
                gaps.append(Gap(code="UNMAPPED_MOVEMENT", resource=rid, train=t.id))

    def problem(u, kind, reason, required, value):
        if u.start < horizon and (u.finish or horizon) > now:
            issues.append(Finding(kind=kind, reason=reason, resource=u.resource, evidence=(u,),
                                  required=required, value=value, start=max(now, u.start),
                                  end=min(horizon, u.finish or horizon)))

    current = {}
    for row in state.resources:
        if row.resource_id not in tracks:
            raise ValueError("Unknown snapshot resource")
        for o in row.occupants:
            if o.train_id not in positions or positions[o.train_id].resource_id != row.resource_id:
                raise ValueError("Snapshot registry disagrees with position")
            current[o.train_id] = o
        last = row.last_release
        if last and last.released and last.entered < last.released:
            r = tracks[row.resource_id]
            t = trains[last.train_id]
            candidates = [arcs[k] for k in t.route if arcs[k].block == r.id]
            if r.headway and last.released + r.headway > now:
                gaps.append(Gap(code="LAST_RELEASE_ONLY", resource=r.id))
            add(Use(train=t.id, resource=r.id, kind=r.kind, start=last.entered, end=last.released,
                    source="historical", direction=candidates[0].direction if len(candidates)==1 else t.direction,
                    assumption="last release only"))

    for t in s.trains:
        p = positions[t.id]
        proposed_train = proposed.get(t.id)
        if p.lifecycle == "COMPLETED":
            if proposed_train and proposed_train.occupations:
                gaps.append(Gap(code="COMPLETED_TRAIN_IN_PLAN", train=t.id))
            continue
        i = p.stop_index
        ready = max(now, t.release + t.initial_delay)
        if p.resource_id and t.id not in current:
            raise ValueError("Missing current occupation")
        rows = list(proposed_train.occupations) if proposed_train else []
        if p.resource_id:
            r = tracks[p.resource_id]
            entry = current[t.id].entered
            arc = arcs[t.route[i]] if p.lifecycle == "RUNNING" else None
            if arc:
                minimum = entry + traversal(t, r, entry, limits[r.id])
                guess = max(minimum, p.times[i+1].predicted_arrival or t.stops[i+1].arrival)
            else:
                minimum = entry + (dwell[r.station] if i else 0)
                guess = max(minimum, p.times[i].predicted_departure or t.stops[i].departure)
            held = p.holding_since is not None
            if held:
                guess = None
                gaps.append(Gap(code="UNKNOWN_HOLD_RELEASE", resource=r.id, train=t.id))
            elif rows:
                if rows[0].resource_id == r.id and rows[0].start <= now < rows[0].end:
                    guess = rows.pop(0).end
                elif rows[0].start > now:
                    guess = rows[0].start
            if guess is not None and guess <= now:
                gaps.append(Gap(code="UNKNOWN_CURRENT_EXIT", resource=r.id, train=t.id))
                guess = None
            observed = Use(train=t.id, resource=r.id, kind=r.kind, start=entry, end=None,
                           estimate=guess, direction=arc.direction if arc else t.direction,
                           arc=arc.id if arc else None, source="observed", position=i,
                           assumption="open occupation" if guess is None else "exit estimated, never confirmed")
            add(observed)
            if guess is None:
                continue
            if guess < minimum:
                problem(observed, "TIMING_INCONSISTENCY", "EARLY_HANDOVER", minimum, guess)
            ready = guess
            if not arc and p.lifecycle == "DWELLING" and not proposed_train:
                junction(t, i, entry, "projected")
            if arc:
                i += 1
        if proposed_train:
            if any(x.resource_id not in tracks for x in proposed_train.holds):
                raise ValueError("Unknown holding resource")
            if any(a not in arcs for a in proposed_train.selected_route):
                raise ValueError("Unknown planned arc")
            if any(stop.platform not in tracks or stop.station not in dwell for stop in proposed_train.planned_stops):
                raise ValueError("Unknown planned stop")
            if proposed_train.status == "DEFERRED":
                gaps.append(Gap(code="DEFERRED", train=t.id))
            route = tuple(t.route[i:])
            mismatch = proposed_train.selected_route not in (route, t.route)
            needs_stop = False
            prior_end = ready
            for k, item in enumerate(rows):
                r = tracks.get(item.resource_id)
                if not r:
                    raise ValueError("Unknown plan resource")
                a = arcs[t.route[i]] if i < len(t.route) else None
                expected = a.block if a else None
                valid = False
                move = None
                minimum = 0
                if r.kind == "block":
                    if needs_stop:
                        gaps.append(Gap(code='MISSING_PLAN_STOP', resource=t.stops[i].platform, train=t.id))
                    valid = r.id == expected
                    minimum = traversal(t, r, item.start, limits[r.id])
                elif r.kind == "junction":
                    spec = specs.get(r.id)
                    move = (t.route[i-1], t.route[i]) if 0 < i < len(t.route) else None
                    valid = r.station == t.stops[i].station
                    if spec and move not in spec.movements:
                        gaps.append(Gap(code="UNMAPPED_MOVEMENT", resource=r.id, train=t.id))
                    minimum = spec.duration if spec else 0
                else:
                    valid = r.station == t.stops[i].station and r.id in t.compatible_platforms
                    if valid:
                        needs_stop = False
                    minimum = dwell[r.station] if i else 0
                u = Use(train=t.id, resource=r.id, kind=r.kind, start=item.start, end=item.end,
                        position=i, arc=a.id if a and r.kind=="block" and valid else None,
                        direction=a.direction if a and r.kind=="block" and valid else t.direction,
                        movement=move, source="hypothetical", assumption="explicit plan interval")
                add(u)
                if not valid or (k == 0 and mismatch):
                    problem(u, "ROUTE_INCONSISTENCY", "UNEXPECTED_ROUTE", 1, 0)
                if item.start < prior_end:
                    problem(u, "TIMING_INCONSISTENCY", "EARLY_ENTRY", prior_end, item.start)
                if item.end-item.start < minimum:
                    problem(u, "TIMING_INCONSISTENCY", "SHORT_DURATION", minimum, item.end-item.start)
                if item.end > plan.horizon:
                    problem(u, "TIMING_INCONSISTENCY", "PLAN_OVERRUN", plan.horizon, item.end)
                if valid and r.kind == "block":
                    i += 1
                    needs_stop = True
                prior_end = max(prior_end, item.end)
            if needs_stop:
                gaps.append(Gap(code='MISSING_PLAN_STOP', resource=t.stops[i].platform, train=t.id))
            if i < len(t.route) or mismatch:
                gaps.append(Gap(code="INCOMPLETE_PLAN_ROUTE", train=t.id))
            for hold in proposed_train.holds:
                if not any(x.resource_id == hold.resource_id and x.start <= hold.start and x.end >= hold.end
                           for x in proposed_train.occupations):
                    gaps.append(Gap(code="UNBACKED_HOLD", resource=hold.resource_id, train=t.id))
            for rid in specs:
                if any(stop.station == tracks[rid].station for stop in t.stops) and not any(
                        row.resource_id == rid for row in rows):
                    gaps.append(Gap(code="MISSING_PLAN_JUNCTION", resource=rid, train=t.id))
            continue

        # Plans are overlays: unmentioned trains retain their baseline demand.
        already_at_stop = p.lifecycle in ("DWELLING", "WAITING")
        while i < len(t.stops) and ready < horizon:
            stop, timing = t.stops[i], p.times[i]
            if already_at_stop:
                departure = ready
                already_at_stop = False
            else:
                arrival = max(ready, timing.predicted_arrival or stop.arrival)
                if arrival >= horizon:
                    break
                junction(t, i, arrival, "projected")
                departure = max(arrival + (dwell[stop.station] if i else 0),
                                timing.predicted_departure or stop.departure,
                                arrival + stop.departure - stop.arrival)
                if departure > arrival:
                    add(Use(train=t.id, resource=stop.platform, kind=tracks[stop.platform].kind,
                            start=arrival, end=departure, position=i, direction=t.direction,
                            source="scheduled" if (arrival,departure)==(stop.arrival,stop.departure) else "projected",
                            assumption="scheduled dwell or station minimum"))
            if i == len(t.route) or departure >= horizon:
                break
            arc = arcs[t.route[i]]
            r = tracks[arc.block]
            scheduled = t.stops[i+1].arrival - stop.departure
            ready = max(departure + traversal(t, r, departure, limits[r.id], scheduled),
                        p.times[i+1].predicted_arrival or t.stops[i+1].arrival)
            add(Use(train=t.id, resource=r.id, kind="block", start=departure, end=ready,
                    direction=arc.direction, arc=arc.id, position=i,
                    source="scheduled" if (departure,ready)==(stop.departure,t.stops[i+1].arrival) else "projected",
                    assumption="unconstrained traversal with worst applicable speed and weather"))
            i += 1
    return Projection(uses=tuple(sorted(uses, key=order)), gaps=tuple(gaps), issues=tuple(issues))
