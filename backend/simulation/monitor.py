"""Independent checks on observed handovers, without reading reservation outcomes."""
from collections import defaultdict
import networkx as nx


def circular(edges):
    graph = nx.DiGraph()
    graph.add_edges_from(edges)
    return sorted(sorted(c) for c in nx.strongly_connected_components(graph) if len(c)>1)


def minimum(train, resource, start, end, restrictions):
    active = [d for d in restrictions if d.target==resource.id and d.start<end and start<d.end]
    speed = min([train.max_speed_kmh,resource.speed_kmh]+[d.speed_kmh for d in active if d.speed_kmh])
    factor = max([100]+[d.runtime_percent for d in active if d.runtime_percent])
    return (-(-18*resource.length_m//(5*speed))*factor+99)//100


class Monitor:
    def __init__(self,s,policy,initial):
        self.s = s
        self.r = {r.id:r for r in s.resources}
        self.t = {t.id:t for t in s.trains}
        self.dw = {x.id:x.min_dwell for x in s.stations}
        self.j = {j.resource:j for j in policy.junctions}
        self.rules = {(x.resource,x.directions):x for x in policy.headways}
        self.active = {o.train_id:(r.resource_id,o.entered) for r in initial.resources for o in r.occupants}
        self.used = defaultdict(list)
        self.findings = []
        self.start = initial.simulation_time

    def check(self,tid,key,now,direction,effects,movement=None):
        r = self.r[key]
        t = self.t[tid]
        if direction not in r.directions or t.train_class not in r.compatible:
            return "COMPATIBILITY"
        if r.kind in ("platform","loop") and (key not in t.compatible_platforms or (t.length_m or 0)>r.length_m):
            return "PLATFORM"
        cap = r.capacity
        for d in effects:
            if d.target==key and d.start<=now<d.end and d.kind in (
                    "track_closure","platform_unavailable","maintenance","capacity_reduction"):
                cap = min(cap,d.capacity or 0)
        live = sum(k==key and train!=tid for train,(k,_) in self.active.items())
        for owner,start,end,prior,pair in self.used[key]:
            if owner==tid:
                continue
            if movement:
                spec = self.j[key]
                live += start<=now<end
                if ((pair,movement) in spec.incompatible or (movement,pair) in spec.incompatible) and now<end+spec.clearance:
                    return "JUNCTION_CLEARANCE"
            else:
                rule = self.rules.get((key,(prior,direction)),self.rules.get((key,None)))
                gap = rule.seconds if rule else r.headway
                if gap and now<(start if rule and rule.basis=="entry" else end)+gap:
                    return "HEADWAY"
        if live>=cap:
            return "CAPACITY"
        return None

    def verify(self,state):
        actual = {o.train_id:(r.resource_id,o.entered) for r in state.resources for o in r.occupants}
        if (actual!=self.active or len(actual)!=sum(r.count for r in state.resources)
                or set(self.t)!={p.train_id for p in state.positions}
                or any(actual.get(p.train_id,(None,))[0]!=p.resource_id for p in state.positions)):
            raise ValueError("REGISTRY_DIVERGENCE")
