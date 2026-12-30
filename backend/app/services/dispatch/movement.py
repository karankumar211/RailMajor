from dataclasses import replace
from .calendar import Slot, Blocked


def runtime(t,r,start,effects):
    speed=min(t.max_speed_kmh,r.speed_kmh)
    seconds=(18*r.length_m+5*speed-1)//(5*speed)
    while True:
        limit,percent=speed,100
        for d in effects:
            if d.start<start+seconds and start<d.end:
                limit=min(limit,d.speed_kmh or speed)
                percent=max(percent,d.runtime_percent or 100)
        base=(18*r.length_m+5*limit-1)//(5*limit)
        revised=(base*percent+99)//100
        if revised==seconds:
            return seconds
        seconds=revised


def compatible(t,r,direction):
    return (direction in r.directions and t.train_class in r.compatible and
            (r.kind not in ("platform","loop") or
             (r.id in t.compatible_platforms and (t.length_m or 0)<=r.length_m)))


def stop_bundle(engine,t,i,at,platform,minimum=0):
    station=t.stops[i].station
    duration=max(1,engine.dwell[station],minimum)
    nested=[]
    if 0<i<len(t.route):
        movement=(t.route[i-1],t.route[i])
        for j in engine.junctions.get(station,()):
            duration=max(duration,j.duration)
            nested.append(Slot(t.id,j.resource,at,at+j.duration,t.direction,movement))
    return [Slot(t.id,platform,at,at+duration,t.direction,locked=i<len(t.route)),*nested]


def advance(engine,c,now):
    """Try one atomic departure, traversal and landing. Return reasons on rejection."""
    t,i=c.train,c.index
    cal=engine.cal
    if not c.rows:
        bundle=stop_bundle(engine,t,0,now,t.initial_position)
        why=cal.reserve(bundle)
        return ([why] if why else []),bundle,()
    prior=c.current
    running=c.running
    a=engine.arcs[t.route[i]]
    track=cal.resources[a.block]
    depart=prior.start if running else now
    if not running and now>prior.end and not cal.resources[prior.resource].can_hold:
        return [Blocked("NO_HOLD",prior.resource)],[],()
    arrival=depart+runtime(t,track,depart,cal.effects[a.block])
    if running:
        arrival=max(arrival,engine.start+1)
    if arrival==engine.end:
        # Preserve the occupied side of an exact handover at the assessment edge.
        if not running:
            return [Blocked("HORIZON_HANDOVER",track.id,engine.end)],[],()
        arrival+=1
    block=Slot(t.id,a.block,depart,arrival,a.direction)
    prefix=[block] if running else [replace(prior,end=now,locked=False),block]
    if not running:
        why=cal.reserve(prefix,remove=(prior,),commit=False)
        if why:
            return [why],[],()
    failures=[]
    station=t.stops[i+1].station
    for key in engine.options[t.id,station]:
        landing=stop_bundle(engine,t,i+1,arrival,key)
        bundle=prefix+landing
        # A bounded second-level check rules out a non-holding landing trapped by its exit.
        if engine.limits.depth==2 and landing[0].locked and not cal.resources[key].can_hold:
            onward=engine.arcs[t.route[i+1]]
            r=cal.resources[onward.block]
            start=landing[0].end
            preview=Slot(t.id,r.id,start,start+runtime(t,r,start,cal.effects[r.id]),onward.direction)
            why=cal.reserve([preview],commit=False)
            if why:
                failures.append(why)
                continue
        why=cal.reserve(bundle,remove=(prior,))
        if why:
            if why.until and why.resource in {u.resource for u in landing} and not running:
                why=replace(why,until=why.until-(arrival-depart))
            failures.append(why)
        else:
            return [],bundle,tuple(failures)
    return failures or [Blocked("NO_DOWNSTREAM",station)],[],()
