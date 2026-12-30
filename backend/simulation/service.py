"""Advisory discrete-event study. Only reducer events move simulated trains."""
from collections import defaultdict
from dataclasses import asdict
from time import perf_counter
import simpy

from app.domain.events import Event,TransitionError
from app.services.dispatch.dispatcher import Engine, Unsupported, Limit, Limits
from app.services.optimization.service import optimize,Config,VERSION as MODEL
from app.services.validation.validator import validate
from app.services.validation.contracts import digest
from .contracts import Settings,VERSION,noise
from .monitor import Monitor,circular,minimum
from .replay import LocalView,transition,replay
from .reservations import reserve,cancel_unused
from .metrics import metrics


class Stop(Exception):
    pass


class Episode:
    def __init__(self,s,initial,history,p,cfg=Settings(),cancelled=None,alerts=()):
        self.s,self.initial,self.history,self.p,self.cfg = s,initial,history,p,cfg
        self.started = perf_counter()
        self.cancelled = cancelled
        self.view = LocalView(s)
        self.env = simpy.Environment(initial_time=initial.simulation_time)
        self.state = initial
        self.events = list(history)
        self.arcs = {x.id:x for x in s.arcs}
        self.index = {t.id:i for i,t in enumerate(s.trains)}
        self.mon = Monitor(s,p,initial)
        self.holds,self.uses,self.decisions,self.disruptions = [],[],[],[]
        self.calls,self.triggers,self.waits,self.exposure = [],[],[],[]
        self.times,self.observations = [],{}
        self.effects = list(s.disruptions)
        self.deadline = self.started+cfg.wall
        self.last = self.now
        self.plan = None
        self.planned = None
        self.blocked = []
        self.hidden = tuple(cfg.unexpected) if cfg.stochastic else ()
        self.boundaries = {v for d in (*self.effects,*self.hidden) for v in (d.start,d.end) if v>=self.now}
        self.key = digest([VERSION,s.fingerprint,initial.snapshot_fingerprint,digest(p.model_dump()),cfg.model_dump()])
        # Offline detectors deliver simulated evidence at its observation time.
        self.alerts = defaultdict(list)
        for at,kind,train,value in alerts:
            if (kind not in ("ARRIVAL_DEVIATION","RESERVATION_INVALIDATED","CONFLICT")
                    or train not in self.index or type(at) is not int or at<self.now
                    or type(value) is not int or at>=cfg.horizon or cfg.mode!="replan"):
                raise ValueError("INVALID_ALERT")
            self.alerts[at].append((kind,train,value))
        if alerts:
            self.key = digest([self.key,sorted(self.alerts.items())])

    @property
    def now(self):
        return self.env.now

    def watchdog(self):
        if self.cancelled and self.cancelled():
            raise Stop("CANCELLED","REQUEST")
        if (len(self.events)-len(self.history)>=self.cfg.events or perf_counter()>self.deadline
                or self.now-self.last>self.cfg.idle):
            raise Stop("TIMEOUT","WATCHDOG")

    def pos(self,tid):
        return self.state.positions[self.index[tid]]

    def observe(self,tid,key):
        now = self.now
        t = self.mon.t[tid]
        i = self.pos(tid).stop_index
        r = self.mon.r[key]
        active = [d for d in self.effects if d.target==key and d.start<=now<d.end]
        station = t.stops[i+1].station
        self.observations[tid] = dict(index=i,at=now,available=now,priority=t.priority_weight,
            direction=self.arcs[t.route[i]].direction,train_class=t.train_class,length=r.length_m,
            speed=min([t.max_speed_kmh,r.speed_kmh]+[d.speed_kmh for d in active if d.speed_kmh]),
            weather=max([100]+[d.runtime_percent for d in active if d.runtime_percent]),
            restrictions=[d.id for d in active],delay=max(0,now-t.stops[i].departure),
            scheduled=t.stops[i+1].arrival-t.stops[i].departure,
            load=sum(self.mon.r[x.resource_id].station==station and x.count or 0 for x in self.state.resources),
            occupancy=sum(k==key for k,_ in self.mon.active.values()),
            holding=sum(b-a for train,a,b in self.holds if train==tid))

    def emit(self,kind,tid=None,key=None):
        self.watchdog()
        now = self.now
        version = self.state.state_version
        ev = Event(scenario_id=self.state.scenario_id,event_id=f"sim-{version}",expected_version=version,
                   time=now,kind=kind,payload=dict(train_id=tid,resource_id=key) if tid else None)
        pos = self.pos(tid) if tid else None
        after = transition(self.view,self.state,ev)
        if tid:
            t = self.mon.t[tid]
            i = pos.stop_index
            new = after.positions[self.index[tid]].resource_id
            old = pos.resource_id
            if kind=="hold_end":
                self.holds.append((tid,pos.holding_since,now))
            nested = []
            if new!=old:
                if old:
                    _,at = self.mon.active[tid]
                    r = self.mon.r[old]
                    duration = (minimum(t,r,at,now,self.effects) if r.kind=="block" else self.mon.dw[r.station])
                    if now-at<duration:
                        raise Stop("FAILED","SHORT_OCCUPATION")
                if new:
                    direction = self.arcs[t.route[i]].direction if kind=="enter" else t.direction
                    why = self.mon.check(tid,new,now,direction,self.effects)
                    if why:
                        raise Stop("STALLED",why)
                    if kind=="arrive" and i+1<len(t.route):
                        for j in self.p.junctions:
                            if self.mon.r[j.resource].station==t.stops[i+1].station:
                                pair = t.route[i:i+2]
                                if pair not in j.movements:
                                    raise Stop("UNSUPPORTED_INPUT","JUNCTION_MAPPING")
                                why = self.mon.check(tid,j.resource,now,t.direction,self.effects,pair)
                                if why:
                                    raise Stop("STALLED",why)
                                nested.append((j,pair))
                if old:
                    self.uses.append(dict(train=tid,key=old,start=at,end=now,index=i,
                                          obs=self.observations.pop(tid,None),censored=False))
                    self.mon.used[old].append((tid,at,now,self.arcs[t.route[i]].direction if r.kind=="block" else t.direction,None))
                    del self.mon.active[tid]
                if new:
                    if kind=="enter":
                        self.observe(tid,new)
                    self.mon.active[tid] = (new,now)
                for j,pair in nested:
                    self.mon.used[j.resource].append((tid,now,now+j.duration,t.direction,pair))
                    self.uses.append(dict(train=tid,key=j.resource,start=now,end=now+j.duration,
                                          index=i+1,obs=None,censored=False))
                self.last = now
        self.state = after
        self.events.append(ev)
        self.mon.verify(after)

    def boundary(self):
        if self.now not in self.boundaries:
            return []
        self.boundaries.remove(self.now)
        revealed = []
        for d in self.hidden:
            if d.start==self.now:
                self.effects.append(d)
                revealed.append(d)
        for d in sorted(self.effects,key=lambda x:(x.start==self.now,x.id)):
            if self.now in (d.start,d.end):
                self.disruptions.append(dict(time=self.now,id=d.id,kind=d.kind,target=d.target,
                    change="start" if self.now==d.start else "end",unexpected=d in self.hidden))
        if self.state.simulation_time<self.now:
            self.emit("advance")
        for d in revealed:
            owners = [tid for tid,(k,_) in self.mon.active.items() if k==d.target]
            if owners and d.kind in ("maintenance","track_closure","platform_unavailable","capacity_reduction"):
                if len(owners)>(d.capacity or 0):
                    self.exposure.append(dict(time=self.now,trains=owners,disruption=d.id))
            if owners and d.kind in ("weather","speed_limit"):
                raise Stop("UNSUPPORTED_INPUT","ACTIVE_TRAVERSAL_DURATION_CHANGED")
        return revealed

    def wait_until(self,when):
        self.watchdog()
        target = min(when,self.cfg.horizon)
        yield self.env.timeout(target-self.now)
        if self.now>=self.cfg.horizon:
            if self.state.simulation_time<self.now:
                self.emit("advance")
            raise Stop("HORIZON_LIMITED","END")

    def train_process(self,c):
        # Concurrent train alarms. Only the dispatcher commits a movement.
        while True:
            if c.current and not c.running and self.pos(c.train.id).lifecycle=="RUNNING":
                at = c.current.start
            else:
                at = c.request
            if at<=self.now:
                return
            yield self.env.timeout(at-self.now)
            return c.train.id

    def online(self):
        cfg = self.cfg
        engine = Engine(self.s,self.state,tuple(self.events),self.p,self.s.config.horizon,
                        cfg.policy,Limits(attempts=cfg.attempts,iterations=100000))
        engine.initialize()
        for c in engine.cursors:
            if not c.current:
                c.request = max(c.request,c.train.release+c.train.initial_delay+noise(cfg,c.train.id,0,"release"))
        for key,rows in engine.cal.rows.items():
            for u in rows:
                if u.end<=self.now or u.movement:
                    self.mon.used[key].append((u.train,u.start,u.end,u.direction,u.movement))
        postponed = 0
        while True:
            self.watchdog()
            now = self.now
            for d in self.boundary():
                engine.cal.effects[d.target].append(d)
                self.triggers.append(dict(time=now,reason=d.kind,result="RECHECK"))
            future = list(self.boundaries)
            edges = []
            progress = False
            for c in engine.cursors:
                if not c.current or c.running:
                    continue
                tid = c.train.id
                pos = self.pos(tid)
                if pos.lifecycle=="RUNNING":
                    if c.current.start>now:
                        future.append(c.current.start)
                        continue
                    self.emit("arrive",tid,c.current.resource)
                    progress = True
                if c.done and self.pos(tid).lifecycle!="COMPLETED":
                    if c.current.end>now:
                        future.append(c.current.end)
                    else:
                        if self.pos(tid).holding_since is not None:
                            self.emit("hold_end",tid,c.current.resource)
                        self.emit("complete",tid,c.current.resource)
                        progress = True
            if all(p.lifecycle=="COMPLETED" for p in self.state.positions):
                candidate = engine.finish()
                report = validate(self.s,self.initial,candidate,self.p,self.history,self.s.config.horizon)
                self.execution_check = report.verdict
                if report.verdict!="VALID":
                    self.mon.findings.extend(x.code for x in report.violations)
                    raise Stop("FAILED","EXECUTION_ASSESSMENT")
                return
            pending = [c for c in engine.cursors if not c.done]
            future.extend(c.request for c in pending if c.request>now)
            ready = sorted([c for c in pending if c.request<=now],key=lambda c:engine.order(c,now))
            eligible = [c.train.id for c in ready]
            for j,c in enumerate(ready):
                tid = c.train.id
                pos = self.pos(tid)
                before = digest([self.view.fingerprint,self.state.state_version,now,
                    sorted(self.mon.active.items()),[d.id for d in self.effects]])
                fails,rows,skips = reserve(engine,c,now,cfg)
                self.decisions.append(dict(time=now,train=tid,request=pos.next_resource,
                    resource=pos.resource_id,index=pos.stop_index,ready=eligible[j:],state=before,
                    selected=not fails,blocked=[asdict(x) for x in (*fails,*skips)]))
                if fails:
                    for b in fails:
                        if b.until and b.until>now:
                            future.append(b.until)
                        edges.extend((tid,owner) for owner in b.owners)
                    if c.running:
                        raise Stop("STALLED","ACTIVE_LANDING")
                    continue
                if not c.rows:
                    self.emit("release",tid,c.train.initial_position)
                elif not c.running:
                    if pos.holding_since is not None:
                        self.emit("hold_end",tid,pos.resource_id)
                    self.emit("enter",tid,pos.next_resource)
                engine.grant(c,now,rows,[],skips)
                progress = True
            if progress:
                postponed = 0
                continue
            postponed += 1
            if postponed>cfg.postponements:
                raise Stop("TIMEOUT","POSTPONEMENT_LIMIT")
            for c in ready:
                pos = self.pos(c.train.id)
                if pos.resource_id and pos.holding_since is None and self.mon.r[pos.resource_id].can_hold:
                    self.emit("hold_start",c.train.id,pos.resource_id)
            groups = circular(edges)
            if edges:
                self.waits.append(dict(time=now,edges=edges,cycles=groups,until=min(future,default=None)))
            if not future:
                for c in ready:
                    cancel_unused(engine.cal,c.train.id,now)
                raise Stop("DEADLOCKED" if groups else "STALLED","NO_FUTURE_RELEASE")
            at = min(future)
            alarms = [self.env.process(self.train_process(c)) for c in engine.cursors if c.request==at]
            if alarms and at<cfg.horizon:
                yield self.env.all_of(alarms)
            if self.now<at:
                yield from self.wait_until(at)
    def solve(self,reason):
        cfg = self.cfg
        # Reconstruct a private planning projection for already observed track changes.
        from app.services.twin.reducer import replay as canonical_replay
        trains = list(self.s.trains)
        seen = defaultdict(int)
        for e in self.events:
            if e.kind in ("arrive","exit"):
                tid = e.payload.train_id
                seen[tid]+=1
                if e.kind=="arrive":
                    i = self.index[tid]
                    stops = list(trains[i].stops)
                    n = seen[tid]
                    stops[n] = stops[n].model_copy(update={"platform":e.payload.resource_id})
                    trains[i] = trains[i].model_copy(update={"stops":tuple(stops)})
        projected = self.s.model_copy(update={"trains":tuple(trains),"disruptions":tuple(self.effects)})
        state = canonical_replay(projected,self.events)
        if state.positions!=self.state.positions:
            raise Stop("UNSUPPORTED_INPUT","PROJECTION_DIVERGENCE")
        rolling = cfg.mode=="rolling"
        params = Config(horizon=cfg.horizon if rolling else self.s.config.horizon,
                        mode="rolling" if rolling else "full",seconds=cfg.solver_seconds,deterministic=.005)
        start = perf_counter()
        out = optimize(projected,state,tuple(self.events),self.p,params)
        self.times.append(perf_counter()-start)
        fallback = out["fallback"]
        report = fallback["report"] if fallback else out["report"]
        self.calls.append(dict(version=len(self.calls)+1,time=self.now,reason=reason,model=MODEL,
            config=params.model_dump(),native=(out["stats"] or {}).get("native"),
            raw=out["report"].verdict if out["report"] else None,fallback=out["selected"] if fallback else None,
            verdict=report.verdict if report else None,record=report.validation_id if report else None))
        self.watchdog()
        if not out["selected"] or not report or report.verdict!="VALID":
            raise Stop("STALLED","FALLBACK_UNAVAILABLE")
        if not self.plan:
            self.planned = report.metrics.weighted_delay if report.metrics.full_scope else None
        self.plan = fallback["plan"] if fallback else out["plan"]

    def timetable(self):
        tasks = defaultdict(list)
        for t in self.plan.trains:
            tid = t.train_id
            pos = self.pos(tid)
            if pos.lifecycle=="COMPLETED":
                continue
            rows = [u for u in t.occupations if self.mon.r[u.resource_id].kind!="junction"]
            for i,u in enumerate(rows):
                if i or not pos.resource_id:
                    kind = ("enter" if self.mon.r[u.resource_id].kind=="block" else
                            "arrive" if i else "release")
                    tasks[u.start].append((kind,tid,u.resource_id))
            for h in t.holds:
                if h.start>=self.now and h.start!=pos.holding_since:
                    tasks[h.start].append(("hold_start",tid,h.resource_id))
                tasks[h.end].append(("hold_end",tid,h.resource_id))
            if rows and t.status=="COMPLETED":
                tasks[rows[-1].end].append(("complete",tid,rows[-1].resource_id))
        return tasks

    def fixed(self):
        if self.plan is None:
            self.solve("INITIAL")
        else:
            report = validate(self.s,self.initial,self.plan,self.p,self.history,self.plan.horizon)
            if report.verdict!="VALID" or not report.metrics.full_scope:
                raise Stop("UNSUPPORTED_INPUT","STALE_OR_INVALID_PLAN")
            self.planned = report.metrics.weighted_delay
        cfg = self.cfg
        last = self.now
        while True:
            tasks = self.timetable()
            times = set(tasks)|self.boundaries|set(self.alerts)
            if cfg.period and len(self.calls)<=cfg.replans:
                times.add(last+cfg.period)
            for at in sorted(times):
                if at<self.now:
                    raise Stop("FAILED","PAST_RESERVATION")
                yield from self.wait_until(at)
                revealed = self.boundary()
                affected = [d for d in revealed if any(
                    u.resource_id==d.target and u.start<d.end and u.end>d.start
                    for train in self.plan.trains for u in train.occupations)]
                reason = ",".join(d.kind for d in affected)
                if revealed and not affected:
                    self.triggers.append(dict(time=at,reason="DISRUPTION",result="NO_INTERSECTION"))
                if not reason and cfg.period and len(self.calls)<=cfg.replans and self.now>=last+cfg.period:
                    reason = "PERIODIC"
                for signal,train,value in self.alerts.pop(at,[]):
                    significant = signal!="ARRIVAL_DEVIATION" or abs(value)>=cfg.deviation
                    self.triggers.append(dict(time=at,reason=signal,train=train,value=value,
                                              result="REQUEST" if significant else "BELOW_THRESHOLD"))
                    if significant:
                        reason = ",".join(filter(None,[reason,signal]))
                for kind,tid,key in tasks[at]:
                    pos = self.pos(tid)
                    t = self.mon.t[tid]
                    if kind=="release" and at<t.release+t.initial_delay+noise(cfg,tid,0,"release"):
                        reason = "RELEASE_DELAY"
                    if kind=="enter" and noise(cfg,tid,pos.stop_index,"run"):
                        reason = "RUN_DEVIATION"
                    if kind=="arrive" and noise(cfg,tid,pos.stop_index+1,"dwell"):
                        reason = "DWELL_DEVIATION"
                if reason:
                    can = cfg.mode=="replan" and len(self.calls)<=cfg.replans and at-last>=cfg.cooldown
                    self.triggers.append(dict(time=at,reason=reason,result="REPLAN" if can else "WITHHOLD"))
                    if not can:
                        raise Stop("STALLED","PLAN_WITHHELD")
                    if self.state.simulation_time!=at:
                        self.emit("advance")
                    self.solve(reason)
                    last = at
                    break
                order = ("hold_end","complete","enter","arrive","release","hold_start")
                pending = sorted(tasks[at],key=lambda x:(order.index(x[0]),x[1]))
                while pending:
                    deferred = []
                    for kind,tid,key in pending:
                        fingerprint = digest([self.state.state_version,sorted(self.mon.active.items()),at])
                        try:
                            self.emit(kind,tid,key)
                        except TransitionError as exc:
                            if exc.code!="NO_CAPACITY":
                                raise
                            deferred.append((kind,tid,key))
                            continue
                        if kind in ("release","enter"):
                            self.decisions.append(dict(time=at,train=tid,request=key,selected=True,
                                ready=[tid],blocked=[],state=fingerprint,index=self.pos(tid).stop_index))
                    if len(deferred)==len(pending):
                        raise Stop("STALLED","ATOMIC_CYCLE")
                    pending = deferred
                if all(p.lifecycle=="COMPLETED" for p in self.state.positions):
                    self.execution_check = "VALIDATED_PLAN_REPLAY"
                    return
            else:
                yield from self.wait_until(cfg.horizon)

    def process(self):
        try:
            if self.cfg.horizon>self.s.config.horizon or self.now>=self.cfg.horizon:
                raise Stop("UNSUPPORTED_INPUT","SCOPE")
            if replay(self.s,self.history)!=self.initial:
                raise Stop("UNSUPPORTED_INPUT","HISTORY")
            if any(d.target not in self.mon.r or d.start<self.now or d.kind=="initial_delay" for d in self.hidden):
                raise Stop("UNSUPPORTED_INPUT","DYNAMIC_INPUT")
            if all(pos.lifecycle=="COMPLETED" for pos in self.state.positions):
                self.execution_check = "HISTORICAL_COMPLETION"
                return "COMPLETED",None
            if self.cfg.mode=="online":
                yield from self.online()
            else:
                yield from self.fixed()
            self.watchdog()
            return "COMPLETED",None
        except Stop as exc:
            return exc.args
        except Limit as exc:
            return "TIMEOUT",str(exc)
        except Unsupported as exc:
            return "UNSUPPORTED_INPUT",str(exc)
        except TransitionError as exc:
            self.blocked.append(dict(time=self.now,code=exc.code))
            return "STALLED",exc.code
        except (ValueError,KeyError,IndexError,RuntimeError) as exc:
            self.mon.findings.append(str(exc))
            return "FAILED",repr(exc)

    def run(self,plan=None):
        self.plan = plan
        self.execution_check = "INCOMPLETE"
        status,reason = self.env.run(until=self.env.process(self.process()))
        now = self.state.simulation_time
        for tid,(k,start) in self.mon.active.items():
            self.uses.append(dict(train=tid,key=k,start=start,end=now,index=self.pos(tid).stop_index,
                                  obs=self.observations.get(tid),censored=True))
            if self.pos(tid).holding_since is not None:
                self.holds.append((tid,self.pos(tid).holding_since,now))
        for row in self.uses:
            if row["end"]>now:
                row.update(end=now,censored=True)
        result = dict(id=self.key,version=VERSION,scenario=self.s.fingerprint,initial=self.initial.snapshot_fingerprint,
            policy=digest(self.p.model_dump()),settings=self.cfg.model_dump(),status=status,reason=reason,
            start=self.initial.simulation_time,end=now,events=[e.model_dump() for e in self.events],
            final=self.state.snapshot_fingerprint,uses=self.uses,decisions=self.decisions,holds=self.holds,
            disruptions=self.disruptions,exposure=self.exposure,findings=self.mon.findings,waits=self.waits,
            rejected=self.blocked,validation=self.execution_check,planned=self.planned,calls=self.calls,
            triggers=self.triggers,metrics=metrics(self.s,self.state,self.initial,self.uses,self.holds))
        result["fingerprint"] = digest(result)
        result.update(seconds=perf_counter()-self.started,latencies=self.times,snapshot=self.state.model_dump())
        return result
