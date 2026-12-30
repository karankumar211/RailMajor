"""Shared semantics and evidence formatting, separate from interval search."""
from collections import defaultdict
from app.domain.conflicts import Finding

CAPACITY = {"track_closure": "TRACK_CLOSURE", "platform_unavailable": "PLATFORM_UNAVAILABLE",
            "maintenance": "MAINTENANCE_WINDOW", "capacity_reduction": "CAPACITY_REDUCTION"}


def order(u):
    return (u.start, u.train, u.position, u.resource, u.finish or -1, u.source, u.arc or "",
            u.direction or "", u.movement or (), u.kind, u.demand, u.assumption, u.end is None)


def group(uses):
    groups = defaultdict(list)
    for u in sorted(dict.fromkeys(uses), key=order):
        groups[u.resource].append(u)
    return groups


def end(u, horizon):
    return min(horizon, u.finish if u.finish is not None else horizon)


def capacity_issue(r, active, effects, left, right):
    # A train consumes at most its largest requested demand on this physical resource.
    demand = {}
    for u in active:
        if u.train not in demand or u.demand > demand[u.train].demand:
            demand[u.train] = u
    amount = sum(u.demand for u in demand.values())
    limit = min([r.capacity] + [d.capacity if d.kind == "capacity_reduction" else 0 for d in effects])
    if amount <= limit:
        return None
    evidence = tuple(sorted(demand.values(), key=order))
    related = []
    if effects and limit < r.capacity:
        restrictive = sorted((d for d in effects if (d.capacity or 0) == limit), key=lambda d: (d.kind, d.id))
        kind = CAPACITY[restrictive[0].kind]
        related = sorted({CAPACITY[d.kind] for d in effects} - {kind})
        reason = "ENTRY_RESTRICTED" if any(d.start <= u.start for u in evidence for d in restrictive) else "OCCUPIED_RESTRICTED"
    elif r.kind == "junction":
        # Simultaneous junction demand is governed only by explicit movement rules.
        return None
    elif r.kind == "block":
        directions = {u.direction for u in evidence} - {None}
        kind = "BLOCK_CAPACITY"
        if len(evidence) > 1 and directions and all(u.direction for u in evidence):
            kind = "OPPOSING_DIRECTION" if len(directions) > 1 else "SAME_DIRECTION_OCCUPANCY"
            related.append("BLOCK_CAPACITY")
        reason = "EXCESS_DEMAND"
    else:
        kind, reason = r.kind.upper() + "_CAPACITY", "EXCESS_DEMAND"
    return Finding(kind=kind, resource=r.id, start=left, end=right, evidence=evidence,
                   reason=reason, related=tuple(related), required=limit, value=amount,
                   nominal_capacity=r.capacity, capacity_excess=amount-limit)


def separation_issue(a, b, rule, now, horizon):
    if a.train == b.train or not now <= b.start < horizon or not rule.seconds:
        return None
    base = a.start if rule.basis == "entry" else a.finish
    if base is None or b.start < base or b.start >= base + rule.seconds:
        return None
    return Finding(kind="HEADWAY", resource=a.resource, start=b.start,
                   end=min(horizon, base + rule.seconds), reason=rule.basis.upper()+"_TO_ENTRY",
                   evidence=(a,b), required=rule.seconds, value=b.start-base,
                   headway_deficit=base+rule.seconds-b.start)


def junction_issue(a, b, spec, now, horizon):
    if a.train == b.train or (a.movement, b.movement) not in spec.incompatible and (
            b.movement, a.movement) not in spec.incompatible:
        return None
    left = max(now, b.start)
    right = min(horizon, (a.finish or horizon) + spec.clearance, b.finish or horizon)
    if left >= right:
        return None
    return Finding(kind="JUNCTION_INCOMPATIBILITY", resource=a.resource, start=left, end=right,
                   reason="INCOMPATIBLE_MOVEMENTS", required=spec.clearance,
                   value=b.start-(a.finish or horizon), evidence=(a,b))
