"""Deterministic constructive event loop over a private calendar."""
from collections import defaultdict
from dataclasses import dataclass, field, replace, asdict
from time import perf_counter
import networkx as nx
from app.domain.dispatch_plan import DispatchPlan, TrainPlan, Occupation, Boundary
from app.domain.trains import Stop
from app.services.twin.reducer import reduce_event
from app.services.validation.contracts import digest
from app.services.validation.validator import validate
from .policies import POLICIES, rank, Limits
from .calendar import Calendar, Slot, Limit
from .movement import compatible, stop_bundle, advance


class Unsupported(Exception):
    pass


@dataclass
class Cursor:
    train: object
    index: int
    request: int
    delay: int
    running: bool = False
    done: bool = False
    current: Slot | None = None
    hold: int | None = None
    rows: list = field(default_factory=list)
    holds: list = field(default_factory=list)
    blocked: list = field(default_factory=list)


def occupation(u):
    return Occupation(resource_id=u.resource,start=u.start,end=u.end)


def cycles(edges):
    graph=nx.DiGraph()
    graph.add_edges_from(edges)
    return sorted(sorted(group) for group in nx.strongly_connected_components(graph) if len(group)>1)


class Engine:
    def __init__(self,s,state,history,policy,horizon,algorithm,limits):
        self.s,self.state,self.history,self.policy=s,state,history,policy
        self.start,self.end=state.simulation_time,horizon
        self.algorithm,self.limits=algorithm,limits
        self.cal=Calendar(s,policy,horizon,limits.attempts)
        self.arcs={a.id:a for a in s.arcs}
        self.dwell={x.id:x.min_dwell for x in s.stations}
        self.junctions=defaultdict(list)
        self.options={}
        self.events=self.iterations=0
        self.ranking=self.lookahead=0.
        self.cursors=[]
        self.decisions=[]
        self.dependencies=[]
        self.wait_cycles=[]
        self.diagnostics=[]
        self.started=perf_counter()

    def check_time(self):
        if self.limits.timeout_ms is not None and (perf_counter()-self.started)*1000>=self.limits.timeout_ms:
            raise Limit("TIMEOUT")

    def initialize(self):
        s,state=self.s,self.state
        if (self.algorithm not in POLICIES or not self.start<self.end<=s.config.horizon
                or state.fingerprint!=s.fingerprint):
            raise Unsupported("INPUT_CONTEXT")
        if len(self.history)!=state.state_version:
            raise Unsupported("MISSING_HISTORY")
        before=None
        trains={t.id:t for t in s.trains}
        for event in self.history:
            self.check_time()
            try:
                after=reduce_event(s,before,event)
            except ValueError as exc:
                raise Unsupported("INVALID_HISTORY") from exc
            if event.payload:
                tid=event.payload.train_id
                p=next(x for x in before.positions if x.train_id==tid)
                q=next(x for x in after.positions if x.train_id==tid)
                if p.resource_id and p.resource_id!=q.resource_id:
                    r=next(x for x in before.resources if x.resource_id==p.resource_id)
                    o=next(x for x in r.occupants if x.train_id==tid)
                    t=trains[tid]
                    direction=self.arcs[t.route[p.stop_index]].direction if p.lifecycle=="RUNNING" else t.direction
                    self.cal.rows[r.resource_id].append(Slot(tid,r.resource_id,o.entered,event.time,direction))
                    if p.lifecycle=="DWELLING" and p.stop_index<len(t.route):
                        for j in self.policy.junctions:
                            if self.cal.resources[j.resource].station==t.stops[p.stop_index].station:
                                self.cal.rows[j.resource].append(Slot(tid,j.resource,o.entered,o.entered+j.duration,
                                    t.direction,t.route[p.stop_index-1:p.stop_index+1]))
            before=after
        if before!=state:
            raise Unsupported("REPLAY_MISMATCH")
        if any(x.seconds is None for x in self.policy.headways):
            raise Unsupported("MISSING_HEADWAY")
        registry={o.train_id:o.entered for r in state.resources for o in r.occupants}
        for r in s.resources:
            if r.kind=="junction":
                j=self.cal.specs.get(r.id)
                if not j or j.clearance is None:
                    raise Unsupported("MISSING_JUNCTION")
                self.junctions[r.station].append(j)
        through=defaultdict(set)
        for train in s.trains:
            for stop in train.stops[1:-1]:
                through[stop.station].add(train.direction)
        for p in sorted(state.positions,key=lambda x:x.train_id):
            t=trains[p.train_id]
            c=Cursor(t,p.stop_index,max(self.start,t.release+t.initial_delay),p.delay,
                     running=p.lifecycle=="RUNNING",done=p.lifecycle=="COMPLETED",hold=p.holding_since)
            self.cursors.append(c)
            if c.done:
                continue
            if self.policy.require_length and not t.length_m:
                raise Unsupported("MISSING_LENGTH")
            for k,stop in enumerate(t.stops):
                options=sorted(key for key in t.compatible_platforms if
                    self.cal.resources[key].station==stop.station and compatible(t,self.cal.resources[key],t.direction))
                ordered=options if t.direction=="DOWN" else options[::-1]
                # Keep one escape track for opposing through traffic at shared stations.
                if 0<k<len(t.route) and len(ordered)>1 and len(through[stop.station])>1:
                    ordered=ordered[:-1]
                self.options[t.id,stop.station]=ordered
                if not options or (k==0 and t.initial_position not in options):
                    raise Unsupported("INCOMPATIBLE_STATION")
                if k<len(t.route):
                    a=self.arcs[t.route[k]]
                    if not compatible(t,self.cal.resources[a.block],a.direction):
                        raise Unsupported("INCOMPATIBLE_BLOCK")
                    if k:
                        for spec in self.junctions[stop.station]:
                            if t.route[k-1:k+1] not in spec.movements:
                                raise Unsupported("UNSUPPORTED_MOVEMENT")
            if p.resource_id:
                entered=registry[t.id]
                if c.running:
                    arc=self.arcs[t.route[c.index]]
                    rows=[Slot(t.id,p.resource_id,entered,self.start+1,arc.direction,locked=True)]
                else:
                    rows=stop_bundle(self,t,c.index,entered,p.resource_id,self.start+1-entered)
                    c.request=rows[0].end
                c.current=rows[0]
                c.rows.extend(rows)
                for u in rows:
                    self.cal.rows[u.resource].append(u)
                c.done=c.index==len(t.route)
                if c.done and c.hold is not None:
                    c.holds.append(Occupation(resource_id=p.resource_id,start=c.hold,end=c.current.end))

    def order(self,c,now):
        # An underway train has an irrevocable block entry.
        return (0 if c.running else 1,*rank(self.algorithm,c.train,c.index,c.request,now,c.delay,self.limits))

    def grant(self,c,now,rows,alternatives,skipped):
        t=c.train
        wait=now-c.request
        admission=not c.rows
        if admission:
            c.rows.extend(rows)
            station=rows[0]
        else:
            if not c.running and (wait or c.hold is not None):
                c.holds.append(Occupation(resource_id=c.current.resource,
                                          start=c.hold if c.hold is not None else c.request,end=now))
            c.rows[c.rows.index(c.current)]=rows[0]
            c.rows.extend(rows[1:])
            station=rows[1 if c.running else 2]
            c.index+=1
            c.hold=None
            c.running=False
        requested=rows[0] if admission or rows[0].resource==self.arcs[t.route[c.index-1]].block else rows[1]
        self.decisions.append(dict(time=now,train=t.id,policy=self.algorithm,ranking=alternatives,
            request=requested.resource,interval=(requested.start,requested.end),wait=wait,station=station.resource,
            blockers=tuple(c.blocked)+tuple(asdict(x) for x in skipped),lookahead="ADMISSION" if admission else "LANDING_RESERVED",
            code="ORIGIN" if admission else "MOVEMENT",explanation=(
                f"{self.algorithm} selected {t.id} after {wait} s waiting. Reserved {requested.resource} "
                f"[{requested.start},{requested.end}) with station track {station.resource}.")))
        c.blocked.clear()
        c.current=station
        c.request=station.end
        c.delay=max(0,station.start-t.stops[c.index].arrival)
        c.done=c.index==len(t.route)

    def run(self):
        self.initialize()
        now=self.start
        while now<self.end:
            self.check_time()
            pending=[c for c in self.cursors if not c.done]
            if not pending:
                break
            self.events+=1
            if self.events>self.limits.events:
                raise Limit("EVENT_BUDGET")
            future=[c.request for c in pending if c.request>now]
            start=perf_counter()
            ready=sorted((c for c in pending if c.request<=now),key=lambda c:self.order(c,now))
            ranking=[self.order(c,now) for c in ready]
            self.ranking+=perf_counter()-start
            progress=False
            edges=[]
            for k,c in enumerate(ready):
                self.check_time()
                self.iterations+=1
                if self.iterations>self.limits.iterations:
                    raise Limit("ITERATION_BUDGET")
                start=perf_counter()
                failures,rows,skipped=advance(self,c,now)
                self.lookahead+=perf_counter()-start
                if failures:
                    for why in failures:
                        if why.until and why.until>now:
                            future.append(why.until)
                        edges.extend((c.train.id,v) for v in why.owners)
                        detail=asdict(why)
                        if detail not in c.blocked:
                            c.blocked.append(detail)
                    if c.running:
                        raise Limit("ACTIVE_BLOCK_LANDING_UNAVAILABLE")
                    continue
                self.grant(c,now,rows,ranking[k:],skipped)
                progress=True
            self.dependencies=sorted(set(edges))
            if progress:
                continue
            if edges:
                for group in cycles(edges):
                    if group not in self.wait_cycles:
                        self.wait_cycles.append(group)
            if not future:
                future=[self.end] if all(c.current and not c.running for c in pending) and self.end<self.s.config.horizon else []
                if not future:
                    raise Limit("NO_ELIGIBLE_MOVEMENT")
            if min(future)>=self.end==self.s.config.horizon and ready:
                raise Limit("NO_MOVEMENT_BEFORE_SCENARIO_END")
            now=min(future)
        self.check_time()
        return self.finish()

    def finish(self):
        plans=[]
        for c in self.cursors:
            t=c.train
            if not c.rows:
                if not c.done and t.release+t.initial_delay<self.end:
                    raise Limit("UNSERVED_RELEASE")
                plans.append(TrainPlan(train_id=t.id,status="ALREADY_COMPLETED" if c.done else "DEFERRED",
                   selected_route=() if c.done else t.route,occupations=(),planned_stops=(),
                   boundary=None if c.done else Boundary(resource_id=None,stop_index=0)))
                continue
            if not c.done and c.current.end<=self.end:
                if not self.cal.resources[c.current.resource].can_hold:
                    raise Limit("NO_HOLD")
                old=c.current
                new=replace(old,end=self.end+1,locked=False)
                if self.cal.reserve([new],remove=(old,)):
                    raise Limit("BOUNDARY_CAPACITY")
                c.rows[c.rows.index(old)]=new
                hold_start=c.hold if c.hold is not None else old.end
                if hold_start<self.end:
                    c.holds.append(Occupation(resource_id=old.resource,start=hold_start,end=new.end))
            elif c.hold is not None and not c.done:
                c.holds.append(Occupation(resource_id=c.current.resource,start=c.hold,end=c.current.end))
            uses=[u for u in c.rows if u.start<self.end]
            physical=[u for u in uses if not u.movement]
            final=physical[-1]
            stops=[Stop(station=self.cal.resources[u.resource].station,platform=u.resource,arrival=u.start,departure=u.end)
                   for u in physical if self.cal.resources[u.resource].kind in ("loop","platform")]
            done=c.done and c.current.end<=self.end
            index=c.index-int(final.resource!=c.current.resource)
            status="COMPLETED" if done else "HELD" if any(h.end>=self.end for h in c.holds) else "IN_PROGRESS"
            plans.append(TrainPlan(train_id=t.id,status=status,selected_route=t.route,planned_stops=stops,
                occupations=tuple(map(occupation,uses)),holds=c.holds,
                boundary=None if done else Boundary(resource_id=final.resource,stop_index=index)))
        return DispatchPlan(scenario_id=self.state.scenario_id,fingerprint=self.s.fingerprint,
            snapshot_fingerprint=self.state.snapshot_fingerprint,state_version=self.state.state_version,
            policy_fingerprint=digest(self.policy.model_dump()),configuration_fingerprint=digest(self.limits.model_dump()),
            algorithm=self.algorithm,horizon=self.end,trains=plans,generation_status="CANDIDATE")

def metrics(engine,report):
    from statistics import mean
    classes={t.id:t.train_class for t in engine.s.trains}
    waits=defaultdict(list)
    delays=defaultdict(list)
    for d in engine.decisions:
        waits[classes[d["train"]]].append(d["wait"])
    if report:
        for row in report.metrics.arrivals:
            if row.train not in report.metrics.unfinished:
                at=row.actual if row.actual is not None else row.proposed
                if at is not None:
                    delays[classes[row.train]].append(max(0,at-row.scheduled))
    def summary(data):
        return dict(mean=mean(data),maximum=max(data),count=len(data)) if data else None
    all_delays=sorted(x for values in delays.values() for x in values)
    return dict(by_class={k:dict(delay=summary(delays[k]),wait=summary(waits[k])) for k in sorted(set(classes.values()))},
                waiting=summary([d["wait"] for d in engine.decisions]),
                p95=all_delays[(95*len(all_delays)-1)//100] if all_delays else None,
                utilization={k:sum(max(0,min(x.end,engine.end)-max(engine.start,x.start)) for x in rows)/
                    (engine.cal.resources[k].capacity*max(1,engine.end-engine.start))
                    for k,rows in sorted(engine.cal.rows.items()) if rows})


def dispatch(scenario,state,history,policy,horizon,algorithm="FCFS",limits=Limits()):
    start=perf_counter()
    e=Engine(scenario,state,history,policy,horizon,algorithm,limits)
    plan=report=None
    try:
        plan=e.run()
        status="COMPLETE" if all(t.status in ("COMPLETED","ALREADY_COMPLETED") for t in plan.trains) else "HORIZON_LIMITED"
    except (Limit,Unsupported) as exc:
        status="UNSUPPORTED_INPUT" if isinstance(exc,Unsupported) else "TIMEOUT" if str(exc)=="TIMEOUT" else "STALLED"
        e.diagnostics.append(str(exc))
    if plan and limits.timeout_ms is not None and (perf_counter()-e.started)*1000>=limits.timeout_ms:
        status="TIMEOUT"
        e.diagnostics.append(status)
    built=perf_counter()
    if plan:
        report=validate(scenario,state,plan,policy,history,horizon)
    checked=perf_counter()
    if any(len(d["blockers"])>=3 for d in e.decisions):
        e.diagnostics.append("REPEATED_POSTPONEMENT")
    result=dict(status=status,plan=plan,report=report,decisions=e.decisions,diagnostics=e.diagnostics,
                obligations=report.metrics.unfinished if report else tuple(t.id for t in scenario.trains),
                blocked={c.train.id:c.blocked for c in e.cursors if c.blocked},dependencies=e.dependencies,
                potential_cycles=e.wait_cycles,events=e.events,attempts=e.cal.attempts,
                rejections=e.cal.rejected,iterations=e.iterations,stalls=int(status=="STALLED"),
                reservations=tuple(u for key in sorted(e.cal.rows) for u in e.cal.rows[key]),
                fairness=metrics(e,report),eligible=False)
    result["times_ms"]=dict(construction=1000*(built-start),validation=1000*(checked-built),
        reservation=1000*e.cal.seconds,ranking=1000*e.ranking,lookahead=1000*e.lookahead,
        total=1000*(perf_counter()-start))
    return result
