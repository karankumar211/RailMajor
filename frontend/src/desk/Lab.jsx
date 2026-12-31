import { duration, replayLocations, busiestMoment } from "./presentation.mjs";
import { method } from "./names.mjs";
import { useNames } from "./shared";
import { useState, useMemo } from "react";
import { num, clock, label, tag, api } from "./shared";
import { Table, Card } from "./panels";
import Params from "./Block";
export default function Lab({ data, run, scope }) {
  const names = useNames(data.scenario);
  const [rows, save] = useState([]),
    [showLocations, setLocations] = useState(false),
    [idx, set] = useState(0),
    [step, seek] = useState(0);
  const row = rows[idx],
    events = row?.events ?? [],
    ev = events[step];
  const peak = useMemo(()=>busiestMoment(data.state.positions, row?.events ?? [], data.scenario.arcs),[data,row]);
  const submit = (v) =>
    run("Running matched SimPy episodes", async () => {
      const x = await api("console/" + data.state.scenario_id + "/trial", {
        ...scope,
        ...v,
      });
      save(x);
      set(0);
      seek(Math.max(0, x[0].events.length - 1));
    });
  return (
    <>
      <Card title="Private simulation branch" action={tag("SIMPY • SYNTHETIC")}>
        <Params data={data} submit={submit} onEdit={()=>{save([]);setLocations(false);}} />
        <p>
          Compare against earliest due date, or first come, first served when earliest due date is selected. Times are seconds
          from the scenario origin. The authoritative twin stays unchanged.
        </p>
      </Card>
      {row && (
        <>
          <Card title="Policy comparison">
            <Table
              heads={[
                "Policy",
                "Status",
                "Completed",
                "Weighted delay",
                "Total delay",
                "Mean per completed train",
                "Holding",
                "Trains/h",
                "Events",
              ]}
              rows={rows.map((r, i) => [
                <button
                  key={i}
                  className={i === idx ? "" : "outline"}
                  onClick={() => {
                    set(i);
                    seek(Math.max(0, r.events.length - 1));
                  }}
                >
                  {names.algorithm(r.policy)}
                </button>,
                label(r.status) + (r.reason ? " · " + label(r.reason) : ""),
                r.metrics.completed + "/" + data.scenario.trains.length,
                duration(r.metrics.weighted,true),
                duration(r.metrics.total),
                r.metrics.completed && r.metrics.total!=null ? duration(r.metrics.total/r.metrics.completed) : "Unavailable",
                duration(r.metrics.holding),
                num(r.metrics.throughput),
                r.events.length,
              ])}
            />
          </Card>
          <Card
            title={method(row.policy) + " / Event playback"}
            action={tag(clock(ev?.time))}
          >
            {!events.length ? <p role="status">No new events were recorded for this policy. There is no timeline to replay.</p> : <>
            <input
              aria-label="Simulation event"
              title="Replay up to this simulation event"
              type="range"
              min="0"
              max={Math.max(0, events.length - 1)}
              value={step}
              onChange={(e) => seek(Number(e.target.value))}
            />
            <p>
              Event {ev ? step + 1 : 0} of {events.length} ·{" "}
              {
                new Set(
                  events
                    .slice(0, step + 1)
                    .filter((e) => e.kind === "complete")
                    .map((e) => e.payload?.train_id),
                ).size
              }{" "}
              simulated completions since branch start
            </p>
            {peak.count > 0 && <button type="button" className="outline" onClick={()=>{
              seek(peak.step);
              setLocations(true);
            }}>Show busiest recorded moment · {peak.count} occupied blocks</button>}
            <details className="replayLocations" open={showLocations} onToggle={e=>setLocations(e.currentTarget.open)}>
              <summary>Simulated locations at {clock(ev?.time)} · separate from the original snapshot</summary>
              <Table heads={["Train","Occupied resource"]} rows={replayLocations(data.state.positions, events.slice(0,step+1))
                .map(([id,resource]) => [names.service(id),names.place(resource)])}/>
            </details>
            <Table
              heads={["Time", "Train", "Event", "Resource"]}
              rows={events
                .slice(0, step + 1)
                .reverse()
                .map((e) => [
                  clock(e.time),
                  names.service(e.payload?.train_id),
                  label(e.kind),
                  names.place(e.payload?.resource_id),
                ])}
            />
            </>}
          </Card>
        </>
      )}
    </>
  );
}
