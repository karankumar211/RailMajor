def minimum(a, t, r, u):
    if r.kind != "block":
        return a.stations[r.station].min_dwell
    effects = [d for d in a.s.disruptions if d.target == r.id and d.start < u.end and u.start < d.end]
    speed = min([t.max_speed_kmh,r.speed_kmh] + [d.speed_kmh for d in effects if d.speed_kmh])
    percent = max([100] + [d.runtime_percent for d in effects if d.runtime_percent])
    seconds = -(-36*r.length_m // (10*speed))
    if effects:
        a.checked.add("disruption")
    return -(-seconds*percent // 100)


def check(a):
    trains = {t.id:t for t in a.s.trains}
    for u in a.uses:
        r = a.resources[u.resource]
        if u.source=="history" or r.kind=="junction":
            continue
        a.checked.add("timing")
        t = trains[u.train]
        limit = minimum(a,t,r,u)
        duration = u.end-u.start
        if duration < limit:
            a.issue("timing","SHORT_RUN" if r.kind=="block" else "SHORT_DWELL",
                    limit,duration,[u],magnitude=limit-duration)
        if u.start < t.release+t.initial_delay:
            a.issue("timing","EARLY_RELEASE",t.release+t.initial_delay,u.start,[u])
