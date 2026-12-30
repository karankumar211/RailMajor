"""Private synthetic work intervals. All times in integer seconds, half-open."""
from collections import defaultdict
from typing import Literal
from pydantic import Field,model_validator
from ortools.sat.python import cp_model as cp
from app.domain.infrastructure import Contract,ID,Seconds,Positive
from app.domain.scenario import Scenario
from app.domain.disruptions import Disruption
from app.services.twin.reducer import replay
from app.services.validation.contracts import digest
from hybrid.engine import check

VERSION="maintenance-1"
BLOCKING={"track_closure","maintenance","platform_unavailable","capacity_reduction"}

class Request(Contract):
    id:ID
    resource:ID
    earliest:Seconds
    latest:Positive
    duration:Positive
    priority:int=Field(strict=True,ge=1,le=100)
    mode:Literal["closure","reduced"]="closure"
    capacity:Positive|None=None
    fixed_start:Seconds|None=None

    @model_validator(mode="after")
    def consistent(self):
        if self.latest-self.earliest<self.duration:raise ValueError("INSUFFICIENT_WINDOW")
        if (self.mode=="reduced")!=(self.capacity is not None):raise ValueError("CAPACITY_MODE")
        if self.fixed_start is not None and not self.earliest<=self.fixed_start<=self.latest-self.duration:
            raise ValueError("FIXED_OUTSIDE_WINDOW")
        return self

class Program(Contract):
    version:Literal["maintenance-1"]=VERSION
    requests:tuple[Request,...]=Field(min_length=1,max_length=8)

    @model_validator(mode="after")
    def distinct(self):
        if len({r.id for r in self.requests})!=len(self.requests):raise ValueError("DUPLICATE_REQUEST")
        return self

def prepare(args,program):
    s,st,h,p=args
    check(args)
    if p.continued!="prohibit":raise ValueError("UNSUPPORTED_CONTINUATION")
    program=Program.model_validate(program.model_dump())
    resources={r.id:r for r in s.resources}
    for r in program.requests:
        if r.resource not in resources:raise ValueError("UNKNOWN_RESOURCE")
        if r.latest>s.config.horizon:raise ValueError("OUTSIDE_HORIZON")
        if r.capacity and r.capacity>=resources[r.resource].capacity:raise ValueError("NO_REDUCTION")
    return tuple(sorted(program.requests,key=lambda r:(-r.priority,r.id)))

def bounds(args,r):
    st=args[1]
    occupied=next(v.count for v in st.resources if v.resource_id==r.resource)
    lo=max(r.earliest,st.simulation_time+int(occupied>(r.capacity or 0)))
    return lo,r.latest-r.duration

def commitments(s,r):
    return [(d.start,d.end) for d in s.disruptions if d.kind in BLOCKING and d.target==r.resource]

def place(args,requests,method,reference=None,*,budget=.5):
    m=cp.CpModel()
    groups=defaultdict(list)
    variables=[]
    costs=[]
    for j,r in enumerate(requests):
        lo,hi=bounds(args,r)
        if lo>hi:return None,"INFEASIBLE"
        x=m.new_int_var(lo,hi,f"start_{j}")
        variables.append(x)
        groups[r.resource].append(m.new_fixed_size_interval_var(x,r.duration,r.id))
        for a,b in commitments(args[0],r):
            side=m.new_bool_var("after")
            m.add(x>=b).only_enforce_if(side)
            m.add(x+r.duration<=a).only_enforce_if(side.Not())
        if r.fixed_start is not None:m.add(x==r.fixed_start)
        elif method=="fixed":m.add(x==r.earliest+(r.latest-r.duration-r.earliest)//2)
        elif method=="low":
            if reference is None:return None,"REFERENCE_UNAVAILABLE"
            uses=[o for t in reference.trains for o in t.occupations if o.resource_id==r.resource]
            points={lo,hi,*(lo+i*(hi-lo)//12 for i in range(13))}
            points.update(v for u in uses for v in (u.end,u.start-r.duration) if lo<=v<=hi)
            table=[(a,sum(max(0,min(a+r.duration,u.end)-max(a,u.start)) for u in uses))
                   for a in sorted(points)]
            load=m.new_int_var(0,max(v for _,v in table),"load")
            m.add_allowed_assignments([x,load],table)
            costs.append(load)
        elif method in ("early","late","third","two_thirds"):
            target={"early":lo,"late":hi,"third":lo+(hi-lo)//3,"two_thirds":hi-(hi-lo)//3}[method]
            dist=m.new_int_var(0,hi-lo,"distance")
            m.add_abs_equality(dist,x-target)
            costs.append(dist*r.priority)
        else:raise ValueError("UNKNOWN_METHOD")
    for rows in groups.values():m.add_no_overlap(rows)
    if costs:m.minimize(sum(costs))
    solver=cp.CpSolver()
    solver.parameters.num_search_workers=1
    solver.parameters.random_seed=42
    solver.parameters.max_time_in_seconds=budget
    status=solver.solve(m)
    return (tuple(solver.value(x) for x in variables) if status in (cp.OPTIMAL,cp.FEASIBLE) else None,
            solver.status_name(status))

def branch(args,requests,starts):
    s,st,h,p=args
    rows=[]
    for r,a in zip(requests,starts,strict=True):
        lo,hi=bounds(args,r)
        if type(a)!=int or not lo<=a<=hi or (r.fixed_start is not None and a!=r.fixed_start):
            raise ValueError("UNAUTHORIZED_WINDOW")
        b=a+r.duration
        busy=commitments(s,r)+[(d.start,d.end) for d in rows if d.target==r.resource]
        if any(a<end and start<b for start,end in busy):raise ValueError("CONFLICTING_WORK")
        rows.append(Disruption(id="mw-"+digest(r.model_dump())[:24],target=r.resource,start=a,end=b,
            kind="maintenance" if r.mode=="closure" else "capacity_reduction",capacity=r.capacity))
    derived=Scenario.model_validate(dict(s.model_dump(),disruptions=(*s.disruptions,*rows)))
    return (derived,replay(derived,h),h,p),rows
