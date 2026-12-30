"""Half-open boundary sweep, with active uses and restrictions indexed separately."""
from collections import defaultdict
from .intervals import capacity_issue, end, separation_issue, junction_issue


def sweep(r, uses, effects, now, horizon):
    events = defaultdict(list)
    for bucket, values in enumerate((uses, effects)):
        for value in values:
            first = max(now, value.start)
            last = end(value, horizon) if not bucket else min(horizon, value.end)
            if first < last:
                events[first].append((1, bucket, value))
                events[last].append((0, bucket, value))
    active = ({}, {})
    times = sorted(events)
    for left, right in zip(times, times[1:]):
        for add, bucket, value in sorted(events[left], key=lambda row: row[0]):
            if add:
                active[bucket][value] = None
            else:
                active[bucket].pop(value)
        if active[0]:
            issue = capacity_issue(r, active[0], active[1], left, right)
            if issue:
                yield issue


def headways(uses, rule, now, horizon):
    # Maintain candidates within the rolling separation window.
    points = sorted(((u.start if rule.basis == "entry" else u.finish, i, u)
                     for i, u in enumerate(uses) if rule.basis == "entry" or u.finish is not None))
    lo = hi = 0
    for j, b in enumerate(uses):
        while hi < len(points) and points[hi][0] <= b.start:
            hi += 1
        while lo < hi and points[lo][0] + rule.seconds <= b.start:
            lo += 1
        for _, i, a in points[lo:hi]:
            if i >= j or rule.directions and (a.direction, b.direction) != rule.directions:
                continue
            hit = separation_issue(a, b, rule, now, horizon)
            if hit:
                yield hit


def junctions(uses, spec, now, horizon):
    active = []
    for b in uses:
        active = [a for a in active if (a.finish or horizon) + spec.clearance > b.start]
        for a in active:
            hit = junction_issue(a, b, spec, now, horizon)
            if hit:
                yield hit
        active.append(b)
