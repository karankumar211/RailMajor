"""Pure snapshot projection. Relations 0..5 demand, reverse, occupancy, competition, opposing, headway."""
from collections import defaultdict
from itertools import combinations
from app.services.dispatch.policies import rank, Limits, POLICIES
from app.services.optimization.service import digest
from app.services.twin.reducer import replay

SCHEMA="precedence-1"
def build(s,state,history,policy,horizon=86400,*,simulation=False):
    from simulation.replay import replay as sim_replay
    if state!=(sim_replay if simulation else replay)(s,history) or s.fingerprint!=state.fingerprint or horizon<=0:
        raise ValueError("invalid evidence")
    now=state.simulation_time
    trains=sorted(s.trains,key=lambda t:t.id)
    resources=sorted(s.resources,key=lambda r:r.id)
    ix={r.id:i+len(trains) for i,r in enumerate(resources)}
    arcs={a.id:a.block for a in s.arcs}
    pos={p.train_id:p for p in state.positions}
    live={r.resource_id:r for r in state.resources}
    x,edges,pairs,excluded=[],[],[],[]
    demand=defaultdict(list)
    for i,t in enumerate(trains):
        p=pos[t.id]
        k=p.stop_index
        wait=now-p.holding_since if p.holding_since is not None else 0
        if p.resource_id:
            edges.append([i,ix[p.resource_id],2])
        for j in range(k,len(t.route)):
            if p.lifecycle=="RUNNING" and j==k:
                continue
            start=max(now,t.release,t.stops[j].departure+p.delay)
            end=max(start+1,t.stops[j+1].arrival+p.delay)
            if start>=now+horizon:
                continue
            r=arcs[t.route[j]]
            demand[r].append((i,j,start,end))
            edges.extend([[i,ix[r],0],[ix[r],i,1]])
        x.append([1,t.priority_weight,p.delay,now-t.release,wait,len(t.route)-k,
                  t.stops[-1].arrival-now,k,int(t.direction=="UP"),t.max_speed_kmh,
                  t.length_m or 0,int(t.length_m is not None),int(p.lifecycle=="RUNNING"),
                  int(p.holding_since is not None),0,0,0,0,
                  *[int(t.train_class==c) for c in ("Rajdhani","Express","Passenger","Freight")]])
    for r in resources:
        l=live[r.id]
        x.append([0,0,0,0,0,0,0,0,0,l.speed_kmh,r.length_m,1,0,0,
                  r.capacity,l.effective_capacity,l.count,len(demand[r.id]),
                  *[int(r.kind==c) for c in ("block","loop","junction","platform")]])
        for u,v in combinations(demand[r.id],2):
            i,j,a,b=u
            h,k,c,d=v
            if i==h:
                continue
            overlap=min(b,d)-max(a,c)
            if overlap<=0 and abs(a-c)>=r.headway:
                continue
            key=[i,h,ix[r.id],j,k]
            reason=("irrevocable" if l.count else "unsupported" if l.effective_capacity==0
                    else "compatible" if r.capacity!=1 else None)
            if reason:
                excluded.append([key,reason])
                continue
            opp=int(trains[i].direction!=trains[h].direction)
            for typ in [3]+([4] if opp else [])+([5] if abs(a-c)<r.headway else []):
                edges.extend([[i,h,typ],[h,i,typ]])
            def order(n,m,z):
                t=trains[n]
                return rank(z,t,m,t.release,now,pos[t.id].delay,Limits())
            votes=[int(order(i,j,z)<order(h,k,z)) for z in POLICIES]
            pairs.append(dict(key=key,features=[a-now,c-now,b-a,d-c,overlap,opp,r.headway],
                              votes=votes))
    return dict(schema=SCHEMA,features_version=1,scenario=s.fingerprint,state=state.snapshot_fingerprint,
                version=state.state_version,time=now,horizon=horizon,policy=digest(policy.model_dump()),
                trains=[t.id for t in trains],resources=[r.id for r in resources],x=x,edges=sorted(edges),
                pairs=pairs,excluded=excluded,eta_available=False,eta_fallback=False,
                assumption="projected exclusive blocks only, current delay held constant")



