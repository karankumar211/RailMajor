"""Exhaustive boundary rescans and pair enumeration. No sweep or active set."""
from itertools import combinations
from app.domain.conflicts import Finding
from .intervals import capacity_issue


def segments(r, uses, effects, now, horizon):
    bounds = {now, horizon}
    for item in (*uses, *effects):
        finish = item.end if hasattr(item, "target") else item.finish
        if item.start < horizon and (finish is None or finish > now):
            bounds.update((max(now, item.start), min(horizon, finish or horizon)))
    times = sorted(bounds)
    for left, right in zip(times, times[1:]):
        present = [u for u in uses if u.start <= left and (u.finish is None or u.finish >= right)]
        restrictions = [d for d in effects if d.start <= left and d.end >= right]
        loads = {}
        for u in present:
            loads[u.train] = max(loads.get(u.train, 0), u.demand)
        available = r.capacity
        for d in restrictions:
            available = min(available, d.capacity or 0)
        if sum(loads.values()) > available:
            yield capacity_issue(r, present, restrictions, left, right)


def headways(uses, rule, now, horizon):
    for a, b in combinations(uses, 2):
        if rule.directions and rule.directions != (a.direction, b.direction):
            continue
        point = a.start if rule.basis == "entry" else a.finish
        if a.train != b.train and now <= b.start < horizon and point is not None:
            gap = b.start - point
            if 0 <= gap < rule.seconds:
                yield Finding(kind="HEADWAY", resource=b.resource, start=b.start,
                              end=min(horizon, b.start + rule.seconds-gap),
                              reason=rule.basis.upper()+"_TO_ENTRY", evidence=(a,b),
                              required=rule.seconds, value=gap, headway_deficit=rule.seconds-gap)


def junctions(uses, spec, now, horizon):
    forbidden = {frozenset(pair) for pair in spec.incompatible}
    for a, b in combinations(uses, 2):
        if a.train == b.train or frozenset((a.movement,b.movement)) not in forbidden:
            continue
        lower = max(now, a.start, b.start)
        upper = min(horizon, b.finish or horizon, (a.finish or horizon)+spec.clearance)
        if upper > lower:
            yield Finding(kind="JUNCTION_INCOMPATIBILITY", resource=b.resource, start=lower,
                          end=upper, reason="INCOMPATIBLE_MOVEMENTS", required=spec.clearance,
                          value=b.start-(a.finish or horizon), evidence=(a,b))
