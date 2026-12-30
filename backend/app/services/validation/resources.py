from collections import defaultdict
from itertools import combinations

RESTRICTIONS = {"track_closure", "maintenance", "platform_unavailable", "capacity_reduction"}


def capacity(a,r,rows):
    effects = [d for d in a.s.disruptions if d.target==r.id and d.kind in RESTRICTIONS]
    if effects and any(u.source!="history" for u in rows):
        a.checked.add("disruption")
    points = sorted({a.now,a.end} | {v for x in rows+effects for v in (x.start,x.end) if a.now<v<a.end})
    for left,right in zip(points,points[1:]):
        live = [u for u in rows if u.start<=left<u.end]
        if not live:
            continue
        a.checked.add("capacity")
        demand = len({u.train for u in live})
        if demand>r.capacity:
            a.issue("capacity",r.kind.upper()+"_CAPACITY",r.capacity,demand,live,magnitude=demand-r.capacity,segment=(left,right))
        for d in effects:
            if not d.start<=left<d.end:
                continue
            a.checked.add("disruption")
            limit = d.capacity or 0
            if demand<=limit:
                continue
            entry = any(u.start>=d.start for u in live)
            if not entry and a.policy.continued=="permit":
                continue
            level = "missing" if not entry and a.policy.continued=="evidence" else "hard"
            a.issue("disruption","RESTRICTED_ENTRY" if entry else "RESTRICTED_CONTINUATION",
                    f"{limit} during {d.id} [{left},{right})",demand,live,level=level,magnitude=demand-limit,segment=(left,right))


def separation(a,r,rows):
    rules = {x.directions:x for x in a.policy.headways if x.resource==r.id}
    if any(u.source!="history" for u in rows) and any(x.seconds is None for x in rules.values()):
        a.issue("headway","MISSING_THRESHOLD","seconds","unknown",resource=r.id,level="missing")
    for x,y in combinations(rows,2):
        if x.train==y.train or y.source=="history" or y.start>=a.end:
            continue
        rule = rules.get((x.direction,y.direction),rules.get(None))
        minimum = rule.seconds if rule else r.headway
        if minimum is None:
            continue
        a.checked.add("headway")
        base = x.start if rule and rule.basis=="entry" else x.end
        gap = y.start-base
        if minimum and gap<minimum:
            a.issue("headway","SEPARATION",minimum,gap,[x,y],magnitude=minimum-gap)


def junction(a,r,rows):
    spec = a.specs.get(r.id)
    if not spec:
        return
    # Even without a clearance parameter, simultaneous incompatible use is a proven defect.
    clearance = spec.clearance or 0
    for x,y in combinations(rows,2):
        if (x.movement,y.movement) in spec.incompatible or (y.movement,x.movement) in spec.incompatible:
            gap = y.start-x.end
            if gap<clearance and y.start<a.end and x.end+clearance>a.now:
                a.issue("junction","INCOMPATIBLE",clearance,gap,[x,y],magnitude=clearance-gap)


def check(a):
    groups = defaultdict(list)
    for u in a.uses:
        groups[u.resource].append(u)
    for key in sorted(groups):
        r = a.resources[key]
        rows = sorted(groups[key],key=lambda u:(u.start,u.end,u.train))
        capacity(a,r,rows)
        if r.kind=="junction":
            junction(a,r,rows)
        else:
            separation(a,r,rows)
