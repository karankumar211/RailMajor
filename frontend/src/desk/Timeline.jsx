import { useState, useRef, useEffect } from "react";
import { createPortal } from "react-dom";
import { clock, details, label, useNames } from "./shared";
import { duration } from "./presentation.mjs";
import { gantt } from "./gantt.mjs";
import { Card } from "./panels";
import "./gantt.css";

const certainty = {observed:"Confirmed observation", projected:"Predicted", uncertain:"Uncertain", hypothetical:"What-if"};

function Chart({chart, conflict, scenario, names}) {
  const [zoom,setZoom] = useState(1);
  const [tip,show] = useState(null);
  const viewport = useRef(null);
  const {rows,span,from,bands,position,interval} = chart;
  const ticks = Math.min(3*zoom,span);
  useEffect(()=>{
    const dismiss=()=>show(null);
    window.addEventListener("scroll",dismiss,true);
    return ()=>window.removeEventListener("scroll",dismiss,true);
  },[]);
  const trains = new Map(scenario.trains.map(t=>[t.id,t]));
  function resize(next) {
    show(null);
    setZoom(next);
    requestAnimationFrame(()=>{
      const box=viewport.current;
      if(!box) return;
      const width=box.querySelector(".timeAxis").offsetWidth;
      const center=((conflict.start+conflict.end)/2-from)/span;
      box.scrollLeft=next===1 ? 0 : center*width-(box.clientWidth-box.querySelector(".trainLabel").offsetWidth)/2;
    });
  }
  function inspect(e,row) {
    const rect=e.currentTarget.getBoundingClientRect();
    const x=e.clientX || (rect.left+rect.right)/2;
    show({row,left:Math.max(8,Math.min(innerWidth-288,x-140)),top:rect.top>185?rect.top-8:rect.bottom+8,above:rect.top>185});
  }
  return <div className="occupancy">
    <div className="timeTools">
      <strong>Resource occupancy</strong>
      <div>
        <button aria-label="Zoom out timeline" disabled={zoom===1} onClick={()=>resize(zoom/2)}>−</button>
        <button aria-label="Reset timeline zoom" onClick={()=>resize(1)}>{zoom}×</button>
        <button aria-label="Zoom in timeline" disabled={zoom===8} onClick={()=>resize(zoom*2)}>+</button>
      </div>
    </div>
    <div className="timeScroll" ref={viewport} onScroll={()=>show(null)} role="region" aria-label="Train occupancy by scenario time" tabIndex={0}>
      <div className="timeGrid" style={{"--scale":zoom,"--last":rows.length+2}}>
        <div className="trainLabel corner">Train / service</div>
        <div className="timeAxis">
          {Array.from({length:ticks+1},(_,i)=>{
            const t=from+Math.round(i*span/ticks);
            return <span key={t} style={{left:position(t)}}>{clock(t)}</span>;
          })}
        </div>
        <div className="timeCanvas">
          {Array.from({length:ticks-1},(_,i)=><i key={i} style={{left:position(from+Math.round((i+1)*span/ticks))}}/>)}
          {bands.map(b=><div key={b.start} className={"excessBand"+(b.selected?" currentBand":"")}
            style={{...interval(b.start,b.end),"--heat":0.16+0.007*b.severity}}/>)}
        </div>
        {rows.map((r,i)=>{
          const train=trains.get(r.train);
          const timing=r.source+" entry · "+r.exitType+" exit";
          const text=names.train(r.train)+" · "+timing+" · "+clock(r.start)+" to "+(r.finish==null?"unknown":clock(r.finish))+" · "+r.elapsed;
          const events={onMouseEnter:e=>inspect(e,r),onMouseLeave:()=>show(null),onFocus:e=>inspect(e,r),onBlur:()=>show(null),onClick:e=>inspect(e,r),onKeyDown:e=>{if(e.key==="Escape")show(null);}};
          return <div key={i} className="timeLineRow">
            <div className="trainLabel" title={r.train} style={{gridRow:i+2}}>
              <b>{names.number(r.train)}</b>{train?.name}
            </div>
            <div className="timeLane" style={{gridRow:i+2}}>
              <button {...events} aria-label={text} className={"trainInterval "+r.exitType}
                style={interval(r.start,r.finish??r.start)}/>
            </div>
          </div>;
        })}
      </div>
    </div>
    <div className="timeKey"><span>Train occupancy</span><span>Estimated exit</span>
      {bands.length>0 && <span>Over capacity</span>}
      {chart.band && <span>Outlined · selected level {conflict.severity}/100</span>}
    </div>
    {tip && createPortal(<div className="timeTip" role="tooltip" style={{left:tip.left,top:tip.top,transform:tip.above?"translateY(-100%)":undefined}}>
      <strong>{names.train(tip.row.train)}</strong>
      <div>Entry · {clock(tip.row.start)} ({tip.row.source})</div>
      <div>Exit · {tip.row.finish==null?"Unknown":clock(tip.row.finish)+" ("+tip.row.exitType+")"}</div>
      <div>Duration · {tip.row.elapsed}</div>
    </div>,document.body)}
  </div>;
}

export default function Timeline({conflict:c, scenario, findings}) {
  const names = useNames(scenario);
  const chart=gantt(c,scenario.resources.find(r=>r.id===c.resource)?.capacity,findings);
  return <Card title="Conflict evidence" action={<strong>{certainty[c.source] ?? label(c.source)}</strong>}>
    <h3>{names.place(c.resource)}</h3>
    <p className="findingKind">{label(c.kind)} · {clock(c.start)} – {clock(c.end)}</p>
    <div className="timeStats">
      <span>Conflict duration<b title={c.duration+" seconds"}>{duration(c.duration)}</b></span>
      <span>{chart.band?"Capacity":"Nominal capacity"}<b>{chart.capacity??"Unknown"}</b></span>
      <span>Peak demand<b>{chart.peak??"Unknown"}</b></span>
    </div>
    {chart.rows.length>0 && <Chart key={c.conflict_id} chart={chart} conflict={c} scenario={scenario} names={names}/>}
    {chart.band ? <p>Selected overload · {clock(c.start)} – {clock(c.end)}. Stronger terracotta indicates greater severity.</p> :
      c.headway_deficit!=null ? <p>Required separation {duration(c.required)} · Short by {duration(c.headway_deficit)}. A spacing conflict can occur without overlap.</p> :
      <p>{names.explain(c.explanation)}</p>}
    {chart.unknown && <p>Only the entry is marked where the exit is unknown. Full overlap duration is uncertain.</p>}
    {c.continuing && <p>The finding reaches the end of the assessment horizon.</p>}
    <details><summary>Evidence and assumptions</summary>
      <p>{names.explain(c.explanation)}</p>
      <p>{names.explain(c.train_ids.join(", "))}</p>
      {details("Technical details",c,names)}
    </details>
  </Card>;
}
