"""Read-only resource assessment. No operational feasibility verdict."""
from collections import defaultdict
import hashlib
import json
from app.domain.conflicts import Conflict, Gap, Policy, Report, Separation
from app.domain.dispatch_plan import DispatchPlan
from app.domain.scenario import Scenario
from app.domain.state import Snapshot
from . import capacity, reference
from .graph import dependencies
from .intervals import CAPACITY, group, order
from .projection import project

ASSUMPTIONS = ("half-open scenario seconds", "no dispatch or automatic conflict resolution",
               "open holds occupy through assessment horizon", "rolling snapshot estimates",
               "junctions require explicit movement mappings")


def scan(resources, uses, disruptions, now, horizon, policy=Policy(), *, exhaustive=False):
    """Return ordered primitive findings and coverage gaps for a fixed projection."""
    algorithms = reference if exhaustive else capacity
    groups = group(uses)
    effects = defaultdict(list)
    for d in disruptions:
        if d.kind in CAPACITY:
            effects[d.target].append(d)
    specs = {x.resource:x for x in policy.junctions}
    rules = defaultdict(list)
    for rule in policy.headways:
        rules[rule.resource].append(rule)
    findings, gaps = [], []
    for r in resources:
        rows = groups.get(r.id, ())
        if not rows:
            continue
        detector = reference.segments if exhaustive else capacity.sweep
        if r.kind == "junction":
            if effects[r.id]:
                findings.extend(x for x in detector(r, rows, effects[r.id], now, horizon) if x)
            if r.id in specs:
                findings.extend(algorithms.junctions(rows, specs[r.id], now, horizon))
            continue
        occupancy = list(detector(r, rows, effects[r.id], now, horizon))
        configured = rules[r.id]
        if configured and all(rule.directions for rule in configured):
            # Explicit direction rules replace only their matching pairs.
            directions = {u.direction for u in rows}
            if None in directions:
                gaps.append(Gap(code="UNKNOWN_HEADWAY_DIRECTION", resource=r.id))
                directions.discard(None)
            pairs = {rule.directions for rule in configured}
            configured = configured + [
                Separation(resource=r.id, seconds=r.headway, directions=(a,b))
                for a in sorted(directions) for b in sorted(directions) if (a,b) not in pairs]
        for rule in configured or (Separation(resource=r.id, seconds=r.headway),):
            if rule.seconds is None:
                gaps.append(Gap(code="MISSING_HEADWAY", resource=r.id))
            elif rule.seconds:
                for issue in algorithms.headways(rows, rule, now, horizon):
                    # An entry gap inside an existing overload is a secondary reason.
                    if rule.basis == "entry":
                        idx = next((i for i, c in enumerate(occupancy)
                                    if c.start <= issue.start < c.end
                                    and all(u in c.evidence for u in issue.evidence)), None)
                        if idx is not None:
                            c = occupancy[idx]
                            occupancy[idx] = c.model_copy(update={
                                "related": tuple(sorted(set(c.related) | {"HEADWAY"})),
                                "headway_deficit": max(c.headway_deficit or 0, issue.headway_deficit)})
                            continue
                    findings.append(issue)
        findings.extend(occupancy)
    return tuple(sorted(set(findings), key=sort_key)), tuple(gaps)


def sort_key(f):
    return (f.start, f.end, f.resource, f.kind, f.reason, tuple(order(u) for u in f.evidence),
            f.required, f.value, f.related, f.nominal_capacity or 0, f.capacity_excess or 0,
            f.headway_deficit or 0)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def classify(f, now):
    if all(u.source in ("observed","historical") for u in f.evidence) and f.start <= now:
        return "observed"
    if any(u.source=="hypothetical" for u in f.evidence):
        return "hypothetical"
    if any(u.end is None for u in f.evidence):
        return "uncertain"
    return "projected"


def explain(f, names):
    label = f"{', '.join(names)} on {f.resource} [{f.start}, {f.end})"
    if f.capacity_excess is not None:
        return f"{label} requires {f.value} units with {f.required} available ({f.reason})."
    if f.kind == "ROUTE_INCONSISTENCY":
        return f"{label} disagrees with the remaining route."
    return f"{label} has {f.value} s against {f.required} s required ({f.reason})."


def describe(findings, state, snap, horizon, priorities, policy):
    counts = defaultdict(int)
    now = state.simulation_time
    for f in sorted(findings, key=sort_key):
        names = tuple(sorted({u.train for u in f.evidence}))
        signature = (state.scenario_id, state.fingerprint, f.resource, f.kind, f.reason,
                     tuple(sorted((u.train,u.position) for u in f.evidence)))
        stable = digest((signature, counts[signature]))
        counts[signature] += 1
        duration = f.end - f.start
        until = f.start - now
        source = classify(f, now)
        severity = min(100, 5 + 4*len(names) + min(15, duration//30)
                       + 8*(f.capacity_excess or 0) + min(15, (f.headway_deficit or 0)//10)
                       + max(0, 20 - 20*until//policy.urgency_window)
                       + policy.observed_bonus*(source=="observed")
                       + policy.closure_bonus*(f.kind in CAPACITY.values())
                       + policy.critical_bonus*(f.resource in policy.critical))
        yield Conflict(**dict(f), conflict_id=stable, occurrence=digest((stable, snap, f.model_dump())),
                       scenario_id=state.scenario_id, scenario_fingerprint=state.fingerprint,
                       snapshot_fingerprint=snap, state_version=state.state_version, train_ids=names,
                       duration=duration, continuing=f.end==horizon and any(
                           u.finish is None or u.finish>horizon for u in f.evidence),
                       source=source, severity=severity, time_until=until,
                       priority_impact=sum(priorities[n] for n in names), explanation=explain(f,names),
                       assumptions=tuple(sorted({u.assumption for u in f.evidence if u.assumption})))


def detect(scenario: Scenario, state: Snapshot, horizon: int, plan: DispatchPlan | None = None,
           policy: Policy = Policy(), *, exhaustive=False) -> Report:
    projected = project(scenario, state, horizon, plan, policy)
    findings, gaps = scan(scenario.resources, projected.uses, scenario.disruptions,
                          state.simulation_time, horizon, policy, exhaustive=exhaustive)
    snap = state.snapshot_fingerprint
    priorities = {t.id:t.priority_weight for t in scenario.trains}
    conflicts = tuple(describe(findings + projected.issues, state, snap, horizon, priorities, policy))
    return Report(scenario_id=state.scenario_id, scenario_fingerprint=state.fingerprint,
                  snapshot_fingerprint=snap, state_version=state.state_version,
                  start=state.simulation_time, horizon=horizon, hypothetical=plan is not None,
                  policy=policy, assumptions=ASSUMPTIONS, coverage=projected.gaps+gaps,
                  intervals=projected.uses, conflicts=conflicts, train_ids=tuple(sorted(priorities)),
                  dependencies=dependencies(state, policy.waits))
