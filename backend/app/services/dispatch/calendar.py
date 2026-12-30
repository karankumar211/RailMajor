"""Tentative interval ledger. No imports from the validator."""
from collections import defaultdict
from dataclasses import dataclass, replace
from time import perf_counter


@dataclass(frozen=True, slots=True)
class Slot:
    train: str
    resource: str
    start: int
    end: int
    direction: str
    movement: tuple | None = None
    locked: bool = False


@dataclass(frozen=True)
class Blocked:
    code: str
    resource: str
    until: int | None = None
    owners: tuple = ()


class Limit(Exception):
    pass


class Calendar:
    def __init__(self,s,policy,horizon,attempts=50000):
        self.horizon = horizon
        self.resources = {r.id:r for r in s.resources}
        self.policy = policy
        self.specs = {j.resource:j for j in policy.junctions}
        self.rules = {(x.resource,x.directions):x for x in policy.headways}
        self.effects = defaultdict(list)
        self.rows = defaultdict(list)
        self.attempts = self.rejected = 0
        self.limit = attempts
        self.seconds = 0.
        for d in s.disruptions:
            self.effects[d.target].append(d)

    def test(self,u):
        self.attempts+=1
        if self.attempts>self.limit:
            raise Limit("RESERVATION_BUDGET")
        key = u.resource
        r = self.resources[key]
        if u.end<=u.start:
            return Blocked("DURATION",key)
        overlaps = []
        left,right = u.start,min(u.end,self.horizon)
        for v in self.rows[key]:
            if v.train==u.train:
                continue
            x,y = sorted((u,v),key=lambda z:(z.start,z.end,z.train))
            if r.kind=="junction":
                j = self.specs.get(key)
                if not j or j.clearance is None:
                    return Blocked("MISSING_JUNCTION",key)
                if ((x.movement,y.movement) in j.incompatible or (y.movement,x.movement) in j.incompatible):
                    if y.start<x.end+j.clearance:
                        return Blocked("JUNCTION_CLEARANCE",key,v.end+j.clearance,(v.train,))
            else:
                rule = self.rules.get((key,(x.direction,y.direction)),self.rules.get((key,None)))
                gap = rule.seconds if rule else r.headway
                if gap is None:
                    return Blocked("MISSING_THRESHOLD",key)
                entry = rule and rule.basis=="entry"
                if gap and y.start<(x.start if entry else x.end)+gap:
                    return Blocked("HEADWAY",key,None if v.locked else (v.start if entry else v.end)+gap,(v.train,))
            if (u.locked or v.start<right) and (v.locked or v.end>left):
                overlaps.append(v)
        effects = [d for d in self.effects[key] if d.start<right and d.end>left
                   and d.kind in ("track_closure","maintenance","platform_unavailable","capacity_reduction")]
        if not overlaps and not effects:
            return None
        points = {left}
        points.update(v.start for v in overlaps+effects if left<v.start and (u.locked or v.start<right))
        for point in sorted(points):
            live = [v for v in overlaps if v.start<=point and (v.locked or point<v.end)]
            cap = r.capacity
            until = [v.end for v in live if not v.locked]
            for d in effects:
                if d.start<=point<d.end:
                    if self.policy.continued=="permit" and max([left]+[v.start for v in live])<d.start:
                        continue
                    cap=min(cap,d.capacity or 0)
                    until.append(d.end)
            if len({v.train for v in live})>=cap:
                return Blocked("RESTRICTION" if cap<r.capacity else "CAPACITY",key,
                               min(until,default=None),tuple(sorted({v.train for v in live})))
        return None

    def reserve(self,bundle,*,remove=(),commit=True):
        start = perf_counter()
        changes = {}
        success = False
        try:
            for row in (*remove,*bundle):
                if row.resource not in changes:
                    changes[row.resource]=self.rows[row.resource].copy()
            for row in remove:
                self.rows[row.resource].remove(row)
            for row in bundle:
                reason = self.test(row)
                if reason:
                    self.rejected+=1
                    return reason
                self.rows[row.resource].append(row)
            success = commit
        finally:
            if not success:
                for key,old in changes.items():
                    self.rows[key]=old
            self.seconds+=perf_counter()-start

    def earliest(self,u):
        while u.start<self.horizon:
            why=self.reserve([u],commit=False)
            if not why:
                return u
            if why.until is None or why.until<=u.start:
                break
            u=replace(u,start=why.until,end=why.until+u.end-u.start)
        return None
