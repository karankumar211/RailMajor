"""Entry-time contract. No episode metadata is accepted by the estimator."""
from math import isfinite
from app.services.dispatch.movement import runtime

VERSION = "rail-entry-1"
TARGETS = {"runtime":"target_runtime","delay":"target_delay"}
GROUPS = dict(physical=["length","scheduled","train_speed","track_speed","minimum"],
              disruption=["speed","weather","active","remaining","restriction"],
              congestion=["load","occupancy","available_capacity"],
              history=["delay","holding","previous","last_delay","offset","index"],
              train=["priority","train_class","direction"],policy=["policy"])
FEATURES = sum(GROUPS.values(),[])
CATEGORICAL = ["train_class","direction","restriction","policy"]
OPTIONAL = ["load","holding","previous"]
UNITS = "s-m-kmh"


def check_keys(row):
    if set(row)!=set(FEATURES):
        raise ValueError("FEATURE_ALLOWLIST")


def features(s,t,i,key,at,available,policy,load,occupancy,holding,previous,last_delay,visible=()):
    if at!=available or at<0 or i<0 or i>=len(t.route):
        raise ValueError("OBSERVATION_TIME_OR_POSITION")
    arc = next(a for a in s.arcs if a.id==t.route[i])
    if key!=arc.block or arc.target!=t.stops[i+1].station:
        raise ValueError("ROUTE")
    r = next(r for r in s.resources if r.id==key)
    if r.kind!="block":
        raise ValueError("RESOURCE")
    ds = [d for d in (*s.disruptions,*(d for d in visible if d.start<=at)) if d.target==key]
    active = [d for d in ds if d.start<=at<d.end]
    stop,dest = t.stops[i:i+2]
    row = dict(length=r.length_m,scheduled=dest.arrival-stop.departure,train_speed=t.max_speed_kmh,
       track_speed=r.speed_kmh,minimum=runtime(t,r,at,ds),active=len(active),
       remaining=max([0]+[d.end-at for d in active]),
       speed=min([t.max_speed_kmh,r.speed_kmh]+[d.speed_kmh for d in active if d.speed_kmh]),
       weather=max([100]+[d.runtime_percent for d in active if d.runtime_percent]),
       restriction="+".join(sorted({d.kind for d in active})) or "none",
       load=load,occupancy=occupancy,available_capacity=r.capacity-occupancy,
       delay=max(0,at-stop.departure),holding=holding,previous=previous,last_delay=last_delay,
       offset=at-dest.arrival,index=i,priority=t.priority_weight,train_class=t.train_class,
       direction=arc.direction,policy=policy)
    check_keys(row)
    return row


def observed_history(t,i,times):
    if not i:
        return 0,t.initial_delay
    arrived = times[i].actual_arrival
    departed = times[i-1].actual_departure
    if arrived is None or departed is None:
        raise ValueError("MISSING_HISTORY")
    return (arrived-departed-(t.stops[i].arrival-t.stops[i-1].departure),
            max(0,arrived-t.stops[i].arrival))
