from collections import defaultdict
from statistics import mean
import numpy as np


def metrics(s,state,initial,uses,holds):
    start,end = initial.simulation_time,state.simulation_time
    counts = defaultdict(int)
    held = defaultdict(int)
    for u in uses:
        counts[u["key"]] += max(0,u["end"]-max(u["start"],start))
    for tid,a,b in holds:
        held[tid] += max(0,b-max(a,start))
    journeys = []
    for t,p in zip(s.trains,state.positions,strict=True):
        actual = p.times[-1].actual_arrival
        due = t.stops[-1].arrival
        journeys.append(dict(train=t.id,train_class=t.train_class,priority=t.priority_weight,
            scheduled=due,actual=actual,delay=None if actual is None else max(0,actual-due),
            complete=p.lifecycle=="COMPLETED",holding=held[t.id],resource=p.resource_id,
            trajectory=[None if x.actual_arrival is None else max(0,x.actual_arrival-x.scheduled_arrival)
                        for x in p.times]))
    done = sum(x["complete"] for x in journeys)
    ds = [x["delay"] for x in journeys if x["delay"] is not None]
    dt = end-start
    completed_before = sum(p.lifecycle=="COMPLETED" for p in initial.positions)
    return dict(completed=done,unfinished=[x["train"] for x in journeys if not x["complete"]],
        weighted=sum(x["delay"]*x["priority"] for x in journeys) if done==len(journeys) else None,
        total=sum(ds) if done==len(journeys) else None,observed=len(ds),
        mean=mean(ds) if ds else None,maximum=max(ds,default=None),
        quantiles=np.percentile(ds,[50,90,95]).tolist() if ds else [],
        holding=sum(held.values()),max_holding=max(held.values(),default=0),
        throughput=3600*(done-completed_before)/dt if dt else None,
        utilization={r.id:counts[r.id]/(dt*r.capacity) if dt else None for r in s.resources},
        occupation={k:sum(counts[r.id] for r in s.resources if r.kind==k)
                    for k in ("block","junction","platform","loop")},journeys=journeys)
