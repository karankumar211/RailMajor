"""Atomic request, block, landing and junction reservations on Phase 6 Calendar."""
from dataclasses import replace
from app.services.dispatch.calendar import Slot, Blocked
from app.services.dispatch.movement import stop_bundle, runtime, advance
from .contracts import noise
from .monitor import minimum


def reserve(e,c,now,cfg):
    if not cfg.stochastic:
        return advance(e,c,now)
    cal,t,i = e.cal,c.train,c.index

    def landing(at,n,key):
        rows = stop_bundle(e,t,n,at,key)
        rows[0] = replace(rows[0],end=rows[0].end+noise(cfg,t.id,n,"dwell"))
        return rows

    if not c.rows:
        rows = landing(now,0,t.initial_position)
        why = cal.reserve(rows)
        return ([why] if why else []),rows,()
    prior = c.current
    if not c.running and now>prior.end and not cal.resources[prior.resource].can_hold:
        return [Blocked("NO_HOLD",prior.resource)],[],()
    arc = e.arcs[t.route[i]]
    r = cal.resources[arc.block]
    start = prior.start if c.running else now
    extra = noise(cfg,t.id,i,"run")
    effects = cal.effects[r.id]
    end = max(now+1,start+runtime(t,r,start,effects)+extra)
    while start+minimum(t,r,start,end,effects)+extra>end:
        end = start+minimum(t,r,start,end,effects)+extra
    block = Slot(t.id,r.id,start,end,arc.direction)
    prefix = [block] if c.running else [replace(prior,end=now,locked=False),block]
    failed = []
    for key in e.options[t.id,t.stops[i+1].station]:
        rows = prefix+landing(end,i+1,key)
        if not cal.resources[key].can_hold and i+1<len(t.route):
            nxt = e.arcs[t.route[i+1]]
            at = rows[len(prefix)].end
            size = runtime(t,cal.resources[nxt.block],at,cal.effects[nxt.block])
            why = cal.reserve([Slot(t.id,nxt.block,at,at+size,nxt.direction)],commit=False)
            if why:
                failed.append(why)
                continue
        why = cal.reserve(rows,remove=(prior,))
        if not why:
            return [],rows,tuple(failed)
        if why.until and why.resource in {u.resource for u in rows[len(prefix):]}:
            why = replace(why,until=why.until-(end-start))
        failed.append(why)
    return failed or [Blocked("NO_LANDING",arc.block)],[],()


def cancel_unused(cal,tid,now):
    removed = []
    for key,rows in list(cal.rows.items()):
        unused = [x for x in rows if x.train==tid and x.start>now]
        removed.extend(unused)
        cal.rows[key] = [x for x in rows if x not in unused]
    return removed
