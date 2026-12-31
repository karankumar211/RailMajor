import { useState, useRef } from "react";
import { method } from "./names.mjs";
import { clock, num, label, details, useNames, tag } from "./shared";
import { duration, comparison } from "./presentation.mjs";
import { Card, Table } from "./panels";
import Editor from "./Editor";

function solver(o) {
  if (["EDD","STATIC","AGING","FCFS","DELAY"].includes(o.source)) return "Rule-based schedule";
  if (o.solver_status==="FEASIBLE") return "Feasible · optimality unproven";
  if (o.solver_status==="OPTIMAL") return "Solver reported optimal for this model";
  return o.solver_status === "NOT_APPLICABLE" ? "Proposal without a solver" : label(o.solver_status);
}

export default function Options({scenario,answer,work,run,record,receipt,now,viewAudit,clearError}) {
  const names = useNames(scenario);
  const [edit,set] = useState(null);
  const pending = useRef(false);
  if (!answer) return <p>No options displayed for this snapshot.</p>;
  const items = answer.presented.options;
  if (!items.length) return <p>No complete validated schedule available. No decision can be recorded.</p>;
  const windows = items.flatMap(o=>o.windows ?? []);
  const begin = Math.floor(Math.min(...windows.map(w=>w.start))/3600)*3600;
  const finish = Math.ceil(Math.max(...windows.map(w=>w.end))/3600)*3600;
  const best = items.reduce((a,b)=>b.weighted<a.weighted ? b : a);
  const count = scenario.trains.length;
  function decide(o,action,fields={}) {
    if (receipt || pending.current) return;
    pending.current=true;
    run("Verifying and recording decision",async()=>{
      try {
        await record({display:answer.sequence,selected:o.id,action,...fields});
        set(null);
        requestAnimationFrame(()=>document.querySelector(".decisionReceipt")?.scrollIntoView({block:"center"}));
      } finally { pending.current=false; }
    });
  }
  return <>
    {receipt && <div className="decisionReceipt" role="status">
      <strong>Option {items.findIndex(o=>o.id===receipt.selected)+1} · {label(receipt.kind)} · Audit #{receipt.sequence}</strong>
      <p>{receipt.timestamp ? receipt.timestamp.replace("T"," ").replace("+00:00"," UTC") : "Timestamp available in Audit history"} · Advisory record only. No train movements changed.</p>
      {receipt.kind==="modified" && <p>The comparison below shows the original options. Open the audit record for the verified change.</p>}
      <button onClick={()=>viewAudit(receipt.sequence)}>View Audit Record</button>
    </div>}
    <Card title="Schedule comparison" action={tag("Presentation #"+answer.sequence)}>
      <p>Option {items.indexOf(best)+1} has the lowest priority-weighted delay among these independently validated schedules. Higher-priority trains count more. Total delay adds all train delays without weights. {answer.presented.seconds != null && "Calculation time: "+num(answer.presented.seconds)+" s."}</p>
      <Table heads={["Option · strategy","Weighted delay","Total delay","Mean / "+count+" trains","Trains/h","Status","Verdict"]}
        rows={items.map((o,i)=>[i+1+" · "+method(o.source),duration(o.weighted,true),duration(o.total),
          duration(o.total/count),num(o.throughput_per_hour ?? o.throughput),solver(o),o.verdict])}/>
    </Card>
    <div className="options">{items.map((o,i)=>{
      const saving = work ? (o.additional_weighted == null ? null : -o.additional_weighted) : o.improvement_vs_edd;
      const percent = comparison(o.weighted,saving);
      const holds = o.plan.trains.flatMap(t=>t.holds.map(h=>({...h,train:t.train_id})));
      const selected = receipt?.selected===o.id;
      return <Card key={o.id} title={(i+1)+" / "+method(o.source)}
        cl={selected ? "recorded" : o===best ? "preferred" : ""}
        action={tag(selected ? label(receipt.kind) : o===best ? "Lowest cost" : o.verdict,"green")}>
        <small>PRIORITY-WEIGHTED DELAY</small>
        <h3 className="objective" title={o.weighted+" priority-seconds"}>{duration(o.weighted,true)}</h3>
        <p>{percent==null ? "Comparison unavailable" :
          (percent===0 ? "Same cost" : num(Math.abs(percent))+"% "+(percent>0?"lower":"higher"))+
          " vs "+(work?"no additional maintenance (reference only)":"earliest due date")}</p>
        {o.windows?.map(w=><div key={w.resource+w.start}>
          <strong>{names.place(w.resource)}</strong>
          <div className="axis"><span>{clock(begin)}</span><span>{clock(finish)}</span></div>
          <div className="timeline" title={w.resource+" · "+w.duration+" seconds"}><div style={{left:100*(w.start-begin)/(finish-begin)+"%",width:100*w.duration/(finish-begin)+"%"}}/></div>
          {clock(w.start)} – {clock(w.end)} · {duration(w.duration)}
        </div>)}
        <p>Independent check: {o.verdict} · {solver(o)}</p>
        <p>{o.limitations}</p>
        {(o.relative_gap ?? o.selected_gap) != null && <p>Gap to the solver bound: {num((o.relative_gap ?? o.selected_gap)*100)}%</p>}
        <details><summary>Affected trains ({o.affected?.length ?? "unknown"})</summary>
          {o.affected?.map(id=><p key={id}>{names.service(id)} · {duration((o.predicted_delay_seconds ?? o.delays)?.[id])} delay</p>)}
        </details>
        <details><summary>Schedule changes and holds</summary>
          {o.changes?.map((c,j)=><p key={j}>{names.service(c.train)} · {names.place(c.old.platform)} → {names.place(c.proposed.platform)}
            <br/>Departure {clock(c.old.departure)} → {clock(c.proposed.departure)}</p>)}
          {holds.map((h,j)=><p key={j}>{names.service(h.train)} · {names.place(h.resource_id)} · Hold {duration(h.end-h.start)} from {clock(h.start)}</p>)}
          {!holds.length && !o.changes?.length && <p>No individual changes supplied.</p>}
        </details>
        {details("Technical details",o,names)}
        {!receipt && <div className="tools">
          {work ? <button onClick={()=>decide(o,"maintenance_reviewed")}>Record review</button> : <>
            <button onClick={()=>decide(o,"accepted")}>Accept</button>
            <button className="outline" onClick={()=>decide(o,"rejected")}>Reject</button>
            <button className="outline" onClick={()=>set(o)}>Modify</button>
          </>}
        </div>}
      </Card>;
    })}</div>
    {edit && !receipt && <Editor clearError={clearError} key={edit.id} option={edit} now={now} scenario={scenario}
      cancel={()=>set(null)} submit={fields=>decide(edit,"modified",fields)}/>}
  </>;
}
