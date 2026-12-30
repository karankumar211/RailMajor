from .contracts import Evidence


def junctions(a,t,i,stop,extra):
    if not 0 < i < len(t.route):
        return
    pair = (t.route[i-1],t.route[i])
    for r in a.resources.values():
        if r.kind!="junction" or r.station!=t.stops[i].station:
            continue
        a.checked.add("junction")
        spec = a.specs.get(r.id)
        if t.train_class not in r.compatible or a.arcs[pair[0]].direction not in r.directions:
            a.issue("compatibility","JUNCTION_PERMISSION",pair,t.train_class,[stop],resource=r.id)
        if not spec or pair not in spec.movements:
            matched = next((x for x in extra if x.resource_id==r.id and x.start==stop.start),None)
            if matched:
                extra.remove(matched)
                a.uses.append(Evidence(train=t.id,resource=r.id,start=matched.start,end=matched.end,
                                       direction=t.direction,movement=pair))
            a.issue("junction","MISSING_MOVEMENT",pair,"unmapped",[stop],resource=r.id,level="missing")
            continue
        if spec.clearance is None:
            a.issue("junction","MISSING_CLEARANCE","seconds","unknown",[stop],resource=r.id,level="missing")
        row = next((x for x in extra if x.resource_id==r.id and x.start==stop.start),None)
        if row is None:
            a.issue("junction","MISSING_JUNCTION_USE",r.id,"absent",[stop],resource=r.id)
            continue
        extra.remove(row)
        use = Evidence(train=t.id,resource=r.id,start=row.start,end=row.end,direction=t.direction,movement=pair)
        a.uses.append(use)
        if row.end-row.start != spec.duration or row.end>stop.end:
            a.issue("junction","JUNCTION_DURATION",spec.duration,row.end-row.start,[use])


def holds(a,t,p,c,rows):
    if not c.holds and p.holding_since is None and c.status!="HELD":
        return
    a.checked.add("holding")
    end = -1
    for h in sorted(c.holds,key=lambda x:x.start):
        matches = [u for u in rows if u.resource==h.resource_id and u.start<=h.start<h.end<=u.end]
        if (not matches or not a.resources[h.resource_id].can_hold
                or a.resources[h.resource_id].kind not in ("platform","loop") or h.start<end or h.start>=a.end
                or (h.start<a.now and h.start!=p.holding_since)):
            a.issue("holding","INVALID_HOLD","permitted backed hold",h.resource_id,matches,t.id,h.resource_id)
        end = h.end
    if p.holding_since is not None and not any(
            h.start==p.holding_since and h.resource_id==p.resource_id and h.end>a.now for h in c.holds):
        a.issue("holding","UNKNOWN_RELEASE","explicit continuing hold","absent",train=t.id,level="missing")
    if c.status=="HELD" and not any(h.start<a.end<=h.end for h in c.holds):
        a.issue("holding","MISSING_HOLD","hold through horizon","absent",train=t.id)


def train(a,t,p,c):
    key = t.id
    if p.lifecycle=="COMPLETED":
        a.checked.add("occupation")
        if c.status!="ALREADY_COMPLETED" or c.occupations or c.holds or c.boundary or c.planned_stops or c.selected_route:
            a.issue("occupation","COMPLETED_REWRITE","terminal state",c.status,train=key)
        return
    if c.status=="ALREADY_COMPLETED":
        a.issue("occupation","FALSE_COMPLETION",p.lifecycle,c.status,train=key)
    if p.resource_id:
        a.checked.add("occupation")
    if c.status=="DEFERRED" and not c.occupations:
        if p.lifecycle!="NOT_RELEASED" or t.release+t.initial_delay<a.end or c.holds or c.planned_stops:
            a.issue("horizon","DISAPPEARANCE","unreleased through horizon",p.lifecycle,train=key)
        if c.selected_route!=t.route:
            a.issue("route","ROUTE_MISMATCH",t.route,c.selected_route,train=key)
        if c.boundary and (c.boundary.resource_id is not None or c.boundary.stop_index):
            a.issue("horizon","BOUNDARY_MISMATCH","pending origin",c.boundary,train=key)
        if not c.boundary:
            a.issue("horizon","MISSING_BOUNDARY","pending origin","unknown",train=key,level="missing")
        return
    a.checked.update(("route","compatibility"))
    if c.selected_route!=t.route:
        a.issue("route","ROUTE_MISMATCH",t.route,c.selected_route,train=key)
    index = p.stop_index*2 + int(p.lifecycle=="RUNNING")
    extra, rows, stops = [], [], []
    for x in c.occupations:
        r = a.resources.get(x.resource_id)
        if not r:
            a.issue("route","UNKNOWN_RESOURCE","canonical resource",x.resource_id,train=key,resource=x.resource_id)
            continue
        if r.kind=="junction":
            extra.append(x)
            continue
        i, block = divmod(index,2)
        arc = a.arcs[t.route[i]] if block and i<len(t.route) else None
        direction = arc.direction if arc else t.direction
        current = not rows and bool(p.resource_id)
        u = Evidence(train=key,resource=r.id,start=x.start,end=x.end,direction=direction,
                     source="current" if current else "candidate")
        if current:
            if (r.id,x.start)!=a.current.get(key) or x.end<=a.now:
                a.issue("occupation","CURRENT_REWRITE",a.current.get(key),(r.id,x.start),[u])
        elif x.start<a.now:
            a.issue("occupation","PAST_REWRITE",a.now,x.start,[u])
        if rows and rows[-1].end!=u.start:
            a.issue("route","OVERLAP" if rows[-1].end>u.start else "TELEPORT",
                    rows[-1].end,u.start,[rows[-1],u])
        if x.start>=a.end:
            a.issue("horizon","OUTSIDE_WINDOW",a.end,x.start,[u])
        if direction not in r.directions or t.train_class not in r.compatible:
            a.issue("compatibility","PERMISSION", (t.train_class,direction),r.id,[u])
        if block:
            if not arc or arc.block!=r.id:
                a.issue("route","WRONG_BLOCK",arc.block if arc else "end",r.id,[u])
        elif (i>=len(t.stops) or r.kind not in ("platform","loop") or
              r.station!=t.stops[i].station or (i==0 and r.id!=t.initial_position)):
            a.issue("route","WRONG_STOP",i,r.id,[u])
        else:
            if r.id not in t.compatible_platforms:
                a.issue("compatibility","PLATFORM_PERMISSION",t.compatible_platforms,r.id,[u])
            if t.length_m is None and a.policy.require_length:
                a.issue("compatibility","UNKNOWN_LENGTH","train length","missing",[u],level="missing")
            elif t.length_m and t.length_m>r.length_m:
                a.issue("compatibility","TOO_LONG",r.length_m,t.length_m,[u])
            stops.append((r.station,r.id,x.start,x.end))
            if i==len(t.route):
                a.arrivals[key] = x.start
        rows.append(u)
        a.uses.append(u)
        index += 1
    for n,u in enumerate(rows):
        slot = index-len(rows)+n
        if slot%2==0 and slot//2<len(t.stops):
            junctions(a,t,slot//2,u,extra)
    for x in extra:
        a.issue("junction","EXTRA_MOVEMENT","matched arrival",x.resource_id,train=key,resource=x.resource_id)
    supplied = [(x.station,x.platform,x.arrival,x.departure) for x in c.planned_stops]
    if supplied!=stops:
        a.issue("timing","STOP_MISMATCH",stops,supplied,train=key)
    holds(a,t,p,c,rows)
    if not rows:
        a.issue("occupation" if p.resource_id else "completeness","NO_OCCUPATION","remaining demand","empty",train=key)
        return
    last = rows[-1]
    if c.status=="COMPLETED":
        if index!=2*len(t.route)+1 or key not in a.arrivals:
            a.issue("completeness","INCOMPLETE_ROUTE",len(t.route),index//2,[last])
        if last.end>a.end or c.boundary:
            a.issue("horizon","COMPLETION_OUTSIDE",a.end,last.end,[last])
    else:
        if last.end<a.end or (last.end==a.end and c.status=="IN_PROGRESS"):
            a.issue("horizon","EARLY_TERMINATION","continuation",last.end,[last])
        if c.status=="DEFERRED" and not any(h.end>=a.end and h.start<a.end for h in c.holds):
            a.issue("holding","UNBACKED_DEFERRAL","holding state","absent",[last])
        if not c.boundary:
            a.issue("horizon","MISSING_BOUNDARY","continuing resource","absent",[last],level="missing")
        elif (c.boundary.resource_id,c.boundary.stop_index)!=(last.resource,(index-1)//2):
            a.issue("horizon","BOUNDARY_MISMATCH",(last.resource,(index-1)//2),c.boundary,[last])


def check(a):
    for t in a.s.trains:
        if t.id in a.plans and t.id in a.positions:
            train(a,t,a.positions[t.id],a.plans[t.id])
