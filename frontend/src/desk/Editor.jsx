import { useState } from "react";
import { clock, useNames } from "./shared";
import { amend, duration, futureStops, platforms } from "./presentation.mjs";
import { Card, Table } from "./panels";

export default function Editor({scenario,now,option,submit,cancel,clearError}) {
  const names = useNames(scenario);
  const trains = option.plan.trains.filter(t => futureStops(t,now).length);
  const [id,select] = useState(trains[0]?.train_id);
  const [index,set] = useState(0);
  const [extra,hold] = useState("0");
  const [track,assign] = useState("");
  const [reason,explain] = useState("");
  const t = trains.find(row=>row.train_id===id);
  const stops = t ? futureStops(t,now) : [];
  const stop = stops[index];
  const resource = track || stop?.platform;
  const seconds = Number(extra);
  const valid = extra !== "" && Number.isSafeInteger(seconds) && seconds >= 0 && seconds <= option.plan.horizon;
  const changed = stop && valid && (seconds>0 || resource!==stop.platform);
  const reset = i => { set(i);hold("0");assign(""); };
  const choices = stop ? platforms(scenario,id,stop).filter(r => r.id!==stop.platform) : [];
  return <Card title="Modify dispatch plan">
    <p>Adjust one future visit. Added holding shifts every later visit for this train. The server checks the full schedule before recording a change.</p>
    {!stop ? <p>No future station visits are available to edit.</p> :
      <form className="editor" onChange={clearError} onSubmit={e=>{
        e.preventDefault();
        if (changed && reason.trim()) submit({plan:amend(option.plan,id,stop,resource,seconds),reason:reason.trim()});
      }}>
        <div className="editFields">
          <label>Train<select autoFocus name="train" value={id} onChange={e=>{select(e.target.value);reset(0);}}>
            {trains.map(x=><option key={x.train_id} value={x.train_id}>{names.train(x.train_id)}</option>)}
          </select></label>
          <label>Future stop<select name="stop" value={index} onChange={e=>reset(Number(e.target.value))}>
            {stops.map((x,i)=><option key={x.i} value={i}>{names.station(x.station)} · {clock(x.arrival)}</option>)}
          </select></label>
          <label>Platform or loop<select name="platform" value={resource} onChange={e=>assign(e.target.value)}>
            <option value={stop.platform}>{names.resource(stop.platform)}</option>
            {choices.map(x=><option key={x.id} value={x.id}>{names.resource(x.id)}</option>)}
          </select></label>
          <label>Additional hold (seconds)<input required type="number" name="extra" min="0" max={option.plan.horizon} step="1" value={extra} onChange={e=>hold(e.target.value)}/></label>
        </div>
        <p>Choices match train and station metadata. Availability still requires validation. Current holds at this visit: {duration(t.holds.filter(h=>h.resource_id===stop.platform && h.start>=stop.arrival && h.end<=stop.departure).reduce((n,h)=>n+h.end-h.start,0))}.</p>
        <Table heads={["Change","Original","Proposed"]} rows={[
          ["Location",names.place(stop.platform),names.place(resource)],
          ["Departure",clock(stop.departure),valid ? clock(stop.departure+seconds) : "Check duration"],
          ["Later visits",t.planned_stops.length-stop.i-1,t.planned_stops.length===stop.i+1 ? "Final visit" : valid ? "+"+duration(seconds) : "—"],
        ]}/>
        <label>Override reason<textarea required maxLength={1000} rows={2} value={reason} onChange={e=>explain(e.target.value)}/></label>
        <button disabled={!changed || !reason.trim()}>Validate & record</button>
      </form>}
    <button className="outline" onClick={cancel}>Cancel</button>
  </Card>;
}
