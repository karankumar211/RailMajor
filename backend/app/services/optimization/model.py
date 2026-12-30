"""Integer full-journey CP-SAT model. Uses local slots only as variable handles."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from ortools.sat.python import cp_model as cp
from app.services.twin.reducer import reduce_event
from .contracts import Unsupported


@dataclass
class Use:
    train: str
    key: str
    start: object
    end: object
    direction: str
    movement: tuple | None = None
    present: object = None
    historical: bool = False
    hint: object = None


def check_input(s,state,events,p,cfg):
    if state.fingerprint!=s.fingerprint or not state.simulation_time<cfg.horizon<=s.config.horizon:
        raise Unsupported("SCOPE")
    if len(events)!=state.state_version or not events:
        raise Unsupported("HISTORY_REQUIRED")
    legs=sum(len(t.route) for t in s.trains)
    if (len(s.trains)>200 or legs>1500 or len(s.resources)>3000 or len(events)>5000
            or len(s.disruptions)>200 or sum(len(t.compatible_platforms)*len(t.stops) for t in s.trains)>150000):
        raise Unsupported("INPUT_LIMIT")
    if sum(t.priority_weight for t in s.trains)*cfg.horizon>=2**53:
        raise Unsupported("OBJECTIVE_RANGE")
    if (max([s.config.horizon]+[r.headway for r in s.resources]+[x.seconds or 0 for x in p.headways]+
            [j.duration+(j.clearance or 0) for j in p.junctions])>10**8 or
            any(r.length_m>10**8 or r.capacity>10000 for r in s.resources) or
            any((d.runtime_percent or 0)>10000 for d in s.disruptions)):
        raise Unsupported("PARAMETER_RANGE")
    if p.continued!="prohibit" or any(x.seconds is None for x in p.headways):
        raise Unsupported("UNSUPPORTED_POLICY")
    old=None
    history=[]
    trains={t.id:t for t in s.trains}
    arcs={a.id:a for a in s.arcs}
    specs={j.resource:j for j in p.junctions}
    stations=defaultdict(list)
    for r in s.resources:
        if r.kind=="junction":
            j=specs.get(r.id)
            if not j or j.clearance is None:
                raise Unsupported("MISSING_JUNCTION")
            stations[r.station].append(j)
    for t in s.trains:
        if t.length_m is None and p.require_length:
            raise Unsupported("LENGTH_REQUIRED")
        for i in range(1,len(t.route)):
            for j in stations[t.stops[i].station]:
                if t.route[i-1:i+1] not in j.movements:
                    raise Unsupported("MISSING_MOVEMENT")
    for e in events:
        nxt=reduce_event(s,old,e)
        if e.payload:
            k=e.payload.train_id
            t=trains[k]
            pos=next(x for x in old.positions if x.train_id==k)
            new=next(x for x in nxt.positions if x.train_id==k)
            if pos.resource_id and pos.resource_id!=new.resource_id:
                r=next(x for x in old.resources if x.resource_id==pos.resource_id)
                at=next(x.entered for x in r.occupants if x.train_id==k)
                i=pos.stop_index
                direction=arcs[t.route[i]].direction if pos.lifecycle=="RUNNING" else t.direction
                history.append(Use(k,r.resource_id,at,e.time,direction,historical=True))
                if pos.lifecycle=="DWELLING" and 0<i<len(t.route):
                    for j in stations[t.stops[i].station]:
                        history.append(Use(k,j.resource,at,at+j.duration,t.direction,t.route[i-1:i+1],historical=True))
        old=nxt
    if old!=state:
        raise Unsupported("REPLAY_MISMATCH")
    return history


def durations(t,r,effects,horizon):
    """Partition by all possible integer overlap changes, then compute the least fixed point."""
    limits=[d for d in effects if d.kind in ("speed_limit","weather")]
    if len(limits)>16:
        raise Unsupported("TRAVERSAL_PARTITION_LIMIT")
    speed=min(t.max_speed_kmh,r.speed_kmh)
    def seconds(v,w):
        return ((-(-18*r.length_m//(5*v)))*w+99)//100
    choices={seconds(min(speed,x.speed_kmh or speed),y.runtime_percent or 100)
             for x in limits for y in limits}|{seconds(speed,100)}
    choices.update(seconds(min(speed,x.speed_kmh or speed),x.runtime_percent or 100) for x in limits)
    points={0,horizon+1}
    for d in limits:
        points.add(min(horizon+1,d.end))
        points.update(max(0,min(horizon+1,d.start-z+1)) for z in choices)
    result=defaultdict(list)
    ordered=sorted(points)
    for a,b in zip(ordered,ordered[1:]):
        size=seconds(speed,100)
        while True:
            active=[d for d in limits if a<d.end and a+size>d.start]
            revised=seconds(min([speed]+[d.speed_kmh or speed for d in active]),
                            max([100]+[d.runtime_percent or 100 for d in active]))
            if revised==size:
                break
            size=revised
        result[size].append((a,b-1))
    return result


class Model:
    def __init__(self,s,state,p,cfg,history,hint=None):
        self.s,self.state,self.cfg,self.policy=s,state,cfg,p
        self.h=cfg.horizon
        self.now=state.simulation_time
        self.m=cp.CpModel()
        self.r={r.id:r for r in s.resources}
        self.arcs={a.id:a for a in s.arcs}
        self.dwell={x.id:max(1,x.min_dwell) for x in s.stations}
        self.spec={j.resource:j for j in p.junctions}
        self.rules={(x.resource,x.directions):x for x in p.headways}
        self.effects=defaultdict(list)
        self.uses=defaultdict(list)
        self.intervals=defaultdict(list)
        self.rows=defaultdict(list)
        self.cost=[]
        self.entered={o.train_id:o.entered for r in state.resources for o in r.occupants}
        self.positions={x.train_id:x for x in state.positions}
        self.hints={x.train_id:x for x in hint.trains} if hint else {}
        for d in s.disruptions:
            self.effects[d.target].append(d)
        for x in history:
            self.uses[x.key].append(x)
            if x.end>self.now:
                self.intervals[x.key].append(self.m.new_fixed_size_interval_var(x.start,x.end-x.start,"prior"))
        for t in s.trains:
            self.train(t)
            self.guard()
        for key,rows in sorted(self.uses.items()):
            self.resource(key,rows)
            self.guard()
        self.m.minimize(sum(self.cost))
        self.guard()

    def guard(self):
        if len(self.m.proto.variables)>self.cfg.max_variables or len(self.m.proto.constraints)>self.cfg.max_constraints:
            raise Unsupported("MODEL_LIMIT")

    def var(self,name,hint=None,boolean=False):
        x=self.m.new_bool_var(name) if boolean else self.m.new_int_var(0,self.h,name)
        if hint is not None:
            self.m.add_hint(x,int(hint))
        return x

    def add(self,u,size):
        self.uses[u.key].append(u)
        self.rows[u.train].append(u)
        if u.present is None:
            interval=self.m.new_interval_var(u.start,size,u.end,u.key)
        else:
            interval=self.m.new_optional_interval_var(u.start,size,u.end,u.present,u.key)
        self.intervals[u.key].append(interval)

    def train(self,t):
        pos=self.positions[t.id]
        if pos.lifecycle=="COMPLETED":
            actual=pos.times[-1].actual_arrival
            self.cost.append(max(0,actual-t.stops[-1].arrival)*t.priority_weight)
            return
        hint=self.hints.get(t.id)
        ordinary=iter(x for x in hint.occupations if self.r[x.resource_id].kind!="junction") if hint else iter(())
        current=pos.resource_id
        first=2*pos.stop_index+int(pos.lifecycle=="RUNNING")
        start=None
        for n in range(first,2*len(t.route)+1):
            i,block=divmod(n,2)
            row=next(ordinary,None)
            fixed=current if n==first else None
            if start is None:
                start=self.var("release",row.start if row else None)
                self.m.add(start>=t.release+t.initial_delay)
                self.m.add(start==self.entered[t.id] if fixed else start>=self.now)
            end=self.var("exit",row.end if row else None)
            size=self.var("duration",row.end-row.start if row else None)
            self.m.add(end==start+size)
            if fixed:
                self.m.add(end>self.now)
            if block:
                arc=self.arcs[t.route[i]]
                r=self.r[arc.block]
                if t.train_class not in r.compatible or arc.direction not in r.directions or fixed and fixed!=r.id:
                    raise Unsupported("BLOCK_PERMISSION")
                table=durations(t,r,self.effects[r.id],self.h)
                flags=[]
                for duration,ranges in table.items():
                    valid=None if not row else any(a<=row.start<=b for a,b in ranges)
                    f=self.var("regime",valid,True)
                    flags.append(f)
                    self.m.add_linear_expression_in_domain(start,cp.Domain.from_intervals(ranges)).only_enforce_if(f)
                    value=max(duration,self.now+1-self.entered[t.id]) if fixed else duration
                    self.m.add(size==value).only_enforce_if(f)
                self.m.add_exactly_one(flags)
                self.add(Use(t.id,r.id,start,end,arc.direction,hint=row),size)
            else:
                station=t.stops[i].station
                dwell=self.dwell[station]
                if 0<i<len(t.route):
                    for j in self.spec.values():
                        r=self.r[j.resource]
                        if r.station!=station:
                            continue
                        pair=t.route[i-1:i+1]
                        if t.train_class not in r.compatible or self.arcs[pair[0]].direction not in r.directions:
                            raise Unsupported("JUNCTION_PERMISSION")
                        dwell=max(dwell,j.duration)
                        self.add(Use(t.id,r.id,start,start+j.duration,t.direction,pair,hint=row),j.duration)
                wait=self.var("holding",row.end-row.start-dwell if row else None)
                self.m.add(size==dwell+wait)
                if i==len(t.route):
                    self.m.add(size==max(dwell,self.now+1-self.entered[t.id]) if fixed else size==dwell)
                opts=[]
                for k in sorted(t.compatible_platforms):
                    r=self.r[k]
                    if (r.station!=station or fixed and fixed!=k or i==0 and k!=t.initial_position
                            or t.train_class not in r.compatible or t.direction not in r.directions
                            or (t.length_m or 0)>r.length_m):
                        continue
                    f=self.var("track",row.resource_id==k if row else None,True)
                    opts.append(f)
                    if not r.can_hold:
                        self.m.add(wait==0).only_enforce_if(f)
                    self.add(Use(t.id,k,start,end,t.direction,present=f,hint=row),size)
                self.m.add_exactly_one(opts)
                if i==len(t.route):
                    due=t.stops[i].arrival
                    delay=self.var("delay",max(0,row.start-due) if row else None)
                    self.m.add_max_equality(delay,[0,start-due])
                    self.cost.append(t.priority_weight*delay)
            start=end

    def resource(self,key,rows):
        r=self.r[key]
        slots=self.intervals[key]
        loads=[1]*len(slots)
        effects=[d for d in self.effects[key] if d.kind in
                 ("track_closure","maintenance","capacity_reduction","platform_unavailable")]
        points=sorted({self.now,self.h}|{v for d in effects for v in (d.start,d.end) if self.now<v<self.h})
        for left,right in zip(points,points[1:]):
            cap=min([r.capacity]+[d.capacity or 0 for d in effects if d.start<=left<d.end])
            if cap<r.capacity:
                slots.append(self.m.new_fixed_size_interval_var(left,right-left,"restriction"))
                loads.append(r.capacity-cap)
        if r.capacity==1:
            self.m.add_no_overlap(slots)
        else:
            self.m.add_cumulative(slots,loads,r.capacity)
        if not r.headway and key not in self.spec and not any(k==key for k,_ in self.rules):
            return
        for index,(a,b) in enumerate(combinations(rows,2)):
            if index%500==0:
                self.guard()
            if a.train==b.train or a.historical and b.historical:
                continue
            if key in self.spec:
                spec=self.spec[key]
                if (a.movement,b.movement) not in spec.incompatible and (b.movement,a.movement) not in spec.incompatible:
                    continue
                forward=a.end+spec.clearance
                backward=b.end+spec.clearance
            else:
                def earliest(x,y):
                    rule=self.rules.get((key,(x.direction,y.direction)),self.rules.get((key,None)))
                    gap=rule.seconds if rule else r.headway
                    if not gap:
                        reverse=self.rules.get((key,(y.direction,x.direction)),self.rules.get((key,None)))
                        return x.start+int(bool(reverse.seconds if reverse else r.headway))
                    return (x.start if rule and rule.basis=="entry" else x.end)+gap
                forward,backward=earliest(a,b),earliest(b,a)
            active=[x.present for x in (a,b) if x.present is not None]
            if a.historical:
                self.m.add(b.start>=forward).only_enforce_if(active)
                continue
            choice=self.var("precedence",a.hint.start<=b.hint.start if a.hint and b.hint else None,True)
            self.m.add(b.start>=forward).only_enforce_if([choice,*active])
            self.m.add(a.start>=backward).only_enforce_if([choice.Not(),*active])

    def counts(self):
        proto=self.m.proto
        return dict(variables=len(proto.variables),booleans=sum(list(x.domain)==[0,1] for x in proto.variables),
                    intervals=sum(x.HasField("interval") for x in proto.constraints),constraints=len(proto.constraints))
