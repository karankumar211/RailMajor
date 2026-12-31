import { duration } from "./presentation.mjs";

// The detector splits findings at changes in demand and restrictions.
// Keep those boundaries even when the same trains continue through them.
export function gantt(c, nominal, findings=[c]) {
  const rows=c.evidence.map(r=>{
    const finish=r.end??r.estimate;
    return {...r,finish,exitType:r.end!=null?r.source:finish!=null?"estimated":"unknown",
      elapsed:finish==null?"Unknown":duration(finish-r.start)};
  });
  const from=Math.min(c.start,...rows.map(r=>r.start));
  const span=Math.max(1,Math.max(c.end,...rows.map(r=>r.finish??r.start))-from);
  const position=t=>100*(t-from)/span+"%";
  const interval=(start,end)=>({left:position(start),width:100*(end-start)/span+"%"});
  const band=c.capacity_excess>0 && c.value>c.required;
  const bands=[];
  for (const f of findings) {
    if (f.resource!==c.resource || !(f.capacity_excess>0) || f.end<=from || f.start>=from+span) continue;
    const selected=f.conflict_id===c.conflict_id;
    // Only shade adjacent overloads if the visible visits alone exceed capacity.
    const visible=f.evidence.filter(u=>rows.some(r=>r.train===u.train && r.start===u.start && r.position===u.position));
    if (!selected && visible.reduce((n,u)=>n+u.demand,0)<=f.required) continue;
    bands.push({start:Math.max(from,f.start),end:Math.min(from+span,f.end),severity:f.severity,selected});
  }
  const unknown=rows.some(r=>r.finish==null);
  let peak=band?c.value:null;
  if (!band && !unknown && rows.length) {
    // Separation findings use seconds for value and required, not units.
    for (const {start} of rows) {
      const active=new Map();
      for (const r of rows) if(r.start<=start && start<r.finish)
        active.set(r.train, Math.max(active.get(r.train)??0,r.demand));
      peak=Math.max(peak,Array.from(active.values()).reduce((a,b)=>a+b,0));
    }
  }
  return {rows,from,span,position,interval,band,bands,unknown,peak,capacity:band?c.required:nominal};
}
