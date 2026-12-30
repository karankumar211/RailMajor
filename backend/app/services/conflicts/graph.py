"""Deterministic multiedges, group incidence nodes and optional wait evidence."""
import networkx as nx
from app.domain.conflicts import Dependencies


def graph(report):
    g = nx.MultiGraph(scenario_id=report.scenario_id, state_version=report.state_version,
                      snapshot_fingerprint=report.snapshot_fingerprint,
                      scenario_fingerprint=report.scenario_fingerprint)
    g.add_nodes_from(report.train_ids, role="train")
    for c in report.conflicts:
        attrs = dict(conflict_id=c.conflict_id, occurrence=c.occurrence, kind=c.kind,
                     resource=c.resource, start=c.start, end=c.end, severity=c.severity,
                     source=c.source, state_version=c.state_version)
        if len(c.train_ids)==2:
            g.add_edge(*c.train_ids, key=c.conflict_id, **attrs)
        else:
            node = "conflict:" + c.conflict_id
            g.add_node(node, role="conflict", **attrs)
            for train in c.train_ids:
                g.add_edge(train, node, key=c.conflict_id, **attrs)
    return g


def serialize(report):
    g = graph(report)
    return {"context": dict(g.graph), "nodes": [dict(id=k, **v) for k,v in sorted(g.nodes(data=True))],
            "edges": [dict(u=a,v=b,key=k,**v) for a,b,k,v in sorted(g.edges(keys=True,data=True))]}


def dependencies(state, waits):
    resources = {r.resource_id: r for r in state.resources}
    trains = {p.train_id: p for p in state.positions}
    edges, unknown = set(), set()
    for wait in waits:
        if wait.resource not in resources or wait.train not in trains:
            raise ValueError("Unknown wait dependency")
        r = resources[wait.resource]
        if r.available:
            continue
        if r.effective_capacity == 0 or not r.occupants:
            unknown.add(wait.train)
            continue
        for o in r.occupants:
            if o.train_id != wait.train:
                edges.add((wait.train, o.train_id, wait.resource, wait.source))
    for p in state.positions:
        if p.lifecycle in ("WAITING", "DWELLING") and not any(w.train==p.train_id for w in waits):
            unknown.add(p.train_id)
    g = nx.DiGraph()
    g.add_edges_from((a,b) for a,b,_,_ in edges)
    cycles = tuple(sorted(tuple(sorted(c)) for c in nx.strongly_connected_components(g) if len(c)>1))
    return Dependencies(edges=tuple(sorted(edges)), potential_cycles=cycles, unassessed=tuple(sorted(unknown)))
