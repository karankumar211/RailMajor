from collections import defaultdict
from app.domain.dispatch_plan import DispatchPlan,TrainPlan,Occupation
from app.domain.trains import Stop
from app.services.validation.contracts import digest


def extract(model,solver):
    plans=[]
    for t in model.s.trains:
        pos=model.positions[t.id]
        terminal=pos.lifecycle=="COMPLETED"
        rows,stops,holds=[],[],[]
        for u in model.rows[t.id]:
            if u.present is not None and not solver.value(u.present):
                continue
            start,end=solver.value(u.start),solver.value(u.end)
            rows.append(Occupation(resource_id=u.key,start=start,end=end))
            r=model.r[u.key]
            if r.kind in ("platform","loop"):
                stops.append(Stop(station=r.station,platform=u.key,arrival=start,departure=end))
                at=max(model.now, start+model.dwell[r.station])
                if len(stops)==1 and pos.holding_since is not None:
                    at=pos.holding_since
                if at<end and r.can_hold:
                    holds.append(Occupation(resource_id=u.key,start=at,end=end))
        rows.sort(key=lambda x:(x.start,model.r[x.resource_id].kind=="junction",x.resource_id))
        plans.append(TrainPlan(train_id=t.id,status="ALREADY_COMPLETED" if terminal else "COMPLETED",
                               selected_route=() if terminal else t.route,occupations=rows,
                               planned_stops=stops,holds=holds))
    return DispatchPlan(scenario_id=model.state.scenario_id,state_version=model.state.state_version,
                        snapshot_fingerprint=model.state.snapshot_fingerprint,fingerprint=model.s.fingerprint,
                        horizon=model.h,algorithm="CP-SAT",configuration_fingerprint=digest(model.cfg.model_dump()),
                        policy_fingerprint=digest(model.policy.model_dump()),generation_status="CANDIDATE",trains=plans)


def evidence(s,state,plan,report,baseline):
    history={t.train_id:t for t in baseline.trains} if baseline else {}
    trains={t.id:t for t in s.trains}
    classes=defaultdict(lambda:dict(delays=[],waiting=[]))
    occupancy=defaultdict(list)
    changes=[]
    for arrival in report.metrics.arrivals:
        end=arrival.actual if arrival.actual is not None else arrival.proposed
        if end is not None:
            classes[trains[arrival.train].train_class]["delays"].append(max(0,end-arrival.scheduled))
    for t in plan.trains:
        old=history.get(t.train_id)
        classes[trains[t.train_id].train_class]["waiting"].append(sum(max(0,x.end-max(x.start,state.simulation_time)) for x in t.holds))
        for u in t.occupations:
            occupancy[u.resource_id].append((u.start,u.end,t.train_id))
        for i,stop in enumerate(t.planned_stops):
            prior=old.planned_stops[i] if old and i<len(old.planned_stops) else None
            if prior!=stop:
                changes.append(dict(train=t.train_id,station=stop.station,track=stop.platform,
                                    departure=stop.departure,previous=prior))
    order=[]
    utilization={}
    for r in s.resources:
        rows=sorted(occupancy[r.id])
        utilization[r.id]=sum(max(0,end-max(start,state.simulation_time)) for start,end,_ in rows)/(
            r.capacity*(plan.horizon-state.simulation_time))
        if r.capacity==1:
            for a,b in zip(rows,rows[1:]):
                order.append(dict(resource=r.id,first=a[2],second=b[2],release=a[1],entry=b[0],gap=b[0]-a[1]))
    return dict(changes=changes,precedence=order,utilization=utilization,
                holds={t.train_id:t.holds for t in plan.trains if t.holds},
                by_class={k:{name:sum(values)/len(values) if values else None for name,values in data.items()}
                          for k,data in classes.items()})
