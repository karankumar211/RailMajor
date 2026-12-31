export const familyNames = {
  normal: "Normal operations", single: "Single disruption",
  compound: "Multiple disruptions", congestion: "Heavy traffic",
  opposing: "Opposing train movements", maintenance: "Scheduled maintenance",
};
export const scenarioTitle = s => s?.rolling ? "Trains already in motion" : familyNames[s?.family] ?? s?.family;

export function duration(seconds, weighted = false) {
  if (!Number.isFinite(seconds)) return "Unavailable";
  const hours = Math.abs(seconds) >= 3600;
  const value = seconds / (hours ? 3600 : 60);
  const unit = weighted ? (hours ? "priority-hours" : "priority-minutes") : (hours ? "h" : "min");
  return value.toLocaleString("en-US", {maximumFractionDigits: 2}) + " " + unit;
}

export function comparison(cost, saving) {
  if (![cost,saving].every(Number.isFinite) || cost + saving <= 0) return null;
  return 100 * saving / (cost + saving);
}

export function occupancy(evidence) {
  const rows = evidence.map(u => ({ ...u, finish: u.end ?? u.estimate }));
  const times = [...new Set(rows.flatMap(r => [r.start,r.finish]).filter(Number.isFinite))].sort((a,b) => a-b);
  const overlaps = [];
  for (let i=1; i<times.length; i++) {
    const start = times[i-1], end = times[i];
    const active = rows.filter(r => r.start <= start && r.finish >= end);
    if (new Set(active.map(r => r.train)).size < 2) continue;
    const last = overlaps.at(-1);
    if (last?.end === start) last.end = end;
    else overlaps.push({start,end});
  }
  return { rows, overlaps, unknown: rows.some(r => r.finish == null),
    start: times[0], end: times.at(-1) };
}

export function historyWindow(head, page, size = 6) {
  const end = Math.max(0, head - page * size);
  const after = Math.max(0, end - size);
  return { after, limit: end - after };
}

export function futureStops(train, now) {
  return train.planned_stops.flatMap((stop, i) => {
    const visit = train.occupations.findIndex(o => o.resource_id === stop.platform &&
      o.start === stop.arrival && o.end === stop.departure);
    return visit >= 0 && stop.arrival > now ? [{...stop, i, visit}] : [];
  });
}

export function platforms(s, id, stop) {
  const train = s.trains.find(t => t.id === id);
  return s.resources.filter(r => r.station === stop.station &&
    ["platform","loop"].includes(r.kind) && train.compatible_platforms.includes(r.id) &&
    r.compatible.includes(train.train_class) && r.directions.includes(train.direction) &&
    (!train.length_m || r.length_m >= train.length_m));
}

// Edit one matched future visit. Keep the authoritative prefix and all plan metadata.
export function amend(plan, trainId, stop, platform, extra) {
  if (!Number.isSafeInteger(extra) || extra < 0) throw Error("Enter whole non-negative seconds.");
  const copy = structuredClone(plan);
  const train = copy.trains.find(t => t.train_id === trainId);
  const visit = train.occupations[stop.visit];
  if (visit.start !== stop.arrival || visit.end !== stop.departure || visit.resource_id !== stop.platform)
    throw Error("The selected visit changed. Please select it again.");
  const shift = o => { o.start += extra; o.end += extra; };
  visit.resource_id = platform;
  visit.end += extra;
  train.occupations.slice(stop.visit+1).forEach(shift);
  const edited = train.planned_stops[stop.i];
  edited.platform = platform;
  edited.departure += extra;
  for (const later of train.planned_stops.slice(stop.i+1)) {
    later.arrival += extra;
    later.departure += extra;
  }
  let ending;
  for (const h of train.holds) {
    if (h.start >= stop.departure) shift(h);
    else if (h.resource_id === stop.platform && h.start >= stop.arrival && h.end <= stop.departure) {
      h.resource_id = platform;
      if (h.end === stop.departure) ending = h;
    }
  }
  if (extra && ending) ending.end += extra;
  else if (extra) {
    train.holds.push({resource_id:platform, start:stop.departure, end:visit.end});
    train.holds.sort((a,b) => a.start-b.start);
  }
  return copy;
}

export function replayLocations(positions, events) {
  const locations = new Map(positions.map(p => [p.train_id, p.resource_id]));
  for (const {kind,payload} of events) {
    if (!payload?.train_id) continue;
    if (kind === "complete") locations.delete(payload.train_id);
    else if (["enter","arrive","release","exit","depart"].includes(kind))
      locations.set(payload.train_id, ["exit","depart"].includes(kind) ? null : payload.resource_id);
  }
  return [...locations].filter(([,resource]) => resource);
}

// Compare the last recorded event at each simulated second, avoiding transient
// intermediate counts while multiple movements share the same timestamp.
export function busiestMoment(positions, events, arcs) {
  const blocks = new Set(arcs.map(a=>a.block));
  let best = {count:0, step:0};
  let current = positions;
  events.forEach((event,i)=>{
    const locations = replayLocations(current,[event]);
    current = locations.map(([train_id,resource_id])=>({train_id,resource_id}));
    if (events[i+1]?.time === event.time) return;
    const count = new Set(locations.map(([,id])=>id).filter(id=>blocks.has(id))).size;
    if (count>best.count) best={count,step:i};
  });
  return best;
}
