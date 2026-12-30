from .contracts import Metrics, Arrival


def evaluate(a):
    arrivals, delays, weights, unfinished = [], [], [], []
    completed = deferred = throughput = 0
    holds = []
    for t in a.s.trains:
        c, p = a.plans.get(t.id), a.positions.get(t.id)
        actual = p.times[-1].actual_arrival if p and p.times else None
        proposed = a.arrivals.get(t.id) if actual is None else None
        scheduled = t.stops[-1].arrival
        arrivals.append(Arrival(train=t.id,scheduled=scheduled,actual=actual,proposed=proposed))
        arrival = actual if actual is not None else proposed
        if c:
            deferred += c.status=="DEFERRED"
            holds.extend(max(0,min(a.end,h.end)-max(a.now,h.start)) for h in c.holds)
        done = p and p.lifecycle=="COMPLETED"
        if done or (c and c.status=="COMPLETED" and arrival is not None and arrival<a.end
                    and c.occupations and c.occupations[-1].end<=a.end):
            completed += 1
            throughput += not done
            if arrival is not None:
                delay = max(0,arrival-scheduled)
                delays.append(delay)
                weights.append(delay*t.priority_weight)
        else:
            unfinished.append(t.id)
    metrics = Metrics(arrivals=arrivals,total_delay=sum(delays) if delays else None,
                      weighted_delay=sum(weights) if weights else None,maximum_delay=max(delays,default=None),
                      mean_delay=sum(delays)/len(delays) if delays else None,completed=completed,
                      deferred=deferred,total_holding=sum(holds),maximum_holding=max(holds,default=0),
                      throughput_per_hour=3600*throughput/(a.end-a.now) if a.end>a.now else None,
                      unfinished=unfinished,full_scope=len(delays)==len(a.s.trains) and not a.issues)
    for m in a.plan.objectives:
        a.checked.add("objective")
        value = metrics.model_dump().get(m.name)
        if type(value) not in (int,float) or value!=m.value:
            a.issue("objective","OBJECTIVE_MISMATCH",f"{m.name}={value}",m.value,level="soft")
    return metrics
